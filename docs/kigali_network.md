# The Kigali network: how close is it to Kigali?

This answers the midterm evaluator's main question: **"How close is this to Kigali?"**

Short answer: the network is **built from the JICA report on the real Ntora–Remera system**: its reservoirs and their levels, the trunk mains and their sizes, the 24 distribution blocks and their altitudes, the 22 flow-meter locations, the measured daily flows, and the design rules. Under JICA's own 2030 max-day conditions, our model gives the same pressures at the six block reservoirs to within **0.2–0.8 bar** (median 9%), and the same gravity flow into Masoro to within 9%. It is still a **simplified, Kigali-based network, not WASAC's live network**: pipe lengths are measured off a map, each block has 3 nodes instead of hundreds of streets, and some levels and all in-block pipes are our own assumptions. So results on it show **feasibility under Kigali-like conditions**. They are not validated on WASAC's network.

![Network sketch](kigali_network.png)

*Schematic. The trunk positions follow JICA Fig 2-2.6; the block nodes are just spread out under their supply so they are easy to see.*

## Files

| File | What it is |
|---|---|
| `sim/build_kigali_network.py` | Builds the model from `data/jica/*.csv` and writes the files below |
| `sim/kigali_network.inp` | EPANET/WNTR model: 24 h, 15-min steps, pressure-dependent demand (PDD) |
| `sim/kigali_zones.csv` | Node → zone (`Gisozi`, `Kagugu/Fawe`, `Gacuriro`, `Nyarutarama`, `trunk`, `outside`), block, elevation and **where the elevation comes from**, base demand |
| `sim/kigali_sensors.csv` | 22 flow sensors (at the JICA meters) and 24 pressure sensors (one per block) |
| `sim/kigali_pipes.csv` | Every pipe and valve: diameter, length, material, `value_type`, note |
| `sim/validate_kigali_network.py` | Runs the checks below and writes `sim/kigali_validation.csv`, this doc's tables and the sketch |

Rebuild everything: `bash orchestrator/steps/02.sh`.

## Sources

JICA, *Preparatory Survey on the Project for Improvement of Water Supply Services in North-Central Kigali*, Final Report, Oct 2022 (PDF page numbers):
- p.112–113: Tables 2-1.2, 2-2.1, 2-2.2 (flows, leakage). p.116 and Fig 2-2.3 on p.118: Ntora, North Ring, Masoro.
- p.121–124: block rules and Table 2-2.8 (24 blocks, altitudes). p.122: Table 2-2.7 (Kagugu and Batsinda tanks) and inflow control.
- p.128–129: Table 2-2.12 and **Fig 2-2.6** (pipeline model, diameters). p.130: **Fig 2-2.7** (max-day flows) and **Fig 2-2.8** (pressures).
- p.135: **Fig 2-2.10** (block schematic, meters M1–M18, PRVs, PBCs). p.144: Fig 2-2.11 (block plan).

No WASAC data is used in this section.

## What we copied from JICA (observed)

| Item | Value | Source |
|---|---|---|
| Ntora reservoir site elevation | 1,564 m | text p.116 |
| Kagugu elevated tank LWL, capacity | 1,496 m, 500 m³ | Table 2-2.7 |
| Batsinda reservoir LWL, capacity | 1,493 m, 1,000 m³ | Table 2-2.7 |
| Masoro site elevation | 1,523 m | text p.116 |
| 24 blocks: large block, supply source, altitude range (1,371–1,570 m) | mid-altitude used for each block's mid node | Table 2-2.8 |
| Line A DN400 DI (Gisozi → Kacyiru), Line B DN500 DI (→ Nyarutarama), North Ring DN500–600 | | Table 2-2.1 note, Fig 2-2.6 |
| Block topology: which reservoir, PRV or PBC feeds which block; which meter measures which block | | Fig 2-2.10 |
| 22 flow meters (M1–M18 + Line A out/end, Line B out, Kibagabaga) and their diameters | our flow sensors | Fig 2-2.10 |
| Measured daily flow 2022: Line A 3,283, Line B 8,670 m³/day (11,950 total) | present-day demand | Table 2-2.1 |
| Hazen-Williams C = 110, peak factor 1.6, leakage share 32.7% | | Table 2-2.12, Table 2-2.2 |
| Design rules: min 10 m at peak hour, max 100 m static | PDD required pressure, checks | p.121 |
| Block-reservoir inflow controlled by ball tap / level valve | modelled with a flow-control valve | p.122 |
| 8-hour storage design guideline | sizes tanks with no printed capacity | p.122 |

