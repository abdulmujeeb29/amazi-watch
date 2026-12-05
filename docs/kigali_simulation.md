# Kigali simulation (Part 2, Step 3)

Generates sensor data on `sim/kigali_network.inp`. Everything here is **simulated** from a Kigali-based network.
It shows feasibility under Kigali-like conditions. It is not WASAC's live network and not real sensor data.

Run: `bash orchestrator/steps/03.sh` (about 30 to 60 minutes on 8 processes: rationing runs are slow in WNTR; `A_steady` and `B_steady` are fast).
Code: `sim/run_kigali_sim.py`. Settings and seed: `sim/kigali_sim_config.json`. Checks: `sim/check_kigali_sim.py`.

## Outputs (`data/simulated/`)

| File | What |
|---|---|
| `<run>/observations.csv.gz` | Sensor observations (shared data model): `source, network_id, scenario_id, timestamp, sensor_id, signal_type, value, unit, quality_flag`. 15-minute readings. Git-ignored (big). |
| `<run>/events.csv` | Leak events (ground truth): exact `start_time`, `end_time`, `location_id` (node), `zone`, `block`, `leak_size` (hole area, cm2), plus size class, label pipe diameter, `split`, `unseen_location`, `overlaps_switch`, `ends_same_day`, hours the zone was supplied, and the leak flow the hydraulic model produced. |
| `<run>/supply_state.csv` | Daily `supply_on` per zone and where the schedule came from. |
| `<run>/run_config.json` | The full config, seed, zone-to-area mapping and held-out nodes for that run. |
| `heldout_nodes.csv` | Nodes that never burst in train or val. |
| `days.csv`, `summary.csv` | Per-day split and burst counts; counts per run and split. |
| `background_leakage_nodes.csv` | Connections and leakage per node. |

Runs: `A_rationing`, `A_steady` (same bursts, same days; train / val / test), `B_rationing`, `B_steady`
(test only, a different WASAC rationing week, other bursts and other noise).
Signals: flow (m3/h) at the 22 JICA meter spots (M1 to M18 and the 4 trunk meters) and pressure (m) at the middle node of each of the 24 blocks.

## Observed vs assumed

| Item | Source |
|---|---|
| Rationing days per area | **Observed** (WASAC schedule). Dataset A cycles weeks 1 to 3; dataset B uses week 4 only. |
| Which area drives which zone | **Assumed**. Nyarutarama and Gacuriro use their mapped areas. Gisozi and Kagugu/Fawe have none, so each borrows a seeded random unmapped area that has both on and off days. "Listed = supplied all day", switch at 00:00. |
| Leak counts per zone | **Observed** (57 and 37, via the assumed `sim_zone_hint`). Zones with no count get the mean (**assumed**). |
| Burst duration | **Observed** report-to-repair spread (median 6.2 h, quartiles 1.6 and 51 h), **assumed** truncated to 0.5-36 h. |
| Label pipe diameter | **Observed** counts of recorded diameters (mostly 63 to 90 mm). Only a label. |
| Hole sizes | **Assumed**: small 0.05-1 cm2, large 3-12 cm2 (30% large). Leaks sit on block demand nodes only. |
| Burst rate (0.8 per day), start time uniform over 24 h | **Assumed**. 25% of bursts are placed to span a rationing switch-over. |
| Background leakage | **Observed** 260 L/day/connection and 490 L/day/connection use (JICA). Connections per node are **assumed** (node demand / 750 L). Flat demand. |
| Sensor noise (flow 2% + 0.5 m3/h, pressure 0.3 m + 0.2 m bias per sensor, 0.3% dropouts) | **Assumed** |

## How the simulation works

- Rationing: each zone's inlet pipes (the meter lines) are closed and opened with WNTR controls on the day boundaries. A closed pipe stands in for a closed isolation valve.
- Bursts: WNTR leaks (`add_leak`, orifice, Cd 0.75), so leak flow depends on pressure. A burst in a zone that is switched off leaks nothing, and `hours_zone_supplied` says how long the zone was actually supplied.
- The run is cut into 7-day chunks. Each chunk has a 2-day pre-roll that is thrown away, so chunks can run in parallel. Tanks start half full in each chunk, so tank carry-over across chunk edges is approximate.
- Splits: train, val and test are consecutive blocks of days. Events are created inside a split and cut at its end, so no event crosses a split edge. Held-out nodes appear only in the test split (about 30% of test bursts) and in dataset B.

## Known limits

- Each zone's schedule is one representative area. Two zones are borrowed, not mapped.
- Rationing is whole days only, because the WASAC sheets give days, not hours.
- Block pipes are simplified (3 nodes per block), so signals are indicative. Section 2 explains the network.
- Closed zones make the WNTR solver slow. That is why a full run takes a long time. To keep it workable the tank footprint is 16x larger than the real one [assumed], so tank levels move slowly and never hit the top.
- In the rationing runs a burst is invisible while its zone is off. About a third of the events never see supply (`events_never_supplied` in `summary.csv`). Evaluate those separately.
