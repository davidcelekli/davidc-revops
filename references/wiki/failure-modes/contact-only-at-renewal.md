---
type: Failure Mode
title: "Customers contacted only at renewal"
description: "Nobody talks to the customer between kickoff and the renewal, so falling adoption, a lost champion or new needs are found only when the contract is up."
status: stable
tags: [customer-success, retention, cadence]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glcadence, resource: /sources/gitlab-csm-cadence-ebr.md }
  - { id: glrenew, resource: /sources/gitlab-csm-renewals.md }
  - { id: tunguz, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: gsratio, resource: /sources/gainsight-csm-ratio-2022.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: berner, resource: /sources/firstround-berner-cs-2024.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/customer-success.md }
  - { rel: signalled_by, to: /metrics/idle-owned-account-rate.md, note: "customer accounts with an owner but no recent contact" }
  - { rel: signalled_by, to: /metrics/product-adoption-depth.md, note: "adoption falls with nobody noticing" }
  - { rel: fix_verified_by, to: /metrics/idle-owned-account-rate.md }
  - { rel: fix_verified_by, to: /metrics/gross-revenue-retention.md, note: "over the following renewal cycle" }
  - { rel: causes, to: /failure-modes/renewals-worked-late.md }
---

# Customers contacted only at renewal

## What happens

After kickoff, the customer hears from the company only when the renewal is due. By then a champion
may have left or usage may have dropped. Losing the champion and failed onboarding are two of the
most common causes of churn in one investor's experience, and neither is visible without regular
contact.[^skok] One operator put it simply: the secret to renewals is regular contact, not waiting
for the renewal date.[^operator]

It usually happens because CSMs carry more accounts than they can call, or because nobody owns the
account after onboarding, often after a handoff that lost the deal's context.[^murphy]

## Signal

- Customer accounts with no logged meeting in the last 60–90 days; see [Idle owned account rate](../metrics/idle-owned-account-rate.md).
- Renewal calls that discover a new decision-maker, or a churn decision already made.[^unsourced]
- Expansion found only at renewal, never mid-term, the opposite of the operator's experience that check-ins surface new needs.[^operator]

## How to check

- Ask CSM-Q03 and CSM-Q04 on the [Customer success](../areas/customer-success.md) page.
- Pull the last customer meeting date per account and compare it with the tier's cadence.

## Fix

- **Set a cadence by tier.** One large company holds calls weekly during onboarding and at least every two weeks after.[^glcadence] The operator's teams ran near-weekly calls for high-touch accounts and every two to three weeks elsewhere.[^operator] Low tiers get a pooled, scaled programme instead of a named CSM.[^tunguz]
- **Size the team to the cadence.** One vendor's customer data shows about 22 high-touch, 49 mid-touch and 144 low-touch accounts per CSM;[^gsratio] one practitioner says capacity has only segment rules of thumb, set by contract value and support need.[^berner]
- **Add risk triggers.** Falling usage or health starts an extra check-in.[^operator]
- **Review red accounts with sales.** A joint escalated or red-accounts meeting forces the two teams to agree on resourcing.[^berner]
- **Start renewal planning early.** One company prompts the CSM four months before renewal;[^glrenew] the operator's teams started at 120 days, earlier for riskier accounts.[^operator]
- **Measure CS on retained revenue,** not activity, so contact is aimed at renewals: one practitioner measures CS on renewal rate and revenue from managed customers.[^lemkin13]
- **Owner:** the CS leader sets cadence; RevOps reports compliance.[^unsourced]
- **Common snag:** calls happen but are not logged; sync calendar meetings to the CRM before measuring.[^unsourced]

## How to verify the fix

Share of accounts contacted within cadence rises, renewals stop surfacing surprises, and
[Gross revenue retention](../metrics/gross-revenue-retention.md) holds or improves over the next renewal cycle.

## What good looks like

- High-touch accounts meet at least every two weeks after onboarding.[^glcadence][^operator]
- Renewal planning starts about four months before the renewal date.[^glrenew][^operator]

## Varies by segment

- **Usage-based:** revenue falls the month usage falls, so contact has to follow usage; the operator's teams also treated surges in consumption as a reason to call.[^operator]
- **Product-led and SMB:** one-to-one cadence is unaffordable; contact is in-product and by email, with a pooled team.[^tunguz]
- **Enterprise and complex deals:** named relationships and regular meetings.[^tunguz]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glcadence]: GitLab Handbook, "Cadence calls" and executive business reviews, undated, read 2026-12-11.
[^glrenew]: GitLab Handbook, "CSM renewals", undated, read 2026-12-11.
[^tunguz]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^gsratio]: Mehta and Reddy, "What is the right CSM to customer ratio?", Gainsight, 2022-07-29 (vendor).
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^murphy]: Murphy, "The handoff is where CS goes to die", 2026.
[^berner]: First Round Review, In Depth, "A customer success masterclass" with Stephanie Berner, 2024-02-01.
[^lemkin13]: Lemkin, "Customer success managers: hire early and no squishy goals", SaaStr, c. 2013.
