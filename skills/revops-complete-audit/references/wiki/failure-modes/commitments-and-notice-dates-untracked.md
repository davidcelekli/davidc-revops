---
type: Failure Mode
title: "Commitments and notice dates untracked after signing"
description: "Minimum-spend and committed-usage terms, auto-renewal and non-renewal notice windows, and price-uplift notice dates sit in the signed paper but nowhere in a system with an owner, so shortfalls, surprise renewals and missed uplift windows are found too late."
status: draft
tags: [closed-won, renewals, contracts, billing, usage]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
sources:
  - { id: carl, resource: /sources/ca-automatic-renewal-law.md }
  - { id: ny, resource: /sources/ny-gol-5-903.md }
  - { id: crowell, resource: /sources/crowell-ny-auto-renewal-2021.md }
  - { id: nge, resource: /sources/nge-ny-auto-renewal-ovitz.md }
  - { id: ftc, resource: /sources/ftc-negative-option-rule-2026.md }
  - { id: pwcbrk, resource: /sources/pwc-viewpoint-breakage-2025.md }
  - { id: snow, resource: /sources/snowflake-10k-fy2026.md }
  - { id: worldcc, resource: /sources/worldcc-contract-mgmt-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/closed-won-handoff.md }
  - { rel: occurs_in, to: /areas/renewals-expansion.md }
  - { rel: causes, to: /failure-modes/renewals-worked-late.md }
  - { rel: causes, to: /failure-modes/pricing-change-surprises-customers.md }
  - { rel: signalled_by, to: /metrics/commitment-burn-rate.md }
  - { rel: fix_verified_by, to: /metrics/renewal-opportunity-lead-time.md }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/enterprise.md }
---

# Commitments and notice dates untracked after signing

## What happens

A signed contract sets dates and amounts that matter long after the deal closes:

- a minimum annual spend or a committed amount of usage;
- the date by which either side must give notice not to renew;
- the notice needed before a price uplift;
- the window for ending the contract early.

If these stay in the PDF and never become dated fields with an owner, three things happen. Unused commitment surfaces at renewal as a shortfall or a write-off. The customer is surprised by an auto-renewal or an uplift. Or the seller misses its own window to raise prices or give notice.[^unsourced] In one contract-management body's research, contract value erodes by 8.6% a year on average, and the causes it lists include missed entitlements.[^worldcc]

**Commitments.** At Snowflake, customers commit to an amount of consumption for one to four years, billed annually in advance. The contracts generally can't be cancelled during the term. Unused capacity can roll into a later order, generally only when the customer buys more.[^snow] Snowflake says deferred revenue doesn't indicate future revenue, because recognition follows consumption.[^snow] Under the US revenue standard, a seller that expects customers to leave prepaid rights unused recognises that breakage in step with use. If it doesn't expect breakage, it recognises it when use becomes remote, and it updates the estimate every period.[^pwcbrk] So the burn of a commitment is both a renewal risk and a revenue question.

**Notice dates and the law.** Most US auto-renewal laws protect consumers, not businesses:

- **California.** The law applies to consumers buying for personal, family or household purposes. For those, a renewal notice must go out 15 to 45 days before an annual term renews, and a price change needs 7 to 30 days' notice.[^carl]
- **New York, consumers.** New York's 2021 consumer law excludes commercial contracts.[^crowell]
- **New York, businesses.** General Obligations Law 5-903 does reach business customers. An auto-renewal clause in a service, maintenance or repair contract can't be enforced unless the provider gives written notice 15 to 30 days before the customer's notice deadline.[^ny] Bloomberg conceded a data subscription's auto-renewal couldn't be enforced for lack of that notice and waived its early-termination fees.[^nge]
- **Federal.** A federal appeals court vacated the FTC's 2024 click-to-cancel rule in 2025. The FTC has since published only an advance notice for a new rule: its comment period closed in April 2026, and as of December 2026 no proposed rule has followed.[^ftc]

For most business contracts, the notice windows are whatever the contract says, so the contract record is the only place they live.[^ny][^unsourced]

## Signal

