---
name: revops-cpq
description: "Prices quotes from a CSV catalogue and rules with exact money, routes discounts, special terms and custom lines to tiered approvers, builds order forms (Markdown, HTML, PDF) and keeps a local e-signature record. Use for CPQ, quotes, approvals, templates or signing."
---

# RevOps CPQ

Turn a product catalogue, pricing rules and a quote request into three things, and keep the
templates, the catalogue and the rules behind them in shape:

1. **A priced quote.** Lines per year, why each price is what it is, warnings, problems that block the quote,
   discounts waiting for approval, totals, ACV, TCV and the effective discount against list.
2. **A document.** An order form, amendment or agreement built from a sectioned template, as
   Markdown, HTML and PDF.
3. **A local e-signature record.** Typed names, consent, UTC times, the SHA-256 of the exact
   unsigned PDF, a hash-chained audit that starts with the roster of who may sign, and a signed PDF
   with a certificate page.

It also makes and edits your own templates (sections, clauses, the price table, signers), edits
the catalogue and the pricing rules with checked changes, and works sums backwards: give the total
you want and the engine finds the discount.

The scripts never send anything, never call a network and never write to a CRM. Everything goes
to `--out`. **They give no legal, tax or accounting advice.** The starter templates are example
terms, and a typed-name signature is a local record, not a qualified or certificate-based
e-signature (see Limits).

Requires Node.js 22.18 or later on the 22 line, or 24.2 or later. Node 23 is excluded: it is end
of life and lacks `import.meta.main`, which `make_examples.ts` uses. The scripts are TypeScript
run directly by Node's type stripping. No npm install is needed: they use Node built-ins only.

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

## What to ask for

