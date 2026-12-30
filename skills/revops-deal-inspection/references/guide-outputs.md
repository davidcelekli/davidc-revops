# Deal inspection: outputs and the wiki pages behind them

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What each output file holds, the call sheet format, and the wiki pages the skill is grounded in, moved verbatim from SKILL.md.

## Outputs

Hand back the `deal-inspection/` folder and a summary in chat:

1. **`report.md`**: the findings, the stated vs evidenced table per owner, commit deals the evidence
   doesn't support (with why), the call-to-call bridge and closed won deals without signed paper.
2. **`deals.csv`**: per deal, its stated and evidenced stage and category, the gap, `why_not_commit`,
   `next_stage_blocked_by`, buyer people count, days since buyer words, and flags.
3. **`criteria.csv`**: every criterion per deal, with status, how it was decided (reader, keyword,
   none), the quote, the evidence item and its date.
4. **`rollup.csv`**: stated vs evidenced commit and best case per owner and in total.
5. **`reconciliation.csv`**: the commit bridge, one named move per deal.
6. **`proposals.csv`**: suggested stage and category changes for a person to approve. Never written to
   a CRM.
7. **`asks.json`**: what the reader should read next.
8. **`deal_inspection_summary.json`**: findings with id, severity, metric, definition, value, threshold,
   source and the deals behind each.

**The call sheet**, per deal under question: the stated category, what the evidence supports, the one
question that settles it (from `next_stage_blocked_by` or `why_not_commit`), and who should answer. At
most 10 deals, largest first. Then the commit bridge in one table. Close with process fixes that
repeat across deals (for example "commit needs a named signer field"), each with an owner and the
measure that shows it worked.

## Grounded in

- Sales: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/sales.md
- Stage requirements not enforced: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unenforced-stage-requirements.md
- Forecast without category rules: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/forecast-without-category-rules.md
- Forecast bias: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/forecast-bias.md
- Single-threaded deals: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/single-threaded-deals.md
- Forecast call on stale data: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/forecast-call-on-stale-data.md
