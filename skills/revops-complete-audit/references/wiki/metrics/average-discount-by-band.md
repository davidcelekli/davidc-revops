---
type: Metric
title: "Average discount by band"
description: "Average discount off list price on closed-won deals, cut by deal-size band, segment, approval level and week of the quarter."
status: stable
tags: [deal-desk, pricing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.average_discount_by_band
x-revops-synonyms: []
x-revops-hint: "Closed-won deals in the quarter only; discount = 1 - net/list per line, averaged weighted by list value (median alongside), cut by deal-size band and week of quarter; free and 100% promotional items reported separately."
x-revops-spec: { kind: ratio, unit: percent, aggregation: weighted_mean, stats: [median], window: quarter, cohort: closed_in_period, grain: opportunity, excludes: [free_or_promotional, test_accounts], splits: [deal_size_band, segment, approval_level, week_of_period], direction: lower_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: larkinwp, resource: /sources/larkin-hbs-wp-2013.md }
  - { id: posthog, resource: /sources/posthog-contract-rules.md }
  - { id: poyar, resource: /sources/poyar-annual-plans-2025.md }
  - { id: sfappr, resource: /sources/salesforce-advanced-approvals.md }
  - { id: guidewire, resource: /sources/guidewire-10k-fy2023.md }
  - { id: vertice, resource: /sources/vertice-avg-discount-q3-2026.md }
  - { id: saastrdisc, resource: /sources/saastr-confounding-discounting.md }
  - { id: baker, resource: /sources/baker-marn-zawada-pricing-2010.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: owned_by, to: /roles/deal-desk.md, note: "with finance" }
  - { rel: measures, to: /areas/deal-desk.md }
  - { rel: measures, to: /areas/cpq-quoting.md }
---

# Average discount by band

## Definition

The average discount given off list price on closed-won deals, reported in bands rather than as one number. The bands that matter: deal size, segment, the approval level the discount reached, and the week of the quarter the deal closed, because discounts deepen at quarter end.[^larkinwp]

## Formula

- **Per deal:** discount = 1 − (net price ÷ list price), at line-item level, summed to the deal by list value.[^unsourced]
- **Average:** Σ(list value × discount) ÷ Σ list value for the deals in the band (value-weighted), with the median alongside.[^unsourced]
- **Window:** closed-won deals in the quarter, cut by week of quarter; trend over at least four quarters.[^unsourced]
- **Exclude:** free trials, internal and partner demo licences, and 100% promotional credits, reported separately.[^unsourced]
- **Usage deals:** measure the discount on committed credits; report the overage premium separately. One operator priced credits as credits × list price × (1 − discount) and overage 40–50% above the committed price.[^operator]

## When and how it is measured

From quote lines or opportunity products, after close. Needs list price stored on each line, not only net price.[^unsourced] Review quarterly with the deal desk and finance, and look at the week-of-quarter cut before the quarter's last month.[^larkinwp] Discounts recur: $75K off a $200K deal is about $300K over four years, so measure on the full contract.[^saastrdisc]

## Benchmarks

No independent benchmark for B2B software discount levels was found. What exists:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One enterprise software vendor, on-premise | Deals pulled into a quarter for commission reasons discounted 6.2 points more; nearly 70% of deals closed on the quarter's last day; lower-than-needed pricing cost an estimated 6–8% of revenue | 2013 working paper, one firm's deal data | Larkin[^larkinwp] | research |
| Same vendor | Approval matrix: reps up to 20%, then 30%, 40%, 60%, the chief executive above | 2013 | Larkin[^larkinwp] | research |
| One product-led, usage-priced company | Published ladder: 20% at $25–59k a year up to 40% at $500–999k, only for upfront payment | undated | PostHog contract rules[^posthog] | company |
| Self-serve pricing pages of large cloud companies | Median annual-plan discount 20% off the monthly price | 2025-06 | Poyar[^poyar] | practitioner |
| Enterprise buyers, $50K+ ACV | Many expect 10–20% off; large buyers wait for period end for the biggest discount 7–8 times in 10 | undated, author's estimate | SaaStr[^saastrdisc] | practitioner |
| Vendor training example | Above 25% to the sales manager, above 50% to a senior vice president | undated, not a benchmark | Salesforce Trailhead[^sfappr] | vendor |
| Buyers on one spend-management platform | Savings off list above 24% in all 16 categories: AI 41.54%, sales tools 38.22%, ERP 36.66%, productivity 36.27%, development 31.40%, design 26.72%, IT infrastructure 24.38% | Q3 2026 preliminary, over $75bn of spend | Vertice[^vertice] | vendor (buyer-side) |
| One disguised manufacturer | Routine discounts and allowances cut the base price 25%; pocket margins ranged from 55% to −15%; about a quarter of orders below break-even | 2010, consultants' case | Baker, Marn and Zawada[^baker] | research |

The sources disagree on what a discount means: Vertice measures buyer-reported savings off list, not sellers' approval bands,[^vertice] and a practitioner deliberately sets list about 20% above the modelled price so discounts are planned.[^saastrdisc]

## What good looks like

- List price is stored on every quote line, so discount can be measured at all.[^unsourced]
- Discount rises with deal size or commitment in a planned way, as in a published ladder.[^posthog]
- The average discount in the quarter's last two weeks is no deeper than in the rest of the quarter.[^larkinwp]
- **By company type:** product-led and self-serve companies discount mainly for annual or upfront payment;[^poyar][^posthog] enterprise discounts are larger and negotiated, so the band and quarter-end cuts matter most.[^larkinwp][^saastrdisc] Sellers of AI and sales tools should compare with those categories rather than a software-wide average.[^vertice]

## Pitfalls

- Inflated list prices make discounts look large; check net price per unit too.[^unsourced]
- The invoice discount isn't the whole leak: allowances, financing and freight can cut the realised price further.[^baker]
- Multi-year and ramp deals: measure on the total contract, not the first year, or the ramp looks like a discount.[^unsourced]
- Quarter-end bunching may come from the compensation plan, not the deal desk.[^guidewire][^larkinwp]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^larkinwp]: Larkin, "The cost of high-powered incentives" (working paper), Harvard Business School, 2013-02-20.
[^posthog]: PostHog Handbook, "Contract rules", undated.
[^poyar]: Poyar, "How to sell annual plans", 2025-06-18.
[^sfappr]: Salesforce Trailhead, "Configure sales approval steps", undated.
[^guidewire]: Guidewire Software, 10-K for the fiscal year ended 2023-07-31.
[^vertice]: Vertice, "Average discount from list price", Q3 2026 preliminary, 2026-10 (buyer-side vendor).
[^saastrdisc]: Lemkin, "The confounding logic of discounting", SaaStr (practitioner; estimates are the author's).
[^baker]: Baker, Marn and Zawada, "The payoff from investing in pricing capabilities", IndustryWeek, 2010 (consultants' analysis).
