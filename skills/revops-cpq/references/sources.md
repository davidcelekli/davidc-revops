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

## Added from the RevOps wiki (2026-12-11)

Each row names the source behind a changed default or definition and the wiki page that collects it.
The skill copies the rule; it never reads the wiki at run time.

| Topic | What it supports | Source | Wiki page |
|---|---|---|---|
| A limit is "up to" (at the limit needs no approval) | reps up to 20% off list [research]; approval above 25% to the sales manager, above 50% to a senior leader [vendor]; used for `max_percent` and `approvers[].up_to` | Ian Larkin, "The cost of high-powered incentives", HBS working paper 13-073, 2013-02-20: https://www.hbs.edu/ris/Publication%20Files/13-073_cbb24c28-9e84-47d9-8a32-f01b73cfda13.pdf · Salesforce Trailhead, "Configure sales approval steps" (undated): https://trailhead.salesforce.com/content/learn/modules/workflow-optimization-with-advanced-approvals/configure-sales-approval-steps-and-stage-exit-condition | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/discount-approval-matrix.md · https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unclear-discount-authority.md |
| Special terms need approval | every non-standard element on the quote approved before sending, and a changed quote approved again [company]; financially significant terms reach finance before signature [filing] | GitLab Handbook, "Sales order processing" (2026-12-01): https://handbook.gitlab.com/handbook/sales/field-operations/order-processing/ · Evolv Technologies, 10-K for fiscal 2025 (2026-03): https://www.sec.gov/Archives/edgar/data/1805385/000180538526000012/evlv-20251231.htm | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/side-terms-outside-deal-desk.md |
| Custom lines need approval and a feasibility check | reps can't add a product or change a list price; custom requests go to their own desk with engineering approval [operator, generalised in the wiki]; roadmap-dependent deals need executive approval [company] | GitLab Handbook, "Deal Desk" (2026-10-12): https://handbook.gitlab.com/handbook/sales/field-operations/sales-operations/deal-desk/ | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/cpq-quoting.md · https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/custom-deal-without-feasibility-check.md |
| Approver tiers and ranks | the approval chain rep, manager, VP, finance; one table per segment; the same rank scale as revops-deal-desk [synthesis] | Salesforce Trailhead (above) | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/discount-approval-matrix.md |
| Uplift never absorbs discount | matrix row "renewal uplift waived or capped" needs approval; "treat removing an uplift as a discount" is the wiki's reasoning, unsourced | wiki template and page only | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/deal-desk.md |
| Usage lines carry overage rate and unused commitment | committed amount and overage rate are separate quote fields [practitioner]; commitments billed in advance, overage monthly in arrears [filing]; spreadsheet usage billing causes leakage [research] | RevOps Impact, "Forecasting in a usage-based world" (2026-01-31): https://revengine.substack.com/p/forecasting-in-a-usage-based-world · Datadog, Form 10-K for the year ended 2025-12-31 (2026): https://www.sec.gov/Archives/edgar/data/1561550/000162828026008819/ddog-20251231.htm · MGI Research, "Revenue leakage" (2025-12-19): https://mgiresearch.com/research/revenue-leakage/ | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/cpq-quoting.md · https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unbilled-usage.md |
| Opportunity on the quote; opt-in "no quote, no deal" | quote from the opportunity, so every quote has one; sales leadership enforces "no quote, no deal" (the wiki marks that line as reasoning, unsourced); used for `opportunity_id` [operator, generalised in the wiki]; making a missing one block the quote is a pack default | wiki page only | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quotes-outside-the-crm.md · https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quote-order-mismatch.md |
| Early discount warning | discount discussed before the negotiation stage went with 39% lower win rates, over 4.2 million opportunities [vendor; correlational]; used for `early_discount` | Ebsta and Pavilion, "B2B sales benchmarks 2024" (2024-02): https://www.ebsta.com/wp-content/uploads/2024/02/B2B-Sales-Benchmarks-2024_.pdf | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/early-discounting.md |
| Approval SLA default of 8 business hours | resolution targets from 8 business hours for a basic quote request to 48 for complex; respond within 6 business hours [company]; a deal desk service level of one business day [company] | GitLab Handbook, "Deal Desk" (modified 2026-10-12): https://handbook.gitlab.com/handbook/sales/field-operations/sales-operations/deal-desk/ · Sourcegraph Handbook, deal desk (undated): https://github.com/sourcegraph/handbook | https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/quote-turnaround-time.md · https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/deal-desk-turnaround-time.md |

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
  - A part year needs `proration` or an agreed price. By days, the year's own length is the base
    (365 or 366); by months, whole contract months over 12.
  - Seats added mid-year take the volume tier of all the seats bought by then.
  - A total below zero blocks the quote.
- **Product rules, margin floors, payment terms, spend discounts and conditions.** Their kinds and
  settings follow what CPQ tools commonly offer; the wording, the code and these defaults are the
  pack's own: a broken product rule blocks unless it says `warn`; a missing fact keeps limits on and
  discounts off; a margin approval holds for exactly one shortfall; cost never leaves the internal files.
- **Invoice schedule.** Periods by months, the remainder on the last invoice of the year, one-time
  items on their start date, no invoice below zero.
- **Rounding.**
  - The line total is rounded once from unit × quantity × (1 − discount).
  - An uplifted unit price keeps two decimals more than the currency's minor unit or its
    starting price.
- **Effective discount.** The recurring net is measured against the same lines at catalogue list
  price, for the months each year covers.
- **Catalogue check.** The severities, and the worst case that stacks every automatic discount
  that can apply.
- **Deal process.** Business hours are Monday to Friday, 09:00 to 17:00 on the requester's
  clock, less the holidays the policy lists; mixed time zones are not assessed; at the SLA counts as within.
  Which discounts count as early (rep-given ones, not the rules' automatic ones).
- **Signing.** The default consent text. Matching a signer's email against the quote's
  signatory.
- **Approval binding.** What the quote hash covers, and checking `expires_on` against the
  quote's start date (refused on an undated quote).
- **Quote lint.** The placeholder patterns, the essentials and the templates they apply to
  (`order_form`), and the claim phrases.

The starter templates are the pack's own example wording, written for it. They are short,
labelled "example terms, not legal advice" in each template's `note` and in the warnings a seller gets, and not usable as contracts.
