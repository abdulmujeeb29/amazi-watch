# Data Engineering Plan

This plan describes how two people can prepare WASAC, LeakDB, and BattLeDIM data for simulation, model training, and evaluation. It builds on the current pipeline and data-handling rules in the [project README](README.md) and [WASAC data guide](data/wasac/README.md).

## Team ownership

| Owner | Primary responsibility |
|---|---|
| Amos | LeakDB and BattLeDIM inventory and ingestion; shared sensor-data pipeline; leakage-safe splits |
| Jok | WASAC inventory and ingestion; rationing schedules; WASAC-informed WNTR simulation |
| Both | Data contract, label rules, validation review, evaluation acceptance, and reproducibility |

Replace “Amos” and “Jok” with team members' names when work is assigned.

## Workflow and checklist

Complete the phases in order. Tasks marked **Joint** require agreement or review from both people.

### 1. Agree on the data contract — Joint

- [ ] Define the prediction target: what counts as an active leak, how its zone is assigned, and when the model makes a prediction.
- [ ] Confirm the input sampling interval and model window. The existing project uses 15-minute simulation steps and hourly features.
- [ ] Agree on timestamp conventions, units, missing-data flags, feature definitions, and label rules.
- [ ] Define which metadata must be retained for provenance and evaluation.

**Done when:** both people approve a documented schema and label definition before source adapters are built.

### 2. Inventory sources and restrictions — in parallel

**Amos**

- [ ] Record the exact LeakDB and BattLeDIM releases, versions, licenses, network names, scenario identifiers, sensors, timestamps, units, and available labels.
- [ ] Check whether the releases share networks, scenarios, or underlying source data. Record overlaps that could compromise evaluation.

**Jok**

- [ ] Inventory the WASAC leak workbook and rationing schedules: sheet layouts, date ranges, fields, and completeness.
- [ ] Account for the 94 leak records and the 81 records reported to have both report and repair times. Document how incomplete records are handled.
- [ ] Use dates inside rationing sheets rather than assuming filenames accurately identify the week.

**Both**

- [ ] Record provenance, access restrictions, and checksums or equivalent version identifiers for each raw source.

**Done when:** each source has a manifest and documented limitations and usage rules.

### 3. Build source-specific ingestion — after Phase 1

**Amos**

- [ ] Build separate adapters for LeakDB and BattLeDIM; preserve native network, sensor, scenario, and event identifiers.
- [ ] Map available observations and event labels into the agreed schema while retaining original values and units.
- [ ] Record sensor-to-asset mappings and any uncertain or missing event metadata.

**Jok**

- [ ] Parse WASAC report, repair, and close times, areas, and available pipe attributes or causes.
- [ ] Convert rationing sheets into an area-by-time supply schedule.
- [ ] Keep report time, repair time, and inferred event timing distinct. Do not treat report time as exact leak onset or repair time as exact leak end.

**Done when:** each adapter produces source-tagged records and explicitly reports exclusions or parsing issues.

### 4. Validate and align data — after Phase 2

**Amos**

- [ ] Check benchmark data for duplicate timestamps, gaps, invalid values, out-of-range event times, and sensor or network mapping issues.
- [ ] Verify that each benchmark's sensor observations and event labels use compatible time conventions and intervals.

**Jok**

- [ ] Run equivalent checks on WASAC records and parsed supply schedules.
- [ ] Document missing or ambiguous values and records excluded from a particular use.

**Both**

- [ ] Agree on resampling and gap-handling rules.
- [ ] Preserve missingness and quality flags. Do not interpolate across long gaps or leak onset/repair boundaries.

**Done when:** validation checks pass or remaining issues and their impact are documented.

### 5. Produce model windows and labels — after Phases 1–3

**Amos**

- [ ] Implement shared windowing and feature generation for sensor observations.
- [ ] Keep features limited to information available at prediction time.
- [ ] Ensure imputers, scalers, baselines, and feature-selection steps are fit on training data only.

**Jok**

- [ ] Implement event-to-window labels, including how to label windows overlapping leak onset or repair.
- [ ] Ensure evaluation labels come from event ground truth, not a pressure threshold being evaluated as a detector.

**Both**

