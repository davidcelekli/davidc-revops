---
type: Metric
title: "Lost-deal return rate"
description: "Share of lost opportunities whose account has a new opportunity within a set window after the loss, reported with the win rate of those returned opportunities."
status: draft
tags: [pipeline, sales, win-loss]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.lost_deal_return_rate
x-revops-synonyms: []
x-revops-hint: "Match a new opportunity to the lost one by account, not contact, within a fixed window after the loss (e.g. 24 months); losses younger than the window are still open to return, not non-returns."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: stated, cohort: closed_in_period, grain: opportunity, excludes: [duplicates, administrative_closures, items_inside_window], splits: [reason, stage], direction: context }
sources:
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: duoblog, resource: /sources/duolingo-resurrected-users-2017.md }
  - { id: duoletter, resource: /sources/duolingo-q2-2026-shareholder-letter.md }
  - { id: ugout, resource: /sources/usergems-outreach-case.md }
  - { id: uggh, resource: /sources/usergems-greenhouse-case.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: chartmogul, resource: /sources/chartmogul-saas-winbacks-2026.md }
  - { id: planet, resource: /sources/planet-labs-10q-q3-fy2027.md }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "links returned opportunities to the earlier loss and reports the rate by loss reason" }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "quarterly pipeline or win/loss review" }
---

# Lost-deal return rate

## Definition

Of the opportunities lost in a cohort, the share whose account has a new opportunity created within a set window after the loss. Report it with the win rate of the returned opportunities that have closed, next to the overall win rate. GitLab's rule makes it measurable: a lost buyer who comes back gets a new opportunity, so the old loss and the new deal are separate records on the same account.[^gitstages]

## Formula

- Lost-deal return rate = lost opportunities whose account has a new opportunity created within the window after the loss date ÷ lost opportunities in the cohort.
- Returned win rate = returned opportunities closed won ÷ returned opportunities closed (won or lost), with the same win-rate rules as [Opportunity win rate](opportunity-win-rate.md).
- Window: a fixed number of months after the loss, for example 24. Losses younger than the window are reported as still open to return, not as non-returns.
- Exclude duplicates and records closed for administrative reasons; split by loss reason and by the stage the deal was lost at.

## When and how it is measured

Each quarter, on losses old enough for their revisit date to have passed. It needs an account (or domain) on every opportunity, or the return can't be matched; match on the account, not the contact, since buyers change jobs. revops-win-loss uses a cohort variant: losses closed between two dates, returns counted up to the as-of date, with the dates reported beside the rate; losses near the end of the cohort have had less time to return, so compare cohorts of the same age. Duolingo shows the pattern for users: a return is defined by a fixed absence (30 days or more), and what happens after the return is measured too (returning users were about 20% less likely than new users to stay active a week or two later).[^duoblog]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B lost deals, any segment | none published | 2026: no research, filing or dated survey found | [^unsourced] | none |
| Consumer app, lapsed users | about 5% of users return on a given day after 30+ days away | 2017, Duolingo users | [^duoblog] | company |
| Consumer app, one-time win-back campaign | 15.4 million revived streaks, nearly 8 million with no active streak | June 2026, Duolingo | [^duoletter] | filing |
| Subscription software, churned customers who return | 7–13% typical; 45% of returns within 30 days, 66% within 90 | 2026, 3,974 companies, 4.78 million returns | [^chartmogul] | vendor |
| B2B data provider, churned customers (winbacks within 24 months) | net dollar retention 116% with winbacks, 115% without | nine months to 2026-10-31, one company | [^planet] | filing |
| Champion job-change tracking, one customer | 101 opportunities from 5,000+ tracked moves (about 2%) | 2024, Outreach | [^ugout] | vendor |
| Champion job-change tracking, one customer | $1.6M won across 27 opportunities from about $5.8M pipeline | 2024, Greenhouse | [^uggh] | vendor |

No published figure compares the win rate of reopened B2B deals with new business; measure your own before planning on it.[^unsourced] revops-win-loss reports it from your own export: the share of lost deals that came back, with a confidence interval, and the win rate of those that came back against the overall win rate, marked too few below 10 returns. Reopening the original record instead of opening a linked new one rewrites the loss, so the comparison needs the linked-opportunity rule.[^unsourced] The subscription figures are churned customers returning, mostly on their own, not lost prospects a seller revisits. Planet Labs' filing shows a public way to draw the line: a return within 24 months of the last contract is a winback, later is a new customer.[^planet]

## What good looks like

- Every opportunity carries an account, and a returning buyer's opportunity is linked to the earlier loss.[^gitstages]
- The rate is reported by loss reason, so reasons that expire (timing, budget, a competitor's contract) can be told apart from reasons that don't.[^unsourced]
- The returned win rate is shown with its sample size and interval beside the overall win rate.[^unsourced]
- **By company type:** product-led businesses measure returns as reactivation over a fixed absence window; sales-led businesses measure them on accounts.[^duoblog]

## Pitfalls

- Counting a returned deal as a new-logo win hides what revisiting lost deals delivers.[^unsourced]
- Matching on contacts misses buyers who changed jobs and counts the wrong company.[^unsourced]
- Reading a high returned win rate as proof that revisiting works: buyers who come back on their own are not a random sample.[^unsourced]

[^gitstages]: GitLab Handbook, "Go to market" (stage 8, closed lost; returning customers), read 2026-12-18.
[^duoblog]: Walsh, "Back from the brink: what Duolingo learned about its resurrected users", Duolingo, 2017-08-30.
[^duoletter]: Duolingo, Q2 2026 shareholder letter, SEC filing, 2026-08-05.
[^ugout]: UserGems, customer story: Outreach, 2024-12-23 (vendor).
[^uggh]: UserGems, customer story: Greenhouse, 2024-11-12 (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^chartmogul]: ChartMogul, "The SaaS winbacks report", 2026-04-21 (vendor).
[^planet]: Planet Labs, 10-Q for the quarter ended 2026-10-31, filed 2026-12-10.
