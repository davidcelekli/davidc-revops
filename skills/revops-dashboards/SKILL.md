---
name: revops-dashboards
description: "Builds offline revenue dashboards from CSV/XLSX or the other revops skills' output: one self-contained, accessible d3 HTML page with filters, tables and validated palettes, plus an optional BI export. Use for pipeline, deal desk or board-pack dashboards."
---

# RevOps dashboards

Turn a company's own revenue data into a dashboard a CRO or CFO can read in five minutes: each
chart leads with its finding, every number has a table behind it, and the page works offline as
one HTML file. Optionally write a Redash export (queries, visualizations, layout and a push
script) so the same dashboard can live in the company's BI tool.

The skill reads files and writes files. It never calls the network; the push script it writes
is run by the user, with their own key, and does a dry run unless told `--execute`.

## Look it up in the wiki first

Do this before you analyse data, build your own method, define a metric, explain a problem or recommend a fix,
whether you run this skill's script or do the work yourself. From this skill's folder:

```bash
python3 scripts/wiki.py ask "<the question as the user put it>" --also "<rewrite>" --also "<rewrite>"
```

Give two or three rewrites that name what the question is about in the wiki's terms: the metric, the process or
area, the failure mode or the template. A question rarely uses the words of the page that answers it, and the
rewrites are what find that page. It searches the RevOps wiki on this computer (nothing is sent anywhere) and prints
what the best pages say: definition, formula, benchmarks, checks and fixes, and the section that best matches the
question, with sources, then further pages (each with its best-matching section) and the metrics that signal the top
failure mode and prove its fix. Then `python3 scripts/wiki.py read <page> --section <section>` prints that section of
any other page it lists that fits better, and `read <page>` the whole page. Do this for each separate question, and again for the main findings after
a run. Use the wiki's definitions and formulas, cite the pages you used, and put the company's own data ahead of
a general benchmark. If the wiki has nothing on it, say so.

## Evidence check

Start with the client's records and applicable RevOps references. Identify which missing fact could
change the recommendation. Use web research only for a material coverage gap, information that
must be current, or independent verification of a material claim a public source can adjudicate.
Use the client records to reconcile internal disagreements. Search with non-identifying terms,
cite the primary source when available, and separate public findings from client evidence.

## When to use / when not

Use it to:

- chart the output folder of `revops-pipeline-health-forecast`, `revops-deal-desk`, `revops-territories`,
  `revops-icp-scoring`, `revops-crm-data-audit`, `revops-call-notes-to-crm`, `revops-stage-conversion`,
  `revops-lead-lifecycle`, `revops-marketing-performance`, `revops-win-loss`, `revops-quota-capacity`,
  `revops-billing-collections`, `revops-renewals`, `revops-onboarding-support` or
  `revops-complete-audit` (`--from-skill`, no spec needed);
- build a dashboard from any CSV/XLSX exports with a short JSON spec, including a revenue page:
  ARR bridge, NRR and GRR (trailing 12 months by default, with the window printed), board
  efficiency metrics, bookings pacing against commit, base, best case and target, and one
  account's customer journey (`templates/revenue_overview.json`);
- move a dashboard into Redash without redrawing the layout.

Don't use it for live dashboards on a warehouse (build them in the BI tool, using the export as a
starting point), for one-off charts in a document (the `dataviz` skill), or for the analysis
itself (the five sibling skills do that; this one draws it).

## What to ask for

1. The data: a skill output folder, or the CSV/XLSX files plus what each column means.
2. Who reads it and what decision it serves. That sets the three takeaways and each chart's
   so-what line.
3. The as-of date and the source to print in the header.
4. Filters that matter (one dimension and one date column is usually enough).
5. Brand colours, if any: they go in a theme file and must pass `scripts/palette_check.py`.
6. Whether a Redash export is wanted, and the data source it will run on.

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

## Pick the chart by the question

