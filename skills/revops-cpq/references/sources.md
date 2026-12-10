# Sources behind the conventions and defaults

Checked on 2026-12-06. The vendor pages were found by search on that date. The standards and
laws are stable references whose links were not re-fetched. Vendor material supports the
practice described, never the size of any number.

| Topic | What it supports | Source |
|---|---|---|
| Volume tiers: whole quantity vs bands | "range" (every unit at the tier the total reaches) and "slab" (each portion at its own tier) discount schedules; tier bounds must line up [vendor] | Salesforce Trailhead, discounting tools in Salesforce CPQ: https://trailhead.salesforce.com/content/learn/modules/discounting-tools-in-salesforce-cpq/set-up-volume-based-discount-schedules |
| Price rules and bundles | price rules that set quote line fields; product rules and bundle-specific configuration [vendor] | Salesforce Trailhead: https://trailhead.salesforce.com/content/learn/modules/salesforce-cpq-features/product-and-price-rules |
| Discount approval tiers | approvals triggered by discount thresholds on a quote [vendor] | HubSpot knowledge base: https://knowledge.hubspot.com/quotes/quote-approval-use-cases-and-commonly-used-properties |
| Minor units per currency | 0, 2 or 3 digits after the point per currency code [convention] | ISO 4217: https://www.iso.org/iso-4217-currency-codes.html |
| PDF file structure | objects, cross-reference table, standard 14 fonts, WinAnsiEncoding [convention] | ISO 32000-1 (PDF 1.7), Adobe's public copy: https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/PDF32000_2008.pdf |
| Glyph widths | Helvetica and Helvetica-Bold advance widths, taken from Adobe's core-14 AFM files with their notice kept (`third_party/ADOBE-CORE14-AFM-NOTICE.txt`) [convention] | Adobe core-14 AFM metrics |
| Canonical JSON for hashing | sorted keys, no whitespace, in the spirit of the JSON Canonicalization Scheme [convention] | RFC 8785: https://www.rfc-editor.org/rfc/rfc8785 |
| E-signature scope | electronic signatures in US commerce; EU levels of electronic signature (simple, advanced, qualified), cited for scope only, not legal advice [convention] | ESIGN Act, 15 U.S.C. 7001: https://www.law.cornell.edu/uscode/text/15/7001 · eIDAS, Regulation (EU) No 910/2014: https://eur-lex.europa.eu/eli/reg/2014/910/oj |
| Approvals bound to the draft | an approval is bound to the exact draft it saw, and a stale or expired decision releases nothing; used for `quote_hash`, `at` and `expires_on` on approvals (ideas only, no code copied) [convention] | ECC-main, `skills/operator-approval-loop`, MIT licence |
| Offer lint | an offer is refused while a `[fill: ...]` is left or an essential is missing, and fake urgency and claims nobody can check are flagged; used for quote lint (ideas only, no code copied; the phrase list and the essentials are the pack's) [convention] | whale-skill, `offer-builder`, MIT licence |

## Pack defaults

These are the pack's own choices; no source sets them:

- **The engine.**
  - The order of the steps, and the automatic discounts adding up, capped at 100%.
  - The free one-time bundle item comes in the first year only.
  - An agreed price switches tiers and uplift off.
  - A dated rule is skipped on an undated quote.
  - The term rule with the longest `min_months` wins.
- **Graduated bands.** A band's `from` is its first unit. A first band from 0 reads as 1, and
  units below a first band above 1 take its price, with a warning.
- **Discount limits.** A line's net is measured against catalogue list for the months its year
  covers, whether it was written as an agreed price, reached through tier prices or given as a
  percentage.
- **Credits and part years.**
  - A credit needs an upgrade rule and is capped at its line.
  - A part year needs an agreed price.
  - A total below zero blocks the quote.
- **Rounding.**
  - The line total is rounded once from unit × quantity × (1 − discount).
  - An uplifted unit price keeps two decimals more than the currency's minor unit or its
    starting price.
- **Effective discount.** The recurring net is measured against the same lines at catalogue list
  price, for the months each year covers.
- **Catalogue check.** The severities, and the worst case that stacks every automatic discount
  that can apply.
- **Signing.** The default consent text. Matching a signer's email against the quote's
  signatory.
- **Approval binding.** What the quote hash covers, and checking `expires_on` against the
  quote's start date (refused on an undated quote).
- **Quote lint.** The placeholder patterns, the essentials and the templates they apply to
  (`order_form`), and the claim phrases.

The starter templates are the pack's own example wording, written for it. They are short,
marked "example terms, not legal advice", and not usable as contracts.
