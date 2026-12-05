"""Write the small JICA tables in data/jica/.

The numbers below were typed in by hand from the JICA report
("Preparatory Survey on the Project for Improvement of Water Supply Services in
North-Central Kigali", Final Report, Oct 2022). Every row says where it came from:
"PDF p.N" is the page number in the PDF file, "report p.2-x" is the number printed
on the page.

value_type column:
  observed       printed as a number in a JICA table or in the text
  approx (map)   read off a JICA map or figure label by eye; position/attribution may be off
  assumed        our own engineering choice, NOT from JICA (the notes say why)

Run: .venv/bin/python data_prep/jica_tables.py   (no PDF needed; output is always the same)
"""
import pandas as pd

from common import JICA, JICA_REPORT, pdf_page

T28 = "Table 2-2.8, " + pdf_page(123, "2-15") + " / " + pdf_page(124, "2-16")


# ---------------------------------------------------------------- reservoirs
# JICA does not print water levels for the existing Fawe, Gacuriro and Nyarutarama reservoirs
# or the Ntora elevated tank. We ASSUME a level with this rule (our choice, not JICA's):
#   level = min(top of the highest block it feeds + 10 m min pressure + 15 m peak-hour head-loss allowance,
#               bottom of the lowest block it feeds + 100 m max static pressure)
# Blocks fed through a PRV/PBC are left out (the valve handles them).
# The 15 m allowance is about 3 km of pipe at JICA's design gradient of 5 m/km (text PDF p.129).
# Section 2 must still run the network at peak hour and adjust these levels if pressures fail.
MIN_PRESSURE_M = 10       # observed: JICA min dynamic pressure (PDF p.121)
HEADLOSS_ALLOWANCE_M = 15  # assumed
MAX_STATIC_M = 100        # observed: JICA max static pressure (PDF p.121)
NTORA_SITE_M = 1564       # observed: Ntora reservoir site elevation (PDF p.116)


def assumed_level(blocks_df, source):
    fed = blocks_df[blocks_df.supply_source == source]   # exact match = fed directly, no PRV/PBC
    top, bottom = fed.alt_max_m.max(), fed.alt_min_m.min()
    return min(top + MIN_PRESSURE_M + HEADLOSS_ALLOWANCE_M, bottom + MAX_STATIC_M), list(fed.code)


