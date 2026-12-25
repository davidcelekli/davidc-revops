---
type: Failure Mode
title: "Lost deals never reopened"
description: "Deals lost for reasons that expire (timing, budget, no decision, a competitor's contract) are closed with no revisit date or owner, so nobody returns when the reason no longer holds."
status: draft
tags: [pipeline, sales, win-loss]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
sources:
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: phsales, resource: /sources/posthog-handbook-new-sales.md }
  - { id: phcrm, resource: /sources/posthog-crm-handbook.md }
  - { id: jolt, resource: /sources/hbr-dixon-mckenna-indecision-2022.md }
  - { id: duoletter, resource: /sources/duolingo-q2-2026-shareholder-letter.md }
  - { id: duoblog, resource: /sources/duolingo-resurrected-users-2017.md }
  - { id: ugout, resource: /sources/usergems-outreach-case.md }
  - { id: uggh, resource: /sources/usergems-greenhouse-case.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: fleet, resource: /sources/fleet-handbook-closed-lost.md }
  - { id: glchamp, resource: /sources/gitlab-handbook-usergems-champions.md }
  - { id: vomberg, resource: /sources/vomberg-homburg-gwinner-2020-reacquisition.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/lost-deal-return-rate.md }
  - { rel: fix_verified_by, to: /metrics/lost-deal-return-rate.md }
---

# Lost deals never reopened

## What happens

A deal is lost because the buyer had no budget this year, chose not to decide, or signed with a competitor. Those reasons expire: budgets reset, the decision comes back, the competitor's contract ends. But the record is closed with only a reason, so no one owns the account and no date says when to look again. 40–60% of deals in one study of over 2.5 million sales conversations ended with buyers who never decided,[^jolt] so the pool of losses whose reason may expire is large. When a lost buyer does come back, the new opportunity can't be linked to the old loss, so the company can't tell whether returning to lost deals pays.

## Signal

- Closed-lost records carry a reason but no revisit date, follow-up task or owner.[^gitstages]
- Losses for timing, budget, no decision or a competitor make up a large share of losses, and few of those accounts have a later opportunity.[^unsourced]
- New opportunities on previously lost accounts aren't linked to the earlier loss, so the return rate can't be measured.[^unsourced]
- Sellers who owned lost deals have left, and their lost accounts were never reassigned.[^unsourced]

## How to check

Ask PIP-Q18 and PIP-Q19. With an opportunity export that has an account column, measure the [Lost-deal return rate](../metrics/lost-deal-return-rate.md) for losses 6 to 24 months old, split by loss reason, and count losses whose reason has expired with no later opportunity. revops-win-loss lists them with the rule behind each date.

## Fix

- **Record when to come back, not only why it was lost.** GitLab asks sellers at closed lost to find a time to follow up, using the expiry date of the buyer's current contract.[^gitstages] PostHog has lost renewals set a reminder when a roadmap change could win the customer back.[^phcrm] Make the revisit date a field, set from the reason: a competitor's renewal date, the buyer's next budget cycle, or the release that closes a product gap.
- **Write the rules down by loss reason.** Reasons that expire get a revisit date; reasons that don't (no need, poor fit) close the account to sellers; a blank or catch-all reason gets fixed first, because a revisit can't be planned without a cause. Product-gap losses wait until someone confirms the gap is closed; GitLab already records the product area of each product-maturity loss.[^gitstages]
- **Decide when a returning buyer reopens the old opportunity and when it starts a new one.** Fleet reopens the original if the buyer re-engages within 90 days and credits whatever brought them back; a longer gap gets a new opportunity, linked to the loss.[^fleet]
- **Keep closing deals honestly.** Revisiting is not keeping deals open: PostHog closes any deal with no specific next step, and waiting for the customer is not a next step.[^phsales] A returning buyer gets a new opportunity, linked to the old loss.[^gitstages]
- **Work a short, ranked list on a fixed rhythm,** owned by one person: deals lost late in the cycle first, then by value. Fleet reviews every deal lost the week before in a weekly meeting it calls "Closed (for now)", and lets sellers keep a few deals lost late in the cycle for 120 days.[^fleet] Firms with written win-back guidelines win back more lost customers, in a peer-reviewed study.[^vomberg] Reassign losses whose owner has left before the list goes out.[^unsourced]
- **Treat former champions who change jobs as a separate list.** GitLab creates a lead at the champion's new company, marks the old contact as gone, qualifies it automatically and puts recent moves to strong-fit accounts first.[^glchamp] Vendors report pipeline from tracking job moves (101 opportunities and about $1.2 million of pipeline from 5,000 tracked moves at one customer; $1.6 million won across 27 opportunities at another), with no control group, so measure your own rate before investing.[^ugout][^uggh]
- Owner: sales operations or RevOps, with the sales manager owning the list each cycle.
- Common snag: reopened deals counted as new-logo wins, so the payoff of revisiting can't be told apart from new business.[^unsourced]

## How to verify the fix

Every loss in the reasons that expire has a revisit date and an owner; the [Lost-deal return rate](../metrics/lost-deal-return-rate.md) is reported each quarter by loss reason, with the win rate of returned opportunities beside the overall win rate. Duolingo shows the habit at consumer scale: it defines a return by a fixed absence window and reports how many came back from a dated campaign.[^duoblog][^duoletter]

## What good looks like

- Each closed-lost record has a cause-level reason, a revisit date or an explicit "do not revisit", and an owner.[^gitstages]
- A returning buyer gets a new opportunity linked to the earlier loss.[^gitstages]
- Revisit lists are short and ranked, and every name on them carries the dated reason for coming back.[^unsourced]
- The return rate and the win rate of returned deals are measured, not assumed; no outside benchmark compares them with new business.[^unsourced]
- **By company type:** enterprise and complex deals revisit around the competitor's contract term; high-volume SMB and product-led teams automate the revisit as a nurture or product prompt, with a person only for deals lost late.[^unsourced]

## Varies by segment

Complex, enterprise deals lose to competitors on multi-year contracts, so the revisit date comes from the contract term the buyer signed.[^gitstages] Product-led companies see lapsed users return on their own and measure it as a reactivation rate over a fixed window, as Duolingo does.[^duoblog] Teams that lose many small deals revisit through marketing, not sellers.[^unsourced]

[^gitstages]: GitLab Handbook, "Go to market" (stage 8, closed lost; returning customers), read 2026-12-18.
[^phsales]: PostHog Handbook, "New business sales", read 2026-12-18.
[^phcrm]: PostHog Handbook, "Managing our CRM", read 2026-12-18.
[^jolt]: Dixon and McKenna, "Stop losing sales to customer indecision", Harvard Business Review, 2022-06-24.
[^duoletter]: Duolingo, Q2 2026 shareholder letter, SEC filing, 2026-08-05.
[^duoblog]: Walsh, "Back from the brink: what Duolingo learned about its resurrected users", Duolingo, 2017-08-30.
[^ugout]: UserGems, customer story: Outreach, 2024-12-23 (vendor).
[^uggh]: UserGems, customer story: Greenhouse, 2024-11-12 (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^fleet]: Fleet Device Management handbook, go-to-market operations and sales pages, read 2026-12-18.
[^glchamp]: GitLab Handbook, "UserGems" (past champions), updated 2026-09-21.
[^vomberg]: Vomberg, Homburg and Gwinner, Journal of Marketing, 2020.