| Input | Needed? | Notes |
|---|---|---|
| Catalogue (`--catalogue`, CSV or JSON) | Required | `sku, name, family, description, list_price, unit, billing (recurring, one_time, usage), active, currency`, and optionally `cost` (per unit, in the row's currency, for margin floors) and `free_item` (`true` for a product meant to cost nothing). To sell in several currencies, give a SKU one row per currency; the quote uses its own. Nothing is converted: a product with one price in another currency is warned about, and a price book with no row for the quote's currency blocks it. |
| Pricing rules (`--rules`, CSV or JSON) | Required (may be header only) | `name, kind, skus, families, priority, active, starts_on, ends_on, config` (config is JSON). Kinds and settings: `references/method.md`. |
| Quote (`--quote`, JSON) | Required | Template, currency and `term_months` (both required, none is assumed), start date, one year of lines per 12 months of the term (or `lines`, copied to each year), customer values, other values, special terms, `approved`, signatories. No negative quantity or price. A line may give `total` (its agreed net) in place of a discount. A usage line also gives `overage_unit_price` and `unused_commitment`. Optional: `billing` (frequency, advance or arrears, net days), `proration` (monthly or daily), a line's `starts_on` (seats added mid-year, co-terming) and `owned_skus` (what the customer already has). For an upgrade, `upgrade_from` gives the old product, its quantity, the months left (12 at most) and `unit_price`, what the customer paid. |
| Who approves what | For approvals | Without `approvers` on a discount limit, anyone recorded approves. Ask for the approval matrix (who may approve up to which discount) and put it on the limit as `approvers`; ask whether small and enterprise deals use different bands (one limit rule per family or SKU set, or `applies_when` on a customer value). Ask too who approves a low margin and payment terms past the standard. |
| What may be sold together | Optional | Products that need or exclude each other, minimums and pack sizes: `requires`, `excludes` and `quantity_rule` rules. |
| Changes (`--changes`, JSON) | Optional | Typed changes applied in order, all or nothing: to a quote, a template or the catalogue (`references/method.md`). |
| CRM opportunity, approval times, deal-process policy (`--policy`, JSON) | Optional | `opportunity_id` and `opportunity_stage` on the quote; `requested_at` and `decided_at` on an approval; a policy can require an opportunity, name early stages and set the approval SLA. Without them nothing changes (`references/method.md`, "Deal process"). |
| Who signs, their emails, the seller's name and address | For the document | Every signer role needs a signatory, and every template variable a value. |

Header-only files to fill: `templates/products.csv` and `templates/price_rules.csv`. Starter
templates: `templates/order_form.json`, `templates/amendment.json`,
`templates/enterprise_agreement.json` and `templates/dpa.json`. Worked inputs are in
`examples-input/`. Ask for the quote's start date: rules with dates are checked against it, and
a dated rule on an undated quote is skipped and said. For a term that is not whole years, ask
whether part years are priced by month or by day (`proration`), or for the part year's agreed prices.

## Commands

Each prints one JSON document on stdout and never prompts. Success exits 0. Bad input or a
refusal prints `{"error": ..., ...}` with the details (for example `approvals_pending` or
`problems`) and exits 1. `verify.ts` on a changed folder prints `{"ok": false, "checks": [...]}`
and exits 1.

```bash
# 1. Price: priced_quote.json, quote_report.md, quote.json (the quote after changes); prints quote_hash, terms_hash and wording_hash.
#    With billing terms and a start date, also invoice_schedule.csv
node scripts/price.ts --catalogue examples-input/products.csv --rules examples-input/price_rules.csv \
  --quote examples-input/quote_annual.json [--changes changes.json] [--lint lint.json] [--policy policy.json] --out out/quote

# 2. Catalogue and rule hygiene: catalogue_report.md, catalogue_check.json
#    With --profile (the audit's profile.json), catalogue_report.md opens with "For a company like this":
#    the wiki's lines for the company's segments on what this run found, the closest worked case with why
#    it applies and what differs, and what was adapted (also in profile_tailoring.json). It picks and orders
#    wiki text: adapt the wording to the company yourself and never call it an exact fit.
node scripts/catalogue_check.ts --catalogue examples-input/products.csv --rules examples-input/price_rules.csv \
  [--as-of YYYY-MM-DD] [--profile profile.json] --out out/catalogue

# 3. Document: document.md/.html/.pdf, document.json (manifest), document.sha256, audit.json (the created event).
#    Refused (exit 1, listed) unless the quote's status is ready. The quote's own sections (with its section
#    changes) are used unless --template names a different template; sections_from says which.
#    Quote lint runs first: a placeholder or a missing essential refuses it; claim phrases come back as lint_warnings.
node scripts/document.ts --quote out/quote/priced_quote.json [--template order_form|path.json] [--lint lint.json] [--policy policy.json] --out out/doc

# Quote lint on any rendered document (a document folder or a .md); writes nothing, exit 1 on an error
node scripts/lint.ts --document out/doc [--template order_form] [--party "Harbor Lane Analytics"] [--lint lint.json]

# 4. Sign (one call per signer, in step order; --decline --reason "..." records a decline)
node scripts/sign.ts --document out/doc --role client --name "Dana Rivers" \
  --email dana.rivers@example.com [--consent-text consent.txt] [--now 2026-12-02T09:00:00Z] --out out/signed
node scripts/sign.ts --document out/doc --role provider --name "Sam Okafor" \
  --email sam.okafor@example.org --now 2026-12-03T15:30:00Z --out out/signed

# 5. Verify: recomputes every hash, the chain and the signing order; exit 1 if anything was changed
node scripts/verify.ts --signed out/signed [--expect-head <chain_head kept elsewhere>]

# 6. Templates: copy a starter (or blank), see its outline, edit it, preview it with the example quote
node scripts/template.ts new --from order_form --slug reseller_form --name "Reseller order form" --out my/reseller_form.json
node scripts/template.ts show --template my/reseller_form.json
node scripts/template.ts edit --template my/reseller_form.json --changes examples-input/template_changes.json \
  --out my/reseller_form.json --force
node scripts/template.ts preview --template my/reseller_form.json [--catalogue --rules --quote] --out out/preview

# 7. Catalogue and rules: products, tiers, bundles, limits; writes products.csv, price_rules.csv and the hygiene report
node scripts/catalogue_edit.ts --catalogue examples-input/products.csv --rules examples-input/price_rules.csv \
  --changes examples-input/catalogue_changes.json [--as-of YYYY-MM-DD] --out out/catalogue_edit [--force]

# 8. Calculator: one line through the engine; exactly one of --discount, --discount-amount, --total
node scripts/calc.ts --unit-price 360 --quantity 150 --discount 12
node scripts/calc.ts --sku SEAT --catalogue examples-input/products.csv --rules examples-input/price_rules.csv \
  --quantity 150 [--year 2 --term-months 36 --start-on YYYY-MM-DD] --total 40000

# Example outputs, deterministic
node scripts/make_examples.ts --out examples/cpq
```

`template.ts new` and `edit` refuse to overwrite a file without `--force`; they, `preview` and
`catalogue_edit.ts` never write into the skill's own `templates/`, by any path or link; `show` exits 0 and lists problems. A preview folder holds only
`preview.md`, `.html` and `.pdf`, so `sign.ts` refuses it.

When the last signer signs, `sign.ts` writes `signed.pdf` with a certificate page, seals
`audit.json` and prints `chain_head`. Email that hash to the parties (see Limits). Tests:
`node --test "scripts/**/*.test.ts"`; set `CPQ_REQUIRE_PDFJS=1` where the pdf.js check must run
rather than skip.

To change a quote in words ("make it three years, give them 15% on support, add a price hold"),
write the typed changes (`references/method.md`, "Changes") and run `price.ts --changes`. For
"get it to 40,000", put `total` on the line (or `set_line_total`) and let the engine derive the
discount. Never compute a price or a discount yourself; every amount comes from the engine.

## What to check before trusting the output

- **Status.** `ready`, `needs_approval`, `missing_values` or `problems`. Problems block the
  document: no lines, an unknown SKU, a negative price, years that do not match the term, a part year at a
  full year's list price, a credit with no upgrade rule, a total below zero, a broken product rule (a missing or barred
  product, a quantity not allowed), or payment terms that contradict the quote's own words.