| Question | Type | Fields |
|---|---|---|
| How is it moving over time? | `line`, `area` | x (date), y, series |
| How big is each part, period by period? | `column`, `stacked_column` | x, y, series |
| Which is largest? | `hbar` (ranked; `diverging` + `band` for ± gaps) | x, y |
| Compare a few groups across categories | `grouped_bar` | x, y, series |
| Do two measures move together? | `scatter` | x, y, series, label |
| How are values spread? | `histogram` | value, bins, markers (cutoff lines) |
| What added and what took away? | `waterfall` | x, y, totals |
| Where do deals drop out? | `funnel` | step, value |
| Does retention hold by start month? | `cohort` | cohort, period, value, total |
| One number against a target | `counter`, `bullet` | value, target |
| The headline numbers, each against its target | `kpi` (up to 5 tiles in the top row) | value, target, explains |
| Will we hit the number this quarter? | `pacing` | x (date), y, tiers, target |
| Where did ARR come from and go? | `arr_bridge` | start, new, expansion, contraction, churn, end, window, retention |
| Is growth efficient? | `board_metrics` | bridge data, finance |
| How did one account become a customer? | `journey` | touchpoints file, milestones |
| Which stage of the cycle is slowest? | `stage_durations` | touchpoints file, milestones |
| A forecast with low and high | `range` | low, point, high, target |
| The rows themselves | `table` | columns |
| Context in words | `text` | text |

Rules behind the table, the palette and the format strings: `references/method.md` and
`references/chart-types.md`.

## Run it

```bash
python3 scripts/build_dashboard.py --spec dashboard.json --out out/dash [--redash] [--theme theme.json]
python3 scripts/build_dashboard.py --from-skill path/to/skill-output --out out/dash [--redash] [--source-data path/to/skill-input]
python3 scripts/palette_check.py --theme theme.json --json     # check a brand palette first
```

Output: `out/dash/dashboard.html`, one file of about 0.4-0.5 MB with d3 inlined. With
`--from-skill`, also `out/dash/dashboard.json` and `out/dash/data/`, an ordinary spec to edit and
rebuild with `--spec`. Stdout is one JSON line: file, size, widget count and per-widget notes
(rows capped, bars folded). Python 3.9+, standard library only (openpyxl only for XLSX).

Each preset opens with a row of up to 5 KPI tiles (value, target with its source tag, gap,
period, source, and a link to the section that explains it), reads in 2-4 sections (where we are,
why, what's at risk, what to do), uses the skill's own column names, writes three
takeaways computed from the files, and turns anything the folder lacks into a "Not assessed" tile
or panel instead of an empty chart. `--source-data` points at the skill's input folder for charts
its output lacks: the pipeline preset reads closed-won dates from `pipeline_opportunities.csv`
there to draw bookings pacing (only file names reach the page). If a table there is newer than the
skill's summary file, the header and stdout say "The figures are older than the files they were
read from: refresh them before using this page".

The presets also read the skills' newer outputs when present: the ICP back-test verdict as stated
(passed, inconclusive, not passed), expansion list, expected-value order and lost-reason gaps; the
pipeline's simulated P10-P90 (labelled not back-tested), losses by reason, Kaplan-Meier time to
win and win rates with intervals; deal desk price realization and possible double billing (a deal-desk
run in several currencies gets one tile figure and chart per currency, never a sum, and the page says
"Amounts in N currencies are not added");
territory win and churn rates per group with intervals; the audit's reviewed-earlier findings and
fingerprints. The call-notes preset shows field changes by status, objections, call outcomes,
held-back reasons and the recommendations to check. The deal-journeys preset leads with the
account timeline (a zoomable journey card over the 60 richest accounts), then milestones reached,
touchpoints by channel, conversion differences by deal type, win rate by engagement band and the
stalled open deals. Everything new sits under More detail.

The renewals preset answers which renewals need a decision now: value by renewal window, notice
deadlines by month, at-risk accounts by value, planned uplifts against the contract's cap and
escalator, quarterly NRR and GRR (single quarters, marked as such) and a table of contracts by
notice deadline. Money charts show the largest currency only and the page says so; counts cover
every contract. The deal-desk, pipeline and ICP presets add a small table under More detail for quote
turnaround, booking accuracy, non-standard share, quote integrity, close-date pushes, sales cycle and
blank ICP fields; only figures the run assessed get a row.

## Checks that verify the recommendation

Reconcile at least one filtered result and one rollup to definitions and source rows, including zero and unknown cases. Match the dashboard to the actual decision and confirm the review has an owner and a record of next actions.

## Check it before sending

Open the HTML and look, at 1440 px and at 390 px (one column below 800 px), in light and dark
(the Theme button cycles auto, light, dark):

- every chart has its finding, axis units, no clipped labels, and the Table button shows numbers;
- tab to a chart and use the arrow keys: the tooltip and the screen-reader line follow;
- set a filter: charts redraw, widgets without that column say so, Clear filters works;
- print preview: light colours, tables expanded, no controls;
- with JavaScript off the takeaways and the first 100 rows of each table are still there.

Each widget embeds at most 5,000 aggregated rows; dates are bucketed to months first and the note
says so. A 10,000-row CSV builds in about a second and stays under 1.5 MB.

## Redash route

`--redash` adds `redash_export/` beside the HTML: `dashboard.json` (widgets and grid positions),
`queries/` (one per data file: placeholder SQL plus the exact column list), `visualizations/`,
`README.md` and `push_to_redash.py`. The user replaces each query's SQL, then runs
`python3 push_to_redash.py --data-source-id N` (dry run) and adds `--execute` with `REDASH_URL`
and `REDASH_API_KEY` set. Spec alerts are exported to `alerts/` and created with POST
/api/alerts; each query carries typed parameters for the page's filters (an enum or a date range,
never free text). These payloads follow Redash's source and have not been tried on a live Redash.
Waterfall, bullet, range, histogram and the ARR bridge have no exact
Redash equivalent; the export says how each one is approximated. KPI tiles, pacing, journey and
stage durations are HTML only and export as text widgets that say so.

