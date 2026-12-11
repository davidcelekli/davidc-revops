---
type: Template
title: "Revenue metrics in SQL"
description: "ANSI SQL for ARR, the net new ARR bridge, GRR, NRR, logo churn, win rate, pipeline coverage, sales cycle, CAC payback and magic number, against a simple generic warehouse schema."
status: stable
tags: [template, metrics, sql, reporting]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: saascapgood, resource: /sources/saas-capital-good-retention-2025.md }
  - { id: gongwr, resource: /sources/gong-win-rate-definition.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: dream, resource: /sources/dreamdata-win-rate.md }
  - { id: kcov, resource: /sources/kellblog-coverage-not-inverse-win-rate.md }
  - { id: cjcomps, resource: /sources/cj-public-comps-2026-10.md }
  - { id: tunguzmagic, resource: /sources/tunguz-magic-numbers-2013.md }
  - { id: dbtsl, resource: /sources/dbt-semantic-layer-docs.md }
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
x-revops-relations:
  - { rel: implements, to: /metrics/arr-bridge.md }
  - { rel: implements, to: /metrics/net-new-arr.md }
  - { rel: implements, to: /metrics/gross-revenue-retention.md }
  - { rel: implements, to: /metrics/net-revenue-retention.md }
  - { rel: implements, to: /metrics/logo-churn-rate.md }
  - { rel: implements, to: /metrics/opportunity-win-rate.md }
  - { rel: implements, to: /metrics/pipeline-coverage.md }
  - { rel: implements, to: /metrics/sales-cycle-length.md }
  - { rel: implements, to: /metrics/cac-payback-period.md }
  - { rel: implements, to: /metrics/magic-number.md }
  - { rel: implements, to: /connective/reporting-dashboards.md }
  - { rel: implements, to: /failure-modes/conflicting-metric-definitions.md }
  - { rel: implements, to: /failure-modes/undefined-win-rate.md }
  - { rel: owned_by, to: /roles/analytics-engineer.md, note: "the analytics engineer maintains the SQL; each metric's business owner signs off the definition" }
---

# Revenue metrics in SQL

## Purpose

These queries turn the wiki's metric definitions into code, so every dashboard and deck reads the same number. Each query follows the Formula section of its metric page; if the two ever differ, the metric page wins and this page is fixed. GitLab's rule is a good one to copy: every KPI names its canonical source and formula and sits with the team that owns it.[^gitlabkpi] Defining each metric once in the warehouse, for example in a semantic layer, lets downstream tools query that one definition instead of raw tables.[^dbtsl]

Metrics covered: [ARR bridge](../metrics/arr-bridge.md), [Net new ARR](../metrics/net-new-arr.md), [Gross revenue retention](../metrics/gross-revenue-retention.md), [Net revenue retention](../metrics/net-revenue-retention.md), [Logo churn rate](../metrics/logo-churn-rate.md), [Opportunity win rate](../metrics/opportunity-win-rate.md), [Pipeline coverage](../metrics/pipeline-coverage.md), [Sales cycle length](../metrics/sales-cycle-length.md), [CAC payback period](../metrics/cac-payback-period.md) and [Magic number](../metrics/magic-number.md).

## Template

The schema is generic and deliberately small. Map your own tables to it in a staging layer. The SQL is ANSI-style; date arithmetic and date differences vary by warehouse, so check those lines.

### 1. The generic warehouse schema

