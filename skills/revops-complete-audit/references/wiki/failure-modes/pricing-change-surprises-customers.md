---
type: Failure Mode
title: "Pricing or meter change surprises customers"
description: "A price increase or a change in what is metered reaches customers' invoices before they understand it, leading to disputes, refunds and churn."
status: stable
tags: [billing, pricing, usage-based]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: cursor, resource: /sources/cursor-pricing-clarification-2025.md }
  - { id: clay, resource: /sources/clay-pricing-memo-2026.md }
  - { id: atlnotice, resource: /sources/atlassian-fy26-cloud-pricing-notice.md }
  - { id: sfprice, resource: /sources/salesforce-pricing-update-2025.md }
  - { id: zendesk, resource: /sources/zendesk-outcome-pricing-2024.md }
  - { id: a16zcio, resource: /sources/a16z-enterprise-ai-cio-2025.md }
  - { id: cpaper, resource: /sources/common-paper-benchmark.md }
  - { id: baker, resource: /sources/baker-marn-zawada-pricing-2010.md }
  - { id: gwo, resource: /sources/gameworldobserver-unity-runtime-fee-2023.md }
  - { id: tc, resource: /sources/techcrunch-unity-u-turn-2023.md }
  - { id: unityletter, resource: /sources/unity-open-letter-2023.md }
  - { id: unitycancel, resource: /sources/unity-cancels-runtime-fee-2024.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/billing-collections.md }
  - { rel: occurs_in, to: /areas/cpq-quoting.md }
  - { rel: signalled_by, to: /metrics/days-sales-outstanding.md, note: "disputed invoices are paid late" }
  - { rel: signalled_by, to: /metrics/logo-churn-rate.md }
  - { rel: fix_verified_by, to: /metrics/gross-revenue-retention.md }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/hybrid-pricing.md }
  - { rel: applies_to, to: /segments/plg.md }
---

# Pricing or meter change surprises customers

## What happens

A company raises prices or changes its meter (for example from a request allowance to a dollar amount of usage). The pull to do it is strong: for the largest 1,200 public companies, one consultancy analysis estimated that a 1% price rise would lift operating profit by about 8.7% on average.[^baker] Billing applies the change, but customers weren't told clearly, can't see their usage, or don't know whether their old plan still applies. Invoices are disputed and refunds follow.[^cursor]

The public case: in mid-2025 Cursor moved its Pro plan from 500 requests a month to $20 of usage at API rates. Its communication about what stayed unlimited was unclear, and it refunded unexpected charges from 16 June to 4 July 2025.[^cursor]

A new meter can surprise customers at announcement, before any invoice. On 12 September 2023 [Unity](../cases/public-unity-runtime-fee.md) announced a per-install Runtime Fee from 1 January 2024, for example $0.20 per install above the thresholds on its Personal and Plus plans.[^gwo] A news report said nearly all of the gaming community criticised it and many developers threatened to leave the engine.[^tc] Ten days later Unity apologised, said it should have spoken with more customers before announcing, and revised the terms.[^unityletter] On 12 September 2024 it cancelled the fee for games customers and instead raised Unity Pro 8% to $2,200 a seat a year and Unity Enterprise 25% from 1 January 2025.[^unitycancel]

## Signal

- A spike in billing tickets, disputes or refunds in the month after a change.[^cursor]
- Public criticism and threats to switch supplier in the days after an announcement, before any invoice, as Unity met in 2023.[^tc]
- Customers asking which plan they are on, or whether the old price still applies.[^unsourced]
- Overdue invoices rising after the change, in [Days sales outstanding](../metrics/days-sales-outstanding.md), and churn on the changed plan, in [Logo churn rate](../metrics/logo-churn-rate.md).[^unsourced]

## How to check

Ask BIL-Q06. For the last price or meter change, list the notice date, effective date, who moved when, refunds and disputes in the following two months, and churn on the affected plans.

## Fix

- Give dated notice before the effective date. Atlassian notified customers on 19 Aug 2025 of increases effective 15 Oct 2025, about eight weeks.[^atlnotice]
- Phase increases in at renewal rather than mid-term, as Atlassian did and as Clay did for enterprise customers.[^atlnotice][^clay]
- When the meter itself changes, offer a choice window; Clay gave existing customers 30 days to choose to keep a legacy plan.[^clay]
- Show usage in the product, so customers see the effect before the invoice, as Zendesk's dashboard does.[^zendesk]
- Change prices by edition where possible, as Salesforce did with a 6% average increase on two editions only.[^sfprice]
- Owner: product and finance decide the change; RevOps and billing own the notice, the migration rule and the invoice.[^unsourced]
- Common snag: buyers already worry about unpredictable cost with outcome pricing, so a meter change meets suspicion.[^a16zcio]

## How to verify the fix

On the next change, refunds and disputes stay near their normal level, and [Gross revenue retention](../metrics/gross-revenue-retention.md) on affected plans holds over the following two quarters.[^unsourced]

## What good looks like

- Every change has a written notice, an effective date and a rule for when each customer group moves.[^atlnotice][^clay]
- Customers can see their usage before the first new invoice.[^zendesk]
- A refund rule for unexpected charges is ready before launch.[^cursor][^unsourced]
- Contractual uplifts are applied as written; 29% of signed agreements in one vendor's benchmark carry one, most often 5–8%.[^cpaper]
- **By company type:** seat-subscription incumbents raise list prices by edition and phase them in at renewal (Atlassian, Salesforce);[^atlnotice][^sfprice] AI-native companies change the meter itself and need opt-outs (Cursor, Clay).[^cursor][^clay]

## Varies by segment

Worst in [usage-based](../segments/usage-based.md), [hybrid pricing](../segments/hybrid-pricing.md) and [product-led](../segments/plg.md) businesses, where customers see the change only on the charge, as Cursor's customers did.[^cursor] Enterprise subscriptions usually take the change at renewal.[^atlnotice]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^cursor]: Cursor, "Clarifying our pricing", 2025-07-04.
[^clay]: Clay, pricing memo (published), 2026-03-11.
[^atlnotice]: Atlassian, "Notice of FY26 cloud pricing changes", 2025-09.
[^sfprice]: Salesforce, pricing update, 2025-06-17.
[^zendesk]: Zendesk, outcome-based pricing announcement, 2024-08-28.
[^a16zcio]: Andreessen Horowitz, "How 100 enterprise CIOs are building and buying gen AI in 2025", 2025-06-10.
[^cpaper]: Common Paper, contract benchmark, second edition, 2024 (vendor).
[^baker]: Baker, Marn and Zawada, "The payoff from investing in pricing capabilities", IndustryWeek, 2010 (consultancy analysis).
[^gwo]: Game World Observer, "Unity pricing update explained", 2023-09-12 (news report).
[^tc]: TechCrunch, "Unity U-turns on controversial runtime fee and begs forgiveness", 2023-09-22 (news report).
[^unityletter]: Unity, "An open letter to our community", 2023-09-22.
[^unitycancel]: Unity, "Unity is canceling the Runtime Fee", 2024-09-12.
