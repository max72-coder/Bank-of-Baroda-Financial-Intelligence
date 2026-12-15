# Bank of Baroda | Financial Performance, Peer Benchmarking & Risk Stress Testing

**Independent educational banking analytics case study** — not affiliated with Bank of Baroda and not an official risk assessment. Financial data through 30 September 2026; public disclosures accessed 15 December 2026.

![Dashboard preview](outputs/dashboard_preview.png)

## Business problem
How has Bank of Baroda's profitability, asset quality and business scale evolved over FY22–FY26, how does it compare with selected public-sector peers (PNB and Canara Bank), and how sensitive is FY26 pre-tax profit to hypothetical margin compression and extra credit cost?

## Key results
- Annual net profit rose from INR 7,272 crore to INR 20,021 crore (28.81% CAGR over four intervals). FY26 year-on-year growth was only 2.25%, showing that the long-run CAGR is not a prediction of future growth.
- Gross NPA ratio fell from 6.61% to 1.89% (472 basis points); net NPA fell from 1.72% to 0.45%.
- FY26 advances grew 16.21%, faster than deposits (11.99%). The calculated credit/deposit ratio rose to 86.74% from 83.59% (gross global advances divided by global deposits; not a regulatory liquidity metric).
- Among the three selected banks, BoB had the highest FY26 net profit. Canara had the lowest GNPA (1.84%); PNB had the lowest NNPA (0.29%) and highest CRAR (17.74%). No overall ranking is inferred.
- FY26 annual NIM was 2.89% versus FY25 comparative 3.08%, a 19-bps decrease. H1 FY27 net profit was 16.48% lower YoY despite a 9.25% NII increase; H1 GNPA declined 38 bps. The H1 result is not a full-year forecast.
- A hypothetical 25-bps NIM compression plus 25-bps additional credit cost reduces FY26 PBT from INR 25,110 crore to about INR 17,660 crore (29.67% decline), holding everything else fixed.

## Files
| File | Purpose |
|---|---|
| `data/bob_annual.csv` | 5 annual records with 11 reported financial indicators |
| `data/peer_fy26.csv` | Three-bank FY26 comparison |
| `data/bob_half_year.csv` | H1 FY26 and H1 FY27 snapshot; missing values preserved |
| `data/sources.csv` | Public source URLs, pages, dates and reconciliation notes |
| `analysis.py` | Python data checks, metrics, stress testing, SQL, dashboards and Excel generation |
| `analysis_walkthrough.ipynb` | Short learning notebook for the core analytical workflow |
| `queries.sql` | Five executable SQL business queries, including CTE and window functions |
| `outputs/banking_analytics.sqlite` | SQLite database with five tables |
| `outputs/financial_model.xlsx` | Six-sheet formula-driven workbook; edit blue stress inputs |
| `outputs/dashboard.html` | Offline interactive Plotly dashboard with two scenario sliders |
| `outputs/dashboard_preview.png` | Shareable static dashboard preview |
| `outputs/project_report.pdf` | Executive case-study report, methodology, findings and sources |
| `outputs/*_metrics.csv`, `stress_scenarios.csv` | Model outputs suitable for Power BI import |
| `outputs/sql_query_*.csv` | Tested SQL results |
| `power_bi/BUILD_GUIDE.md`, `measures.dax` | Power BI Desktop setup and example DAX; native PBIX not included |

## Run locally
```bash
python -m pip install -r requirements.txt
python analysis.py
```
Open `outputs/dashboard.html` in Chrome or Edge and `outputs/financial_model.xlsx` in Excel. The dashboard has an embedded Plotly library and does not need internet access for charts or the stress calculator. The source hyperlinks require internet. To regenerate the PDF, run `python build_report.py` after the analysis script.

## Data and methodology
Source data is manually transcribed from publicly issued investor presentations and financial releases, not scraped or fabricated. Financial figures are standalone bank-level values and in INR crore, rates in percentage points in CSV/SQL; Excel rate cells are decimal percentages. For FY24 deposits, the later FY25 disclosure's comparative (1,335,136 crore) is used, rather than FY24's initially published 1,326,958. For FY25 NII and NIM, the FY26 presentation reports comparatives of 46,518 crore and 3.08%, respectively, rather than the FY25 original 45,659 crore and 3.02%. This choice is documented, not silently reconciled. FY22 CRAR uses the revised May 31 2022 presentation (15.84%). PNB balances are rounded from lakh-crore amounts; peer ratios and profit are reported figures. H1 FY26 NIM and ROA are unavailable in the selected H1 source and are intentionally blank. We do not assume the quarterly ratio is an annual ratio.

Derived KPIs:
- YoY growth = (current / previous − 1) × 100
- CAGR = (ending / starting)^(1 / number of intervals) − 1
- Change in a reported percentage in basis points = (current percentage − previous percentage) × 100
- Global business = global deposits + global gross advances
- Credit/deposit (%) = 100 × global gross advances / global deposits

### Stress model
FY26 baseline PBT = 25,110 crore; NII = 47,682 crore; annual NIM = 2.89%. Approximate average interest-earning assets = NII / (NIM / 100). Average gross advances proxy = mean of FY25 and FY26 closing gross advances. For positive adverse shocks in basis points:
```
NII loss = implied earning assets * NIM compression bps / 10000
Extra provisions = average gross advances proxy * added credit cost bps / 10000
Stressed PBT = baseline PBT - NII loss - extra provisions
```
No tax changes, balance-sheet response, correlation, recovery dynamics, capital adequacy or macroeconomic probabilities are modelled. This is static earnings sensitivity only, not a regulatory stress test, forecast or investment recommendation.

## Analytical recommendations
Monitor deposit growth against advance growth and funding costs; examine NIM compression and cost efficiency; compare asset-quality performance with both peers, not a single benchmark; investigate drivers of the half-year profit change before interpreting it as a sustained trend. These are questions for further study, not claims about internal bank operations.

## Reproducibility
The script checks source IDs, unique keys, positive financial amounts, GNPA >= NNPA, SQL/Python consistency, zero-shock baseline, monotonic loss scenarios and Excel formula caches. It uses no proprietary customer information. Before adding the project to a resume, independently review a source row, run the analysis, and explain the scenario formula. Only claim Power BI/DAX once you have built the PBIX yourself.
