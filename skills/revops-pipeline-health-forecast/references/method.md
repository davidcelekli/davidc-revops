# Method: formulas, defaults and their sources

Source labels: [research], [practitioner], [company], [vendor] or [pack default], as defined in
`../../revops-icp-scoring/references/method.md`. Forrester and Gartner are a [research firm], which
sits between [research] and [practitioner]. Every threshold can be changed in the config JSON.

## Config file

```json
{
  "fiscal_year_start_month": 1,
  "history_quarters": 4,
  "min_stage_n": 30,
  "win_rate_basis": "broad",
  "stage_order": ["Discovery", "Qualified", "Proposal", "Negotiation"],
  "aging_warn": 1.5, "aging_flag": 2.0,
  "push_days": 30, "repeat_push_count": 3, "commit_push_count": 2,
  "stale_activity_days": 30, "accuracy_snapshot_day": 21,
  "acceptance_stage": null, "pricing_model": null,
  "commit_activity_days": 14, "commit_close_goal": 0.9,
  "accuracy_goal": 0.1, "bias_flag": 0.1
}
```

Keys left out keep their defaults. Other keys: `segment_min_n`, `median_min_n`,
`rule_of_thumb_coverage`, `week3_days`, `commit_stage_min`, `commit_min_n`, `rep_commit_min_n`,
`bias_min_periods`, `max_stages`, `skip_flag`, `skip_min_n`, `swing_share`, `alpha`,
`audit_missing_share`, `scrub_trigger`, `seller_activity_words`, `lost_stage_words`,
`decision_maker_words`, `risk_points`, `source_min_n`, `source_concentration`,
`push_reason_missing_flag`, `call_swing_flag`, `call_swing_min_calls`, `small_sample_n`,
`path_window`, `simulation_runs`, `simulation_seed`, `tracking_signal_flag`, `loss_reason_min_count`,
`excluded_stage_words`, `unqualified_stage_words`, `cutoff_days_before_call`, `forecast_discipline`,
`qualified_stage` (velocity; see below), `cohort_open_flag` (stage conversion; see below). A value out of
range (for example `history_quarters` of 0, or a fraction above 1) stops the run with a JSON
error naming the key.

## Reading the data

- **Fiscal quarters:** a fiscal year is named for the calendar year it ends in. With a February
  start, November 2026 to January 2027 is FY2027-Q4. The label carries FY whenever the year
  doesn't start in January (a calendar quarter is 2026-Q4), as in the other skills. Works for any start month. The report states
  this convention on its first line. Target periods can be quarter labels (`2026-Q4`, `Q4 2026`,
  `FY27 Q4`), a `period_start` date, or calendar months (`2026-10`), which are summed into quarters.
- **Statuses:** the status column is read first, then the stage name. "lost", "no decision" and
  the exit-stage words count as lost: by default dead, cancelled, not won, won't pursue, abandoned
  (`lost_stage_words` [pack default], extendable). "won" counts only
  as a whole word, so "Not won" and "Won't pursue" are lost, not won. A status of just "Closed"
  takes its outcome from the stage; a deal marked only "Closed" (status or stage) with no won or
  lost outcome is counted as lost, and the report says how many. Anything else is treated as open
  and counted in the report, which lists every stage value read as open.
- **Exclusions, not losses** [company: GitLab's stage design, via the RevOps wiki's
  [opportunity stage definitions](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/opportunity-stage-definitions.md)
  and [win rate without a definition](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/undefined-win-rate.md)]:
  a status or stage with an `excluded_stage_words` word (duplicate, junk, spam, invalid) or an
  `unqualified_stage_words` word (unqualified, disqualified), or a loss reason with an `excluded_stage_words`
  word, marks a record that was never a deal. "Unqualified - no budget" as the reason on a lost deal stays a loss. It is
  left out of win rates, stage conversion, cycle times and open pipeline, after the as-of rebuild. A duplicate
  or junk record is never reopened as open pipeline, whatever its close date; an unqualified or disqualified one closed after the as-of date was open then, like a lost deal. A won outcome always wins. With `acceptance_stage`
  set and stage history, an unqualified or disqualified deal that had reached that stage or a later one is
  a loss instead, because GitLab allows Unqualified only before acceptance; duplicates never are. Without
  `acceptance_stage` every unqualified record is left out [pack default], and the report suggests setting it.
  The counts are in `exclusions` in the summary. revops-stage-conversion applies the same words and rule.
- **Deal type** (`type`, `opportunity_type`, `deal_type`): read as new business, expansion, renewal or
  other from its words. Win rate and current and next-quarter coverage are given per type in `by_type`;
  a target row with a `type` column (and no owner) is that type's target. The headline numbers are blended
  across types and the report says so; without the column it says the split was not assessed
  [wiki: [pipeline management](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/pipeline-management.md) PIP-Q09; Ebsta and Pavilion
  2025, new business 19% vs renewal 45% win rates, vendor].
- **Usage-based and hybrid pricing** (`pricing_model` column, or the `pricing_model` config key for deals
  without one: `usage` or `hybrid`): such a deal counts only its `committed_amount` toward coverage, won
  value and the forecast; the amount column is read as expected value and the difference is reported as
  consumption left out. Snapshot amounts of such a deal are scaled by the same committed / expected ratio, so
week-3 conversion compares like with like. A usage deal with no committed amount keeps its amount and is counted
  [practitioner: RevOps Impact, forecasting in a usage-based world, via the wiki's
  [usage revenue forecast like bookings](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/usage-forecast-as-bookings.md)].
- **Exit stages** (won, lost or any of the words above) are left out of the stage funnel, stage
  order and days in stage, with or without a status column.