- [Commitment burn rate](../metrics/commitment-burn-rate.md) shows customers far behind their commitment late in the term, with no renewal conversation started.[^unsourced]
- Renewals or uplifts disputed because the customer didn't expect them (see [Pricing or meter change surprises customers](pricing-change-surprises-customers.md)).[^unsourced]
- No CRM or billing field holds the notice deadline, the uplift notice date or the committed amount.[^unsourced]
- Renewal opportunities are created after the notice deadline has passed ([Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md)).[^unsourced]

## How to check

- Take 20 recent contracts. For each, find the committed amount, the renewal notice deadline, the uplift notice requirement and any early-termination window in the signed paper. Check that each is a dated field in the CRM or billing system with an owner.[^unsourced]
- For committed contracts, compare usage to date with the commitment and the share of the term passed.[^snow]
- For New York service contracts with auto-renewal, and for any consumer contracts in California, check that the required notices were sent in their windows.[^ny][^carl]

## Fix

- **Turn terms into dated fields at close.** Committed amount, notice deadline, uplift notice date and early-termination window are filled from the signed paper during the closed-won check, with the clause cited.[^unsourced]
- **Tasks before each deadline.** The renewal or account owner gets a task far enough ahead of every notice deadline to act. For New York service contracts that includes sending the 5-903 notice 15 to 30 days before the customer's deadline.[^ny][^nge]
- **Watch burn during the term.** Customers behind on a commitment get a usage review well before renewal, not a shortfall bill at the end. Finance updates its breakage estimate from the same data.[^pwcbrk][^snow]
- **Send uplift notices on time,** as the contract requires, and, for consumer plans in California, 7 to 30 days before the change.[^carl]
- Owner: order management or deal desk for the fields; renewals or customer success for the deadlines; finance for breakage. Common snag: the fields get filled at close but not updated when an amendment changes them.[^unsourced]

## How to verify the fix

A repeat sample of contracts shows every commitment and notice date in a dated field with an owner. [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md) shows renewals opened before their notice deadlines. Disputed renewals and uplifts fall.[^unsourced]

## What good looks like

- Every contract's commitment, notice deadline and uplift notice date is a dated field, filled from the signed paper.[^unsourced]
- Renewal work starts before the notice deadline, not the term end.[^unsourced]
- Commitment burn is reviewed during the term, and finance's breakage estimate uses the same figures.[^pwcbrk]
- Legally required notices are sent in their windows.[^ny][^carl]
- **By company type:**
  - Self-serve consumer plans need California-style notices.[^carl]
  - Business contracts in New York need 5-903 notices.[^ny]
  - [Usage-based](../segments/usage-based.md) and committed-spend sellers need in-term burn reviews.[^snow]

## Varies by segment

- **Committed-spend and [usage-based](../segments/usage-based.md) sellers** carry the shortfall and breakage risk.[^snow][^pwcbrk]
- **[Enterprise](../segments/enterprise.md) contracts** carry negotiated notice and uplift terms.[^unsourced]
- **Consumer subscriptions** carry statutory notice rules.[^carl]

[^carl]: California Business and Professions Code sections 17600–17606, as amended by AB 2863 (Stats. 2024, ch. 515).
[^ny]: New York General Obligations Law section 5-903.
[^crowell]: Crowell & Moring, "New York Significantly Toughens Laws on Automatically Renewing and Continuous Contracts", 2021-01-05.
[^nge]: Neal, Gerber & Eisenberg, "Contract Auto-Renewals Not Necessarily So 'Automatic' as Recent NY Case Demonstrates", reposted 2018-08-01.
[^ftc]: Federal Trade Commission, final rule restoring the Negative Option Rule, Federal Register 2026-02866, 2026-02-12; advance notice of proposed rulemaking, 91 FR 12318, 2026-03-13.
[^pwcbrk]: PwC Viewpoint, Revenue from contracts with customers, section 7.4 "Unexercised rights (breakage)", 2025-09-15.
[^snow]: Snowflake Inc., Form 10-K for fiscal year ended 2026-01-31.
[^worldcc]: World Commerce & Contracting, contract management white paper, August 2025.
[^unsourced]: The agent's reasoning; needs a source.
