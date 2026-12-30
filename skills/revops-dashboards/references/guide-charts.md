# Dashboards guide: picking the chart

The full question-to-chart-type table with each type's fields, moved from SKILL.md. Paths in backticks are relative to the skill folder.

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
