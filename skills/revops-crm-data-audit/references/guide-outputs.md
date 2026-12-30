# CRM data audit: outputs in full

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What each output file in the audit folder holds, moved verbatim from SKILL.md.

## Outputs

Hand back the `data-audit/` folder and a summary in chat:

1. **Scorecard** (`report.md`): overall share of records with no issues, the pipeline-weighted
   score, the five measured dimensions (completeness, uniqueness, validity, timeliness,
   integrity), accuracy and usage when their inputs exist, the share of checks that ran per
   object, and every check not assessed with why. Scores are "indicative only" when under half the
   checks ran or fewer than 30 records were scored. It also has the duplicate record rate per object
   (surplus copies: records in a group minus one survivor, over all records; and the same rate for
   records created in the last 30 days) and the share of open deals in each stage with every
   required field filled.
2. **Issues** (`issues.csv`): record ID, object, check, dimension, severity, amount at risk,
   owner, detail. Emails show only the domain.
3. **Fix plan** (`fix_plan.csv`): ranked by open amount × stage weight ÷ effort, each with an
   owner and a success measure ("duplicate accounts: 84 → under 10").
4. **Prevention rules** (`prevention_rules.md`): validation and duplicate rules, fields required
   at each stage, scheduled sweeps (push counter, auto-close of early-stage deals with a manager
   override and a warning first on later stages), field owners. The past-close-date rule (OPP-001)
   fires only on a new deal or a changed close date, so old records stay editable.
5. **Data dictionary draft** (`data_dictionary_draft.csv`): one row per field, to finish by hand.
   Template: `references/data-dictionary-template.csv`.
6. **Merge proposals** (`merge_proposals.csv`) and **rollback** (`merge_rollback.csv`): survivor,
   records to merge, reason, per-field match evidence and a confidence label, and every original value
   a merge would change, by record ID. The rollback uses your export's own headers; a moved contact
   role has no ID of its own, so `linked_key` names the row, and `masked` marks the cells to restore from
   the original export.
7. **Archive proposals** (`archive_proposals.csv`): contacts with no activity for a year, masked.
8. **Summary** (`audit_summary.json`): the numbers behind the report, and the change since the
   previous run when `--previous` is given.
   With governance inputs, the report adds a **CRM governance** section (description coverage, fields that
   repeat a meaning, catch-all picklists, automation failure rate per automation, failing and idle
   automations, untested changes, departed owners, stages with requirements) and the summary adds
   `field_governance`, `automation_health` and `stage_requirements`. These findings are about set-up, not
   records, so they don't change the scores.
9. **Reviewed earlier** (`reviewed_earlier.csv` and a report section, only with `--decisions`): findings
   the user already settled.
10. **Recommendations**: at most 3 "this week", the rest "this quarter". Each has what, why (the
   finding), expected effect as a direction or range (never an invented number), owner, effort
   (S/M/L) and the measure that shows it worked. Mark policy changes as decisions for the user.
