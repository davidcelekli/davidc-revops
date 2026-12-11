---
type: Failure Mode
title: "Side terms agreed outside the deal desk"
description: "Reps agree terms by email, in side letters or by hand on the order form, so finance, billing and revenue recognition never see them."
status: stable
tags: [deal-desk, contracts, revenue-recognition]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: worldcc, resource: /sources/worldcc-contract-mgmt-2025.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/deal-desk.md }
  - { rel: occurs_in, to: /areas/closed-won-handoff.md }
  - { rel: occurs_in, to: /areas/finance-revenue-recognition.md }
  - { rel: signalled_by, to: /metrics/non-standard-deal-share.md, note: "a share far below peers' can mean terms are hidden, not absent" }
  - { rel: fix_verified_by, to: /metrics/non-standard-deal-share.md }
---

# Side terms agreed outside the deal desk

## What happens

A rep promises something the contract doesn't say: an extra month free, a right to cancel, a future feature, a price lock, a delivery date. The promise lives in an email, a side letter, or a line typed by hand on the order form. The deal desk never reviewed it, and finance never sees it. One public company found it had recognised revenue without considering such extra-contractual terms.[^evolv]

The cost shows up later:

- **Revenue recognition.** Revenue depends on every promise in the contract: the performance obligations and the price.[^deloitte] One public company reported a material weakness: it had recognised revenue without considering extra-contractual terms in sales agreements, and information flowed poorly from sales to accounting.[^evolv]
- **Billing and leakage.** One analyst firm names manual data transfer between quote and contract, and bypassed approvals, as causes of lost revenue.[^mgi] A contracting association puts average value lost through contracts at 8.6%.[^worldcc]

## Signal

- Free-text "special terms" on order forms, with no approval record; one company requires every non-standard element on the quote to be approved.[^gitorder]
- Customers quoting promises at onboarding or renewal that nobody internal recognises.[^unsourced]
- Billing disputes or lost revenue traced to manual transfer between quote and contract.[^mgi]
- Audit findings or restated revenue on specific deals.[^evolv]

## How to check

- Ask DDK-Q03 and DDK-Q04 on [Deal desk](../areas/deal-desk.md).
- Sample ten recent closed-won deals. Compare the signed documents, including any order-form additions, with what is in the CRM and the billing system, the kind of gap behind one company's material weakness.[^evolv]
- Ask finance whether any revenue adjustment last year came from a term it learned about after signing.[^evolv]

## Fix

- **One path for any non-standard term.** Every term outside the approved standard goes through the deal desk before the quote is sent, and a changed quote is approved again.[^gitorder]
- **Get terms to finance before signing.** The public company above fixed its weakness with a new deal desk policy, sales certifications and contract attestations, so that all financially significant terms reach accounting and finance before signature.[^evolv]
- **Lock the order form.** Replace free text with structured, approved clauses where possible; any remaining free text needs approval, like any non-standard element on the quote.[^gitorder]
- **Roadmap promises need their own approval.** At one company, a deal that depends on a future release needs approval from several stakeholders, including executives, before legal drafts the language.[^gitdd]
- **Owner:** the deal desk runs the process; finance owns the attestation, as in one public company's fix.[^evolv]
- **Common snag:** a slow process pushes reps off the record. Keep the standard path fast; one company targets a deal desk response within 6 business hours.[^gitdd] See [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md).

## How to verify the fix

- A sample of signed contracts matches the CRM and billing records with no unapproved terms.[^unsourced]
- No revenue adjustments come from terms found after signing.[^evolv]
- Non-standard deal share rises at first, because hidden terms become visible, then settles (an expectation, not a measured result).[^unsourced]

## What good looks like

- Every signed contract's terms appear on an approved quote or an approved exception record.[^gitorder][^unsourced]
- Finance and accounting see every financially significant term before signature.[^evolv]
- Sellers confirm, at signature, that no other promises were made.[^evolv]
- **By company type:** where only enterprise deals may redline, as at one operator's company,[^operator] mid-market side terms can only enter through order-form additions or emails, so those need checking.[^operator]

## Varies by segment

- **SMB and product-led:** standard paper with no redlines below a deal-size floor leaves little room for side terms.[^phrules]
- **Enterprise:** redlines put terms in the contract, which is safer, but roadmap promises need their own approval.[^gitdd]
- **Physical products and hardware:** one hardware company's material weakness came from extra-contractual terms in sales agreements.[^evolv]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed 2026-03.
[^deloitte]: Deloitte, "Revenue recognition: the five steps" (ASC 606 summary), 2025-11-24.
[^mgi]: MGI Research, revenue leakage research note, 2025-12-19.
[^worldcc]: World Commerce & Contracting, contract management summary, 2025-08.
[^gitorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^gitdd]: GitLab Handbook, "Deal desk", modified 2026-10-12.
[^phrules]: PostHog Handbook, "Contract rules", undated.
