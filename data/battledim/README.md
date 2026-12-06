# BattLeDIM (L-Town) benchmark data

Cleaned, checked and labelled tables from **BattLeDIM 2020** (Vrachimis et al., KIOS, University of Cyprus). Built by
[`data_prep/battledim.py`](../../data_prep/battledim.py). This covers the BattLeDIM ingestion and validation tasks in
[`DATA.md`](../../DATA.md) (phases 2–4, and the split manifest from phase 7).

**What this data is and isn't:**
- It is a **simulated** public benchmark on **L-Town**, the European network we borrowed in Part 1. It has 2018
  (historical) and 2019 (evaluation) SCADA data at 5-minute steps, with official leak ground truth.
- Supply is **continuous**: there is no rationing.
- It is **not** Kigali data, and **not** WASAC data. Use it as an external benchmark: *does our detector work on a
  standard dataset that other papers use?* Don't present it as Kigali results.

## Files

| File | In Git? | Rows | What it is |
|---|---|---|---|
| `events.csv` | yes | 33 | One row per physical leak, with official start/end times, pipe, area, size and type. |
| `sensors.csv` | yes | 119 | Every sensor: kind, unit, network element and area (A/B/C). |
| `days.csv` | yes | 730 | Split for each day (train/val/test), plus active leaks and onsets that day. |
| `manifest.json` | yes | – | Provenance: raw-file SHA-256 checksums, the KIOS commit, validation results, leak-file mapping, split counts. |
| `observations.csv.gz` | no (160 MB) | 25.0 M | 5-min readings in the `DATA.md` long format (`source, network_id, scenario_id, timestamp, sensor_id, signal_type, value, unit, quality_flag`). Pressures, flows, tank level and AMR demands. |
| `hourly.csv.gz` | no (3.7 MB) | 17,520 | One row per hour: model inputs plus leak columns (see below). |
| `leak_flows.csv.gz` | no (1.3 MB) | 210,240 | 5-min leak outflow per leak (m³/h), empty where the raw file has no series. **Ground truth only, never a model input.** |
| `raw/` | no | – | The input files (see "Rebuild"). |

## Rebuild

1. Copy the 10 BattLeDIM CSVs into `data/battledim/raw/`. Get them from Jok (the official release is on Zenodo,
   DOI 10.5281/zenodo.4017659):
   `{2018,2019}_SCADA_{Pressures,Flows,Levels,Demands}.csv` and `{2018,2019}_Leakages.csv`.
2. Run:

```bash
.venv/bin/pip install -r requirements.txt     # needs pandas + numpy only
.venv/bin/python data_prep/battledim.py --download-kios   # first time: fetches the KIOS ground truth + network
.venv/bin/python data_prep/battledim.py                   # later runs (~5 min; --skip-big for the small tables only)
```

The script checks the raw files against the checksums in `manifest.json`. It stops if you have a different copy:
check it first, then use `--accept-new-raw`. There's no randomness, so a rerun gives the same files.

