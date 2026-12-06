---
name: revops-cpq
description: "Prices quotes from a CSV catalogue and pricing rules with exact money, builds order forms and amendments as Markdown, HTML and PDF, and keeps a local hash-chained e-signature record. Use for CPQ, quotes, order forms or signing."
---

# RevOps CPQ

Turn a product catalogue, pricing rules and a quote request into three things:

1. **A priced quote.** Lines per year, why each price is what it is, warnings, problems that block the quote,
   discounts waiting for approval, totals, ACV, TCV and the effective discount against list.
2. **A document.** An order form, amendment or agreement built from a sectioned template, as
   Markdown, HTML and PDF.
3. **A local e-signature record.** Typed names, consent, UTC times, the SHA-256 of the exact
   unsigned PDF, a hash-chained audit that starts with the roster of who may sign, and a signed PDF
   with a certificate page.

The scripts never send anything, never call a network and never write to a CRM. Everything goes
to `--out`. **They give no legal, tax or accounting advice.** The starter templates are example
terms, and a typed-name signature is a local record, not a qualified or certificate-based
e-signature (see Limits).

Requires Node.js 22.18 or later on the 22 line, or 24.2 or later. Node 23 is excluded: it is end
of life and lacks `import.meta.main`, which `make_examples.ts` uses. The scripts are TypeScript
run directly by Node's type stripping. No npm install is needed: they use Node built-ins only.

## When to use / when not

| Situation | Use |
|---|---|
| "Price this quote", "what does a 3-year deal with 150 seats come to?", "make the order form" | this skill |
| "Is our price list and rule set sane?", "do our tier prices fight our discount limits?" | this skill (`catalogue_check.ts`) |
| "Have them sign it", "is this signed copy intact?" for drafts, internal approvals, demos | this skill |
| Legally binding signatures with identity checks, delivery and a trusted timestamp | a signing service; this skill only drafts the document |
| Auditing discounts on deals already closed, booked vs billed | `revops-deal-desk` |
| Reading a contract or order form someone sent you | `revops-doc-extract` |

## What to ask for

| Input | Needed? | Notes |
|---|---|---|
| Catalogue (`--catalogue`, CSV or JSON) | Required | `sku, name, family, description, list_price, unit, billing (recurring, one_time, usage), active, currency`. One list price per product, zero or more; a different `currency` is warned about, never converted. |
| Pricing rules (`--rules`, CSV or JSON) | Required (may be header only) | `name, kind, skus, families, priority, active, starts_on, ends_on, config` (config is JSON). Kinds and settings: `references/method.md`. |
| Quote (`--quote`, JSON) | Required | Template, currency, term, start date, one year of lines per 12 months of the term (or `lines`, copied to each year), customer values, other values, special terms, `approved`, signatories. No negative quantity or price. |
| Changes (`--changes`, JSON) | Optional | Typed changes applied in order, all or nothing. |
| Who signs, their emails, the seller's name and address | For the document | Every signer role needs a signatory, and every template variable a value. |

Header-only files to fill: `templates/products.csv` and `templates/price_rules.csv`. Starter
templates: `templates/order_form.json`, `templates/amendment.json`,
`templates/enterprise_agreement.json` and `templates/dpa.json`. Worked inputs are in
`examples-input/`. Ask for the quote's start date: rules with dates are checked against it, and
a dated rule on an undated quote is skipped and said. For a term that is not whole years, ask
for the part year's agreed prices.

## Commands

Each prints one JSON document on stdout and never prompts. Success exits 0. Bad input or a
refusal prints `{"error": ..., ...}` with the details (for example `approvals_pending` or
`problems`) and exits 1. `verify.ts` on a changed folder prints `{"ok": false, "checks": [...]}`
and exits 1.

