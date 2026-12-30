"""Choose a model on cycle 6 to 7, fit on cycles 6 to 8, and test on repairs of cycle 8 filed again in cycle 9."""

import json
from pathlib import Path

import numpy as np

from . import model as md
from . import records

FIT, HELD_OUT = (6, 7), 8  # the cycle of the repair; the outcome is in the next one
TOP = 0.2
ROUNDS = 1000


def kinds():
    from sklearn.ensemble import HistGradientBoostingClassifier as Trees
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    trees = dict(max_iter=60, learning_rate=0.05, min_samples_leaf=60, early_stopping=False, random_state=0)
    return {
        "logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=1000)),
        "trees, 4 leaves": lambda: Trees(max_leaf_nodes=4, **trees),
        "trees, 6 leaves": lambda: Trees(max_leaf_nodes=6, **trees),
    }


def auc(y, s):
    v = np.sort(s)
    rank = (np.searchsorted(v, s, "left") + np.searchsorted(v, s, "right") + 1) / 2
    n = y.sum()
    return float((rank[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n)))


def top_rate(y, s, share=TOP):
    """Share unsafe again among the top-scored buildings. Ties at the cut count in part."""
    k = max(1, int(len(y) * share))
    cut = np.sort(s)[::-1][k - 1]
    above, tied = s > cut, s == cut
    return float((y[above].sum() + (k - above.sum()) * y[tied].mean()) / k)


def score(y, s):
    return {"auc": auc(y, s), "top": top_rate(y, s), "brier": float(((s - y) ** 2).mean()), "said": float(s.mean())}


def export(fitted):
    """The boosted trees as plain lists."""
    trees = []
    for (p,) in fitted._predictors:
        trees.append([[float(n["value"])] if n["is_leaf"] else [int(n["feature_idx"]), float(n["num_threshold"]), int(n["left"]), int(n["right"])]
                      for n in p.nodes])  # fmt: skip
    return {"names": list(records.NAMES), "start": float(np.ravel(fitted._baseline_prediction)[0]), "trees": trees}


def gains(y, ours, simple, lots, seed=37):
    """95% intervals of the gains. Whole tax lots are resampled, because a complex's buildings are filed together."""
    _, inv = np.unique(np.array(lots), axis=0, return_inverse=True)
    parts = np.split(np.argsort(inv, kind="stable"), np.cumsum(np.bincount(inv))[:-1])
    rng, out = np.random.default_rng(seed), []
    for _ in range(ROUNDS):
        i = np.concatenate([parts[k] for k in rng.integers(len(parts), size=len(parts))])
        a, b = score(y[i], ours[i]), score(y[i], simple[i])
        out.append([a["auc"] - b["auc"], a["top"] - b["top"], b["brier"] - a["brier"]])
    low, high = np.quantile(out, [0.025, 0.975], axis=0)
    return {k: [float(low[j]), float(high[j])] for j, k in enumerate(("auc", "top", "brier"))}, len(parts)


def run(filings, lots, out):
    f, land = records.read_filings(filings), records.read_lots(lots)
    data = {}
    for c in (*FIT, HELD_OUT):
        t = records.table(f, land, c)
        data[c] = np.array([r[2] for r in t]), np.array([r[3] for r in t], int), [r[1] for r in t]
    (ax, ay, _), (bx, by, _), (x, y, where) = (data[c] for c in (*FIT, HELD_OUT))
    tried = {}
    for name, make in kinds().items():
        p = make().fit(ax, ay).predict_proba(bx)[:, 1]
        tried[name] = {"auc": auc(by, p), "brier": float(((p - by) ** 2).mean())}
    chosen = min(tried, key=lambda k: tried[k]["brier"])
    if not chosen.startswith("trees"):
        raise ValueError("the logistic model won the tuning; the scorer only reads trees")
    fx, fy = np.vstack([ax, bx]), np.concatenate([ay, by])
    model = export(kinds()[chosen]().fit(fx, fy))
    ours = np.array([md.risk(model, v) for v in x])
    rate = [float(fy[fx[:, 0] == v].mean()) for v in (0, 1)]
    simple = np.where(x[:, 0] == 1, rate[1], rate[0])
    interval, places = gains(y, ours, simple, where)
    order = np.argsort(ours, kind="stable")
    results = {
        "buildings": len(y), "lots": places, "again": float(y.mean()), "fit": len(fy), "chosen": chosen, "tuning": tried,
        "ours": score(y, ours), "simple": score(y, simple), "gain_95": interval,
        "by_end": {k: [{"cycle": c, "buildings": int((data[c][0][:, 0] == v).sum()), "again": float(data[c][1][data[c][0][:, 0] == v].mean())}
                       for c in data] for v, k in ((0, "safe"), (1, "program"))},
        "bands": [{"said": float(ours[g].mean()), "again": float(y[g].mean()), "buildings": len(g)} for g in np.array_split(order, 5)],
        "status": {}, "in_lots": float(np.mean([w in land for w in where])),
    }  # fmt: skip
    for c in data:  # every building, not only repaired ones, for context
        for b, w in f[c].items():
            if b in f.get(c + 1, {}):
                after = records.first_report(f[c + 1][b])
                w = [r for r in w if r["filing_date"] < after["filing_date"]]
                if w and c == HELD_OUT:
                    s = results["status"].setdefault(w[0]["filing_status"] + " to " + w[-1]["filing_status"], [0, 0])
                    s[0] += 1
                    s[1] += after["filing_status"] == "UNSAFE"
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.json").write_text(json.dumps(model) + "\n")
    (out / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    return results
