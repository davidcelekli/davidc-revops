# Pipeline health and forecast: full workflow and backtest

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The original introduction, every workflow step in full, including the sample-data command and the checklist for reading the report, and how to run and read the backtest, moved verbatim from SKILL.md.

## Introduction

Answer four questions from a company's own CRM history: is there enough pipeline, is it real,
which deals are at risk, and what will actually close? Every rate comes from the company's own
closed deals, not CRM defaults or a rule of thumb, and every forecast number names its method.

The skill reads files only. It never edits the CRM, never moves a deal's stage or category, and
never contacts anyone. Changes come out as recommendations the user decides on.

## Workflow

1. **Check the files.** Rows, open/won/lost counts, date range, quarters of closed history, which
   optional files and columns exist. Tell the user which sections will be "not assessed" and what
   would unlock them. Ask for the fiscal year start month if it isn't January.
2. **Run the analysis:**
   ```bash
   python3 scripts/pipeline_forecast.py --opportunities opps.csv --targets targets.csv \
     [--stage-history stage_history.csv] [--snapshots snapshots.csv] [--close-date-history close_dates.csv] \
     [--forecast-calls calls.csv] [--call-calendar calendar.csv] [--field-history field_history.csv] \
     [--actions-log actions.csv] [--as-of YYYY-MM-DD] [--fiscal-year-start 1] [--currency EUR] \
     [--config config.json] [--coverage-target 3] --out pipeline-report/
   ```
   On the pack's sample data (from the pack root):
   ```bash
   python3 skills/revops-pipeline-health-forecast/scripts/pipeline_forecast.py \
     --opportunities sample-data/pipeline_opportunities.csv --targets sample-data/pipeline_targets.csv \
     --stage-history sample-data/pipeline_stage_history.csv --snapshots sample-data/pipeline_snapshots.csv \
     --close-date-history sample-data/pipeline_close_date_history.csv \
     --forecast-calls sample-data/pipeline_forecast_calls.csv --call-calendar sample-data/pipeline_call_calendar.csv \
     --field-history sample-data/pipeline_field_history.csv --actions-log sample-data/pipeline_review_actions.csv \
     --as-of 2026-11-30 --out pipeline-report/
   ```
   Everything is rebuilt as it stood on the as-of date: later deals, closes and history are set aside.
   Stage entries dated after a won or lost deal's close date are left out too, and counted under data readiness.
