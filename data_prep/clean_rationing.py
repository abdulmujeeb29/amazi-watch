"""Clean the WASAC Remera rationing schedules.

Input : data/wasac/rationing/*.xlsx   (private, git-ignored)
Output: data/processed/ (git-ignored)
  rationing_long.csv          one row per (date, area) that is listed as getting water
  rationing_area_by_date.csv  area x date table, 1 = listed (supply on), 0 = not listed
  rationing_sheet_audit.csv   per sheet: sheet name vs the dates in the day headers

How a sheet looks: a title, then a header row of days ("Monday 13/7/2026", ...),
then the areas that get water that day listed under each day, then a second header
row (Friday-Sunday) and its areas, then a footer ("Bikorewe ...", "Prepared by").

Rules:
  * Dates come from the day headers, NOT from the sheet or file name (they disagree).
  * If two header rows follow each other, the later one wins (one sheet has a stale
    "Friday 17/7" row left above the real "Friday 31/7" row). This is logged.
  * Cells are split on "," "&" and " and ". Text in brackets is a sub-area note
    ("Ramba (Ku mudugudu)" = only part of Ramba); we keep the base area and flag it.
  * Spelling variants are mapped to one name (SPELLING below).

Interpretation (ASSUMED, ask WASAC to confirm): an area listed under a day is
scheduled to get water that day; an area not listed is not scheduled (supply off).
"""
import re
from difflib import SequenceMatcher
from itertools import combinations

import openpyxl
import pandas as pd

from common import PROCESSED, WASAC

DAY_HEADER = re.compile(
    r"^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d{1,2})/(\d{1,2})/(\d{4})$")
FOOTER = re.compile(r"^(Bikorewe|Prepared by|Approved by)", re.I)

# Spelling variants -> one name (found by reading all four sheets)
SPELLING = {
    "matwali": "Matwari",
    "masisi": "Masizi",
    "ramba": "Ramba",          # also written "RAMBA"
    "rukiri i": "Rukiri I",
}
# Look-alike names that we checked and kept apart on purpose (reason in data/jica/area_to_zone.csv)
DISTINCT = {("Kagarama", "Karama")}


def normalise_area(name):
    name = " ".join(name.split()).strip(" ,.&")
    if not name:
        return None
    key = name.lower()
    return SPELLING.get(key, name.title() if name.isupper() else name[0].upper() + name[1:])


def split_cell(text):
    """'Matwari (Kurusengero, kugasoko), Bibare&Nyagatovu' -> [(area, partial), ...]"""
    out = []
    # Pull bracketed sub-area notes out first (they can contain commas)
    parts = re.split(r",|&|\band\b", re.sub(r"\(([^)]*)\)", lambda m: "{PARTIAL}", text))
    for p in parts:
        partial = "{PARTIAL}" in p
        area = normalise_area(p.replace("{PARTIAL}", ""))
        if area:
            out.append((area, partial))
    return out


def sheet_name_dates(title):
    """Best-effort read of the week written in the sheet name, e.g. 'Rationing 13-19 July 2026'."""
    return re.sub(r"^Rationing\s*", "", title).strip()


