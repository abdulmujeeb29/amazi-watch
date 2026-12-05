"""
Build a simplified Ntora-Remera (North-Central Kigali) water network in WNTR.

Inputs : data/jica/*.csv (made in Section 1, typed in from the JICA report, Oct 2022)
Outputs: sim/kigali_network.inp   EPANET file (24 h, 15-min steps, pressure-dependent demand)
         sim/kigali_zones.csv     node -> zone (the 4 JICA large blocks, or trunk / outside)
         sim/kigali_sensors.csv   flow sensors at the JICA meters + one pressure sensor per block
         sim/kigali_pipes.csv     every pipe and valve, with its source and value_type

Run:  .venv/bin/python sim/build_kigali_network.py

How the model is put together (details in docs/kigali_network.md):
  * Ntora reservoir is the source. Line A (DN400) goes to Gisozi and Kacyiru, Line B (DN500) goes
    through Fawe, Kagugu, Gacuriro and Nyarutarama. The North Ring goes to Masoro. Routes and pipe sizes
    are traced from JICA Fig 2-2.6, and lengths are measured off the map scale, so they are approx.
  * Each block reservoir is a tank. Its inflow goes through a flow control valve (FCV) set to the
    block's average daily demand. This copies JICA's "ball tap / level valve" inflow control (PDF p.122).
  * Each of the 24 JICA blocks gets 3 demand junctions (high / mid / low). The mid junction sits at
    the block's mid-altitude, and the other two sit a quarter of the altitude range above and below.
  * PBCs (pressure-break chambers) and PRVs are modelled as PRVs that hold a fixed head.
  * Demand at each junction = "consumption" (daily pattern with morning and evening peaks)
    + "leakage" (flat). The leakage share is JICA's 32.7%. Section 3 can swap the leakage part
    for its own background-leakage model.

Every number is tagged: observed (JICA table/text), approx (map) (read off a JICA figure)
or assumed (our engineering choice).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import wntr

ROOT = Path(__file__).resolve().parents[1]
JICA = ROOT / "data" / "jica"
SIM = ROOT / "sim"

M3D = 1.0 / 86400.0  # m3/day -> m3/s (WNTR works in SI units)
BAR = 10.197  # metres of water per bar

# --------------------------------------------------------------------------------------
# 1. Inputs from Section 1 tables
# --------------------------------------------------------------------------------------
blocks = pd.read_csv(JICA / "blocks.csv").set_index("code")
reservoirs = pd.read_csv(JICA / "reservoirs.csv").set_index("name")
rules = pd.read_csv(JICA / "design_rules.csv").set_index("parameter")["value"]
demands = pd.read_csv(JICA / "demands.csv")


def rule(name):
    return float(rules[name])


HW_C = rule("hazen_williams_C")  # 110, observed (Table 2-2.12)
PEAK_FACTOR = rule("peak_factor")  # 1.6, observed (peak hour / average hour)
LEAKAGE_SHARE = rule("leakage_rate")  # 0.327, observed (physical losses / distribution)
MIN_PRESSURE = rule("min_dynamic_pressure")  # 10 m, observed design rule


def jica_demand(label):
    """2030 max-day demand (m3/day) printed next to a node on JICA Fig 2-2.7."""
    row = demands[demands["node_or_area"] == label]
    return float(row["m3_per_day"].iloc[0])


def jica_total(basis_start):
    row = demands[demands["basis"].str.startswith(basis_start)]
    return row.set_index("node_or_area")["m3_per_day"]


# Measured 2022 daily flows (Table 2-2.1, observed)
LINE_A_TODAY = float(jica_total("2022 measured").loc["Line A (Gisozi), measured"])  # 3,283
LINE_B_TODAY = float(jica_total("2022 measured").filter(like="Line B").iloc[0])  # 8,670

# --------------------------------------------------------------------------------------
# 2. Engineering choices (ASSUMED unless the comment says otherwise)
# --------------------------------------------------------------------------------------
NTORA_HEAD = 1568.0  # approx (map): Fig 2-2.3 water-level line starts at ~1,568 m (site elevation 1,564 m, observed)
NTORA_SITE = 1564.0  # observed (text PDF p.116)
MASORO_HEAD = 1528.0  # approx (map): Fig 2-2.3 water level at Masoro (~1,528 m); site elevation 1,523 m observed
TANK_DEPTH = 5.0  # assumed: max water depth of every block tank (m)
TANK_INIT = 0.5  # assumed: tanks start the day half full
STORAGE_HOURS = 8.0  # JICA design guideline (PDF p.122) used to size tanks with no printed capacity
BLOCK_MAIN_LEN, BLOCK_MAIN_DN = 500.0, 200.0  # assumed: meter -> block main (HDPE)
BLOCK_PIPE_LEN, BLOCK_PIPE_DN = 1000.0, 160.0  # assumed: pipes inside a block (JICA min distribution main = 160 mm)
METER_PIPE_LEN = 10.0  # assumed: short pipe that carries each flow meter
TOP_MARGIN = 25.0  # assumed: PRV/PBC head = highest junction + 10 m min pressure + 15 m head-loss allowance
MAX_STATIC = 100.0  # observed design rule: max static pressure 100 m (PDF p.121)

# Today's demand for nodes OUTSIDE the 4 large blocks: JICA only gives 2030 max-day values, so we
# scale them by (measured target-area flow today / 2030 max-day map total of the target area). Assumed.
TARGET_2030_MAP = sum(
    jica_demand(n)
    for n in ["Ntora ET (Gisozi-Elevated)", "Ntora (Gisozi-High)", "Gisozi-Middle & Low SR", "Fawe SR",
              "Kagugu SR", "Batsinda SR", "Gacuriro ET", "Gacuriro SR", "Nyarutarama SR",
              "Nyarutarama ET / Remera SR4 area"]
)
OUTSIDE_TODAY_FACTOR = (LINE_A_TODAY + LINE_B_TODAY) / TARGET_2030_MAP  # ~0.43

# --------------------------------------------------------------------------------------
# 3. Network layout traced from JICA Fig 2-2.6 (PDF p.129) and Fig 2-2.10 (PDF p.135)
# --------------------------------------------------------------------------------------
# Map coordinates in km (x east, y north), read off Fig 2-2.6 at its 4 km scale bar. approx (map).
def km(px, py):
    return (round(px / 70.0, 2), round(-py / 70.0, 2))


# Trunk junctions: name -> (elevation_m, coordinates, elevation note)
# Block-reservoir inlet junctions sit at the reservoir's low water level (LWL): their pressure is then
# the "residual head above LWL" that JICA checks (PDF p.129: LWL + 5 m must be secured).
def res_level(name):
    return float(reservoirs.loc[name, "elevation_m"])


TRUNK_NODES = {
    "J_A0": (NTORA_SITE, km(395, 305), "observed: Ntora site elevation (Line A outlet)"),
    "J_B0": (NTORA_SITE, km(402, 292), "observed: Ntora site elevation (Line B outlet)"),
    "J_GisoziML": (None, km(378, 340), "assumed: = highest PBC level it feeds (Gisozi-Middle & Low SR)"),
    "J_Fawe": (res_level("Fawe existing reservoir"), km(515, 278), "assumed: Fawe reservoir level (Section 1 rule)"),
    "J_Kagugu": (res_level("Kagugu elevated tank (N2)"), km(578, 268), "observed: Kagugu ET LWL 1,496 m"),
    "J_Batsinda": (res_level("Batsinda reservoir (N4)"), km(575, 168), "observed: Batsinda LWL 1,493 m"),
    "J_Gacuriro": (res_level("Gacuriro existing reservoir"), km(690, 350), "assumed: Gacuriro reservoir level (Section 1 rule)"),
    "J_Nyarutarama": (res_level("Nyarutarama existing reservoir"), km(760, 505), "assumed: Nyarutarama reservoir level (Section 1 rule)"),
    "J_NorthRing": (1470.0, km(932, 232), "approx (map): ground at the Bumbogo offtake, Fig 2-2.3 profile"),
}

# Nodes outside the 4 large blocks: lumped demand sinks so the trunk mains carry realistic flow.
# 2030 max-day demand = the Fig 2-2.7 node label plus the flow that carries on past it (mass balance).
# Their ground elevation is not in JICA, so it is CALIBRATED: set so the 2030 max-day pressure equals
# the Fig 2-2.8 label, but never lower than (Ntora level - 100 m), so static pressure stays within JICA's
# 100 m rule. These nodes are therefore not an independent check.
OUTSIDE_NODES = {
    #  name           2030 max-day m3/d   JICA pressure (bar)  coords         what it lumps
    "J_Kacyiru": (6500 + 2300, 10.7, km(528, 423), "Kacyiru supply area 6,500 + 2,300 carried on (Fig 2-2.7)"),
    "J_Kininya4": (1030 + 1400, 11.1, km(820, 330), "Kininya4 1,030 + 1,400 carried on to Birembo (Fig 2-2.7)"),
    "J_Kibagabaga": (3500, 1.6, km(835, 410), "Kibagabaga SR 3,500 (Fig 2-2.7)"),
    "J_RemeraGolf8": (6510 - 3060 - 2500, 0.5, km(885, 560),
                      "Remera SR4 / Golf 8 and beyond: 6,510 - 3,060 - 2,500 (Fig 2-2.7). Golf 8 has no JICA elevation, so no tank"),
}
NORTH_RING_OFFTAKE_2030 = 3500 + 1400  # Nduba + Bumbogo SR (Fig 2-2.7), both pumped onwards; lumped at J_NorthRing

# Trunk pipes: (name, start, end, diameter_mm, length_m, note). All lengths approx (map).
TRUNK_PIPES = [
    ("LineA_out", "R_Ntora", "J_A0", 400, 50, "Line A outlet (meter LineA_out). DN400 DI observed"),
    ("A1", "J_A0", "J_GisoziML", 400, 700, "Line A Ntora -> Gisozi-Middle & Low SR"),
    ("LineA_end", "J_GisoziML", "J_Kacyiru", 400, 3400, "Line A -> Kacyiru supply area (meter LineA_end)"),
    ("LineB_out", "R_Ntora", "J_B0", 500, 50, "Line B outlet (meter LineB_out). DN500 DI observed"),
    ("B1", "J_B0", "J_Fawe", 500, 1800, "Line B Ntora -> Fawe SR"),
    ("B2", "J_Fawe", "J_Kagugu", 500, 900, "Line B Fawe -> Kagugu"),
    ("B3", "J_Kagugu", "J_Gacuriro", 500, 2200, "Line B Kagugu -> Gacuriro"),
    ("B4", "J_Gacuriro", "J_Nyarutarama", 500, 2850, "Line B Gacuriro -> Nyarutarama SR"),
    ("B5", "J_Nyarutarama", "J_RemeraGolf8", 500, 2200, "Line B Nyarutarama -> Nyarutarama ET / Remera Golf 8"),
    ("Batsinda_main", "J_Kagugu", "J_Batsinda", 200, 1700, "Kagugu -> Batsinda SR (map class <=200 mm)"),
    ("Kibagabaga", "J_Gacuriro", "J_Kininya4", 300, 1700, "Kibagabaga branch (meter Kibagabaga, DN300 observed)"),
    ("Kib2", "J_Kininya4", "J_Kibagabaga", 200, 900, "Kininya4 -> Kibagabaga SR (map class <=200 mm)"),
    ("NR1", "R_Ntora", "J_NorthRing", 600, 12800, "North Ring Ntora -> Bumbogo offtake (Fig 2-2.3 chainage; 600 mm used throughout, simplified)"),
    ("NR2", "J_NorthRing", "R_Masoro", 500, 4950, "North Ring Bumbogo offtake -> Masoro SR (Fig 2-2.3 chainage)"),
]

# Block reservoirs (tanks). Inflow is controlled by an FCV from the trunk junction.
# name -> (reservoirs.csv row, trunk junction, capacity m3 or None (= 8-hour rule), coords)
TANKS = {
    "T_Fawe": ("Fawe existing reservoir", "J_Fawe", None, km(515, 262)),
    "T_Kagugu": ("Kagugu elevated tank (N2)", "J_Kagugu", 500.0, km(590, 252)),
    "T_Batsinda": ("Batsinda reservoir (N4)", "J_Batsinda", 1000.0, km(590, 152)),
    "T_Gacuriro": ("Gacuriro existing reservoir", "J_Gacuriro", None, km(670, 335)),
    "T_Nyarutarama": ("Nyarutarama existing reservoir", "J_Nyarutarama", None, km(740, 490)),
}

# Which JICA 2030 demand node (Fig 2-2.7) supplies which blocks (from blocks.csv supply_source and
# Fig 2-2.10). The node demand is split EQUALLY between its blocks (assumed: JICA gives no block split).
DEMAND_GROUPS = {
    "Ntora ET (Gisozi-Elevated)": ["K-Gi1"],
    "Ntora (Gisozi-High)": ["K-Gi2", "K-Gi5"],
    "Gisozi-Middle & Low SR": ["K-Gi3N", "K-Gi3S", "K-Gi4"],
    "Fawe SR": ["K-F2"],
    "Kagugu SR": ["K-F1", "K-K1", "K-K2W", "K-K2S", "K-Ga3W", "K-Ga3N"],
    "Batsinda SR": ["K-KB"],
    "Gacuriro ET": ["K-Ga1N", "K-Ga1S"],
    "Gacuriro SR": ["K-Ga2W", "K-Ga2N", "K-Ga2V", "K-Ga3S", "R-N1N"],
    "Nyarutarama ET / Remera SR4 area": ["R-N1"],
    "Nyarutarama SR": ["R-N2E", "R-N2W"],
}
LINE_A_BLOCKS = ["K-Gi1", "K-Gi2", "K-Gi3N", "K-Gi3S", "K-Gi4", "K-Gi5"]

# Meter groups (Fig 2-2.10): meter -> (supply node, control before the meter, blocks behind the meter)
# control: None, "PRV" or "PBC". Both are modelled as a PRV that holds a fixed head.
METER_GROUPS = {
    "M1": ("R_NtoraET", None, ["K-Gi1"]),
    "M2": ("J_A0", None, ["K-Gi2"]),
    "M3": ("J_A0", "PBC", ["K-Gi3N"]),
    "M4": ("J_GisoziML", "PBC", ["K-Gi3S"]),
    "M5": ("J_GisoziML", "PBC", ["K-Gi4"]),
    "M6": ("J_A0", "PRV", ["K-Gi5"]),
    "M7": ("T_Kagugu", None, ["K-F1"]),
    "M8": ("T_Fawe", None, ["K-F2"]),
    "M9": ("T_Kagugu", None, ["K-K1", "K-K2W"]),
    "M10": ("T_Batsinda", None, ["K-KB"]),
    "M11": ("T_Kagugu", None, ["K-K2S"]),
    "M12": ("T_Kagugu", "PBC", ["K-Ga3W", "K-Ga3N"]),
    "M13": ("T_Gacuriro", None, ["K-Ga2N"]),
    "M14": ("T_Gacuriro", None, ["K-Ga2W", "K-Ga2V", "K-Ga3S"]),
    "M15": ("T_Gacuriro", None, ["R-N1N"]),
    "M16": ("J_Gacuriro", "PRV", ["K-Ga1N", "K-Ga1S"]),
    "M17": ("J_Nyarutarama", "PRV", ["R-N1"]),
    # R-N2E has no meter in the Fig 2-2.10 list, but the drawing shows its pipe leaving after M18 (assumed).
    "M18": ("T_Nyarutarama", None, ["R-N2W", "R-N2E"]),
}
BLOCK_PRV = ["K-Ga3S"]  # "Gacuriro existing reservoir + PRV": PRV on that block's own main (behind M14)

ZONES = ["Gisozi", "Kagugu/Fawe", "Gacuriro", "Nyarutarama"]


# --------------------------------------------------------------------------------------
# 4. Demands and the daily pattern
# --------------------------------------------------------------------------------------
def block_demands(scenario):
    """Average daily demand per block (m3/day).

    scenario "today"   : 2022 measured flows (Table 2-2.1): Line A 3,283 + Line B 8,670 m3/day,
                         split between blocks in proportion to the 2030 map demands.
    scenario "jica2030": the 2030 max-day node demands of Fig 2-2.7, as JICA used them.
    """
    d2030 = {}
    for node, codes in DEMAND_GROUPS.items():
        for code in codes:
            d2030[code] = jica_demand(node) / len(codes)
    if scenario == "jica2030":
        return d2030
    a_total = sum(v for c, v in d2030.items() if c in LINE_A_BLOCKS)
    b_total = sum(v for c, v in d2030.items() if c not in LINE_A_BLOCKS)
    return {c: v * (LINE_A_TODAY / a_total if c in LINE_A_BLOCKS else LINE_B_TODAY / b_total)
            for c, v in d2030.items()}


def outside_demands(scenario):
    """Daily demand (m3/day) at the lumped outside-network nodes."""
    f = 1.0 if scenario == "jica2030" else OUTSIDE_TODAY_FACTOR
    out = {n: v[0] * f for n, v in OUTSIDE_NODES.items()}
    out["J_NorthRing"] = NORTH_RING_OFFTAKE_2030 * f
    return out


def daily_pattern():
    """Hourly multipliers for the consumption part of demand (assumed shape).

    Morning peak 06-09 h and evening peak 18-21 h, low at night. Scaled so that the TOTAL flow
    (consumption + flat leakage) peaks at JICA's peak factor of 1.6 and averages 1.0.
    """
    shape = np.array([0.45, 0.40, 0.38, 0.38, 0.45, 0.75, 1.35, 1.60, 1.45, 1.15, 1.00, 0.95,
                      1.00, 0.95, 0.90, 0.90, 1.00, 1.20, 1.45, 1.50, 1.30, 1.00, 0.75, 0.55])
    shape = shape / shape.mean()
    target_peak = (PEAK_FACTOR - LEAKAGE_SHARE) / (1 - LEAKAGE_SHARE)  # consumption peak giving total 1.6
    pattern = 1 + (shape - 1) * (target_peak - 1) / (shape.max() - 1)
    assert pattern.min() > 0
    return [round(float(x), 4) for x in pattern]


# --------------------------------------------------------------------------------------
# 5. Helpers for the block layout
# --------------------------------------------------------------------------------------
def block_elevations(code):
    """High / mid / low junction elevations: mid = JICA mid-altitude, +-1/4 of the altitude range."""
    b = blocks.loc[code]
    quarter = (b["alt_max_m"] - b["alt_min_m"]) / 4
    return {"hi": b["alt_mid_m"] + quarter, "mid": b["alt_mid_m"], "lo": b["alt_mid_m"] - quarter}


def control_head(codes):
    """Head held by a PRV/PBC (assumed rule, same idea as Section 1's reservoir rule):
    highest junction + 25 m, but never more than 100 m static at the lowest junction."""
    his = [block_elevations(c)["hi"] for c in codes]
    los = [block_elevations(c)["lo"] for c in codes]
    return min(max(his) + TOP_MARGIN, min(los) + MAX_STATIC)


def supply_head(wn, node):
    """Rough head available at a supply node (for placing meter nodes)."""
    n = wn.get_node(node)
    if isinstance(n, wntr.network.elements.Reservoir):
        return n.base_head
    if isinstance(n, wntr.network.elements.Tank):
        return n.elevation
    if node == "J_A0":
        return NTORA_HEAD
    raise ValueError(f"no supply head rule for {node}")


def set_demand(junction, m3_per_day, scenario, category="consumption"):
    """Replace a junction's demand: consumption (daily pattern) + leakage (flat) for 'today'."""
    junction.demand_timeseries_list.clear()
    if m3_per_day <= 0:
        return
    if scenario == "today" and category == "consumption":
        junction.add_demand(m3_per_day * (1 - LEAKAGE_SHARE) * M3D, "diurnal", "consumption")
        junction.add_demand(m3_per_day * LEAKAGE_SHARE * M3D, "flat", "leakage")
    elif scenario == "today":  # outside-network nodes: whole demand follows the daily pattern
        junction.add_demand(m3_per_day * M3D, "diurnal", category)
    else:  # jica2030: steady max-day demand, as in JICA's calculation
        junction.add_demand(m3_per_day * M3D, "flat", category)


# --------------------------------------------------------------------------------------
# 6. Build the model
# --------------------------------------------------------------------------------------
def build_network(scenario="today", outside_elev=None):
    """Return (wn, zones_df, sensors_df, pipes_df).

    outside_elev: elevations for the outside-network nodes (from calibrate_outside_elevations()).
    """
    wn = wntr.network.WaterNetworkModel()
    wn.name = f"AmaziWatch simplified Ntora-Remera network ({scenario})"
    wn.add_pattern("diurnal", daily_pattern())
    wn.add_pattern("flat", [1.0])
    zones, pipes = [], []

    def add_pipe(name, a, b, dn_mm, length, note, value_type="approx (map)", material="DI"):
        wn.add_pipe(name, a, b, length=length, diameter=dn_mm / 1000.0, roughness=HW_C)
        pipes.append(dict(link=name, type="pipe", start=a, end=b, diameter_mm=dn_mm, length_m=length,
                          material=material, value_type=value_type, note=note))

    def add_valve(name, a, b, kind, dn_mm, setting, note):
        wn.add_valve(name, a, b, diameter=dn_mm / 1000.0, valve_type=kind, initial_setting=setting)
        pipes.append(dict(link=name, type=kind, start=a, end=b, diameter_mm=dn_mm, length_m=0,
                          material="", value_type="assumed", note=note))

    def add_junction(name, elev, coords, zone, block="", elev_note="", kind="trunk"):
        wn.add_junction(name, base_demand=0.0, elevation=float(elev), coordinates=coords)
        zones.append(dict(node=name, node_type=kind, zone=zone, block=block,
                          elevation_m=round(float(elev), 2), elevation_source=elev_note))

    # --- sources
    wn.add_reservoir("R_Ntora", base_head=NTORA_HEAD, coordinates=km(392, 297))
    zones.append(dict(node="R_Ntora", node_type="reservoir", zone="trunk", block="",
                      elevation_m=NTORA_HEAD, elevation_source="approx (map): Fig 2-2.3 water level; site 1,564 m observed"))
    et_level = res_level("Ntora elevated tank")
    wn.add_reservoir("R_NtoraET", base_head=et_level, coordinates=km(380, 280))
    zones.append(dict(node="R_NtoraET", node_type="reservoir", zone="trunk", block="",
                      elevation_m=et_level, elevation_source="assumed: Section 1 rule. Pumped tank modelled as a fixed head"))
    wn.add_reservoir("R_Masoro", base_head=MASORO_HEAD, coordinates=km(1100, 428))
    zones.append(dict(node="R_Masoro", node_type="reservoir", zone="outside", block="",
                      elevation_m=MASORO_HEAD, elevation_source="approx (map): Fig 2-2.3; site 1,523 m observed. End of North Ring"))

    # --- trunk junctions
    gml_level = max(control_head([c]) for c in ["K-Gi3S", "K-Gi4"])
    for name, (elev, coords, note) in TRUNK_NODES.items():
        add_junction(name, gml_level if name == "J_GisoziML" else elev, coords, "trunk", elev_note=note)
    zones[-1]["zone"] = "outside"  # J_NorthRing (pumped Nduba + Bumbogo offtakes) is outside the 4 blocks
    for name, (_, p_bar, coords, note) in OUTSIDE_NODES.items():
        elev = outside_elev[name] if outside_elev else 1400.0
        add_junction(name, elev, coords, "outside", elev_note="calibrated: 2030 pressure = JICA Fig 2-2.8 label (static capped at 100 m). " + note,
                     kind="outside demand")
    for name, a, b, dn, length, note in TRUNK_PIPES:
        add_pipe(name, a, b, dn, length, note)

    # --- block demands (needed to size tanks and FCVs)
    bd = block_demands(scenario)
    served = {t: 0.0 for t in TANKS}  # average m3/day leaving each tank
    for meter, (supply, _, codes) in METER_GROUPS.items():
        if supply in TANKS:
            served[supply] += sum(bd[c] for c in codes)
    today = block_demands("today")
    served_today = {t: sum(today[c] for m, (s, _, cs) in METER_GROUPS.items() if s == t for c in cs) for t in TANKS}

    # --- block tanks with FCV inflow control
    for tank, (row, trunk, capacity, coords) in TANKS.items():
        lwl = res_level(row)
        cap = capacity if capacity else served_today[tank] * STORAGE_HOURS / 24
        diameter = float(np.sqrt(4 * cap / (np.pi * TANK_DEPTH)))
        wn.add_tank(tank, elevation=lwl, init_level=TANK_DEPTH * TANK_INIT, min_level=0.0,
                    max_level=TANK_DEPTH, diameter=diameter, coordinates=coords)
        zones.append(dict(node=tank, node_type="tank", zone="trunk", block="", elevation_m=lwl,
                          elevation_source=f"{reservoirs.loc[row, 'value_type']}: floor = LWL; "
                                           f"capacity {cap:.0f} m3 ({'observed' if capacity else 'assumed, 8-hour rule'})"))
        inlet = f"{tank}_in"
        add_junction(inlet, lwl - 5, coords, "trunk", elev_note="assumed: 5 m below the tank floor (bottom inlet)")
        add_valve(f"FCV_{tank[2:]}", trunk, inlet, "FCV", 300, served[tank] * M3D,
                  "Block reservoir inflow control (ball tap / level valve, PDF p.122). Setting = average daily demand")
        add_pipe(f"{tank}_inlet", inlet, tank, 300, 20, "short pipe into the tank", "assumed")

    # --- meters, PRVs/PBCs and blocks
    drawn = {}  # blocks already drawn around each supply node (only used to spread out the sketch)
    for meter, (supply, control, codes) in METER_GROUPS.items():
        sx, sy = wn.get_node(supply).coordinates
        upstream = supply
        if control:
            head = control_head(codes)
            ctrl = f"{control}_{meter}"
            add_junction(f"{ctrl}_out", head - 10, (sx, sy - 0.1), "trunk",
                         elev_note=f"assumed: {control} holds head {head:.1f} m (10 m pressure at this node)")
            valve_in = supply
            if supply in wn.tank_name_list:  # EPANET does not allow a valve right next to a tank
                valve_in = f"{ctrl}_in"
                add_junction(valve_in, supply_head(wn, supply) - 10, (sx, sy - 0.05), "trunk",
                             elev_note="assumed: 10 m below the tank floor")
                add_pipe(f"{ctrl}_pipe", supply, valve_in, 300, METER_PIPE_LEN, "short pipe to the valve", "assumed")
            add_valve(ctrl, valve_in, f"{ctrl}_out", "PRV", 300, 10.0,
                      f"{control} modelled as a PRV holding head {head:.1f} m (assumed level)")
            upstream, ref_head = f"{ctrl}_out", head
        else:
            ref_head = supply_head(wn, supply)
        meter_node = f"{meter}_out"
        his = max(block_elevations(c)["hi"] for c in codes)
        add_junction(meter_node, min(ref_head - 10, his + 5), (sx, sy - 0.2), "trunk",
                     elev_note="assumed: just below the supply head")
        dn_meter = float(pd.read_csv(JICA / "meters.csv").set_index("id").loc[meter, "diameter_mm"])
        add_pipe(meter, upstream, meter_node, dn_meter, METER_PIPE_LEN,
                 f"JICA block-inlet flow meter {meter} (DN observed, Fig 2-2.10)", "observed (DN) / assumed (length)")

        for i, code in enumerate(codes):
            b = blocks.loc[code]
            zone = b["large_block"]
            el = block_elevations(code)
            k = drawn[supply] = drawn.get(supply, 0) + 1  # schematic position: a row of blocks under the supply
            bx, by = sx + 0.3 * k, sy - 0.4 - 0.15 * (k % 2)
            start = meter_node
            if code in BLOCK_PRV:
                head = control_head([code])
                add_junction(f"PRV_{code}_out", head - 10, (bx, by + 0.1), "trunk",
                             elev_note=f"assumed: PRV holds head {head:.1f} m")
                add_valve(f"PRV_{code}", meter_node, f"PRV_{code}_out", "PRV", 200, 10.0,
                          f"PRV holding head {head:.1f} m (assumed level)")
                start = f"PRV_{code}_out"
            for pos, dy in [("hi", 0.0), ("mid", -0.25), ("lo", -0.5)]:
                add_junction(f"{code}_{pos}", el[pos], (bx, by + dy), zone, code,
                             elev_note="observed: block mid-altitude (Table 2-2.8)" if pos == "mid"
                             else "assumed: mid-altitude +- 1/4 of the block's altitude range", kind="demand")
                set_demand(wn.get_node(f"{code}_{pos}"), bd[code] / 3, scenario)
            add_pipe(f"{code}_main", start, f"{code}_hi", BLOCK_MAIN_DN, BLOCK_MAIN_LEN,
                     "block distribution main (HDPE 160-355 mm per JICA; size assumed)", "assumed", "HDPE")
            add_pipe(f"{code}_p1", f"{code}_hi", f"{code}_mid", BLOCK_PIPE_DN, BLOCK_PIPE_LEN, "inside block", "assumed", "HDPE")
            add_pipe(f"{code}_p2", f"{code}_mid", f"{code}_lo", BLOCK_PIPE_DN, BLOCK_PIPE_LEN, "inside block", "assumed", "HDPE")

    # --- outside-network demands
    for name, q in outside_demands(scenario).items():
        set_demand(wn.get_node(name), q, scenario, category="outside")

    # --- options
    opt = wn.options
    opt.hydraulic.inpfile_units = "LPS"
    opt.hydraulic.headloss = "H-W"
    opt.hydraulic.demand_model = "PDD" if scenario == "today" else "DD"  # JICA's 2030 calc is demand-driven
    opt.hydraulic.required_pressure = MIN_PRESSURE  # full demand at >= 10 m (JICA min dynamic pressure)
    opt.hydraulic.minimum_pressure = 0.0
    opt.hydraulic.pressure_exponent = 0.5
    opt.time.duration = 24 * 3600 if scenario == "today" else 0
    opt.time.hydraulic_timestep = 900
    opt.time.report_timestep = 900
    opt.time.pattern_timestep = 3600

    zones_df = pd.DataFrame(zones)
    zones_df["base_demand_m3_per_day"] = [
        round(sum(d.base_value for d in wn.get_node(n).demand_timeseries_list) / M3D, 1)
        if n in wn.junction_name_list else 0.0 for n in zones_df["node"]]
    return wn, zones_df, make_sensors(wn), pd.DataFrame(pipes)


def make_sensors(wn):
    meters = pd.read_csv(JICA / "meters.csv").set_index("id")
    rows = []
    trunk_meters = {"LineA_out": "LineA_out", "LineA_end": "LineA_end", "LineB_out": "LineB_out", "Kibagabaga": "Kibagabaga"}
    for mid, link in trunk_meters.items():
        rows.append(dict(sensor_id=f"F_{mid}", kind="flow", element=link, element_type="link",
                         zone=meters.loc[mid, "large_block"], blocks=meters.loc[mid, "blocks"],
                         jica_meter=mid, value_type="observed (JICA meter location)"))
    for meter, (_, _, codes) in METER_GROUPS.items():
        zone = blocks.loc[codes[0], "large_block"]
        rows.append(dict(sensor_id=f"F_{meter}", kind="flow", element=meter, element_type="link", zone=zone,
                         blocks=" & ".join(codes), jica_meter=meter,
                         value_type="observed (JICA meter location)" if meter != "M18" else
                         "observed (JICA meter); R-N2E behind it is assumed"))
    for code in blocks.index:
        rows.append(dict(sensor_id=f"P_{code}", kind="pressure", element=f"{code}_mid", element_type="node",
                         zone=blocks.loc[code, "large_block"], blocks=code, jica_meter="",
                         value_type="assumed (one pressure sensor per block, at mid-altitude)"))
    return pd.DataFrame(rows)


def calibrate_outside_elevations():
    """Elevation of each outside node = 2030 max-day head (our model) - JICA Fig 2-2.8 pressure label,
    capped so the static pressure from Ntora is at most 100 m (JICA design rule)."""
    wn, *_ = build_network("jica2030")
    res = wntr.sim.WNTRSimulator(wn).run_sim()
    head = res.node["head"].iloc[0]
    lowest_allowed = NTORA_HEAD - MAX_STATIC
    return {n: round(max(float(head[n]) - p_bar * BAR, lowest_allowed), 1)
            for n, (_, p_bar, _, _) in OUTSIDE_NODES.items()}


def main():
    outside_elev = calibrate_outside_elevations()
    wn, zones, sensors, pipes = build_network("today", outside_elev)
    SIM.mkdir(exist_ok=True)
    wntr.network.write_inpfile(wn, SIM / "kigali_network.inp", units="LPS")
    zones.to_csv(SIM / "kigali_zones.csv", index=False)
    sensors.to_csv(SIM / "kigali_sensors.csv", index=False)
    pipes.to_csv(SIM / "kigali_pipes.csv", index=False)
    print(f"Wrote sim/kigali_network.inp: {len(wn.junction_name_list)} junctions, "
          f"{len(wn.reservoir_name_list)} reservoirs, {len(wn.tank_name_list)} tanks, "
          f"{len(wn.pipe_name_list)} pipes, {len(wn.valve_name_list)} valves")
    print("Demand junctions per zone:", zones[zones.node_type == "demand"].groupby("zone").size().to_dict())
    print(f"Sensors: {(sensors.kind == 'flow').sum()} flow, {(sensors.kind == 'pressure').sum()} pressure")
    print("Calibrated outside-node elevations (m):", outside_elev)


if __name__ == "__main__":
    main()
