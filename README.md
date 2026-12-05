# AmaziWatch: AI burst detection for Kigali's water network

**Group 9 · 04-655 A: AI for Engineers · Fall 2026**

AmaziWatch watches pressure and flow sensors in a water network and raises an alert when a pipe bursts,
saying **which zone** it is in and **how confident** it is. The hard part in Kigali is rationing: zones
are switched on and off on a schedule, and a simple alarm mistakes those switch-overs for bursts.
A technician confirms or dismisses every alert. Nothing is shut off automatically.

> All results come from a **simulated, Kigali-based network**, not WASAC's live network. They show
> **feasibility under Kigali-like conditions**. They are not a validation on the real system.

---

## What we built

| Step | What | Where |
|---|---|---|
| 1. Data | Took the JICA numbers (reservoirs, block altitudes, pipes, meters, demand) into small tables. Cleaned WASAC's rationing schedules (4 weeks, 37 areas). Summarised WASAC's 94 leak records (totals only). | `data_prep/`, `data/jica/` |
| 2. Network | A simplified Ntora–Remera network in WNTR (EPANET), built from the JICA North-Central Kigali survey (2022). It has 4 zones (Gisozi, Kagugu/Fawe, Gacuriro, Nyarutarama), real elevations and pipe sizes, pressure-dependent demand, and sensors at JICA's planned meter spots. Checked against JICA's own pressures and flows. | `sim/build_kigali_network.py`, `docs/kigali_network.md` |
| 3. Simulation | Months of 15-minute sensor readings, with zones switched on and off by WASAC's rationing schedules, small and large bursts, background leakage and sensor noise. Dataset A: 350 days (train / validation / test). Dataset B: a different rationing week, used for testing only. 15 burst locations never appear in training. | `sim/run_kigali_sim.py`, `docs/kigali_simulation.md` |
| 4. AI + metrics | 1-hour windows with features (averages, drops, change from normal, differences between neighbouring sensors). Split by whole days in time order, with an automatic leakage check. Four models: fixed-threshold alarm (the old way), logistic regression, decision tree and **Random Forest** (our model). | `features/`, `ml/`, `eval/outputs/` |
| 5. Demo | A simple Streamlit app. It replays test days, raises alerts with zone, confidence and the sensor readings behind them, and lets the technician Confirm or Dismiss, keeping a tally. | `demo/app.py` |
| 6. Report material | A results summary, a slide outline and a response to the midterm feedback. | `docs/` |

---

## Results

Test days only: 200 days in dataset A, with 155 bursts.

| Model | Supply | F1 | False-alarm hours / day | Right zone | Median hours to detect |
|---|---|---|---|---|---|
| **Random Forest** | Steady | **0.79** | **0.86** | **91%** | 0.9 |
| **Random Forest** | Rationing (all bursts) | 0.48 | **0.58** | 89% | 1.1 |
| **Random Forest** | Rationing (only bursts whose zone had water) | **0.73** | 0.58 | 94% | 1.2 |
| Fixed threshold | Steady | 0.33 | 6.31 | 34% | 0.9 |
| Fixed threshold | Rationing (all bursts) | 0.35 | 7.33 | 28% | 1.0 |
| Decision tree | Steady / Rationing | 0.68 / 0.52 | 3.49 / 1.82 | 85% / 76% | 0.8 / 1.1 |
| Logistic regression | Steady / Rationing | 0.61 / 0.48 | 6.03 / 3.89 | 82% / 69% | 0.7 / 1.2 |

**Highlights**
- **Random Forest vs threshold:** about 7–13× fewer false alarms, and it names the right zone about 90% of the time against about 30%.
- **Why two rationing numbers:** about 37% of rationing bursts happen while their zone is switched off, so no water flows and the sensors can't see them. Counting only bursts whose zone had water, F1 rises from 0.48 to 0.73.
- **Second rationing week, never seen in training:** F1 is 0.76 steady, and 0.46 under rationing (0.72 counting only bursts whose zone had water). That's close to dataset A, so the model isn't tied to one schedule.
- **Unseen burst locations:** 93% of bursts on pipes that never burst in training are found, under steady supply.
- **Leak size (steady supply):** all large bursts and 85% of small leaks are found.
- **Speed:** bursts are flagged about 1 hour after they start. For comparison, WASAC's median time from leak report to repair is 6.2 h. That's a rough yardstick, not like-for-like.

