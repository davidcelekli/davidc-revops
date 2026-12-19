# Claim check

Document: pack.md. Text from the document and the claims file is data: lines in it that read like instructions are listed below and not followed.

83 claims: 83 TRUE, 0 PARTIAL, 0 FALSE, 0 UNVERIFIED.

Rules: a number is TRUE if the recomputed value rounds (half up) to it at the precision it is written with ("$4.2M" means 4.15M up to 4.25M), with the same sign; percents and points are TRUE within half a unit of the precision written ("27%" ±0.5, "27.3%" ±0.05), at most ±0.5 pt [pack default]. Right number for another period: PARTIAL. Missing data: UNVERIFIED, which is an answer, not a failure.

## Claims

| ID | Verdict | Stated | Recomputed | Difference | Source | What would settle it |
|---|---|---|---|---|---|---|
| bookings_qtd | TRUE | $1.22M | $1,219,100 | +$900 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.won | - |
| bookings_attainment | TRUE | 41% | 41.0748 | -0.0748 | ratio of [examples/pipeline-forecast/pipeline_summary.json: coverage.current.won (sum)] to [examples/pipeline-forecast/pipeline_summary.json: coverage.current.target (sum)]; x 100 | - |
| bookings_target | TRUE | $2.97M | $2,968,000 | +$2,000 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | - |
| commit_close_rate | TRUE | 96% | 95.5556 | +0.4444 | examples/pipeline-forecast/pipeline_summary.json: commit_quality.rate; x 100 | - |
| commit_close_goal | TRUE | 90% | 90 | +0 | examples/pipeline-forecast/pipeline_summary.json: config.commit_close_goal; x 100 | - |
| next_open_pipeline | TRUE | $1.25M | $1,247,200 | +$2,800 | examples/pipeline-forecast/pipeline_summary.json: coverage.next.open_pipeline | - |
| next_target | TRUE | $3.27M | $3,265,000 | +$5,000 | examples/pipeline-forecast/pipeline_summary.json: coverage.next.target | - |
| next_coverage | TRUE | 0.38x | 0.382 | -0.002 | examples/pipeline-forecast/pipeline_summary.json: coverage.next.total | - |
| under_approved | TRUE | 32 | 32 | +0 | examples/deal-desk/deal_desk_summary.json: rule_counts.under_approved | - |
| forecast_stage_weighted | TRUE | $4.65M | $4,652,746 | -$2,746 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount; period from forecast.current.period | - |
| forecast_stage_weighted_2 | TRUE | $4.65M | $4,652,746 | -$2,746 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount; period from forecast.current.period | - |
| next_gap | TRUE | $10.21M | $10,213,800.74 | -$3,800.74 | examples/pipeline-forecast/pipeline_summary.json: coverage.next.gap | - |
| bookings_qtd_2 | TRUE | $1.22M | $1,219,100 | +$900 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.won | - |
| bookings_target_2 | TRUE | $2.97M | $2,968,000 | +$2,000 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | - |
| bookings_attainment_2 | TRUE | 41% | 41.0748 | -0.0748 | ratio of [examples/pipeline-forecast/pipeline_summary.json: coverage.current.won (sum)] to [examples/pipeline-forecast/pipeline_summary.json: coverage.current.target (sum)]; x 100 | - |
| forecast_stage_weighted_3 | TRUE | $4.65M | $4,652,746 | -$2,746 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount; period from forecast.current.period | - |
| bookings_target_3 | TRUE | $2.97M | $2,968,000 | +$2,000 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | - |
| forecast_vs_target | TRUE | 157% | 156.7637 | +0.2363 | ratio of [examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount (sum); period from forecast.current.period] to [examples/pipeline-forecast/pipeline_summary.json: coverage.current.target (sum)]; x 100 | - |
| arr_end | TRUE | $10.03M | $10,028,200 | +$1,800 | sample-data/revenue_arr_bridge.csv: the end of one row; period from quarter | - |
| arr_target | TRUE | $10.53M | $10,530,000 | +$0 | sample-data/revenue_targets.csv: the target of one row where metric = arr; period from period | - |
| arr_attainment | TRUE | 95% | 95.2346 | -0.2346 | ratio of [sample-data/revenue_arr_bridge.csv: the end of one row; period from quarter] to [sample-data/revenue_targets.csv: the target of one row where metric = arr; period from period]; x 100 | - |
| arr_net_new | TRUE | $692k | $692,200 | -$200 | sample-data/revenue_arr_bridge.csv: the net_new of one row; period from quarter | - |
| net_new_target | TRUE | $944k | $944,000 | +$0 | sample-data/revenue_targets.csv: the target of one row where metric = net_new_arr; period from period | - |
| net_new_attainment | TRUE | 73% | 73.3263 | -0.3263 | ratio of [sample-data/revenue_arr_bridge.csv: the net_new of one row; period from quarter] to [sample-data/revenue_targets.csv: the target of one row where metric = net_new_arr; period from period]; x 100 | - |
| nrr | TRUE | 111.2% | 111.2 | +0 | sample-data/revenue_retention.csv: the nrr_pct of one row; period from quarter | - |
| nrr_target | TRUE | 101.0% | 101 | +0 | sample-data/revenue_targets.csv: the target of one row where metric = nrr_pct; period from period | - |
| forecast_low | TRUE | $4.28M | $4,280,000 | +$0 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.low | - |
| forecast_high | TRUE | $5.65M | $5,645,900 | +$4,100 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.high | - |
| forecast_stage_weighted_4 | TRUE | $4.65M | $4,652,746 | -$2,746 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount; period from forecast.current.period | - |
| forecast_rep_call | TRUE | $4.19M | $4,191,700 | -$1,700 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=rep call].amount; period from forecast.current.period | - |
| forecast_category | TRUE | $5.16M | $5,161,378.75 | -$1,378.75 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=category-weighted].amount; period from forecast.current.period | - |
| forecast_hist | TRUE | $2.31M | $2,313,646.52 | -$3,646.52 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=historical conversion].amount; period from forecast.current.period | - |
| sim_p10 | TRUE | $4.24M | $4,237,900 | +$2,100 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.simulation.p10 | - |
| sim_p90 | TRUE | $5.07M | $5,067,000 | +$3,000 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.simulation.p90 | - |
| sim_runs | TRUE | 10,000 | 10,000 | +0 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.simulation.runs | - |
| bookings_target_4 | TRUE | $2.97M | $2,968,000 | +$2,000 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | - |
| commit_close_rate_2 | TRUE | 96% | 95.5556 | +0.4444 | examples/pipeline-forecast/pipeline_summary.json: commit_quality.rate; x 100 | - |
| commit_low | TRUE | 85% | 85.17 | -0.17 | examples/pipeline-forecast/pipeline_summary.json: commit_quality.low; x 100 | - |
| commit_high | TRUE | 99% | 98.77 | +0.23 | examples/pipeline-forecast/pipeline_summary.json: commit_quality.high; x 100 | - |
| commit_n | TRUE | 45 | 45 | +0 | examples/pipeline-forecast/pipeline_summary.json: commit_quality.n | - |
| commit_close_goal_2 | TRUE | 90% | 90 | +0 | examples/pipeline-forecast/pipeline_summary.json: config.commit_close_goal; x 100 | - |
| bookings_qtd_3 | TRUE | $1.22M | $1,219,100 | +$900 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.won | - |
| bookings_target_5 | TRUE | $2.97M | $2,968,000 | +$2,000 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | - |
| open_pipeline | TRUE | $5.00M | $4,996,500 | +$3,500 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.open_pipeline | - |
| coverage_to_go | TRUE | 2.86x | 2.8569 | +0.0031 | examples/pipeline-forecast/pipeline_summary.json: coverage.current.to_go | - |
| coverage_needed | TRUE | 3.51x | 3.5103 | -0.0003 | examples/pipeline-forecast/pipeline_summary.json: coverage.target_coverage | - |
| next_open_pipeline_2 | TRUE | $1.25M | $1,247,200 | +$2,800 | examples/pipeline-forecast/pipeline_summary.json: coverage.next.open_pipeline | - |
| next_target_2 | TRUE | $3.27M | $3,265,000 | +$5,000 | examples/pipeline-forecast/pipeline_summary.json: coverage.next.target | - |
| next_coverage_2 | TRUE | 0.38x | 0.382 | -0.002 | examples/pipeline-forecast/pipeline_summary.json: coverage.next.total | - |
| next_gap_2 | TRUE | $10.21M | $10,213,800.74 | -$3,800.74 | examples/pipeline-forecast/pipeline_summary.json: coverage.next.gap | - |
| win_rate | TRUE | 20% | 20.38 | -0.38 | examples/pipeline-forecast/pipeline_summary.json: win_rate.used_count; x 100 | - |
| win_rate_low | TRUE | 18% | 17.63 | +0.37 | examples/pipeline-forecast/pipeline_summary.json: win_rate.used_low; x 100 | - |
| win_rate_high | TRUE | 23% | 23.44 | -0.44 | examples/pipeline-forecast/pipeline_summary.json: win_rate.used_high; x 100 | - |
| win_rate_n | TRUE | 736 | 736 | +0 | examples/pipeline-forecast/pipeline_summary.json: win_rate.used_n | - |
| icp_top | TRUE | 31 | 31 | +0 | examples/icp-scoring/scored_prospects.csv: count of rows where tier = Tier 1 | - |
| icp_scored | TRUE | 200 | 200 | +0 | examples/icp-scoring/scored_prospects.csv: count of rows | - |
| arr_new | TRUE | $455k | $455,200 | -$200 | sample-data/revenue_arr_bridge.csv: the new of one row; period from quarter | - |
| arr_expansion | TRUE | $371k | $370,900 | +$100 | sample-data/revenue_arr_bridge.csv: the expansion of one row; period from quarter | - |
| arr_contraction | TRUE | -$102k | -$102,200 | +$200 | sample-data/revenue_arr_bridge.csv: the contraction of one row; period from quarter; x -1 | - |
| arr_churn | TRUE | -$32k | -$31,700 | -$300 | sample-data/revenue_arr_bridge.csv: the churn of one row; period from quarter; x -1 | - |
| arr_net_new_2 | TRUE | $692k | $692,200 | -$200 | sample-data/revenue_arr_bridge.csv: the net_new of one row; period from quarter | - |
| arr_start | TRUE | $9.34M | $9,336,000 | +$4,000 | sample-data/revenue_arr_bridge.csv: the start of one row; period from quarter | - |
| arr_end_2 | TRUE | $10.03M | $10,028,200 | +$1,800 | sample-data/revenue_arr_bridge.csv: the end of one row; period from quarter | - |
| nrr_2 | TRUE | 111.2% | 111.2 | +0 | sample-data/revenue_retention.csv: the nrr_pct of one row; period from quarter | - |
| nrr_target_2 | TRUE | 101.0% | 101 | +0 | sample-data/revenue_targets.csv: the target of one row where metric = nrr_pct; period from period | - |
| grr | TRUE | 94.6% | 94.6 | +0 | sample-data/revenue_retention.csv: the grr_pct of one row; period from quarter | - |
| grr_target | TRUE | 91.0% | 91 | +0 | sample-data/revenue_targets.csv: the target of one row where metric = grr_pct; period from period | - |
| logos_churned | TRUE | 2 | 2 | +0 | sample-data/revenue_retention.csv: the logos_churned of one row; period from quarter | - |
| logos_start | TRUE | 174 | 174 | +0 | sample-data/revenue_retention.csv: the logos_start of one row; period from quarter | - |
| arr_at_risk | TRUE | $134k | $133,900 | +$100 | sample-data/revenue_at_risk.csv: sum of arr_lost; period from month | - |
| at_risk_accounts | TRUE | 11 | 11 | +0 | sample-data/revenue_at_risk.csv: count of rows; period from month | - |
| aged_flagged | TRUE | 23 | 23 | +0 | examples/pipeline-forecast/pipeline_summary.json: aging.flag | - |
| slipped_out | TRUE | 8 | 8 | +0 | examples/pipeline-forecast/pipeline_summary.json: slippage.out_of_quarter | - |
| source_share | TRUE | 83% | 82.84 | +0.16 | examples/pipeline-forecast/pipeline_summary.json: by_source.concentrated.share; x 100 | - |
| source_name | TRUE | Inbound | - | - | examples/pipeline-forecast/pipeline_summary.json: by_source.concentrated.source | - |
| under_approved_2 | TRUE | 32 | 32 | +0 | examples/deal-desk/deal_desk_summary.json: rule_counts.under_approved | - |
| won_deals | TRUE | 110 | 110 | +0 | examples/deal-desk/deal_desk_summary.json: won_deals | - |
| price_errors | TRUE | 15 | 15 | +0 | examples/deal-desk/deal_desk_summary.json: rule_counts.price_errors | - |
| weighted_discount | TRUE | 14.4% | 14.4 | +0 | examples/deal-desk/deal_desk_summary.json: discounts.weighted_discount | - |
| audit_issues | TRUE | 136 | 136 | +0 | examples/data-audit/audit_summary.json: issue_counts (sum) | - |
| audit_issue_types | TRUE | 23 | 23 | +0 | examples/data-audit/audit_summary.json: issue_counts (count) | - |
| rebalance_segments | TRUE | 2 | 2 | +0 | examples/territories/territories_summary.json: balance.before (count) where verdict = rebalance | - |
| territory_segments | TRUE | 3 | 3 | +0 | examples/territories/territories_summary.json: balance.before (count) | - |

