# Win/loss: outputs

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every output file with what it holds, the CSV safety rule and the order of the chat summary, moved verbatim from SKILL.md.

## Outputs

`win-loss-report/`:
- `report.md`: findings, win rate (narrow, broad, by segment and type), loss reason quality, where losses happen,
  competitors, reasons over time, why we win, battlecards, interviews vs CRM, lost deals to revisit, lenses, data
  notes, not assessed
- `win_rates.csv` (all, segment, type, owner)
- `loss_reasons.csv`
- `lost_deals.csv` (every loss: categories, stage lost at and its source, stage fit, competitors)
- `losses_by_stage.csv`
- `reason_trend.csv`
- `competitors.csv` (rate, interval, earlier vs recent, battlecard status)
- `content_usage.csv` (with the enablement files: deal-level use per competitor beside its win rate, library coverage,
  rep reach by tenure). Never say the content caused a win rate.
- `win_reasons.csv`
- `interviews_compare.csv` (with `--interviews`: both reasons kept)
- `revival.csv` (every lost deal of the last 24 months: status, revisit date and the rule behind it, rank for due deals,
  the newer opportunity if the account came back, an owner-left note)
- `job_changes.csv` (with `--job-changes`: each move's status and the buying history of the account it left)
- `win_loss_summary.json` (`findings`, each with id, severity, metric, definition, value, threshold, source and
  evidence)

CSV text cells starting with `=`, `+`, `-` or `@` (or their full-width forms), a tab or a carriage return get a
leading `'`.

Summarise in chat in this order:
1. The win rate with its definition.
2. Loss reason quality and the truth rate.
3. Where losses happen and the competitors that beat you, with n.
4. Reason shifts and stale battlecards.
5. Lost deals to revisit: how many are due, the top few by rank, the return rate, and champion moves that are due.
6. Anything the user must map or supply.