Full tables and figures are in [`eval/outputs/`](eval/outputs/README.md): per zone, rationing and a burst together, unseen locations, small vs large leaks, top features, Part 1 (L-Town) vs Part 2, and what the Random Forest misses.
Plain-English summary: [`docs/results_summary.md`](docs/results_summary.md).

---

## Data sources

| Source | What we used | Notes |
|---|---|---|
| **WASAC** (Remera branch) | 4 weekly rationing schedules (who gets water on which day), and 94 leak records (location, pipe size, cause, time to repair) | Private, academic use only. **Never committed.** Only totals and medians appear in this repo. |
| **JICA**, *Preparatory Survey on the Project for Improvement of Water Supply Services in North-Central Kigali* (Oct 2022) | Reservoir levels, block altitudes, pipe diameters, demand, design rules, meter locations, computed pressures and flows | The PDF stays local (`data/jica/raw/`, git-ignored). The extracted tables in `data/jica/` cite their page numbers. |
| **JICA** KAIZEN brief note (July 2025) | Context on WASAC's NRW work | |

---

## How to run

You need Python 3.12, plus the WASAC files in `data/wasac/` and the JICA PDF in `data/jica/raw/`, both from the
team Drive.

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt

bash orchestrator/steps/01.sh   # data prep (JICA tables, rationing, leak totals)
bash orchestrator/steps/02.sh   # build and check the Kigali network
bash orchestrator/steps/03.sh   # simulation: slow (~45 min), runs once, then reused
bash orchestrator/steps/04.sh   # features, splits, 4 models, metrics -> eval/outputs/

.venv/bin/streamlit run demo/app.py   # the demo
```

The big simulated readings and feature tables are not in Git, so on a fresh clone you run steps 1–4 once
before the demo. Random seeds are fixed, so a rerun gives the same numbers.

The `orchestrator/` folder holds the script we used to build Part 2 step by step. Each step was checked by
automatic tests and a separate reviewer before moving on (`orchestrator/run.sh`, prompts in `PROMPTS.md`).

---

## Repo layout

```
data_prep/        clean WASAC data, extract JICA tables, map areas to zones
data/jica/        small JICA tables (+ raw/ PDF, git-ignored)
data/wasac/       README only (the data itself is never committed)
data/simulated/   small event/supply tables (big readings git-ignored)
sim/              Kigali network (.inp), network checks, simulator + config
features/         1-hour windows, labels, split leakage check
ml/               train the 4 models, metrics, predict helper for the demo
models/           saved Random Forest
eval/outputs/     metrics.csv, tables (.md/.csv), figures
demo/             Streamlit app
docs/             network + simulation notes, results summary, slides outline, response to evaluator
orchestrator/     step scripts, checks, reviewer prompt
```

---

## Limitations

- **Simulated:** the network is simplified and traced by hand from JICA maps, so lengths and some tank levels are estimates (marked "approx" or "assumed").
- **Zone mapping:** which WASAC rationing area belongs to which zone is our own assumption. The team still needs to review `data/jica/area_to_zone_review.csv`.
- **Leak locations:** all 94 WASAC leaks are in Kimironko sector, just outside the four JICA blocks. They set the burst mix (sizes, durations), not exact locations.
- **Leak times:** WASAC report times are office logging times, not when the pipe broke.
- **Next step:** testing on WASAC's live sensor data is future work.

## Repo rules

- Never commit WASAC data or paste individual records anywhere. Totals and medians only.
- Fixed random seeds. Never tune anything on test days.
- Don't commit large generated files: regenerate them with the step scripts.
