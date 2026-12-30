# Marketing performance guide: outputs, examples and lenses

The full output list, the chat summary order, the worked examples and the lenses table, moved from SKILL.md. Paths in backticks are relative to the skill folder.

## Outputs

`marketing-report/`: `report.md`, `marketing_summary.json` (every finding with id, severity, metric, definition,
value, threshold, threshold source, evidence rows and wiki links; plus the figures behind each section),
`sourced_pipeline.csv` (grain all, quarter, segment), `channels.csv`, `attribution.csv` (by channel and campaign:
influenced, first touch, last touch, linear), `mql_acceptance.csv` (all, quarter, month, channel),
`unit_economics.csv` (gross margin, lifetime value, LTV:CAC, magic number), `cac_payback.csv` (quarter, trailing, segment, channel), `credit_changes.csv` (every sourced-by event, flagged or
not, with its evidence row) and `plg.csv`. CSV text cells starting with `=`, `+`, `-`, `@`, a tab or a carriage
return get a leading `'`.

Summarise in chat: credit changed after creation (closed-won first), the source-field problems, the channel
ranking against lead count, MQL acceptance and the rejection trigger, payback by segment against target, the
product-led gaps, then what was not assessed and why.

## Examples

A full run on simulated data (every company and number simulated; `.example` domains only):

- `examples/data/`: the inputs and `config.json`, written by `tools/make_marketing_performance_data.py`. Its
  docstring lists every planted problem and every look-alike that must not be flagged.
- `examples/report/`: the run's outputs. The findings include a closed-won deal whose sourced-by moved from SDR to
  Marketing 40 days after creation, paid social bringing the most leads and ranking last on the index, a rejection
  share above 30% from July, and SMB payback of 17 months against a 12-month target; enterprise at 20 months stays
  within its 24-month target and is not flagged.
- `examples/prep/`: the prep run on the same files.

## Lenses (detected from the data, or set in the config)

| Lens | How it is detected | What changes |
|---|---|---|
| Sales-led | no sign-ups file | product-led section skipped |
| Product-led or hybrid | a sign-ups file (`motion`: plg when product sources half the pipeline, else hybrid) | free-to-paid on mature cohorts, PQA to opportunity with share contacted, new business at paying accounts |
| Entry model | `entry_model` | free-to-paid compared with the band for freemium, freemium with sales assist or free trial; card-required and developer products get their own note |
| Segment (SMB, mid-market, enterprise) | the `segment` column on opportunities and spend | payback targets 12 / 18 / 24 months; sourced share by segment |
| Early stage | `stage: early` | the report notes that large-enterprise spend benchmarks don't apply |
| Usage-based | none: give the committed annual value as the amount | CAC and payback read the amount as new ARR; a pay-as-you-go deal with no commitment has no new ARR at signing, so say so beside the payback |
| Partner channel | sourced-by "partner" and a channel such as "Partner referral" | partner-sourced and partner-influenced stay apart (sourced vs influenced) |