def parse_sheet(ws, file_name):
    rows = [[(str(c).strip() if c is not None else None) for c in r] for r in ws.iter_rows(values_only=True)]
    col_date = {}           # column index -> current date for that column
    records, notes = [], []
    prev_was_header = False
    for i, row in enumerate(rows, start=1):
        cells = [c for c in row if c]
        if not cells:
            continue
        if any(FOOTER.match(c) for c in cells):
            break           # everything below is the sign-off block (names), never read it
        headers = {j: DAY_HEADER.match(c) for j, c in enumerate(row) if c and DAY_HEADER.match(c)}
        if headers:
            if prev_was_header:
                notes.append(f"row {i}: header row right after another header row; using the later one")
            col_date = {j: pd.Timestamp(int(m.group(4)), int(m.group(3)), int(m.group(2))) for j, m in headers.items()}
            for j, m in headers.items():
                if col_date[j].day_name() != m.group(1):
                    notes.append(f"row {i}: '{m.group(0)}' weekday does not match the date")
            prev_was_header = True
            continue
        prev_was_header = False
        for j, c in enumerate(row):
            if c and j in col_date:
                for area, partial in split_cell(c):
                    records.append({"date": col_date[j], "area": area, "partial": partial})
    df = pd.DataFrame(records)
    df["source_file"] = file_name
    df["source_sheet"] = ws.title
    return df, notes


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    files = sorted((WASAC / "rationing").glob("*.xlsx"))
    if not files:
        raise SystemExit("No rationing files in data/wasac/rationing/ (see data/wasac/README.md)")

    sheets, audit = [], []
    for f in files:
        wb = openpyxl.load_workbook(f, data_only=True)
        for ws in wb.worksheets:
            df, notes = parse_sheet(ws, f.name)
            if df.empty:
                raise SystemExit(f"No day headers found in {f.name} / {ws.title}")
            d0, d1 = df["date"].min(), df["date"].max()
            name_says = sheet_name_dates(ws.title)
            # The sheet name "agrees" if it contains the first header day and month name
            agrees = (str(d0.day) in name_says) and (d0.strftime("%b").lower() in name_says.lower())
            audit.append({
                "file": f.name, "sheet": ws.title, "sheet_name_says": name_says,
                "header_first_day": d0.date(), "header_last_day": d1.date(),
                "n_days": df["date"].nunique(), "sheet_name_matches_headers": agrees,
                "notes": "; ".join(notes),
            })
            sheets.append(df)

    long = pd.concat(sheets, ignore_index=True)
    # A date must come from exactly one sheet, otherwise two sheets claim the same day
    per_date = long.groupby("date")["source_sheet"].nunique()
    if (per_date > 1).any():
        raise SystemExit(f"Dates claimed by more than one sheet: {list(per_date[per_date > 1].index)}")

    # One row per (date, area). If an area is listed twice on a day, it is "partial"
    # only if every listing is partial.
    long = (long.groupby(["date", "area", "source_file", "source_sheet"], as_index=False)["partial"].all()
                .sort_values(["date", "area"]))
    long["week_start"] = long["date"] - pd.to_timedelta(long["date"].dt.day_of_week, unit="D")
    long["supply_on"] = 1
    long["date"] = long["date"].dt.date
    long["week_start"] = long["week_start"].dt.date
    long.to_csv(PROCESSED / "rationing_long.csv", index=False)

    wide = (long.pivot_table(index="area", columns="date", values="supply_on", aggfunc="max", fill_value=0)
                .sort_index())
    wide.columns = [str(c) for c in wide.columns]
    wide.to_csv(PROCESSED / "rationing_area_by_date.csv")

    audit = pd.DataFrame(audit).sort_values("header_first_day")
    audit.to_csv(PROCESSED / "rationing_sheet_audit.csv", index=False)

    # --- Summary (aggregates only) ---
    print(f"Rationing: {len(audit)} sheets, {wide.shape[1]} days, {wide.shape[0]} distinct areas")
    print(audit[["file", "sheet_name_says", "header_first_day", "header_last_day",
                 "sheet_name_matches_headers"]].to_string(index=False))
    for n in audit["notes"]:
        if n:
            print("  note:", n)
    print("Days with water per week, median over areas:")
    weekly = long.groupby(["week_start", "area"])["date"].nunique().groupby("week_start").median()
    print(weekly.to_string())

    # How similar are the weeks? (share of the same weekday-area pairs, Jaccard)
    pairs = {w: set(zip(pd.to_datetime(g["date"]).dt.day_of_week, g["area"])) for w, g in long.groupby("week_start")}
    for a, b in combinations(sorted(pairs), 2):
        j = len(pairs[a] & pairs[b]) / len(pairs[a] | pairs[b])
        print(f"  weeks {a} vs {b}: {j:.0%} identical weekday-area slots")

    # Possible spelling variants left over, for a human to look at
    areas = sorted(wide.index)
    close = [(a, b) for a, b in combinations(areas, 2)
             if SequenceMatcher(None, a.lower(), b.lower()).ratio() > 0.8 and (a, b) not in DISTINCT]
    print("Similar area names left (check by hand):", close if close else "none",
          "| kept apart on purpose:", sorted(DISTINCT))


if __name__ == "__main__":
    main()
