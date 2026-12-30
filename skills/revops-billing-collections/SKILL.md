---
name: revops-billing-collections
description: "Reads invoices, payments, contracts, usage and won deals: AR ageing, DSO vs a benchmark, unchased overdue invoices, unbilled usage at contract rates, commitment burn, billed vs scheduled, time to first invoice, bookings/billings/revenue, RPO inputs. Read-only. Use for invoice-to-cash reviews."
---

# RevOps billing and collections

Answer four questions from billing data: is everything sold billed, is usage billed at the contract rates,
is the cash collected, and do bookings, billings and revenue tie out? Every finding carries its definition,
source and evidence. Read-only, and **it isn't accounting advice:** finance and the auditors decide every treatment.

## Look it up in the wiki first

Do this before you analyse data, build your own method, define a metric, explain a problem or recommend a fix,
whether you run this skill's script or do the work yourself. From this skill's folder:

```bash
python3 scripts/wiki.py ask "<the question as the user put it>" --also "<rewrite>" --also "<rewrite>"
```

Give two or three rewrites that name what the question is about in the wiki's terms: the metric, the process or
area, the failure mode or the template. A question rarely uses the words of the page that answers it, and the
rewrites are what find that page. It searches the RevOps wiki on this computer (nothing is sent anywhere) and prints
what the best pages say: definition, formula, benchmarks, checks and fixes, and the section that best matches the
question, with sources, then further pages (each with its best-matching section) and the metrics that signal the top
failure mode and prove its fix. Then `python3 scripts/wiki.py read <page> --section <section>` prints that section of
any other page it lists that fits better, and `read <page>` the whole page. Do this for each separate question, and again for the main findings after
a run. Use the wiki's definitions and formulas, cite the pages you used, and put the company's own data ahead of
a general benchmark. If the wiki has nothing on it, say so.

## Evidence check

Start with the client's records and applicable RevOps references. Identify which missing fact could
change the recommendation. Use web research only for a material coverage gap, information that
must be current, or independent verification of a material claim a public source can adjudicate.
Use the client records to reconcile internal disagreements. Search with non-identifying terms,
cite the primary source when available, and separate public findings from client evidence.

## When to use / when not

| Situation | Use |
|---|---|
| "What is our DSO?", "who owns the 60-day overdue invoices?", "which overdue invoices is nobody chasing?" | this skill |
| "Did we bill all the overage?", "is usage billed at the contract rate?", "what is our unbilled usage rate?" | this skill, with `--contracts` and `--usage` |
| "Which commitments ran out early?" (for billing and the BIL-H03 hand-off) | this skill; for the renewal calendar around it, `revops-renewals --usage` (same period rule and thresholds; renewals ends the term on the renewal date) |
| "Did every won deal get invoiced, and how fast?" | this skill, with `--deals` |
| "Do billings tie to revenue and deferred revenue?", "what goes into RPO?" | this skill, with `--finance` from finance |
| Subscription booked vs billed per deal line: uplift applied, ramps, amendments, discounts | `revops-deal-desk` (it leaves usage invoices to this skill) |
| Renewal notices, uplift caps, retention | `revops-renewals` |
| A board chart of the ARR bridge | `revops-dashboards` |
| Revenue recognition itself, write-offs, tax or dunning copy | not this skill: finance, the auditor, or `customer-success` for the customer conversation |
| Interview notes rather than data, or a 90-day plan for leadership | `revops-complete-audit` (follow its rules for writing a plan from interview notes) |

## Inputs

- **Invoices** (required): invoice_id, invoice_date, amount; status, charge_type, due_date, owner when present.
- **Payments**, **Chases** (collections log) (optional): balances, who chased.
- **Contracts**, **Usage** (optional): needed for usage billing, burn, schedules and RPO inputs.
- **Deals (won)** (optional): time to first invoice and bookings.
- **Finance** (optional): finance's monthly revenue and deferred revenue, to check billings.
- **Config**, **company profile** (`--profile`) (optional): thresholds, names, time zone; the audit's `profile.json`.

Templates: `templates/`. On a new export, run prep first, ask the user every "To confirm" line of `prep/prep.md`
in one message, and save the answers as a config:

```bash
python3 scripts/billing_collections.py --prep --invoices invoices.csv [--contracts ...] --out prep/
```

Full column lists, formats and the prep run: `references/guide-inputs.md`.

## Workflow

