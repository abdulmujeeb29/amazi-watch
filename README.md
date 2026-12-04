# AmaziWatch: AI-Based Pipe Burst Detection for Kigali's Water Network

**04-655 A: AI for Engineers, Fall 2026 · Group 9 (Water Systems)**
Carlos Ngoga · Amos Akogbe · Abdulmujeeb Tiamiyu · Jok Akech Atem Mabior · George Ocran

AmaziWatch reads pressure and flow sensors and flags a likely pipe burst. It also names the zone the burst is in, so a WASAC technician can respond sooner. The model has to tell real bursts apart from the pressure swings caused by Kigali's water rationing.

**In short:**
- **Part 1** is what we did up to the midterm, on a borrowed European test network (L-Town).
- **Part 2** starts over on a network built from real Kigali data (WASAC + JICA). All new work happens in Part 2.

---

# Part 1: What we did up to the midterm (Weeks 8–12)

## The data we had

- **WASAC leak records:** 94 leak repairs in Kimironko sector. We used them to decide which zones get more bursts.
- **WASAC rationing schedules:** which Remera areas get water on which days. We used them to set how many days a week each zone gets water.
- **No real map of Kigali's pipes.** So we borrowed **L-Town**, a European test network from the BattLeDIM benchmark, and made it a bit more Kigali-like ourselves.

## What we built

1. **Simulation:** L-Town in WNTR (Python EPANET), split into 4 made-up zones (A–D) at heights from −8 to +18 m.
2. **Rationing:** zone A always has water; B gets it 5 days a week, C 3 days, D 2 days.
3. **Bursts:** on 65% of days, 4–15 L/s, placed by zone using the WASAC leak records.
4. **Data:** 160 days at 15-minute steps, with noise, cut into 1-hour windows. Split by whole days in time order: 90 train / 20 validation / 50 test.
5. **Models:** a fixed-threshold alarm (the "old way") and a Random Forest that detects the burst and names the zone.

## Results (50 test days)

| Model | Supply | Detection | False alarms | Zone accuracy | Hours to detect |
|---|---|---|---|---|---|
| Fixed threshold | Steady | 55% | 17% | 47% | 3.1 |
| Fixed threshold | Rationing | 65% | 46% | 22% | 2.0 |
| Random Forest | Steady | 91% | 0.4% | 86% | 0.5 |
| Random Forest | Rationing | 85% | 2.0% | 86% | 0.7 |

With rationing switched on, the threshold alarm's false alarms almost triple. The Random Forest keeps them at 2%.

## Why we're not stopping here

The midterm evaluator's main point: **"How close is this to Kigali?"** L-Town is a European network with about 26 m of height difference. Kigali is built on hills with about 200 m of height difference, and its pipes, zones and rationing all look different. So the Part 1 results are a good proof of concept, but they don't show the idea works on a network like Kigali's.

## ✅ Done in Part 1

- [x] Proposal submitted
- [x] WASAC data received and cleaned (leak records + rationing schedules)
- [x] EDA: reports by hour, time to repair, days with water per area (Figure 1)
- [x] L-Town simulated in WNTR with zones, rationing and bursts (160 days)
- [x] Features, time-ordered split, threshold alarm, Random Forest
- [x] Threshold vs Random Forest under steady supply and rationing (Table 2)
- [x] Midterm report and presentation

---

# Part 2: Starting over on a Kigali-based network (Weeks 13–15)

**The idea:** instead of guessing what Kigali looks like, we build the simulation from two real sources: **WASAC's data** and **JICA's engineering report** on Kigali's pipes. Then we redo everything (simulation, AI, evaluation, demo) on that network.

## Source 1: WASAC data (what Kigali's water service actually does)

**What it is:** files from WASAC's Remera branch. They're private: report only totals, counts and medians, never single records (see [`data/wasac/README.md`](data/wasac/README.md)).
- 94 leak repair records, Kimironko sector, Oct–Nov 2026
- Rationing schedules for 4 weeks (July–Aug 2026), listing which of about 39 Remera areas get water each day

**What we get from it:**

