# Redash export: Pipeline and forecast

Written by the revops-dashboards skill. Nothing here has been sent anywhere.

## What's here

- `dashboard.json`: the dashboard name, tags and widgets, each with its position on Redash's 12-column grid.
- `queries/`: one query per data file. The SQL is a placeholder: a comment, the column list and a
  `SELECT` that returns no rows.
- `visualizations/`: one per chart, naming its query by file key.
- `push_to_redash.py`: creates the queries, visualizations, dashboard and widgets through the Redash API.

- `queries/forecast-range.json`: built from `data/forecast_range.csv`
- `queries/pipeline-waterfall.json`: built from `data/pipeline_waterfall.csv`
- `queries/coverage.json`: built from `data/coverage.csv`
- `queries/aging.json`: built from `data/aging.csv`
- `queries/rep-bias.json`: built from `data/rep_bias.csv`
- `queries/deal-risks.json`: built from `data/deal_risks.csv`
- `queries/stage-funnel.json`: built from `data/stage_funnel.csv`
- `queries/pipeline-by-source.json`: built from `data/pipeline_by_source.csv`
- `queries/losses-overall.json`: built from `data/losses_overall.csv`
- `queries/time-to-win.json`: built from `data/time_to_win.csv`
- `queries/win-rate-by-source.json`: built from `data/win_rate_by_source.csv`
- `queries/win-rates.json`: built from `data/win_rates.csv`
- `queries/more-measures.json`: built from `data/more_measures.csv`

## Steps

1. Open each file in `queries/` and replace the SQL with a query against your warehouse that returns
   the listed columns, with the same names. Dashboard filters used on the HTML page: owner, group. In Redash,
   alias a filter column as `"name::filter"` to get the same control.
2. Find the id of the Redash data source the queries should run on (Settings > Data Sources; the id is in the URL).
3. Set `REDASH_URL` (for example `https://redash.example.com`) and `REDASH_API_KEY` (your user API key,
   from your Redash profile). Keep the key out of shell history and files.
4. Dry run, which only prints the calls it would make:
   `python3 push_to_redash.py --data-source-id 1`
5. Create everything: `python3 push_to_redash.py --data-source-id 1 --execute`. The script prints the
   new dashboard's URL. Run the queries in Redash once so the visualizations have results.

The script needs HTTPS (`--allow-http` for a local test server), sends the key only in the
`Authorization` header and only to `REDASH_URL`'s host, never follows a redirect and never prints the
key. It refuses queries that still hold the placeholder SQL unless `--allow-placeholders`. Re-running it
creates a second copy; delete the first in Redash. Redash creates queries as drafts: publish each one
from its page if others should find it in the query list. Rebuilding with `--redash` refuses to replace
SQL you edited here unless you pass `--force`.

## Where Redash differs from the HTML page

- Bookings, 2026-Q4 so far (kpi): HTML only. KPI tiles (value, target, gap, pace) are drawn by the skill; in Redash use a counter with a target column.
- Pipeline coverage, 2027-Q1 (kpi): HTML only. KPI tiles (value, target, gap, pace) are drawn by the skill; in Redash use a counter with a target column.
- Win rate (kpi): HTML only. KPI tiles (value, target, gap, pace) are drawn by the skill; in Redash use a counter with a target column.
- Forecast, 2026-Q4 (kpi): HTML only. KPI tiles (value, target, gap, pace) are drawn by the skill; in Redash use a counter with a target column.
- Slipped deals (out of their quarter) (kpi): HTML only. KPI tiles (value, target, gap, pace) are drawn by the skill; in Redash use a counter with a target column.
- 2026-Q4 bookings against the usual pace: $1.2m so far (pacing): HTML only. Revenue pacing (history-based expected pace, projection and tier lines) has no Redash chart; it is computed by the skill. Redash's closest is a line chart of cumulative bookings by day.
- The model expects $4.7m for 2026-Q4, inside the reps' range (range): Redash has no range chart: low, point and high are drawn as three column series.
- Pipeline closing in 2026-Q4 fell from $7.6m to $5.0m since 2026-10-05 (waterfall): Redash has no waterfall chart: this shows each step as a column. Return step, amount.
- Open pipeline covers 1.7x of 2026-Q4's target; 2027-Q1 has 0.4x (bullet): Redash has no bullet chart: value and target are drawn as two column series.
- Number formats are numeral.js patterns; the pack's `x` multiple suffix is dropped.
- Each query carries typed parameters for the page's filters its columns include: a multi-value enum (every value
  selected, like "All") for a select filter and a date-range for a date filter; never free text.
- These payload shapes follow Redash's source (models and handlers); they have not been tested against a live Redash.