1. **Check the files** and tell the user which sections will be "not assessed" and what unlocks them.
2. **Run:**
   ```bash
   python3 scripts/billing_collections.py --invoices invoices.csv [--payments payments.csv] \
     [--contracts contracts.csv] [--usage usage.csv] [--deals deals.csv] [--chases chases.csv] \
     [--finance finance.csv] [--as-of YYYY-MM-DD] [--config config.json] --out billing-report/
   ```
3. **Read the report critically**: findings first, each with its evidence; quote DSO with its method.
4. **Write the deliverables** from the report and CSVs. Say which figures are finance's.

Every section's checks and thresholds, the sample command and the lenses: `references/guide-workflow.md`.

## Outputs

- `report.md` (findings with evidence, then definitions) and `findings.csv` (one row per finding).
- Per-section CSVs: `ar_ageing.csv`, `dso.csv`, `usage_billing.csv`, `commitment_burn.csv`, `contract_billing.csv`,
  `first_invoice.csv`, `bookings_billings_revenue.csv`, `rpo_inputs.csv`, `rpo.csv`, `price_changes.csv`.
- `billing_summary.json`: the machine-readable summary.

Summarise in chat: unbilled and underbilled usage with the rate, overdue invoices nobody chases or owns,
won deals not invoiced and schedules short, double billing, then DSO with its method and the benchmark's
caveat, commitment burn hand-offs, and reconciliation gaps for finance.

Columns and when each file is written: `references/guide-outputs.md`.

## Checks before a decision

Verify the executed tariff trigger before pricing unbilled or late usage. Keep accepted units, invoice due status, and any rate scenarios separate. A zero prepaid minimum alone does not select a rate. Put the reconciliation with the billing owner, and give the role that controls the signed terms a deadline to confirm the tariff. Identify who can approve or defer the correction if those terms are unavailable.

## Checks from operating examples

For partner settlements or billing migrations, reconcile by contract line, period and effective rate. Check both omitted and duplicate charges, and preserve accepted, rejected and held lines. During parallel running, define who clears exceptions and verifies remaining legacy billable records before retiring the old path.

Trace each payment to one invoice balance using entity, currency and value date. For retry recovery use an original failed-invoice cohort and fixed horizon. Track dispute expiry, evidence and net recovery separately from retries or invoice collection.

## Assign the review and decision

If an invoice hinges on entity mapping, a credit disposition or a disputed usage rate, name the accountable role that signs off each blocking input and when it is due. Assign the first baseline and follow-up review as well as the invoice release or continued hold decision.

## Answering a decision question

When asked for a decision or a memo rather than a run, follow [the decision memo guide](references/decision-memo.md): the decision first, at most three actions ranked by harm and dependency with the first clearing what blocks the decision, one owner, deliverable and due date for each, and one outcome check after the decision (eligible population, baseline, review date).

## Rules

- Read-only: no reminders sent, no records changed, no customer contacted.
- Never guess a rate, a paid date or a currency: missing means "not assessed", listed with what would fix it.
- Never add amounts across currencies.
- Usage and overage invoices are compared with metered usage, never with the subscription schedule.
- Label every threshold with its source (`references/method.md`); vendor benchmarks are named as vendor data.
- Revenue and RPO are finance's: present the inputs and the reconciliation, never a recognised figure of your own.
- Keep billing data inside the report folder; no uploads without the user's go-ahead.

## Anti-patterns

- Calling arrears overage "overbilling" because it lands after the period it covers.
- Quoting DSO without its method, or comparing a simple DSO with the countback benchmark.
- Pricing unbilled usage at list when the contract rate is missing.
- Reading RPO as next year's revenue: it is a committed floor and leaves out consumption.
- Chasing a disputed invoice like an overdue one: route it to the account's CS owner.

## References

- `references/guide-inputs.md`: load before mapping columns or running prep.
- `references/guide-workflow.md`: load when reading the report or explaining a finding.
- `references/guide-outputs.md`: load when writing deliverables.
- `references/guide-examples.md`: load to run the sample or cite the wiki pages.
- `references/method.md`: every formula, threshold and default with its source, and the config keys.
  Load when a threshold or config key is in question.
- `references/sources.md`: publisher, title, date and URL of each source.
  Load when citing a benchmark.
- [the decision memo guide](references/decision-memo.md): load when asked for a decision or memo.
- `references/profile-guidance.json`, `references/wiki-pages.json`: script data; don't load.
