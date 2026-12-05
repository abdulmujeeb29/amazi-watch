"""Map each WASAC rationing area and leak cell to a JICA large block (our zones).

Outputs (area names only, no WASAC records -> OK to commit)
  data/jica/area_to_zone.csv         the mapping used by later sections (agent guess + team review merged)
  data/jica/area_to_zone_review.csv  the TEAM REVIEW SHEET. Teammates edit this file by hand:
                                     fill team_zone, team_confidence, reviewed_by (your name), team_note.
                                     Reruns never overwrite filled-in review rows; they only add new areas.

Columns
  area            name as cleaned by clean_rationing.py (or the leak "cell" field)
  found_in        rationing / leak cell / both
  zone            Gisozi, Kagugu/Fawe, Gacuriro, Nyarutarama, or "outside network"
  confidence      high / medium / low
  sim_zone_hint   ASSUMED: nearest large block, only for areas that are outside the 4 blocks
                  but next to them (so Section 3 can borrow their pattern). "none" = far away.
  reasoning       why, with the JICA figure used
  uncertain       yes if confidence is not "high" -> the team should check these rows first
  needs_team_check  yes until a teammate has reviewed the row (reviewed_by filled in the review sheet)
  reviewed_by     teammate name from the review sheet, or "PENDING"

Evidence used (JICA PDF):
  Fig 2-2.1 (p.115)  existing supply areas: Remera-1 Nyarutarama, Remera-2 Nyabisindu-Rukiri,
                     Remera-3 Rugando, Kimironko-1 Kibagabaga, Kimironko-3 Bibare-Nyagatovu
                     are listed as SEPARATE areas.
  Table 2-2.1 (p.113) the target area = Gisozi (Line A) + Fawe, Kagugu, Batsinda, Gacuriro,
                     Nyarutarama (Line B).
  Fig 2-2.4 (p.125)  block map: Kibagabaga, Kimironko and Remera labels sit outside the
                     block-system boundary.
  Table 2-2.8 (p.123) R-N1N "Nyarutarama-North-High" includes Kangondo and belongs to Gacuriro.
"""
import pandas as pd

from common import JICA, OUTSIDE, PROCESSED, WASAC, ZONES

REMOTE = ("Not a place name in any JICA block table or map. The Remera branch also serves "
          "Kimironko, Ndera, Rusororo and Bumbogo, which are outside the 4 large blocks "
          "(Fig 2-2.1, Fig 2-2.4). Team: confirm the sector/cell.")

# area: (zone, confidence, sim_zone_hint, reasoning)
MAPPING = {
    # --- the only rationing area inside the 4 JICA large blocks
    "Nyarutarama": ("Nyarutarama", "medium", "Nyarutarama",
                    "Same name as JICA large block 4 (R-N1, R-N2E, R-N2W; Fig 2-2.4). Medium, not high: the "
                    "Kangondo part of Nyarutarama cell is block R-N1N, which JICA puts under Gacuriro (Table 2-2.8)."),
    # --- Remera sector, next to the Nyarutarama block but listed by JICA as separate supply areas
    "Nyabisindu": (OUTSIDE, "medium", "Nyarutarama",
                   "Fig 2-2.1 lists 'Remera-2 Nyabisindu-Rukiri' separately from 'Remera-1 Nyarutarama', and it is "
                   "not in the Table 2-2.1 target area. Borders the Nyarutarama block."),
    "Rukiri I": (OUTSIDE, "medium", "Nyarutarama",
                 "Same reason as Nyabisindu (Fig 2-2.1 'Nyabisindu-Rukiri'). South of the Nyarutarama block tip."),
    "Kagina": (OUTSIDE, "low", "Nyarutarama",
               "Not a JICA name. Scheduled on 19 days, and on all 19 together with Nyabisindu, Rukiri I and "
               "Nyarutarama, so very likely a Remera-sector village in that group. Which side of the Nyarutarama "
               "block boundary it is on is unknown: if it is inside, change zone to Nyarutarama."),
    "Stade Amahoro": (OUTSIDE, "medium", "Nyarutarama",
                      "Amahoro stadium area, Remera (Rukiri I). South of the Nyarutarama block on Fig 2-2.4."),
    "Rugando": (OUTSIDE, "medium", "Nyarutarama",
                "Fig 2-2.1 lists Rugando as its own areas (Remera-3, Kimihurura-2), not in the target area."),
    "Rebero": (OUTSIDE, "low", "Nyarutarama",
               "Not a JICA name. Always scheduled with Rugando, so assumed next to it (outside the blocks)."),
    # --- Kimironko sector (all WASAC leak cells are here)
    "Kibagabaga": (OUTSIDE, "high", "Gacuriro",
                   "Fig 2-2.1 'Kimironko-1 Kibagabaga' is a separate area; Kibagabaga SR is fed by its own 300 mm "
                   "metered branch off Line B (Fig 2-2.6, 2-2.10); label is outside the boundary on Fig 2-2.4. "
                   "Borders block R-N1N (Gacuriro)."),
    "Bibare": (OUTSIDE, "high", "Nyarutarama",
               "Fig 2-2.1 'Kimironko-3 Bibare-Nyagatovu' is a separate area, not in the Table 2-2.1 target area. "
               "Hint = nearest block, east of Nyarutarama."),
    "Nyagatovu": (OUTSIDE, "high", "Nyarutarama", "Same as Bibare (Fig 2-2.1 'Bibare-Nyagatovu')."),
    "Rukurazo": (OUTSIDE, "high", "Gacuriro",
                 "The WASAC leak records list Rukurazo as a village of Kibagabaga cell (Kimironko). See Kibagabaga."),
    "Umushumbamwiza": (OUTSIDE, "medium", "Nyarutarama",
                       "Not a JICA name. Always scheduled with Bibare/Nyagatovu, so assumed to be in Kimironko."),
    # --- North Ring area (north-east), outside the blocks
    "Birembo": (OUTSIDE, "medium", "none",
                "Birembo PS is on the North Ring (Fig 2-2.6), north-east and outside the block boundary."),
    "Gisasa": (OUTSIDE, "low", "none", "Not a JICA name. Scheduled with Birembo. " + REMOTE),
}
MAPPING["Kagarama"] = (OUTSIDE, "low", "none",
                      "Not a JICA name. Kept separate from Karama: in the 13-19 Jul week both are listed, on "
                      "different days, and Kagarama is always with Bushya while Karama is always with Matwari and "
                      "Ramba. Both are outside the 4 blocks either way, so the zone does not depend on this. " + REMOTE)