- [ ] Verify that pressure, flow, supply state, event labels, and zone mapping align on representative cases.
- [ ] Keep the existing hourly feature set consistent where applicable: pressure summaries, change from the previous hour, difference from a baseline, inflow, hour, and supply flags.

**Done when:** benchmark and simulated observations can produce the agreed model inputs and labels, with documented exceptions for source-specific fields.

### 6. Build WASAC-informed simulations — Jok; Amos reviews

- [ ] Use aggregated WASAC information to inform plausible leak areas, available pipe characteristics, repair-duration assumptions, and rationing schedules.
- [ ] Distinguish observed values from inferred values and engineering assumptions.
- [ ] Generate WNTR scenarios with varied leak sizes, locations, onset times, durations, and supply conditions.
- [ ] Include steady-supply and rationing cases, including leaks that overlap rationing.
- [ ] Store exact simulated event times and locations as ground truth.
- [ ] Record the configuration and parameter provenance for every simulation run.

**Done when:** simulation runs are reproducible and every generated event has traceable ground truth and parameter provenance.

### 7. Create leakage-safe data splits — Amos; Jok reviews

- [ ] Split by whole days and, where possible, whole leak scenarios or events—not by randomly shuffling overlapping windows.
- [ ] Keep all windows from one event in a single split.
- [ ] Account for any overlap between LeakDB and BattLeDIM when selecting held-out test data.
- [ ] Store train, validation, and test membership in versioned manifests.
- [ ] Confirm that model and threshold tuning use training and validation data only.
- [ ] Add an automated check for event/scenario leakage across splits.

**Done when:** split manifests are reproducible and the leakage check passes.

### 8. Evaluate by source and operating condition — Jok; Amos reviews

- [ ] Report precision, recall, and F1, alongside false alarms per day and detection delay.
- [ ] Break results out by source, network, zone, and supply condition, including periods when a burst and rationing overlap.
- [ ] Report zone accuracy and analyze missed events.
- [ ] Keep benchmark results, simulation results, and any real-data evidence distinguishable.
- [ ] Report WASAC findings only in aggregated form.

**Done when:** evaluation outputs include the agreed metrics and slices without exposing individual WASAC records.

### 9. Reproduce and release the pipeline — Joint

- [ ] Fix and record random seeds; version manifests, configurations, and scripts.
- [ ] Add checks for schema, units, labels, splits, and required fields.
- [ ] Provide one documented workflow for simulation → data preparation → training → evaluation.
- [ ] Keep restricted WASAC data and large generated outputs out of Git; commit scripts and settings instead.
- [ ] Have the other team member run the workflow and compare the resulting splits and metrics.

**Done when:** another team member can run the documented workflow and reproduce the splits and reported metrics.

## Shared data model

Keep source-specific fields, but map common information to these logical tables:

| Table | Core fields |
|---|---|
| Sensor observations | `source`, `network_id`, `scenario_id`, `timestamp`, `sensor_id`, `signal_type`, `value`, `unit`, `quality_flag` |
| Leak events | `source`, `network_id`, `scenario_id`, `event_id`, `start_time`, `end_time`, `location_id`, `location_type`, `leak_size`, `size_unit`, `label_provenance` |
| Assets and mappings | Sensor-to-node/pipe/zone mappings, mapping source, and uncertainty |
| Supply state | `timestamp`, `area_or_zone`, `supply_on`, `schedule_source` |

Keep original values and units alongside normalized values so conversions can be audited. Do not assign precise locations or event times when a source only provides an approximate area or report/repair timestamps.

## Non-negotiable safeguards

- Never commit WASAC records or include individual records in reports, issues, notebooks, logs, or chats. Report aggregated results only.
- Keep raw data immutable and separate from processed data.
- Keep dataset source, network, and scenario provenance through preprocessing, training, and evaluation.
- Do not allow related windows or scenarios to cross data splits.
- Do not tune thresholds or model settings on test data.
- Do not present simulated data as real WASAC sensor observations.

## First milestone

Amos inventories LeakDB and BattLeDIM and checks for overlap while Jok audits the WASAC workbook and rationing schedules. Then both agree on the schema and label contract before implementing ingestion.