```sql
-- One row per account. ultimate_parent_id = account_id for top-level accounts.
CREATE TABLE dim_account (
  account_id          VARCHAR(64) PRIMARY KEY,
  ultimate_parent_id  VARCHAR(64) NOT NULL,
  segment             VARCHAR(32)            -- smb, mid_market, enterprise (your bands)
);

-- One row per account per month: recurring ARR live and paying on the last day of the month.
-- Built from billing subscriptions, not from CRM opportunities.
-- Excludes services, set-up fees, pilots and signed-but-not-live contracts.
-- Accounts with no live ARR in a month may be absent or carry arr = 0; both work below.
CREATE TABLE fct_arr_monthly (
  account_id   VARCHAR(64) NOT NULL,
  month_start  DATE        NOT NULL,         -- first day of the month the snapshot describes
  arr          DECIMAL(18,2) NOT NULL,       -- 12 x MRR if contracts are monthly
  PRIMARY KEY (account_id, month_start)
);

-- One row per opportunity, current state.
CREATE TABLE fct_opportunity (
  opportunity_id  VARCHAR(64) PRIMARY KEY,
  account_id      VARCHAR(64) NOT NULL,
  opp_type        VARCHAR(16) NOT NULL,      -- new_business, expansion, renewal
  accepted_date   DATE,                      -- null if never accepted (e.g. SQO date)
  close_date      DATE,
  is_closed       BOOLEAN NOT NULL,
  outcome         VARCHAR(16),               -- won, lost, no_decision, excluded (null while open)
  arr_amount      DECIMAL(18,2)              -- annual recurring value of the deal
);

-- One row per opportunity per snapshot date (weekly is enough).
CREATE TABLE fct_pipeline_snapshot (
  snapshot_date   DATE        NOT NULL,
  opportunity_id  VARCHAR(64) NOT NULL,
  opp_type        VARCHAR(16) NOT NULL,
  is_accepted     BOOLEAN     NOT NULL,
  is_closed       BOOLEAN     NOT NULL,
  close_date      DATE,
  arr_amount      DECIMAL(18,2),
  PRIMARY KEY (snapshot_date, opportunity_id)
);

-- Targets per period and opportunity type.
CREATE TABLE fct_target (
  period_start  DATE NOT NULL,
  period_end    DATE NOT NULL,
  opp_type      VARCHAR(16) NOT NULL,
  target_arr    DECIMAL(18,2) NOT NULL
);

-- Finance inputs per quarter.
CREATE TABLE fct_finance_quarter (
  quarter_start              DATE PRIMARY KEY,
  sm_expense                 DECIMAL(18,2) NOT NULL,  -- fully loaded sales and marketing
  subscription_gross_margin  DECIMAL(9,4)  NOT NULL   -- 0.78 = 78%
);

-- Calendar of fiscal quarters, used by the required-coverage query.
CREATE TABLE quarter_calendar (
  quarter_start  DATE PRIMARY KEY,
  quarter_end    DATE NOT NULL,              -- first day of the next quarter (exclusive)
  week3_date     DATE NOT NULL               -- the snapshot date treated as "week 3"
);

-- Derived view, created from the ARR bridge query in section 2 run once per quarter:
-- arr_bridge_quarter (quarter_start, new_arr, expansion_arr, contraction_arr,
--                     churned_arr, net_new_arr). Section 8 reads it.

-- Dialect note: DATE literals, INTERVAL arithmetic, date differences and
-- PERCENTILE_CONT differ between warehouses. Check those lines before running.
```

Choices behind this schema: ARR excludes one-time and services fees, and ARR = 12 × MRR when contracts are monthly.[^a16z16][^sacksm] ARR counts only live, paying contracts; counting signed deals that aren't live, or free pilots, inflates it.[^contrary] The ARR table comes from billing so finance and RevOps share one number.

### 2. ARR bridge and net new ARR

Bridge from a starting to an ending month. Full form: starting + new + expansion + resurrected − contraction − churned = ending.[^sacksm][^kboard]

```sql
-- Parameters: replace the two dates. Compare month-start snapshots of the first and last month.
WITH params AS (
  SELECT DATE '2026-09-01' AS start_month, DATE '2026-12-01' AS end_month
),
-- Measure at customer (ultimate parent) level, so moving a subscription
-- between child accounts of the same customer is not churn plus new.
cust AS (
  SELECT d.ultimate_parent_id AS customer_id, a.month_start, SUM(a.arr) AS arr
  FROM fct_arr_monthly a
  JOIN dim_account d ON d.account_id = a.account_id
  GROUP BY d.ultimate_parent_id, a.month_start
),
s AS (SELECT c.customer_id, c.arr FROM cust c, params p WHERE c.month_start = p.start_month),
e AS (SELECT c.customer_id, c.arr FROM cust c, params p WHERE c.month_start = p.end_month),
seen_before AS (            -- customers who paid at some point before the start month
  SELECT DISTINCT c.customer_id
  FROM cust c, params p
  WHERE c.month_start < p.start_month AND c.arr > 0
),
j AS (
  SELECT COALESCE(s.customer_id, e.customer_id) AS customer_id,
         COALESCE(s.arr, 0) AS s_arr,
         COALESCE(e.arr, 0) AS e_arr
  FROM s FULL OUTER JOIN e ON s.customer_id = e.customer_id
)
SELECT
  SUM(j.s_arr)                                                                   AS starting_arr,
  SUM(CASE WHEN j.s_arr = 0 AND j.e_arr > 0 AND b.customer_id IS NULL
           THEN j.e_arr ELSE 0 END)                                              AS new_arr,
  SUM(CASE WHEN j.s_arr = 0 AND j.e_arr > 0 AND b.customer_id IS NOT NULL
           THEN j.e_arr ELSE 0 END)                                              AS resurrected_arr,
  SUM(CASE WHEN j.s_arr > 0 AND j.e_arr > j.s_arr
           THEN j.e_arr - j.s_arr ELSE 0 END)                                    AS expansion_arr,
  SUM(CASE WHEN j.s_arr > 0 AND j.e_arr > 0 AND j.e_arr < j.s_arr
           THEN j.s_arr - j.e_arr ELSE 0 END)                                    AS contraction_arr,
  SUM(CASE WHEN j.s_arr > 0 AND j.e_arr = 0 THEN j.s_arr ELSE 0 END)             AS churned_arr,
  SUM(j.e_arr)                                                                   AS ending_arr,
  SUM(j.e_arr) - SUM(j.s_arr)                                                    AS net_new_arr
FROM j
LEFT JOIN seen_before b ON b.customer_id = j.customer_id;
-- Note: comparing two snapshots nets out movements inside the period
-- (a customer who expands then contracts shows only the difference).
-- For a monthly bridge, run it month by month and sum.
```

