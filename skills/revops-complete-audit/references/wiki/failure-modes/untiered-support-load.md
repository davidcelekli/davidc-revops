---
type: Failure Mode
title: "Support load with no tiers"
description: "Every customer shares one support queue with one target, so low-revenue accounts take most support time while high-revenue accounts wait."
status: stable
tags: [customer-support, customer-success]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: phsupport, resource: /sources/posthog-customer-support.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: csmratio, resource: /sources/gainsight-csm-ratio-2022.md }
  - { id: tunguz, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: tcpls, resource: /sources/techcrunch-product-led-sales-2023.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: freshworks, resource: /sources/freshworks-cx-benchmark-2026.md }
  - { id: gartner, resource: /sources/cxtoday-gartner-self-service-2024.md }
  - { id: dixon, resource: /sources/dixon-freeman-toman-hbr-2010-effort.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/customer-support.md }
  - { rel: signalled_by, to: /metrics/tickets-per-account-by-tier.md }
  - { rel: signalled_by, to: /metrics/first-response-time.md }
  - { rel: fix_verified_by, to: /metrics/tickets-per-account-by-tier.md }
  - { rel: fix_verified_by, to: /metrics/first-response-time.md }
  - { rel: fix_verified_by, to: /metrics/customer-satisfaction-score.md }
---

# Support load with no tiers

## What happens

All customers share one queue and one response target, answered first in, first out. Small accounts
are many and raise most of the tickets, so they take most of the support team's time, while the
accounts that carry most of the revenue wait in the same line.[^operator]

In the operator's example at one B2B software company, the enterprise tier (about
20% of clients, about 70% of revenue) raised about 25% of tickets; the lowest tier (about half of
clients) raised about 55%.[^operator] Revenue concentration like this is common: at one public software
company about 590 customers made up about 72% of recurring revenue.[^datadog]

## Signal

- Ticket share for the lower tiers far above their revenue share; see [Tickets per account by tier](../metrics/tickets-per-account-by-tier.md).[^operator]
- [First response time](../metrics/first-response-time.md) for enterprise no better than for small accounts; on one vendor's platform enterprise customers already waited longest at the median.[^freshworks]
- The same how-to questions coming up again and again from new, small customers.[^operator]

## How to check

Ask SUP-Q02 and SUP-Q03 on [Customer support](../areas/customer-support.md). Then join last quarter's
tickets to accounts and compute ticket share and first response by tier. If many tickets have no
account, fix that first; the split can't be computed without it.[^unsourced]

## Fix

- **Set tiers and targets.** Tie a support tier to each plan and publish a first-response target per tier; one product-led company uses 72 hours for pay-as-you-go, 48 and 24 hours for two paid tiers, and 8 hours for enterprise.[^phsupport]
- **Build self-serve help from the tickets.** Write an FAQ and knowledge base from the most common lower-tier topics, and link articles in replies.[^operator]
- **Fix onboarding.** Teach new customers what keeps tripping them up before they raise a ticket.[^operator] Failed onboarding is also a top churn cause in one practitioner's view.[^skok]
- **Spend the freed time on enterprise.** A named contact, a faster target and escalation to the CSM for the top tier.[^operator]
- **Owner:** the head of support, with RevOps owning account and tier data and CS owning onboarding content.[^unsourced]
- **Common snag:** deflection counted as success while customers give up. Only 14% of issues were fully resolved in self-service in one customer survey, and many repeat contacts come from downstream issues, so track repeat contacts and satisfaction next to ticket volume.[^gartner][^dixon]

## How to verify the fix

Over two or three quarters, the lowest tier's ticket share falls towards its share of clients,
enterprise first response meets its target, and satisfaction holds in every tier.[^operator]

## What good looks like

- Every plan has a support tier and a written first-response target, and the queue sorts by it.[^phsupport]
- Ticket share and revenue share are reported side by side for each tier each quarter.[^operator]
- Enterprise accounts have a named contact and an escalation path to their CSM.[^operator]
- Support tiers mirror CS coverage: high-touch for large contracts, pooled for small.[^csmratio][^tunguz]

## Varies by segment

- **Hybrid and PLG motions:** worst where many small self-serve accounts sit next to a few large sales-led ones.[^tcpls][^operator]
- **API products:** developers adopt through self-service, so docs carry most of the load.[^twilio]
- **Enterprise-only firms:** rarely suffer from it; their risk is a slow route to engineering.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^phsupport]: PostHog Handbook, "Customer support", undated.
[^datadog]: Datadog, Form S-1, 2019.
[^csmratio]: Gainsight, "What is the right CSM to customer ratio?", 2022-07-29 (vendor).
[^tunguz]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^tcpls]: "The rise of product-led sales", TechCrunch, 2023-01-25.
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^twilio]: Twilio, Form S-1, 2016-10-07.
[^freshworks]: Freshworks, "Customer service benchmark report 2026", 2026 (vendor).
[^gartner]: CX Today, "Only 1 in 7 customer service queries resolved with self-service, Gartner study finds", 2024-08-19.
[^dixon]: Dixon, Freeman and Toman, "Stop trying to delight your customers", Harvard Business Review, July-August 2010 (CEB sold the CES method).
