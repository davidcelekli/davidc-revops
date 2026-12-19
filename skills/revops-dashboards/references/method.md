# Method: chart rules, palette rules, format strings

Source tags: [research] peer-reviewed or standards work, [practitioner] published practice,
[convention] common usage, [pack default] a choice this pack made and can defend. Sources are in
`sources.md`.

KPI tiles tag each target the same way, plus tags for numbers that come from the user: [your
targets] (a targets or quota file), [your policy] (a discount or approval policy), [your history]
(computed from the user's own past, such as week-3 conversion), [your plan] (a capacity or
board plan).

## Chart rules

| Rule | Why | Tag |
|---|---|---|
| Title is the finding with its number; the subtitle names measure and unit; the so-what says what to do or look at next | Readers scan the finding first and read the chart to check it; no sentence is said twice across takeaway, claim, title and so-what | [practitioner] |
| One idea per chart | The entity the title names is in colour and labelled, the rest grey; about 12 bars at most (top N with "N hidden", or "Other"); legends only where direct labels can't work | [practitioner] |
| Plain words | No field names in titles, labels or headers; IV, CV, NRR and GRR are glossed where they appear | [pack default] |
| Bars and areas start at zero | Length encodes value; a cut axis exaggerates differences | [research] |
| Lines in a narrow band zoom to it | A line encodes change by slope, not length; when every value is above zero and the spread is under half the top value (retention at 96-106%), the axis starts just below the lowest value | [practitioner] |
| One value axis per chart, no dual axes | Two scales on one plot invite false crossings | [practitioner] |
| Direct labels when 4 or fewer series | A line chart with 2-4 series names each line at its end and drops the legend; the legend comes back when end labels would collide, and other multi-series charts keep one. Direct labels remove the look-up; above 4 they collide | [pack default] |
| At most 8 categorical colours; the rest fold into grey "Other" | Beyond about 8 hues people stop telling them apart | [research] |
| "Other" only sums amounts that add up | Folding is a sum: raw rows with sum or count fold; one row per bar (a rate, a score) is cut to the top bars with a note | [pack default] |
| Ranked bars sort largest first, 20 bars by default | A ranked list is read top-down | [convention] |
| Scatter caps at 3 colour groups | Point clouds with many hues are unreadable | [pack default] |
| Grid is recessive: hairline, no ticks, no frame | Data ink first | [practitioner] |
| Axis titles carry units: "Bookings ($)", "Discount (%)" | Formats alone don't say what the number counts | [convention] |
| Axis tick labels never repeat | Decimals are added per axis until every tick reads back as its value (`$1.5m`, not two `$2m`) | [pack default] |
| Whole-number formats get whole-number ticks | No "0.5 deals" | [pack default] |
| Every chart has a Table view and empty and error states | The numbers must be checkable, and a blank card must say why | [pack default] |
| The target is always a 2 px ink tick | One mark for "target" across counter, bullet and range | [pack default] |
| Colour follows the entity | The same segment is the same colour in every chart on the page | [practitioner] |
| Waterfall totals and step bars share the zero baseline | Totals are lengths; a cut baseline would shrink the gap they show | [research] |
| Diverging means "which side", not "good or bad" | The pair is brown-gold and blue, never the red and green kept for status; the legend names both sides ("Above peer mean / Below peer mean") | [pack default] |
| Labels are words, not field names | Presets map each column to a label; anything unmapped loses its underscores, goes to sentence case and keeps acronyms (CV, ARR, NAICS, ICP, IV) | [pack default] |
| Long category labels wrap before they cut | The label column grows to fit up to 40% of the width, then wraps to two lines; only the second line is cut, and the full text is in the hover title | [pack default] |
| A running period is not a miss | A counter given `elapsed` stays neutral, says how much of the period is gone and marks even pace with a dashed tick | [practitioner] |
| Value labels never overlap | Waterfall labels that would touch a neighbour are dropped; the tooltip and table keep every value. The waterfall plot is at least 220 px tall | [pack default] |
| Wide tables say they scroll | A table wider than its card fades at the right edge under a "Scroll sideways for more columns →" line; presets keep tables to 7 columns, numbers right-aligned | [pack default] |
| A rate carries n and an interval | Widgets given `low`, `high`, `n` draw a whisker and read "62% (95% CI 51–72%, n=48)"; under 30 the bar says "small sample". Merged rows are weighted by n (sum of rate × n over sum of n), never averaged unweighted, and get the Wilson interval of the pooled rate; without n a merged bar shows no interval | [research] Wilson 1927; threshold 30 [pack default] |
| Only a signal is a change | A line with `control: true` gets XmR limits (mean ± 2.66 × mean moving range). Only points outside them, or 8 in a row on one side of the mean, are called a change; everything else is "within normal variation". Fewer than 8 points: no limits | [pack default] (2.66, the run of 8 and the 8-point minimum, after XmR practice) |
| Say the denominator | When two shares of different bases appear on one page, title and so-what name the base ("of open pipeline closing in 2026-Q4") | [practitioner] |