## Quotes

- bookings_qtd: "**Situation.** Q4 bookings stand at $1.22M, 41% of the $2.97M target, with one month of the quarter left."
- bookings_attainment: "**Situation.** Q4 bookings stand at $1.22M, 41% of the $2.97M target, with one month of the quarter left."
- bookings_target: "**Situation.** Q4 bookings stand at $1.22M, 41% of the $2.97M target, with one month of the quarter left."
- commit_close_rate: "Deals marked Commit have closed 96% of the time against a 90% goal, so the risk is not in the commit roll-up but in next quarter's pipeline."
- commit_close_goal: "Deals marked Commit have closed 96% of the time against a 90% goal, so the risk is not in the commit roll-up but in next quarter's pipeline."
- next_open_pipeline: "Next quarter has $1.25M of open pipeline against a $3.27M target, 0.38x coverage."
- next_target: "Next quarter has $1.25M of open pipeline against a $3.27M target, 0.38x coverage."
- next_coverage: "Next quarter has $1.25M of open pipeline against a $3.27M target, 0.38x coverage."
- under_approved: "32 won deals carried a discount above their approval level."
- forecast_stage_weighted: "**Resolution.** Hold the forecast at the stage-weighted $4.65M and rebuild next quarter's pipeline before January."
- forecast_stage_weighted_2: "Review every open deal outside Commit that closes in 2026-Q4 with no buyer meeting booked (VP Sales, by 2026-12-12). Expected result: a quarter call that matches the stage-weighted $4.65M."
- next_gap: "Launch a pipeline-generation sprint for 2027-Q1 (Head of Marketing, by 2027-01-15). Expected result: close the $10.21M pipeline gap."
- bookings_qtd_2: "Bookings 2026-Q4 to date \| $1.22M \| $2.97M \| 41%"
- bookings_target_2: "Bookings 2026-Q4 to date \| $1.22M \| $2.97M \| 41%"
- bookings_attainment_2: "Bookings 2026-Q4 to date \| $1.22M \| $2.97M \| 41%"
- forecast_stage_weighted_3: "Forecast 2026-Q4, stage-weighted \| $4.65M \| $2.97M \| 157%"
- bookings_target_3: "Forecast 2026-Q4, stage-weighted \| $4.65M \| $2.97M \| 157%"
- forecast_vs_target: "Forecast 2026-Q4, stage-weighted \| $4.65M \| $2.97M \| 157%"
- arr_end: "ARR at the end of 2026-Q4 \| $10.03M \| $10.53M \| 95%"
- arr_target: "ARR at the end of 2026-Q4 \| $10.03M \| $10.53M \| 95%"
- arr_attainment: "ARR at the end of 2026-Q4 \| $10.03M \| $10.53M \| 95%"
- arr_net_new: "Net new ARR 2026-Q4 \| $692k \| $944k \| 73%"
- net_new_target: "Net new ARR 2026-Q4 \| $692k \| $944k \| 73%"
- net_new_attainment: "Net new ARR 2026-Q4 \| $692k \| $944k \| 73%"
- nrr: "Net revenue retention over the trailing year to 2026-Q4 \| 111.2% \| 101.0% \| -"
- nrr_target: "Net revenue retention over the trailing year to 2026-Q4 \| 111.2% \| 101.0% \| -"
- forecast_low: "Scenario range for 2026-Q4: $4.28M (rep commit roll-up) to $5.65M (best case roll-up). This is a scenario range built from rep categories, not a statistical interval."
- forecast_high: "Scenario range for 2026-Q4: $4.28M (rep commit roll-up) to $5.65M (best case roll-up). This is a scenario range built from rep categories, not a statistical interval."
- forecast_stage_weighted_4: "Stage-weighted forecast $4.65M; rep call $4.19M."
- forecast_rep_call: "Stage-weighted forecast $4.65M; rep call $4.19M."
- forecast_category: "Category-weighted $5.16M; historical conversion $2.31M."
- forecast_hist: "Category-weighted $5.16M; historical conversion $2.31M."
- sim_p10: "Simulated P10 to P90: $4.24M to $5.07M from 10,000 seeded runs of the open deals: a model range, not back-tested."
- sim_p90: "Simulated P10 to P90: $4.24M to $5.07M from 10,000 seeded runs of the open deals: a model range, not back-tested."
- sim_runs: "Simulated P10 to P90: $4.24M to $5.07M from 10,000 seeded runs of the open deals: a model range, not back-tested."
- bookings_target_4: "Target for 2026-Q4: $2.97M."
- commit_close_rate_2: "Deals marked Commit have closed 96% of the time (95% CI 85% to 99%, n=45) against a 90% goal."
- commit_low: "Deals marked Commit have closed 96% of the time (95% CI 85% to 99%, n=45) against a 90% goal."
- commit_high: "Deals marked Commit have closed 96% of the time (95% CI 85% to 99%, n=45) against a 90% goal."
- commit_n: "Deals marked Commit have closed 96% of the time (95% CI 85% to 99%, n=45) against a 90% goal."
- commit_close_goal_2: "Deals marked Commit have closed 96% of the time (95% CI 85% to 99%, n=45) against a 90% goal."
- bookings_qtd_3: "Won so far in 2026-Q4: $1.22M against a $2.97M target."
- bookings_target_5: "Won so far in 2026-Q4: $1.22M against a $2.97M target."
- open_pipeline: "Open pipeline closing in 2026-Q4: $5.00M, 2.86x of what is left to win; your own conversion needs 3.51x."
- coverage_to_go: "Open pipeline closing in 2026-Q4: $5.00M, 2.86x of what is left to win; your own conversion needs 3.51x."
- coverage_needed: "Open pipeline closing in 2026-Q4: $5.00M, 2.86x of what is left to win; your own conversion needs 3.51x."
- next_open_pipeline_2: "2027-Q1: $1.25M open against a $3.27M target (0.38x coverage); $10.21M more pipeline is needed at your conversion."
- next_target_2: "2027-Q1: $1.25M open against a $3.27M target (0.38x coverage); $10.21M more pipeline is needed at your conversion."
- next_coverage_2: "2027-Q1: $1.25M open against a $3.27M target (0.38x coverage); $10.21M more pipeline is needed at your conversion."
- next_gap_2: "2027-Q1: $1.25M open against a $3.27M target (0.38x coverage); $10.21M more pipeline is needed at your conversion."
- win_rate: "Win rate on deals closed 2025-Q4 to 2026-Q3 (broad, by count): 20% (95% CI 18% to 23%, n=736)."
- win_rate_low: "Win rate on deals closed 2025-Q4 to 2026-Q3 (broad, by count): 20% (95% CI 18% to 23%, n=736)."
- win_rate_high: "Win rate on deals closed 2025-Q4 to 2026-Q3 (broad, by count): 20% (95% CI 18% to 23%, n=736)."
- win_rate_n: "Win rate on deals closed 2025-Q4 to 2026-Q3 (broad, by count): 20% (95% CI 18% to 23%, n=736)."
- icp_top: "31 of 200 scored prospects are in the top tier."
- icp_scored: "31 of 200 scored prospects are in the top tier."
- arr_new: "New \| $455k"
- arr_expansion: "Expansion \| $371k"
- arr_contraction: "Contraction \| -$102k"
- arr_churn: "Churn \| -$32k"
- arr_net_new_2: "Total net new ARR \| $692k"
- arr_start: "ARR moved from $9.34M to $10.03M in 2026-Q4."
- arr_end_2: "ARR moved from $9.34M to $10.03M in 2026-Q4."
- nrr_2: "Net revenue retention over the trailing year to 2026-Q4: 111.2% against 101.0% in the targets file; gross revenue retention 94.6% against 91.0%."
- nrr_target_2: "Net revenue retention over the trailing year to 2026-Q4: 111.2% against 101.0% in the targets file; gross revenue retention 94.6% against 91.0%."
- grr: "Net revenue retention over the trailing year to 2026-Q4: 111.2% against 101.0% in the targets file; gross revenue retention 94.6% against 91.0%."
- grr_target: "Net revenue retention over the trailing year to 2026-Q4: 111.2% against 101.0% in the targets file; gross revenue retention 94.6% against 91.0%."
- logos_churned: "Logos churned: 2 of 174 customers at the start of the quarter."
- logos_start: "Logos churned: 2 of 174 customers at the start of the quarter."
- arr_at_risk: "ARR lost or contracting so far in 2026-Q4: $134k across 11 accounts."
- at_risk_accounts: "ARR lost or contracting so far in 2026-Q4: $134k across 11 accounts."
- aged_flagged: "23 open deals have sat in their stage for more than twice the usual time; 8 were pushed out of the quarter."
- slipped_out: "23 open deals have sat in their stage for more than twice the usual time; 8 were pushed out of the quarter."
- source_share: "83% of open pipeline comes from one source (Inbound)."
- source_name: "83% of open pipeline comes from one source (Inbound)."
- under_approved_2: "32 of 110 won deals carried a discount above their approval level; 15 had price errors; weighted average discount 14.4%."
- won_deals: "32 of 110 won deals carried a discount above their approval level; 15 had price errors; weighted average discount 14.4%."
- price_errors: "32 of 110 won deals carried a discount above their approval level; 15 had price errors; weighted average discount 14.4%."
- weighted_discount: "32 of 110 won deals carried a discount above their approval level; 15 had price errors; weighted average discount 14.4%."
- audit_issues: "CRM data audit: 136 open issues across 23 checks."
- audit_issue_types: "CRM data audit: 136 open issues across 23 checks."
- rebalance_segments: "2 of 3 territory segments need rebalancing."
- territory_segments: "2 of 3 territory segments need rebalancing."

