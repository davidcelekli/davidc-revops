# Quarterly business review: 2026-Q4

Data as of 2026-11-30. Every number in this pack comes from a source file and was recomputed from it before the pack was written; the appendix says where each one comes from.

## Executive summary

**Situation.** Q4 bookings stand at $1.22M, 41% of the $2.97M target, with one month of the quarter left.

**Complication.**

- Deals marked Commit have closed 96% of the time against a 90% goal, so the risk is not in the commit roll-up but in next quarter's pipeline.
- Next quarter has $1.25M of open pipeline against a $3.27M target, 0.38x coverage.
- 32 won deals carried a discount above their approval level.

**Resolution.** Hold the forecast at the stage-weighted $4.65M and rebuild next quarter's pipeline before January.

**Recommendations.**

- Review every open deal outside Commit that closes in 2026-Q4 with no buyer meeting booked (VP Sales, by 2026-12-12). Expected result: a quarter call that matches the stage-weighted $4.65M.
- Launch a pipeline-generation sprint for 2027-Q1 (Head of Marketing, by 2027-01-15). Expected result: close the $10.21M pipeline gap.
- Enforce discount approvals in the quoting tool (RevOps lead, by 2027-01-31). Expected result: no won deal above its approval level.

**Data gaps.**

- Renewals: no renewals output supplied, so renewals due and renewed in the quarter are not shown; retention comes from the revenue CSVs.
- Sources have different as-of dates: data audit 2026-11-30, deal desk 2026-11-30, pipeline forecast 2026-11-30, territories 2026-12-01.

## Headline numbers vs target

| Metric | Actual | Target | Share of target |
|---|---|---|---|
| Bookings 2026-Q4 to date | $1.22M | $2.97M | 41% |
| Forecast 2026-Q4, stage-weighted | $4.65M | $2.97M | 157% |
| ARR at the end of 2026-Q4 | $10.03M | $10.53M | 95% |
| Net new ARR 2026-Q4 | $692k | $944k | 73% |
| Net revenue retention over the trailing year to 2026-Q4 | 111.2% | 101.0% | - |

## Bookings and pipeline

- Won so far in 2026-Q4: $1.22M against a $2.97M target.
- Open pipeline closing in 2026-Q4: $5.00M, 2.86x of what is left to win; your own conversion needs 3.51x.
- 2027-Q1: $1.25M open against a $3.27M target (0.38x coverage); $10.21M more pipeline is needed at your conversion.
- Win rate on deals closed 2025-Q4 to 2026-Q3 (broad, by count): 20% (95% CI 18% to 23%, n=736).
- 31 of 200 scored prospects are in the top tier.

| ARR movement | 2026-Q4 |
|---|---|
| New | $455k |
| Expansion | $371k |
| Contraction | -$102k |
| Churn | -$32k |
| Total net new ARR | $692k |

- ARR moved from $9.34M to $10.03M in 2026-Q4.

## Forecast range

- Scenario range for 2026-Q4: $4.28M (rep commit roll-up) to $5.65M (best case roll-up). This is a scenario range built from rep categories, not a statistical interval.
- Stage-weighted forecast $4.65M; rep call $4.19M.
- Category-weighted $5.16M; historical conversion $2.31M.
- Simulated P10 to P90: $4.24M to $5.07M from 10,000 seeded runs of the open deals: a model range, not back-tested.
- Target for 2026-Q4: $2.97M.
- Deals marked Commit have closed 96% of the time (95% CI 85% to 99%, n=45) against a 90% goal.

## Retention and renewals

- Net revenue retention over the trailing year to 2026-Q4: 111.2% against 101.0% in the targets file; gross revenue retention 94.6% against 91.0%.
- Logos churned: 2 of 174 customers at the start of the quarter.
- ARR lost or contracting so far in 2026-Q4: $134k across 11 accounts.
- Renewals: not supplied (no renewals output).

## Risks

- 23 open deals have sat in their stage for more than twice the usual time; 8 were pushed out of the quarter.
- 83% of open pipeline comes from one source (Inbound).
- 32 of 110 won deals carried a discount above their approval level; 15 had price errors; weighted average discount 14.4%.
- CRM data audit: 136 open issues across 23 checks.
- 2 of 3 territory segments need rebalancing.

## Asks and decisions

- Approve the 2027-Q1 pipeline sprint budget (CFO, by 2026-12-15).

<!-- claim-check: stop -->
## Where each number comes from

Every number above, where it came from, and the check's verdict. All 83 claims are TRUE. Detail: claim_check.md and claims.json.