- **Warnings and rules not applied** (`quote_report.md`). An expired or inactive price rule
  is skipped. A limit never drops out that way: one that does not read makes the quote `problems`, and one that ran
  out, or names other customer segments, still applies with a warning until another limit covers the line. To end one, set
  `active` to false. Graduated bands that start above 1 price the units below at the first band's
  price, a credit larger than its line is capped, and a one-time item on several years is charged in
  each. Read both lists before quoting a number.
- **Notes per line** say why each price is what it is: a tier, the term, a bundle, a package, an
  uplift, or an agreed price or discount. An agreed price on a line switches off its tiers and
  uplift; confirm it was meant.
- **Approvals.** A discount limit measures each line's net against its catalogue list price, for
  the months the year covers, and in later years against the uplifted list (uplift never hides a
  discount). So a discount written as an agreed price, reached through tier prices or stacked
  from rules needs approval like a percentage does. A discount exactly at the limit needs none.
  An approval holds for exactly the percentage it names. When the limit names `approvers`, the
  pending entry says who must approve, and an approval whose `role` (or title in `by`) ranks
  lower is refused. A title counts only whole: "Assistant to the CFO" or "Former CEO" approves nothing. Run `catalogue_check.ts`: `tier_over_limit` lists tier prices that send every
  quote at that volume for approval.
- **Margin (internal).** With a `cost` in the catalogue, `quote_report.md` and `priced_quote.json` show the
  margin, and a line under a `margin_floor` waits for approval as `margin:<sku>`. Cost and margin never
  go on the document, its audit or the signing certificate. Send the customer the document folder's
  files, never `priced_quote.json` or the report. A product with no cost is warned about, not passed.
- **Payment terms.** With a `payment_terms` rule, billing terms outside it wait for approval of exactly
  those terms (`payment_terms:quarterly-advance-net45`), and a quote that states none is a problem.
- **Total contract value.** An order form over one year ends its price tables with each year's net and
  the total contract value. Check it against what was agreed.
- **Invoice schedule.** Its invoices add up to the TCV exactly. Read the dates: usage above the
  commitment and taxes are not on it, and it is a plan for billing, not an invoice.
- **Conditional rules** (`applies_when`). When the quote does not say (no billing terms, no such customer
  value), a limit still applies and a discount is not given. "Rules not applied" lists each one.
- **Special terms and custom lines.** Every special term waits for approval of its exact text
  (`special_term:<id>`), and a line not in the catalogue waits for approval after a product or
  engineering feasibility check, whenever any discount limit exists. Approve by copying the
  pending entry's `year`, `sku` and `discount_percent`; a custom line, a credit or a giveaway also needs its `terms_hash`, since
  it was approved at one price and quantity. The deal desk or a product or engineering head releases a custom line. Prefer a catalogue product or a
  structured field to a special term where one exists.
