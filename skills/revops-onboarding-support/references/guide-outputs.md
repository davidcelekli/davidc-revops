# Onboarding and support: outputs and examples

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every output file with its columns, the chat summary, and the worked examples, moved verbatim from SKILL.md.

## Outputs

`onboarding-support-report/`: `report.md`; `findings.csv` (severity, check, subject, metric, value, threshold,
threshold_source, evidence, definition, wiki link); `provisioning.csv` (per deal: start reference, due date,
time to provision, status); `onboarding.csv` (per new customer: kickoff, success plan, time to value, duration,
status, checks); `handoff.csv` (required, filled, missing fields, CSM before close); `support_tiers.csv`
(clients, revenue, tickets and their shares, tickets per account and per 10k ARR, FRT median and p90,
compliance); `support_monthly.csv`; `sla_breaches.csv` (due time, first human reply, hours late, auto reply
first, escalate); `ticket_features.csv` (account, month end, tickets, open tickets, breaches: for
`revops-renewals`); `onboarding_support_summary.json`. CSV text cells starting with `=`, `+`, `-`, `@`, tab or
CR get a leading `'`.

Summarise in chat: won deals with no provisioning (with owners), enterprise breaches to escalate, customers past
their first-value date, tiers below the SLA goal or flooding the queue, incomplete handoffs, then the notes.

## Examples

- `examples/data/`: invented sample from `tools/make_onboarding_support_data.py` (planted problems and decoys
  are listed in its docstring); `examples/output/`: the full run; `examples/prep/`: the prep run.