def reservoirs(blocks_df):
    rule = ("Level not printed by JICA. Assumed = min(top of blocks fed + 10 m min pressure + 15 m head-loss "
            "allowance, bottom of blocks fed + 100 m max static). Section 2: check peak-hour pressures and adjust.")
    rows = [
        # name, elevation_m, level_type, capacity_m3, supplies, value_type, source, notes
        ("Ntora distribution reservoir", 1564, "site elevation", 10000, "whole target area (Line A + Line B)",
         "observed", "text " + pdf_page(116, "2-8") + "; capacity " + pdf_page(122, "2-14"),
         "Main source. Line A DN400 to Gisozi/Kacyiru, Line B DN500 to Kagugu-Gacuriro-Nyarutarama. Site elevation, "
         "not water level: only 9 m above the top of K-Gi2 (1555 m). Section 2: use the real water level if found, "
         "and check K-Gi2 at peak hour."),
        ("Masoro reservoir", 1523, "site elevation", None, "Ndera + Bumbogo (North Ring end)",
         "observed", "text " + pdf_page(116, "2-8") + "; Fig 2-2.3 " + pdf_page(118, "2-10"),
         "Outside the 4 large blocks. End of the North Ring (DN500-600)."),
        ("Kagugu elevated tank (N2)", 1496, "low water level", 500, "K-F1, K-K1, K-K2W, K-K2S, K-Ga3W, K-Ga3N",
         "observed", "Table 2-2.7, " + pdf_page(122, "2-14"),
         "New (project). Main purpose: reduce pressure. JICA's own margin over the top of K-K1 (1486 m) is "
         "only 10 m, so thin margins near tanks are normal in their design."),
        ("Batsinda reservoir (N4)", 1493, "low water level", 1000, "K-KB",
         "observed", "Table 2-2.7, " + pdf_page(122, "2-14"),
         "New (project). CONFLICT: drawing KG-R-404 (PDF p.371) shows LWL 1482.10 / HWL 1486.10 m, ground "
         "1481.60 m. With 1482 m the top of K-KB (1483 m) would have no pressure, so we keep the table value. "
         "Even at 1493 m the static head at the bottom of K-KB (1382 m) is 111 m, over the 100 m limit, so JICA "
         "must use a PRV or sub-zone there. Section 2: check."),
    ]
    for name, source, extra in [
        ("Ntora elevated tank", "Ntora elevated tank",
         "Sits at the Ntora site (ground about 1564 m), so the tank is ABOVE the reservoir that feeds it: model it "
         "with a pump from Ntora reservoir (or as a fixed-head source). Pump head is assumed, not from JICA."),
        ("Fawe existing reservoir", "Fawe existing reservoir", "Fed by gravity from Line B."),
        ("Gacuriro existing reservoir", "Gacuriro existing reservoir",
         "Fed by gravity from Line B. Gacuriro PRV feeds K-Ga1N/S; K-Ga3S is fed through a PRV. Drawing KG-R-102 "
         "(PDF p.352) shows the site's elevated tank with LWL +15 m / HWL +19 m above ground (ground level not "
         "printed)."),
        ("Nyarutarama existing reservoir", "Nyarutarama existing reservoir",
         "Fed by gravity from Line B. Nyarutarama PRV feeds R-N1. Drawing KG-R-302 (PDF p.364) shows the "
         "site's elevated tank with LWL +15 m / HWL +19 m above ground (ground level not printed)."),
    ]:
        level, codes = assumed_level(blocks_df, source)
        rows.append((name, level, "assumed water level", None, ", ".join(codes), "assumed",
                     T28 + " (block altitudes)", rule + " " + extra))
    rows.append(("Remera Golf 8 reservoir", None, "unknown", None, "outside target area (Remera)",
                 "approx (map)", "Fig 2-2.4 " + pdf_page(125, "2-17") + "; Fig 2-2.7 " + pdf_page(130, "2-22"),
                 "Shown on maps only, no elevation given. Outside the 4 large blocks."))
    cols = ["name", "elevation_m", "level_type", "capacity_m3", "supplies", "value_type", "source", "notes"]
    df = pd.DataFrame(rows, columns=cols)

    # Quick static check for every reservoir that feeds blocks directly (no friction: Section 2 adds that)
    df["needs_pump"] = "no"
    df.loc[df.name == "Ntora elevated tank", "needs_pump"] = "yes (assumed)"
    margins, statics = [], []
    for _, r in df.iterrows():
        fed = blocks_df[blocks_df.supply_source == r["name"].split(" (")[0]]   # "Kagugu elevated tank (N2)" -> ...
        if fed.empty or pd.isna(r.elevation_m):
            margins.append(None); statics.append(None); continue
        margins.append(r.elevation_m - fed.alt_max_m.max())   # head over the highest ground fed
        statics.append(r.elevation_m - fed.alt_min_m.min())   # static pressure at the lowest ground fed
    df["head_over_top_m"] = margins
    df["static_at_bottom_m"] = statics
    return df


