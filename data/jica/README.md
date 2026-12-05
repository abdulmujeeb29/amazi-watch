# JICA tables (small, committed)

Numbers taken from the JICA report **"Preparatory Survey on the Project for Improvement of Water Supply Services in North-Central Kigali in the Republic of Rwanda", Final Report, October 2022** (Nihon Suido Consultants for JICA). It describes the Ntora–Remera system that WASAC runs.

- The PDF is **not** in Git. Get it from the team Drive and save it as `data/jica/raw/jica_north_central_kigali_2022.pdf` (git-ignored).
- Page citations say **"PDF p.N (report p.2-x)"**: N is the page number in the PDF file, 2-x is the number printed at the bottom of the page.
- The numbers are typed into `data_prep/jica_tables.py` by hand. Rerunning it gives the same files every time, and it doesn't need the PDF.

## Rebuild

```bash
bash orchestrator/steps/01.sh     # rebuilds everything in this section (needs data/wasac/ for the last two steps)
```

or one script at a time, from `data_prep/`: `jica_tables.py` → `clean_rationing.py` → `area_to_zone.py` → `leak_stats.py`.

## `value_type`: what we read vs what we chose

Every table has a `value_type` column:

| value_type | Meaning |
|---|---|
| `observed` | Printed as a number in a JICA table or in the text. |
| `approx (map)` | Read by eye from a JICA map or figure label. The value is printed on the map, but which node it belongs to is our reading. |
| `assumed` | **Our** engineering choice, not from JICA. The `notes` column says why. |

## Files

| File | What it is | Main source |
|---|---|---|
| `reservoirs.csv` | 9 reservoirs and tanks: elevation, capacity, which blocks they feed, `needs_pump`, plus two quick static checks: `head_over_top_m` (level minus highest ground fed) and `static_at_bottom_m` (level minus lowest ground fed). **Observed:** Ntora 1,564 m and Masoro 1,523 m (site elevations), Kagugu tank 1,496 m and Batsinda 1,493 m (low water levels). **Assumed:** JICA prints no level for the Ntora elevated tank, Fawe, Gacuriro or Nyarutarama. See the rule below. Remera Golf 8 has no elevation. | Text PDF p.116; Table 2-2.7 PDF p.122; Table 2-2.8 PDF p.123–124; drawings PDF p.352, 364, 371 |
| `blocks.csv` | The 24 medium blocks (`code`, `name`, `large_block`, `supply_source`, `alt_min_m`, `alt_max_m`, `alt_mid_m`, `meter_id`). Altitudes 1,371–1,570 m. | Table 2-2.8, PDF p.123–124; meters from Fig 2-2.10, PDF p.135 |
| `meters.csv` | 22 flow meters: M1–M18 at block inlets, plus Ntora outlet Line A (DN400), Line A end, Ntora outlet Line B (DN500) and the Kibagabaga branch. Shows block(s) metered and diameter (100–500 mm). Table 2-2.15 says 20 new electromagnetic meters. Some of the 22 are existing meters. | Fig 2-2.10, PDF p.135; Table 2-2.15, PDF p.136 |
| `demands.csv` | (a) Demand nodes from the max-day flow map, 2030, m³/day, with the pressure label from the pressure map (bar). All `approx (map)`. (b) Totals printed in tables: measured 2022 flow Line A 3,283 + Line B 8,670 = 11,950 m³/day; 12,000 (2021 average), 19,400 (2030 average), 25,200 (2030 max day). | Fig 2-2.7 / 2-2.8, PDF p.130; Table 2-2.1, PDF p.113; Table 2-1.2, PDF p.112; text PDF p.116 |
| `design_rules.csv` | Hazen-Williams C = 110, load factor 1.3, peak factor 1.6, max static pressure 100 m, min dynamic pressure 10 m, design gradient 0.5%, leakage 260 L/day/connection (2021), water use 490 L/day/connection (from the Fig 2-1.2 bar chart; Table 2-1.2 on the same page prints 0.48 m³ = 480 L, noted in the row), NRW 38.2%, leakage rate 32.7%, 15,200 connections, pipe sizes and lengths, modelled pressure range 0.5–11.1 bar. | Table 2-2.12, PDF p.128–129; Table 2-2.2, PDF p.113; Fig 2-1.2 / Table 2-1.2, PDF p.112; text PDF p.121 |
| `area_to_zone.csv` | Each WASAC rationing area (37) and leak cell (Kibagabaga, Bibare, Nyagatovu) mapped to a JICA large block or `outside network`. Includes `confidence`, `reasoning`, `uncertain` (`yes` when confidence is low or medium: check these first), `needs_team_check` (`yes` until a teammate reviews the row), and an **assumed** `sim_zone_hint` (the nearest block, for the simulation). `reviewed_by` = teammate name, or `PENDING`. Contains area names only, no WASAC records. | Built by `data_prep/area_to_zone.py` from Fig 2-2.1 (PDF p.115), Table 2-2.1, Fig 2-2.4 (PDF p.125), Table 2-2.8 |
| `area_to_zone_review.csv` | **Team review sheet, edited by hand.** One row per area: `check_first` (`yes` = uncertain row), the agent's guess (`agent_*`) and blank `team_zone`, `team_confidence`, `reviewed_by`, `review_date`, `team_note`. See "How to review the area mapping" below. | Teammates |

Our zones are the four JICA large blocks: **Gisozi**, **Kagugu/Fawe** (Fawe + Kagugu + Batsinda), **Gacuriro**, **Nyarutarama** (PDF p.121, Fig 2-2.4).

## Assumed reservoir levels (rule)

For the four reservoirs/tanks with no printed level we use (all **assumed**):