- **Stage entries after a deal closed** (a won or lost deal's entries dated later than its close
  date) are left out and counted: nothing after the outcome is part of the path, for stage order,
  conversion, days in stage (median and Kaplan-Meier) and won vs lost paths alike. A deal whose
  close date precedes all its history drops out of the stage tables. The report's data readiness
  section gives the count; `pipeline_summary.json` has it under
  `data_checks.dropped["stage entry after the deal closed"]`. Same rule and wording as
  `revops-stage-conversion`.
- **As-of date:** `--as-of`, else the latest date in the data. Every input is rebuilt as it stood on
  that day: deals created later are left out; deals closed later count as open at the stage they
  held then (stage history, else the latest snapshot, else "unknown at as-of"); open deals whose
  stage or close date changed later go back to the values they had then; stage history,
  snapshots and close-date changes after it are ignored. Activity dated after it is treated as
  unknown, so it neither clears nor triggers the quiet-commit check. The report counts each.
- **Row order:** apart from duplicate IDs (the first row in the file is kept, and duplicates are
  counted), no result depends on the order of rows. Same-day stage entries are put in funnel order
  and counted; stage order ties are broken alphabetically; two calls for the same rep, quarter and
  date keep the higher one; sums use exact float summation.
- **No-decisions:** a status or loss reason containing "no decision".
- **Dates:** ISO, US, day-first and text dates ("Mar 10, 2026"). Day/month order is decided once per file from
  all its date columns (`scripts/date_order.py`, the same rule in every skill). `date_order` in the config (`"dmy"` or
  `"mdy"`) always wins. Otherwise only dates that are real one way vote (25/03 is day first, 03/25 month first); ISO
  dates and impossible ones (31/02, 45/13) don't. At least two thirds of the votes decide, and each date that isn't real
  in that order is listed and left unread. Under two thirds the file is undecided: a column whose own dates agree (at
  least 3 votes, two thirds) is read its own way, and a date with one possible reading is read that way. An undecided
  file and one with no vote follow the order the run's other files agree on. When none tells, or they disagree, dates
  read month first. The data notes name the files followed or the assumption first, with the number of dates it affects
  and the config key. Only an undecided file that no other file settles, with a two-way date in more than 5% of its
  rows, is withheld [pack default]: the opportunity file (or a targets file with only dates) stops the run, any other
  file is not assessed. An order set in the config is followed, not judged, but when it makes more than 5% of a
  column's dates impossible, what rests on that column is not assessed (close dates carry every total, so
  there the run stops with that reason; without created dates, cycle, velocity and pipeline created are not assessed). The note gives the number of dates and
  says that the columns may be written in different orders ("auto" reads each its own way). At 5% or under the figures
  stand and the dates are listed. `date_order` takes one value for all columns, not one per column.
- **IDs that don't join:** stage history, snapshots and close-date history are matched to the opportunity export by ID. A
  Salesforce ID of 18 characters is matched on its first 15 when its check characters hold. The share of rows matched is in
  `id_join`. A file where nothing matches is not used. A snapshot with under 90% of its open pipeline value found in the
  export is not used [pack default]: its deals would all look lost. When that leaves no week-3 snapshot, target coverage is
  not assessed; the win rate does not stand in for it.
- **Amounts:** currency symbols and codes, `%` and accounting parentheses are stripped. Only
  plain numbers (`1234.5`, `1,234.50`) are read; a value whose decimal separator is ambiguous
  (`1.234,50`, `120.001,20`) is a parse failure, reported and left blank, never guessed.
  Prefixed dollars (A$, AU$, C$, CA$, US$, NZ$, HK$, S$, SG$, MX$, R$) are read like `$`; any
  other letters before `$` (`ZZ$5`) are a parse failure.
- **Currency:** `--currency` (an ISO code) wins; otherwise a `currency` column (also
  `currency_code`, `CurrencyIsoCode`, `deal_currency_code`) or the signs and codes on the amounts
  (`€`, `£`, `¥`, `MX$`, `1200 JPY`; a bare `$` names no country and states nothing). One stated
  currency is written to the summary as `currency` and used by the report and the dashboards:
  USD, EUR and GBP with their sign, any other as its code. Two or more stated currencies are
  `currency_check.mixed`: amounts are added as written, never converted, so the report flags it
  and the dashboard drops the sign and says so. None stated: `$`, as before. `--currency` that
  disagrees with the export is reported as a conflict.
- **Columns:** one source column per field, chosen once per file. A deal with a blank amount stays
  blank; the script never falls back to another column (such as ARR) row by row. Headers that match
  no field are listed in the readiness section.
- **Encoding:** UTF-8 (with or without BOM), else Windows-1252, which the report notes.
- **Errors:** unreadable files, bad config and missing columns end with a JSON error and exit 1,
  never a traceback.
- **Probabilities:** if every value in a CRM probability column is 1 or less, it is read as a
  fraction; otherwise as a percentage. Without stage history the stage-weighted forecast uses the
  median CRM probability per stage, and lists stages whose deals carry different values.
- **Stage order:** from config; otherwise inferred from stage history (the stage entered before
  the most others comes first); otherwise numeric prefixes; otherwise file order, flagged.
- **Rows with no ID** are left out and counted. Duplicate IDs keep the first row.
- **Data audit pointer:** any duplicate or missing ID, or more than 5% of deals with no amount,
  adds a line suggesting a full CRM data audit first [pack default].
- **History window:** the last 4 full quarters before the current one [pack default; a
  practitioner guide recommends 12+ months of own conversion]. Fewer than 4 quarters with closed
  deals, or fewer than 30 closed deals, makes the report "indicative only".

## Win rate

