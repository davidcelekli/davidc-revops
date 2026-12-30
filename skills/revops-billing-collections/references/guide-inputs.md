# Billing and collections: inputs and the prep run

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The full input table, how columns and dates are read, and the prep run that proposes a config, moved verbatim from SKILL.md.

## Inputs

| Input | Needed? | Notes |
|---|---|---|
| Invoices (CSV/XLSX) | Required | invoice_id, invoice_date, amount. Read when present: account, contract_id, deal_id, due_date (else the contract's terms, else net 30, marked "computed"), period_start/period_end (the service period), currency, status (paid, open, void, failed, disputed, written off), type (credit notes, or negative amounts, net against the invoice they name in `credits_invoice_id`), charge_type (recurring/subscription/commitment, usage/overage, one-time/services), payment_method, paid_date, amount_paid, units, unit_rate, owner, last_chase_date, dispute, notes. |
| Payments | Optional | invoice_id, payment_date, amount; payment_id dedupes repeats. When given, an invoice's balance comes from its payments. |
| Contracts | Optional | contract_id, account, start_date, end_date or term_months, annual_value, billing_frequency (monthly, quarterly, annual, upfront), billing_timing (advance or arrears), payment_terms (net 30...), currency, cancellable, deal_id. Usage contracts: commitment, commitment_period (term, annual or monthly: the period the commitment covers and resets), unit_rate (value of a unit against the commitment), overage_rate, rollover, pricing_model. Needed for usage billing, burn, schedules and RPO inputs. |
| Usage | Optional | contract_id (or account), month, quantity; metric; usage_id dedupes. Rows for one month are summed. |
| Deals (won) | Optional | deal_id, account, close_date, amount, currency, status (only won rows are read), type (new, expansion, renewal), start_date, contract_id. |
| Chases | Optional | invoice_id, date, action, owner: the collections log (emails, calls, dunning steps). |
| Finance | Optional | month, revenue, deferred_revenue, deferred_revenue_12m (the part due as revenue within 12 months, for cRPO), unbilled_receivables, currency: finance's own monthly figures, used only to check billings against them. |
| Config (JSON) | Optional | thresholds, `timezone`, `fiscal_year_start_month`, `bookings_basis`, `columns`, `names`. Defaults in `templates/config.json`; every key in `references/method.md`. `date_order` (`dmy` or `mdy`) when a data note says the day/month order is assumed or can't be decided. |
| Company profile (`--profile`, JSON) | Optional | The audit's `profile.json` (`segments`: size, motion, pricing model, offering, deal complexity, data sensitivity, market focus; an axis left out is not guessed). `report.md` then opens with "For a company like this": the wiki's lines for those segments on what this run found, the closest worked case with why it applies and what differs, and what was adapted (also in `profile_tailoring.json`). It picks and orders wiki text: adapt the wording to the company yourself and never call it an exact fit. |

Header-only templates for every file are in `templates/`. Column names are matched loosely
(`issue_date`, `invoice_date` and `date` all work). Dates may be ISO, US, day-first, text, or
timestamps; a timestamp with an offset is read as a date in the config's `timezone` (default UTC,
as billing tools report).

## Your names: the prep run

Before the first run on a new export, run prep. It reads the files, analyses nothing, and proposes a
config in the team's own words:

```bash
python3 scripts/billing_collections.py --prep --invoices invoices.csv [--contracts ...] --out prep/
```

Read "To confirm" in `prep/prep.md` and ask the user every line in one message: status, charge type
and payment method values the skill doesn't know, billing frequencies and commitment periods, which
deal statuses mean won, whether deal amounts are total or annual value (`bookings_basis`), and the
time zone finance closes the books in. Save the answers as a config and run with `--config`.
`columns` maps a header to a field; `names` renames the standard flag names in `report.md` only.
