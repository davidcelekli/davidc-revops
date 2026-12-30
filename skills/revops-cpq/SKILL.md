---
name: revops-cpq
description: "Prices quotes from a CSV catalogue and rules with exact money, routes discounts, special terms and custom lines to tiered approvers, builds order forms (Markdown, HTML, PDF) and keeps a local e-signature record. Use for CPQ, quotes, approvals, templates or signing."
---

# RevOps CPQ

Price quotes from a CSV catalogue and pricing rules with exact money, route discounts, special terms and custom
lines to tiered approvers, build the order form and keep a local e-signature record. The scripts never send anything, never call a network and never write to a
CRM. Everything goes to `--out`. **They give no legal, tax or accounting advice.**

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
| "Price this quote", "what does a 3-year deal with 150 seats come to?", "make the order form" | this skill |
| "Is our price list and rule set sane?", "do our tier prices fight our discount limits?" | this skill (`catalogue_check.ts`) |
| "Make our own order form", "add a clause", "change the signers", "change the price table" | this skill (`template.ts`) |
| "Add a product", "change the tiers", "set a discount limit" | this skill (`catalogue_edit.ts`) |
| "What discount gets us to 40,000?", "what's 150 seats at 12% off?" | this skill (`calc.ts`, or `total` on a quote line) |
| "Have them sign it", "is this signed copy intact?" for drafts, internal approvals, demos | this skill |
| Legally binding signatures with identity checks, delivery and a trusted timestamp | a signing service; this skill only drafts the document |
| Auditing discounts on deals already closed, booked vs billed | `revops-deal-desk` |
| Reading a contract or order form someone sent you | `revops-contract-extract` |
| Interview notes rather than data, or a 90-day plan for leadership | `revops-complete-audit` (follow its rules for writing a plan from interview notes) |


## Inputs

- `--catalogue` (CSV or JSON), required: one row per SKU per currency; optional `cost` for margin floors.
- `--rules` (CSV or JSON), required (may be header only). Kinds and settings: `references/method.md`.
- `--quote` (JSON), required: template, currency and `term_months` (both required, none is assumed), start date,
  lines per year, customer values, special terms, `approved`, signatories.
- Who approves what: ask for the approval matrix and put it on the limit as `approvers`.
- Optional: `--changes`, `--policy`, `--lint`, `--profile`; product rules (`requires`, `excludes`, `quantity_rule`).

Ask for the quote's start date, and for a part year whether it is priced by month or by day (`proration`). Node.js
22.18+ on the 22 line, or 24.2+. Full column lists, formats and what to ask: `references/guide-inputs.md`.

## Commands

Each prints one JSON document on stdout and never prompts. Success exits 0; bad input or a refusal exits 1.

```bash
# 1. Price
node scripts/price.ts --catalogue examples-input/products.csv --rules examples-input/price_rules.csv \
  --quote examples-input/quote_annual.json [--changes changes.json] [--lint lint.json] [--policy policy.json] --out out/quote
# 2. Catalogue and rule hygiene (with --profile: adapt the wording to the company yourself and never call it an exact fit)
node scripts/catalogue_check.ts --catalogue examples-input/products.csv --rules examples-input/price_rules.csv \
  [--as-of YYYY-MM-DD] [--profile profile.json] --out out/catalogue
# 3. Document: refused unless the quote's status is ready; quote lint runs first
node scripts/document.ts --quote out/quote/priced_quote.json [--template order_form|path.json] [--lint lint.json] [--policy policy.json] --out out/doc
# 4. Sign (one call per signer, in step order), 5. Verify
node scripts/sign.ts --document out/doc --role client --name "Dana Rivers" \
  --email dana.rivers@example.com [--consent-text consent.txt] [--now 2026-12-02T09:00:00Z] --out out/signed
node scripts/verify.ts --signed out/signed [--expect-head <chain_head kept elsewhere>]
# 6. Templates (template.ts), 7. Catalogue and rules (catalogue_edit.ts), 8. Calculator (calc.ts): see the guide
node scripts/calc.ts --unit-price 360 --quantity 150 --discount 12
```