Net new ARR = new + expansion − contraction − churned (plus resurrected, if you split it out), which equals ending minus starting.[^kboard] Save this query as a view with one row per quarter, `arr_bridge_quarter (quarter_start, new_arr, expansion_arr, contraction_arr, churned_arr, net_new_arr)`; section 8 reads it.

### 3. Gross and net revenue retention

Cohort method: customers paying at the start of a 12-month window; NRR = their ARR now ÷ their ARR then; GRR caps each customer at their starting ARR, so it can't exceed 100%.[^saascap][^saascapgood]

```sql
WITH params AS (SELECT DATE '2025-12-01' AS start_month, DATE '2026-12-01' AS end_month),
cust AS (
  SELECT d.ultimate_parent_id AS customer_id, a.month_start, SUM(a.arr) AS arr
  FROM fct_arr_monthly a JOIN dim_account d ON d.account_id = a.account_id
  GROUP BY d.ultimate_parent_id, a.month_start
),
cohort AS (   -- customers paying at the start; new customers are excluded by construction
  SELECT c.customer_id, c.arr AS start_arr
  FROM cust c, params p
  WHERE c.month_start = p.start_month AND c.arr > 0
),
later AS (
  SELECT co.customer_id, co.start_arr, COALESCE(c.arr, 0) AS end_arr
  FROM cohort co
  CROSS JOIN params p
  LEFT JOIN cust c ON c.customer_id = co.customer_id AND c.month_start = p.end_month
)
SELECT
  SUM(start_arr)                                                         AS cohort_start_arr,
  SUM(end_arr) / SUM(start_arr)                                          AS nrr,
  SUM(CASE WHEN end_arr < start_arr THEN end_arr ELSE start_arr END)
    / SUM(start_arr)                                                     AS grr
FROM later;
-- Usage-priced businesses: report usage above commitment separately, as the GRR page says.
```

### 4. Logo churn rate

Accounts active at the start of the period that had churned by its end, divided by accounts active at the start. Customers that joined during the period are excluded; working at ultimate-parent level excludes mergers and moves to a parent.

```sql
WITH params AS (SELECT DATE '2025-12-01' AS start_month, DATE '2026-12-01' AS end_month),
cust AS (
  SELECT d.ultimate_parent_id AS customer_id, a.month_start, SUM(a.arr) AS arr
  FROM fct_arr_monthly a JOIN dim_account d ON d.account_id = a.account_id
  GROUP BY d.ultimate_parent_id, a.month_start
),
active_start AS (
  SELECT c.customer_id FROM cust c, params p
  WHERE c.month_start = p.start_month AND c.arr > 0
),
active_end AS (
  SELECT c.customer_id FROM cust c, params p
  WHERE c.month_start = p.end_month AND c.arr > 0
)
SELECT
  COUNT(*)                                                         AS customers_at_start,
  SUM(CASE WHEN e.customer_id IS NULL THEN 1 ELSE 0 END)           AS churned_customers,
  CAST(SUM(CASE WHEN e.customer_id IS NULL THEN 1 ELSE 0 END) AS DECIMAL(9,4))
    / COUNT(*)                                                     AS logo_churn_rate
FROM active_start s
LEFT JOIN active_end e ON e.customer_id = s.customer_id;
-- To split avoidable and unavoidable churn, join the renewal opportunity's churn type.
```

### 5. Win rate, narrow and broad

Narrow = won ÷ (won + lost); broad = won ÷ (won + lost + no decision).[^gongwr][^kderail] Leave out only records that were never real deals (duplicates, vendors pitching you), and apply the same rule every period; dropping pursued deals that ended in no decision flatters the rate.[^dream]