| ID | As shown | Source | Verdict |
|---|---|---|---|
| bookings_qtd | $1.22M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.won | TRUE |
| bookings_attainment | 41% | ratio of [examples/pipeline-forecast/pipeline_summary.json: coverage.current.won (sum)] to [examples/pipeline-forecast/pipeline_summary.json: coverage.current.target (sum)]; x 100 | TRUE |
| bookings_target | $2.97M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | TRUE |
| commit_close_rate | 96% | examples/pipeline-forecast/pipeline_summary.json: commit_quality.rate; x 100 | TRUE |
| commit_close_goal | 90% | examples/pipeline-forecast/pipeline_summary.json: config.commit_close_goal; x 100 | TRUE |
| next_open_pipeline | $1.25M | examples/pipeline-forecast/pipeline_summary.json: coverage.next.open_pipeline | TRUE |
| next_target | $3.27M | examples/pipeline-forecast/pipeline_summary.json: coverage.next.target | TRUE |
| next_coverage | 0.38x | examples/pipeline-forecast/pipeline_summary.json: coverage.next.total | TRUE |
| under_approved | 32 | examples/deal-desk/deal_desk_summary.json: rule_counts.under_approved | TRUE |
| forecast_stage_weighted | $4.65M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount; period from forecast.current.period | TRUE |
| forecast_stage_weighted_2 | $4.65M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount; period from forecast.current.period | TRUE |
| next_gap | $10.21M | examples/pipeline-forecast/pipeline_summary.json: coverage.next.gap | TRUE |
| bookings_qtd_2 | $1.22M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.won | TRUE |
| bookings_target_2 | $2.97M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | TRUE |
| bookings_attainment_2 | 41% | ratio of [examples/pipeline-forecast/pipeline_summary.json: coverage.current.won (sum)] to [examples/pipeline-forecast/pipeline_summary.json: coverage.current.target (sum)]; x 100 | TRUE |
| forecast_stage_weighted_3 | $4.65M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount; period from forecast.current.period | TRUE |
| bookings_target_3 | $2.97M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | TRUE |
| forecast_vs_target | 157% | ratio of [examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount (sum); period from forecast.current.period] to [examples/pipeline-forecast/pipeline_summary.json: coverage.current.target (sum)]; x 100 | TRUE |
| arr_end | $10.03M | sample-data/revenue_arr_bridge.csv: the end of one row; period from quarter | TRUE |
| arr_target | $10.53M | sample-data/revenue_targets.csv: the target of one row where metric = arr; period from period | TRUE |
| arr_attainment | 95% | ratio of [sample-data/revenue_arr_bridge.csv: the end of one row; period from quarter] to [sample-data/revenue_targets.csv: the target of one row where metric = arr; period from period]; x 100 | TRUE |
| arr_net_new | $692k | sample-data/revenue_arr_bridge.csv: the net_new of one row; period from quarter | TRUE |
| net_new_target | $944k | sample-data/revenue_targets.csv: the target of one row where metric = net_new_arr; period from period | TRUE |
| net_new_attainment | 73% | ratio of [sample-data/revenue_arr_bridge.csv: the net_new of one row; period from quarter] to [sample-data/revenue_targets.csv: the target of one row where metric = net_new_arr; period from period]; x 100 | TRUE |
| nrr | 111.2% | sample-data/revenue_retention.csv: the nrr_pct of one row; period from quarter | TRUE |
| nrr_target | 101.0% | sample-data/revenue_targets.csv: the target of one row where metric = nrr_pct; period from period | TRUE |
| bookings_qtd_3 | $1.22M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.won | TRUE |
| bookings_target_4 | $2.97M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | TRUE |
| open_pipeline | $5.00M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.open_pipeline | TRUE |
| coverage_to_go | 2.86x | examples/pipeline-forecast/pipeline_summary.json: coverage.current.to_go | TRUE |
| coverage_needed | 3.51x | examples/pipeline-forecast/pipeline_summary.json: coverage.target_coverage | TRUE |
| next_open_pipeline_2 | $1.25M | examples/pipeline-forecast/pipeline_summary.json: coverage.next.open_pipeline | TRUE |
| next_target_2 | $3.27M | examples/pipeline-forecast/pipeline_summary.json: coverage.next.target | TRUE |
| next_coverage_2 | 0.38x | examples/pipeline-forecast/pipeline_summary.json: coverage.next.total | TRUE |
| next_gap_2 | $10.21M | examples/pipeline-forecast/pipeline_summary.json: coverage.next.gap | TRUE |
| win_rate | 20% | examples/pipeline-forecast/pipeline_summary.json: win_rate.used_count; x 100 | TRUE |
| win_rate_low | 18% | examples/pipeline-forecast/pipeline_summary.json: win_rate.used_low; x 100 | TRUE |
| win_rate_high | 23% | examples/pipeline-forecast/pipeline_summary.json: win_rate.used_high; x 100 | TRUE |
| win_rate_n | 736 | examples/pipeline-forecast/pipeline_summary.json: win_rate.used_n | TRUE |
| icp_top | 31 | examples/icp-scoring/scored_prospects.csv: count of rows where tier = Tier 1 | TRUE |
| icp_scored | 200 | examples/icp-scoring/scored_prospects.csv: count of rows | TRUE |
| arr_new | $455k | sample-data/revenue_arr_bridge.csv: the new of one row; period from quarter | TRUE |
| arr_expansion | $371k | sample-data/revenue_arr_bridge.csv: the expansion of one row; period from quarter | TRUE |
| arr_contraction | -$102k | sample-data/revenue_arr_bridge.csv: the contraction of one row; period from quarter; x -1 | TRUE |
| arr_churn | -$32k | sample-data/revenue_arr_bridge.csv: the churn of one row; period from quarter; x -1 | TRUE |
| arr_net_new_2 | $692k | sample-data/revenue_arr_bridge.csv: the net_new of one row; period from quarter | TRUE |
| arr_start | $9.34M | sample-data/revenue_arr_bridge.csv: the start of one row; period from quarter | TRUE |
| arr_end_2 | $10.03M | sample-data/revenue_arr_bridge.csv: the end of one row; period from quarter | TRUE |
| forecast_low | $4.28M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.low | TRUE |
| forecast_high | $5.65M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.high | TRUE |
| forecast_stage_weighted_4 | $4.65M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=stage-weighted].amount; period from forecast.current.period | TRUE |
| forecast_rep_call | $4.19M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=rep call].amount; period from forecast.current.period | TRUE |
| forecast_category | $5.16M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=category-weighted].amount; period from forecast.current.period | TRUE |
| forecast_hist | $2.31M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.rows[method=historical conversion].amount; period from forecast.current.period | TRUE |
| sim_p10 | $4.24M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.simulation.p10 | TRUE |
| sim_p90 | $5.07M | examples/pipeline-forecast/pipeline_summary.json: forecast.current.simulation.p90 | TRUE |
| sim_runs | 10,000 | examples/pipeline-forecast/pipeline_summary.json: forecast.current.simulation.runs | TRUE |
| bookings_target_5 | $2.97M | examples/pipeline-forecast/pipeline_summary.json: coverage.current.target | TRUE |
| commit_close_rate_2 | 96% | examples/pipeline-forecast/pipeline_summary.json: commit_quality.rate; x 100 | TRUE |
| commit_low | 85% | examples/pipeline-forecast/pipeline_summary.json: commit_quality.low; x 100 | TRUE |
| commit_high | 99% | examples/pipeline-forecast/pipeline_summary.json: commit_quality.high; x 100 | TRUE |
| commit_n | 45 | examples/pipeline-forecast/pipeline_summary.json: commit_quality.n | TRUE |
| commit_close_goal_2 | 90% | examples/pipeline-forecast/pipeline_summary.json: config.commit_close_goal; x 100 | TRUE |
| nrr_2 | 111.2% | sample-data/revenue_retention.csv: the nrr_pct of one row; period from quarter | TRUE |
| nrr_target_2 | 101.0% | sample-data/revenue_targets.csv: the target of one row where metric = nrr_pct; period from period | TRUE |
| grr | 94.6% | sample-data/revenue_retention.csv: the grr_pct of one row; period from quarter | TRUE |
| grr_target | 91.0% | sample-data/revenue_targets.csv: the target of one row where metric = grr_pct; period from period | TRUE |
| logos_churned | 2 | sample-data/revenue_retention.csv: the logos_churned of one row; period from quarter | TRUE |
| logos_start | 174 | sample-data/revenue_retention.csv: the logos_start of one row; period from quarter | TRUE |
| arr_at_risk | $134k | sample-data/revenue_at_risk.csv: sum of arr_lost; period from month | TRUE |
| at_risk_accounts | 11 | sample-data/revenue_at_risk.csv: count of rows; period from month | TRUE |
| aged_flagged | 23 | examples/pipeline-forecast/pipeline_summary.json: aging.flag | TRUE |
| slipped_out | 8 | examples/pipeline-forecast/pipeline_summary.json: slippage.out_of_quarter | TRUE |
| source_share | 83% | examples/pipeline-forecast/pipeline_summary.json: by_source.concentrated.share; x 100 | TRUE |
| source_name | Inbound | examples/pipeline-forecast/pipeline_summary.json: by_source.concentrated.source | TRUE |
| under_approved_2 | 32 | examples/deal-desk/deal_desk_summary.json: rule_counts.under_approved | TRUE |
| won_deals | 110 | examples/deal-desk/deal_desk_summary.json: won_deals | TRUE |
| price_errors | 15 | examples/deal-desk/deal_desk_summary.json: rule_counts.price_errors | TRUE |
| weighted_discount | 14.4% | examples/deal-desk/deal_desk_summary.json: discounts.weighted_discount | TRUE |
| audit_issues | 136 | examples/data-audit/audit_summary.json: issue_counts (sum) | TRUE |
| audit_issue_types | 23 | examples/data-audit/audit_summary.json: issue_counts (count) | TRUE |
| rebalance_segments | 2 | examples/territories/territories_summary.json: balance.before (count) where verdict = rebalance | TRUE |
| territory_segments | 3 | examples/territories/territories_summary.json: balance.before (count) | TRUE |

### For whoever rebuilds this pack

To check it again: `python3 check_claims.py --doc pack.md --claims claims.json --data <folder the source paths start from>`. The situation, recommendations and asks come from commentary.json.
