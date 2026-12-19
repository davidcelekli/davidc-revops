---
type: Template
title: "Lost-deal revisit rules"
description: "A fill-in table that turns each loss reason into a revisit date, an owner and a do-not-revisit rule, plus the closed-lost fields that make returns measurable."
status: draft
tags: [template, pipeline, win-loss]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
sources:
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: phsales, resource: /sources/posthog-handbook-new-sales.md }
  - { id: phcrm, resource: /sources/posthog-handbook-crm.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: fleet, resource: /sources/fleet-handbook-closed-lost.md }
x-revops-relations:
  - { rel: implements, to: /connective/pipeline-management.md }
  - { rel: implements, to: /failure-modes/lost-deals-never-reopened.md }
  - { rel: implements, to: /metrics/lost-deal-return-rate.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "sales operations writes the rules; sales managers work the list" }
---

# Lost-deal revisit rules

## Purpose

Decide, at the moment a deal is lost, whether and when anyone comes back to it, so lost deals whose reason expires are revisited on a date rather than by memory. It follows GitLab's practice of finding a follow-up time from the buyer's current contract expiry at closed lost, and of opening a new opportunity when a lost buyer returns.[^gitstages]

## Template

**Closed-lost fields** (required when a deal is marked lost):

| Field | Rule |
|---|---|
| Loss reason | cause-level picklist; "no decision" is its own reason; blank or "other" blocks the revisit until fixed |
| Loss detail | required above your value line (GitLab requires it from $25,000 or when the reason is "other")[^gitstages] |
| Competitor and their contract end date | required on competitive losses |
| Revisit date | set from the rule below; the seller may set an earlier date the buyer gave |
| Do not revisit | yes for no need, poor fit or a do-not-contact request |
| Revisit owner | defaults to the deal owner; reassigned if they leave |
| Returning buyer | within ___ days of the loss, reopen the original opportunity (Fleet uses 90); after that, a new opportunity linked to the loss[^fleet] |

**Revisit rule by reason** (the defaults are revops-win-loss's pack defaults; replace them with your own):

| Loss reason | Revisit from | Why the reason may have expired | Default |
|---|---|---|---|
| Timing | the date the buyer gave, else 3 months | the event the buyer waited for has passed | ___ months |
| Champion or buyer access | 3 months | a new contact or sponsor may be in place | ___ |
| Budget | the buyer's next budget cycle, else 6 months | budgets reset | ___ |
| No decision / went dark | 6 months | the problem may now be urgent | ___ |
| Price, terms | 6 months | packaging or terms may have changed | ___ |
| Competitor | ahead of the competitor's contract end, else 11 months | the buyer can switch at renewal | ___ |
| Product gap | when someone confirms the gap is closed | the product changed | on change |
| No need, poor fit | never | the reason doesn't expire | never |
| Blank or other | fix the reason first | a revisit can't be planned without a cause | n/a |

**The list:** every ___ weeks, one owner pulls losses whose revisit date has passed, with no newer opportunity on the account, ranked by the stage the deal was lost at, then value. Each line carries the dated reason for returning. A returning buyer gets a new opportunity, linked to the old loss.[^gitstages]

## How to adapt

- Set the defaults from your own data: once returns are linked, measure the [Lost-deal return rate](../metrics/lost-deal-return-rate.md) by reason and move each default to where returns actually happen.
- Product-led and high-volume teams can run the revisit as a nurture or in-product prompt, keeping sellers for deals lost late in the cycle.[^unsourced]
- Review last week's losses every week before they go on the list, as Fleet does in its "Closed (for now)" review.[^fleet]
- For lost renewals, PostHog's practice is a reminder tied to the roadmap change that could win the customer back.[^phcrm]

## Pitfalls

- Using revisit dates as an excuse to keep dead deals open: close any deal with no specific next step.[^phsales]
- Re-contacting accounts lost for no need, or that asked not to be contacted.[^unsourced]
- Sending the list to the original owner after they have left.[^unsourced]

[^gitstages]: GitLab Handbook, "Go to market" (stage 8, closed lost; returning customers), read 2026-12-18.
[^phsales]: PostHog Handbook, "New business sales", read 2026-12-18.
[^phcrm]: PostHog Handbook, "Managing our CRM", read 2026-12-18.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^fleet]: Fleet Device Management handbook, go-to-market operations and sales pages, read 2026-12-18.
