<p align="center"><img src="site/maple-leaf.svg" width="56" alt=""></p>

<h1 align="center">Who asks the city for help?</h1>

<p align="center">
  <b>1.4 million Toronto 311 requests, ward by ward: an interactive look at who reports problems to the city</b>
</p>

<p align="center">
  <a href="https://miguel-arias-sv.github.io/toronto-311-equity/"><img src="https://img.shields.io/badge/%E2%96%B6%20Open%20the%20interactive%20website-8d1216?style=for-the-badge" alt="Open the interactive website"></a>
</p>

<p align="center">
  <a href="https://github.com/miguel-arias-sv/toronto-311-equity/actions/workflows/checks.yml"><img src="https://github.com/miguel-arias-sv/toronto-311-equity/actions/workflows/checks.yml/badge.svg" alt="Checks"></a>
  <img src="https://img.shields.io/badge/data-City%20of%20Toronto%20Open%20Data-ac4d36" alt="Data: City of Toronto Open Data">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-821119.svg" alt="License: MIT"></a>
</p>

<p align="center">
  <a href="https://miguel-arias-sv.github.io/toronto-311-equity/"><img src="assets/website-map.png" width="720" alt="The website: headline numbers and a ward map of Toronto coloured by public-space reports per resident"></a>
</p>

When a pothole opens or someone dumps a mattress on the sidewalk, the City usually learns about it through **311**,
and crews go where the reports are. This project asks whether every neighbourhood reports at the same rate, using
only public open data. **Nothing to install: everything is on the website.**

## On the website

| | |
| --- | --- |
| 🗺️ **[The story](https://miguel-arias-sv.github.io/toronto-311-equity/)** | A ward map you can colour by reports, income, newcomers, housing or renters; a chart to compare any two of them; and the seasons of 311 |
| 🔎 **[Explore your ward](https://miguel-arias-sv.github.io/toronto-311-equity/wards.html)** | Pick a ward: its profile, how it compares with the typical ward, and what its residents ask for most |
| 📐 **[Data and method](https://miguel-arias-sv.github.io/toronto-311-equity/method.html)** | How the data was cleaned and grouped, the full model results, and the limits |

## Three findings

- **Some wards report three times as much as others**: 24 public-space reports per 1,000 residents a year in Don
  Valley North, 71 in University-Rosedale.
- **Newcomers report less.** Among wards with similar income and housing, each extra percentage point of residents
  who arrived in 2016-2021 goes with about **10% fewer** reports, which points to knowing that 311 exists.
- **The pattern holds year to year**: the ward ranking in 2026 almost repeats 2025.

<p align="center">
  <a href="https://miguel-arias-sv.github.io/toronto-311-equity/wards.html"><img src="assets/website-ward-explorer.png" width="560" alt="The ward explorer: a ward profile, its location, and its request rates compared with the typical ward"></a>
</p>

## How it is built

**Python** and **SQL (DuckDB)** turn the City's raw files into tidy tables, **Quarto** and **Observable JS** make
the website, and **24 automated checks** run on Windows, macOS and Linux every month, when the City updates its data.
The City's files had a text-encoding issue and unquoted commas that shift 8% of rows; they are repaired, and all
1,407,036 requests are kept.

<details>
<summary><b>Run it yourself</b></summary>

Needs Python (tested with 3.14). About 22 MB of open data is downloaded the first time.

```bash
pip install -r requirements.txt
python pipeline/run_all.py     # download, clean, join, model, figures and website data (about a minute)
python tests/run_checks.py     # 24 checks
quarto render                  # rebuild the website into docs/ (optional)
```

| Step | File |
| --- | --- |
| Download, with a source log and checksums | `pipeline/01_download.py` |
| Load and repair the 311 files | `pipeline/02_load.sql` |
| Ward census variables | `pipeline/03_census.py` |
| Group about 900 request types into five | `pipeline/04_groups.sql` |
| Rates per 1,000 residents | `pipeline/05_rates.sql` |
| Models, tables and figures | `pipeline/06_analysis.py` |
| Website data | `pipeline/07_site_data.py` |
| Website pages | `index.qmd`, `wards.qmd`, `method.qmd` |

The tables in `outputs/` are plain CSV files that open in Excel or Power BI.
</details>

## Data and licence

City of Toronto Open Data: *311 Service Requests - Customer Initiated*, *Ward Profiles (25-Ward Model)* (2021
Census) and *City Wards*. Contains information licensed under the Open Government Licence - Toronto. No personal
information: the project keeps only the ward of each request.

Code: [MIT](LICENSE). Text and figures: CC BY 4.0.

<p align="center"><sub>Built by <b>Miguel Arias Rodas</b> · <a href="https://github.com/miguel-arias-sv">github.com/miguel-arias-sv</a></sub></p>
