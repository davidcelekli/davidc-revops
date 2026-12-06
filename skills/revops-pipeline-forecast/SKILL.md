---
name: revops-pipeline-forecast
description: "Checks B2B pipeline health from CRM exports: win rates, own stage conversion, coverage three ways, aging, slippage, deal risks with review questions, a forecast range from four methods, rep bias. Read-only. Use for pipeline reviews, coverage or forecasts."
---

# RevOps pipeline forecast

Answer four questions from a company's own CRM history: is there enough pipeline, is it real,
which deals are at risk, and what will actually close? Every rate comes from the company's own
closed deals, not CRM defaults or a rule of thumb, and every forecast number names its method.

The skill reads files only. It never edits the CRM, never moves a deal's stage or category, and
never contacts anyone. Changes come out as recommendations the user decides on.

## When to use / when not

| Situation | Use |
|---|---|
| "Do we have enough pipeline?", "what will we close this quarter?", "which deals are at risk?" | this skill |
| Preparing a weekly pipeline or forecast review | this skill |
| "Are our stages right?", "are reps sandbagging or over-calling?" | this skill (with stage history or past calls) |
| CRM data too messy to trust (duplicates, blanks, missing dates) | `revops-data-audit` first |
| Discounting, approvals, booked vs billed | `revops-deal-desk` |
| Which prospects to work first | `revops-icp-scoring` |
| Rep capacity and territory balance | `revops-territories` |

## Inputs

| Input | Needed? | Notes |
|---|---|---|
| Opportunity export (CSV/XLSX) | Required | Open **and** closed deals: ID, amount, stage, created date, close date; plus owner, account, status (open/won/lost), loss reason, forecast category, next step, next step date, next meeting date, last activity date, contact role or title, segment, source. At least 4 quarters of closed history. |
| Targets (CSV/XLSX) | Required | Target by period (`2026-Q4`, `Q4 2026` or a `period_start` date); add an `owner` column for rep targets. |
| Stage history | Recommended | One row per stage entry: opportunity ID, stage, entered date. Enables true conversion, skipped stages and days in stage. |
| Weekly snapshots or close-date history | Recommended | Snapshots: snapshot date, ID, amount, stage, close date, category, status. Close-date history: ID, close date, changed at, optional reason. Enable dated slippage, the waterfall and week-3 conversion. Without them, slippage comes from `push_count` and `original_close_date` (approximate) and the waterfall is "not assessed". |
| Past forecast calls | Optional | Owner, period, forecast amount, call date; optional actual. Enables accuracy and bias per rep and, with several calls per quarter, the call trajectory. |
| Config (JSON) | Optional | Thresholds, stage order, win-rate basis. See `references/method.md`. |

Header-only templates for every input are in `templates/`. Column names are matched loosely
(`opp_id`, `deal_id`, `Opportunity ID` all work); unmatched headers are listed in the report. If a required
column can't be found the script stops and names it; ask the user for it. Statuses like
"Closed Won", "closed-won" and "closed_won" are normalised; anything unrecognised is treated as open
and counted in the report.

## Workflow

1. **Check the files.** Rows, open/won/lost counts, date range, quarters of closed history, which
   optional files and columns exist. Tell the user which sections will be "not assessed" and what
   would unlock them. Ask for the fiscal year start month if it isn't January.
2. **Run the analysis:**
   ```bash
   python3 scripts/pipeline_forecast.py --opportunities opps.csv --targets targets.csv \
     [--stage-history stage_history.csv] [--snapshots snapshots.csv] [--close-date-history close_dates.csv] \
     [--forecast-calls calls.csv] [--as-of YYYY-MM-DD] [--fiscal-year-start 1] [--config config.json] \
     --out pipeline-report/
   ```
   On the pack's sample data (from the pack root):
   ```bash
   python3 skills/revops-pipeline-forecast/scripts/pipeline_forecast.py \
     --opportunities sample-data/pipeline_opportunities.csv --targets sample-data/pipeline_targets.csv \
     --stage-history sample-data/pipeline_stage_history.csv --snapshots sample-data/pipeline_snapshots.csv \
     --close-date-history sample-data/pipeline_close_date_history.csv \
     --forecast-calls sample-data/pipeline_forecast_calls.csv --as-of 2026-11-30 --out pipeline-report/
   ```
   Everything is rebuilt as it stood on the as-of date: later deals, closes and history are set aside.