## Revenue charts and KPI tiles

| Rule | Why | Tag |
|---|---|---|
| Expected pace comes from history | For each finished past period, cumulative bookings by day as a share of that period's final total, averaged across periods (day N of a 92-day quarter lines up with day N of a 90-day one, clamped at the end). B2B quarters tend to close late, so a straight line makes a normal quarter look behind for most of its length (no published source found for the back-loading itself) | [pack default] |
| Linear pace only without history | No finished past period in the file gives a straight line, and the chart says "linear" in a note | [pack default] |
| Projection = actual today / expected share today | The dotted line carries today's total along the same shape to period end; the so-what states it against every tier line ("On pace for $4.1m: above commit $3.9m, below target $4.5m") | [practitioner] |
| Base = the point estimate (most likely) | Matches `revops-pipeline-health-forecast`: commit = its rep commit roll-up (the forecast's range low), base = its model point estimate, best case = its range high. The expected-pace line follows the target, or base when there is no target | [pack default] |
| One y axis on the pacing chart | Actual, expected, projection and tier lines are all the same currency | [practitioner] |
| A bridge must reconcile | start + new + expansion − contraction − churn = end, within `tolerance` (default $1). A miss is a visible "doesn't reconcile by $X" warning; the numbers are never adjusted to fit | [pack default] |
| NRR and GRR are trailing 12 months by default | Cohort NRR: recurring revenue at the end of 12 months from the customers paying at the start ÷ their revenue then; GRR leaves expansion out and caps each customer at its start. Benchmarks are annual (SaaS Capital 2025: median 101% NRR, 91% GRR), so a quarter's figure read against them flips the verdict (a quarter at 102.5% is roughly 110% a year) | [survey] SaaS Capital 2025; [filing] Datadog 10-K 2025 |
| From bridge totals: (start of the first period + Σ expansion − Σ contraction − Σ churn) ÷ that start, over the last 4 quarters or 12 months | The bridge has no account detail, so movements of accounts that joined inside the window count too, and GRR is netted on totals, not capped per customer: the page says so in a note. Give `retention` (a cohort CSV) for exact figures; they then replace the estimate | [limit] |
| `window: period` is allowed and labelled "not annualised" | Some teams watch one quarter; the label stops it being read against an annual target | [pack default] |
| Under 12 months of history: no figure | Never fall back to the quarter's number in place of a trailing one | [pack default] |
| A value and its target share a window | A tile whose value and target state different windows fails validation; an NRR/GRR tile with no window is warned | [company] GitLab handbook (one definition per KPI); wiki conflicting-metric-definitions |
| Board metrics state their variant | Net new ARR = new + expansion − contraction − churn; quick ratio = (new + expansion) ÷ (contraction + churn); magic number = net new ARR ÷ prior-period S&M (ARR version); CAC payback (net new ARR) = prior-period S&M ÷ (net new ARR × gross margin) × 12 months, labelled with its revenue term because `revops-marketing-performance` reports the new-customer ARR version (wiki `metrics/cac-payback-period.md` lists both); burn multiple = net burn ÷ net new ARR, not defined at or below zero; Rule of 40 = ARR growth + FCF margin over the same trailing 12 months. Gross margin is read as a fraction at or below 1 (0.74 = 74%) and as a percent above it [pack default], and the CAC payback row says which. Sources use other variants too, so each row names the one used | [practitioner] Sacks 2020, 2021; Kellogg 2020; Tunguz 2015; Feld 2015; Clouded Judgement 2026 |
| Board metrics from the finance file's own inputs | Runway = cash at period end ÷ (net burn ÷ the months the row covers). A row covers the whole period unless its `through_date` falls before the period's last day; then the months are prorated by days and every board row's window says "to <date> only", so runway, quick ratio and Rule of 40 never read one row two ways. `as_of` inside the period with no `through_date` changes nothing but is said (the sample: a full 2026-Q4 read on 2026-11-30, runway 77.1 months); ARR per employee = ending ARR ÷ headcount; logo churn rate = customers churned ÷ customers at the start, for the period (not comparable with a monthly rate); LTV and LTV:CAC only from the file's own LTV and CAC and only with a `churn_basis` column, never estimated. These rows appear only when the finance file has `cash`, `headcount`, `customers_start`/`customers_churned`, `ltv` or `cac`; then each missing input says "not assessed" | [practitioner] Sacks 2021; SaaS Capital 2026; Kellogg 2016; a16z 2015; Cohen 2013. The basis gate is [pack default] |
| Journey phases | pre-MQL (first touch to MQL), MQL to deal (to deal created), open deal (to closed won or lost), customer (after closed won). Touches are counted per phase; the so-what gives the days between milestones | [convention] |
| Stage durations are medians of accounts that reached both ends | A mean is pulled by a few stalled deals; accounts that never reached the later milestone are left out, and the count behind each bar is stated | [practitioner] |
| A rep is called biased only on the forecast run's own verdict | `over_optimistic` / `under_calling` in its summary: enough quarters, and they point one way. A wide bar over one quarter reads "no clear bias yet" and nothing is discounted, and when its bar is longer than the named rep's, the chart says why it isn't called. Older summaries without the verdict fall back on the limit | `revops-pipeline-health-forecast` |
| The page speaks to its reader | No skill names, flags, files of the pack or setting names; a run is "the ICP scoring run". The words in brackets beside a target ("[pack default]") are explained once, under the tiles | [pack default] |
| Every KPI has a target or says it hasn't | "No target set" rather than a bare number; a target always carries its source tag (the tile shows the tag, the full source is in its hover title) | [pack default] |
| A running period is judged on pace | With `elapsed` below 1 the gap stays neutral and the tile adds "66% of quarter gone, 41% of target" | [practitioner] |
| Gaps between rates are in points | "-2.5 pts vs target", never a percent of a percent | [convention] |
| Each tile points at its section | Up to 5 tiles in the top row, each linked to the section that explains it; a preset drops the link when that section had no data | [pack default] |

Preset tiles (`--from-skill`): pipeline: bookings vs target with pace, coverage vs the needed
multiple (the next quarter once the current one is past week 3), win rate, forecast (point
estimate vs target, with commit and best case), slipped deals (target 0). Deal desk: average
discount vs the no-approval ceiling, share approved at the right level (100%), possible leakage
($0), discounts with a reason (the skill's missing-reason flag). Territories: reps inside the band
(all), widest book spread vs the CV ceiling, capacity vs target, unowned companies (0). ICP:
Tier 1-2 share vs the skill's range, prospects needing enrichment, back-test pass, best customers
in Tier 1-2 vs the capture flag. Data audit: overall and pipeline-weighted score, duplicate groups
(0), deals past close date (0), lost without a reason vs the skill's ceiling. Call notes: calls read, field
updates proposed, to check, held back, lines that read like instructions (counts from its
`summary.json`; detected by `changes.proposed.json`, which only that skill writes). Thresholds are read
from the skill's own config in its summary; a tile whose input is missing says "Not assessed" and
what was missing. The pipeline preset draws the bookings pacing chart when
`pipeline_opportunities.csv` is in the output folder or in the folder given as `--source-data`;
otherwise the bookings tile names that file.

Newer skill outputs the presets read, each optional (an older folder without them still builds,
and the missing part is listed under "Not assessed" where it matters):

| Preset | File or field | Shown as |
|---|---|---|
| ICP | `backtest.verdict` (passed, inconclusive, NOT passed; older models: `backtest.passed`) | the back-test tile says the verdict as stated; "Inconclusive" and "Not passed" also change the retention so-what, the section title and the action claim (don't route on the tiers yet) |
| ICP | `expansion_list.csv` | table of prospects already customers, for account owners |
| ICP | `expected_arr`, `expected_rank` in `scored_prospects.csv` | table in expected-value order |
| ICP | `lost_reasons.csv` | ranked bars of the reasons over-represented in a segment, titled in "N of M" |
| ICP | `backtest.tiers[].retention_ci`, `customers` | interval whiskers and n on retention by tier |
| Pipeline | `simulated (P50)` row of `forecast.csv` with `p10`, `p90` | an extra range row per quarter, labelled "simulated, not back-tested"; left out of the methods note, since the skill keeps it out of the point estimate |
| Pipeline | `losses_by_reason.csv` (the `all` rows only) | "Where we lose": lost deals by reason, "N of M"; the amounts in the so-what |
| Pipeline | `won` (or `win_probability`) in `stage_conversion.csv` | the stage funnel ends with the deals won, and each drop is deals not won; a deal won straight from an earlier stage counts as passing the ones it skipped. Without either column, the drop is only "closed before the next stage, won or lost" |
| Pipeline | `slippage.out_of_quarter`, `coverage.*.target_met` | the slipped tile counts only deals pushed out of their quarter (its target says so) and names the rest beside it; a quarter whose target is met shows no needed coverage |
| Pipeline | `time_to_win` | won-only median, Kaplan-Meier median and 75th percentile, in days |
| Pipeline | `by_source.win_rates`, `velocity` (low, high, n) | win rate by source with whiskers; a table of source and segment rates with 95% low, high and n |
| Deal desk | `realization.csv` | net as % of list by quarter (chart) and by segment and rep (table) |
| Deal desk | check `possible double billing` in `reconciliation_exceptions.csv` | its own bar; counted apart from the billed-short exceptions in the title |
| Pipeline | `currency`, `currency_check` in the summary | money tiles, charts, titles and the risk table in that currency: `$`, `€`, `£`, or the code in the tile title (`Bookings (JPY)`); a mixed run has no sign and a page note; none stated, `$` |
| Deal desk | `currency` column in its CSVs; `*_by_currency` and `by_currency` in the summary | see "Deal desk in several currencies" below |
| Territories | `win_rate_by_group`, `retention_by_group` columns; `segments.options[].outcomes.win_rate` | in the segment table; win rate per group on the primary cut with whiskers |
| Territories | `currency`, `currency_check` in the summary | capacity tile and the scorecard and moves tables in that currency, as for pipeline; a mixed run has no sign and a page note naming the territories run; none stated, `$` |
| Territories | `capacity.quota_shortfall`, `quota_to_target`, `max_plausible_hires`, `hires[].exceeds_team_multiple`, `hires[].shows_gap_only` | the capacity tile says "Quotas cover only Nx of target" instead of a hire count; a hire count above the team multiple is never shown as the headline ("needs more than N hires, not a plan"); one that would take the team past 1.5x reads as the size of the gap, with the target, quotas and ramp to check first; without these fields, the first option's hire count as before |
| Territories | `balance.house_owners`, `balance.house_owners_excluded`; `house_account` column | likely house or catch-all owners are left out of the potential-vs-peer chart, its highlight, the band counts (the band tile and the after-moves count) and the widest-gap takeaway; the chart caption names them as house accounts not targeted by the moves and the note says why; when the run balanced them (`exclude_house_owners` false) they stay drawn and the note marks them |
| Renewals | `renewals_summary.json`; `renewal_calendar.csv`, `at_risk.csv`, `uplift.csv`, `retention.csv`, `usage_burn.csv` | five tiles (due in 90 days, notice deadlines passed, at-risk accounts to act on, NRR, GRR) and the charts; currencies are never added: money charts show the one with the most annual value. NRR and GRR are single quarters and say so. No notice deadline computed, no signals or contacts, or no ARR movements: "Not assessed", never 0 |
| Deal desk, Pipeline, ICP | `quote_turnaround`, `booking_accuracy`, `non_standard_share`, `quote_data_integrity`; `slippage.push_rate`, `sales_cycle`; `icp_fields.prospects` | a small table under More detail, a row per figure the run assessed; none, no table |
| Territories | `balance.left_out`, `balance.left_out_applied` | leaders who own accounts without a quota are left out of the same chart and counts, with a note naming them |
| Data audit | `reviewed_earlier.csv`; `fingerprint` in `issues.csv` | count and table of findings reviewed earlier; the fingerprint shown in the issues table |

**Deal desk in several currencies.** Amounts in two currencies are never added or compared. When
the deal-desk run has more than one currency (deals with no currency written count as their own
group, "no currency stated"), the page header says "Amounts in N currencies (…) are not added or
compared". The currencies are ranked by won deals, never by amount (ties by code); the one with
most won deals leads. The average-discount and leakage tiles show that currency, name it in the
title, and list the others, unadded, under the value. A currency missing from the summary's
`by_currency.possible_leakage` was reconciled with nothing billed short (0), unless every deal in it
was not assessed. When only one currency had anything billed short, the skill writes one total and
no per-currency figures; that total is shown as the currency of the leakage rows. A null total with
no per-currency figures is "Not assessed", never 0. The
booked-vs-billed bars and the list-to-net waterfall are drawn once per currency, the leading one in
the story and the others under More detail; realization by quarter has one series per currency;
the approvals, exceptions and realization tables gain a currency column and drop the `$`, and the
approvals table lists the leading currency first, largest first within each. With one stated
currency, USD, EUR and GBP use their symbol and any other its code; with none written, `$` as before.

A headline names the top group among those with 30+ deals [pack default] when there are any, so a
1-of-2 group never leads a title.

With `--source-data`, a CSV, XLSX or JSON file in that folder modified more than 2 seconds
[pack default] after the skill's summary file puts "The skill's output is older than its input;
rerun the skill" in the page header and in stdout (`notes.Page`), naming the newest files. File
times only: a copy or checkout can make files look newer or older than they are.

## Alerts and the Redash parameters

Alerts follow Redash's Alert model (`column`, `op`, `value`, `selector` first/min/max, evaluated on
the query rows) with one change: a non-numeric value with an ordering op is Unknown, never OK (Redash
compares it as text). Exported filters become typed query parameters, never free text: a select
filter is a multi-value `enum` (every value selected by default, like "All"; values quoted with `'`
and joined with `,`), a date filter a `date-range` from the column's first to last date. A filter value
holding a quote, backslash, semicolon, control character, `--`, `/*`, `*/` or `{{` is left out of the
options and counted in the export's README, since Redash substitutes enum values into the SQL as
they are. The placeholder SQL names the parameters in a comment without braces, so nothing from the
data is executable. The alert, parameter and query payload shapes were read from Redash's source
(`models/__init__.py` Alert, `models/parameterized_query.py`, `handlers/alerts.py`); they have not
been tested against a live Redash.

## Story rules

| Rule | Why | Tag |
|---|---|---|
| One question per page | The header subtitle asks it; three takeaways answer it; sections give the evidence | [practitioner] |
| 2-4 sections in the order where are we, why, what's at risk, what to do | Each section is a claim with a number and the charts that prove it; the last section is one action table | [practitioner] |
| Budget outside More detail: 5 tiles, 6 charts, 1 table, 3 charts per section | About two screens at 1440 px; anything else is cut or goes in the collapsed More detail | [pack default] |
| A section is one story | Same period, filters and units; the highlighted entity keeps its colour in every chart; hover or focus links the charts, click narrows the section | [pack default] |
| Each so-what hands on | It points at the next chart (→, ↓) or names the action; the last chart answers the section's claim | [pack default] |

The revenue template's action table is `revenue_at_risk.csv` (account, segment, movement, ARR
lost, month): the contractions and churns of the current quarter, largest first.

## Interaction and accessibility

- Every chart is a focus stop. Arrow keys move between points, Home and End jump, Escape clears;
  the tooltip and a polite live region read the value. Pointer hover does the same.
- The Table button (`aria-pressed`) swaps the chart for a sortable table (`aria-sort`).
- Filters: one row, a select per dimension and a date range (presets: all, 90 days, 12 months,
  this quarter, year to date, anchored on the as-of date). A widget whose data lacks the filter
  column says "Not filtered by ...". Empty results offer Clear filters.
- Without JavaScript the page still shows the takeaways and each widget's first 100 rows.
- Text and UI contrast meet WCAG 2.x AA: 4.5:1 for text, 3:1 for marks against the surface.
- Motion: one 150 ms opacity change on focus, off under `prefers-reduced-motion`.
- Print: light tokens forced, controls hidden, tables expanded, cards don't split.

## Palette rules (`scripts/palette_check.py`)

Colours are compared in OKLab (Ottosson 2020). ΔE is Euclidean OKLab distance × 100.

| Check | Threshold | Tag |
|---|---|---|
| Lightness band, categorical | OKLCH L 0.43-0.78 (light), 0.48-0.70 (dark) | [pack default] |
| Chroma floor | C ≥ 0.10, so no colour reads as grey | [pack default] |
| Colour-vision deficiency | Machado 2009 protan and deutan at full severity: adjacent pairs ΔE ≥ 8 pass, 6-8 warn, < 6 fail; tritan reported, not gated | [research] thresholds [pack default] |
| Normal-vision floor | Adjacent pairs ΔE ≥ 15 | [pack default] |
| Mark contrast | ≥ 3:1 on the surface (WCAG 1.4.11); below it, values must be labelled or in the table | [research] |
| Text contrast | ink, muted ink, accent ≥ 4.5:1 (WCAG 1.4.3) | [research] |
| Ordinal ramp (funnel) | each step ΔL ≥ 0.06, darkest end ≥ 2:1 vs lightest, hue spread ≤ 40° | [pack default] |

"Adjacent" means neighbours in series order, the pairs that touch in stacks and legends. With 8
colours no palette passes every pair; the first three pass all-pairs, which is what a 3-series
chart uses.

Default palettes (validated by `test_palette_check.py`):

| | Light (surface `#fdfdfd`) | Dark (surface `#1a1d23`) |
|---|---|---|
| Categorical | `#236bcf #a42c71 #a68000 #7145b5 #bd3933 #0093c2 #9a4900 #009b8b` | `#5a98f3 #cd6199 #ad8600 #9875da #ca564d #008cb9 #c3610d #00b09e` |
| Worst adjacent ΔE, CVD / normal | 15.8 / 24.1 | 14.2 / 21.3 |
| Diverging (below / above zero) | `#704e00` / `#236bcf` | `#977d30` / `#5a98f3` |
| Accent text | `#1f5fbf`, 5.99:1 | `#7fa7ee`, 6.97:1 |

A theme file (`templates/theme.json`) may override `font` and, per mode, `accent`,
`categorical`, `sequential` and `diverging`. It is validated in full; a failure is refused with
the failing pair and value named. `palette_check.py --snap ramps.json --order a,b,c` picks, from
each named ramp of brand shades, the step that makes the palette pass.

## Format strings

A subset of numeral.js, so the same pattern works in Redash. `%` appends the sign and does not
multiply (Redash's setting): store 33.0 for 33%. Rounding is half away from zero.

Reading numbers from CSV and XLSX cells (`scripts/tables.py`): currency symbols, ISO codes and the
prefixed dollars A$, AU$, C$, CA$, US$, NZ$, HK$, S$, SG$, MX$ and R$ are stripped; any other
letters before `$` (`ZZ$5`) make the cell unreadable, never a guess.

| Pattern | 1234.5 | Notes |
|---|---|---|
| `0,0` | 1,235 | thousands separator |
| `0.00` | 1234.50 | fixed decimals |
| `0.0[0]` | 1234.5 | one fixed, one optional |
| `0[.]00` | 1234.50 | all-or-none decimals |
| `$0,0` | $1,235 | `$ € £` prefix |
| `$0.0a` | $1.2k | `a` abbreviates: k, m, b, t (lower case) |
| `0.0%` | 1234.5% | appends % |
| `+0.0%` | +1234.5% | sign on positives |
| `(0,0)` | (1,235) for −1234.5 | accounting negatives |
| `0.0x` | 1234.5x | pack extension for multiples; dropped on export |

Axis ticks use a compact form of the widget's format (`$0a` above 10,000, `0,0` above 10,
`0[.]0` below), with decimals added until no two ticks print the same label.

## Caps and sizes

| Cap | Value | Tag |
|---|---|---|
| Rows embedded per widget | 5,000 after aggregation; dates bucket to months first, then filter columns drop, with a note | [pack default] |
| Rows in the no-JS table | 100 | [pack default] |
| Rows in the interactive table | 500 shown, all sortable | [pack default] |
| Series | 8 (scatter 3) | [research] |
| Page size | under 1.5 MB with a 10,000-row CSV (tested) | [pack default] |

Data is embedded as JSON in `<script type="application/json">`, with `<`, `>`, `&`, U+2028 and
U+2029 escaped so no cell can close the script tag (tested). The runtime builds the DOM with
`textContent` only; it never parses HTML strings and makes no network calls.
