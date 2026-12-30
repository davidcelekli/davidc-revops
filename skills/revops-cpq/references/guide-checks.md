# CPQ: what to check before trusting the output

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The full checks on a priced quote, approvals, wording, documents and signatures, plus the checks from operating examples, moved verbatim from SKILL.md.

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