# ---------------------------------------------------------------- blocks (Table 2-2.8)
def blocks():
    G, K, GA, N = "Gisozi", "Kagugu/Fawe", "Gacuriro", "Nyarutarama"
    rows = [
        # jica_id, code, name, large_block, supply_source, alt_min, alt_max, meter
        (1, "K-Gi1", "Gisozi-Elevated", G, "Ntora elevated tank", 1492, 1570, "M1"),
        (2, "K-Gi2", "Gisozi-High", G, "Ntora distribution reservoir", 1470, 1555, "M2"),
        (3, "K-Gi3N", "Gisozi-Middle (north)", G, "Ntora distribution reservoir + PBC", 1377, 1496, "M3"),
        (4, "K-Gi3S", "Gisozi-Middle (south)", G, "Ntora distribution reservoir + PBC", 1428, 1513, "M4"),
        (5, "K-Gi4", "Gisozi-Low", G, "Ntora distribution reservoir + PBC", 1371, 1477, "M5"),
        (6, "K-Gi5", "Gisozi-Remote-West", G, "Ntora distribution reservoir + PRV", 1374, 1512, "M6"),
        (7, "K-F1", "Fawe-Elevated", K, "Kagugu elevated tank", 1423, 1473, "M7"),
        (8, "K-F2", "Fawe-Middle", K, "Fawe existing reservoir", 1380, 1460, "M8"),
        (9, "K-K1", "Kagugu-Elevated", K, "Kagugu elevated tank", 1444, 1486, "M9"),
        (10, "K-KB", "Batsinda", K, "Batsinda reservoir", 1382, 1483, "M10"),
        (11, "K-K2W", "Kagugu-West", K, "Kagugu elevated tank", 1403, 1486, "M9"),
        (12, "K-K2S", "Kagugu-South", K, "Kagugu elevated tank", 1426, 1484, "M11"),
        (13, "K-Ga1N", "Gacuriro-High", GA, "Gacuriro PRV", 1469, 1496, "M16"),
        (14, "K-Ga1S", "Gacuriro-High-South", GA, "Gacuriro PRV", 1430, 1496, "M16"),
        (15, "K-Ga2W", "Gacuriro-Middle-South", GA, "Gacuriro existing reservoir", 1400, 1481, "M14"),
        (16, "K-Ga2N", "Gacuriro-Middle", GA, "Gacuriro existing reservoir", 1400, 1481, "M13"),
        (17, "K-Ga2V", "Gacuriro-Middle-Vision City", GA, "Gacuriro existing reservoir", 1422, 1480, "M14"),
        (18, "K-Ga3W", "Gacuriro-Low-West", GA, "Kagugu elevated tank + PBC", 1375, 1449, "M12"),
        (19, "K-Ga3N", "Gacuriro-Low-North", GA, "Kagugu elevated tank + PBC", 1388, 1462, "M12"),
        (20, "K-Ga3S", "Gacuriro-Low-South", GA, "Gacuriro existing reservoir + PRV", 1382, 1449, "M14"),
        (21, "R-N1N", "Nyarutarama-North-High", GA, "Gacuriro existing reservoir", 1400, 1479, "M15"),
        (23, "R-N1", "Nyarutarama-High", N, "Nyarutarama PRV", 1448, 1483, "M17"),
        (24, "R-N2E", "Nyarutarama-East", N, "Nyarutarama existing reservoir", 1406, 1468, ""),
        (25, "R-N2W", "Nyarutarama-West", N, "Nyarutarama existing reservoir", 1414, 1468, "M18"),
    ]
    df = pd.DataFrame(rows, columns=["jica_id", "code", "name", "large_block", "supply_source",
                                     "alt_min_m", "alt_max_m", "meter_id"])
    df["alt_mid_m"] = (df["alt_min_m"] + df["alt_max_m"]) / 2
    df["value_type"] = "observed"
    df["source"] = T28 + "; meters from Fig 2-2.10 " + pdf_page(135, "2-27")
    df["notes"] = ""
    df.loc[df.code == "R-N1N", "notes"] = (
        "Code says Nyarutarama, but Table 2-2.8 lists it with Gacuriro, it is fed from the Gacuriro reservoir, "
        "and Fig 2-2.4 shades it as Gacuriro (labelled R-NN1). Fig 2-2.10 calls it K-N1N. Team: confirm.")
    df.loc[df.code == "R-N1", "notes"] = "Fig 2-2.10 calls it K-N1S; Fig 2-2.11 calls it Nyarutarama-Elevated."
    df.loc[df.code == "R-N2E", "notes"] = "No meter listed for R-N2E in Fig 2-2.10."
    df.loc[df.code == "K-Gi3N", "notes"] = "Table 2-2.8 gives K-Gi3N and K-Gi3S the same name (Gisozi-Middle)."
    return df