```bash
# 1. Price: priced_quote.json, quote_report.md, quote.json (the quote after changes)
node scripts/price.ts --catalogue examples-input/products.csv --rules examples-input/price_rules.csv \
  --quote examples-input/quote_annual.json [--changes changes.json] --out out/quote

# 2. Catalogue and rule hygiene: catalogue_report.md, catalogue_check.json
node scripts/catalogue_check.ts --catalogue examples-input/products.csv --rules examples-input/price_rules.csv \
  [--as-of YYYY-MM-DD] --out out/catalogue

# 3. Document: document.md/.html/.pdf, document.json (manifest), document.sha256, audit.json (the created event).
#    Refused (exit 1, listed) unless the quote's status is ready.
node scripts/document.ts --quote out/quote/priced_quote.json [--template order_form|path.json] --out out/doc

# 4. Sign (one call per signer, in step order; --decline --reason "..." records a decline)
node scripts/sign.ts --document out/doc --role client --name "Dana Rivers" \
  --email dana.rivers@example.com [--consent-text consent.txt] [--now 2026-12-02T09:00:00Z] --out out/signed
node scripts/sign.ts --document out/doc --role provider --name "Sam Okafor" \
  --email sam.okafor@example.org --now 2026-12-03T15:30:00Z --out out/signed

# 5. Verify: recomputes every hash, the chain and the signing order; exit 1 if anything was changed
node scripts/verify.ts --signed out/signed [--expect-head <chain_head kept elsewhere>]

# Example outputs, deterministic
node scripts/make_examples.ts --out examples/cpq
```

When the last signer signs, `sign.ts` writes `signed.pdf` with a certificate page, seals
`audit.json` and prints `chain_head`. Email that hash to the parties (see Limits). Tests:
`node --test "scripts/**/*.test.ts"`; set `CPQ_REQUIRE_PDFJS=1` where the pdf.js check must run
rather than skip.

To change a quote in words ("make it three years, give them 15% on support, add a price hold"),
write the typed changes (`references/method.md`, "Changes") and run `price.ts --changes`. Never
compute a price yourself; every amount comes from the engine.

## What to check before trusting the output

- **Status.** `ready`, `needs_approval`, `missing_values` or `problems`. Problems block the
  document: an unknown SKU, a negative price, years that do not match the term, a part year at a
  full year's list price, a credit with no upgrade rule, or a total below zero.
- **Warnings and rules not applied** (`quote_report.md`). An expired, inactive or unreadable rule
  is skipped. Graduated bands that start above 1 price the units below at the first band's
  price, and a credit larger than its line is capped. Read both lists before quoting a number.
- **Notes per line** say why each price is what it is: a tier, the term, a bundle, a package, an
  uplift, or an agreed price or discount. An agreed price on a line switches off its tiers and
  uplift; confirm it was meant.
- **Approvals.** A discount limit measures each line's net against its catalogue list price, for
  the months the year covers. So a discount written as an agreed price, reached through tier
  prices or stacked from rules needs approval like a percentage does. An approval holds for
  exactly the percentage it names. Run `catalogue_check.ts`: `tier_over_limit` lists tier prices
  that send every quote at that volume for approval.
- **The effective discount** is the recurring lines' net against the same lines at catalogue
  list price. It is lower than the line discounts suggest when uplifts apply.
- **Characters.** The PDF draws WinAnsi only (Latin-1 plus a few). `replaced_characters` in
  `document.json` lists anything drawn as `?`. Fix names in other scripts before sending.
- **The signed folder.** Run `verify.ts`, with `--expect-head` when you have the emailed chain
  head. Its `events` and `declined` show what happened. "Intact" means unchanged since signing,
  not that the signer is who they typed.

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
- **Pricing scope.** One list price per product and no FX conversion. No proration by day: a
  part year needs an agreed price on the line, as `examples-input/quote_upgrade.json` does. No
  taxes. Usage lines price the committed quantity given.
- **Trusted input.** `document.ts` trusts `priced_quote.json` as `price.ts` wrote it. It checks
  again what it can (status, problems, the years against the term, signers and their fields),
  but re-run `price.ts` after any hand edit.
- **Template text.** The starter templates are short example terms, not legal advice. Have your
  own lawyer write or review what you send.

## References

- `references/method.md`: engine order, money rules, rule kinds and settings, input formats,
  changes, statuses, ACV/TCV.
- `references/esignature.md`: the signing record, the audit chain, what verification checks.
- `references/sources.md`: where each convention and default comes from.
