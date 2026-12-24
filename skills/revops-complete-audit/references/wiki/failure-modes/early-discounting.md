---
type: Failure Mode
title: "Discounting before value is agreed"
description: "Reps offer or discuss discounts before the buyer has agreed the value, which goes with lower win rates and lower prices."
status: stable
tags: [sales, deal-desk]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: larkinwp, resource: /sources/larkin-hbs-wp-2013.md }
  - { id: bmz, resource: /sources/baker-marn-zawada-pricing-2010.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: hp, resource: /sources/sec-hp-pull-ins-order-2020.md }
  - { id: marvell, resource: /sources/sec-marvell-pull-ins-order-2019.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/average-discount-by-band.md }
  - { rel: fix_verified_by, to: /metrics/opportunity-win-rate.md }
---

# Discounting before value is agreed

## What happens

A rep mentions or offers a discount early, to create urgency or answer a price question, before the buyer has agreed what the product is worth to them. Price becomes the conversation, and the discount stays even when it wasn't needed.[^unsourced] In one vendor's 2024 data, discussing discount before the negotiation stage went with win rates 39% lower, and 24% of deals were discounted; that is a correlation.[^ebsta24] Price is a strong lever: across the largest 1,200 public companies, a 1% price rise lifted operating profit about 8.7%, and a 5% price cut needed an 18.5% volume rise to break even.[^bmz]

Two SEC orders show a related pattern, discounting to pull sales into the quarter, in channel and component sales rather than single deals. Neither shows when in a deal price was raised, and both companies settled without admitting or denying the findings.[^hp][^marvell] At [HP](../cases/public-hp-quarter-end-discount-pattern.md), quarter-end discounts to distributors from early 2015 created a pattern of lower sales in the first two months of each quarter and an expectation of larger discounts in the third, at lower margins.[^hp] At [Marvell](../cases/public-marvell-quarter-end-pull-ins.md), rebates, discounted prices, free products and extended payment terms pulled sales forward; pull-ins grew from $24 million in Q4 FY2015 to $64 million and then $77 million in the next two quarters.[^marvell]

## Signal

- Discount fields filled, or approvals requested, on deals before the negotiation stage.[^ebsta24]
- Discounts deepening in the last weeks of the quarter: in one enterprise software study, deals pulled into a quarter were discounted 6.2 points more.[^larkinwp]
- Sales low in the first two months of the quarter and discounts larger in the third, the pattern the SEC found at HP.[^hp]

## How to check

Ask SAL-Q03. Compare the stage at which discount was first recorded or requested with win rate and final discount.[^ebsta24]

Join each quote version to the stage at its timestamp and the approval record. A convenience sample mixing stages or multiple versions per deal can flag exceptions. It cannot establish a Discovery-only baseline or show that discounts lacked approval. For a deal-level rate, use distinct eligible deals quoted in the stage during the window and count deals with a verified discretionary discount once. Report approval exceptions and unavailable approval records separately.[^unsourced]

## Fix

- Lock discount fields and approval requests until the negotiation stage.[^ebsta24]
- Tie every discount to a give-get, such as a larger commitment, longer term, upfront payment, design-partner work or a two-year reference, from a published ladder.[^phrules][^abel]
- Price early deals from what the problem costs the buyer, and treat each pricing conversation as an experiment.[^koomen]
- Owner: sales leadership with the [Deal desk](../areas/deal-desk.md); RevOps sets the field rules.
- Common snag: reps move the discussion to email. Unapproved discounts shouldn't count toward quota.[^phrules]

## How to verify the fix

Fewer deals with a discount recorded before negotiation, a stable or lower average discount by band, and win rate holding or rising.[^ebsta24]

## What good looks like

- Discount appears only at or after the negotiation stage, and each has a recorded give-get.[^ebsta24][^phrules]
- The discount by week of quarter is flat, not rising at quarter end.[^larkinwp]

## Varies by segment

- [SMB](../segments/smb.md) and [product-led](../segments/plg.md) teams use a fixed ladder with no early negotiation.[^phrules]
- [Early-stage](../segments/early-stage.md) founders ask whether a 30% discount means removing 30% of the value.[^abel]
- Strongest in sales-led mid-market and enterprise deals, where reps have discretion.[^larkinwp]

[^ebsta24]: Ebsta and Pavilion, B2B sales benchmarks 2024, 4.2 million opportunities from its customers' CRMs, 2024-02 (vendor; correlational).
[^larkinwp]: Larkin, "The cost of high-powered incentives" (working paper), Harvard Business School, 2013-02-20.
[^bmz]: Baker, Marn and Zawada, "The payoff from investing in pricing capabilities", IndustryWeek, 2010-09-02 (consultancy analysis of public company economics).
[^abel]: Lenny's Podcast, "The ultimate guide to founder-led sales", with Jen Abel, 2024-11-24 (self-reported from client work).
[^koomen]: Koomen, "Enterprise sales for founders", Y Combinator, 2024-07-08.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hp]: US Securities and Exchange Commission, "In the Matter of HP Inc.", order, Release No. 33-10868, 2020-09-30 (settled findings).
[^marvell]: US Securities and Exchange Commission, "In the Matter of Marvell Technology Group, Ltd.", order, Release No. 33-10684, 2019-09-16 (settled findings).
