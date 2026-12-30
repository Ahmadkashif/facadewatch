"""Rank repaired building facades by the risk of being filed unsafe again."""

import argparse
import csv
import sys
import time
from pathlib import Path

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(prog="facadewatch", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("demo", help="show the recorded test results and score made-up buildings, offline")
    p.add_argument("--out", default="demo/index.html")
    for name, text in (("rank", "rank buildings repaired in one cycle and not filed again yet, as CSV"), ("train", "tune, fit and test again")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--filings", required=True, help="the city's facade filings, CSV")
        p.add_argument("--lots", required=True, help="the city's property table, CSV")
        if name == "rank":
            p.add_argument("--cycle", type=int, required=True, help="the inspection cycle of the repair")
            p.add_argument("--top", type=int, default=50)
        else:
            p.add_argument("--out", default="data/model")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            from . import demo

            start = time.time()
            print(demo.run(args.out))
            print(f"wrote {args.out} in {time.time() - start:.1f}s")
        elif args.command == "rank":
            rank(args)
        else:
            from .train import run

            r = run(args.filings, args.lots, args.out)
            print(f"AUC {r['ours']['auc']:.3f}, simple rule {r['simple']['auc']:.3f}. Wrote {Path(args.out)}")
    except ImportError as e:
        print(f"facadewatch: training needs scikit-learn ({e}). Run it with uv, which installs it", file=sys.stderr)
        return 2
    except (ValueError, OSError) as e:
        print(f"facadewatch: {e}", file=sys.stderr)
        return 2
    return 0


def rank(args):
    from .model import load, risk
    from .records import features, place, read_filings, read_lots, repaired

    if args.top < 1:
        raise ValueError("--top must be at least 1")
    filings, lots, model = read_filings(args.filings), read_lots(args.lots), load()
    if args.cycle not in filings:
        raise ValueError(f"no filings for cycle {args.cycle}; the file has {', '.join(map(str, sorted(filings))) or 'none'}")
    found = [(risk(model, features(w, lots.get(place(w[0])))), b, w[-1]) for b, w in filings[args.cycle].items()
             if repaired(w) and b not in filings.get(args.cycle + 1, {})]
    if not found:
        raise ValueError(f"no building repaired in cycle {args.cycle} is still waiting for its next report")
    w = csv.writer(sys.stdout)
    w.writerow(["rank", "building", "risk", "last_status", "last_filing"])
    for i, (p, b, last) in enumerate(sorted(found, key=lambda t: (-t[0], t[1]))[: args.top], 1):
        w.writerow([i, b, round(p, 3), last["filing_status"], last["filing_date"][:10]])