# ---------------------------------------------------------------- flow meters (Fig 2-2.10)
def meters():
    rows = [
        ("LineA_out", "Ntora outlet Line A (DN400)", "Gisozi + Kacyiru (Line A)", 400),
        ("LineA_end", "Ntora Line A end", "Kacyiru (end of Line A)", 400),
        ("LineB_out", "Ntora outlet Line B (DN500)", "Kagugu/Fawe + Gacuriro + Nyarutarama (Line B)", 500),
        ("Kibagabaga", "Kibagabaga branch", "Kibagabaga (outside the 4 large blocks)", 300),
        ("M1", "K-Gi1", "Gisozi", 100), ("M2", "K-Gi2", "Gisozi", 250),
        ("M3", "K-Gi3N", "Gisozi", 200), ("M4", "K-Gi3S", "Gisozi", 300),
        ("M5", "K-Gi4", "Gisozi", 300), ("M6", "K-Gi5", "Gisozi", 100),
        ("M7", "K-F1", "Kagugu/Fawe", 150), ("M8", "K-F2", "Kagugu/Fawe", 300),
        ("M9", "K-K1 & K-K2W", "Kagugu/Fawe", 250), ("M10", "K-KB", "Kagugu/Fawe", 300),
        ("M11", "K-K2S", "Kagugu/Fawe", 300), ("M12", "K-Ga3N & K-Ga3W", "Gacuriro", 300),
        ("M13", "K-Ga2N", "Gacuriro", 300), ("M14", "K-Ga3S & K-Ga2V & K-Ga2W", "Gacuriro", 300),
        ("M15", "R-N1N", "Gacuriro", 300), ("M16", "K-Ga1S & K-Ga1N", "Gacuriro", 300),
        ("M17", "R-N1", "Nyarutarama", 300), ("M18", "R-N2W", "Nyarutarama", 300),
    ]
    df = pd.DataFrame(rows, columns=["id", "blocks", "large_block", "diameter_mm"])
    df["value_type"] = "observed"
    df["source"] = "Fig 2-2.10 flow meter list, " + pdf_page(135, "2-27")
    df["notes"] = ""
    df.loc[df.id == "M15", "notes"] = "R-N1N placed in Gacuriro (see blocks.csv note)."
    df.loc[df.id == "Kibagabaga", "notes"] = "Branch off Line B towards Kibagabaga SR (Fig 2-2.6)."
    return df


