# Pipeline health and forecast: outputs and grounding

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The full description of each deliverable, the rules in their full wording, and the RevOps wiki pages the rules are grounded in, moved verbatim from SKILL.md.

## Outputs

Hand back the `pipeline-report/` folder and a summary in chat:

1. **Pipeline health:** hygiene, win rate both ways (and which is used), stage conversion (closed deals for
   the forecast's stage weights, and the entry cohort by count and value, open deals included),
   coverage (open, won + open and to-go, against your own target), win rate and pipeline by source
   and segment (with a flag when one source carries most of it), velocity from qualified open deals by
   segment and by deal type (new business, expansion and renewal apart; the `all` row is blended), net new
   pipeline, aging, slippage, pushes without a reason, waterfall.
2. **Forecast sheet** (`forecast.csv`): each method's number and basis, the range, the point
   estimate, the simulated P10/P50/P90 (`p10` and `p90` columns on the "simulated (P50)" row), and the
   commit deals behind the gap between call and model.
3. **Deal risk table** (`deal_risks.csv`): ranked by amount x risk points, each with its reasons
   and one question for the deal review.
4. **Accuracy and bias per rep** when past calls were supplied, plus each rep's calls through the
   quarter (first, middle, latest) against the result, flagging late-moving forecasts
   (`call_trajectory.csv`; its own report section).
5. **Stage design notes:** too many stages, skipped stages, stages named for seller activity,
   and win probabilities that fall as stages advance.
6. **Weekly review agenda:** what changed, swing deals, call vs model, aged and pushed deals,
   next quarter's pipeline, and "no next step, no deal".
7. **Forecast-call discipline** (with its inputs): cutoff compliance per call and per rep, category conversion
   per quarter, Commit rule breaks and carried-forward actions (`cutoff_compliance.csv`,
   `category_conversion.csv`, `category_rule_breaks.csv`, `review_actions.csv`). Without those inputs every
   output is exactly as before.
8. **Recommendations:** at most 3 "this week", the rest "this quarter". Each has what, why (the
   finding), expected effect as a direction or range (never an invented number), owner, effort
   (S/M/L) and the measure that shows it worked. Mark stage, category and policy changes as
   decisions for the user.

## Grounded in

Pages of the RevOps wiki behind the exclusion, accuracy, commit, push, lens and forecast-call discipline rules:

- [Opportunity stage definitions](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/opportunity-stage-definitions.md)
- [Forecast accuracy](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/forecast-accuracy.md)
- [Commit slip rate](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/commit-slip-rate.md)
- [Close-date push rate](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/close-date-push-rate.md)
- [Stale pipeline](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-pipeline.md)
- [CRM update cutoff compliance](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/crm-update-cutoff-compliance.md) and [forecast call on stale data](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/forecast-call-on-stale-data.md)
- [Forecast category conversion](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/forecast-category-conversion.md) and [forecast without category rules](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/forecast-without-category-rules.md)
- [Reviews without actions](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/reviews-without-actions.md) and [operating cadences](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/operating-cadences.md)
- [Usage revenue forecast like bookings](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/usage-forecast-as-bookings.md)

## Rules

- Probabilities come from many closed deals, calculated centrally, never from reps' per-deal
  guesses or CRM defaults.
- Show the 3x rule only as a reference. The target is the company's own number.
- A missing input means "not assessed", never a guess or a silent default.
- Label every threshold with its source (`references/method.md`). Never quote vendor accuracy
  claims or vendor risk percentages as benchmarks.
- Keep deal and customer data inside the report folder; no uploads without the user's go-ahead.
- The CSVs are safe to open in a spreadsheet: a text cell starting with `=`, `+`, `-`, `@`, a tab or a
  carriage return gets a leading `'`, so a deal named `=HYPERLINK(...)` stays text. Numbers are unchanged.
