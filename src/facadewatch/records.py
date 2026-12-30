"""Follow each building from one inspection cycle to the next."""

import csv
import datetime as dt
import math
from collections import defaultdict

BOROUGHS = {"Manhattan": 1, "Bronx": 2, "Brooklyn": 3, "Queens": 4, "Staten Island": 5}
STATUSES = ("SAFE", "SWARMP", "UNSAFE")  # SWARMP: safe with a repair and maintenance program
NO_BUILDING = {"", "1000000", "2000000", "3000000", "4000000", "5000000"}
FILING_COLUMNS = {"control_no", "filing_type", "cycle", "bin", "borough", "block", "lot", "filing_date", "filing_status",
                  "prior_status", "exterior_wall_type_s_", "exterior_wall_material_s_"}  # fmt: skip
LOT_COLUMNS = {"borocode", "block", "lot", "yearbuilt", "numfloors", "unitsres", "landmark"}
WALLS = ("BRICK", "TERRA COTTA", "CONCRETE", "STONE", "STEEL", "STUCCO", "CAVITY", "LOAD")
NAMES = (
    "ended_with_repair_program", "earlier_unsafe", "earlier_repair_program", "earlier_unknown", "repair_years", "filings",
    "in_brooklyn", "in_bronx", "in_queens", *("wall_" + w.lower().replace(" ", "_") for w in WALLS),
    "year_built", "floors", "homes", "landmark",
)  # fmt: skip


def rows(path, needed):
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        lost = needed - set(r.fieldnames or [])
        if lost:
            raise ValueError(f"{path} needs the columns {', '.join(sorted(lost))}")
        yield from r


def number(text):
    try:
        v = float(text)
    except (TypeError, ValueError):
        return 0.0
    return v if math.isfinite(v) else 0.0


def day(row):
    return dt.date.fromisoformat(row["filing_date"][:10])


def place(row):
    return BOROUGHS.get(row["borough"], 0), int(number(row["block"])), int(number(row["lot"]))


def read_filings(path):
    """{cycle: {building: [filings, oldest first]}}. Rows the city made for missing reports are left out, and so are
    buildings with more than one report series in a cycle, because the parts can't be matched across cycles."""
    out = defaultdict(lambda: defaultdict(list))
    for r in rows(path, FILING_COLUMNS):
        if r["filing_status"] in STATUSES and r["filing_date"] and r["cycle"].isdigit() and r["bin"] not in NO_BUILDING:
            out[int(r["cycle"])][r["bin"]].append(r)
    return {c: {b: sorted(w, key=lambda r: r["filing_date"]) for b, w in v.items() if len({r["control_no"] for r in w}) == 1}
            for c, v in out.items()}  # fmt: skip


def read_lots(path):
    return {(int(number(r["borocode"])), int(number(r["block"])), int(number(r["lot"]))): r for r in rows(path, LOT_COLUMNS)}


def first_report(filings):
    return min(filings, key=lambda r: (r["filing_type"] != "Initial", r["filing_date"]))


def repaired(filings):
    """Filed unsafe first, and by the last filing no longer unsafe."""
    return filings[0]["filing_status"] == "UNSAFE" and filings[-1]["filing_status"] != "UNSAFE"


def features(filings, lot):
    a, z = filings[0], filings[-1]
    walls = " ".join(r["exterior_wall_type_s_"] + ";" + r["exterior_wall_material_s_"] for r in filings).upper()
    lot = lot or {}
    before = a["prior_status"]
    x = [z["filing_status"] == "SWARMP", before == "UNSAFE", before == "SWARMP", before not in STATUSES,
         (day(z) - day(a)).days / 365.25, len(filings), *(a["borough"] == b for b in ("Brooklyn", "Bronx", "Queens")),
         *(w in walls for w in WALLS), number(lot.get("yearbuilt")), number(lot.get("numfloors")),
         number(lot.get("unitsres")), bool(lot.get("landmark"))]  # fmt: skip
    return [float(v) for v in x]


def table(filings, lots, cycle):
    """One row per building repaired in `cycle` and filed again in the next: building, lot, features, unsafe again?"""
    out = []
    for b, w in filings.get(cycle, {}).items():
        later = filings.get(cycle + 1, {}).get(b)
        if not later:
            continue
        after = first_report(later)
        w = [r for r in w if r["filing_date"] < after["filing_date"]]
        if w and repaired(w):
            out.append((b, place(w[0]), features(w, lots.get(place(w[0]))), after["filing_status"] == "UNSAFE"))
    return out