# ---------------------------------------------------------------- demands
def demands():
    fig7 = "Fig 2-2.7 (max-day flow map) " + pdf_page(130, "2-22")
    fig3 = "Fig 2-2.3 (North Ring profile) " + pdf_page(118, "2-10")
    rows = [
        # Demand nodes on the hydraulic model map, 2030 MAXIMUM-DAY demand, m3/day.
        # Node name = nearest label on Fig 2-2.6 (PDF p.129). pressure_bar = label on Fig 2-2.8 (PDF p.130).
        ("Ntora ET (Gisozi-Elevated)", "Gisozi", 170, "2030 max day", 1.3, fig7, "approx (map)", ""),
        ("Ntora (Gisozi-High)", "Gisozi", 1650, "2030 max day", None, fig7, "approx (map)",
         "Pressure dot has no readable label (sits next to the 1.3 bar dot)."),
        ("Gisozi-Middle & Low SR", "Gisozi", 2600, "2030 max day", 4.0, fig7, "approx (map)", ""),
        ("Fawe SR", "Kagugu/Fawe", 1750, "2030 max day", 6.9, fig7, "approx (map)", ""),
        ("Kagugu SR", "Kagugu/Fawe", 3900, "2030 max day", 4.6, fig7, "approx (map)", ""),
        ("Batsinda SR", "Kagugu/Fawe", 2780, "2030 max day", 3.9, fig7, "approx (map)", ""),
        ("Gacuriro ET", "Gacuriro", 3290, "2030 max day", 3.7, fig7, "approx (map)",
         "3290 and 6000 sit on the same point; which label is the ET and which the SR is a guess."),
        ("Gacuriro SR", "Gacuriro", 6000, "2030 max day", 3.7, fig7, "approx (map)", "see Gacuriro ET"),
        ("Nyarutarama SR", "Nyarutarama", 3060, "2030 max day", 5.0, fig7, "approx (map)", ""),
        ("Nyarutarama ET / Remera SR4 area", "Nyarutarama", 2500, "2030 max day", 0.5, fig7, "approx (map)",
         "Label sits between Nyarutarama ET and Remera SR4 (Kacyiru); attribution uncertain."),
        ("Remera SR4 / Golf 8 area", "outside network", 100, "2030 max day", 0.5, fig7, "approx (map)",
         "Small node next to the 2500 node, near Remera Golf 8 reservoir."),
        ("Kibagabaga SR", "outside network", 3500, "2030 max day", 1.6, fig7, "approx (map)",
         "Branch off Line B via Gacuriro ET; metered (Kibagabaga meter)."),
        ("Kininya4", "outside network", 1030, "2030 max day", 11.1, fig7, "approx (map)", ""),
        ("Amakawa SR", "outside network", 4700, "2030 max day", 5.6, fig7, "approx (map)", "Gatsata/Karuruma, north-west."),
        ("Kacyiru supply area", "outside network", 6500, "2030 max day", 10.7, fig7, "approx (map)", "End of Line A."),
        ("Kimihurura SR", "outside network", 2000, "2030 max day", 6.7, fig7, "approx (map)", ""),
        ("Golf7 SR", "outside network", 200, "2030 max day", 1.5, fig7, "approx (map)", ""),
        ("Nduba", "outside network", 3500, "2030 max day", 11.1, fig7, "approx (map)", "North Ring. Same value in Fig 2-2.3."),
        ("Birembo PS", "outside network", 1400, "2030 max day", 3.5, fig7, "approx (map)", "North Ring."),
        ("Bumbogo SR", "outside network", 1400, "2030 max day", 0.5, fig7, "approx (map)",
         "Fig 2-2.3 shows Bumbogo demand 10,900 m3/d (mostly above Ntora level, pumped)."),
        ("Masoro SR (Ndera+Bumbogo)", "outside network", 17300, "2030 max day", 1.7, fig7, "approx (map)",
         "Fig 2-2.3 says only ~6,400 m3/d can reach Masoro by gravity (7,800 in brackets)."),
        # Totals printed as numbers in tables / text
        ("Line A (Gisozi), measured", "Gisozi", 3283, "2022 measured daily flow", None,
         "Table 2-2.1, " + pdf_page(113, "2-5"), "observed", "Billed 1,920; NRW 41.5%."),
        ("Line B (Fawe, Kagugu, Batsinda, Gacuriro, Nyarutarama), measured",
         "Kagugu/Fawe + Gacuriro + Nyarutarama", 8670, "2022 measured daily flow", None,
         "Table 2-2.1, " + pdf_page(113, "2-5"), "observed", "Billed 5,464; NRW 37.0%."),
        ("Whole target area, measured", "all 4 large blocks", 11950, "2022 measured daily flow", None,
         "Table 2-2.1, " + pdf_page(113, "2-5"), "observed", "Billed 7,380; NRW 38.2%."),
        ("Whole target area", "all 4 large blocks", 12000, "2021 average distribution", None,
         "Table 2-1.2, " + pdf_page(112, "2-4"), "observed", ""),
        ("Whole target area", "all 4 large blocks", 19400, "2030 average distribution", None,
         "Table 2-1.2, " + pdf_page(112, "2-4") + "; text " + pdf_page(116, "2-8"), "observed", ""),
        ("Whole target area", "all 4 large blocks", 25200, "2030 max day distribution", None,
         "text " + pdf_page(116, "2-8"), "observed", "Current max day quoted as 35,200 in the same paragraph."),
        ("Nduba (North Ring)", "outside network", 3500, "2030 demand", None, fig3, "approx (map)", ""),
        ("Bumbogo (North Ring)", "outside network", 10900, "2030 demand", None, fig3, "approx (map)", ""),
    ]
    return pd.DataFrame(rows, columns=["node_or_area", "large_block", "m3_per_day", "basis",
                                       "pressure_bar", "source", "value_type", "notes"])