```
narrow = won / (won + lost, excluding no-decisions)
broad  = won / (won + lost + no-decisions)
```

Both by count and by value. The broad rate is used by default when no-decisions are identifiable,
because no-decisions use up pipeline [pack default, following Kellogg's point that the choice
changes the coverage target, practitioner]. Without them, broad is "not assessed" and narrow is
used.

## Intervals on rates

Every win rate and stage rate by count carries n and a 95% Wilson score interval (Wilson 1927)
[research]:

```
centre = (p + z²/2n) / (1 + z²/n)
half   = z × sqrt(p(1 - p)/n + z²/4n²) / (1 + z²/n),   z = 1.96
```

It covers the overall win rate (narrow, broad and the one used), win rate by source and by segment,
close rate by forecast category and per rep, pushed vs other deals, and each stage's conversion to
the next and win probability (n = deals that reached the stage). Rates under 30 deals
(`small_sample_n`) are marked "small sample" [pack default]. Rates by value get no interval: a few
large deals drive them, and a count interval would claim more than it knows. Fields: `*_n`, `*_low`,
`*_high` in the summary and at the end of `stage_conversion.csv`.

## Losses by reason

`losses_by_reason.csv`, from every deal closed lost up to the as-of date (not only the history window:
loss reasons are sparse, and nothing here feeds a rate). A blank reason on a no-decision deal reads "No
decision"; otherwise "(blank)". With a `competitor` column (`competitor`, `lost_to`,
`primary_competitor`), each row is a reason and competitor pair.

| Rows | Columns |
|---|---|
| `group_by` = all | count, amount, share of all losses ("N of M"), share of lost amount |
| `group_by` = segment, source, owner | the reason's share of that group's losses ("N of M") vs its pooled share in every other group ("N of M"); `differential` = the first minus the second; two-proportion p-value; `small_sample` when the group has under 30 losses; `tested` and `stands_out` (below) |

A group row is **tested** only when the group and the rest each have 30+ losses (`small_sample_n`) and
the group has 5+ deals with that reason (`loss_reason_min_count`) [pack default]: a reason on 1 or 2
deals can give a tiny p-value against a rest where it never appears, and that is noise. With hundreds
of group-and-reason rows, some pass p < 0.05 by chance, so the threshold is **Bonferroni-corrected**:
a tested row **stands out** when its differential is positive and p < `alpha` / (number of tested
rows), the same correction revops-stage-conversion applies to stage conversion by group [research,
standard; threshold pack default]. The summary's `loss_reason_tests` holds the number of tests, the
corrected threshold and the minimum counts, and the report states them. The report lists up to 5
rows that stand out, as questions to look into. The differential share idea is from whale-skill's
seed scout (MIT).

## Won vs lost stage paths

`stage_path_diff.csv`, from closed deals in the window with stage history:

- Window: each deal's first `path_window` stage entries (default 3 [pack default]; consecutive repeats
  of a stage count once). Only deals with at least `path_window` + 1 entries count, so both groups are
  compared over the same number of steps and the stage a deal closed from never enters the window
  (leakage guard: a lost deal's last stage is where it died). Shorter paths are counted and left out.
- Per transition (A -> B within the window): share of won deals that made it, share of lost deals,
  difference, Wilson intervals for each share, two-proportion p-value, and `small_sample` when either
  group is under 30.
- Read it as "associated with winning". Paths that follow the funnel in order give differences near
  zero; skipped stages, moves back and unusual orders are what it finds.
- The report table leaves out moves that won and lost deals made at the same rate (under half a
  point apart), says how many it left out (`stage_path_diff.meta.no_difference` in the summary), and
  says so in one line when no move differs. The CSV keeps every move.

Ideas from retentioneering-tools' converted-vs-dropped and micro-journey recipes (Apache-2.0).
Without stage history: "not assessed".

## Stage conversion and probabilities

From closed deals in the window that have stage history:

```
reached(s)          = deals that entered s or any later stage
skipped share(s)    = deals that entered a later stage but never s / deals that entered a later stage
conversion(s)       = reached(next stage) / reached(s)
win probability(s)  = won among reached(s) / reached(s)
```

This is a close-date cohort: it leaves out deals still open and so favours fast closers. It stays because the
stage-weighted forecast needs each stage's win probability from finished deals, and `conversion_to_next` keeps
its meaning for anything that reads it (`stage_conversion_basis` in the summary says so).

**Entry cohort** (wiki [opportunity stage conversion](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/opportunity-stage-conversion.md), the preferred view; JSON `stage_cohorts`, `cohort_*` columns in `stage_conversion.csv`):

```
entered(s)          = deals that reached s (entered it or a later stage) on a day in the history quarters,
                      open, won or lost, whatever their close date (a skipped stage is passed on the day of the later entry)
advanced(s)         = of those, deals that reached a later stage by the as-of date
open(s)             = of those, deals still open at s
conversion(s)       = advanced(s) / entered(s), with a 95% Wilson interval
conversion by value = amount of advanced(s) / amount of entered(s), at each deal's current amount
```

A cohort with more than 20% of its deals still open at the stage (`cohort_open_flag`, `cohort_maturing`) hasn't
run a full sales cycle, as the wiki says a cohort needs; its rate is a floor [pack default]. revops-stage-conversion
counts the entry cohort the same way, per deal type and segment too.

Counting "entered s or later" keeps a skipped stage from breaking the funnel. Probabilities come
from history, not CRM defaults: Pipedrive defaults stages to 100% [company docs]; Forrester says
sales ops should calculate probabilities across many deals rather than ask reps [research firm].
A stage needs 30 closed deals before its rate is trusted [pack default].

Days in stage: completed visits (next stage entry, or the close date for a closed deal's last
stage). A stage median needs 10+ completed visits; a stage-and-segment median is used where the
segment has 10+ visits [pack default]. Open deals in a stage without a median aren't aged.

## Time to win and time in stage, counting open deals

Medians of completed visits and of won cycles leave out deals that are still waiting, so they run
short. Alongside them (not instead), the report gives a Kaplan-Meier (product-limit) estimate
(Kaplan and Meier 1958) [research], in which an open deal counts as "not done yet" at its age on the as-of date (censored):

```
S(t) = product over event days u <= t of (1 - done on u / still waiting on u)
median = first day S(t) <= 0.5;  P75 = first day S(t) <= 0.25;  "not reached" when S never gets there
```

- **Time to win:** created to close for won deals closed in the window (events), plus every open deal
  at its age (censored). Lost deals are left out because they will never win. Shown with n, the
  number censored and the won-only median. The won-only median runs short; this one runs long to the
  extent today's open deals will be lost.
- **Time in stage:** every visit of a deal closed in the window or open now; a visit ends at the next
  stage entry or the close date; an open deal's current visit is censored. Columns `km_median_days`,
  `km_p75_days`, `km_n`, `km_censored` in `stage_conversion.csv`.
- **Aging is unchanged:** the 1.5x and 2x cutoffs still compare days in stage with the completed-visit
  median. Kaplan-Meier answers "how long do deals usually take, counting the ones still waiting"; the
  cutoff answers "is this deal slow compared with deals that moved on". When the two medians differ a
  lot, many deals are sitting in that stage now.

Censoring-aware timing follows retentioneering-tools' time-to-outcome recipe and its right-censoring
check (Apache-2.0).

## Coverage

```
open coverage        = open pipeline closing in the quarter / target   (summary key: total)
won + open coverage  = (won so far + open pipeline closing in the quarter) / target   (won_plus_open)
to-go coverage   = open pipeline closing in the quarter / (target - won so far)
target coverage  = 1 / own conversion
own conversion   = value of the deals open at week 3 and due in the quarter that closed won in it
                   / value of all the deals open at week 3 and due in the quarter
gap              = target coverage x (target - won so far) - open pipeline
```

- Open coverage leaves out what has already closed won, so late in a quarter it looks thin even when
  the target is nearly met; won + open coverage shows the whole picture. The summary keeps the old
  key `total` for open coverage, so dashboards and other readers don't change.
- To-go coverage, and the advice to track its trend: Kellogg [practitioner].
- Own conversion follows the wiki's [pipeline coverage](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/pipeline-coverage.md):
  the share of pipeline open at a fixed point that closed won in the period. The fixed point is the first
  snapshot taken on days 14-20 of the quarter (`week3_days`); both sides use the snapshot's amounts, and the
  share is averaged over up to 4 quarters. This changed: the rate used to be all of the quarter's bookings /
  week-3 pipeline, so a deal created and won after week 3 raised it and lowered the coverage a team was told it
  needs. That figure is still given under its own name (`bookings_to_pipeline` and `all_bookings_coverage`).
- Each quarter in `coverage.week3` has `pipeline`, `won_from_pipeline` and `conversion`, and the other wins
  apart: `won_created_later` (created after the snapshot), `won_pulled_in` (open then, but due in a later
  quarter, or not in the snapshot) and `won_before_snapshot`. `won` is still all bookings of the quarter.
- A conversion of 0% is a result, not a missing one: no multiple covers the target, and `target_coverage_why_not` says so.
- With no snapshot at today's point in past quarters, the forecast's historical conversion uses this week-3
  share. After week 3 it is labelled as running high, because the deals that close early are still in it.
- Week 3 and the example of 34% conversion, about 2.9x, are Kellogg's
  [practitioner]; the exact day window is a [pack default].
- Without snapshots, the fallback is 1 / the used win rate by value: Salesforce and Outreach
  [vendor]. The recommendation says "1 / win rate" was used and that it ignores how far deals
  have progressed.
- The gap is shown for the next quarter and for the current quarter only until day 20, because
  target coverage is a start-of-quarter measure [pack default]; once the target is met it reads
  "none: target met". The next-quarter need is a target
  for week 3 of that quarter (a "this quarter" item, not "this week"), compared with the average
  pipeline created per quarter over the history window.
- 3x appears as a reference only [vendor rule of thumb]. Tunguz argues for at least 5x
  [practitioner]. Neither enters the arithmetic.

### Stated coverage rule (optional)

`--coverage-target 3`, or `coverage_target` and `coverage_target_by_segment` in the config, records the
multiple the company holds pipeline to. None of these keys is in the defaults, so without them the
summary has no `coverage_rule` key and the report no section.

- Rows: the team (`all`, when `coverage_target` is set) and each segment in the data that a rule
  applies to: its own `coverage_target_by_segment` value, else `coverage_target`. Holding every segment
  to one multiple is the wiki failure mode fixed-coverage-rule.
- Implied multiple: the team uses target coverage above. A segment uses 1 / its own week-3 conversion
  (the same snapshot per quarter and the same rule, deals of that segment only) and, without snapshots,
  1 / its used win rate by value, labelled indicative: the wiki's pipeline-coverage page lists 1 / win
  rate as a pitfall because it leaves out slipped deals. Kellogg [practitioner] via the wiki.
- Under `segment_min_n` closed deals (10) a segment is "not assessed". `assessed` is null when no row
  could be judged, so an audit reading it can tell "checked, in line" from "not checked".
- Flag: stated / implied - 1 beyond ±25% (`coverage_rule_tolerance` [pack default]). `differs` lists
  those rows; above the implied multiple the plan is padded (or the pipeline needs cleaning), below
  it the plan is short (wiki failure-modes/fixed-coverage-rule.md).
- Config segments not found in the data are listed in `segments_not_found`.

## By source and by segment

Needs a `source` column (and a `segment` column for the segment rows); without it, "not assessed".

| Check | Default | Source |
|---|---|---|
| Win rate by source | the used win rate (by count and value) per source over the history window, with n; under 10 closed deals (`source_min_n`) shown as "too few" | [pack default] |
| Open pipeline and coverage by source and by segment | per quarter: open pipeline, share, and coverage = that group's open pipeline / the quarter's target, so the rows sum to open coverage | [pack default] |
| One source carries the pipeline | one source above 60% of all open pipeline, every close date (`source_concentration`; JSON `by_source.concentrated`) adds a "this quarter" recommendation. The report line names that scope and the largest source; each quarter shown whose open pipeline has one source above 60% gets its own line (JSON `by_source.concentrated_quarters`), with no recommendation | [pack default] |

Sources differ in deal size, segment and cycle, so the report presents a gap in win rate as a
question, not a ranking. No external coverage-by-source or funnel benchmark is used.

## Velocity and net new pipeline

```
velocity ($/day) = qualified open deals x average won deal x win rate / median won cycle days
net new          = pipeline created in the quarter - pipeline lost in the quarter
```

Wiki [sales velocity](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/sales-velocity.md):
- **Qualified open deals**: open deals at or past the qualification stage. That stage is `qualified_stage` when set,
  else `acceptance_stage`, else the one stage in the order whose name reads "qualified" (not "unqualified",
  "disqualified" or "prequalified"). The cut needs a known stage order (given, inferred from stage history, or
  numeric prefixes): the file order of open stages could put Negotiation before Qualified. With none of these,
  every open deal counts, and the report, `velocity_basis` and the not-assessed list say so [pack default]. `open_deals` keeps the count of every open deal;
  `qualified_open_deals` is the one the formula uses. Open deals whose stage is not in the order are not counted
  as qualified (`velocity_basis.open_stage_not_in_order`).
- **Per deal type**: with a type column holding more than one kind (new business, expansion, renewal, other, read
  from the type's words as in By deal type), each kind gets its own row (`deal_type`) with its own win rate,
  average won deal and cycle; renewals win more often and close faster, so one blended win rate overstates new
  business. These rows are in `velocity_by_type`; `velocity` keeps one row per segment as before, marked `blended`
  when the data has more than one kind.

**Sales cycle** (wiki [sales cycle length](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/sales-cycle-length.md)):
median days from acceptance to close, for won deals and separately for lost ones. With `acceptance_stage`
set and stage history given, the clock starts when a deal first entered that stage or a later one; a deal
with no such entry is left out and counted (`won_without_start`), never started at its created date.
Without the stage or the history the created date starts it, and that includes time before qualification.
Velocity and `median_won_cycle_days` use this cycle. `sales_cycle` in the summary also keeps the median
from the created date. Time to win (below) always runs from the created date.
When most won deals reached the acceptance stage on the day they closed, the median is 0: acceptance was logged at close. The
report says so (`sales_cycle.won_same_day`), and velocity is not assessed rather than infinite.

Velocity formula: Salesforce; split it by segment over at least a quarter: HubSpot [vendor].
Segments and deal types with under 10 closed deals are not scored [pack default]. Net new pipeline as a leading
indicator: a16z [practitioner]. Wins are conversion, not removal, so they aren't subtracted.

## Aging and slippage

| Check | Default | Source |
|---|---|---|
| Aged (warn) | days in stage at 1.5x the stage (and segment) median | [pack default]. No published standard or named practitioner found; a vendor blog describes the same practice (`sources.md`) |
| Aged (flag) | 2x the median | [pack default], as above. The data-audit skill uses the same label |
| Aging without stage history | deal age since created vs the median won cycle, labelled approximate | [pack default] |
| Pushed | close date moved 30+ days, or into a later month or quarter | Gong, 13,439 opportunities [vendor], read as the RevOps wiki reads it ([close-date push rate](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/close-date-push-rate.md)): win rates fall once dates move 30 days or more, and further into the next month or quarter |
| Repeatedly pushed | 3+ pushes | Ebsta and Pavilion 2024: close date moved more than three times, win rates 77% lower [vendor] |
| Commit pushed | a commit deal with 2+ pushes (`commit_push_count`) or pushed out of the quarter | Revspire: no deal pushed more than twice without a manager review; lower the category until the buyer confirms [vendor] |
| Stale | any open deal with no activity in 30 days (`stale_activity_days`); commit keeps its own 14-day check | [operator] 14-30 days, via the wiki's [stale pipeline](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-pipeline.md); coverage is also given without stale deals (`open_pipeline_not_stale`, `total_not_stale`) |
| Historical check | win rate of pushed vs other closed deals, each with 10+ deals; two-proportion z-test, a difference only at p < 0.05 (`alpha`), else "no clear difference"; n and p shown | [research] standard test; threshold [pack default] |

**Close-date push rate** (wiki [close-date push rate](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/close-date-push-rate.md)), `close_date_push_rate.csv`
and `slippage.push_rate`: open deals whose close date is now in a later month or quarter than the first one
set / all open deals; open deals past their close date / all open deals; and pushes per deal. Overall, by rep
and by stage. It is narrower than "pushed" above: a move inside the same month doesn't count, and a date brought forward doesn't either.
The first date is `original_close_date`, else the earliest in the close-date history, else a snapshot taken within 31
days of the created date [pack default]: a later snapshot shows the date on that day, not the first one set. A move to a
later period that the snapshots do show counts anyway. A deal with no first date stays in the denominator and is counted in `first_date_unknown`, so the rate is then a floor. No
source gives a healthy rate.

**Pushes without a reason:** with a reason column in the close-date history (`reason`,
`push_reason` or `comment`), each change that moves a close date later than the one before it
counts as a push; the report gives the share with a blank reason. Above 50%
(`push_reason_missing_flag`) it adds a recommendation to make a reason required [pack default].
No reason column, or no close-date history, gives "not assessed".

Slippage basis, best first: snapshots or close-date history (dated pushes; a deal's
`original_close_date`, when present, starts its timeline); `push_count` and `original_close_date`
on the deal (approximate: pushes aren't dated); otherwise "not assessed".

## Waterfall

Needs two snapshots inside the current quarter. For deals closing in the quarter:

```
start + new + pulled in + increased - decreased - won - lost - pushed out = end
```

Deals created and closed in the period count in New and in Won or Lost, so they are neither
double-counted nor missed. Categories follow Salesforce Pipeline Inspection [vendor]; the
same-period rule follows Fullcast's documentation [vendor].

## Forecast

| Method | Formula | Source |
|---|---|---|
| Rep roll-up: commit | won so far + open Commit | Salesforce categories [company docs] |
| Rep roll-up: best case | won so far + Commit + Best case (cumulative) | Salesforce [company docs] |
| Rep call | sum of each rep's latest call for the period, if supplied | the user's own calls [company] |
| Stage-weighted | won so far + each open deal x its stage's win probability | Kellogg's triangulation [practitioner] |
| Category-weighted | won so far + each open deal x its category's historical close rate | Kellogg [practitioner]; Point Nine's upside = in-play x historical close rate [practitioner] |
| Historical conversion | won so far + open pipeline x own conversion | Kellogg [practitioner] |

- **Own conversion for the forecast:** with snapshots, the share of in-quarter open pipeline at
  the same day of past quarters (within 7 days [pack default]) that then closed won that quarter.
  Without, the week-3 rate or the used win rate by value. Both are labelled as running high or
  as a win-rate fallback, and a method the report labels biased is left out of the point estimate
  (it stays in the table). The week-3 rate runs high here: it counts bookings from deals created
  after week 3.
- **Deals without a rate:** an open deal whose stage or category has no closed history counts as
  0 in that method, and the basis line says how many deals and dollars that affects.
- **Each row** shows how many open deals it covers; the point line names the closed deals and
  quarters the rates come from.
- **Range:** low = commit roll-up, high = best-case roll-up.
- **Point estimate:** the median of the unbiased model methods (stage, category, conversion). The
  report shows how many there were and their spread. When the point falls below the commit
  roll-up or above the best-case roll-up, the report says so plainly: that gap is the forecast
  conversation, deal by deal.
- **Stage probability wording:** the basis line names its source: the stage's historical win
  probability from stage history, or the median CRM probability column value (not calibrated).
- **Gap drivers:** open Commit deals ranked by amount x (1 - stage win probability).
- **Call below closed won:** a call can't be lower than bookings already in. When the summed rep call
  for the current quarter is below won to date, `forecast.current.call_below_won` is true, with
  `call_below_won_detail` = {call, won_to_date, short_by}, and the report warns that the call is
  stale or wrong (not merely below the model). Each rep whose latest call is below their own won this
  quarter is listed in `reps_call_below_won` (owner, call, won, short_by) and in the report. Without a
  call, `call_below_won` is null; the next quarter has no call, so it is null there [pack default].
- **Simulated range (fifth method):** 10,000 runs (`simulation_runs`) of a seeded Python `random`
  generator (`simulation_seed` 7), both [pack default]. In each run every open deal closing in the
  period wins with its stage's historical win probability (from stage history), else its category's
  historical close rate; a deal with no rate never wins and the basis says how many. Deals are taken
  in ID order, so row order never changes the result. P10, P50 and P90 by nearest rank; the
  `forecast.csv` row "simulated (P50)" carries P50 in `amount` and the others in `p10` and `p90`. The
  mean equals the stage- (or category-) weighted number; what the simulation adds is the spread. It is
  not in the point estimate, ignores slippage (a deal wins in the period or not at all) and treats
  deals as independent, so the spread is narrower than reality. **Not back-tested:** the skill has no
  back-test of past quarters yet, and the report says so. Monte Carlo idea from agency-agents'
  sales-pipeline-analyst and retentioneering-tools' what-if recipe (validate against observed outcomes
  before trusting).
- **P10 above best case:** for every quarter where the simulated P10 is above the best-case roll-up,
  `simulation.p10_above_best_case` is true and the report warns in that quarter's section: either reps
  are leaving winnable deals out of best case, or the historical rates run high for these deals.
- Back-test on quarters not used to calibrate before trusting any method.

## Backtest

`scripts/backtest.py` replays the forecast on the last `--quarters` completed quarters (default 4), each at
quarter start + `--checkpoint-day` days (default 14, the week-3 point the coverage target uses). The quarter's
actual is the forecast's own "closed won to date" on the quarter's last day, so status words, duplicates and the
as-of rebuild are read exactly as in a normal run. Forecast calls dated after a checkpoint are set aside like
every other later row.

| Output | Meaning |
|---|---|
| `pct_error` | (forecast - actual) / actual; blank when the actual is 0 |
| mean absolute error | mean of \|pct_error\| over the quarters the method produced a number |
| bias | mean of pct_error: positive means it called high |
| closest in | quarters in which the method had the smallest \|pct_error\| (the point estimate is not counted, it is a median of the others) |
| in range | actual between the commit and best-case roll-ups |
| in band | actual between the simulated P10 and P90; reported with a 95% Wilson interval on the hit rate |

No method is called closest with fewer than 3 replayed quarters [pack default]. A lean of 15% or more on
average is listed [pack default]. The 80% expectation for the P10-P90 band is arithmetic, not a benchmark.

## Commit quality

Commit should close at 90% or better historically: Clari/Salesloft [vendor] and SaaStr
[practitioner]. With snapshots, the rate is measured from a fixed point: the deals in commit at the
week-3 snapshot (`week3_days`) of each past quarter with a close date in that quarter, and the share that
closed won by quarter end. A deal pushed past the quarter is a slip, like a lost one; the summary gives won,
lost, pushed and the rate by value [vendor: Salesloft's slip rate; practitioner: Kellogg's week-3 snapshot;
the pushed/lost split is pack reasoning, see the wiki's
[commit slip rate](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/commit-slip-rate.md)]. Best case and pipeline are measured the same way,
and these rates weight the category forecast and the simulation, but only for a category with `commit_min_n`
(20) or more deals at week 3; a thinner one keeps its closed-deal rate as the weight (`category_weight_basis`
in the summary, and the report says which) [pack default]. Without snapshots, the rate falls back
to closed deals by the category they still carry; that never sees a pushed deal, so it runs high, and the
report says so. The company rate needs 20+
closed commit deals before it flags deals or triggers a recommendation; below that it is shown as
indicative. Per-rep rates need 10+ closed commit deals [pack default]. The commit test in the recommendations is Salesloft's five questions
[vendor]: authority to buy, confirmed timeline, mutual action plan started, purchase process
understood, reason to buy now.

## Deal risk reasons

| Reason | Points | Source |
|---|---|---|
| Pushed out of the quarter | 3 | Gong [vendor] |
| Pushed 30+ days or into a later month | 2 | Gong [vendor], as the wiki reads it |
| Pushed 3+ times | 2 | Ebsta and Pavilion 2024 [vendor]; points [pack default] |
| Commit pushed twice or out of the quarter | 2 | Revspire [vendor]; points [pack default] |
| No activity in 30 days (not commit) | 1 | [operator]; points [pack default] |
| 2x stage median | 3 | [pack default] |
| 1.5x stage median | 1 | [pack default] |
| Close date passed | 2 | [pack default] |
| No next step or next step date | 2 | Point Nine: no next step means closed-lost [practitioner] |
| Next step date passed | 1 | [pack default] |
| Commit with no activity in 14 days | 3 | [pack default]; Gong's cross-check wants two-way activity on commit deals [vendor] |
| Commit where commit deals close under 90% (rep's rate with 10+ deals, else the company's with 20+) | 1 | Clari/Salesloft [vendor]; SaaStr [practitioner] |
| Commit at a stage that wins under 50% | 2 | [pack default] |
| Commit or best case with no decision-maker contact (needs a decision-maker column, where any value but blank/no/false/none/unknown counts, or a contact role or title column, where a role matching `decision_maker_words` counts) | 2 | MEDDPICC economic buyer [practitioner]; points [pack default] |
| Commit with no next meeting booked (needs a next meeting date column) | 2 | [pack default] |

Deals are ranked by amount x points; the points are a [pack default]. Each deal gets the review
question for its heaviest reason. Missing columns (activity date, next step) make that reason
"not assessed", never a flag.

## Accuracy and bias

```
accuracy = 1 - |actual - forecast| / actual
bias     = (forecast - actual) / actual
WAPE     = sum |actual - forecast| / sum actual
```

Per rep, over completed quarters only, using each rep's call standing on day 21 of the quarter
(`accuracy_snapshot_day`: the latest call dated on or before it). A rep with no call by then is scored
on their first later call (`late_first_calls`); a rep with only undated calls on the undated one
(`undated_calls`). The last call of a quarter, made when most deals have closed, flatters accuracy, so it
is kept only as `accuracy.latest_call` for comparison [practitioner: Kellogg and Lavner, Balderton
founder's guide, via the wiki's [forecast accuracy](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/forecast-accuracy.md)]. Undefined when
actual is zero (those calls are left out and counted). Needs an owner column on the deals. Method sources: Umbrex and a tracking-signal write-up [practitioner]. Goal: within
10% of actual; a Forrester Consulting survey cited by Clari/Salesloft found over half miss the
monthly forecast by more than 10% [vendor-cited]. A rep is flagged over-optimistic or
under-calling only with 3+ completed quarters (`bias_min_periods`), a mean bias beyond ±10%, and
either the same sign every quarter or a 95% t-interval for the mean that excludes zero [pack
default]. Otherwise the verdict is "no clear bias yet". Team bias is shown
too, with the warning that it can hide individual errors [practitioner].

**Tracking signal** per rep, over the same completed quarters [practitioner, the tracking-signal
write-up above]:

```
error = call - actual (positive = over-called)
TS    = sum of errors / mean absolute error
```

Flagged when |TS| > 4 (`tracking_signal_flag`) [pack default; the ±4 band is common in demand
planning, an idea from ECC's inventory-demand-planning skill]. |TS| can't exceed the number of
quarters, so a flag needs 5+. When it is flagged and the bias test above did not flag the rep, the
verdict says so, so the two never disagree: "within the bias limit; calls run persistently low
(tracking signal)" (or "high"). `tracking_direction` is "over", "under" or null. `over_optimistic` and
`under_calling` still come only from the bias test.

## Call trajectory

With dated forecast calls, for each rep and completed quarter: the first, middle and latest call,
each as (call - result) / result, and the swing = (largest call - smallest call) / result. A rep
with 3+ calls in a quarter (`call_swing_min_calls`) and a swing above 25% (`call_swing_flag`) is
flagged "late-moving forecast" [pack default]. Accuracy and bias use the week-3 call (above).
Every rep-quarter is in `call_trajectory.csv` (owner, period, calls, first, mid, latest, actual,
first_vs_actual, mid_vs_actual, latest_vs_actual, swing, late_moving) and in the summary's
`call_trajectory`. The report gives it its own section, "Forecast calls through the quarter", leaves
out rep-quarters where every call and the result are 0 (and counts them), and shows at most 40 rows.

## Forecast-call discipline

Only with `--call-calendar`, `--field-history` or `--actions-log` (or `"forecast_discipline": true` in the
config); a run without them is unchanged. Writes a report section and `cutoff_compliance.csv`,
`category_conversion.csv`, `category_rule_breaks.csv` and `review_actions.csv`, and `forecast_discipline` in
the summary. No published benchmark exists for any of these measures, so none has a pass mark; read the trend
and the spread between reps.

- **CRM update cutoff compliance** (wiki [crm-update-cutoff-compliance](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/crm-update-cutoff-compliance.md);
  its formula is the wiki's working definition, part (a) only): at each call's cutoff, the share of Commit and
  Best case deals open at the cutoff whose close date, amount, stage, forecast category or next step changed, or
  which were marked reviewed, after the previous cutoff and on or before this one. Scope comes from the latest
  snapshot within a week before the cutoff, else from each deal's current category (approximate). Deals created
  since the previous cutoff are left out of the share, as the wiki leaves them out of part (a). The first call's
  previous cutoff is a week earlier (the weekly cadence). The cutoff is the calendar's `cutoff`, else
  `cutoff_days_before_call` (1) day before the call [pack default: the sources say only "before the call"].
  Changes after the cutoff and on or before the call day are counted as "changed after the cutoff", whether or
  not the deal was also updated before it (`changed_only_after_cutoff` counts those that were not): the number
  moved under the call (wiki [forecast call on stale data](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/forecast-call-on-stale-data.md)); they
  count for the following week. Field history is read for those fields only, because automations also touch a
  record (the wiki's pitfall); rows for other fields are counted and left out. With only a last-modified column,
  just the latest call is assessed (the column holds one date per deal), deals modified after its cutoff are
  "can't tell", and the report says the figure runs high. Reported per call, the latest, the mean of the last
  four calls, and per rep over all assessed calls.
- **Category conversion by quarter** (wiki [forecast category conversion](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/forecast-category-conversion.md)):
  per completed quarter, Commit and Best case deals at the week-3 snapshot with a close date in the quarter, and
  the share of their snapshot value that closed won by quarter end; the count rate beside it, since one large
  deal can swing a category. A quarter where Commit converts no better than Best case is listed: the categories
  should stay in order [practitioner: Kellogg]. Needs snapshots.
- **Commit rules** (wiki [forecast without category rules](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/forecast-without-category-rules.md)):
  open Commit deals with no next step, and open Commit deals whose close date is before the as-of date. The
  next-step rule needs a next step column; without it, only the close-date rule runs. Best case deals and closed
  deals are not checked. Per call, the compliance table also counts Commit deals whose close date had passed
  at the call (from the snapshot).
- **Actions from forecast calls** (wiki [reviews without actions](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/reviews-without-actions.md)):
  each action (call date, action, owner, due, done) is open, overdue, done or done late as of the as-of date.
  `done` is a date, or yes/true/done when the date isn't known (then it counts as done in time). An action
  still open at the next call (the calendar's, else the next call date in the log) is carried forward; the
  report lists carried-forward actions with no owner or past their due date. Actions from the latest call have
  no later call yet. "Done by the next call" is the wiki's suggested completion measure; no source measures it.

## Spreadsheet safety

Every CSV the skill writes neutralises text that a spreadsheet would run as a formula: a text cell
starting with `=`, `+`, `-`, `@`, a tab or a carriage return gets a leading `'`. Numbers are left as
numbers. This follows OWASP's CSV injection guidance [practitioner].

## Stage design notes

| Check | Default | Source |
|---|---|---|
| Too many stages | more than 8 (5-7 advised) | guide-level advice [practitioner] |
| Skipped stage | 50%+ of deals that passed it never entered it, with 10+ deals | [pack default] |
| Named for seller activity | names containing sent, scheduled, demo, call, meeting, email, presented, delivered, contacted | buyer-verified exits: Forrester [research firm], Winning by Design [practitioner], practitioner guides |
| Moves back a stage | counted | [pack default] |
| Win probability falls as stages advance | a stage whose win probability (from history, or the median CRM probability) is below an earlier stage's; marked in `stage_conversion.csv` (`below_earlier_stage`) and the report | [pack default]; a later stage should be at least as likely to close |

## Weekly review agenda

What changed in the last 7 days, swing deals (open deals worth 10%+ of what is still to sell
[pack default], else the three largest), call vs model, aged and pushed deals, next quarter's
pipeline, and "no next step, no deal". The rhythm follows Salesforce's week-over-week forecast
review and Gong's Monday review that focuses on deals with warnings and the gap between roll-up
and call [company]; the next-step rule is Point Nine's [practitioner].

## Recommendations

At most 3 "this week" (the pack's rule). Triggers: a next-quarter gap (a week-3 target,
"this quarter"); commit close rate under
the goal (with 20+ commit deals); open deals with no next step; open deals with a past close date;
an over-optimistic rep; a skipped stage; seller-activity stage names; 5+ aged (2x) or pushed deals
(`scrub_trigger` [pack default]); stage probabilities calibrated from history; no snapshots.
Report and recommendation text quote the configured thresholds, not these defaults. Kellogg's scrub rhythm (weeks 2, 5 and 8)
[practitioner] is the suggested fix for aged and pushed deals.