To change a quote in words, write typed changes (`references/method.md`, "Changes") and run `price.ts --changes`.
Every command, option and the lint, template and signing details: `references/guide-commands.md`.

## Outputs

- `out/quote`: `priced_quote.json`, `quote_report.md`, `quote.json`; `invoice_schedule.csv` with billing terms and a
  start date. Prints `quote_hash`, `terms_hash` and `wording_hash`.
- `out/catalogue`: `catalogue_report.md`, `catalogue_check.json` (and `profile_tailoring.json` with `--profile`).
- `out/doc`: `document.md/.html/.pdf`, `document.json`, `document.sha256`, `audit.json`.
- `out/signed`: after the last signer, `signed.pdf` with a certificate page, a sealed `audit.json`, and `chain_head`.

## What to check before trusting the output

Read before quoting a number or sending a document (full checks: `references/guide-checks.md`):
- **Status** (`ready`, `needs_approval`, `missing_values`, `problems`) and the **warnings and rules not applied**.
- **Notes per line**: an agreed price on a line switches off its tiers and uplift; confirm it was meant.
- **Approvals**: a discount exactly at the limit needs none. Bind each approval to the `quote_hash` it saw.
- **Special terms, custom lines, credits, giveaways** wait for the deal desk; **legal wording** waits for legal.
- **Free text and facts**: show the person both lists before they approve or send.
- Also margin, payment terms, TCV, usage lines, quote lint, the typed signature, the signed folder.
- **From operating examples**: test multi-period quotes against the approved quote, CRM lines and delivery payload;
  replay a routine quote against an unchanged control quote before a rollout.

## How to write recommendations

Use `catalogue_report.md`'s candidates and what you found above. List at most 3 for "this week"
and the rest for "this quarter". Give each one:

- what to do;
- why: the finding, with its numbers;
- the expected effect, as a direction, never an invented amount;
- the owner;
- the effort (S/M/L);
- the measure that shows it worked.

Mark changes to pricing policy or approval limits as **decisions for the user**. Label every
threshold with its source (`references/sources.md`). For a single quote, say plainly:

- what waits for approval, and who must approve it;
- what blocks it or is missing for the document;
- the ACV, the TCV and the effective discount.

## Answering a decision question

When asked for a decision or a memo rather than a run, follow [the decision memo guide](references/decision-memo.md): the decision first, at most three actions ranked by harm and dependency with the first clearing what blocks the decision, one owner, deliverable and due date for each, and one outcome check after the decision (eligible population, baseline, review date).

## Rules

- Never compute a price or a discount yourself; every amount comes from the engine.
- Show the person every change and never record an approval nobody gave. Never write a role the person does not hold.
- Cost and margin never go on the document, its audit or the signing certificate. Send the customer the document folder's files, never
  `priced_quote.json` or the report.
- Ask what overage costs and whether unused units expire or roll over; never invent a premium.
- Prefer a catalogue product or a structured field to a special term where one exists. Renewal uplift goes in
  `renewal_uplift_percent`, never in a special term.
- Re-run `price.ts` after any hand edit.
- Starter templates are example terms: tell the seller before anything goes out. A typed-name signature is a local
  record for drafts, internal approvals and demos; email the `chain_head` to the parties (limits:
  `references/guide-limits.md`).

## References

- `references/guide-inputs.md`: the full input table. Load before building a quote from files.
- `references/guide-commands.md`: every command and option. Load before templates, catalogue edits or the calculator.
- `references/guide-checks.md`: every output check. Load after pricing, before quoting or sending.
- `references/guide-limits.md`: limits, lenses, definitions shared with `revops-deal-desk`, grounding. Load before
  promising what signing or pricing can do.
- `references/method.md`: engine order, money rules, rule kinds and settings, input formats,
  changes, approval binding, quote lint, CSV output, statuses, ACV/TCV.
  Load for rule kinds or change types.
- `references/esignature.md`: the signing record, the audit chain, what verification checks.
  Load when asked what a signature proves.
- `references/sources.md`: where each convention and default comes from.
  Load to label a threshold's source.
- [the decision memo guide](references/decision-memo.md): load when asked for a decision or memo.
