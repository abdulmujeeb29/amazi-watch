# Part 2 agent prompts

One prompt per section of README Part 2. Run them in order (1 → 8). Sections 1 and 7 can start in parallel.
Every prompt assumes the agent is working in this repo and has read `README.md` (Part 2) and `DATA.md`.

**Shared rules (paste into every prompt):**
> - WASAC data in `data/wasac/` is private. Never commit it, and never print, log or write individual records. Report counts, medians and shares only.
> - JICA PDFs go in `data/jica/raw/` (git-ignored). Only small extracted tables are committed.
> - Fix random seeds. Never tune anything on test days.
> - Keep "observed" (from WASAC/JICA) separate from "assumed" (our engineering choices), and label which is which.
> - Write code in Python (wntr, pandas, numpy, scikit-learn). Keep it simple and readable for students.
> - The simulation (Section 3) is slow and runs once. Later sections read `data/simulated/` and never rerun it; their step scripts must not regenerate earlier sections' outputs (call earlier steps only if their outputs are missing). Keep each step script fast (minutes, not hours).
> - Don't overstate real-world use. Results are from a simulated, Kigali-based network, not WASAC's live network. Say "feasibility under Kigali-like conditions", not "validated".

## Where each feedback point and proposal promise is handled

| Midterm feedback / proposal | Section |
|---|---|
| Simulation realism: topology, elevation, rationing, bursts like Kigali's | 1, 2 (`docs/kigali_network.md`), 3 |
| Only 29 test bursts → more and more varied bursts | 3 (at least about 100 test burst days) |
| Independent train / validation / test, no data leakage | 4 |
| Precision, recall, F1, detection delay | 4 |
| Per-zone results | 4 |
| Random Forest vs threshold, under steady supply and under rationing | 4 |
| Random Forest vs simpler ML (why RF?) | 4 |
| Rationing and a burst at the same time | 3, 4 |
| Different burst sizes, locations, rationing schedules, sensor noise | 3, 4 |
| Use WASAC operational data | 1, 3 (we use the WASAC data we already have: real rationing schedules and leak records drive the simulation; no new data requested), 8 (stated as a limitation) |
| Alert demo: event, zone, confidence, sensor info | 7 |
| Rigorous and reproducible | 4, 8 (fixed seeds, split manifests, one rerun script per step) |
| Don't overstate real-world applicability | shared rules, 8 |
| Proposal: pressure-dependent demand, morning/evening peaks, timed valves for rationing | 2, 3 |
| Proposal: features from neighbouring sensors and historical patterns | 4 |
| Proposal: unseen leak scenarios held out to test generalisation | 3, 4 |
| Proposal: zone-level, not exact pipe; technician confirms, no automatic shut-off | 4, 7 |
| Proposal success measures: detection rate, false alarms, time to detect, localisation | 4 |

---

## 1. Data prep

```
Context: AmaziWatch (see README Part 2). We are rebuilding our burst-detection simulation on a Kigali network
taken from the JICA "Preparatory Survey on the Project for Improvement of Water Supply Services in North-Central
Kigali" (Oct 2022), using WASAC data for rationing and leaks.

Inputs:
- data/wasac/leaks/*.xlsx (94 leak records), data/wasac/rationing/*.xlsx (4 weekly schedules)
- data/jica/raw/jica_north_central_kigali_2022.pdf. Key pages (PDF page numbers): 118 (North Ring profile),
  ~121-123 (Table 2-2.8 block names + altitude ranges), 128-130 (hydraulic conditions, pipeline model,
  demand/flow and pressure maps), 135 (block schematic + flow meter list M1-M18), 144 (block plan map).
  Text tables: Table 2-2.1 (baseline flows), 2-2.2 (NRW), 2-2.12 (hydraulic calc conditions), 2-2.15 (meters).

Tasks:
1. Add data/jica/raw/ to .gitignore.
2. Extract JICA numbers into small CSVs under data/jica/:
   - reservoirs.csv (name, elevation_m, source page)
   - blocks.csv (code, name, large_block, supply_source, alt_min_m, alt_max_m)
   - meters.csv (id, block(s), diameter_mm)
   - demands.csv (node/area, m3_per_day, source figure)
   - design_rules.csv (Hazen-Williams C, peak factor, load factor, pressure min/max, leakage per connection)
   Every row cites its page/table. Mark anything read off a map as "approx".
3. Clean WASAC rationing: read dates from the day headers (NOT sheet names; they disagree), normalise area
   spellings (e.g. Matwari/Matwali, Masizi/Masisi), output an area x date supply_on table. Save to
   data/processed/ (git-ignored). Document date mismatches in data/wasac/README.md.
4. Map each WASAC rationing area and leak cell to a JICA large block (Gisozi, Kagugu/Fawe, Gacuriro,
   Nyarutarama) or "outside network". Save data/jica/area_to_zone.csv with a confidence column and reasoning.
   Ask the team to check uncertain rows.
5. Aggregate leak stats per zone: count, pipe diameter distribution, causes, median report-to-repair time.
   Note: report times are office-hours logging times, not burst onset.

Outputs: data/jica/*.csv, data/jica/README.md (what each file is + sources), scripts in data_prep/.
Done when: a teammate can rerun the scripts and get the same tables; every area mapping has a zone, a
confidence and a reason, and uncertain rows are flagged for the team (the team's own review happens after the
run and is NOT required to pass this section).
```