| From WASAC | How we use it |
|---|---|
| Which areas get water on which days | The **rationing pattern** for each zone in the simulation |
| Where leaks happen (Kibagabaga, Bibare, Nyagatovu cells) | **Where to place bursts** |
| Pipe sizes in the leak records (mostly small 63–90 mm PVC pipes) | **How big bursts should be**: include small leaks, not only big bursts |
| Time from report to repair (median about 6 hours) | A **real baseline**: how long a leak goes on today, to compare with our detection time |
| 4 different weeks of schedules | **Train on one week's rationing, test on another** |

**Watch out:**
- The report times are office hours (6 am to 3 pm, no Saturdays). That's when leaks were *logged*, not when pipes broke, so don't use them as burst start times.
- In some files the dates inside the sheet don't match the sheet name. Check the dates in the day headers.

## Source 2: JICA report (the map of Kigali's pipes)

**What it is:** JICA (the Japan International Cooperation Agency) works with WASAC on Kigali's water. Two of its documents are useful (get them from the team Drive):
- **Preparatory Survey for North-Central Kigali (Oct 2022):** a full engineering study of the **Ntora–Remera water system**, with maps, pipe sizes, heights and a hydraulic model. **This is our main source.**
- **KAIZEN project brief note (July 2025):** WASAC's leak-reduction work. Useful background for the report.

**What we get from it:**

| From JICA | How we use it |
|---|---|
| Reservoirs and their heights (Ntora at 1,564 m, Masoro at 1,523 m, Gacuriro, Kagugu, Batsinda, Nyarutarama…) | The **water sources** in our network |
| Main pipe routes and sizes (400–600 mm mains, 160–355 mm distribution pipes) | The **pipes** in our network |
| 4 large areas split into 24 blocks, each with a height range (1,371–1,570 m) | Our **zones** become real places: **Gisozi, Kagugu/Fawe, Gacuriro, Nyarutarama** |
| Water use at each point (m³/day) and daily totals (about 12,000 m³/day) | **How much water** each zone uses |
| Expected pressures (about 0.5–11 bar) and design rules (max 100 m, min 10 m of pressure) | A **check** that our simulation looks right |
| 20 flow meters planned at the entry of each block | **Where our sensors go**: the same places WASAC plans to measure |
| Leakage about 33%, about 260 L per connection per day | **Background leakage** in the simulation |

**Why this matters:** our sensors sit where WASAC actually plans to put meters, our zones are real neighbourhoods, and the hills are real. The overlap helps too: Nyarutarama, Bibare and Kibagabaga appear in the JICA network, the WASAC rationing schedules and the leak records.

**Limitation:** JICA gives us maps and tables, not a ready-made EPANET file. We trace the main pipes and reservoirs by hand (about 25 points) and simplify the small pipes. We say this openly in the report.

## How we put it together: EPANET (via WNTR)

```
JICA report  ──► network: reservoirs, pipes, heights, zones, sensor spots
WASAC data   ──► rationing pattern per zone + where and how big bursts are
                         │
                         ▼
          EPANET / WNTR simulation (normal days, rationing days, bursts)
                         │
                         ▼
     sensor readings ──► AI model ──► "burst in Gacuriro, 87% sure"
                                              │
                                              ▼
                                technician confirms / dismisses
```

## 🔲 Part 2 to-do list

Put your name next to anything you pick up. **[F]** = asked for in the midterm feedback.

### Week 13: Data, network, simulation

**Step 1: Get the data ready**
- [ ] Pull the numbers we need from the JICA report into one table (reservoirs, heights, pipes, demands, block list, meter spots) → `data/jica/network_inputs.csv` — _owner:_
- [ ] Map WASAC rationing areas to JICA zones (which area belongs to which zone) — _owner:_
- [ ] Fix the WASAC sheet dates and area spellings; update `data/wasac/README.md` — _owner:_
- [ ] Summarise the leak records: leaks per zone, pipe sizes, causes (totals only) — _owner:_

**Step 2: Build the Kigali network in WNTR**
- [ ] Trace the Ntora–Remera network from the JICA maps into a WNTR/EPANET model (`sim/kigali_network.inp`) — _owner:_
- [ ] Check it against JICA: pressures and flows should be close to the report's numbers — _owner:_
- [ ] **[F]** Write down how close it is to Kigali and what we simplified — _owner:_