MAPPING["Karama"] = (OUTSIDE, "low", "none",
                    "Not a JICA name. Kept separate from Kagarama (see that row). Always scheduled with Matwari and "
                    "Ramba. " + REMOTE)
for name in ["Bushya", "Gikumba", "Kamutamu", "Kayenzi", "Kayumba", "Kigabiro",
             "Kiriza", "Masizi", "Matwari", "Muhozi", "Munini", "Nkona", "Nkuzuzu", "Nyagasozi", "Nyakabingo",
             "Ramba", "Rubungo", "Ruhinga", "Runyinya", "Ryakigogo", "Uwaruraza", "Zindiro"]:
    MAPPING[name] = (OUTSIDE, "low", "none", REMOTE)


def main():
    rationing_areas = set()
    long_csv = PROCESSED / "rationing_long.csv"
    if long_csv.exists():
        rationing_areas = set(pd.read_csv(long_csv)["area"])
    leak_cells = set()
    leak_files = sorted((WASAC / "leaks").glob("*.xlsx"))
    if leak_files:
        leak_cells = set(pd.concat(pd.read_excel(f) for f in leak_files)["cell"].dropna().str.strip())

    # Every area in the WASAC data must have a mapping (fail loudly if a new name shows up)
    missing = (rationing_areas | leak_cells) - set(MAPPING)
    if missing:
        raise SystemExit(f"No zone mapping for: {sorted(missing)}. Add them to MAPPING in {__file__}")

    rows = []
    for area, (zone, conf, hint, why) in sorted(MAPPING.items()):
        assert zone in ZONES + [OUTSIDE], zone
        assert hint in ZONES + ["none"], hint
        found = [s for s, names in (("rationing", rationing_areas), ("leak cell", leak_cells)) if area in names]
        rows.append({
            "area": area,
            "found_in": " + ".join(found) if found else "not checked (WASAC files missing)",
            "zone": zone, "confidence": conf, "sim_zone_hint": hint, "reasoning": why,
        })
    df = pd.DataFrame(rows)

    # A filled-in review row (reviewed_by not blank) overrides the agent's zone and confidence
    review = merge_review(df)
    df = df.merge(review[["area", "team_zone", "team_confidence", "reviewed_by", "team_note"]], on="area")
    done = df.reviewed_by.str.strip() != ""
    use_zone = done & (df.team_zone.str.strip() != "")
    use_conf = done & (df.team_confidence.str.strip() != "")
    use_note = done & (df.team_note.str.strip() != "")
    df.loc[use_zone, "zone"] = df.team_zone.str.strip()
    df.loc[use_conf, "confidence"] = df.team_confidence.str.strip()
    df.loc[use_note, "reasoning"] = df.reasoning + " TEAM: " + df.team_note.str.strip()
    df.loc[~done, "reviewed_by"] = "PENDING"
    df["uncertain"] = (df.confidence != "high").map({True: "yes", False: "no"})
    df["needs_team_check"] = (~done).map({True: "yes", False: "no"})
    bad = set(df.zone) - set(ZONES + [OUTSIDE])
    if bad:
        raise SystemExit(f"Review sheet has unknown team_zone values {bad}; use one of {ZONES + [OUTSIDE]}")
    df = df[["area", "found_in", "zone", "confidence", "sim_zone_hint", "reasoning", "uncertain",
             "needs_team_check", "reviewed_by"]]
    df.to_csv(JICA / "area_to_zone.csv", index=False)

    print(f"data/jica/area_to_zone.csv: {len(df)} areas")
    print(pd.crosstab(df.zone, df.confidence).to_string())
    print(f"Uncertain rows (confidence low/medium), flagged for the team: {(df.uncertain == 'yes').sum()}")
    pending = (df.needs_team_check == "yes").sum()
    print(f"Team review: {len(df) - pending} of {len(df)} rows reviewed, {pending} PENDING "
          f"(edit data/jica/area_to_zone_review.csv, then rerun)")


def merge_review(df):
    """Create or update the team review sheet without losing anything a teammate typed."""
    path = JICA / "area_to_zone_review.csv"
    team_cols = ["team_zone", "team_confidence", "reviewed_by", "review_date", "team_note"]
    old = pd.read_csv(path, dtype=str, keep_default_na=False) if path.exists() else pd.DataFrame(
        columns=["area"] + team_cols)
    sheet = df[["area", "zone", "confidence", "reasoning"]].rename(
        columns={"zone": "agent_zone", "confidence": "agent_confidence", "reasoning": "agent_reasoning"})
    sheet.insert(1, "check_first", (df.confidence != "high").map({True: "yes", False: "no"}).values)
    sheet = sheet.merge(old[["area"] + team_cols], on="area", how="left").fillna("")
    dropped = set(old.area) - set(df.area)
    if dropped:
        print(f"Warning: review rows for areas no longer in the data were dropped: {sorted(dropped)}")
    sheet.to_csv(path, index=False)
    return sheet


if __name__ == "__main__":
    main()
