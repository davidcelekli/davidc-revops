# Dashboards guide: running, checking and the Redash export

The full Run it, Check it before sending and Redash route sections moved from SKILL.md: outputs, what each preset draws, the pre-send checks and the export details. Paths in backticks are relative to the skill folder.

## About this skill

Turn a company's own revenue data into a dashboard a CRO or CFO can read in five minutes: each
chart leads with its finding, every number has a table behind it, and the page works offline as
one HTML file. Optionally write a Redash export (queries, visualizations, layout and a push
script) so the same dashboard can live in the company's BI tool.

The skill reads files and writes files. It never calls the network; the push script it writes
is run by the user, with their own key, and does a dry run unless told `--execute`.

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