## What we read off JICA maps (approx)

| Item | How |
|---|---|
| Trunk routes and lengths | Traced on Fig 2-2.6 with its 4 km scale bar, plus about 10–15% for bends. Line A 4.1 km, Line B Ntora → Remera 9.9 km, Batsinda branch 1.7 km, Kibagabaga branch 2.6 km. Every trunk pipe is `approx (map)` in `kigali_pipes.csv`. |
| North Ring | Chainages from the Fig 2-2.3 profile: Bumbogo offtake at 12.8 km (ground ≈1,470 m), Masoro at 17.75 km. |
| Ntora water level 1,568 m, Masoro 1,528 m | Where the hydraulic-grade line starts and ends on Fig 2-2.3. Site elevations are 1,564 and 1,523 m. |
| 2030 node demands and pipe flows | Fig 2-2.7 labels (from `demands.csv`) |
| Pressure targets | Fig 2-2.8 labels |
| Node positions (x, y in km) | Fig 2-2.6. Block positions are schematic only. |

## What we simplified

1. **Blocks are 3 nodes, not street networks.** Each of the 24 blocks has a high, mid and low junction in a chain (`<block>_hi → _mid → _lo`). The mid node is at JICA's mid-altitude. The other two are a quarter of the block's altitude range above and below, so every block still has the hill in it. JICA's model has 63 km of mains and 88 km of branches (Table 2-2.9). Ours has about 50 km of in-block pipe.
2. **Pipes outside the 4 blocks are lumped.** Kacyiru (end of Line A), Kininya4, Kibagabaga and Remera/Golf 8 are single demand nodes. Their demands are the Fig 2-2.7 labels plus whatever flow carries on past them, so the trunk mains carry the right flow. The Amakawa branch is left out (it shares no pipe with our blocks).
3. **The North Ring is one pipe chain**: Ntora → (600 mm) → a Nduba + Bumbogo offtake node → (500 mm) → Masoro. Nduba's demand is lumped at the Bumbogo offtake, because Nduba sits in a valley 121 m below Ntora and is pumped onwards. The North Ring is a separate system (p.116) and does not affect the 4 zones, because Ntora is a fixed-head source.
4. **Ntora elevated tank** (pumped from Ntora) is a fixed-head reservoir. We model no pump.
5. **PBCs are PRVs.** A pressure-break chamber is modelled as a PRV that holds the chamber's water level.
6. **Steady reservoir levels at Ntora and Masoro** (fixed head). Block tanks do fill and empty during the day.

## What we assumed (our engineering choices)