## Rules

- A chart's title is its finding, with a number; the subtitle names the measure and unit; the
  so-what says what to do or look at next. No sentence appears twice on the page.
- One idea per chart: the entity the title talks about in colour, the rest grey; about 12 bars at
  most; value labels only where they carry the story.
- One value axis per chart. Two measures with different units get two charts.
- At most 8 colours; the rest fold into a grey "Other" (summed, so only for amounts that add up).
- Colour follows the entity across every chart on the page.
- Brand colours go through `scripts/palette_check.py`; a failing theme is refused with the
  failing pair named.
- Label every default with its source tag, as in `references/method.md`.
- Every rate shown against a target or a benchmark says its window, and the two share it. A
  quarter's NRR is not read against an annual benchmark.

## Anti-patterns

- KPI cards with icons, gradients and sparklines that say nothing; a number without its target,
  or a target without its source.
- A straight-line pace when past quarters show the real shape; an ARR bridge that doesn't add up
  and doesn't say so.
- Dual axes, 3D, pies with more than a few slices, rainbow palettes.
- A takeaway that restates the chart title.
- Summing rates or scores into "Other".
- Shipping without opening the page at phone width.

## Grounded in

- [Net revenue retention](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/net-revenue-retention.md)
- [Gross revenue retention](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/gross-revenue-retention.md)
- [ARR bridge](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/arr-bridge.md)
- [Burn multiple](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/burn-multiple.md) (with magic number, CAC payback and Rule of 40, cited in `references/sources.md`)
- [Conflicting metric definitions](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/conflicting-metric-definitions.md)
- [Runway](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/runway.md) and [LTV to CAC ratio](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/ltv-to-cac-ratio.md) (board rows)
- [Reporting and dashboards](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/reporting-dashboards.md)

## Lenses

- **Usage-based or hybrid pricing:** if usage is annualised into ARR, say over how many days in the
  tile's `definition` (public companies use 30 to 90 days, and short windows swing more). The bridge
  has no usage line yet: put usage in expansion and contraction and say so in a note.
- **PLG or monthly plans:** give the bridge monthly periods (`2026-11`); the trailing window is then
  the last 12 months.
- **A team that watches one quarter:** `window: period` on the bridge and `window: quarter` on the
  tile and its target; the page labels it "not annualised" and never compares it with an annual
  benchmark.

## References

- `references/method.md`: chart rules, palette rules, format strings, caps.
- `references/chart-types.md`: every widget type, its fields and its Redash mapping.
- `references/design.md`: the visual direction and the tokens.
- `references/sources.md`: Redash (BSD-2-Clause), d3 (ISC), Machado 2009, OKLab, WCAG and design sources.
- `templates/dashboard.json`, `templates/theme.json`: a full spec and a theme override.

## Answering a decision question

When asked for a decision or a memo rather than a run, follow [the decision memo guide](references/decision-memo.md): the decision first, at most three actions ranked by harm and dependency with the first clearing what blocks the decision, one owner, deliverable and due date for each, and one outcome check after the decision (eligible population, baseline, review date).