`--download-kios` fetches `dataset_configuration.yalm` (the official leak list) and `L-TOWN_v2_Model.inp` (the
network) from [KIOS-Research/BattLeDIM](https://github.com/KIOS-Research/BattLeDIM), pinned to commit `ea81f54`
(EUPL v1.2). They go into `raw/kios/` and aren't committed.

## Problems found in the raw data, and what the script does about them

1. **The 2019 leak file is wrong in our copy.** It has the **2018 column names** and only **14 of the 23** leaks
   that are active in 2019. The official 2019 list (KIOS config) has 23 leaks, sorted by pipe number. Our file keeps
   the first 14 and labels them with the 2018 header. So `p673` in the file is really **p523**, `p369` is **p280**,
   and so on. Read naively, the file gives wrong leak locations for every 2019 leak, plus 9 leaks with no label at all.
   - **Fix:** event times, pipes, sizes and types come from the **official KIOS config**, not from the leak files. The
     script remaps the 14 columns. It **checks every column** against the official times: abrupt leaks must start
     exactly on time, incipient leaks between start and peak, ends must match, and the carried-over leaks must continue
     2018's last value. It stops if any check fails. The mapping it used is saved in `manifest.json` → `leak_files`.
   - **Physical check:** at the official onset time, network inflow jumps for every abrupt leak in area A. That
     includes two of the 9 missing leaks (p827: +21 m³/h, p710: +9 m³/h). So the official ground truth fits this copy.
     For areas B and C (p673, p680, p280), the local pressure sensors drop at onset, but only slightly (0.01–0.14 m).
   - **Still missing:** no 5-min leak-flow series exists for the 9 missing 2019 leaks (p654, p680, p710, p721, p762,
     p800, p810, p827, p879). Their times and sizes are exact; only the flow curve is missing
     (`events.flow_series`, `hourly.leak_flow_complete`).
2. **Four leaks run across both years** (p257, p427, p654, p810). They start in 2018 and are never repaired. The
   year-by-year files show them as separate entries, but the combined KIOS config shows they are one leak each. So
   `events.csv` has 33 physical leaks: 14 starting in 2018 and 19 starting in 2019.
3. **The two years use different date formats.** The 2019 leak file uses `DD.MM.YYYY HH:MM`, the rest use
   `YYYY-MM-DD HH:MM:SS`. Both are parsed with an explicit format, never guessed. All files use `;` separators and
   `,` decimals.
4. **2019 AMR demands are 98.6% identical to 2018.** That's how the benchmark was generated, not an error. It means
   demand features repeat year to year; they say nothing about leaks.

Checks that passed on all 10 files: 105,120 rows a year on a complete 5-min grid. No duplicate or missing
timestamps, no NaN, no non-numeric values, no negatives. Sensor names match the KIOS config. Only two sensors repeat
one value for 3 h or more:
- `n215`: 7 h. It's the only sensor in area B, right below a pressure-reducing valve with a fixed setting.
- `T1`: the tank level holding steady.

Both look physical, not faulty.

## Areas (zones)

The KIOS network has no zone labels, so `area` comes from its topology: remove the pump and the three
pressure-reducing valves, and the pipes fall into three connected parts.

| Area | Nodes | What it is | Pressure sensors | Leaks |
|---|---|---|---|---|
| **A** | 657 | Main area, fed from reservoirs R1/R2 through PRV-1 and PRV-2 | 29 | 27 |
| **B** | 31 | Below PRV-3 | 1 (n215) | 2 |
| **C** | 93 | Fed by tank T1 (filled by PUMP_1 from area A) | 3 | 4 |

`p227` and `p235` (area `source`) are the two inflow mains upstream of PRV-1/2. Their sum is `inflow_m3h`.

## Splits (`days.csv`)

Whole days, in time order. 2019 is BattLeDIM's own evaluation year, so it is the test set.

| Split | Days | Dates | Leak onsets |
|---|---|---|---|
| train | 244 | 2018-01-01 → 2018-09-01 | 12 |
| val | 121 | 2018-09-02 → 2018-12-31 | 2 |
| test | 365 | 2019-01-01 → 2019-12-31 | 19 |

The val start is the first day that no repairable 2018 leak crosses (p183 is repaired on 1 Sep 17:10). The script
checks that every hour of every repairable leak falls in one split. The **only exceptions** are the 4 never-repaired
leaks, which no day boundary can contain (`events.spans_splits`). Keep this in mind in evaluation: they were already
active in training.

Val has only 2 onsets, both abrupt. If the team wants more for tuning, change `SPLITS` in the script: the leakage
check will reject any boundary that cuts a repairable leak.

## `hourly.csv.gz` columns

A window is the hour `[t, t+1h)`. The decision is made at the end of the window, as in `features/build_features.py`.

| Columns | Meaning |
|---|---|
| `window_start, scenario_id, date, split` | Keys |
| `mean_<sensor>, min_<sensor>` | Hour mean and minimum for the 33 pressures (m), 3 flows (m³/h) and tank level T1 (m) |
| `inflow_m3h` | `p227 + p235`: total inflow from the reservoirs |
| `amr_total_lph, amr_A/B/C_lph` | Total AMR consumer demand, overall and per area (L/h) |
| `hour, dayofweek` | Calendar |
| `n_leaks_A/B/C, n_leaks` | Leaks active for ≥ 30 of the 60 minutes, per area (the Kigali label rule) |
| `newest_event_id, newest_area` | The most recently started active leak (`none` / empty if there is none) |
| `hours_since_newest_onset` | Hours from that leak's start to the end of the window |
| `leak_flow_known_m3h, leak_flow_complete` | Summed leak outflow where a series exists, and whether every active leak has one |

**There is no "leak vs none" label, on purpose.** Because of the never-repaired leaks, at least one leak is active in
every hour after 8 Jan 2018 (only 181 leak-free hours in the whole dataset). A Kigali-style label would be "leak"
almost everywhere. The task on BattLeDIM is to **detect new leaks and say where**. For example:
- target = `newest_area` where `hours_since_newest_onset < 24`, else "no new leak". That gives 281 / 47 / 445
  positive hours in train / val / test.
- scoring = hours-to-detect per event, from `events.csv`.

The exact target is a joint decision (`DATA.md` phase 1). Baselines and scalers must be fitted on train days only.
That's why this table has no deviation-from-baseline features yet.

## `events.csv` columns

`DATA.md` leak-event fields first: `source, network_id, scenario_id` (the year the leak starts), `event_id`
(`BD-<year>-<pipe>`), `start_time, end_time` (official, inclusive, 5-min grid), `location_id, location_type`,
`leak_size, size_unit` (leak diameter in m, as in the KIOS config), `label_provenance`.

Then: `area`, `leak_type` (abrupt / incipient), `peak_time` (when an incipient leak reaches full size),
`leak_area_cm2` (for comparison with the Kigali events), `duration_h`, `repaired_in_data`, `scenarios`,
`split_start / split_end / spans_splits`, `first_flow_time` (first non-zero leak flow), `max_leak_flow_m3h`,
`flow_series`.

## Limitations

- It's simulated: the network and the leaks are generated, though the noise and demands are realistic. It has
  continuous supply, so it can't test what Part 2 is about: telling bursts apart from rationing.
- Incipient leaks start at almost zero, so their first days are practically undetectable. Use `first_flow_time` /
  `peak_time` to analyse that rather than counting them as plain misses.
- Area B has one pressure sensor and area C has three, so naming those areas is much harder than area A.
- There are no leak-flow series for 9 of the 2019 leaks (see above).
