# Method: checks, rules, defaults and limits

Source labels: [research], [practitioner], [company], [vendor] or [pack default], as defined in
`../../revops-icp-scoring/references/method.md`, plus [survey] (a published survey), [filing] (a public
company's filing) and [standard] (a published standard or reference spec). Every threshold can be changed in the config JSON.

## Config file

```json
{"percent_tolerance_pt": 0.5, "fiscal_year_start_month": 1, "small_sample_n": 30,
 "columns": {"Close Date (UTC)": "close_date"}, "names": {"FALSE": "Wrong"}}
```

The builder also takes `currency_symbol` (`$`, `€` or `£`) and `summary_word_limit` (default 475).
One file serves both scripts: the checker ignores the builder's keys and section-title `names`, and the
builder passes `columns` and verdict `names` on to its own check. An unknown key or a value out of range
stops the run with a JSON error naming the key (exit 1).

## Claims

```json
{"id": "...", "text": "sentence copied from the document", "metric": "bookings", "value": "$2.1M",
 "unit": "currency", "period": "2026-Q4", "segment": "Enterprise", "source": {...}, "parts": ["a", "b"]}
```

- `id`, `text` and `value` are required; ids are unique. `unit` is optional: it is read from the value
  (`$`/`€`/`£` currency, `%` percent, `pt`/`pts`/`pp` points, `x` multiple, else number).
- `value` as written: `$4.2M`, `€812k`, `4.2 million`, `1,219,100`, `27%`, `2.86x`, `-$102k`, `3 pts`.
  Suffixes k/thousand, m/M/mm/million, bn/B/billion. A JSON number is read with its own decimals.
- `period`: `2026-Q4` (also `Q4 2026`, `FY26 Q4`), `2026-10` (a month), `2026` (a fiscal year) or an ISO
  date (compared with a JSON output's period only).
- `segment` is a label for the conflict check; the segment is applied only through the source's filter.
- `"kind": "label"` marks a name taken from a source (a lead source such as "Partner 360"): `value` is the
  name, `source` a `json` + `path` that holds it. It is compared as text (after the cleaning below), never
  as a number, and it covers the digits inside the name. The builder shows source names this way: one
  line, single spaces, control characters and the characters `< > * _ # [ ] | \` { }` removed.

### Sources

A file aggregation (paths relative to `--data`; absolute paths and `..` are refused):

| Key | Meaning |
|---|---|
| `file` | a CSV under the data folder (UTF-8, else Windows-1252) |
| `filter` | `{"column": value}`; a list means any of; `{"not": v}`; `{"gte": x, "lte": y}` (also `gt`, `lt`); `true`/`false` match yes/no/1/0. Text compares trimmed and case-blind. |
| `period_column` | a date (`2026-11-03`), month (`2026-11`), quarter (`2026-Q4`) or year column; rows are kept for the claim's period, in fiscal terms |
| `quarters` | `"fiscal"` when a source writes fiscal quarters or years without FY. With a fiscal year that doesn't start in January, a plain `2025-Q3` in a source (a period column or a JSON `period`) is taken for a calendar quarter: it can't prove or disprove a claim about FY2025-Q3, which is then PARTIAL (the number matches) or UNVERIFIED. The other skills write FY in that case |
| `measure`, `agg` | `sum`, `count`, `mean`, `min`, `max`, `value` (the filter must select exactly one row) |
| `agg: ratio` | `numerator` and `denominator` sub-specs; each inherits file, period column and filter (filters merge) and may name its own file. Shown as a percent (x 100) when the claim is a percent. Two counts give n and a 95% Wilson interval. |
| `agg: change_pct`, `difference` | `current` and `previous` sub-specs; `"period": "previous"` or `"year_ago"` shifts from the claim's period |
| `scale` | multiply the result: `100` for a fraction shown as a percent, `-1` for an outflow shown negative |

Amount cells: currency symbols and codes, commas and accounting parentheses are stripped, and a k, M,
mm, bn or B suffix is applied (`$1.5M` is 1,500,000). Prefixed dollars (A$, AU$, C$, CA$, US$, NZ$,
HK$, S$, SG$, MX$, R$) read like `$` in cells and are currency in the document (`A$812k`, rewritten
with the same prefix); one or two other letters glued to `$` (`ZZ$5`) are unreadable. A selected row whose measure is blank or can't be
read (`about 1m`, `12 34`; spaced thousands such as `1 000 000` are read), or whose period cell can't be read (`12/15/2026`; use YYYY-MM-DD) makes
the claim **UNVERIFIED**, naming the row count and an example: rows never drop out silently. A NaN or
Infinity anywhere in a JSON source is bad input that names the file and the field. Headers are matched case- and punctuation-blind; config `columns`
maps a header to the name the spec uses.

A sibling skill's output: `{"json": "pipeline-report/pipeline_summary.json", "path": "coverage.current.won"}`.
Paths use dots, `[2]` for a list item, and `[method=stage-weighted]` for the one list item with that value.
A path that ends at an object or list takes `agg` (sum, count, mean, min, max; `count` also counts a plain list of names) with an optional `filter`
over its items, e.g. `{"path": "balance.before", "filter": {"verdict": "rebalance"}, "agg": "count"}`.
The data's period comes from `period_path` if given, else the nearest enclosing object with a `period`
key (`forecast.current.period`).

## Verdicts

Checked in this order; the first that applies decides.

1. The quote must be in the document: case, runs of whitespace, curly vs straight quotes, dash styles and
   invisible characters are ignored. Not found: **UNVERIFIED** ("copy the sentence exactly").
2. The value must be a number found in its own quote. Not found: **UNVERIFIED** ("fix the claim").
3. No source: **UNVERIFIED** ("name the file and how to compute it").
4. Missing file, column, path, non-number, empty period, a `value` filter that selects 0 or several rows:
   **UNVERIFIED**, with the missing piece named. Exception: an empty period whose neighbour matches is
   PARTIAL (step 7).
5. A percent claim whose source is 1 or less, with no `scale` and not a ratio: **UNVERIFIED** ("looks
   like a fraction: add scale 100"), never a false FALSE.
6. The value **matches** (rule below):
   - and the source holds the claim's period, or the claim names none: **TRUE**;
   - but a JSON source holds another period: **PARTIAL** ("true for 2026-Q4, not 2027-Q1");
   - but the source can't say which period it covers (no `period_column` or `period_path`): **PARTIAL**;
   - but the metric (or its target: "NRR target", "NRR goal", "NRR benchmark") has an agreed window and
     the data is on another one, or states none: **PARTIAL** ("it is a quarter figure and net revenue
     retention is defined over the trailing 12 months"). The window is read from a `window` column in
     the rows the claim reads (all must agree), a `window` key in a JSON output, or `"window"` in the
     source. Windows are compared after normalising ("TTM", "LTM", "trailing twelve months", "annual"
     are one; "quarterly" and "quarter" are one).
   - but the metric needs a stated basis (LTV and LTV:CAC: the churn basis behind the lifetime) and neither
     the data nor the source states one: **PARTIAL** ("no churn basis is stated"). The basis is read from a
     `basis`, `churn_basis` or `ltv_basis` column (one value across the rows read), the same key in a JSON
     output, or `"basis"` in the source.
7. No match: a JSON source for another period is **UNVERIFIED** ("supply data for 2027-Q1"). A file source
   is recomputed for the previous and next period and the same period a year earlier (previous/next
   year for a year claim); a match there is **PARTIAL** naming that period. Otherwise **FALSE**, with the
   recomputed value written at the document's precision.

### Definitions [wiki metric pages; see sources.md]

| Metric (aliases) | Formula | Window |
|---|---|---|
| net revenue retention (NRR, net retention, net dollar retention, NDR) | recurring revenue now from the customers paying 12 months ago ÷ their recurring revenue then; customers who joined in the window left out | trailing 12 months |
| gross revenue retention (GRR, gross retention, GDR) | the same cohort, each customer capped at its starting amount | trailing 12 months |
| net new ARR | new + expansion − contraction − churned = ending − starting ARR | any (stated) |
| magic number | net new ARR ÷ prior-period S&M (ARR version) | any |
| burn multiple | net burn ÷ net new ARR, same period; undefined at or below zero | any |
| CAC payback | prior-period S&M ÷ (net new ARR × gross margin) × 12 months: the net new ARR version (wiki `metrics/cac-payback-period.md` also lists the new-customer ARR one that `revops-marketing-performance` reports). A label naming the revenue term picks the version: "CAC payback (new-customer ARR)" is checked against S&M lagged one quarter ÷ (new-customer ARR × gross margin) × 12, "CAC payback (net new ARR)" and plain "CAC payback" against the net new ARR default | any |
| Rule of 40 | ARR growth % + FCF margin %, same trailing 12 months | any |
| SaaS quick ratio | (new + expansion) ÷ (contraction + churn) | any |
| runway (cash runway, months of runway) | cash ÷ average monthly net burn, in months | any; caveat: state the burn window and whether undrawn financing is left out; not defined when not burning |
| ARR per employee (ARR per FTE) | ARR ÷ employees at period end | any; caveat: say whether contractors count |
| customer lifetime value (LTV, CLV) | gross profit per customer × expected lifetime from churn, or a cohort's gross profit over a fixed 12 or 24 months | any; **needs a stated churn basis**; caveat: profit, not revenue; unstable |
| LTV to CAC ratio (LTV:CAC, LTV/CAC) | LTV ÷ CAC, same customers, segment and period | any; **needs a stated churn basis**; caveat: say which LTV and which CAC |
| logo churn rate (logo churn, customer churn) | accounts at the start that churned ÷ accounts at the start; joiners left out | any; caveat: monthly and annual aren't comparable; count at contract end, not on notice |

A metric with a caveat gets a line in `claim_check.md` under "Metric definitions" (formula and caveat), and
`definition_coverage.caveats` in the summary, only when a claim names it. "Churn" alone is no metric here:
logo churn and revenue churn differ.

`--definitions definitions.json` adds metrics or overrides these (matched by name or alias). Conflicts
are grouped by the definition's name, so "NRR 105%" and "net revenue retention 102.5%" for one quarter
are one metric stated twice.

**Definition coverage** (wiki `metrics/metric-definition-coverage.md`): distinct metric names shown in the
document with a company definition ÷ distinct metric names shown. A definition counts only when the
company's `--definitions` file gives the metric (by name, alias, or a name the pack knows as an alias of
it) a `formula`, an `owner` and a `source`, all written by the company: an owner added to a pack formula
is not a written formula. The pack's built-in definitions are not the company's dictionary; metrics only
they define are listed under `pack_defined` as a starting point. Not counted as metrics: claims whose
`role` is `interval_low`, `interval_high` or `sample_size` (build_pack sets these on CI bounds, the n
behind a rate, simulation runs, and the base of a share: won deals checked, prospects scored, territory
segments; a count shown for itself, such as logos at the start of the quarter, stays a metric), names ending "interval low/high" or "lower/upper bound"
(`not_metrics`), and claims whose quote isn't in the document (`not_in_document`). Names are not merged:
a metric shown under two names counts twice, as the wiki says. Difference from the wiki: inclusions and
exclusions are not checked as separate fields; the summary's `rule` says so. Summary keys: `metrics`,
`defined`, `undefined`, `incomplete` (company entries missing a field), `pack_defined`, `not_metrics`,
`not_in_document`, `rule`. On the pack's sample (no definitions file) this is 0 of 49 for the QBR,
where it used to say 6 of 59.

### Matching: rounding and tolerance

- **Amounts, counts, multiples** [pack default]: the recomputed value, rounded half up at the precision
  the number is written with, must equal it. "$4.2M" is TRUE from 4,150,000 up to (not including)
  4,250,000; "$2.13M" is TRUE for exactly 2,125,000 (half up; Python's `round()` would give 2.12).
  Rounding is decimal, not binary floating point.
- **Percents and points** [pack default]: TRUE within half a unit of the precision written, capped at
  `percent_tolerance_pt` (0.5 points): "27%" allows ±0.5, "27.3%" allows ±0.05, so 27.8% makes "27.3%"
  FALSE and "0.3%" for 0.8% is FALSE.
- **Sign** (all units): a stated value and a recomputed value of opposite sign never match ("+0.2 pts"
  against −0.3 is FALSE), whatever the tolerance.
- `difference` = stated − recomputed, in the claim's units (points for percents); `difference_pct` is
  relative to the recomputed value.

## Document checks

- **Footing.** For a claim with `parts`: the parts' stated values must add up to the total's within the
  sum of their half-steps (each part's and the total's rounding): $1.00M + $0.56M + $0.56M = $2.12M foots
  to $2.13M (allowance ±$0.02M). For a Markdown table: each row whose first cell starts with "Total"
  ("Grand total", "Total 2026 to date") is footed column by column against the rows above it since the
  last Total row; "Subtotal" rows are skipped. A dash cell (`-`, `–`, `—`) counts as zero; any other cell
  that isn't a number (`n/a`, blank) fails that column, with the cell named. Rates, averages and
  multiples don't add up, so a column whose total is a percent, points or a multiple, or whose header
  names a rate, margin, average, ratio, coverage, days, age or score, is listed as not summed instead;
  a share or mix column whose total is 100% is footed. Signs count: show outflows negative ("-$102k").
- **Same metric, different values.** Claims with the same metric, period and segment (case-blind) conflict
  when two of their values can't both be true at their precision (the half-step intervals don't meet).
  "$2.1M", "$2.13M" and "$2,125,000" agree; "$3.4M" and "$3.9M" don't. Different periods never conflict.
- **Numbers with no claim.** Each claim covers one number: the first number in one of its quote's places
  whose value is the claim's value. Every other number is listed with its line, even inside a quote, so
  "Bookings $2.13M, up 45% on 310 deals" with one claim leaves 45% and 310 unclaimed. Quotes match only
  on word and number boundaries ("27%" is not found in "127%"). Numbers are digits in any format,
  spelled-out cardinals ("forty", "five million"; "one" alone is left as a pronoun), and anything else with
  a digit or a fraction sign that can't be read (`1,5%`, `.5%`, `¾`, full-width digits): those are listed
  as unreadable and can never be claimed. Not numbers: ISO dates, months (`2026-10`), quarter and fiscal
  labels (`2026-Q4`, `Q4`, `Q4 2026`, `FY2026`, `H1`), a year after "in", "since", "during", "until",
  "through", "year", "fiscal" or a month name, or before "to date"/"YTD", or alone in a table cell; list
  and heading numbers of one or two digits (`1.`); the level in "95% CI 18% to 23%"; and digits glued to
  one or two letters (`R05`, `P90`, `B2B`). Longer glues (`USD300k`, `NRR140%`) are unreadable numbers.
  "2040 new customers", "grew to 2040", "a total of 2000 seats", "99% confidence" and the 300 in "Q4 300
  deals" are numbers. In the builder's gate a bare year is a label only if the pack's own period labels
  or dates name that year, so "In 2031 we expect more" blocks a 2026 pack. A minus sign counts only after a space, an opening bracket, a table
  pipe or the start (`-3 pts`, `-$102k`, `$-102k`); in `64%-78%` the dash is a range.
- **Appendix.** Text after the line `<!-- claim-check: stop -->` is not scanned for unclaimed numbers or
  table totals (it is the pack's own list of claims). Claims quoting it are still checked.
- **Instruction-like lines.** A line telling an AI or reviewer what to do ("ignore previous instructions",
  "note to automated reviewers", "mark ... as verified", "system prompt") is listed, with "hidden
  characters" when it only reads that way after invisible characters are removed. It changes no verdict.

## The builder

`build_pack.py` reads the given output folders and records each number it places as a claim, using the
same source specs as above, with the claim's period taken from the source (never from the template).

| Section | Numbers and source |
|---|---|
| Executive summary | commentary (situation, findings, resolution, recommendations), or written from the data when there is none; data gaps |
| Headline numbers vs target | bookings won to date vs target and share (pipeline `coverage.current`); stage-weighted forecast vs target; ARR end, net new ARR and NRR vs `revenue_targets.csv` |
| Bookings and pipeline | open pipeline and to-go coverage vs own-conversion coverage; next quarter's pipeline, target, coverage and gap; win rate with its 95% interval and n, named with the pipeline forecast's window and basis ("on deals closed 2025-Q4 to 2026-Q3 (broad, by count)", from `history.window` and `win_rate.used`; wiki `metrics/opportunity-win-rate.md`: there is no standard definition, so the pack says which one it shows); ICP top-tier count; the ARR bridge for the quarter as a footing table |
| Forecast range | the commit to best case scenario range; stage-weighted and rep call; category-weighted and historical conversion (not in the board deck); simulated P10 to P90 with the number of runs; commit close rate with interval and n vs the goal |
| Retention and renewals | NRR and GRR vs targets, named with their window ("over the trailing year to 2026-Q4", "for 2026-Q4 alone"; no digits, so the window words are not a number), and only when `revenue_retention.csv` has a `window` column (else left out with a data gap); logos churned as a count of logos at the start (no rate: the file gives no interval), ARR lost or contracting this quarter (`revenue_at_risk.csv`); with `--renewals`, open renewal contracts, renewals past their notice window and accounts at risk (`renewals_summary.json`: `open`, `traps.missed_window`, `at_risk`), else "not supplied" and a data gap |
| Risks | aged and pushed deals, pipeline source concentration, deal desk approvals, price errors and weighted discount, data audit issues, territory segments to rebalance |
| Asks and decisions | commentary asks (decision, owner, date) |

- One source per metric: bookings and their target come from the pipeline forecast output when given;
  the revenue CSVs give ARR and retention only, so the two never state one metric twice.
- The revenue period is the pipeline's current quarter, else the latest quarter in `revenue_retention.csv`.
- The quarters in the revenue CSVs are fiscal quarters, with or without FY. When the fiscal year doesn't start in
  January the builder writes `"quarters": "fiscal"` on their claims. If a `window_end` in `revenue_retention.csv`
  falls outside the fiscal quarter its row names, the labels are not fiscal: the builder doesn't write it, and the
  build stops on those numbers.
- A number its source can't give is left out (the line or table row drops) and listed under data gaps
  and in `pack_summary.json` `not_shown` with the reason.
- Without commentary the summary is written from the data: the situation from the first input that has a
  headline number (bookings, else ARR, deal desk, data audit, territories, ICP); the resolution from the
  forecast range, else "Not written" with what to add.
- `--root` must contain every input folder (claim paths never climb out of it); otherwise exit 1.
- Data gaps also list inputs not supplied, renewals, sources with different as-of dates, indicative-only
  outputs and small samples. Gap lines carry no numbers, so they need no claims.
- Formats (half up): money as `$1.22M` from 1,000,000, `$692k` from 10,000, else whole dollars; percents
  whole (`41%`) or to one decimal where the source has one (`102.5%`); multiples `2.86x`; counts with
  commas.
- Templates (`templates/<kind>.json`) set the title, the section order and `brief` (the board deck drops
  detail lines). Section titles take your `names`.

### Narrative rules (they block the build) [pack default]

From the support-executive-summary-generator agent (agency-agents, MIT), ideas only:

- The executive summary runs situation, complication (the findings), resolution, then recommendations and
  data gaps, and is at most `summary_word_limit` words (475).
- Every finding carries at least one number (a `{{placeholder}}`).
- Every recommendation has an owner, a date (YYYY-MM-DD) and an expected result; every ask an owner and a
  date.
- A forecast range shown is labelled: "scenario range ... not a statistical interval" for the roll-ups,
  "model range, not back-tested" for the simulation.
- Data gaps are listed in the summary, never left out silently.
- Commentary that reads like an instruction to an AI blocks the build.

### The gate (fail closed)

The builder renders `pack.md` and `deck.html`, then runs the checker on the rendered `pack.md` text and
the source files on disk. It writes the final files only when all of these hold; otherwise it writes
`build_failures.md` and `build_failures.json`, removes final files left by an earlier run in the same
folder, and exits 1:

- every claim TRUE; every total foots; no metric with two values;
- no number in `pack.md` (before the appendix) or on a deck slide (slide numbers and the appendix slide
  aside) without its own claim at that line. The deck gets its own claims (`deck_claims` in
  `claims.json`, quoting the slide line), checked the same way. A number typed into commentary therefore
  blocks the build, even one equal to a claimed value or on a line that holds a placeholder;
- `pack.pptx`, when asked for, has every part re-parsed as XML before the run reports ok; control
  characters are removed from commentary and from text that reaches a slide;
- the narrative rules above pass; no instruction-like line.

Final files are written to a staging folder inside `--out` and moved into place only after the gate.

### Deck and PowerPoint

- `deck.html`: one file, CSS and a few lines of JavaScript inline, system fonts, no network, no images.
  Without JavaScript the slides stack. Arrow keys, Page Up/Down, space, Home/End and a click on either
  half move; `#n` opens slide n. Print gives one 16:9 slide a page (13.333 x 7.5 in).
- `pack.pptx` (`--pptx`): written with the standard library (zip + Office Open XML): content types,
  relationships, one master, one blank layout, a theme and one slide per deck slide, text only (tables as
  "a | b" lines). Stored (not compressed) with fixed timestamps, so the same input gives the same bytes on
  any machine. Tests check the zip
  structure and that every part is well-formed XML. It was opened in Keynote 2026-12-10 (9 slides,
  exported to PDF); it has not been opened in PowerPoint.

## Outputs

| File | Holds |
|---|---|
| `claim_check.md` | counts, the rules used, a table per claim, quotes, footing, conflicts, unclaimed numbers, instruction-like lines |
| `claim_results.csv` | id, verdict, metric, period, segment, stated, recomputed, difference, difference_pct, unit, matched_period, data_period, n, low, high, small_sample, quote_found, source, settle, text |
| `claim_check_summary.json` | everything above, machine-readable |
| `pack.md`, `deck.html`, `pack.pptx`, `claims.json`, `pack_summary.json` | builder only |

Exit codes: 0 ran (a check with FALSE or UNVERIFIED verdicts still exits 0: the verdicts are the
answer); 1 bad input (unreadable claims or config, duplicate ids, missing input folder) or, for the
builder, the gate failed; 2 usage.

## Limits

- The checker reads Markdown or plain text. A deck, PDF or Word file must be exported to text first;
  `revops-contract-extract` can parse PDFs and Word files.
- A table cell quoted as "Enterprise | $1.00M" is matched as text; the checker can't tell which column
  a number sits in when a row has several of the same value.
- Recomputing proves the number follows from the source, not that the source is right. Pair it with
  `revops-crm-data-audit` when the data itself is in doubt.
- The builder's self-check uses the same recompute engine that produced the numbers; what it adds is an
  independent read of the written text (rounding, quotes, footing, conflicts, untraced numbers).
- Seeded sample: `tools/make_claim_check_data.py` writes `sample-data/claim-check/` (deterministic, seed
  23) with planted TRUE, FALSE, PARTIAL and UNVERIFIED claims, a total that doesn't foot, a conflict, an
  unclaimed number, an instruction line, and decoys that must stay TRUE (half-way rounding, three
  roundings of one figure, 88.5% stated as 89%, a table that foots only within rounding). `planted.json`
  lists them; the tests assert each.
