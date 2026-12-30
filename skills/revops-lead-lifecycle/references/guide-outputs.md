# Lead lifecycle: outputs in full

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What each output file in the report folder holds and what to summarise in chat, moved verbatim from SKILL.md.

## Outputs

`lead-lifecycle-report/`: `report.md`, `findings.csv` (id, check, severity, subject, metric, definition,
evidence, threshold), `lead_timing.csv` (one row per routable lead with both clocks and verdicts),
`rep_balance.csv` (all tiers, then expected, ratio and verdict per lead tier), `sdr_handoffs.csv` (with meetings), `routing_check.csv` (with a spec),
`stage_conversion.csv` (MQL->SAL, SAL->SQL and SQL->SQO by source, on cohorts whose window has closed;
`dated_before` and `not_passed_dated_before` count leads whose later stage is dated first),
`routing_spec_draft.md` (the wiki template filled from the data; blanks are `___`) and
`lead_lifecycle_summary.json` (metrics with numerator and denominator, definitions, `checks` by finding type).
CSV text cells starting with `=`, `+`, `-`, `@`, a tab or CR get a leading `'`.

Summarise in chat: hand-raiser speed against the SLA, unassigned and misrouted leads, MQL acceptance and
day-10 coverage, the distribution problem, handoff conversion, then what is not assessed and why.
