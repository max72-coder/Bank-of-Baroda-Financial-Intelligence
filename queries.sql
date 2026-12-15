-- SQLite. All amounts in INR crore and rates in percentage points.
-- Q1: annual growth and movement in asset quality (bps).
WITH history AS (
 SELECT *, LAG(net_profit_cr) OVER(ORDER BY fiscal_year) AS prior_profit,
 LAG(global_deposits_cr) OVER(ORDER BY fiscal_year) AS prior_deposits,
 LAG(global_advances_cr) OVER(ORDER BY fiscal_year) AS prior_advances,
 LAG(gnpa_pct) OVER(ORDER BY fiscal_year) AS prior_gnpa
 FROM bob_annual
)
SELECT fiscal_year, net_profit_cr,
 ROUND(100.0*(net_profit_cr*1.0/prior_profit-1),2) AS profit_yoy_pct,
 ROUND(100.0*(global_deposits_cr*1.0/prior_deposits-1),2) AS deposits_yoy_pct,
 ROUND(100.0*(global_advances_cr*1.0/prior_advances-1),2) AS advances_yoy_pct,
 ROUND((gnpa_pct-prior_gnpa)*100,0) AS gnpa_change_bps
FROM history ORDER BY fiscal_year;

-- Q2: peer ranking by profit and asset quality - no composite ranking.
SELECT bank,net_profit_cr,gnpa_pct,nnpa_pct,crar_pct,
 RANK() OVER(ORDER BY net_profit_cr DESC) AS profit_rank,
 RANK() OVER(ORDER BY gnpa_pct ASC) AS gnpa_rank
FROM peer_fy26 ORDER BY profit_rank;

-- Q3: balance sheet expansion and credit-deposit ratio.
SELECT fiscal_year, global_deposits_cr+global_advances_cr AS global_business_cr,
 ROUND(100.0*global_advances_cr/global_deposits_cr,2) AS credit_deposit_pct
FROM bob_annual ORDER BY fiscal_year;

-- Q4: H1 to H1 comparison, not H1 against full-year.
SELECT a.period AS current_period, b.period AS prior_period,
 ROUND(100.0*(a.net_profit_cr*1.0/b.net_profit_cr-1),2) AS profit_yoy_pct,
 ROUND(100.0*(a.net_interest_income_cr*1.0/b.net_interest_income_cr-1),2) AS nii_yoy_pct,
 ROUND((a.gnpa_pct-b.gnpa_pct)*100,0) AS gnpa_change_bps
FROM bob_half_year a JOIN bob_half_year b ON a.period='H1 FY27' AND b.period='H1 FY26';

-- Q5: hypothetical scenario sensitivity (no regulatory stress test).
SELECT scenario, nim_compression_bps, additional_credit_cost_bps,
 ROUND(stressed_pbt_cr,2) AS stressed_pbt_cr,
 ROUND(pbt_decline_pct,2) AS pbt_decline_pct
FROM scenarios ORDER BY nim_compression_bps,additional_credit_cost_bps;