3. **Read the report critically before writing anything:**
   - Data readiness: unread values, mixed date formats, unknown statuses, duplicate IDs. If the
     hygiene section says the data is poor, say so first and suggest a data audit.
   - Win rate: the report uses the broad rate (counting no-decisions) when it can. Check the loss
     reasons really mark no-decisions. Every win rate and stage rate shows n and a 95% interval; under
     30 deals it says "small sample". Quote the interval with the rate, and don't call two rates different
     when their intervals overlap widely.
   - Losses by reason (`losses_by_reason.csv`): each reason's count, amount and share of all losses, and
     its share in each segment, source and owner against everywhere else ("24 of 35 vs 40 of 190"). A
     competitor named in the reason or a `competitor` column shows up here. A reason stands out only with
     5+ deals in that group and a Bonferroni-corrected p-value (the report says how many tests ran);
     even then it is a question for that team, not a cause.
   - Won vs lost stage paths (`stage_path_diff.csv`, needs stage history): which stage moves won and lost
     deals made in their first few stages. Associated with winning, not proof it causes it. Moves made at
     the same rate by both are left out of the report table (counted; still in the CSV).
   - Stage conversion: stages under 30 closed deals are indicative only. Check the inferred stage
     order with the user; a wrong order corrupts every stage number.
     Quote the entry-cohort conversion (deals that entered the stage in the history quarters, followed
     to today) as the stage conversion, by count and by value; a row marked still maturing is a floor.
   - Velocity: check which stage marks a deal as qualified (the report names it) and quote new business
     apart from expansion and renewal when the data has a type column.
   - Coverage: open coverage is open pipeline / target and leaves out what has closed won; won + open
     coverage adds it back. Target coverage is 1 / the company's own week-3 conversion: the share
     of the pipeline open at week 3 (days 14-20) that closed won in the quarter. Deals created later, or
     pulled in, are shown apart, because pipeline held at week 3 did not produce them. Without
     snapshots it falls back to 1 / win rate, which counts the whole deal life, not the quarter.
     Say which one was used. The next-quarter need is a week-3 target, not a "this week" task.
   - Stated coverage rule (optional): ask "what coverage do you target, and where did that number come
     from?" and pass the answer as `--coverage-target 3`, or in the config as `coverage_target` and
     `coverage_target_by_segment` (`{"Enterprise": 4, "SMB": 2.5}`); a segment without its own value is
     held to `coverage_target`. The "Stated coverage rule" section and `coverage_rule` in the summary
     compare each stated multiple with 1 / that segment's own week-3 conversion (else 1 / its win rate
     by value, labelled indicative) and flag those more than 25% apart (`coverage_rule_tolerance`
     [pack default]); segments under `segment_min_n` closed deals are not assessed. Wiki:
     failure-modes/fixed-coverage-rule.md and metrics/pipeline-coverage.md (coverage comes from the
     team's own fixed-point conversion, set per segment, not a fixed multiple). Without the rule there
     is no section and no key.
   - Forecast: the range is commit to best case; the point estimate is the median of the model
     methods the report doesn't label as biased. If the point is outside the range, say so: that
     gap is the forecast conversation. Name the deals that drive it. The simulated P10-P90 is the
     spread the historical rates imply; it is not back-tested and not in the point estimate, so don't
     present it as a confidence interval for the quarter. Run the backtest (below) to see how often it
     held in past quarters. When P10 is above the best-case roll-up the
     report warns in that quarter: reps may be leaving winnable deals out of best case.
   - Call below closed won: when the rep call for the current quarter is below what has already closed
     won (team or per rep), the call is stale or wrong, and the report says so
     (`forecast.current.call_below_won`). Ask for a fresh call before comparing it with the models.
   - Time to win and time in stage: the report gives the usual won-only median and a Kaplan-Meier one
     that also counts open deals. The first runs short, the second runs long; the truth is between.
     Aging flags still use the completed-visit medians.
   - Commit close rate: with snapshots, the deals in each category at the week-3 snapshot of each past
     quarter, and how many closed won by quarter end. Deals pushed past the quarter count as slips, as do
     lost ones, so the report gives won, lost and pushed. Best case and pipeline get the same treatment, and
     these rates weight the category forecast. Without snapshots it uses the category each closed deal
     still carries. That never sees a pushed deal, so it runs high and the report says so.
   - Close-date push rate: the share of open deals now due in a later month or quarter than first set, and
     the share past due, by rep and stage (`close_date_push_rate.csv`). "At least" means some deals have no
     first close date on file.
   - Sales cycle: with `acceptance_stage` and stage history it runs from acceptance to close, as the wiki
     defines it; otherwise from the created date, which includes time before qualification. Say which.
   - Pushes: a close date moved 30+ days, into a later month or out of the quarter. A commit deal pushed
     twice or out of the quarter is its own risk: reconfirm the date with the buyer or move it down a category.
   - Stale deals: any open deal with no activity in 30 days is a risk, and coverage is also shown without
     stale deals.
   - Accuracy is scored on each rep's call standing on day 21 of the quarter (`accuracy_snapshot_day`),
     not the last call, which is made when most deals have closed and flatters accuracy. A rep with no call
     by then is scored on their first later call, and the report counts those. The latest-call numbers are in
     the summary for comparison only.
   - Rep bias: needs three completed quarters per rep and a consistent direction; otherwise "no
     clear bias yet". Team bias near zero can hide two reps far off in opposite directions. The
     tracking signal (cumulative error / mean absolute error) is flagged beyond ±4, which needs 5+
     quarters of calls; a flagged rep inside the bias limit gets the verdict "calls run persistently
     low/high", a small but steady drift.
   - Forecast-call discipline (only with a call calendar, field history or actions log): the share of Commit and
     Best case deals updated between the previous cutoff and each call's cutoff, and how many changed after
     it, up to the call; category conversion per quarter from the week-3 snapshot (Commit should convert above Best case); open
     Commit deals with no next step or a past close date; actions carried forward with no owner or past due.
     No benchmark exists for any of them: compare reps and the trend, never a pass mark. A last-modified basis
     runs high (automations touch records) and covers only the latest call; say so.
4. **Write the deliverables** (below) from the report, `deal_risks.csv`, `forecast.csv`,
   `stage_conversion.csv`, `losses_by_reason.csv`, `stage_path_diff.csv` and `call_trajectory.csv`, plus
   what you found in step 3. The report's "Recommendation candidates" are inputs for your
   recommendations (rules under Outputs), not the final list.

## Backtest: how good has the forecast been?

Before leaning on one forecast method, replay it on past quarters. `scripts/backtest.py` runs the forecast as it
stood on day 14 (the start of week 3) of each of the last N completed quarters, then scores every method against
what that quarter actually closed. It takes the same files and config as the forecast:

```bash
python3 scripts/backtest.py --opportunities opps.csv --targets targets.csv [--stage-history ...] \
  [--snapshots ...] [--close-date-history ...] [--forecast-calls ...] [--config config.json] \
  --as-of YYYY-MM-DD [--quarters 4] [--checkpoint-day 14] --out backtest/
```

It writes `backtest.md`, `backtest.csv` (one row per quarter and method), `backtest_quarters.csv` and
`backtest_summary.json`. Read it like this:

- **Mean absolute error and bias per method.** Bias is forecast minus actual as a share of actual. A method that
  leans the same way quarter after quarter is the finding, not the one that was closest once.
- **The simulated P10-P90 band.** The forecast labels it "not back-tested"; this is the test. An honest 80% band
  holds the actual about 8 quarters in 10. If it holds far fewer, say the band is too confident.
- **Fewer than 3 quarters replayed** names no winner. Say it is a first look.
- **Without snapshots** open deals keep today's amount and category, which flatters every method; the replay
  notes say so. Recommend weekly snapshots before trusting the ranking.
- Never tune probabilities on the quarters you then score: the backtest uses the forecast as it stood, so it
  measures, it doesn't fit.