- **Credits and giveaways.** With a discount limit in force these wait for the deal desk too: an upgrade credit for more units
  than are bought or cut to the line's price (`credit:<sku>`), a year with nothing on it (`empty_year`), an order for nothing
  (`zero_total`). Check a credit's quantity, months and price paid against the old order.
- **Usage lines.** A usage product's line is priced at the committed quantity. An overage price below list is
  a discount, held to the line's limit (`overage:<sku>`). It needs
  `overage_unit_price` and `unused_commitment` (listed in `missing_values` until given); both are
  printed under "Usage terms" on the document. Ask what overage costs and whether unused units
  expire or roll over; never invent a premium.
- **Approval binding.** Bind each approval to the quote it saw: copy the `quote_hash` that
  `price.ts` prints into the entry, with `at` (the day given) and, if it lapses, `expires_on`.
  Any later change to a priced line, the term, the dates, the customer or the special terms
  refuses it, and so does an `expires_on` before the quote's start date; `approvals_refused`
  says why. An entry without `quote_hash` still works, but the report says "approval not bound
  to this quote". `terms_hash` binds the same terms but leaves out contacts, addresses, tax id and PO number,
  so correcting one of those keeps the approval. Approver and date go into the audit and the signing certificate.
- **Legal wording.** What the customer will read is held against the approved template. A clause or
  section edited, added, removed or moved, a special term or a field the template never had waits for
  one approval, `legal_wording`, with each change before and after. Filling the template's own blanks with what they ask
  for (a date, a region, a plain use case) needs none, nor does moving from one usual choice to another ("Net 30" to
  "45 days from invoice"; a `payment_terms` rule still applies), nor untouched wording. The approver is Legal unless a `legal_wording` rule names another, and must be given as
  `role`. Copy the pending entry's `year`, `sku`, `discount_percent` and `wording_hash` into
  `approved`; add `terms_hash` to bind the price as well. Any later change to the wording reopens it.
  A new contact, address, PO number or signatory does not, while it has the plain shape of one. "N/A" or "None" will do where there is none. Show the person every change and never record an approval nobody gave. Read `characters`
  on a change: it names look-alike and invisible letters. A house template's own blanks
  need a kind or a list of texts under `standard_values`. `document.ts`, `sign.ts` and `verify.ts` check again.
- **Free text and facts the customer will see.** `free_text` lists the wordy values (use case, permitted users, data
  region, remittance details, custom line descriptions, year labels), "not checked as terms"; `facts` lists every name,
  address, title, contact and number as typed. Both are in the output, the report and the pending approval. Show the
  person both lists before they approve or send. Free text waits for legal when it grants, limits or promises something, is not
  clearly in English, holds an amount, a time span or a count of what is sold, or is over 160 characters. What the
  customer does, or how big it is, passes ("Scheduling for 3 clinics", "Refund tracking"). A fact waits when it holds a clause.
  The use case prints on the form: keep deal notes ("platform fee stays flat") out of it.
  Once a quote has an approval, any change to its free text waits for legal, whatever it says. To let the skill see
  that, carry on from the `quote.json` that `price.ts` wrote (it keeps `approved_free_text`), or copy `free_text_hash` from
  each pending entry into its approval. An approval with neither, on a source quote edited by hand, shows no change.
- **Special terms need the deal desk and legal.** Two entries, or one when the same person holds both
  roles: on the `legal_wording` entry give `"roles": ["General Counsel", "Deal desk"]`. Never write
  a role the person does not hold. A `legal_wording` rule can rename
  the desks (`approver`, `special_terms_approver`, `custom_lines_approver`).
- **Documents made before wording approval existed** stay valid: `verify.ts` reports an intact one as
  intact and adds "wording not assessed". `sign.ts` compares an unsigned one with the template first and signs when it
  matches; if not, it lists what differs and asks for legal's approval. For your own template give it
  `--template` and `--rules`.
