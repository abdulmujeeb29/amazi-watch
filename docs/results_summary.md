# AmaziWatch: results summary (Part 2)

**All results come from a simulated, Kigali-based network. They show feasibility under Kigali-like conditions. They have not been tested on WASAC's live network.**
Numbers are from test days only, in `eval/outputs/` (tables `table_*.md`, figures `fig_*.png`).

## What we built
- **A Kigali-based network.** We traced the Ntora–Remera water system from the JICA preparatory survey (Oct 2022) into a WNTR model: reservoirs, trunk mains, 24 distribution blocks, 22 flow-meter spots. It matches JICA's own 2030 pressures at the six block reservoirs to within 0.2–0.8 bar (`docs/kigali_network.md`).
- **A simulation.** Four zones (Gisozi, Kagugu/Fawe, Gacuriro, Nyarutarama) are switched on and off following WASAC rationing schedules. Bursts are small and large, in any zone and at any time. Sensors sit at the JICA meter spots and have noise. Dataset A has 200 test days (155 bursts). Dataset B uses a different rationing week, for testing only (120 test days, 100 bursts).
- **Alarms.** The old way (a fixed pressure-drop threshold), logistic regression, a decision tree, and a Random Forest that gives "burst or not" and "which zone" in one model.
- **A demo** (`demo/app.py`) that replays simulated hours, raises alerts with the zone, confidence and sensor readings, and lets a technician confirm or dismiss them.

## Headline results (one window = one hour)

| | Steady supply | Rationing |
|---|---|---|
| Random Forest: F1 | 0.79 | 0.48 |
| Random Forest: precision / recall | 85% / 74% | 80% / 34% |
| Random Forest: false-alarm hours per day | 0.86 | 0.58 |
| Fixed threshold: F1 | 0.33 | 0.35 |
| Fixed threshold: false-alarm hours per day | 6.31 | 7.33 |

- **Random Forest vs threshold.** The Random Forest has far fewer false alarms in both conditions. Under steady supply it also finds more (F1 0.79 against 0.33). When the right zone is flagged, it is correct 91% of the time (steady) and 89% (rationing).
- **Steady vs rationing.** Rationing hurts the Random Forest's recall (74% to 34%). Part of this is physical: a burst in a zone that is switched off leaves no signal. Counting only hours when the burst zone had water, recall is 69% and F1 is 0.73 (`A_rationing_visible`). The threshold alarm is confused by zones switching on and off, which looks like a burst to it.
- **Per zone** (`table_per_zone.md`). Steady-supply event recall for the Random Forest is 86% Gisozi, 90% Kagugu/Fawe, 88% Gacuriro, 91% Nyarutarama. Under rationing it is 55%, 54%, 64% and 64%. Nyarutarama is the smallest zone and has the lowest zone precision (54% steady).
- **Unseen locations** (`table_unseen_locations.md`). In steady supply the Random Forest finds 93% of bursts at nodes that never burst in training, against 87% at nodes that did. The model is not memorising places.
- **Second rationing week** (dataset B, never seen). Random Forest F1 is 0.76 steady and 0.46 rationing, close to dataset A (0.79 and 0.48).
- **Speed.** Median time to detect is 0.9 h (steady) and 1.1 h (rationing) after the burst starts. WASAC's median from leak report to repair is 6.2 h. These are different things, so this is a rough yardstick only (`table_hours_vs_wasac.md`).
- **Small vs large leaks** (steady). 85% of small and 100% of large leaks are found.

## Part 1 vs Part 2 (`table_part1_vs_part2.md`)
Part 1 used the European L-Town network (50 test days, large bursts). Part 2 is harder: Kigali-based, 200 test days, and small leaks included.

| | Part 1 detection | Part 2 detection | Part 1 false alarms | Part 2 false alarms |
|---|---|---|---|---|
| Random Forest, steady | 91% | 74% | 0.4% | 4.9% |
| Random Forest, rationing | 85% | 34% | 2.0% | 3.3% |
| Threshold, steady | 55% | 38% | 17% | 36.3% |
| Threshold, rationing | 65% | 44% | 46% | 42.2% |

The ranking is the same as in Part 1 (Random Forest beats threshold), but the numbers are lower and we no longer claim 85–91% detection. Part 1 and Part 2 may define false alarms slightly differently.

## Limitations
- **Simulated.** No result here comes from real sensors or real bursts. Burst sizes and rate, sensor noise and the schedule-to-zone mapping are our assumptions.
- **Simplified network.** Pipe lengths are read off maps, each block has 3 nodes, and in-block pipes are ours.
- **Report times are not burst times.** WASAC records say when a leak was reported and fixed, not when it started. The 6.2 h comparison is not like-for-like.
- **Area-to-zone mapping is our assumption.** We matched WASAC rationing areas to JICA zones ourselves.
- **Rationing recall is low** because hidden bursts cannot be seen, and we tuned nothing on test days.
- The demo window is hand-picked to show the idea; use the tables for real numbers.

## Sources
- JICA, *Preparatory Survey for North-Central Kigali* (Ntora–Remera water system), Oct 2022: network, heights, flows, meter spots.
- JICA, *KAIZEN project brief note*, July 2025: WASAC's leak-reduction work, background.
- WASAC rationing schedules and leak records (private; only totals are used).