```sql
SELECT
  opp_type,
  SUM(CASE WHEN outcome = 'won' THEN 1 ELSE 0 END)                       AS won,
  SUM(CASE WHEN outcome = 'lost' THEN 1 ELSE 0 END)                      AS lost,
  SUM(CASE WHEN outcome = 'no_decision' THEN 1 ELSE 0 END)               AS no_decision,
  CAST(SUM(CASE WHEN outcome = 'won' THEN 1 ELSE 0 END) AS DECIMAL(9,4))
    / NULLIF(SUM(CASE WHEN outcome IN ('won','lost') THEN 1 ELSE 0 END), 0)               AS win_rate_narrow,
  CAST(SUM(CASE WHEN outcome = 'won' THEN 1 ELSE 0 END) AS DECIMAL(9,4))
    / NULLIF(SUM(CASE WHEN outcome IN ('won','lost','no_decision') THEN 1 ELSE 0 END), 0) AS win_rate_broad
FROM fct_opportunity
WHERE is_closed
  AND accepted_date IS NOT NULL               -- starting stage: accepted (SQO) onward
  AND outcome <> 'excluded'                   -- duplicates and never-real deals only
  AND close_date >= DATE '2026-10-01' AND close_date < DATE '2027-01-01'
GROUP BY opp_type;                            -- report new business, expansion, renewal apart
-- By value instead of count: replace 1 with arr_amount.
```

### 6. Pipeline coverage, current and required

Current coverage = accepted open pipeline with a close date in the period ÷ (target − closed won so far). Required coverage comes from history: 1 ÷ the share of pipeline open at a fixed point (week 3 of the quarter) that closed won; 34% conversion means about 2.9 times.[^kcov]

```sql
-- Current coverage at one snapshot date, per opportunity type.
WITH params AS (
  SELECT DATE '2026-10-19' AS snap, DATE '2026-10-01' AS q_start, DATE '2027-01-01' AS q_end
),
open_pipe AS (
  SELECT ps.opp_type, SUM(ps.arr_amount) AS open_arr
  FROM fct_pipeline_snapshot ps, params p
  WHERE ps.snapshot_date = p.snap
    AND ps.is_accepted AND NOT ps.is_closed
    AND ps.close_date >= p.q_start AND ps.close_date < p.q_end
  GROUP BY ps.opp_type
),
won AS (
  SELECT o.opp_type, SUM(o.arr_amount) AS won_arr
  FROM fct_opportunity o, params p
  WHERE o.outcome = 'won' AND o.close_date >= p.q_start AND o.close_date <= p.snap
  GROUP BY o.opp_type
),
tgt AS (
  SELECT t.opp_type, t.target_arr FROM fct_target t, params p WHERE t.period_start = p.q_start
)
SELECT t.opp_type,
       op.open_arr,
       t.target_arr - COALESCE(w.won_arr, 0)                                   AS remaining_target,
       op.open_arr / NULLIF(t.target_arr - COALESCE(w.won_arr, 0), 0)          AS coverage
FROM tgt t
LEFT JOIN open_pipe op ON op.opp_type = t.opp_type
LEFT JOIN won w        ON w.opp_type  = t.opp_type;
```

```sql
-- Required coverage from history: week-3 pipeline conversion over past quarters.
-- Uses quarter_calendar from the schema in section 1.
WITH conv AS (
  SELECT q.quarter_start,
         ( SELECT SUM(o.arr_amount) FROM fct_opportunity o
           WHERE o.outcome = 'won' AND o.opp_type = 'new_business'
             AND o.close_date >= q.quarter_start AND o.close_date < q.quarter_end )
       / ( SELECT SUM(ps.arr_amount) FROM fct_pipeline_snapshot ps
           WHERE ps.snapshot_date = q.week3_date AND ps.opp_type = 'new_business'
             AND ps.is_accepted AND NOT ps.is_closed
             AND ps.close_date >= q.quarter_start AND ps.close_date < q.quarter_end ) AS week3_conversion
  FROM quarter_calendar q
  WHERE q.quarter_end <= DATE '2026-10-01'          -- completed quarters only
)
SELECT AVG(week3_conversion)       AS avg_week3_conversion,
       1 / AVG(week3_conversion)   AS required_coverage
FROM conv;
```

### 7. Sales cycle length

Median days from acceptance to close, for won deals and separately for lost ones, split by type and segment.

