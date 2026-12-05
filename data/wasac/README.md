# WASAC data (not in Git)

This folder is git-ignored. Only this README is committed.

WASAC's Remera branch shared these files with us for academic use only. We agreed to **report only aggregated results**. So:

- Don't commit these files, paste rows into issues or chats, or put them in a public notebook output.
- Figures and tables in the report and slides must be aggregated (counts, medians, shares), not individual records.

## How to get the files

Download them from the team Drive folder (ask Abdulmujeeb for the link) into this folder:

```
data/wasac/
├── leaks/
│   └── Leakage_data_under_kimironko_sector.xlsx
└── rationing/
    ├── Gahunda_yisaranganganya_Nyakanga_13-19-2026_F.xlsx
    ├── Gahunda_yisaranganganya_Nyakanga_03-09th_Aug_2026.xlsx
    └── Gahunda_yisaranganganya_17-23rd_August_2026_final.xlsx
```

## What's in them

| File | Contents |
|---|---|
| `leaks/Leakage_data_under_kimironko_sector.xlsx` | 94 leak repair records, Kimironko sector, 5 Oct – 19 Nov 2026. One sheet, 19 fields: cell, village, report / repair / close times, and (when filled in) pipe diameter, material and cause. |
| `rationing/…13-19-2026_F.xlsx` | One sheet: Remera rotation for **13–19 July 2026** |
| `rationing/…03-09th_Aug_2026.xlsx` | Two sheets: **27 July – 2 Aug 2026** and **3–9 Aug 2026** (see the date table below) |
| `rationing/…17-23rd_August_2026_final.xlsx` | One sheet: **17–23 Aug 2026** |

The rotation sheets list which Remera areas get water on each day. After cleaning there are **37 distinct areas** over **28 days** (4 weeks).

**Note on file names:** WASAC sent several copies of these files. The `_1` / `_2` versions were byte-identical duplicates and were dropped.

## Rationing dates: go by the day headers, not the sheet names

Each sheet has day headers like "Monday 13/7/2026". These dates disagree with the sheet name in 3 of the 4 sheets. We trust the **day headers** (they have the weekday and full date, the weekday always matches the date, and the sign-off line "Bikorewe i Remera kuwa 17 Kanama" = "done at Remera on 17 August" agrees with them). Checked by `data_prep/clean_rationing.py`, which writes `data/processed/rationing_sheet_audit.csv`.

| File | Sheet name says | Day headers say | Match? |
|---|---|---|---|
| `…13-19-2026_F.xlsx` | 13–19 July 2026 | 13–19 July 2026 | yes |
| `…03-09th_Aug_2026.xlsx` (2nd sheet) | 13–19 July 2026 | **27 July – 2 Aug 2026** | no |
| `…03-09th_Aug_2026.xlsx` (1st sheet) | 27 July – 02 Aug 2026 | **3–9 Aug 2026** | no (matches the file name) |
| `…17-23rd_August_2026_final.xlsx` | 10–16 Aug 2026 | **17–23 Aug 2026** | no (matches the file name) |

Other things to know:
- The 27 July – 2 Aug sheet still has an old "Friday 17/7 – Sunday 19/7" header row directly above the real "Friday 31/7 – Sunday 2/8" row. The script uses the later header row.
- The 27 July – 2 Aug week is a near copy of 13–19 July (86% of weekday-area slots identical). The other week pairs share only 44–47%. **If you train on one week and test on another, don't use these two as train vs test** – it would make the test look easier than it is.
- Spellings unified: Matwali → Matwari, Masisi → Masizi, RAMBA → Ramba. "Kagarama" and "Karama" look similar but are scheduled with different neighbours, so we keep them as two places (team: please confirm).
- Some cells name only part of an area, e.g. "Ramba (Ku mudugudu)", "Matwari (Kwa tigo)", "Zindiro (Umuyoboro mushya)". We keep the base area and set `partial = True` in `rationing_long.csv` (9 of the listings).
- **Assumption:** an area listed under a day is scheduled to get water that day; an area not listed is not. Please confirm with WASAC.

## Leak records: aggregated summary

From `data_prep/leak_stats.py` (full table in `data/processed/leak_stats.csv`, git-ignored). Counts and medians only.

| | Value |
|---|---|
| Records | 94 (cells: Kibagabaga 57, Bibare 33, Nyagatovu 4) |
| Pipe diameter recorded | 32 of 94. 63 mm: 12, 90 mm: 14, other sizes (50–250 mm): 6 |
| Cause recorded | 53 of 94. Aged pipe 23, excess pressure 13, substandard pipe 9, accident 7, corrosion 1 |
| Report → repair completed | 82 records with both times; median **6.2 h** (IQR 1.6–51 h) |
| Report times | 06:00–14:59 only. These are office **logging** times, not when the pipe broke. Don't use them as burst start times. |
| Duplicate leak codes | 7 (kept; may be repeat visits) |

Zones: all three leak cells are in Kimironko sector, which is **outside** the four JICA large blocks (see `data/jica/area_to_zone.csv`).
