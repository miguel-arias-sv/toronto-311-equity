# Who asks the city for help? Toronto 311 requests and neighbourhood income

[![Checks](https://github.com/miguel-arias-sv/toronto-311-equity/actions/workflows/checks.yml/badge.svg)](https://github.com/miguel-arias-sv/toronto-311-equity/actions/workflows/checks.yml)
[![Website](https://img.shields.io/badge/open-the%20website-1f5f99)](https://miguel-arias-sv.github.io/toronto-311-equity/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)


**[Open the interactive website](https://miguel-arias-sv.github.io/toronto-311-equity/)**: a ward map you can
colour by any measure, a "what goes together" chart, the seasons of 311, and a page to explore any ward.
Nothing to install.

> Work in progress: the policy brief and a Colab notebook are next.

Cities fix many problems (potholes, illegal dumping, broken signals, litter) after residents report them through
**311**. If some neighbourhoods report less, the service follows the ones that report more. This project measures
**1.4 million Toronto 311 requests (January 2024 to October 2026)** across the city's 25 wards and compares them
with the 2021 Census, using only public open data.

## What it finds so far (2024-2025, 25 wards)

![Public-space requests vs ward income](outputs/figures/public_space_vs_income.png)

1. **Public-space problems are reported far more in some wards than others**: from 24 requests per 1,000 residents
   a year in Don Valley North to 71 in University-Rosedale. Downtown wards are high partly because many people
   work in or visit them.
2. **Income matters once housing is taken into account.** Wards with more houses (rather than apartments) report
   fewer public-space problems per resident. Comparing wards with a similar share of houses, a 10% higher median
   household income goes with about 16% more public-space requests per resident (elasticity 1.6, robust standard
   error 0.56).
3. **Newcomers are the strongest signal.** Adding the share of residents who immigrated in 2016-2021, each extra
   percentage point goes with about 10% fewer public-space requests per resident, for wards with similar income and
   housing. Not speaking English or French is *not* related once that is included (311 answers in many languages),
   which points to knowing that 311 exists rather than language itself.
4. **The pattern is stable**: ranking the wards by public-space requests in January-October 2025 and 2026 gives
   nearly the same order (rank correlation 0.97).

**Read with care.** These are 25 wards, so the results describe which ward traits go together with more or fewer
requests; they do not prove what causes them. Requests also reflect real conditions (road length, traffic,
weather), not only reporting habits. All model results are in
[`outputs/model_results.csv`](outputs/model_results.csv).

## How the data was handled

- **Source files repaired, not dropped.** The City's yearly files are Latin-1 encoded and have three names with an
  unquoted comma (for example *Environment, Climate & Forestry*), which shifts the columns in about 8% of rows. The
  SQL load step reads each row as text, protects those names, and then splits it; every one of the 1,407,036 rows
  is kept ([`pipeline/02_load.sql`](pipeline/02_load.sql)).
- **900 request types sorted into five groups**, with the rules in plain SQL and the full mapping, with counts, in
  [`outputs/request_groups.csv`](outputs/request_groups.csv):

  | Group | Examples | Why it is separate |
  | --- | --- | --- |
  | Public space | potholes, snow clearing, illegal dumping, litter, signals, hydrants, parks | anyone passing by can report it: the fairest test |
  | Household services | bins, missed pickup, water service line, tree in front of a home | depends on living in a house |
  | Neighbour and bylaw | noise, property standards, zoning | complaints about someone else |
  | Animals | wildlife, strays | |
  | Other | 311 information, complaints about the City's own service, unknown division | |

- **Census by ward** from the City's Ward Profiles (2021 Census): population, median household income, low income,
  houses vs apartments, renters, recent immigrants, knowledge of official languages.
- **24 automated checks**: every source line kept, text decoded correctly, every request type grouped, ward
  populations add up to Toronto's total, rate tables match the raw counts.

## Run it yourself

Needs Python (tested with 3.14). About 21 MB is downloaded the first time.

```bash
pip install -r requirements.txt
python pipeline/run_all.py     # download, load, clean, join, model, figures (under a minute after download)
python tests/run_checks.py     # 24 checks
quarto render                  # rebuild the website into docs/ (optional)
```

| Step | File | Language |
| --- | --- | --- |
| Download, with source log and checksums | `pipeline/01_download.py` -> `data/sources.csv` | Python |
| Load and repair the 311 files | `pipeline/02_load.sql` | SQL (DuckDB) |
| Ward census variables | `pipeline/03_census.py` -> `outputs/ward_census_2021.csv` | Python |
| Group request types | `pipeline/04_groups.sql` | SQL |
| Rates per 1,000 residents | `pipeline/05_rates.sql` | SQL |
| Models, tables, figures | `pipeline/06_analysis.py` | Python |
| Website data (map, ward explorer) | `pipeline/07_site_data.py` | Python |
| Website pages | `index.qmd`, `wards.qmd`, `method.qmd` | Quarto + Observable JS |

The tables in `outputs/` are plain CSV files that open directly in Excel or Power BI.

## Data

- City of Toronto Open Data: *311 Service Requests - Customer Initiated*, *Ward Profiles (25-Ward Model)* and
  *City Wards* (boundaries).
  Contains information licensed under the Open Government Licence - Toronto.
- No personal information: the source data gives locations only as the first three characters of the postal code
  or a street intersection, and this project keeps only the ward.

## License

Code: MIT (see [LICENSE](LICENSE)). Data: see the licences of the sources above.
