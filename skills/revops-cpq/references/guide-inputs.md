# CPQ: what to ask for

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What the skill does, the runtime it needs, the full input table and what to ask before pricing, moved verbatim from SKILL.md.

## What the skill does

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
