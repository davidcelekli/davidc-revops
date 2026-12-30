# CPQ: limits, lenses and shared definitions

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What the skill cannot do or prove, the pricing-model and segment lenses, the definitions shared with revops-deal-desk and the wiki pages it is grounded in, moved verbatim from SKILL.md.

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
