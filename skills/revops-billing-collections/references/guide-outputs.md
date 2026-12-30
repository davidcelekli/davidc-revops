# Billing and collections: outputs

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every output file with its columns, and what to summarise in chat, moved verbatim from SKILL.md.

## Outputs

`billing-report/`: `report.md`, `findings.csv` (id, kind, subject, currency, amount, evidence, definition,
source), `ar_ageing.csv`, `dso.csv`, `usage_billing.csv`, `commitment_burn.csv`, `contract_billing.csv`,
`first_invoice.csv`, `bookings_billings_revenue.csv` (`grain` month or quarter), `rpo_inputs.csv`, `rpo.csv` (`delivered_not_billed` and `invoices_not_counted` beside the figure), `price_changes.csv` (with a price change in the config), and
`billing_summary.json` (findings, counts, ageing totals and flagged ids, DSO latest with verdict, usage
rate, burn, schedule, double billing, first invoice, reconciliation gaps, RPO input totals, data notes).
CSVs written only when their section has rows. Text cells that a spreadsheet would run as a formula get
a leading `'`. Amounts are never summed across currencies.

Summarise in chat: unbilled and underbilled usage with the rate, overdue invoices nobody chases or owns,
won deals not invoiced and schedules short, double billing, then DSO with its method and the benchmark's
caveat, commitment burn hand-offs, and reconciliation gaps for finance.
