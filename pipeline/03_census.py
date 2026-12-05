"""Extract the 2021 Census variables for Toronto's 25 wards from the City's Ward Profiles workbook.

Writes outputs/ward_census_2021.csv (one row per ward). Labels in the workbook repeat (for example
"Part of a condominium" appears under both Owned and Rented), so each variable is located by its exact
row label *and* checked against the label of the section it belongs to.
Source: City of Toronto, Ward Profiles (25-Ward Model), 2021 Census (Statistics Canada custom tabulation).
"""
import pathlib

import pandas as pd

RAW = pathlib.Path("data/raw")
OUT = pathlib.Path("outputs")
WORKBOOK = next(RAW.glob("2023-wardprofiles-2011-2021-censusdata*.xlsx"))
NAMES = RAW / "25-wardnames-numbers.xlsx"
SHEET = "2021 One Variable"
WARD_COLS = range(2, 27)  # column 1 is the City total, columns 2-26 are Wards 1-25


def main():
    df = pd.read_excel(WORKBOOK, SHEET, header=None)
    labels = df.iloc[:, 0].fillna("").map(lambda s: str(s).strip())

    def row_after(anchor, label):
        """Values of the first row called `label` at or after the row called `anchor`."""
        start = labels[labels.str.startswith(anchor)].index[0]
        hits = labels[(labels.index >= start) & (labels == label)]
        if hits.empty:
            raise KeyError(f"{label!r} not found after {anchor!r}")
        i = hits.index[0]
        return df.iloc[i, list(WARD_COLS)].astype(float).to_numpy(), float(df.iloc[i, 1])

    get = {}
    for key, anchor, label in [
        ("population", "Total - Age", "Total - Age"),
        ("dwellings", "Total - Occupied private dwellings by structural type", "Total - Occupied private dwellings by structural type of dwelling - 25% sample data"),
        ("single_detached", "Total - Occupied private dwellings by structural type", "Single-detached house"),
        ("semi_detached", "Total - Occupied private dwellings by structural type", "Semi-detached house"),
        ("row_house", "Total - Occupied private dwellings by structural type", "Row house"),
        ("apt_5plus", "Total - Occupied private dwellings by structural type", "Apartment in a building that has five or more storeys"),
        ("tenure_total", "Total - Tenure", "Total - Tenure (includes band housing)"),
        ("renters", "Total - Tenure", "Rented"),
        ("imm_total", "Total - Immigrant status and period of immigration", labels[labels.str.startswith("Total - Immigrant status and period of immigration")].iloc[0]),
        ("recent_imm", "Total - Immigrant status and period of immigration", "2016 to 2021"),
        ("lang_total", "Total - Knowledge of official languages", labels[labels.str.startswith("Total - Knowledge of official languages")].iloc[0]),
        ("no_official_lang", "Total - Knowledge of official languages", "Neither English nor French"),
        ("median_hh_income", "Median total income of households in 2020", labels[labels.str.startswith("Median total income of households in 2020")].iloc[0]),
        ("low_income_pct", "Prevalence of low income based on the Low-income measure, after tax", labels[labels.str.startswith("Prevalence of low income based on the Low-income measure, after tax")].iloc[0]),
    ]:
        get[key], _ = row_after(anchor, label)

    w = pd.DataFrame({"ward": range(1, 26)})
    names = pd.read_excel(NAMES)
    num_col = next(c for c in names.columns if "number" in str(c).lower() or "num" in str(c).lower())
    name_col = next(c for c in names.columns if c != num_col and "name" in str(c).lower())
    w = w.merge(names[[num_col, name_col]].rename(columns={num_col: "ward", name_col: "ward_name"}), on="ward", how="left")

    w["population"] = get["population"]
    w["households"] = get["dwellings"]
    w["median_hh_income"] = get["median_hh_income"]
    w["low_income_pct"] = get["low_income_pct"]
    w["houses_pct"] = 100 * (get["single_detached"] + get["semi_detached"] + get["row_house"]) / get["dwellings"]
    w["highrise_pct"] = 100 * get["apt_5plus"] / get["dwellings"]
    w["renters_pct"] = 100 * get["renters"] / get["tenure_total"]
    w["recent_immigrants_pct"] = 100 * get["recent_imm"] / get["imm_total"]
    w["no_official_language_pct"] = 100 * get["no_official_lang"] / get["lang_total"]

    OUT.mkdir(exist_ok=True)
    w.round(2).to_csv(OUT / "ward_census_2021.csv", index=False)
    print(w.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
