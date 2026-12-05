"""Aggregate the WASAC leak records per zone. Totals, shares and medians only.

Input : data/wasac/leaks/*.xlsx (private), data/jica/area_to_zone.csv
Output: data/processed/leak_stats.csv (git-ignored), tidy format:
        group_by, group, stat, category, value

group_by is one of:
  zone           JICA zone from area_to_zone.csv (observed cell -> our mapping)
  sim_zone_hint  nearest JICA block (ASSUMED, for placing bursts in the simulation)
  cell           WASAC cell (as recorded)
  all            everything

IMPORTANT: report times are office-hours LOGGING times (when WASAC wrote the leak down),
not when the pipe broke. "report_to_repair_h" = datetime_workcomplated - datetime_opening.
It is a lower bound on how long a leak runs today, not a burst duration.
"""
import re

import pandas as pd

from common import JICA, PROCESSED, WASAC


def diameter_mm(v):
    """'90 (3 '')' -> 90, 250 -> 250, missing -> None"""
    if pd.isna(v):
        return None
    m = re.match(r"\s*(\d+)", str(v))
    return int(m.group(1)) if m else None


def stats_for(g):
    out = [("count", "", len(g))]
    for col, stat in [("diameter_mm", "diameter_mm"), ("material", "material"),
                      ("cause_of_the_leak", "cause"), ("leakage", "leak_type"),
                      ("pipeline_category", "pipe_category")]:
        counts = g[col].astype("string").fillna("not recorded").value_counts()
        out += [(stat, k, int(v)) for k, v in counts.items()]
    rr = g["report_to_repair_h"].dropna()
    out += [("report_to_repair_h", "n_valid", len(rr)),
            ("report_to_repair_h", "median", round(rr.median(), 2) if len(rr) else None),
            ("report_to_repair_h", "p25", round(rr.quantile(.25), 2) if len(rr) else None),
            ("report_to_repair_h", "p75", round(rr.quantile(.75), 2) if len(rr) else None)]
    rs = g["report_to_start_h"].dropna()
    out += [("report_to_start_h", "n_valid", len(rs)),
            ("report_to_start_h", "median", round(rs.median(), 2) if len(rs) else None)]
    hours = g["report_hour"].dropna()
    out += [("report_hour", "min", int(hours.min()) if len(hours) else None),
            ("report_hour", "max", int(hours.max()) if len(hours) else None)]
    return out


def main():
    files = sorted((WASAC / "leaks").glob("*.xlsx"))
    if not files:
        raise SystemExit("No leak files in data/wasac/leaks/ (see data/wasac/README.md)")
    df = pd.concat((pd.read_excel(f) for f in files), ignore_index=True)

    df["cell"] = df["cell"].str.strip()
    df["diameter_mm"] = df["diameter"].map(diameter_mm).astype("Int64")
    opened = pd.to_datetime(df["datetime_opening"], errors="coerce")
    started = pd.to_datetime(df["datetime_workstarted"], errors="coerce")
    done = pd.to_datetime(df["datetime_workcomplated"], errors="coerce")
    df["report_to_repair_h"] = (done - opened).dt.total_seconds() / 3600
    df["report_to_start_h"] = (started - opened).dt.total_seconds() / 3600
    df["report_hour"] = opened.dt.hour
    n_negative = int((df["report_to_repair_h"] < 0).sum())
    df.loc[df["report_to_repair_h"] < 0, "report_to_repair_h"] = None   # data-entry errors
    df.loc[df["report_to_start_h"] < 0, "report_to_start_h"] = None

    zones = pd.read_csv(JICA / "area_to_zone.csv").set_index("area")
    df["zone"] = df["cell"].map(zones["zone"])
    df["sim_zone_hint"] = df["cell"].map(zones["sim_zone_hint"])
    if df["zone"].isna().any():
        raise SystemExit("Some leak cells have no zone in data/jica/area_to_zone.csv; run area_to_zone.py")

    rows = []
    for group_by in ["all", "zone", "sim_zone_hint", "cell"]:
        groups = [("all", df)] if group_by == "all" else df.groupby(group_by)
        for name, g in groups:
            rows += [(group_by, name, s, c, v) for s, c, v in stats_for(g)]
    out = pd.DataFrame(rows, columns=["group_by", "group", "stat", "category", "value"], dtype=object)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out.to_csv(PROCESSED / "leak_stats.csv", index=False)

    # --- Summary (aggregates only) ---
    a = out[out.group_by == "all"].set_index(["stat", "category"])["value"]
    print(f"Leak records: {len(df)} | duplicate leak codes: {df['leak_code'].duplicated().sum()} "
          f"| negative report-to-repair times dropped: {n_negative}")
    print(f"Report-to-repair: n={a['report_to_repair_h', 'n_valid']}, median {a['report_to_repair_h', 'median']} h "
          f"(IQR {a['report_to_repair_h', 'p25']}-{a['report_to_repair_h', 'p75']} h)")
    print(f"Report hours span {a['report_hour', 'min']}:00 to {a['report_hour', 'max']}:59 (office logging hours)")
    for stat in ["diameter_mm", "cause"]:
        print(f"{stat}:", out[(out.group_by == "all") & (out.stat == stat)].set_index("category")["value"].to_dict())
    print("Leaks per zone:", out[(out.group_by == "zone") & (out.stat == "count")].set_index("group")["value"].to_dict())
    print("Leaks per sim_zone_hint (assumed):",
          out[(out.group_by == "sim_zone_hint") & (out.stat == "count")].set_index("group")["value"].to_dict())
    print("Leaks per cell:", out[(out.group_by == "cell") & (out.stat == "count")].set_index("group")["value"].to_dict())


if __name__ == "__main__":
    main()