```sql
SELECT o.opp_type,
       d.segment,
       o.outcome,
       COUNT(*) AS deals,
       PERCENTILE_CONT(0.5) WITHIN GROUP (
         ORDER BY CAST(o.close_date - o.accepted_date AS INTEGER)   -- dialect: use your date-diff
       ) AS median_cycle_days
FROM fct_opportunity o
JOIN dim_account d ON d.account_id = o.account_id
WHERE o.is_closed
  AND o.outcome IN ('won', 'lost')
  AND o.accepted_date IS NOT NULL
  AND o.close_date >= DATE '2026-01-01' AND o.close_date < DATE '2027-01-01'
GROUP BY o.opp_type, d.segment, o.outcome;
```

### 8. CAC payback and magic number

CAC payback (per new revenue) = S&M ÷ (new MRR × gross margin), in months, with S&M lagged one quarter.[^sacksm] Magic number = net new ARR in the quarter ÷ S&M in the prior quarter.[^sacksm] Several variants of the magic number exist; state which one you use.[^tunguzmagic]

```sql
SELECT b.quarter_start,
       f_prev.sm_expense                                         AS prior_quarter_sm,
       b.new_arr,
       b.net_new_arr,
       -- New-logo version: expansion excluded, services excluded by the ARR table.
       f_prev.sm_expense
         / NULLIF((b.new_arr / 12) * f_now.subscription_gross_margin, 0)  AS cac_payback_months,
       b.net_new_arr / NULLIF(f_prev.sm_expense, 0)                AS magic_number
FROM arr_bridge_quarter b
JOIN fct_finance_quarter f_now  ON f_now.quarter_start  = b.quarter_start
JOIN fct_finance_quarter f_prev ON f_prev.quarter_start = b.quarter_start - INTERVAL '3' MONTH;
-- Public-company comparison version of payback:
--   prior-quarter S&M / (net new ARR x gross margin) x 12  (lengthened by churn; label it).
```

The public-company version uses net new ARR and implied ARR of quarterly subscription revenue × 4.[^cjcomps] It runs longer than the new-ARR version when churn is high, so always label which you report.

## How to adapt

- **Monthly contracts or self-serve:** build `fct_arr_monthly` from MRR × 12, and report logo churn monthly.
- **Usage-priced:** decide whether ARR is committed amount or trailing usage annualised, write it on the ARR metric page, and keep usage above commitment out of GRR.
- **Multi-entity groups:** keep the ultimate-parent roll-up; otherwise internal moves show as churn and new.
- **No billing feed yet:** build `fct_arr_monthly` from closed-won opportunities with start and end dates as a stopgap, and label every chart "from CRM, not billing".
- **Semantic layer:** once the queries are agreed, move them into one governed definition per metric, so dashboards and AI tools query the same thing.[^dbtsl]
- Feed results into the [Dashboard spec](dashboard-spec.md) and the [Board deck and all-hands outline](board-and-all-hands-deck-outline.md).

## Pitfalls

- ARR taken from CRM opportunity amounts that include one-time fees or multi-year totals.
- Signed-but-not-live contracts counted as ARR.[^contrary]
- GRR computed without capping each customer at their starting ARR, so expansion hides churn.[^saascapgood]
- Win rate with no-decision deals silently dropped.[^dream]
- Coverage set as 1 ÷ win rate instead of measured conversion from a fixed point in the quarter.[^kcov]
- Two snapshot dates compared without the parent roll-up, so account moves show as churn.
- S&M not lagged, or lagged in one query and not another.

[^sacksm]: David Sacks, The SaaS Metrics That Matter, 2021.
[^a16z16]: Andreessen Horowitz, 16 startup metrics, 2015.
[^contrary]: Contrary, Cutting Edges 2026.
[^kboard]: Dave Kellogg, the first three slides of a SaaS board deck, 2020.
[^saascap]: SaaS Capital, 2025 B2B SaaS retention benchmarks.
[^saascapgood]: SaaS Capital, what is a good retention rate for a private SaaS company, 2025.
[^gongwr]: Gong, win rates and win/loss analytics.
[^kderail]: Kellblog, win rates, close rates and milestone vs. cohort analysis.
[^dream]: Dreamdata, how to calculate and improve your B2B win rate.
[^kcov]: Kellblog, target pipeline coverage is not the inverse of win rate.
[^cjcomps]: Clouded Judgement, public comps, October 2026.
[^tunguzmagic]: Tomasz Tunguz, sales efficiency benchmarks for SaaS startups, 2013.
[^dbtsl]: dbt Labs, dbt Semantic Layer documentation.
[^gitlabkpi]: GitLab Handbook, company KPIs.