```
level = min( top of the blocks it feeds directly + 10 m min pressure + 15 m peak-hour head-loss allowance,
             bottom of the blocks it feeds directly + 100 m max static pressure )
```

10 m and 100 m are JICA's pressure rules (PDF p.121). The 15 m allowance is our choice: about 3 km of pipe at JICA's design gradient of 5 m/km (PDF p.129). Blocks fed through a PRV or PBC are left out.

| Reservoir | Level (m) | Head over top of blocks fed (m) | Static at bottom (m) | Note |
|---|---|---|---|---|
| Ntora elevated tank | 1,592 | 22 | 100 | Above the 1,564 m Ntora reservoir that fills it, so **it needs a pump** (`needs_pump = yes (assumed)`). |
| Fawe existing | 1,480 | 20 | 100 | Capped by the 100 m static rule. |
| Gacuriro existing | 1,500 | 19 | 100 | Capped by the 100 m static rule. Drawing KG-R-102 (PDF p.352) shows an elevated tank there with LWL +15 m above ground, but the ground level isn't printed. |
| Nyarutarama existing | 1,493 | 25 | 87 | Drawing KG-R-302 (PDF p.364) shows the same kind of tank. |

The first attempt used "+10 m" only, which leaves nothing for pipe friction at peak hour. **Section 2 must still run the network at peak hour and adjust these levels if any demand node falls below 10 m.**

Two **observed** values are also tight:
- Ntora's 1,564 m is a site elevation, only 9 m above the top of K-Gi2.
- Batsinda (Table 2-2.7: 1,493 m) gives 111 m static at the bottom of K-KB. Drawing KG-R-404 (PDF p.371) gives LWL 1,482.10 m instead, which would leave no pressure at the top of K-KB. We keep the table value.

## How to review the area mapping (team action)

The mapping is a first guess from the JICA maps. A teammate who knows Gasabo should check it. This review happens **after** the Section 1 run. Later sections can use the agent's mapping now, as long as they label it as assumed. Start with the rows where `check_first = yes` (34 of 38: every row rated low or medium confidence):

1. Open `data/jica/area_to_zone_review.csv` in Excel or a text editor.
2. For **every** row, either confirm the agent's guess or correct it:
   - `team_zone`: one of `Gisozi`, `Kagugu/Fawe`, `Gacuriro`, `Nyarutarama`, `outside network`. Leave it blank to keep the agent's zone.
   - `team_confidence`: `high`, `medium` or `low`. Leave it blank to keep the agent's value.
   - `reviewed_by`: **your name**. A row only counts as reviewed when this is filled in.
   - `review_date`, `team_note`: optional.
3. Save as CSV, then run `bash orchestrator/steps/01.sh`. The script prints `Team review: N of 38 rows reviewed`, and `area_to_zone.csv` picks up your answers. Reruns never wipe the review sheet.

Questions to settle while reviewing:
- **Kagina.** On all 19 days it is scheduled, it is listed with Nyabisindu, Rukiri I and Nyarutarama, so it is almost certainly a Remera village in that group. Is it inside the Nyarutarama block (Fig 2-2.4, PDF p.125)? If yes, set `team_zone = Nyarutarama`.
- **Kagarama vs Karama.** The data says these are two places, not one spelling. Both appear in the 13–19 Jul week on different days. Kagarama is always with Bushya; Karama is always with Matwari and Ramba. Please confirm. Both are outside the 4 blocks either way, so the zone doesn't depend on the answer.
- The 27 rural names marked `outside network, low` (Ramba, Rubungo, Muhozi, Matwari, Zindiro, Masizi, …): please confirm the sector. The zone only changes if one of them is inside the Gisozi–Nyarutarama area.

## Checks the script runs

- Assumed reservoir levels leave at least 15 m over the highest ground fed and at most 100 m static at the lowest.
- 24 blocks with unique codes; altitude range exactly 1,371–1,570 m (as JICA states).
- Line A + Line B measured flows add up to the 11,950 m³/day total (Table 2-2.1).
- The map demand nodes inside the 4 large blocks add up to 27,700 m³/day. JICA's 2030 max-day figure is 25,200 m³/day, so we're 10% high. The script fails if the gap goes above 30%. By block: Gisozi 4,420, Kagugu/Fawe 8,430, Gacuriro 9,290, Nyarutarama 5,560.

## Things to know before using these tables

1. **Block R-N1N (Nyarutarama-North-High)**: Table 2-2.8 groups it with **Gacuriro**, it is fed from the Gacuriro reservoir, and Fig 2-2.4 shades it as Gacuriro, so we put it in Gacuriro, even though its code starts with "R-N". Fig 2-2.10 calls it K-N1N.
2. **Demand-node labels on Fig 2-2.7**: some labels sit on top of each other (Gacuriro 3,290 / 6,000; Nyarutarama 2,500 / 100). We guessed which label goes with which node. The block totals are safer than the single nodes.
3. **Demands are 2030 max-day**, not today's average. To get 2030 average, divide by the load factor (1.3). For today (2021–22), scale to about 12,000 m³/day in total.
4. **All WASAC leak cells (Kimironko) and almost all rationing areas are outside the 4 large blocks.** Nyarutarama is the only rationing area inside them. The other blocks are run by WASAC's Kacyiru branch, and we have no schedules for them. So the simulation has to *borrow* rationing patterns and leak rates for Gisozi, Kagugu/Fawe and Gacuriro. That is an assumption and must be labelled as one. `sim_zone_hint` is one way to do it.
5. These are design figures for a planned system (2030). We use them to build a **Kigali-like** network, not a copy of WASAC's live network.