| Assumption | Value | Why |
|---|---|---|
| Levels of Fawe, Gacuriro, Nyarutarama reservoirs and Ntora elevated tank | 1,480 / 1,500 / 1,493 / 1,592 m | Not printed by JICA. Section 1's rule: top of blocks fed + 25 m, capped at 100 m static |
| PRV / PBC heads | highest junction behind it + 25 m, capped so the lowest junction sees at most 100 m | Same rule as above |
| Tank depth, starting level | 5 m, half full | Typical |
| Capacity of Fawe, Gacuriro, Nyarutarama tanks | 217 / 745 / 380 m³ | JICA's 8-hour guideline applied to today's demand |
| How demand is split between blocks | A JICA demand node's value is split **equally** between the blocks it feeds | JICA gives no per-block split |
| Present-day demand | 2030 map demands scaled to the 2022 measured flows, separately for Line A (×0.74) and Line B (×0.37) | Gives exactly the measured 3,283 + 8,670 m³/day |
| Outside nodes today | 2030 values × 0.43 (today's target-area flow / 2030 map total) | No present-day figure in JICA |
| Outside-node ground levels | Set so our 2030 pressure equals the Fig 2-2.8 label, capped so static pressure ≤ 100 m | JICA prints no ground levels. These nodes are **calibrated, not checked** |
| In-block pipes | main 500 m × 200 mm, then 2 × 1,000 m × 160 mm, HDPE, C = 110 | JICA: distribution mains HDPE 160–355 mm |
| Daily pattern | Hourly, morning peak at 07:00 and evening peak at 19:00, night low. Scaled so total flow peaks at JICA's 1.6 | Shape assumed, peak factor observed |
| Leakage | 32.7% of each junction's demand, flat over the day, in a separate `leakage` demand category | Share observed (Table 2-2.2); flat shape assumed |
| PDD | full demand at ≥ 10 m, none at 0 m, exponent 0.5 | 10 m = JICA min pressure |
| Sensors | Flow on the pipe carrying each JICA meter. Pressure at each block's mid node | Meter spots observed; pressure spots assumed |
| R-N2E | behind meter M18 | No meter listed for it, but Fig 2-2.10 draws its pipe leaving after M18 |

## How close we got (validation)

Two runs. **Run 1** is the `.inp` file itself, the present-day model that Sections 3–7 use. **Run 2** puts JICA's 2030 max-day demands on the same network and solves it the way JICA did (steady, demand-driven), so its pressures and flows can be compared with Fig 2-2.7 and Fig 2-2.8.

What each "Type" means:
- **independent**: a real test. We did not use the JICA number to build that part of the model.
- **set from JICA (check)**: we built the demands from this number. The row only confirms the model delivers it.
- **by construction**: the flow follows from the demands we placed (mass balance). It shows the network is wired correctly, not that the pipes are right.
- **calibrated**: we used this number to set an unknown elevation, so it is not a test.

<!-- VALIDATION START (written by sim/validate_kigali_network.py, do not edit by hand) -->
**Run 1: present day** (`sim/kigali_network.inp`, 24 h, pressure-dependent demand)

| Check | Ours | JICA | Unit | % diff | OK? | Type | JICA source |
|---|---|---|---|---|---|---|---|
| Gisozi (LineA_out - LineA_end + M1) | 3,283 | 3,283 | m3/day | +0.0% | - | set from JICA (check) | Table 2-2.1, PDF p.113 (2022 measured) |
| Line B to its blocks (LineB_out - Kibagabaga - B5) | 8,670 | 8,670 | m3/day | +0.0% | - | set from JICA (check) | Table 2-2.1, PDF p.113 (2022 measured) |
| Whole target area | 11,953 | 11,950 | m3/day | +0.0% | - | set from JICA (check) | Table 2-2.1, PDF p.113 (2022 measured) |
| Whole target area vs 2021 average baseline | 11,953 | 12,000 | m3/day | -0.4% | - | set from JICA (check) | Table 2-1.2, PDF p.112 |
| Demand delivered under pressure-dependent demand | 100.0 | 100.0 | % | +0.0% | - | independent | full supply expected (JICA: >= 10 m everywhere) |
| Peak factor of block inflow (max hour / mean) | 1.60 | 1.60 | - | -0.0% | - | set from JICA (check) | Table 2-2.12, PDF p.128 |
| Lowest pressure at a demand junction (K-K1_hi) | 2.22 | 0.50 | bar | - | yes | range check | Fig 2-2.8 lowest label |
| Highest pressure at a demand junction (K-Gi5_lo) | 9.19 | 11.10 | bar | - | yes | range check | Fig 2-2.8 highest label |
| Lowest pressure at any junction (J_A0) | 0.37 | 0.50 | bar | - | yes | range check | Fig 2-2.8 lowest label |
| Highest pressure at any junction (J_Kacyiru) | 9.79 | 11.10 | bar | - | yes | range check | Fig 2-2.8 highest label |
| Demand junctions below 10 m at peak hour (07:00) | 0 | 0 | count | - | yes | design rule | min dynamic pressure 10 m, PDF p.121 |
| Demand junctions above 100 m (any time) | 0 | 0 | count | - | yes | design rule | max static pressure 100 m, PDF p.121 |
| Lowest tank level over the day | 2.15 | - | m | - | yes | sanity | tanks are 5 m deep (assumed); must not empty |

**Run 2: JICA 2030 max-day conditions** (same network, JICA's Fig 2-2.7 demands, steady, demand-driven)

| Check | Ours | JICA | Unit | % diff | OK? | Type | JICA source |
|---|---|---|---|---|---|---|---|
| Pressure at Gisozi-Middle & Low SR | 4.79 | 4.00 | bar | +19.7% | - | independent | Fig 2-2.8, PDF p.130 |
| Pressure at Fawe SR | 7.29 | 6.90 | bar | +5.7% | - | independent | Fig 2-2.8, PDF p.130 |
| Pressure at Kagugu SR | 5.14 | 4.60 | bar | +11.8% | - | independent | Fig 2-2.8, PDF p.130 |
| Pressure at Batsinda SR | 4.15 | 3.90 | bar | +6.4% | - | independent | Fig 2-2.8, PDF p.130 |
| Pressure at Gacuriro SR/ET | 3.88 | 3.70 | bar | +5.0% | - | independent | Fig 2-2.8, PDF p.130 |
| Pressure at Nyarutarama SR | 4.45 | 5.00 | bar | -11.0% | - | independent | Fig 2-2.8, PDF p.130 |
| Pressure at Kacyiru supply area (outside) | 8.83 | 10.70 | bar | -17.5% | - | calibrated, capped at 100 m static | Fig 2-2.8, PDF p.130 |
| Pressure at Kininya4 (outside) | 6.30 | 11.10 | bar | -43.3% | - | calibrated, capped at 100 m static | Fig 2-2.8, PDF p.130 |
| Pressure at Kibagabaga SR (outside) | 1.60 | 1.60 | bar | +0.2% | - | calibrated | Fig 2-2.8, PDF p.130 |
| Pressure at Nyarutarama ET / Remera Golf 8 (outside) | 0.50 | 0.50 | bar | -0.8% | - | calibrated | Fig 2-2.8, PDF p.130 |
| Flow: Line B outlet (JICA 32,239 minus 2,079 to Amakawa, not modelled) | 30,160 | 30,160 | m3/day | +0.0% | - | by construction | Fig 2-2.7, PDF p.130 |
| Flow: Line B after Kagugu | 21,730 | 21,730 | m3/day | +0.0% | - | by construction | Fig 2-2.7, PDF p.130 |
| Flow: Branch to Batsinda | 2,780 | 2,780 | m3/day | +0.0% | - | by construction | Fig 2-2.7, PDF p.130 |
| Flow: Kibagabaga branch | 5,930 | 5,930 | m3/day | +0.0% | - | by construction | Fig 2-2.7, PDF p.130 |
| Flow: Line B Gacuriro -> Nyarutarama | 6,510 | 6,510 | m3/day | +0.0% | - | by construction | Fig 2-2.7, PDF p.130 |
| Flow: Line A to Kacyiru | 8,800 | 8,800 | m3/day | +0.0% | - | by construction | Fig 2-2.7, PDF p.130 |
| Flow: North Ring into Masoro (gravity) | 18,796 | 17,300 | m3/day | +8.6% | - | independent | Fig 2-2.7, PDF p.130 |
| Flow: North Ring into Masoro vs JICA text | 18,796 | 6,400 | m3/day | +193.7% | - | independent | text PDF p.116 / Fig 2-2.3 (gravity capacity) |
| Lowest pressure at a demand junction (2030, info) | 2.13 | - | bar | - | - | info | JICA needs >= 1 bar (10 m) at peak hour; this is max-day average |

Independent pressure checks (2030 max day, 6 block reservoirs): median absolute difference 9%, or 0.5 bar.
<!-- VALIDATION END -->

### What the numbers say

- **Pressures at the block reservoirs (the real test).** Six reservoir inlets come within 0.2–0.8 bar of JICA's labels. That depends on our traced pipe lengths and diameters and the reservoir levels, so it is a fair test that the trunk hydraulics behave like JICA's. Gisozi-Middle & Low is the worst match (+0.8 bar), because its node elevation is assumed.
- **North Ring.** Gravity flow into Masoro is within 9% of Fig 2-2.7's 17,300 m³/day. The JICA text (p.116, Fig 2-2.3) says only about 6,400 m³/day can reach Masoro by gravity, which contradicts JICA's own figure. We match the figure.
- **Present-day flows** match the 2022 measurements and the 12,000 m³/day baseline, because we built the demands from them. PDD delivers 100% of demand, so the network can actually carry these flows at the required pressures.
- **Present-day pressures.** All 72 demand junctions stay between about 2.2 and 9.2 bar over the whole day. That is inside JICA's 0.5–11.1 bar range, at least 10 m at peak hour and at most 100 m. No junction goes negative. The lowest pressure at any node is about 0.4 bar, at the Ntora outlet. That is just the reservoir's water depth.
- **Kacyiru and Kininya4 (outside the 4 blocks)** come out lower than JICA's 10.7 and 11.1 bar. We capped their static pressure at JICA's 100 m rule rather than copy pressures above it. They are demand sinks only and have no sensors.

### What this means for the AI work

- The zones are real JICA blocks, the hills are real (the 72 junctions span about 1,390–1,550 m), and the sensors sit at the 18 block-inlet meters JICA plans for WASAC. So the burst signals the AI sees have the right *structure*: big elevation spread, tanks between the trunk and the blocks, and PRVs/PBCs.
- The *size* of the signals is less certain. In-block pipes and the split of demand inside a block are assumptions, so how far a burst moves a pressure sensor is indicative, not measured.

## Notes for Section 3 (simulation)

- Demand categories: every block junction has `consumption` (pattern `diurnal`) and `leakage` (pattern `flat`, 32.7%). If you model background leakage another way (for example emitters from 260 L/connection/day), **drop the `leakage` category first** so leakage is not counted twice.
- Rationing: close the block's meter pipe (`M1`…`M18`), or the tank's `FCV_*` to cut a whole reservoir. Tanks close their inlet by themselves when full.
- Tank inflow FCVs are set to the **average** demand. If you change demand (bursts, rationing) for days at a time, tanks will slowly fill or empty. Check tank levels, or reset the FCV settings.
- `kigali_zones.csv`: place bursts on nodes with `node_type == demand` (72 nodes, 18–27 per zone).
- The `.inp` is 24 h. Change `wn.options.time.duration` for longer runs.

## Open questions for the team

1. **Block demand split.** Equal split inside each JICA demand node is a guess. R-N1 gets 931 m³/day because the whole 2,500 m³/day "Nyarutarama ET" label goes to it. If someone knows the connection counts per block, use them.
2. **Reservoir levels** for Fawe, Gacuriro, Nyarutarama and the Ntora ET are assumed. WASAC could give real levels.
3. **The 2,500 / 100 m³/day labels near Remera Golf 8**, and the Gacuriro 3,290 / 6,000 labels, sit on top of each other on Fig 2-2.7. Which node each one belongs to is our reading (see `data/jica/README.md`).
4. **Masoro: 6,400 or 17,300 m³/day by gravity?** The JICA text and figure disagree. It does not matter for the 4 zones.
