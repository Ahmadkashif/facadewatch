"""Show the recorded test results and score made-up buildings, offline."""

import json
from pathlib import Path

from .model import DATA, load, risk
from .records import NAMES

# Made-up repaired buildings.
BASE = dict.fromkeys(NAMES, 0.0) | {"filings": 2, "wall_brick": 1, "earlier_repair_program": 1, "repair_years": 1.5,
                                    "year_built": 1925, "floors": 9, "homes": 60}  # fmt: skip
PLACES = [
    ("Brick flats, filed safe after repairs", {}),
    ("Same flats, still on a repair programme", {"ended_with_repair_program": 1}),
    ("1960s Bronx tower on a repair programme", {"ended_with_repair_program": 1, "earlier_repair_program": 0, "earlier_unsafe": 1,
                                                 "year_built": 1964, "floors": 16, "homes": 240, "in_bronx": 1, "repair_years": 3}),
    ("Small office block, quick repair", {"homes": 0, "repair_years": 0.4, "year_built": 1910, "floors": 7}),
]  # fmt: skip


def run(out="demo/index.html"):
    r, model = json.loads((DATA / "results.json").read_text()), load()
    made = [{"name": n, "x": BASE | change, "risk": risk(model, list((BASE | change).values()))} for n, change in PLACES]
    data = {"r": r, "m": model, "made": made}
    page = (DATA / "page.html").read_text().replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    return summary(r, made)


def summary(r, made):
    safe, program = r["by_end"]["safe"][-1], r["by_end"]["program"][-1]
    lines = [
        "Recorded results of the held-out test (not recomputed here).",
        f"{r['buildings']:,} New York buildings, filed unsafe and repaired in cycle 8, then filed again in cycle 9.", "",
        f"unsafe again, all of them                 {r['again']:.1%}",
        f"  repair ended as safe                    {safe['again']:.1%} of {safe['buildings']:,}",
        f"  repair ended on a repair programme      {program['again']:.1%} of {program['buildings']:,}", "",
        f"ranking (AUC): facadewatch {r['ours']['auc']:.3f}, last status only {r['simple']['auc']:.3f}", "",
        "Scored now: made-up buildings.",
    ]  # fmt: skip
    return "\n".join(lines + [f"  {b['risk']:>4.0%}  {b['name']}" for b in made])