## 2. Kigali network in WNTR

```
Context: README Part 2, Step 2. Build a simplified Ntora–Remera network from the JICA tables made in Section 1.

Inputs: data/jica/*.csv, JICA PDF pages 129 (pipeline model map with diameters), 135, 144.

Tasks:
1. Build sim/build_kigali_network.py that creates a WNTR model and writes sim/kigali_network.inp:
   - Reservoirs/tanks at JICA elevations (Ntora 1,564 m, Masoro 1,523 m, Gacuriro, Kagugu, Batsinda,
     Nyarutarama, Remera Golf 8, ...).
   - Trunk mains traced from Figure 2-2.6 with JICA diameters (400/500/600 mm DI, HDPE 160-355 mm).
     Lengths estimated from the map scale; mark them "approx".
   - One or a few demand junctions per block with elevation = block mid-altitude and base demand from
     demands.csv. Add a daily demand pattern with morning and evening peaks.
   - Zones = the 4 JICA large blocks. Store a node->zone mapping in sim/kigali_zones.csv.
   - Sensors: flow at each JICA block-inlet meter, pressure at one junction per block. sim/kigali_sensors.csv.
   - Pressure-dependent demand on.
2. Validate: run a 24-h simulation; compare pressures and flows to JICA Figures 2-2.7/2-2.8 and the
   12,000 m3/day baseline. Output a table: our value vs JICA value vs % difference.
3. Write docs/kigali_network.md: what we copied, what we simplified, what we assumed, and how close we got.
   This answers the evaluator's "how close to Kigali?" point.

Done when: the .inp runs without errors, pressures are within the JICA range (about 0.5-11 bar, nothing
negative), and the validation table is in the doc.
```

## 3. Simulation

```
Context: README Part 2, Step 3. Generate sensor data on sim/kigali_network.inp.

Inputs: kigali_network.inp, kigali_zones.csv, kigali_sensors.csv, area x date rationing table, area_to_zone.csv,
leak aggregates from Section 1.

Tasks (sim/run_kigali_sim.py with a config file):
1. Rationing: turn each zone's supply on and off by day, following the WASAC schedule mapped to zones
   (valve controls in WNTR). Also run a "steady supply" version.
2. Bursts: place them by zone using the leak counts per zone. Include small leaks (to match the
   mostly 63-90 mm pipes in WASAC records) and large bursts. Random start times across the full day.
   Random durations, so some bursts end before midnight. Some bursts overlap rationing switch-overs on purpose.
3. Background leakage, based on the JICA figure of about 260 L/day per connection.
4. Sensor noise on all readings. Sample every 15 minutes.
5. Enough days for at least about 100 test-set burst days.
6. A second dataset using a different WASAC rationing week, for testing only.
6b. Hold out some burst locations (nodes) that never appear in training, for an "unseen burst
    locations" test (proposal promise).
7. Save ground truth per event: start, end, zone, node, size. Save each run's config and seed.

Follow DATA.md section 6 and the "Shared data model" table for output formats.
Done when: runs are reproducible from config + seed, and every event has ground truth.
```

## 4. ML + metrics (features, splits, models, evaluation in one go)