3. **Read the report critically before writing anything:**
   - Data readiness: unread values, mixed date formats, unknown statuses, duplicate IDs. If the
     hygiene section says the data is poor, say so first and suggest a data audit.
   - Win rate: the report uses the broad rate (counting no-decisions) when it can. Check the loss
     reasons really mark no-decisions.
   - Stage conversion: stages under 30 closed deals are indicative only. Check the inferred stage
     order with the user; a wrong order corrupts every stage number.
   - Coverage: target coverage is 1 / the company's own week-3 conversion (days 14-20). Without
     snapshots it falls back to 1 / win rate, which counts the whole deal life, not the quarter.
     Say which one was used. The next-quarter need is a week-3 target, not a "this week" task.
   - Forecast: the range is commit to best case; the point estimate is the median of the model
     methods the report doesn't label as biased. If the point is outside the range, say so: that
     gap is the forecast conversation. Name the deals that drive it.
   - Commit close rate: read from each closed deal's category in the last snapshot before it
     closed. Without snapshots it uses the category the closed deal still carries (approximate);
     some CRMs overwrite it at close, and if every closed deal says "Closed" it is "not assessed".
   - Rep bias: needs three completed quarters per rep and a consistent direction; otherwise "no
     clear bias yet". Team bias near zero can hide two reps far off in opposite directions.
4. **Write the deliverables** (below) from the report, `deal_risks.csv`, `forecast.csv` and
   `stage_conversion.csv`, plus what you found in step 3.

## Outputs

Hand back the `pipeline-report/` folder and a summary in chat:

1. **Pipeline health:** hygiene, win rate both ways (and which is used), stage conversion,
   coverage three ways, win rate and pipeline by source and segment (with a flag when one source
   carries most of it), velocity by segment, net new pipeline, aging, slippage, pushes without a
   reason, waterfall.
2. **Forecast sheet** (`forecast.csv`): each method's number and basis, the range, the point
   estimate, and the commit deals behind the gap between call and model.
3. **Deal risk table** (`deal_risks.csv`): ranked by amount x risk points, each with its reasons
   and one question for the deal review.
4. **Accuracy and bias per rep** when past calls were supplied, plus each rep's calls through the
   quarter (first, middle, latest) against the result, flagging late-moving forecasts.
5. **Stage design notes:** too many stages, skipped stages, stages named for seller activity,
   and win probabilities that fall as stages advance.
6. **Weekly review agenda:** what changed, swing deals, call vs model, aged and pushed deals,
   next quarter's pipeline, and "no next step, no deal".
7. **Recommendations:** at most 3 "this week", the rest "this quarter". Each has what, why (the
   finding), expected effect as a direction or range (never an invented number), owner, effort
   (S/M/L) and the measure that shows it worked. Mark stage, category and policy changes as
   decisions for the user.

## Rules

- Probabilities come from many closed deals, calculated centrally, never from reps' per-deal
  guesses or CRM defaults.
- Show the 3x rule only as a reference. The target is the company's own number.
- A missing input means "not assessed", never a guess or a silent default.
- Label every threshold with its source (`references/method.md`). Never quote vendor accuracy
  claims or vendor risk percentages as benchmarks.
- Keep deal and customer data inside the report folder; no uploads without the user's go-ahead.

## Anti-patterns

- Presenting the stage-weighted number as "the forecast". It's one view; the range and the gap
  between methods are the point.
- Comparing coverage to 3x because "that's the benchmark".
- Calling a deal at risk without the reason, or a rep biased on one quarter.
- Moving deals between categories or stages in the CRM on the user's behalf.
- Measuring forecast accuracy on the quarters used to calibrate the probabilities.

## References

- `references/method.md`: formulas, default thresholds with source labels, config keys.
- `references/sources.md`: the research behind each default, with links.
