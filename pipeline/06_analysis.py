"""Models, tables and figures from the ward rates built in DuckDB.

Called by run_all.py with an open DuckDB connection. Writes to outputs/:
  ward_summary.csv, ward_year_group_rates.csv, request_groups.csv, model_results.csv,
  key_numbers.json, figures/*.png

With 25 wards, every model here is descriptive: it says which ward traits go together with more or
fewer requests, not what causes them. Standard errors are HC3 (robust to unequal variances, and the
safer choice with few observations).
"""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

OUT = pathlib.Path("outputs")
FIG = OUT / "figures"
CORE = [10, 11, 13]  # Spadina-Fort York, University-Rosedale, Toronto Centre: downtown, many commuters and visitors

GROUP_LABELS = {
    "public_space": "Public space",
    "household": "Household\nservices",
    "neighbour_bylaw": "Neighbour and\nbylaw complaints",
    "animals": "Animals",
    "other": "Other",
}


def fit(formula, data, label):
    m = smf.ols(formula, data=data).fit(cov_type="HC3")
    rows = []
    for term in m.params.index:
        rows.append({
            "model": label, "formula": formula, "term": term,
            "coef": m.params[term], "se_hc3": m.bse[term], "p_value": m.pvalues[term],
            "n": int(m.nobs), "r2": m.rsquared,
        })
    return rows


def main(con):
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)

    ws = con.sql("SELECT * FROM ward_summary").df()
    wyg = con.sql("SELECT * FROM ward_year_group").df()
    groups = con.sql("SELECT * FROM request_groups ORDER BY grp, n_requests DESC").df()
    ws.to_csv(OUT / "ward_summary.csv", index=False)
    wyg.to_csv(OUT / "ward_year_group_rates.csv", index=False)
    groups.to_csv(OUT / "request_groups.csv", index=False)

    d = ws.copy()
    d["log_income"] = np.log(d["median_hh_income"])
    d["core"] = d["ward"].isin(CORE).astype(int)
    for g in ["public_space", "household", "neighbour_bylaw", "animals", "all_requests"]:
        d[f"log_{g}"] = np.log(d[g])

    rows = []
    rows += fit("log_public_space ~ log_income", d, "A. Public space: income only")
    rows += fit("log_public_space ~ log_income + houses_pct + core", d, "B. Public space: + housing, downtown")
    rows += fit("log_public_space ~ log_income + houses_pct + core + recent_immigrants_pct + no_official_language_pct",
                d, "C. Public space: + newcomers, language")
    rows += fit("log_public_space ~ log_income + houses_pct", d[d.core == 0], "D. Public space: without downtown wards")
    rows += fit("log_household ~ log_income + houses_pct + core", d, "E. Household services")
    rows += fit("log_neighbour_bylaw ~ log_income + houses_pct + core", d, "F. Neighbour and bylaw complaints")
    res = pd.DataFrame(rows)
    res.round(4).to_csv(OUT / "model_results.csv", index=False)

    # 2026 (Jan-Oct) against 2025 (Jan-Oct): do the ward rankings hold?
    same_months = con.sql("""
        SELECT r.year, r.ward, count(*) AS n
        FROM requests r JOIN request_groups g USING (division, section, request_type)
        WHERE g.grp = 'public_space' AND r.ward BETWEEN 1 AND 25 AND r.month <= 10 AND r.year IN (2025, 2026)
        GROUP BY ALL
    """).df().pivot(index="ward", columns="year", values="n")
    rank_corr = same_months[2025].rank().corr(same_months[2026].rank())

    # Key numbers for the README and the website
    lo = d.nsmallest(5, "median_hh_income")
    hi = d.nlargest(5, "median_hh_income")
    b = res[(res.model.str.startswith("B.")) & (res.term == "log_income")].iloc[0]
    hcoef = res[(res.model.str.startswith("B.")) & (res.term == "houses_pct")].iloc[0]
    key = {
        "requests_total": int(con.sql("SELECT count(*) FROM requests").fetchall()[0][0]),
        "requests_2024_2025": int(con.sql("SELECT count(*) FROM requests WHERE year IN (2024, 2025)").fetchall()[0][0]),
        "public_space_per_1000": {
            "city_median_ward": float(d.public_space.median()),
            "lowest_income_5_wards": float(lo.public_space.mean()),
            "highest_income_5_wards": float(hi.public_space.mean()),
            "min": [d.loc[d.public_space.idxmin(), "ward_name"], float(d.public_space.min())],
            "max": [d.loc[d.public_space.idxmax(), "ward_name"], float(d.public_space.max())],
        },
        "corr_log_income": {g: float(np.corrcoef(d.log_income, d[f"log_{g}"])[0, 1])
                            for g in ["public_space", "household", "neighbour_bylaw", "animals", "all_requests"]},
        "model_B_income_elasticity": [float(b.coef), float(b.se_hc3), float(b.p_value)],
        "model_B_houses_pct": [float(hcoef.coef), float(hcoef.se_hc3), float(hcoef.p_value)],
        "rank_corr_public_space_2025_vs_2026_jan_oct": float(rank_corr),
    }
    (OUT / "key_numbers.json").write_text(json.dumps(key, indent=2, ensure_ascii=False), encoding="utf-8")

    # Figure 1: public-space requests vs income
    fig, ax = plt.subplots(figsize=(8, 5.5))
    colors = np.where(d.core == 1, "#c0392b", "#1f5f99")
    ax.scatter(d.median_hh_income / 1000, d.public_space, c=colors, s=40)
    for _, r in d.iterrows():
        ax.annotate(r.ward_name, (r.median_hh_income / 1000, r.public_space), fontsize=7,
                    xytext=(4, 2), textcoords="offset points", color="#333")
    ax.set_xlabel("Median household income, 2020 ($ thousands)")
    ax.set_ylabel("Public-space requests per 1,000 residents per year")
    ax.set_title("Public-space 311 requests by ward, Toronto 2024-2025\n(red = downtown wards with many commuters and visitors)", fontsize=10)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "public_space_vs_income.png", dpi=150)
    plt.close(fig)

    # Figure 2: each group, by income third of wards
    d["income_third"] = pd.qcut(d.median_hh_income.rank(method="first"), 3, labels=["Lower-income wards", "Middle", "Higher-income wards"])
    g = d.groupby("income_third", observed=True)[list(GROUP_LABELS)[:4]].mean()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(4)
    for i, (third, vals) in enumerate(g.iterrows()):
        ax.bar(x + (i - 1) * 0.27, vals.values, width=0.27, label=third,
               color=["#9ecae1", "#4292c6", "#08519c"][i])
    ax.set_xticks(x, [GROUP_LABELS[k] for k in g.columns], fontsize=9)
    ax.set_ylabel("Requests per 1,000 residents per year")
    ax.set_title("311 requests by type and ward income, Toronto 2024-2025 (average of wards)", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "groups_by_income_third.png", dpi=150)
    plt.close(fig)

    # Figure 3: houses share vs public-space and household rates
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), sharex=True)
    for ax, col, title in [(axes[0], "household", "Household services"), (axes[1], "public_space", "Public space")]:
        ax.scatter(d.houses_pct, d[col], c=colors, s=30)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("Homes that are houses (%)")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("Requests per 1,000 residents per year")
    fig.tight_layout()
    fig.savefig(FIG / "houses_share.png", dpi=150)
    plt.close(fig)

    return key, res
