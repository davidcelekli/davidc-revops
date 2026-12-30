# Deal desk: outputs and the wiki pages behind them

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What each output file and report section holds, the currency rule for CSVs, the recommendation format, and the wiki pages the skill is grounded in, moved verbatim from SKILL.md.

## Outputs

Hand back the `deal-desk-report/` folder and a summary in chat:

1. **Per-deal rule check** (`deal_checks.csv`): rules broken, required vs recorded approver,
   reason code, worst severity. Includes non-standard terms or custom lines with no approval,
   approvals dated after close and uplifts below the standard.
2. **Discount report**: weighted and median discount, bands, by rep, segment and product, by week
   of quarter and the last-two-weeks effect (rep, segment and week value-weighted with the median, the simple
   mean per deal beside it and labelled), round-number share, discounts bunched just under each
   approval line, exceptions granted again and again (overall and by segment), how much of the
   variation size and term explain, win rate by band (open deals left out) with the confounding
   caveat, and the break-even arithmetic. Per deal: effective discount with free months, and
   discounts with no expiry date.
3. **Approval practice vs proposed matrix**: discount ranges each approver actually signs, then the
   proposed tiers and escalation rules, every threshold labelled as a default.
4. **Give-get list and reason codes.**
5. **Reconciliation exceptions** (`reconciliation_exceptions.csv`), ranked by dollars, each
   labelled possible leakage, possible timing difference or possible overbilling (customer risk);
   usage billed in arrears is a separate "not assessed" row that no total includes.
   **Price realization** (`realization.csv`): net as a share of list, weighted by deal value, by
   quarter, segment and rep.
6. **Deal process** (only with the optional inputs): `procurement_deals.csv` (contract and security
   review cycle times, redline rounds, late reviews), `early_discounts.csv` (stage of the first
   discount), `quote_checks.csv` (won deals with no quote, quotes with no opportunity, quote vs
   signed order), `approval_turnaround.csv` (business hours vs service level) and
   `discount_by_band.csv`, each with its summary key and report section.
   **Wiki metrics:** `non_standard_deals.csv` (always: each won deal, its non-standard types, whether every
   approval came before signature), `quote_turnaround.csv` and `quote_integrity_exceptions.csv` (with
   `--quotes`) and `booking_checks.csv` (with `--booking-checks`). Summary keys `non_standard_share`,
   `quote_turnaround`, `quote_data_integrity`, `booking_accuracy`.
7. **Deal desk process note**: whether they need one yet (signal: frequent order-form errors and
   approval delays, not company size), who owns it, intake checklist, service levels, metrics.
Every CSV row carries its `currency` as a last column (`deal_checks.csv` also `source_currency`, the
currency in the file before any `fx_rates` conversion). When won deals come in more than one currency
and no rates are given, the summary's single figures (weighted discount, overall realization, leakage
totals) are `null` and the per-currency figures sit next to them; say so rather than adding them up.

8. **Recommendations**: at most 3 "this week", the rest "this quarter". Each has what, why (the
   finding), expected effect as a direction or range (never an invented number), owner, effort
   (S/M/L) and the measure that shows it worked. Mark policy changes as decisions for the user.

## Grounded in

- Deal desk: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/deal-desk.md
- Discount approval matrix: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/discount-approval-matrix.md
- Procurement and security review: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/procurement-security-review.md
- Billing and collections: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/billing-collections.md
- Usage delivered but not billed: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unbilled-usage.md
- Side terms agreed outside the deal desk: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/side-terms-outside-deal-desk.md
