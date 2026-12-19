# Chart types

Every widget takes the common keys `type`, `title`, `subtitle`, `so_what`, `data`, `format`,
`note`, `id` and `position`. `title` is the finding with its number, `subtitle` the measure and
unit, `so_what` what to look at or do next. Required fields are in bold. Default size is Redash's for that visualization
type, in grid units (12 columns; one row is 50 px). `agg` is one of sum (default), mean, count,
min, max, first, last; it is applied the same way in Python and in the browser, so filtered
numbers stay right (means are re-divided, not averaged twice).

| Type | Fields | Options | Default size | Redash |
|---|---|---|---|---|
| `line` | **x**, **y** (or a list of y columns), series | agg, sort, x_label, y_label, control (true: XmR limits) | 6×8 | CHART line |
| `area` | **x**, **y**, series (stacks when present) | agg, sort, x_label, y_label | 6×8 | CHART area |
| `column` | **x**, **y**, series | agg, sort, limit, highlight [names], low, high, n (a rate's interval), x_label, y_label | 6×8 | CHART column |
| `stacked_column` | **x**, **y**, series | agg, sort, x_label, y_label | 6×8 | CHART column, stacking "stack" |
| `grouped_bar` | **x**, **y**, series | horizontal, band [lo, hi], agg, sort, x_label, y_label | 6×8 | CHART column (swapped axes if horizontal) |
| `hbar` | **x** (category), **y** | sort (desc), limit (20), diverging, diverging_labels [below, above], band [lo, hi], highlight [names], low, high, n | 6×8 | CHART column, swapped axes |
| `scatter` | **x**, **y**, series, label | x_format, x_label, y_label | 6×8 | CHART scatter |
| `histogram` | **value** | bins (2-100, default 20, snapped to round edges); markers: up to 4 `{value, label}` vertical lines, e.g. a tier cutoff | 6×8 | CHART column; bin in SQL |
| `waterfall` | **x** (step), **y** (signed amount) | totals [step names drawn as totals] | 6×8 | CHART column (approximation) |
| `funnel` | **step**, **value** | | 6×10 | FUNNEL |
| `cohort` | **cohort**, **period**, **value**, total | cohort_label, period_label | 6×8 | COHORT (diagonal, monthly) |
| `counter` | **value**, target | agg, delta_good (up/down), target_label, elapsed (0-1], period_label | 4×5 | COUNTER |
| `bullet` | **value**, **target**, category, band_low, band_high | agg, limit, delta_good, target_label, value_label (the value column's table header) | 6×5 | CHART column, two series (approximation) |
| `range` | **low**, **point**, **high**, category, target | limit, target_label, low_label, point_label, high_label (column names when low, point and high are different methods) | 6×5 | CHART column, three series (approximation) |
| `table` | columns (names or `{field, label, format}`) | sort, limit | 6×14 | TABLE |
| `text` | **text** (paragraphs, lists, **bold**, *italic*, `code`) | | 6×3 | text widget |
| `kpi` | **value** (a number, or a column of `data`) | target or target_range [lo, hi], target_label, target_source, where, agg, x + spark, elapsed, period, period_label, source, explains, delta_good, value_labels, detail, missing | 2×5 | HTML only (text widget) |
| `pacing` | **x** (date), **y** (amount) | period (column), current, tiers (CSV: period, tier, amount), target, x_label, y_label | 6×8 | HTML only (text widget) |
| `arr_bridge` | period, start, new, expansion, contraction, churn, end (column names default to these) | tolerance (default 1) | 6×8 | CHART column per period (approximation) |
| `journey` | milestones (CSV: account, milestone, date) or accounts (one row per account, milestone date columns) | account, time, channel, direction, subject, person, channels (lane order), default_account, deals (CSV: one row per deal) | 12×9 | HTML only (text widget) |
| `stage_durations` | milestones or accounts, as for journey | account, time | 6×6 | HTML only (text widget) |

## Notes by type

- **Time axes.** An x column that is 90%+ dates becomes a time axis; month-start dates are
  labelled `Jan 2026, Feb, ...`. Day-first or month-first is decided once for the whole column
  (`scripts/date_order.py`, the same rule in every skill): `date_order` at the top of the spec (`dmy`, `mdy`) always wins,
  else at least two thirds of the dates that are real one way only; impossible and ISO dates don't count. Under two thirds,
  or with no evidence, the column follows the order the dashboard's other data files agree on, else month first, and the
  widget's note says which and for how many dates. When nothing settles an undecided column and more than 5% of its rows
  have a date with two readings, the axis shows the labels as written (the revenue types stop with an error that names
  `date_order`). The same when a `date_order` that was set makes more than 5% of a column's dates impossible; the note
  gives the number. It takes one value for all columns.
- **hbar diverging.** Bars grow left or right from zero in the two diverging colours; `band`
  shades an acceptable range (for example ±10% forecast bias). Labels sit on the side away
  from the bar. `diverging_labels` names the two sides in the legend (default "Below zero",
  "Above zero"). A grouped_bar takes the same `band`.
- **highlight** (hbar, column). Named bars keep the accent and are the only ones with value
  labels; the rest go grey (on a diverging hbar they fade instead). Use it to point at the one or
  two bars the title names. A section's `highlight` reaches every hbar and column in it that has
  none of its own.
- **Rates with n and an interval** (hbar, column without series). `low` and `high` name the 95%
  interval columns, in the same unit as `y` (store 51.0 for 51% with a `%` format); `n` names the
  sample size column. Each bar gets a whisker from low to high; the tooltip and the table read
  "62% (95% CI 51–72%, n=48)", and the table adds "95% interval", "Sample size (n)" and "Sample"
  columns. Under 30 [pack default] the bar is drawn lighter and labelled "small sample". With `n`
  the rate is weighted by n whenever rows merge (a filter or several rows per bar): the bar is
  sum(rate × n) / sum(n) and its interval is the Wilson interval of that pooled rate over the summed
  n. `agg` must then be `mean` or left out. Without `n`, a bar built from several rows has no
  interval (it can't be pooled honestly). Validated like other fields: both low and high, real
  columns, no series.
- **control** (line, one series). `true` adds an XmR check: limits at mean ± 2.66 × the mean moving
  range, drawn as a faint band with the mean dashed. Points outside the limits, and runs of 8 or
  more in a row on one side of the mean, are circled. The caption says "Change: ..." only for those,
  otherwise "Within normal variation"; under 8 points it draws no limits and says so. The limits
  are recomputed after each filter; the build note gives the unfiltered verdict.
- **waterfall.** Rows in file order. Steps in `totals` are drawn from zero in grey; the rest
  float from the running total in the two diverging colours. The plot is at least 220 px tall;
  value labels that would collide are dropped (the tooltip keeps them). The table view adds the
  running total.
- **funnel.** Steps in file order, drawn with the ordinal ramp, labelled with value, % of first
  and % of previous.
- **cohort.** Values divided by `total` when given (retention), otherwise shown as is. Colour
  spans the observed range and the legend names both ends.
- **counter.** Big number, signed difference to target with a triangle and the words "right side"
  or "wrong side" (so it never relies on red and green alone), and a target-tick track. With
  `elapsed` below 1 the period is still running: the line stays neutral and reads "60% of quarter
  target · 66% of the quarter gone" (`period_label` names the period), and a dashed tick marks
  even pace (target × elapsed).
- **bullet / range.** One row per category. The target is the ink tick. Values sit to the right,
  or under the bar when the card is narrow.
- **table.** Numbers right-aligned in tabular figures; free-text columns wrap, others don't.
  Click a header to sort.

- **kpi.** One tile: the value, its target with the target's source tag, the gap as an amount
  and a percent (between two rates, in points: "-2.5 pts vs target"), a pace line when `elapsed`
  is set, a sparkline (`spark` with `x`) or a bullet, the period and the source. No icons, no
  gradients. No target gives "No target set"; `target_range` [lo, hi] reads "inside the range" or
  the distance to the nearer edge; `value_labels` ({"1": "Passed"}) shows words for codes; a blank
  value shows "Not assessed" and the `missing` text. `explains` is the `id` of the chart below
  or section that explains the number, linked as "See the chart behind this". Targets come from the tile, a
  column, `targets.<name>` in the spec's top-level `targets` block (`{"value": .., "source": ..}`),
  or `{data, where, column, source_column}` for a targets file.
- **pacing.** Cumulative actual for the current period (the one holding `as_of`, or `current`),
  the expected pace, a dotted projection from today and labelled horizontal lines for each tier
  and the target. Tier names in the file: commit (also "commit roll up", "range low commit"),
  base (also "point estimate", "most likely"), best case (also "range high best case"), target
  (also "quota"). Periods are quarters (`2026-Q4`, or `FY2027-Q1` when the year starts in another month, fiscal via `fiscal_year_start_month` at the
  top level) or months (`2026-11`). The tooltip shows day N of M, actual, expected by now and
  % of pace. Method in `method.md`.
- **arr_bridge.** Fixed order: starting ARR, new, expansion, contraction, churn, ending ARR.
  Contraction and churn may be given positive or negative. Movements use the diverging pair,
  totals stay neutral grey. A period selector in the card picks the period; the so-what line
  updates with that period's NRR and GRR and their window (`window`: `trailing_12_months`, the
  default, or `period`; `retention`: a cohort CSV whose figures replace the bridge estimate). A
  period whose start plus movements misses its end by more than `tolerance` shows a "doesn't
  reconcile by $X" warning above the chart.
- **board_metrics.** `data` is the bridge CSV, `finance` an optional CSV (period, sm_expense,
  net_burn, gross_margin_pct, revenue, free_cash_flow, and optionally through_date: the last day
  the row's figures cover). Drawn as a table: metric, value, formula variant, window, inputs. HTML
  only in the Redash export.
- **journey.** One account at a time (selector in the card; default: the account with the most
  milestones). Channels are lanes, time runs left to right; dots take the channel colour,
  filled for inbound and hollow for outbound; a touch with no direction (a deal update, a week of
  product usage) is a square. Milestones are vertical lines labelled at the top: first touch, first
  reply, MQL, deal created, closed won or lost, and every expansion and renewal (closed lost dashed,
  expansions dotted, renewals lighter). A first reply not in the milestones file is derived: the
  first inbound touch after an outbound first touch. Stages are shaded: pre-MQL (or "before the deal"
  with no MQL), MQL to deal, open deal, customer. Zoom with the + and − buttons, ctrl or ⌘ + scroll or
  a pinch, and drag to pan; Reset shows the whole timeline. Hovering a dot shows its date, channel,
  direction, subject, person, deal, stage and the days since the last milestone; hovering a
  milestone line shows the days since the previous one and the touchpoints in between. When the
  milestones file has an `opportunity_id` column and a milestone's deal differs from the deal of the
  last earlier milestone that has one (an account's first deal lost, a later one won; a milestone
  with no deal in between doesn't hide it), that gap is not one deal's cycle: the hover names both
  deals and adds a "this deal" line with the milestone's own deal gap: its created-to-close
  days from the `deals` file (`opportunity_id`, `created`, `days_created_to_close`) for a close,
  expansion or renewal, else the days since an earlier milestone of the same deal, else the days
  since that deal opened. The card's summary line names the two deals of any such gap too ("40 from
  deal to close (N1 to N2)"). Milestones
  dated after `as_of` are left off with a note. Column names from common CRM exports are recognised:
  HubSpot lifecycle dates (`hs_lifecyclestage_marketingqualifiedlead_date`,
  `hs_lifecyclestage_customer_date`), Salesforce `CreatedDate`, `CloseDate` and `IsWon`; the
  earliest touch stands in for a missing first-touch date. revops-stage-conversion'
  `timeline_touchpoints.csv`, `timeline_milestones.csv` and `timeline_deals.csv` (as `deals`) read
  as they are; the deal-journeys preset wires all three.
- **stage_durations.** Median days from first touch to MQL, MQL to deal created and deal created
  to close, across the accounts that reached both milestones (each count is in the note). Drawn
  as a ranked hbar.

## Sections: the page as a story

`sections` is a list of `{id, title, claim, widgets, highlight, more}`. Each section is one
argument: a heading, a one-sentence `claim` with a number, then its charts as the evidence, in
reading order. KPI tiles sit in their own row above the sections (`explains` may name a section
id); every other widget belongs to exactly one section. Order: where are we, why, what's at risk,
what to do, ending on one action table. Caps [pack default]: 4 sections of up to 3 charts, 5
tiles, 6 charts and 1 table outside More detail. A `"more": true` section is drawn last, inside a
collapsed "More detail" (opened for print); it holds the views for checking the numbers and the
"Not assessed" panel.

Inside a section the charts share period, filters and units, and the same entity keeps its colour.
Hover or focus on a bar or point lights the same entity in the section's other charts and dims the
rest; click or Enter narrows the whole section to it, with a "Showing: X ×" chip to clear it. A
chart whose rows don't name that entity draws whole and says "Not narrowed". The Redash export
keeps the order: each block is laid out below the one before.

Story order per preset (a section with no data drops out; its claim never invents a number):

| Preset | Where we are | Why | What's at risk | What to do | More detail |
|---|---|---|---|---|---|
| pipeline | bookings pacing, forecast range (with the simulated P10-P90 rows) | pipeline movement, coverage | stuck deals, rep forecast bias (offending reps highlighted) | the 10 riskiest deals | stage funnel, pipeline by source, where we lose, time to win, win rate by source (with intervals), win rates table, not assessed |
| deal desk | discount bands, discount by segment | discount by rep, leakage waterfall | approval gaps, billing exceptions (double billing on its own bar) | the 10 largest under-approved deals | all billing exceptions, price realization by quarter, realization by segment and rep |
| territories | each rep against peer mean (top 12, outside the band highlighted; likely house owners the run left out of balancing are not drawn) | what the moves fix: before and after, spread by group | | the moves to approve | scorecard, segment options (with win rate and churn per group, n and interval), win rate on the primary cut |
| ICP | prospects by tier, fit scores | strongest attributes (IV), retention by tier (with intervals) | enrichment gaps | the top 10 Tier 1 prospects | back-test, existing customers (expansion), expected-value order, lost reasons that set a segment apart, not assessed |
| data audit | score by dimension and top issues, one section | | fix plan, duplicate groups | the first 10 fixes | merges, every issue (with fingerprint), reviewed earlier, not assessed |
| call notes | changes by status, updates by field | | objections, call outcomes | the recommendations to check | held-back reasons, lines that read like instructions, not assessed |
| renewals | value by renewal window, notice deadlines by month | NRR and GRR by quarter | at-risk accounts by value, planned uplift against cap and escalator | contracts by notice deadline | at-risk and watch list, renewal prices to fix, usage commitments off pace, not assessed |
| `templates/dashboard.json` | bookings by segment, ARR bridge | coverage, forecast range | discount by segment, discount spread | the 10 deepest open discounts | pipeline by source and the other 7 chart types |
| `templates/revenue_overview.json` | ARR bridge, bookings pacing | retention, logo churn | coverage, one account's journey | accounts that cut or left | stage durations |

## Empty, partial and error states

- No rows in the file: "No rows in this widget's data file".
- No rows after filtering: says so, with Clear filters.
- A filter that doesn't apply (column missing): the widget draws unfiltered and says which filter
  it ignored.
- A drawing error: the card shows the message and falls back to the table.
- A missing input in a `--from-skill` preset: a "Not assessed" panel lists it; nothing is drawn
  from guesses.

## Alerts

Top-level `alerts`: `[{widget, column, op, value, selector, name}]`. `widget` is a widget id;
`column` a column of that widget's data file; `op` one of `>`, `<`, `>=`, `<=`, `==`, `!=`;
`selector` `first` (default), `min` or `max`; `name` optional. Each is evaluated at build time on
the data file's rows, as Redash evaluates an alert on its query result, and shown in a banner under
the header: Triggered, OK or Unknown, linked to the widget. Unknown is never a pass: it covers no
rows, a blank first cell, a value that isn't a number with an ordering op, an unreadable cell under
min or max, and a threshold that isn't a number. `==` and `!=` compare text when the value isn't a
number. Stdout gives the counts. With `--redash`, each alert is written to `redash_export/alerts/`
and created by `push_to_redash.py` with POST /api/alerts after its query.