```
Context: README Part 2, Steps 4-5. Goal: the METRICS for the final presentation, fast. The code does not need
to be polished (we don't submit it) but the numbers must be honest: no leakage, test set never used for tuning.
Keep the whole step script fast (minutes). Read data/simulated/ (never re-simulate). See docs/kigali_simulation.md
and .orchestrator/reports/03.md for the data layout.

One script, ml/run_ml.py, that does:
1. Features: 1-hour windows from the 15-minute readings: mean, min, change from previous hour, difference from
   the same hour's median on training days, inflow, hour of day, supply-on flags, and differences between
   neighbouring sensors. Only information available at prediction time.
2. Labels from ground truth: "no burst" or the burst zone. One simple documented rule for windows that overlap a
   burst start or end.
3. Split by whole days in time order using the train / val / test days already set in Section 3. Each event in one
   split only. features/check_splits.py exits non-zero on any leakage.
4. Models, trained on train, settings picked on validation only, fixed seeds, no big grid searches:
   fixed-threshold alarm (zone = sensor with the largest drop), logistic regression, decision tree, Random Forest
   (detection + zone in one model, class weighting). Save the Random Forest to models/ for the demo, with a small
   predict helper (ml/predict.py: load model, take a window of readings, return zone + confidence).
5. Metrics on the test set, for each model, steady supply vs rationing:
   precision, recall, F1, false alarms per day, hours to detect (median), zone accuracy.
   Plus: per zone; hours where rationing and a burst happen together; unseen burst locations; the second
   rationing week (dataset B); small vs large leaks (from the existing events, no new simulation);
   Random Forest top 10 features; a few lines on what the Random Forest misses and why.
   Part 1 (L-Town, numbers from README Part 1) vs Part 2 (Kigali) table.
   Hours to detect vs WASAC's median report-to-repair time (6.2 h, aggregate only).
6. Write everything to eval/outputs/: one metrics.csv (model x condition x metric), the tables above as CSV and
   Markdown, and a few clean figures for slides (model comparison bars, steady vs rationing, per-zone,
   confusion matrix for the Random Forest).

Done when: features/check_splits.py passes, eval/outputs/metrics.csv and the tables/figures exist, and
eval/outputs/README.md lists the headline numbers in plain English.
```

## 5. (merged into Section 4)

## 6. (merged into Section 4)

## 7. Demo (owner: Abdulmujeeb)

```
Context: README Part 2, Step 6. This is the main thing we show in the presentation; it must work reliably.

Build a simple local Streamlit web app at demo/app.py (plain, clean layout; a proper design comes later) that:
1. Replays the simulated TEST data hour by hour (speed control, play/pause, jump to the next burst).
2. Shows the 4 Kigali zones (Gisozi, Kagugu/Fawe, Gacuriro, Nyarutarama) as a simple diagram with supply on/off.
3. Uses the Random Forest from Section 4 (ml/predict.py, models/). When it raises an alert, show: event, zone,
   confidence, and the sensor readings behind it (small chart of the last few hours vs normal).
4. Lets the technician Confirm or Dismiss. Log each decision and show whether it was right (from ground truth),
   with a running tally.
5. A small "Results" tab showing the headline metrics from eval/outputs/ (no recomputing).
Load data once and cache it so the app starts in seconds. Pick a short replay window with a few bursts,
including one during rationing, so a live demo shows something within a minute.

Done when: `.venv/bin/streamlit run demo/app.py` starts cleanly on the real simulated data and model.
```

## 8. Presentation pack

```
Context: README Part 2. We need material for the final presentation and report, not more code.

1. docs/results_summary.md: one page in plain English: what we built, the headline results (Random Forest vs
   threshold, steady vs rationing, per zone, unseen locations, second week), Part 1 vs Part 2, and limitations.
   Team decision: for rationing, ALWAYS show both numbers side by side: all bursts (A_rationing) and only bursts
   whose zone had water (A_rationing_visible), with one line explaining that about 37% of rationing bursts
   happen while their zone is switched off and leave no signal. Same in the slides outline and the evaluator
   table. Limitations to list:
   (simulated, simplified network, report times are not burst times, area-to-zone mapping is our assumption).
   Wording: "feasibility under Kigali-like conditions", never "validated on WASAC's network". Cite both JICA
   documents.
2. docs/response_to_evaluator.md: one table, one row per midterm feedback point: what we did and where the
   result is (table/figure). Explain that their threshold numbers (17%->25%, 43%->30%) came from an earlier
   version and give the current ones. For "WASAC operational data": we used the WASAC data we have (rationing
   schedules, leak records) plus JICA network data; testing on live sensor data is future work.
3. docs/slides_outline.md: a 10-12 slide outline (title + 3 bullets + which figure each), pointing at the
   figures in eval/outputs/ and a demo slide.
4. README Setup: replace the run-commands TODO with the short list of commands (orchestrator/steps/01.sh ..
   07.sh, and how to start the demo).
Do not run anything slow; read the existing outputs.

Done when: the three docs exist, every number in them matches eval/outputs/, and the README TODO is gone.
```
