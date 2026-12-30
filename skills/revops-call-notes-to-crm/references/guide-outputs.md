# Call notes to CRM: outputs, statuses and grounding

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

This holds the full description of every output file, the spreadsheet-formula escaping, the statuses, and the wiki pages the rules are grounded in, moved verbatim from SKILL.md.

## Outputs

- **`report.md`**:
  - Per call, each field's value now, the recommendation, its status and the quote.
  - Held-back values and why, lines that read like instructions, and fields with no CRM field.
  - Questions still open.
- **`changes.proposed.json`**: the changes to approve, with `before`, `after`, `crm_field`,
  `kind` (fill a blank or replace a value), `quote`, `needs_confirmation` on a skipped or backward
  stage move, and a digest.
- **`recommendations.csv`**: every row of the report, one per field.
- **`asks.json`**: the questions for you.
- **`objections.csv`**: what the buyer pushed back on (price, timing, authority,
  competitor/vendor, trust, need), with the sentence. **`call_outcomes.json`**: the outcome per
  call when `call_outcomes` is set, plus each call's objections. Neither is a CRM field, and
  neither ever reaches `changes.proposed.json` or the CRM import.
- **`summary.json`**: counts, stages and columns used, plus an `email` object when emails were read.
- **`attachments/`**: saved email attachments, when there are any.

In `recommendations.csv` and `objections.csv`, a cell that starts with `=`, `+`, `-`, `@` (or their full-width forms), a tab
or a line break gets a leading `'`, so a spreadsheet shows it instead of running it. The JSON files, the
rollback and the CRM import keep every value exactly.

Statuses:
- **Update**: the call states it.
- **Check**: a person should confirm it.
- **No change**: the record already says so.
- **Held back**: the quote doesn't support it, or the record is already won or lost.

## Grounded in

The pipeline rules and the Amount definition come from these RevOps wiki pages (copied into the skill's rules,
which don't read the wiki when they run; sources in `references/sources.md`):

- [Validation rule and stage-gate catalogue](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/validation-rule-catalogue.md)
- [Opportunity stage definitions](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/opportunity-stage-definitions.md)
- [GTM data dictionary](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/gtm-data-dictionary.md)
- [Systems](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/systems.md)
- [Stale pipeline](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-pipeline.md)
- [Agent workflows without an owner](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/agent-workflows-without-an-owner.md)
