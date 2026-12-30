# Dashboards guide: the spec

The full spec reference moved from SKILL.md: top-level keys, windows, board metrics, rates and alerts, widget fields, sections and the story budget, validation and named metrics. Paths in backticks are relative to the skill folder.

## Spec

`templates/dashboard.json` is a complete example using the 16 standard chart types on simulated
data (6 in the story, the rest under More detail); `templates/revenue_overview.json` adds the KPI
row and the five revenue types. Top level: `title`, `subtitle` (the page's question), `as_of`,
`source`, `takeaways` (three), `filters`, `widgets`, `sections`, `notes`, and optionally `targets`
(named targets with their source), `fiscal_year_start_month`, `date_order` (`dmy` or `mdy` when a note says the day/month
order was assumed or can't be decided) and `alerts`.

Windows: NRR and GRR are trailing-12-month cohort figures unless you say otherwise. The `arr_bridge`
takes `window` (`trailing_12_months`, the default, or `period`, printed as "not annualised") and an
optional `retention` CSV (period, `nrr_pct`, `grr_pct`, `window`) with cohort figures, which then
replace the estimate from bridge totals so the page shows one NRR. With fewer than 12 months of
history it shows no trailing figure and no comparison, never the quarter's number in its place. A
`kpi` takes `window` and `definition` (both printed on the tile); a `window` column in an NRR/GRR
tile's data or in its target file is read too. A value and a target on different windows fail
validation; an NRR/GRR tile with no window gets a visible warning. Usage-based and hybrid pricing:
if usage is annualised into ARR, say over how many days in the `definition` (public companies use
30 to 90 days, and shorter windows swing more).

Board metrics: a `board_metrics` widget (`data`: the bridge CSV; `finance`: period, `sm_expense`,
`net_burn`, `gross_margin_pct`, `revenue`, `free_cash_flow`, any of which may be missing) is drawn
as a table of net new ARR, SaaS quick ratio, magic number, CAC payback, burn multiple and Rule of
40 for the last period (or `selected`). When the finance file also has `cash`, `headcount`,
`customers_start` and `customers_churned`, `ltv` or `cac`, the table adds runway (cash ÷
monthly net burn), ARR per employee, logo churn rate, LTV and
LTV:CAC; a missing input says "not assessed", and LTV and LTV:CAC need a `churn_basis` column or stay "not
assessed". Nothing is estimated. Without those columns the table is unchanged. Each row states the formula variant and window it uses:
magic number is the ARR version with S&M lagged one period; "CAC payback (net new ARR)" is prior-period
S&M ÷ (net new ARR × gross margin) × 12, named for its revenue term because `revops-marketing-performance`'s
CAC payback is on new-customer ARR (the wiki's cac-payback-period page lists both); burn multiple is "not defined" when net new ARR is zero or negative;
Rule of 40 is ARR growth plus free-cash-flow margin over the same trailing 12 months. A metric
whose inputs are missing says which. Gross margin may be given as 74, "74%" or 0.74 (`gross_margin`,
`gross_margin_pct` or `gm_pct`): a value at or below 1 is read as a fraction, and the row says so.
Every row reads the same coverage of the period. A period counts as still running only when the
finance file's `through_date` (or `data_through`) falls before the period's last day; then runway
divides the burn by the days covered and every row's window says "to <date> only". `as_of` alone
never shortens a period: when it falls inside one with no `through_date`, the rows say the period
was read as full; a `through_date` that isn't a date, or falls before the period, is said too.
A cohort `retention` file whose `grr_pct` never passes 1 gets a warning that it looks like
fractions (the `_pct` columns are percents, and other widgets read the same file).

Rates: give an hbar or column `low`, `high` and `n` columns and each bar gets its 95% interval
whisker, the tooltip reads "62% (95% CI 51–72%, n=48)" and under 30 it says "small sample". When
filters merge rows the rate is weighted by n, never averaged plainly. A single-series line with
`control: true` gets XmR limits; only points outside them, or 8 in a row on one side of the mean,
are called a change. `alerts` (`[{widget, column, op, value, selector}]`) are checked at build time
and shown in a banner: Triggered, OK or Unknown (Unknown is never a pass). Details:
`references/chart-types.md`.
Each widget: `type`, `id`, `title` (the finding, with its number), `subtitle` (measure and unit),
`so_what` (what to look at or do next), `data` (path relative to the spec), its field names,
`format` and an optional `position` `{col, row, sizeX, sizeY}` on a 12-column grid. Missing
positions take the Redash default size and the next free slot, left-most then top-most.

`sections` turns the page into a story: `[{id, title, claim, widgets: [ids], highlight, more}]`.
KPI tiles sit in their own row above; every other widget belongs to exactly one section. Each
claim is one sentence with a number, and its charts are the evidence in reading order. Budget
[pack default]: at most 5 tiles, 4 sections of up to 3 charts, 6 charts and 1 table in all, the
story ending on one action table; anything else goes in a `"more": true` section, drawn collapsed
as "More detail". Hover or focus on a bar lights the same entity in the section's other charts;
click or Enter narrows the section to it, with a "Showing: X ×" chip to clear it.

Validation is strict and collects every error at once: unknown keys, missing files or columns,
bad formats and impossible positions all come back as one JSON error, exit 1.

Name the metric: a widget may take `metric`, the wiki metric it shows (slug, ID, title or a synonym
such as `"NRR"`; the list is `references/metric_specs.json`, written by the wiki build). The widget is
then held to that metric's definition. A rate, average or multiple is refused when the chart would add
it: `agg: sum`, a stacked chart, or several rows per bar or tile, including rows that differ only by a
filter column, which the page adds when the filter is cleared. A balance (a level at a date, such as
RPO) is refused on a tile or bar whose data carries a date filter, since the range would add its
dates. The card names the definition, and stdout lists `metrics` (widget id to metric) so a change to
a definition shows which panels it touches. A widget without `metric` is checked as before. Data that
doesn't suit its chart (a line over categories, one point, one bar) gets a note, never a refusal.
