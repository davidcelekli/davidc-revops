# CPQ: commands

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every command with its options and outputs, how the scripts exit and how to change a quote in words, moved verbatim from SKILL.md.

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
