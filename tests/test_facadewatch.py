import csv
import json
import os
import random
import re
from pathlib import Path

import pytest

from facadewatch import cli, demo, records
from facadewatch.model import DATA, load, risk

COLUMNS = sorted(records.FILING_COLUMNS)
LOT = {"borocode": "1", "block": "10", "lot": "1", "yearbuilt": "1925", "numfloors": "9", "unitsres": "60", "landmark": ""}


def filing(b, cycle, date, status, kind="Initial", **more):
    row = {"bin": b, "cycle": str(cycle), "filing_date": date + "T00:00:00.000", "filing_status": status, "filing_type": kind,
           "control_no": f"{b}-{cycle}", "borough": "Manhattan", "block": "10", "lot": "1", "prior_status": "SWARMP",
           "exterior_wall_type_s_": "Brick", "exterior_wall_material_s_": ""}  # fmt: skip
    return row | more


def write(path, rows, columns=COLUMNS):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return str(path)


def cases(tmp_path, rows):
    return records.table(records.read_filings(write(tmp_path / "f.csv", rows)), {}, 8)


REPAIR = [filing("1000001", 8, "2015-05-01", "UNSAFE"), filing("1000001", 8, "2016-11-01", "SWARMP", "Amended")]


def test_only_repaired_buildings_with_a_next_report_count(tmp_path):
    rows = REPAIR + [
        filing("1000001", 9, "2020-06-01", "UNSAFE"),
        filing("1000002", 8, "2015-05-01", "UNSAFE"), filing("1000002", 9, "2020-06-01", "UNSAFE"),  # never repaired
        filing("1000003", 8, "2015-05-01", "SAFE"), filing("1000003", 9, "2020-06-01", "UNSAFE"),  # was never unsafe
        filing("1000004", 8, "2015-05-01", "UNSAFE"), filing("1000004", 8, "2016-05-01", "SAFE", "Amended"),  # not filed again
    ]  # fmt: skip
    assert [(b, y) for b, _, _, y in cases(tmp_path, rows)] == [("1000001", True)]


def test_rows_made_for_missing_reports_are_not_outcomes(tmp_path):
    missing = filing("1000001", 9, "2020-02-21", "No Report Filed", "Auto-Generated")
    assert cases(tmp_path, [*REPAIR, missing]) == []
    later = filing("1000001", 9, "2023-06-01", "SAFE")
    assert [y for *_, y in cases(tmp_path, [*REPAIR, missing, later])] == [False]


def test_the_outcome_is_the_first_report_not_the_later_repair(tmp_path):
    rows = [*REPAIR, filing("1000001", 9, "2022-06-01", "SAFE", "Amended"), filing("1000001", 9, "2020-06-01", "UNSAFE")]
    assert [y for *_, y in cases(tmp_path, rows)] == [True]


def test_nothing_filed_after_the_next_report_is_used(tmp_path):
    """A late amendment to the old cycle must not turn an unrepaired building into a repaired one, or change features."""
    outcome = filing("1000001", 9, "2020-06-01", "UNSAFE")
    late = filing("1000001", 8, "2021-01-01", "SAFE", "Amended", exterior_wall_type_s_="Stucco")
    assert cases(tmp_path, [REPAIR[0], outcome, late]) == []
    assert cases(tmp_path, [*REPAIR, outcome, late]) == cases(tmp_path, [*REPAIR, outcome])


def test_buildings_that_cannot_be_matched_are_left_out(tmp_path):
    rows = [*REPAIR, filing("1000001", 9, "2020-06-01", "UNSAFE")]
    twice = filing("1000001", 8, "2015-06-01", "SAFE", control_no="other")
    assert cases(tmp_path, [*rows, twice]) == []
    assert cases(tmp_path, [r | {"bin": "1000000"} for r in rows]) == []  # the city's placeholder number


def test_features(tmp_path):
    x = dict(zip(records.NAMES, records.features(REPAIR, LOT), strict=True))
    assert x["ended_with_repair_program"] == 1 and x["earlier_repair_program"] == 1 and x["earlier_unsafe"] == 0
    assert x["repair_years"] == pytest.approx(1.5, abs=0.02) and x["filings"] == 2
    assert (x["wall_brick"], x["wall_stucco"], x["year_built"], x["floors"], x["homes"]) == (1, 0, 1925, 9, 60)
    assert records.features(REPAIR, None)[-4:] == [0, 0, 0, 0]


def test_stored_trees_score_like_the_fitted_ones():
    np = pytest.importorskip("numpy")
    from facadewatch import train

    rng = np.random.default_rng(1)
    x = np.column_stack([rng.integers(0, 2, (900, len(records.NAMES) - 4)), rng.normal(50, 20, (900, 4))]).astype(float)
    y = (rng.random(900) < 0.1 + 0.4 * x[:, 0] * (x[:, -1] > 50)).astype(int)
    fitted = train.kinds()["trees, 4 leaves"]().fit(x, y)
    ours = [risk(train.export(fitted), v) for v in x]
    assert np.allclose(ours, fitted.predict_proba(x)[:, 1])


