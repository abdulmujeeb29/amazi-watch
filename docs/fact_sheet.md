# AmaziWatch final presentation: one fact sheet

Use these exact numbers and phrases on the slides, in the demo video and in Q&A. Source: `eval/outputs/table_main.csv` (test days only), `docs/kigali_network.md`, `docs/kigali_simulation.md`, midterm report.

## What we did (say it this way)

> "We rebuilt North-Central Kigali's real water network from JICA's 2022 pipe survey, ran it with WASAC's real rationing schedules and leak records, and tested AmaziWatch on 200 days it had never seen."

| Part | Real or generated |
|---|---|
| Pipe network: Ntora–Remera system, reservoirs, trunk mains, 24 blocks, 22 flow-meter spots | **Real** (JICA survey, Oct 2022). Matches JICA's published pressures within 0.2–0.8 bar (median 9%). |
| Rationing schedules (which days each area gets water) | **Real** (WASAC) |
| Leak counts per zone, report-to-repair times | **Real** (WASAC records, totals only) |
| Hourly sensor readings and the bursts themselves | **Generated** on that network (no public burst-sensor data exists for Kigali) |
| Burst sizes and rate, sensor noise, which WASAC area drives which zone | **Our assumptions** |

Do NOT say: "trained on WASAC data", "validated on WASAC's network", "real sensors". The model learned from readings generated on the real network, driven by WASAC's real schedules.

## Headline numbers (Random Forest, dataset A, 200 test days, 155 bursts)

Rounding rule: one decimal for hours, two for F1, as shown in the demo.

| | Steady supply | Rationing (all bursts) | Rationing (zone had water) |
|---|---|---|---|
| **F1** | **0.79** | 0.48 | 0.73 |
| Simple alarm (fixed threshold) F1 | 0.33 | 0.35 | 0.23 |
| Precision / recall (per hour) | 85% / 74% | 80% / 34% | 79% / 69% |
| False-alarm hours per day | 0.9 (threshold 6.3) | **0.6 (threshold 7.3)** | |
| Right zone when it alerts | 91.5% | 89% | |
| Bursts caught at least once | 88% | 59% (threshold 92%, but 7.3 false-alarm h/day) | 82% |
| Median time to detect | 0.9 h | 1.1 h | |

- **0.79 is the steady-supply F1.** Always say "with steady supply" next to it, and give the rationing pair (0.48 all bursts / 0.73 when the zone had water).
- Hidden bursts: **37%** of rationing bursts (57 of 155) happen entirely while their zone has no water. No sensor can see them.
- Unseen pipe locations: 93% of bursts found (vs 87% at seen locations), steady.
- Small vs large leaks (steady): 85% vs 100% found.
- Second rationing week never seen (dataset B): F1 0.76 steady, 0.46 rationing.
- WASAC median report-to-repair: 6.2 h (not like-for-like with detection time).
- Splits: 120 train / 30 validation / 200 test days. Settings picked on validation only; test used once.

## Why F1 (for Q&A)

A detector fails two ways: false alarms (crews sent for nothing, measured by precision) and missed bursts (water keeps leaking, measured by recall). F1 is high only when both are good. Accuracy would mislead: a model that never alarms looks accurate because most hours have no burst. F1 is per hour (burst vs no burst); we also report zone accuracy, false-alarm hours per day, bursts caught, time to detect, unseen locations, small vs large, and a second rationing week.

## Demo moments (from the model's saved replay, rationing week 24–27 June 2027 on the test days)

| Moment | Numbers |
|---|---|
| Weak alert, Nyarutarama, Thu 11:00 | 50% sure, readings match normal; dismissed, correctly (no burst) |
| Hidden burst, Kagugu/Fawe, Thu 20:00 and Fri afternoon | zone off, no signal |
| Water returns Sat 00:00, flagged by 01:00 | 71% sure, inflow +26.6 m³/h; confirmed; repaired 04:00 |
| Big burst, Gacuriro, Sat 18:00 | 87% sure, flow +60.8 m³/h, pressure −12.7 m; right zone |

## Slide plan (8 slides, every "Suggested content" item from the rubric covered)

**1. Title slide**: *project title, course, group members, institution, date*
- AmaziWatch: AI-based pipe burst detection for Kigali's water network
- 04-655 AI for Engineers, Group 9 (Application domain: water systems)
- Carlos Ngoga, Amos Akogbe, Abdulmujeeb Tiamiyu, Jok Akech Atem Mabior, George Ocran
- Carnegie Mellon University Africa, Kigali · December 2026

**2. Introduction & problem statement**: *background, importance, real-world context, specific problem*
- Background: WASAC produced 85.75 M m³ in FY2025 but billed 53.33 M m³: 37.8% lost to leaks, illegal connections and metering errors [1]. NST2 target: 25% by 2029 [2].
- Real-world context: Kigali rations water; zones are switched off for whole days. Leaks are found from customer reports and surveys [3,4]; WASAC records show a median 6.2 h from report to repair, a third waited over two days [5].
- Specific problem: when a tap runs dry, is it rationing or a burst? Switching zones on and off looks like a burst to a simple alarm, and a burst in a dry zone leaves no signal.

