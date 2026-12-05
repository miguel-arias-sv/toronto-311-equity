"""Automated checks: python tests/run_checks.py  (after pipeline/run_all.py)

Each check prints PASS or FAIL; the script exits with an error if any check fails.
They test the data repair, the joins and the outputs, not the conclusions.
"""
import json
import pathlib
import sys

import duckdb
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))


def main():
    con = duckdb.connect(str(ROOT / "data" / "toronto_311.duckdb"), read_only=True)
    q = lambda sql: con.sql(sql).fetchall()[0][0]

    # 1. Loading and repair
    n_lines = q("SELECT count(*) FROM raw_lines")
    n_req = q("SELECT count(*) FROM requests")
    check("every line of the source files became one request", n_lines == n_req, f"{n_lines:,} lines, {n_req:,} requests")
    check("no line left with the wrong number of fields", q("SELECT count(*) FROM rejected_lines") == 0)
    check("no placeholder left in division or section names",
          q("SELECT count(*) FROM requests WHERE division LIKE '%§%' OR section LIKE '%§%'") == 0)
    check("text decoded correctly (no 'Ã' mojibake)",
          q("SELECT count(*) FROM requests WHERE request_type LIKE '%Ã%'") == 0)
    check("accented names survive (CaféTO present)",
          q("SELECT count(*) FROM requests WHERE request_type LIKE 'Café%'") > 0)
    check("every creation date parsed", q("SELECT count(*) FROM requests WHERE created_at IS NULL") == 0)
    share_no_ward = q("SELECT avg((ward IS NULL OR ward NOT BETWEEN 1 AND 25)::INT) FROM requests")
    check("fewer than 0.1% of requests lack a valid ward", share_no_ward < 0.001, f"{share_no_ward:.5%}")
    check("2024 and 2025 have all 12 months",
          q("SELECT min(months) FROM months_covered WHERE year IN (2024, 2025)") == 12)

    # 2. Census
    census = pd.read_csv(OUT / "ward_census_2021.csv")
    check("census has the 25 wards, numbered 1-25", sorted(census.ward) == list(range(1, 26)))
    # Statistics Canada randomly rounds counts to multiples of 5, so ward sums can differ slightly from the city total.
    check("ward populations add up to Toronto's 2021 population (2,761,285, within census rounding)",
          abs(int(census.population.sum()) - 2_761_285) <= 50, f"{int(census.population.sum()):,}")
    pct_cols = ["houses_pct", "highrise_pct", "renters_pct", "recent_immigrants_pct", "no_official_language_pct", "low_income_pct"]
    check("all percentages between 0 and 100", bool(((census[pct_cols] >= 0) & (census[pct_cols] <= 100)).all().all()))
    check("every ward has a name", census.ward_name.notna().all())

    # 3. Groups
    check("every request type assigned to a group",
          q("SELECT count(*) FROM request_groups WHERE grp = 'unassigned'") == 0)
    check("group mapping covers every request",
          q("SELECT sum(n_requests) FROM request_groups") == n_req)

    # 4. Rates and outputs
    ws = pd.read_csv(OUT / "ward_summary.csv")
    check("ward summary has 25 rows", len(ws) == 25)
    rate_cols = ["public_space", "household", "neighbour_bylaw", "animals", "other", "all_requests"]
    check("all rates positive and below 1,000 per 1,000", bool(((ws[rate_cols] > 0) & (ws[rate_cols] < 1000)).all().all()))
    recomputed = q("""SELECT sum(n_requests) FROM ward_year_group WHERE year IN (2024, 2025)""")
    direct = q("""SELECT count(*) FROM requests WHERE year IN (2024, 2025) AND ward BETWEEN 1 AND 25""")
    check("rate table counts match the request table", recomputed == direct, f"{recomputed:,} vs {direct:,}")
    key = json.loads((OUT / "key_numbers.json").read_text(encoding="utf-8"))
    check("key numbers written", "model_B_income_elasticity" in key)
    for f in ["public_space_vs_income.png", "groups_by_income_third.png", "houses_share.png"]:
        check(f"figure {f} exists", (OUT / "figures" / f).stat().st_size > 10_000)

    # 5. Website data
    site = ROOT / "site" / "data"
    gj = json.loads((site / "wards.geojson").read_text(encoding="utf-8"))
    check("map has the 25 wards, each with its numbers",
          sorted(f["properties"]["ward"] for f in gj["features"]) == list(range(1, 26)))
    check("map shapes are drawn clockwise (what the browser map library needs)",
          all(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(p[0], p[0][1:])) < 0
              for f in gj["features"] for p in f["geometry"]["coordinates"]))
    check("ward explorer has the top request types for every ward", pd.read_csv(site / "top_types.csv").ward.nunique() == 25)

    print(f"\n{sum(results)} of {len(results)} checks passed")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
