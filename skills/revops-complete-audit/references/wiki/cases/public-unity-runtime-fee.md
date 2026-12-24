---
type: Case Study
title: "Public case: Unity announces a per-install fee, apologises and later cancels it (2023)"
description: "Unity announced a per-install Runtime Fee in September 2023, revised it ten days later with an apology for not consulting customers, and cancelled it in September 2024 in favour of seat price rises."
status: draft
tags: [case, public, pricing, billing, usage-based]
x-revops-case-profile: { model: seat-subscription, offering: software-platform, industry: "game engine software", era: 2023 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: gwo, resource: /sources/gameworldobserver-unity-runtime-fee-2023.md }
  - { id: tc, resource: /sources/techcrunch-unity-u-turn-2023.md }
  - { id: letter, resource: /sources/unity-open-letter-2023.md }
  - { id: cancel, resource: /sources/unity-cancels-runtime-fee-2024.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/pricing-change-surprises-customers.md }
  - { rel: illustrates, to: /areas/billing-collections.md }
  - { rel: illustrates, to: /areas/cpq-quoting.md }
---

# Public case: Unity announces a per-install fee, apologises and later cancels it (2023)

This is a public case, read in Unity's own blog posts and in two news reports. It covers the announcement and the reversals; the fee was revised before it was due to be billed, so it shows a meter change surprising customers at announcement, not on invoices.

## Situation

Unity sells a game engine on subscription plans (Personal, Plus, Pro, Enterprise). On 12 September 2023 it announced a Runtime Fee charged per game install, to take effect on 1 January 2024.[^gwo]

## What was wrong

- The change added a new meter: a game owed the fee once it passed both a revenue and a lifetime install threshold ($200k and 200k installs on Personal and Plus; $1 million and 1 million installs on Pro and Enterprise).[^gwo]
- Personal and Plus users would pay $0.20 for each install above the threshold; Pro started at $0.15 per install, lower at higher volumes.[^gwo]
- The install threshold counted lifetime installs, while installs before 2024 would not be charged.[^gwo]
- The announcement drew criticism from nearly all of the gaming community, and many developers threatened to leave the engine rather than pay.[^tc]
- Ten days later Unity apologised and said it should have spoken with more customers and taken in more of their feedback before announcing the policy.[^letter]

## What changed

- On 22 September 2023 Unity revised the policy: Unity Personal stayed free with its revenue cap raised from $100,000 to $200,000; no game under $1 million of trailing 12-month revenue would owe the fee; the fee would apply only from the next long-term-support version shipping in 2024; and liable games could pay a 2.5% revenue share or an amount based on new monthly users, whichever was lower, both self-reported.[^letter]
- On 12 September 2024 Unity's CEO cancelled the Runtime Fee for games customers and returned them to seat-based subscriptions.[^cancel] He wrote that Unity cannot pursue its mission in conflict with its customers, and that price increases need not take a novel and controversial new form.[^cancel]
- In its place, Unity announced that from 1 January 2025 Unity Pro would rise 8% to $2,200 a seat a year and Unity Enterprise 25%, and Unity said it would consider price increases only on an annual cycle.[^cancel]

## Results

The new meter was never billed to games customers in its announced form: it was revised within ten days and cancelled a year later.[^letter][^cancel] A news report judged that trust in Unity was seriously damaged.[^tc] The sources give no figures on customers lost.[^cancel]

## Lessons

- Unity's CEO separated the price rise from its form: he wrote that customers he spoke to understood price increases were needed to fund investment, but that they need not come in a novel form, and replaced the meter with a seat price increase.[^cancel]
- Unity's revision moved the calculation onto figures customers self-report from data they already have, rather than a count only Unity held.[^letter]
- Consulting customers before the announcement, rather than after, is the step Unity said it had skipped.[^letter]
- **Check to apply:** before any change to what is metered or how it is priced, model the new bill for the top 50 accounts and a sample of small ones, show each the figure and the data behind it, and record their response before the change is announced.
- **Evidence boundary:** company posts and news reports on one pricing change in one market (game developers). They show the reaction and the reversals; they don't show disputes, refunds or churn, because the fee was withdrawn before billing.

## How it transfers

- **What carries over:** Consult customers and model their new bills before changing what is metered; Unity apologised for not doing so and later replaced the new meter with a seat price rise.[^letter][^cancel]
- **What was specific to this case:** A game engine sold on seat-based subscription plans added a per-install meter based on counts only Unity held, and the games community reacted almost unanimously against it.[^gwo][^tc][^letter]
- **For a smaller or differently priced company:** A smaller company can run the same check by hand: compute the new bill for every account, speak to the ten most affected before announcing, and give at least one renewal cycle of notice. A seat-priced company adding a usage charge should check that customers can see the usage figure themselves before the first invoice.

[^gwo]: Game World Observer, "Unity pricing update explained", 2023-09-12 (news report).
[^tc]: TechCrunch, "Unity U-turns on controversial runtime fee and begs forgiveness", 2023-09-22 (news report).
[^letter]: Unity, "An open letter to our community", 2023-09-22.
[^cancel]: Unity, "Unity is canceling the Runtime Fee", 2024-09-12.