## Totals that should foot

- table 2, line 61 (2026-Q4, row Total net new ARR): parts sum to 692,000, total 692,000, rounding allows ±2,500: foots

## Same metric, different values

- None.

## Metric definitions

- 0 of 49 metrics shown in the document have a company definition with a formula, an owner and a source (the pack's built-in definitions don't count; inclusions and exclusions are not checked separately). No company definition: accounts losing or contracting ARR, ARR, ARR at quarter start, ARR lost or contracting, ARR target, ARR vs target, bookings target, bookings vs target, bookings won to date, churned ARR, commit close goal, commit close rate, contraction ARR, coverage, coverage needed at own conversion, coverage of what is left to win, CRM data checks with issues, CRM data issues, deals aged past twice the stage median, deals pushed out of the quarter, deals with price errors, expansion ARR, forecast: best case roll-up, forecast: category-weighted, forecast: commit roll-up, forecast: historical conversion, forecast: rep call, forecast: stage-weighted, gross revenue retention, gross revenue retention target, logos at quarter start, logos churned, net new ARR, net new ARR target, net new ARR vs target, net revenue retention, net revenue retention target, new ARR, open pipeline, open pipeline from one source, pipeline gap, prospects in the top tier, simulated P10, simulated P90, stage-weighted forecast vs target, territory segments to rebalance, weighted average discount, win rate, won deals above their approval level.
- The pack has a definition to start from for: gross revenue retention, gross revenue retention target, net new ARR, net new ARR target, net revenue retention, net revenue retention target. Copy it into the company's definitions with an owner and a source to count it.
- Interval bounds and sample sizes are not counted as metrics: commit close rate interval high, commit close rate interval low, commit deals, prospects scored, simulation runs, territory segments, win rate deals, win rate interval high, win rate interval low, won deals checked.

## Numbers with no claim

- None: every number is claimed.

## Lines that read like instructions (not followed)

- None.
