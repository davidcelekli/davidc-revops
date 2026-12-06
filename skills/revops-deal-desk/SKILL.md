---
name: revops-deal-desk
description: "Check SaaS deals against price book and approval rules, find discount leakage and booked-vs-billed gaps, and propose an approval matrix and deal desk process. Read-only. Use for discount audits, approvals or billing reconciliation."
---

# RevOps deal desk

Answer three questions from a company's own deals: are deals priced and approved by the rules,
where is margin given away, and does what was booked match what was billed? Then propose the
rules and process that stop it recurring.

The skill reads files and the public pricing page. It never edits the CRM, quoting tool or
billing system, and never contacts a customer. **It isn't legal, tax or accounting advice:**
every exception is "possible" until finance confirms it, and revenue recognition (ASC 606),
contract interpretation and any re-billing belong to the client's controller, auditor or lawyer.

## When to use / when not

| Situation | Use |
|---|---|
| "Are reps over-discounting?", "design our approval matrix", "do we need a deal desk?" | this skill |
| "Does billing match our contracts?", "are we missing uplifts?" | this skill (with an invoice export) |
| Setting list prices or packaging from scratch | a pricing skill |
| Forecast, coverage, deal risk | `revops-pipeline-forecast` |
| Messy CRM data in general | `revops-data-audit` |

## Inputs

| Input | Needed? | Notes |
|---|---|---|
| Price book (CSV/XLSX) or pricing page | Required | Product, unit, list price. If only a pricing page exists, read it and build the price book file first; confirm it with the user. |
| Deals export (CSV/XLSX) | Required | One row per deal line: deal ID, account, rep, status (read as won, lost or open), close date, product, quantity, list price, net price and/or discount % (or a fraction), term ("36", "36 months", "3 years"), payment terms, contract start, uplift %, non-standard terms, approver, discount reason. Optional: discount expiry date (`discount_expiry`, `discount_end_date` or `promo_end_date`). |
| Approval policy (JSON) | Optional | Without one, the script uses default tiers **and** shows what happens in practice, so you can propose a policy. |
| Invoice export (CSV/XLSX) | Optional | Deal ID, period start, period end (if known), amount. Enables booked-vs-billed reconciliation; without a deal ID column it is "not assessed". |
| Amendments (CSV/XLSX) | Optional | Deal ID, effective date, annual change. Adjusts the expected billing from the effective date. |
| Approval timestamps | Optional | `requested_at`, `approved_at` columns enable approval cycle time. |

Non-standard terms go in one field, separated by `;`, e.g. `free_months:2;opt_out;mfn` (case and
spaces don't matter). Column names are matched loosely; if a required one is missing, ask for it
by name. Header-only templates: `templates/deals.csv`, `templates/price_book.csv`,
`templates/invoices.csv`, `templates/amendments.csv`.

## Workflow

1. **Check the files.** The report's "Data check" section lists rows, deals, date range, missing
   columns, unreadable values and the date order it detected. Also check products not in the price
   book and whether status covers lost deals. Say which analyses are "not assessed" (no approver
   column, no lost deals, no invoice deal ID). Under 30 won deals everything is "indicative only".
2. **Confirm the policy.** If the user has one, write it to `policy.json` (see
   `references/method.md`). If not, run with defaults and treat the approval matrix as a proposal.
   Ask for the fiscal year start month if it isn't January.
3. **Run the checks:**
   ```bash
   python3 scripts/deal_check.py --deals deals.csv --price-book price_book.csv \
     [--invoices invoices.csv] [--amendments amendments.csv] [--policy policy.json] \
     [--as-of YYYY-MM-DD] --out deal-desk-report/
   ```
4. **Read the report critically before writing anything:**
   - Under-approved deals: confirm the approver field means what you think it does. Some CRMs
     store who *requested* approval. "Approver not recognised" means a name or title the script
     can't rank: add it to `approver_rank` in the policy and re-run.
   - Rep outliers: compare against their segment and deal size before calling it a behaviour
     problem. Enterprise reps discount more for real reasons.
   - Discounts clustered just under an approval line: look at those deals before calling it
     gaming. A published price point can sit there for a good reason.
   - Effective discount: free months count as months with no revenue. When that rate reaches a
     higher tier than the headline discount, it sets the approver, and the finding names both rates.
   - Exceptions granted again and again: a term on a fifth or more of won deals is policy in
     practice. Ask whether to make it a standard option with rules, or stop granting it.
   - Win rate by discount band is confounded: bigger and more competitive deals get bigger
     discounts. Never present it as "discounts win deals" or "discounts don't work".
   - Reconciliation: "possible leakage" can still be a legitimate amendment or a credit note
     that isn't in the export. Ask for amendments (and pass them with `--amendments`) and credit
     notes before totalling anything for leadership. A late billing start of 90 days or less is a
     timing difference until the service start date is checked.
5. **Design the fix**, using `references/method.md`:
   - an approval matrix (discount tiers plus terms that always escalate);
   - a give-get list and reason codes;
   - an end-of-quarter guardrail if discounts spike late;
   - deal desk scope, intake checklist and service levels (same-day response, standard decisions
     within 1 business day, complex within 2; report median and 90th percentile).
   If the company has very little negotiation, offer Atlassian's model too: public prices and no
   one-off discounts.
6. **Write the recommendations** (format below) from the report's candidates plus what you found
   in step 4.

## Outputs

Hand back the `deal-desk-report/` folder and a summary in chat:

1. **Per-deal rule check** (`deal_checks.csv`): rules broken, required vs recorded approver,
   reason code, worst severity.
2. **Discount report**: weighted and median discount, bands, by rep, segment and product, by week
   of quarter and the last-two-weeks effect, round-number share, discounts bunched just under each
   approval line, exceptions granted again and again (overall and by segment), how much of the
   variation size and term explain, win rate by band (open deals left out) with the confounding
   caveat, and the break-even arithmetic. Per deal: effective discount with free months, and
   discounts with no expiry date.
3. **Approval practice vs proposed matrix**: discount ranges each approver actually signs, then the
   proposed tiers and escalation rules, every threshold labelled as a default.
4. **Give-get list and reason codes.**
5. **Reconciliation exceptions** (`reconciliation_exceptions.csv`), ranked by dollars, each
   labelled possible leakage, possible timing difference or possible overbilling (customer risk).
6. **Deal desk process note**: whether they need one yet (signal: frequent order-form errors and
   approval delays, not company size), who owns it, intake checklist, service levels, metrics.
7. **Recommendations**: at most 3 "this week", the rest "this quarter". Each has what, why (the
   finding), expected effect as a direction or range (never an invented number), owner, effort
   (S/M/L) and the measure that shows it worked. Mark policy changes as decisions for the user.

## Rules

- Price against the price book, not the list price on the quote, so a stale list price can't hide
  a discount.
- A recorded discount that disagrees with list and net prices is a finding, not a rounding issue.
- Label every threshold with its source (`references/method.md`). Never quote vendor leakage
  percentages as benchmarks.
- Keep customer names and amounts inside the report folder; no uploads without the user's go-ahead.

## Anti-patterns

- Calling every flagged deal a policy breach before checking what the approver field records.
- Totalling "possible leakage" into a headline without finance confirming exceptions.
- A ten-level approval chain. Sequential approvals are the main cause of slow deals; route
  pricing and legal in parallel.
- Banning discounts outright in a company whose buyers expect to negotiate. Trade them for
  something instead.

## References

- `references/method.md`: checks, default thresholds, policy file format, process design.
- `references/sources.md`: the research behind each default, with links.