# ---------------------------------------------------------------- design rules
def design_rules():
    t12 = "Table 2-2.12, " + pdf_page(128, "2-20")
    rows = [
        ("hazen_williams_C", 110, "-", t12, "observed", "Friction coefficient used by JICA for all pipes."),
        ("min_pipe_diameter_modelled", 50, "mm", t12, "observed", "JICA model includes pipes > 50 mm."),
        ("load_factor", 1.3, "max day / average day", t12 + "; Table 2-2.3 " + pdf_page(114, "2-6"), "observed", ""),
        ("peak_factor", 1.6, "peak hour / average hour", t12 + "; Table 2-2.3 " + pdf_page(114, "2-6"), "observed",
         "Called 'time factor' in Table 2-2.3."),
        ("max_static_pressure", 100, "m", "text " + pdf_page(121, "2-13") + "; Table 2-2.12 " + pdf_page(129, "2-21"),
         "observed", ""),
        ("min_dynamic_pressure", 10, "m", "text " + pdf_page(121, "2-13") + "; Table 2-2.12 " + pdf_page(129, "2-21"),
         "observed", "At the branch of distribution pipes, at peak hour."),
        ("min_residual_head_transmission", 5, "m above reservoir LWL", t12, "observed",
         "For transmission mains at max-day flow."),
        ("design_hydraulic_gradient", 0.005, "m/m", "text " + pdf_page(129, "2-21"), "observed", "About 5 per mil."),
        ("modelled_pressure_min", 0.5, "bar", "Fig 2-2.8 " + pdf_page(130, "2-22"), "approx (map)",
         "Lowest label on the max-day pressure map."),
        ("modelled_pressure_max", 11.1, "bar", "Fig 2-2.8 " + pdf_page(130, "2-22"), "approx (map)",
         "Highest label on the max-day pressure map."),
        ("leakage_per_connection_2021", 260, "L/day/connection", "Fig 2-1.2 + Table 2-1.2 " + pdf_page(112, "2-4"),
         "observed", "Table 2-1.2 prints 0.26 with unit 'L/day/connection'; it means m3 (=260 L). "
                     "Check: 3,870 m3/d leakage / 15,200 connections = 255 L."),
        ("leakage_per_connection_2030_target", 130, "L/day/connection", "Fig 2-1.2 " + pdf_page(112, "2-4"),
         "observed", "Target after the project."),
        ("water_use_per_connection_2021", 490, "L/day/connection", "Fig 2-1.2 " + pdf_page(112, "2-4"), "observed",
         "From the Fig 2-1.2 bar chart. Table 2-1.2 on the same page prints 0.48 (m3 = 480 L). We use 490 from the "
         "figure; the 10 L (2%) gap does not matter for the simulation. Team: pick one if you need it exactly."),
        ("service_connections_2021", 15200, "connections", "Table 2-1.2 " + pdf_page(112, "2-4"), "observed", ""),
        ("leakage_amount_2021", 3870, "m3/day", "Table 2-1.2 " + pdf_page(112, "2-4"), "observed", ""),
        ("nrw_rate", 0.382, "share", "Table 2-2.2 " + pdf_page(113, "2-5"), "observed", ""),
        ("commercial_loss_rate", 0.055, "share", "Table 2-2.2 " + pdf_page(113, "2-5"), "observed", ""),
        ("leakage_rate", 0.327, "share", "Table 2-2.2 " + pdf_page(113, "2-5"), "observed", "Physical loss."),
        ("distribution_main_min_diameter", 160, "mm (HDPE)", "text " + pdf_page(121, "2-13"), "observed",
         "Distribution mains HDPE 160-355 mm (Table 2-2.9)."),
        ("distribution_submain_diameter_range", "63-110", "mm", "text " + pdf_page(121, "2-13"), "observed", ""),
        ("distribution_main_length", 63, "km", "Table 2-2.9 " + pdf_page(126, "2-18"), "observed", "Includes 5% extra."),
        ("distribution_branch_length", 88, "km", "Table 2-2.9 " + pdf_page(126, "2-18"), "observed",
         "Includes 20 km in Batsinda and 5% extra."),
        ("line_A_diameter", 400, "mm (DI)", "Table 2-2.1 note " + pdf_page(113, "2-5"), "observed", "Ntora -> Kacyiru."),
        ("line_B_diameter", 500, "mm (DI)", "Table 2-2.1 note " + pdf_page(113, "2-5"), "observed", "Ntora -> Nyarutarama."),
        ("north_ring_diameter_range", "500-600", "mm", "text " + pdf_page(116, "2-8") + "; Fig 2-2.6 " + pdf_page(129, "2-21"),
         "observed", "Outside the 4 large blocks."),
        ("flow_meters_planned", 20, "electromagnetic, ND100-300", "Table 2-2.15 " + pdf_page(136, "2-28"), "observed",
         "Fig 2-2.10 lists M1-M18 plus 4 trunk/branch meters (22 rows in meters.csv)."),
    ]
    return pd.DataFrame(rows, columns=["parameter", "value", "unit", "source", "value_type", "notes"])