**Step 3: Simulate**
- [ ] Rationing: switch zones on and off following the WASAC schedules — _owner:_
- [ ] **[F]** Bursts: more of them and more varied (small and large, every zone, any time of day); bursts can end before midnight — _owner:_
- [ ] Sensors at the JICA flow-meter spots, plus realistic noise — _owner:_
- [ ] Run it: steady supply and rationing, enough days for at least about 100 test bursts — _owner:_
- [ ] **[F]** A second dataset using a **different WASAC rationing week**, for testing only — _owner:_

### Week 14: AI, evaluation, demo

**Step 4: Train the models**
- [ ] Features and the time-ordered train / validation / test split (same rules as Part 1) — _owner:_
- [ ] Fixed-threshold alarm (the old way) — _owner:_
- [ ] **[F]** Simpler AI models: logistic regression and a single decision tree — _owner:_
- [ ] Random Forest (detection + zone in one model), with class weighting for small zones — _owner:_

**Step 5: Evaluate**
- [ ] **[F]** Precision, recall, F1, false alarms, hours to detect, zone accuracy for every model — _owner:_
- [ ] **[F]** Results for each zone separately — _owner:_
- [ ] **[F]** Results for hours when rationing and a burst happen at the same time — _owner:_
- [ ] Sensitivity: more noise, smaller leaks, fewer sensors — _owner:_
- [ ] Feature importance and error analysis (what the model misses, and why) — _owner:_
- [ ] Compare with Part 1: L-Town results vs Kigali results — _owner:_
- [ ] Hours to detect vs WASAC's current time from report to repair — _owner:_

**Step 6: Demo**
- [ ] **[F]** Alert demo on the Kigali network: replays simulated data and shows the event, zone, confidence and the sensor readings behind each alert. The technician can **confirm** or **dismiss** it. — _owner: Abdulmujeeb_
- [ ] Whole pipeline runs from one command (data → sim → train → eval) — _owner:_

**Ongoing**
- [ ] **[F]** Ask WASAC Remera for real bulk meter or reservoir readings, to check the simulation — _owner:_

### Week 15: Report and presentation

- [ ] Final report: Part 1 vs Part 2, new metrics, per-zone tables, limitations; cite both JICA documents — _owner: Carlos +_
- [ ] Respond to the evaluator: point to the new results and to Table 2 — _owner:_
- [ ] Slides — _owner:_
- [ ] Final presentation — _all_

---

## Repo layout

```
amazi-watch/
├── README.md               ← you are here
├── .gitignore
├── data/
│   ├── wasac/              ← real WASAC data, git-ignored (see data/wasac/README.md)
│   ├── jica/               ← numbers taken from the JICA report (small tables, OK to commit)
│   └── simulated/          ← generated sensor data, git-ignored (regenerate it)
├── sim/                    ← WNTR simulation: Kigali network (Part 2), L-Town (Part 1)
├── models/                 ← threshold alarm, logistic regression, decision tree, Random Forest
├── eval/                   ← metrics, tables, figures
├── demo/                   ← alert demo (confirm / dismiss)
└── report/                 ← LaTeX for the final report
```

> Folder names are a proposal. Move your existing code into them, or update this tree to match.

## Getting the data

- **WASAC data:** shared for academic use only, and we report aggregated results only. **Never commit it.** Get it from the team Drive and follow [`data/wasac/README.md`](data/wasac/README.md).
- **JICA reports:** get the PDFs from the team Drive (too big for Git). Only commit the small tables we take from them.
- **Simulated data:** regenerate it locally with the scripts in `sim/`.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install wntr scikit-learn pandas numpy matplotlib openpyxl
```

<!-- TODO: add the actual run commands once the scripts exist -->

## Rules for the repo

- Never commit WASAC data or paste individual records anywhere. Aggregated figures only.
- Don't commit large generated CSVs or the JICA PDFs. Commit the scripts and settings that produce the outputs.
- Fix random seeds so everyone gets the same numbers.
- Don't tune thresholds or model settings on test days.
