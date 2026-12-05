"""Shared paths and helpers for the data-prep scripts.

All paths are relative to the repo root, so the scripts work on any machine.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WASAC = ROOT / "data" / "wasac"           # private, git-ignored
JICA = ROOT / "data" / "jica"             # small extracted tables, committed
PROCESSED = ROOT / "data" / "processed"   # private derived tables, git-ignored

# The four JICA large blocks we use as simulation zones (JICA PDF p.121, report p.2-13)
ZONES = ["Gisozi", "Kagugu/Fawe", "Gacuriro", "Nyarutarama"]
OUTSIDE = "outside network"

# Short citation for the JICA report, used in every "source" column
JICA_REPORT = "JICA North-Central Kigali Prep. Survey (Oct 2022)"


def pdf_page(pdf, report):
    """Citation string with both the PDF page number and the printed report page."""
    return f"PDF p.{pdf} (report p.{report})"