def main():
    JICA.mkdir(parents=True, exist_ok=True)
    b = blocks()
    tables = {"reservoirs": reservoirs(b), "blocks": b, "meters": meters(),
              "demands": demands(), "design_rules": design_rules()}
    for name, df in tables.items():
        df.insert(len(df.columns), "document", JICA_REPORT)
        df.to_csv(JICA / f"{name}.csv", index=False)
        print(f"data/jica/{name}.csv: {len(df)} rows")

    # Sanity checks against numbers JICA prints elsewhere
    b = tables["blocks"]
    assert len(b) == 24 and b.code.is_unique, "JICA lists 24 medium blocks"
    assert b.alt_min_m.min() == 1371 and b.alt_max_m.max() == 1570, "JICA altitude range is 1371-1570 m"
    assert (b.alt_min_m < b.alt_max_m).all()
    r = tables["reservoirs"]
    assumed = r[r.value_type == "assumed"]
    # Where the 100 m static cap bites, the margin is below 25 m; we still want room for >= 5 m of friction
    assert (assumed.head_over_top_m >= MIN_PRESSURE_M + 5).all(), "assumed levels need room for head loss"
    assert (assumed.static_at_bottom_m <= MAX_STATIC_M).all(), "assumed levels break the 100 m static limit"
    print(assumed[["name", "elevation_m", "head_over_top_m", "static_at_bottom_m"]].to_string(index=False))
    d = tables["demands"]
    in_blocks = d[(d.basis == "2030 max day") & d.large_block.isin(["Gisozi", "Kagugu/Fawe", "Gacuriro", "Nyarutarama"])]
    total = in_blocks.m3_per_day.sum()
    print(f"Sum of map demand nodes inside the 4 large blocks: {total:,} m3/day "
          f"(JICA text: 2030 max day 25,200; {100 * (total / 25200 - 1):+.0f}%)")
    print(in_blocks.groupby("large_block").m3_per_day.sum().to_string())
    assert 0.8 < total / 25200 < 1.3, "map demands should be near the JICA 2030 max-day total"
    line_sum = d.loc[d.node_or_area.str.contains("measured") & ~d.node_or_area.str.startswith("Whole"), "m3_per_day"].sum()
    assert abs(line_sum - 11950) <= 5, "Line A + Line B should equal the measured total (Table 2-2.1)"


if __name__ == "__main__":
    main()