- **Quote lint.** `problems` lists any placeholder left in the filled document (`[fill: ...]`,
  `TODO`, `TBD`, live `{{...}}`) and, for an order form, a missing price total, start date or
  term, payment terms or party name. `lint_warnings` flags urgency and claims nobody can check
  ("act now", "guaranteed", "#1"); cut them or back them up. `before_you_send` (and the top of
  `quote_report.md`) says when the clauses are still a starter's example terms: tell the seller before
  anything goes out. The document itself never says so. `lint_scope` says what was
  checked: `no_essentials` means the template is not on the list (your own copy of the order
  form under a new slug needs adding), `not_run` means fix Document readiness first. The lists
  change with `--lint`; pass the same file to `price.ts` and `document.ts`
  (`references/method.md`, "Quote lint").
- **Deal process (optional).** With `opportunity_id` on the quote, `priced_quote.json` and
  `document.json` carry it. A policy with `require_opportunity_id` makes a quote without one a
  problem, so the document is refused ("no quote, no deal"). With `early_stages`, a discount the
  rep gave at one of those stages adds an `early_discount` warning (Ebsta, correlational). With
  `requested_at` and `decided_at` on approvals, `approval_turnaround` gives each one's business
  hours (Monday to Friday, 09:00 to 17:00, less any `holidays` the policy lists) against the SLA, 8 hours by default
  (GitLab's basic quote target). None of these moves `quote_hash`.
- **The effective discount** is the recurring lines' net against the same lines at catalogue
  list price (not uplifted). It is lower than the line discounts suggest when uplifts apply;
  the approval check does not net uplifts this way.
- **Characters.** The PDF draws WinAnsi only (Latin-1 plus a few). `replaced_characters` in
  `document.json` lists anything drawn as `?`. Fix names in other scripts before sending.
- **A template before you use it.** Run `template.ts show` and fix every problem it lists (a
  signer with no signature block, a price table without its item or total column). Then run
  `preview` and read the PDF: `unfilled` lists variables shown as `[name]`, which a quote must
  fill. The preview prices the example quote by the engine; it is not for signature.
- **After a catalogue edit.** Read `hygiene.new_findings` and `catalogue_report.md` before using
  the new files. A tier price past a discount limit (`tier_over_limit`) sends every such quote
  for approval.
- **A derived discount.** A total gives the percentage with the fewest decimals (up to 6) that
  lands on it to the cent: 47,250.00 to 40,000.00 is 15.34392%. When none does (graduated bands
  each round to the cent), the closest is used and a warning gives the difference. The derived
  percentage is checked against the discount limits like any discount.
- **The typed signature** must be a name: `sign.ts` refuses a condition typed into it, and prints `name_differs` when it is
  not the name on the quote. Ask whether that person may sign. It also refuses a PDF or HTML page that does not say what
  `document.md` says.
- **The signed folder.** Run `verify.ts`, with `--expect-head` when you have the emailed chain
  head. Its `events` and `declined` show what happened. "Intact" means unchanged since signing,
  not that the signer is who they typed.

## Checks from operating examples

Test a quote with multiple contract periods and changing configurable entitlements, approval requirements and delivery details. Compare the generated order form and appendices with the approved quote, CRM lines and delivery payload at matching period and line grain. Re-verify approvals after a material quote change.

Before expanding a configuration rollout, replay one routine quote and material exceptions using an unchanged control quote. Verify product compatibility, margin inputs, approval lineage and output lines. Give the pricing or product owner the release decision and watch downstream order rework.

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

## Limits

- **E-signature scope.** No identity check, no delivery (you pass the PDF on), no trusted
  timestamp (times come from the machine or `--now`), and no certificate-based (PAdES)
  signature. **What local hashing cannot prove:** the chain uses no secret, so anyone with the
  folder can rewrite every file, or cut events off the end (a decline included), recompute the
  hashes, and the folder verifies. The one anchoring you can claim is a copy kept elsewhere:
  email the `chain_head` (or the signed PDF's SHA-256) to the parties, then check with
  `verify.ts --expect-head`. `sign.ts` refuses a folder whose `audit.json` was deleted, but that
  stops only the lazy edit. Whether a typed-name e-signature binds the parties depends on the
  jurisdiction and the agreement. Use it for drafts, internal approvals and demos. Details:
  `references/esignature.md`.
- **Pricing scope.** No FX conversion: each currency needs its own list price. A part year needs
  `proration` or an agreed price on the line. No taxes. Usage lines price the committed quantity
  given; overage is stated, not priced. Graduated bands start again for units added mid-year, with a
  warning. A spend discount reads each contract year's list value, not spend over several quotes.
- **Product rules** check what is on the quote and in `owned_skus`. They do not choose products,
  fill in missing ones or read what the customer owns from a CRM.
- **Renewal uplift** goes in `renewal_uplift_percent`, which prints its own clause; never put it in a
  special term (that waits for approval).
- **What the wording check cannot see.** It compares text, not meaning, and takes the title an approval
  gives as true. Names, addresses and titles are judged by shape, so an odd phrase in one can pass: that is why `facts` lists them all. A term in unusual English can pass in a free-text blank of a quote
  nobody approved yet: that is why all free text is listed as not checked, and a listed value is an open question for a person. Catalogue names and descriptions count as already approved.
  `priced_quote.json` and the rules file can be edited by anyone who holds them.
- **Offer dates** (`offer_expires`, a price hold) are printed, not enforced: signing after one is not refused.
- **Not covered:** custom milestone billing dates (the frequencies are monthly, quarterly, every six
  months, annual and upfront). The `opportunity_id` is carried as given, never looked up or written
  to a CRM. Approval turnaround skips only the holidays the policy lists, and times only approvals,
  not the whole quote.
- **Trusted input.** `document.ts` trusts `priced_quote.json` as `price.ts` wrote it. It checks
  again what it can (status, problems, the years against the term, signers and their fields),
  but re-run `price.ts` after any hand edit.
- **Template text.** The starter templates are short example terms, not legal advice. Have your
  own lawyer write or review what you send. The document carries no note about it; the warning is in
  `before_you_send` and the quote report, until a `legal_wording` rule lists the template's hash under
  `approved_templates`.
- **Catalogue edits.** `catalogue_edit.ts` refuses a catalogue with a SKU listed twice or a rules
  file with a rule that does not read, rather than drop them; fix those rows by hand first. It
  also refuses to write any cell a spreadsheet would run as a formula (one starting `=`, `+`,
  `@`, tab, CR, or `-` on a non-number), from the inputs or the changes.

## Lenses: pricing model and segment

- **Seat or subscription:** the default; term, uplift and billing frequency carry the deal.
- **Usage or hybrid:** set `billing` to `usage` in the catalogue. Usage lines are the commitment;
  the quote must also state the overage rate and what happens to unused commitment, so billing can
  invoice overage from day one.
- **Segment:** limits apply per SKU or family; for different SMB and enterprise bands, use separate
  limit rules (or catalogue families) per segment, each with its own `approvers`, or one per customer
  value with `applies_when`. A spend ladder is a `spend_discount` rule; "no discount on monthly plans"
  is a `discount_limit` of 0 with `applies_when: {"billing_frequency": ["monthly"]}`. Both are worked in
  `examples-input/price_rules_deal_terms.csv` with `quote_ramp.json`.

## Shared definitions with revops-deal-desk

Both skills read four things the same way (full text in `references/method.md`, "Shared
definitions"): a discount exactly at a tier limit stays in that tier; uplift never absorbs
discount; every special (non-standard) term and custom line needs a recorded approval; usage and
overage billed as used are not the commitment and not recurring overbilling.

## Grounded in

- CPQ and quoting: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/cpq-quoting.md
- Discount approval matrix: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/discount-approval-matrix.md
- Side terms agreed outside the deal desk: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/side-terms-outside-deal-desk.md
- Custom deal sold without a feasibility check: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/custom-deal-without-feasibility-check.md
- Unclear discount authority: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unclear-discount-authority.md
- Quotes built outside the CRM: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quotes-outside-the-crm.md

## References

- `references/method.md`: engine order, money rules, rule kinds and settings, input formats,
  changes, approval binding, quote lint, CSV output, statuses, ACV/TCV.
- `references/esignature.md`: the signing record, the audit chain, what verification checks.
- `references/sources.md`: where each convention and default comes from.

## Answering a decision question

When asked for a decision or a memo rather than a run, follow [the decision memo guide](references/decision-memo.md): the decision first, at most three actions ranked by harm and dependency with the first clearing what blocks the decision, one owner, deliverable and due date for each, and one outcome check after the decision (eligible population, baseline, review date).
