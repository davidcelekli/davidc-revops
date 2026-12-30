---
name: revops-dashboards
description: "Builds offline revenue dashboards from CSV/XLSX or the other revops skills' output: one self-contained, accessible d3 HTML page with filters, tables and validated palettes, plus an optional BI export. Use for pipeline, deal desk or board-pack dashboards."
---

# RevOps dashboards

Turn a company's own revenue data into a dashboard a CRO or CFO can read in five minutes: each chart leads with
its finding, every number has a table behind it, and the page works offline as one HTML file, with an optional
Redash export. The skill reads and writes files and never calls the network; the push script it writes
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

Start from `templates/dashboard.json` or `templates/revenue_overview.json`. Validation returns every error at
once, exit 1. Load `references/guide-spec.md` before writing a spec. Points that most often matter:

- NRR and GRR are trailing-12-month cohort figures unless you say otherwise; a value and a target on different
  windows fail validation.
- Board metrics use only the inputs given: a missing input says "not assessed"; nothing is estimated.
- Story budget [pack default]: at most 5 tiles, 4 sections of up to 3 charts, 6 charts and 1 table in all; the
  rest goes under More detail.
- A widget with `metric` is held to that wiki metric's definition.

## Pick the chart by the question

Pick the type by the question the chart answers (over time: `line`; which is largest: ranked `hbar`; what added
and took away: `waterfall`; one number against a target: `bullet`). The full table with every type's fields:
`references/guide-charts.md`.

Rules behind the table, the palette and the format strings: `references/method.md` and
`references/chart-types.md`.

## Run it

```bash
python3 scripts/build_dashboard.py --spec dashboard.json --out out/dash [--redash] [--theme theme.json]
python3 scripts/build_dashboard.py --from-skill path/to/skill-output --out out/dash [--redash] [--source-data path/to/skill-input]
python3 scripts/palette_check.py --theme theme.json --json     # check a brand palette first
```

Output: `out/dash/dashboard.html`, one self-contained file; `--from-skill` also writes an editable
`dashboard.json` and `data/`. Presets turn anything the folder
lacks into a "Not assessed" tile or panel. What each preset draws, what `--source-data` adds and the
stale-figures warning: `references/guide-run.md`.

## Checks that verify the recommendation

Reconcile at least one filtered result and one rollup to definitions and source rows, including zero and unknown cases. Match the dashboard to the actual decision and confirm the review has an owner and a record of next actions.

## Check it before sending

Open the HTML at 1440 px and 390 px, light and dark: findings, axis units, no clipped labels, Table button,
keyboard tooltips, filters and Clear filters, print preview, and the page with JavaScript off. The full list:
`references/guide-run.md`.

## Redash route

`--redash` adds `redash_export/` beside the HTML. The user replaces each query's SQL, then runs
`python3 push_to_redash.py --data-source-id N` (dry run) and adds `--execute` with `REDASH_URL`
and `REDASH_API_KEY` set. Not tried on a live Redash; details in `references/guide-run.md`.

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

## References

- `references/guide-spec.md`: the full spec. Load before writing a spec or when validation fails.
- `references/guide-charts.md`: the chart-by-question table. Load when picking chart types.
- `references/guide-run.md`: presets, `--source-data`, full checks, Redash export. Load after a run.
- `references/guide-lenses.md`: usage-based pricing, monthly plans, one-quarter teams. Load when one fits.
- `references/method.md`: chart rules, palette rules, format strings, caps.
  Load before choosing colours or formats.
- `references/chart-types.md`: every widget type, its fields and its Redash mapping.
  Load when setting a widget's fields.
- `references/design.md`: the visual direction and the tokens.
  Load before a theme change.
- `references/sources.md`: Redash (BSD-2-Clause), d3 (ISC), Machado 2009, OKLab, WCAG and design sources.
  Load when citing.
- `references/metric_specs.json`: metrics a widget's `metric` can name; `references/decision-memo.md`: for a
  decision question; `references/wiki-pages.json`: data for `scripts/wiki.py`.
- `templates/dashboard.json`, `templates/theme.json`: a full spec and a theme override.

## Answering a decision question

When asked for a decision or a memo rather than a run, follow [the decision memo guide](references/decision-memo.md): the decision first, at most three actions ranked by harm and dependency with the first clearing what blocks the decision, one owner, deliverable and due date for each, and one outcome check after the decision (eligible population, baseline, review date).
