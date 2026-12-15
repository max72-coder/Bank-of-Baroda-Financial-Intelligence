# Power BI Desktop | Build the financial intelligence report

The project includes a working offline Plotly HTML dashboard and Excel model. A native `.pbix` has **not** been generated. Complete the following in Microsoft Power BI Desktop for genuine hands-on practice and a Power BI portfolio deliverable.

## Import
1. Open Power BI Desktop. Choose **Get data > Text/CSV**. Import `outputs/annual_metrics.csv`, `outputs/peer_metrics.csv`, `data/bob_half_year.csv` and `outputs/stress_scenarios.csv` separately.
2. In Power Query, rename the queries `Annual`, `Peers`, `HalfYear` and `Stress`. Set `fiscal_year` to Whole Number, numeric rates/amounts to Decimal Number, `period_end` to Date. Keep the two missing prior H1 values as nulls. Click Close & Apply. These independent tables should stay disconnected: they have different grains. Don't append the half-year rows to Annual or join on just fiscal year.
3. In the Modeling tab, create the DAX measures in `measures.dax`, one at a time. The rate CSV columns are in percentage-point units, so the measures divide by 100 before formatting as Percentage.

## Page 1: Executive overview
- Add cards using `Latest Net Profit`, `Latest Gross NPA`, `Latest NIM` and `Latest Credit Deposit Ratio`.
- Add clustered column chart: Annual[fiscal_year] (X), Annual[net_profit_cr] (Y).
- Add line chart: fiscal_year, gnpa_pct and nnpa_pct. Use explicit percentage-point axis labels, not percentage formatting on the source columns.
- Add line chart: fiscal_year, nim_pct.
- Add clustered column chart: fiscal_year, global_deposits_cr and global_advances_cr.
- Format amounts as INR crore and use an orange/navy/teal theme. Add the data period and independent educational case-study disclaimer.

## Page 2: Peer benchmark and H1 update
- Clustered bar chart: Peers[bank], Peers[net_profit_cr].
- Clustered bar chart: Peers[bank], Peers[gnpa_pct] and Peers[nnpa_pct].
- Matrix with Peers[bank], net profit, NPA ratios, CRAR and deposit/advance balances. Add note that PNB balances are approximate.
- Add H1 table using HalfYear[period], net_profit_cr, net_interest_income_cr, gnpa_pct and nnpa_pct; avoid annual vs half-year comparisons.

## Page 3: Risk scenario
1. For a simple version, use the `Stress` scenario table. Add bar chart scenario vs stressed_pbt_cr, and a table of both shock magnitudes and losses.
2. For an interactive version, create **two** disconnected numeric-range parameters (Modeling > New parameter > Numeric range): `NIM Shock` and `Credit Shock`, from 0 to 100, increment 5, default 25. Add both slicers. Confirm the auto-generated parameter table/column names match `measures.dax`; adjust if your Desktop version names them differently.
3. Add cards `Stressed PBT` and `PBT Decline`, and supporting cards `NII Loss` / `Additional Provisions`. Set currency units to INR crore and PBT Decline as percentage.
4. With both parameters at 25, expected stressed PBT is approximately 17,660 crore and decline 29.67%. At zero/zero, PBT is 25,110 crore. Test these cases.
5. Save as `Bank_of_Baroda_Financial_Intelligence.pbix`, take a screenshot of each page, and add them to the GitHub repository. Do not claim completion until the file runs and the values match.
