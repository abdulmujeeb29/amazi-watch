"""
Check the Kigali network against the JICA report.

Two runs:
  1. "today"    : sim/kigali_network.inp as written (24 h, 15-min steps, pressure-dependent demand).
                  Checked against the 2022 measured flows (Table 2-2.1), the 12,000 m3/day baseline
                  (Table 2-1.2) and JICA's pressure rules (10 m min, 100 m max static).
  2. "jica2030" : the same network with JICA's 2030 max-day demands (Fig 2-2.7), steady state,
                  demand-driven, like JICA's own calculation. Compared with the flow labels on
                  Fig 2-2.7 and the pressure labels on Fig 2-2.8 (PDF p.130).

Outputs: sim/kigali_validation.csv and the validation tables inside docs/kigali_network.md
         (between the VALIDATION markers), plus docs/kigali_network.png (network sketch).
Run:     .venv/bin/python sim/validate_kigali_network.py   (after build_kigali_network.py)
Exits non-zero if the "Done when" checks fail.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import wntr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_kigali_network as kb  # noqa: E402

ROOT = kb.ROOT
DOC = ROOT / "docs" / "kigali_network.md"
M3D = kb.M3D
BAR = kb.BAR

zones = pd.read_csv(kb.SIM / "kigali_zones.csv").set_index("node")
sensors = pd.read_csv(kb.SIM / "kigali_sensors.csv")
rows = []


def add(scenario, item, ours, jica, unit, kind, source, ok=None):
    """One row of the validation table. Range/rule checks get ok=True/False instead of a % difference."""
    pct = None if (jica in (None, 0) or ok is not None) else round(100 * (ours - jica) / jica, 1)
    rows.append(dict(scenario=scenario, item=item, ours=round(ours, 2), jica=jica, unit=unit,
                     pct_diff=pct, ok="" if ok is None else ("yes" if ok else "NO"), kind=kind, jica_source=source))


# --------------------------------------------------------------------------------------
# Run 1: today (the .inp file itself)
# --------------------------------------------------------------------------------------
wn = wntr.network.WaterNetworkModel(str(kb.SIM / "kigali_network.inp"))
res = wntr.sim.WNTRSimulator(wn).run_sim()
pressure = res.node["pressure"][wn.junction_name_list]
flow = res.link["flowrate"]
demand_nodes = [n for n in wn.junction_name_list if zones.loc[n, "node_type"] == "demand"]
p_dem = pressure[demand_nodes]


def daily_m3(link):
    """Daily volume through a link (m3/day), from the 15-min flows (drop the repeated midnight step)."""
    return float(flow[link].iloc[:-1].mean() / M3D)


gisozi = daily_m3("LineA_out") - daily_m3("LineA_end") + daily_m3("M1")  # K-Gi1 is fed from Ntora ET, not Line A
line_b = daily_m3("LineB_out") - daily_m3("Kibagabaga") - daily_m3("B5")
src_a = "Table 2-2.1, PDF p.113 (2022 measured)"
add("today", "Gisozi (LineA_out - LineA_end + M1)", gisozi, kb.LINE_A_TODAY, "m3/day", "set from JICA (check)", src_a)
add("today", "Line B to its blocks (LineB_out - Kibagabaga - B5)", line_b, kb.LINE_B_TODAY, "m3/day", "set from JICA (check)", src_a)
add("today", "Whole target area", gisozi + line_b, 11950, "m3/day", "set from JICA (check)", src_a)
add("today", "Whole target area vs 2021 average baseline", gisozi + line_b, 12000, "m3/day", "set from JICA (check)",
    "Table 2-1.2, PDF p.112")

expected = res.node["demand"][demand_nodes].iloc[:-1].sum().sum()  # WNTR "demand" = delivered (PDD)
required = sum(
    sum(d.base_value * wn.get_pattern(d.pattern_name).at(t) if d.pattern_name else d.base_value
        for d in wn.get_node(n).demand_timeseries_list)
    for n in demand_nodes for t in res.node["demand"].index[:-1])
add("today", "Demand delivered under pressure-dependent demand", 100 * expected / required, 100, "%", "independent",
    "full supply expected (JICA: >= 10 m everywhere)")

block_meters = [s for s in sensors.element if s.startswith("M")]
inflow = flow[block_meters].sum(axis=1)
hourly = inflow.iloc[:-1].groupby(inflow.index[:-1] // 3600).mean()
add("today", "Peak factor of block inflow (max hour / mean)", float(hourly.max() / hourly.mean()), kb.PEAK_FACTOR, "-",
    "set from JICA (check)", "Table 2-2.12, PDF p.128")

p_min_bar, p_max_bar = p_dem.min().min() / BAR, p_dem.max().max() / BAR
lo_all, hi_all = pressure.min().idxmin(), pressure.max().idxmax()
add("today", f"Lowest pressure at a demand junction ({p_dem.min().idxmin()})", p_min_bar, 0.5, "bar", "range check",
    "Fig 2-2.8 lowest label", ok=p_min_bar >= 0.5)
add("today", f"Highest pressure at a demand junction ({p_dem.max().idxmax()})", p_max_bar, 11.1, "bar", "range check",
    "Fig 2-2.8 highest label", ok=p_max_bar <= 11.1)
add("today", f"Lowest pressure at any junction ({lo_all})", pressure.min().min() / BAR, 0.5, "bar", "range check",
    "Fig 2-2.8 lowest label", ok=pressure.min().min() >= 0)
add("today", f"Highest pressure at any junction ({hi_all})", pressure.max().max() / BAR, 11.1, "bar", "range check",
    "Fig 2-2.8 highest label", ok=pressure.max().max() / BAR <= 11.1)
peak_hour = int(hourly.idxmax())
p_peak = p_dem.loc[peak_hour * 3600]
n_low, n_high = int((p_peak < kb.MIN_PRESSURE).sum()), int((p_dem.max() > kb.MAX_STATIC).sum())
add("today", f"Demand junctions below 10 m at peak hour ({peak_hour:02d}:00)", n_low, 0,
    "count", "design rule", "min dynamic pressure 10 m, PDF p.121", ok=n_low == 0)
add("today", "Demand junctions above 100 m (any time)", n_high, 0, "count",
    "design rule", "max static pressure 100 m, PDF p.121", ok=n_high == 0)

tank_levels = res.node["pressure"][wn.tank_name_list]
add("today", "Lowest tank level over the day", float(tank_levels.min().min()), None, "m", "sanity",
    f"tanks are {kb.TANK_DEPTH:.0f} m deep (assumed); must not empty", ok=tank_levels.min().min() > 0.01)

# --------------------------------------------------------------------------------------
# Run 2: JICA 2030 max-day conditions
# --------------------------------------------------------------------------------------
outside_elev = {n: zones.loc[n, "elevation_m"] for n in kb.OUTSIDE_NODES}
wn30, *_ = kb.build_network("jica2030", outside_elev)
res30 = wntr.sim.WNTRSimulator(wn30).run_sim()
p30 = res30.node["pressure"].iloc[0] / BAR
q30 = res30.link["flowrate"].iloc[0] / M3D
src_p, src_q = "Fig 2-2.8, PDF p.130", "Fig 2-2.7, PDF p.130"

# Pressures at block-reservoir inlets: node sits at the reservoir level we use (observed or assumed)
for node, label, jica in [("J_GisoziML", "Gisozi-Middle & Low SR", 4.0), ("J_Fawe", "Fawe SR", 6.9),
                          ("J_Kagugu", "Kagugu SR", 4.6), ("J_Batsinda", "Batsinda SR", 3.9),
                          ("J_Gacuriro", "Gacuriro SR/ET", 3.7), ("J_Nyarutarama", "Nyarutarama SR", 5.0)]:
    add("jica2030", f"Pressure at {label}", float(p30[node]), jica, "bar", "independent", src_p)
for node, label in [("J_Kacyiru", "Kacyiru supply area"), ("J_Kininya4", "Kininya4"),
                    ("J_Kibagabaga", "Kibagabaga SR"), ("J_RemeraGolf8", "Nyarutarama ET / Remera Golf 8")]:
    jica = kb.OUTSIDE_NODES[node][1]
    capped = "calibrated, capped at 100 m static" if abs(float(p30[node]) - jica) > 0.05 else "calibrated"
    add("jica2030", f"Pressure at {label} (outside)", float(p30[node]), jica, "bar", capped, src_p)

for link, label, jica, kind in [
    ("LineB_out", "Line B outlet (JICA 32,239 minus 2,079 to Amakawa, not modelled)", 32239 - 2079, "by construction"),
    ("B3", "Line B after Kagugu", 21730, "by construction"),
    ("Batsinda_main", "Branch to Batsinda", 2780, "by construction"),
    ("Kibagabaga", "Kibagabaga branch", 5930, "by construction"),
    ("B4", "Line B Gacuriro -> Nyarutarama", 6510, "by construction"),
    ("LineA_end", "Line A to Kacyiru", 8800, "by construction"),
    ("NR2", "North Ring into Masoro (gravity)", 17300, "independent"),
]:
    add("jica2030", f"Flow: {label}", float(q30[link]), jica, "m3/day", kind, src_q)
add("jica2030", "Flow: North Ring into Masoro vs JICA text", float(q30["NR2"]), 6400, "m3/day", "independent",
    "text PDF p.116 / Fig 2-2.3 (gravity capacity)")

p30_dem = p30[[n for n in demand_nodes if n in p30.index]]
add("jica2030", "Lowest pressure at a demand junction (2030, info)", float(p30_dem.min()), None, "bar", "info",
    "JICA needs >= 1 bar (10 m) at peak hour; this is max-day average")
table = pd.DataFrame(rows)
table.to_csv(kb.SIM / "kigali_validation.csv", index=False)


# --------------------------------------------------------------------------------------
# Write the tables into the doc
# --------------------------------------------------------------------------------------
def fmt(x, unit):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "-"
    if unit == "m3/day":
        return f"{x:,.0f}"
    if unit == "count":
        return f"{int(x)}"
    return f"{x:.2f}" if unit in ("bar", "-", "m") else f"{x:.1f}"


def md_table(df):
    lines = ["| Check | Ours | JICA | Unit | % diff | OK? | Type | JICA source |", "|---|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        pct = "-" if r.pct_diff is None or pd.isna(r.pct_diff) else f"{r.pct_diff:+.1f}%"
        lines.append(f"| {r.item} | {fmt(r.ours, r.unit)} | {fmt(r.jica, r.unit)} | {r.unit} | {pct} | {r.ok or '-'} "
                     f"| {r.kind} | {r.jica_source} |")
    return "\n".join(lines)


indep = table[(table.scenario == "jica2030") & (table.kind == "independent") & (table.unit == "bar")]
summary = (f"Independent pressure checks (2030 max day, {len(indep)} block reservoirs): "
           f"median absolute difference {indep.pct_diff.abs().median():.0f}%, "
           f"or {(indep.ours - indep.jica).abs().median():.1f} bar.")
block = "\n".join([
    "<!-- VALIDATION START (written by sim/validate_kigali_network.py, do not edit by hand) -->",
    "**Run 1: present day** (`sim/kigali_network.inp`, 24 h, pressure-dependent demand)", "",
    md_table(table[table.scenario == "today"]), "",
    "**Run 2: JICA 2030 max-day conditions** (same network, JICA's Fig 2-2.7 demands, steady, demand-driven)", "",
    md_table(table[table.scenario == "jica2030"]), "",
    summary,
    "<!-- VALIDATION END -->",
])
if DOC.exists():
    text = DOC.read_text()
    start, end = text.find("<!-- VALIDATION START"), text.find("<!-- VALIDATION END -->")
    if start >= 0 and end >= 0:
        DOC.write_text(text[:start] + block + text[end + len("<!-- VALIDATION END -->"):])
    else:
        print("WARNING: no VALIDATION markers in docs/kigali_network.md; table not inserted")
else:
    print("WARNING: docs/kigali_network.md not found; table not inserted")

# --------------------------------------------------------------------------------------
# Network sketch (schematic coordinates)
# --------------------------------------------------------------------------------------
colors = {"Gisozi": "#1b9e77", "Kagugu/Fawe": "#d95f02", "Gacuriro": "#7570b3", "Nyarutarama": "#e7298a",
          "trunk": "#666666", "outside": "#bbbbbb"}
fig, ax = plt.subplots(figsize=(10, 7))
for name, link in wn.links():
    (x1, y1), (x2, y2) = wn.get_node(link.start_node_name).coordinates, wn.get_node(link.end_node_name).coordinates
    ax.plot([x1, x2], [y1, y2], color="#999999", lw=max(0.5, link.diameter * 6), zorder=1)
for zone, color in colors.items():
    names = [n for n in zones.index if zones.loc[n, "zone"] == zone and n in wn.node_name_list]
    xy = [wn.get_node(n).coordinates for n in names]
    if xy:
        ax.scatter(*zip(*xy), s=14, color=color, label=zone, zorder=2)
for n in wn.reservoir_name_list + wn.tank_name_list:
    x, y = wn.get_node(n).coordinates
    ax.scatter([x], [y], marker="s", s=60, color="black", zorder=3)
    ax.annotate(n.split("_", 1)[1], (x, y), fontsize=8, xytext=(4, 4), textcoords="offset points")
ax.set_title("Simplified Ntora-Remera network (schematic; trunk positions from JICA Fig 2-2.6)")
ax.set_xlabel("km east (approx)")
ax.set_ylabel("km north (approx)")
ax.legend(loc="lower left", fontsize=8)
ax.set_aspect("equal")
fig.tight_layout()
fig.savefig(ROOT / "docs" / "kigali_network.png", dpi=120)

# --------------------------------------------------------------------------------------
# Done-when checks
# --------------------------------------------------------------------------------------
print(table.to_string(index=False))
print(summary)
problems = []
if pressure.min().min() < 0:
    problems.append("negative pressure at a junction")
if p_max_bar > 11.1 * 1.05 or p_min_bar < 0.5:
    problems.append(f"demand-junction pressures {p_min_bar:.2f}-{p_max_bar:.2f} bar are outside the JICA range")
if pressure.max().max() > kb.MAX_STATIC * 1.05:
    problems.append("a junction is above 105 m")
if tank_levels.min().min() <= 0.01:
    problems.append("a tank empties during the day")
missing = [s.element for s in sensors.itertuples()
           if s.element not in (wn.link_name_list if s.element_type == "link" else wn.node_name_list)]
if missing:
    problems.append(f"sensors point at elements not in the .inp: {missing}")
if set(wn.node_name_list) != set(zones.index):
    problems.append("kigali_zones.csv does not list exactly the nodes in the .inp")
for p in problems:
    print("PROBLEM:", p)
sys.exit(1 if problems else 0)