def test_scores_with_ties_do_not_depend_on_order():
    np = pytest.importorskip("numpy")
    from facadewatch import train

    y, s = np.array([1, 0, 1, 0, 0, 0, 1, 0, 0, 0]), np.array([0.4] * 4 + [0.1] * 6)
    i = np.random.default_rng(2).permutation(10)
    assert train.score(y, s) == pytest.approx(train.score(y[i], s[i]))
    assert train.top_rate(y, s) == pytest.approx(0.5)
    assert train.auc(y, s) == pytest.approx((2 * (5 + 2 * 0.5) + 5 * 0.5) / 21)


def test_training_runs_and_keeps_the_last_cycle_apart(tmp_path):
    pytest.importorskip("sklearn")
    from facadewatch import train

    r, rows = random.Random(3), []
    for b in range(1500):
        name, years = str(1100000 + b), r.randrange(4)
        bad = years in (1, 2)  # a curved pattern, which a straight-line model can't follow
        for c, year in ((6, 2010), (7, 2015), (8, 2020), (9, 2025)):
            again = r.random() < (0.6 if bad else 0.1)
            here = {"block": str(b), "lot": "1"}
            rows += [filing(name, c, f"{year}-05-01", "UNSAFE" if c < 9 or again else "SAFE", **here)]
            if c < 9:
                rows += [filing(name, c, f"{year + years}-06-01", "SAFE", "Amended", **here)]
    lots = write(tmp_path / "l.csv", [LOT], sorted(records.LOT_COLUMNS))

    def model(rows):
        out = train.run(write(tmp_path / "f.csv", rows), lots, tmp_path / "out")
        return out, (tmp_path / "out/model.json").read_text()

    chance = {}
    for row in rows:
        chance.setdefault(row["bin"], set()).add(row["filing_date"][:4])
    for row in rows:  # give the middle cycles mixed outcomes too
        if row["cycle"] in "78" and row["filing_type"] == "Initial":
            curved = "2011" in chance[row["bin"]] or "2012" in chance[row["bin"]]
            row["filing_status"] = "UNSAFE" if r.random() < (0.9 if curved else 0.3) else "SAFE"
    first, a = model(rows)
    flipped = [q | {"filing_status": "SAFE"} if q["cycle"] == "9" and int(q["bin"]) % 2 else q for q in rows]
    second, b = model(flipped)
    assert a == b and first["again"] != second["again"]


def test_rank_command(tmp_path, capsys):
    rows = [*REPAIR, filing("1000002", 8, "2015-05-01", "UNSAFE"), filing("1000002", 8, "2016-05-01", "SAFE", "Amended"),
            filing("1000003", 8, "2015-05-01", "UNSAFE"), filing("1000003", 8, "2016-05-01", "SAFE", "Amended"),
            filing("1000003", 9, "2020-05-01", "SAFE")]  # fmt: skip
    f, lots = write(tmp_path / "f.csv", rows), write(tmp_path / "l.csv", [LOT], sorted(records.LOT_COLUMNS))
    assert cli.main(["rank", "--filings", f, "--lots", lots, "--cycle", "8"]) == 0
    out = list(csv.DictReader(capsys.readouterr().out.splitlines()))
    assert [r["building"] for r in out] == ["1000001", "1000002"]  # the third has already been filed again
    assert float(out[0]["risk"]) > float(out[1]["risk"])
    for extra, text in ((["--cycle", "5"], "no filings for cycle 5"), (["--cycle", "9"], "no building repaired"), (["--cycle", "8", "--top", "0"], "--top")):
        assert cli.main(["rank", "--filings", f, "--lots", lots, *extra]) == 2
        assert text in capsys.readouterr().err
    assert cli.main(["rank", "--filings", lots, "--lots", lots, "--cycle", "8"]) == 2
    assert "needs the columns" in capsys.readouterr().err


def test_demo_is_self_contained_and_labelled(tmp_path, capsys):
    out = tmp_path / "demo/index.html"
    assert cli.main(["demo", "--out", str(out)]) == 0
    text, page = capsys.readouterr().out, out.read_text()
    assert "not recomputed here" in text and "made-up" in text and "made up" in page
    assert not re.search(r"(src|href)=|@import|url\(|fetch\(", page) and "/*DATA*/" not in page
    assert "did not beat the simple rule in the top fifth" in page


def test_page_claims_match_the_results():
    r = json.loads((DATA / "results.json").read_text())
    assert r["gain_95"]["auc"][0] > 0
    assert r["ours"]["top"] < r["simple"]["top"] and r["gain_95"]["brier"][0] < 0 < r["gain_95"]["brier"][1]
    made = [risk(load(), list((demo.BASE | c).values())) for _, c in demo.PLACES]
    assert made[1] > made[0]


def test_no_building_records_are_shipped():
    assert {p.name for p in DATA.iterdir()} == {"model.json", "results.json", "page.html"}
    assert not re.search(r"\b[1-5]\d{6}\b", (DATA / "results.json").read_text())


@pytest.mark.skipif("FACADEWATCH_DATA" not in os.environ, reason="needs the city's files, see DATA_LICENSES.md")
def test_published_results_repeat_on_the_real_files(tmp_path):
    from facadewatch import train

    d = Path(os.environ["FACADEWATCH_DATA"])
    train.run(d / "facades.csv", d / "lots.csv", tmp_path)
    for name in ("model.json", "results.json"):
        ours, new = json.loads((DATA / name).read_text()), json.loads((tmp_path / name).read_text())
        assert json.dumps(new) == json.dumps(ours)