**3. Objectives & research questions**: *main objectives, research questions, expected insights / contributions*
- Objectives: (1) flag a likely burst from flow and pressure sensors within about an hour; (2) name the zone so a crew knows where to go; (3) keep false alarms low enough that engineers trust it.
- RQ1: Can a model detect a burst and name its zone from hourly flow and pressure readings?
- RQ2: Does it still work under Kigali's rationing, when zones switch on and off?
- RQ3: How much better is it than the simple fixed-threshold alarm used today?
- Contribution: first test of burst detection under intermittent supply, on a network rebuilt from Kigali's real pipe survey; an honest measure of what rationing hides (37% of bursts).

**4. Related work / literature review**: *key papers/methods, gaps, justification*
- Rule-based IoT: Rumanzi & Nteziriza's Remera prototype closes a valve when one pipe crosses a fixed limit [3]. One pipe, no location, ML named as next step.
- Benchmarks: LeakDB [6] and BattLeDIM [7]; review splits methods into model-based and data-driven [8]. All assume continuous supply.
- Sensor-based classification: lab testbed datasets [9] need sensors on every pipe, which WASAC does not have.
- Gap: nobody has tested burst detection under rationing.
- Justification: data-driven models (Random Forest [13]) on existing zone meters, tested on a network built from Kigali's own survey and schedules.

**5. Methodology (part 1)**: *data sources, preprocessing, models/frameworks, pipeline overview*
- Data sources: JICA 2022 North-Central Kigali survey (network, 24 blocks, 22 meters; matches JICA pressures within 0.2–0.8 bar); WASAC rationing schedules, leak counts and repair times (totals only); readings generated with EPANET/WNTR [10,11]. Real vs generated table.
- Preprocessing: 15-minute readings → 1-hour windows; gaps filled from the past only; "normal" = training-day median per sensor, hour and supply state; label = burst zone if a burst is active ≥30 of 60 minutes, else "none".
- Frameworks: Python, WNTR/EPANET (hydraulics), pandas, scikit-learn [14].
- Pipeline overview diagram: JICA map + WASAC schedules → hydraulic model → sensor readings → hourly features → model → alert (zone + confidence) → engineer confirms → crew.
- Midterm feedback "How close is this to Kigali?" → answered by rebuilding on JICA's network.

**6. Methodology (part 2)**: *algorithms, architectures, system design diagram, experimental setup*
- Algorithms: fixed pressure-drop threshold (today's approach), logistic regression, decision tree, Random Forest (200 trees, min_samples_leaf 10, balanced) predicting "none" or one of 4 zones in one model.
- Features: each reading vs normal (dev_), change from previous hour (d1_), difference from neighbouring sensors (nb_), zone average deviation (zdev_), hour and rationing schedule. Top RF features are zone inflow deviations from normal.
- System design diagram: sensors → hourly window → features → Random Forest → alert if ≥50% sure → dashboard (map, confidence, reading vs normal charts) → confirm / dismiss → crew dispatch.
- Experimental setup: time-ordered split 120 train / 30 validation / 200 test days; settings picked on validation only, test used once; conditions: steady supply, rationing (all bursts), rationing (zone had water); 155 test bursts; dataset B = a different WASAC rationing week never seen in training.

**7. Results, discussion & demo**: *metrics, graphs, tables, performance comparisons, insights, limitations*
- Metric: F1 per hour (balances false alarms and missed bursts) plus false-alarm hours/day and right-zone rate.
- Table / graph: 4 models × 3 conditions (`fig_model_comparison.png` or `fig_steady_vs_rationing.png`).
- Comparison: steady F1 0.79 vs 0.33; rationing 0.48 vs 0.35 (0.73 when the zone had water); false alarms 0.6 vs 7.3 h/day under rationing; right zone 91.5%.
- Insights: rationing hides 37% of bursts; the model catches them when water returns (~1 h); it finds 93% at pipe locations it never saw.
- Limitations: readings are generated, not live sensors; simplified blocks (3 nodes each); area-to-zone mapping and burst sizes are our assumptions; whole-day rationing only; under rationing it catches 59% of bursts.
- Demo: 1:29 video link (public Drive).

**8. Conclusion, future work & references**: *key findings, recommendations, future improvements, APA/IEEE references*
- Key findings: a Random Forest on existing zone meters beats a simple alarm on both detection and false alarms, and names the right zone; rationing is the main limit, for physical reasons.
- Recommendations for WASAC: flag alerts from zone inlet meters; feed the rationing schedule into the alarm; check zones first in the hour after supply returns.
- Future improvements: pilot on WASAC's live meters; hourly (not daily) rationing data; more sensors per block; pressure-transient features.
- References (IEEE): [1]–[14] from the midterm report, plus the JICA North-Central Kigali survey (2022).

Timing: about 5.5 min of slides + 1.5 min video = 7 min, safe under either rule (Canvas: 7 min talk; Piazza: 7 min + 2 min demo).
