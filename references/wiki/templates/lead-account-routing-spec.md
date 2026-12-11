---
type: Template
title: "Lead and account routing rules spec"
description: "A fill-in spec for routing leads and accounts: inputs, account matching, ordered rules, round robin and territory, SLAs, fallbacks, reclaim and change control."
status: stable
tags: [template, lead-lifecycle, routing, territories]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: sfassign, resource: /sources/salesforce-assignment-rules.md }
  - { id: hsrotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: sharecrm, resource: /sources/sharecrm-pool-reclaim.md }
  - { id: sfterr, resource: /sources/salesforce-territory-management-tips.md }
  - { id: workato, resource: /sources/workato-lead-response.md }
  - { id: hbr, resource: /sources/hbr-2011-short-life-online-leads.md }
  - { id: gitsla, resource: /sources/gitlab-sales-development-sla.md }
  - { id: pedowitz, resource: /sources/pedowitz-sla-guide.md }
x-revops-relations:
  - { rel: implements, to: /connective/lead-lifecycle.md }
  - { rel: implements, to: /connective/icp-segmentation-territories.md }
  - { rel: implements, to: /areas/sdr-bdr.md }
  - { rel: implements, to: /failure-modes/opaque-routing-rules.md }
  - { rel: implements, to: /failure-modes/unassigned-leads.md }
  - { rel: implements, to: /failure-modes/uneven-lead-distribution.md }
  - { rel: implements, to: /failure-modes/owned-account-leads-misrouted.md }
  - { rel: implements, to: /failure-modes/idle-owned-accounts.md }
  - { rel: implements, to: /failure-modes/slow-untiered-lead-response.md }
  - { rel: implements, to: /metrics/time-to-assignment.md }
  - { rel: implements, to: /metrics/unassigned-lead-rate.md }
  - { rel: implements, to: /metrics/lead-reassignment-rate.md }
  - { rel: implements, to: /metrics/lead-distribution-balance.md }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "marketing operations or RevOps writes the rules; sales leadership approves territory and ownership rules" }
---

# Lead and account routing rules spec

## Purpose

A routing spec writes down who gets each lead and account, in what order the rules run, how fast they must act, and what happens when nothing matches. Most routing engines check rules in a fixed order, and the first match wins; anything that matches nothing goes to a default owner.[^sfassign] So the written order is the design. The model behind this form is on [Lead lifecycle](../connective/lead-lifecycle.md) and [ICP, segmentation and territories](../connective/icp-segmentation-territories.md).

## Template

### 1. Scope and owner

- Objects routed: leads / contacts / accounts / opportunities / product sign-ups
- Routing tool and where the rules live:
- Spec owner, and who approves changes:
- Effective date and version:

### 2. Inputs (fields the rules read)

| Input | Field | Source | Must be filled before routing? |
|---|---|---|---|
| Company domain | | form, enrichment | yes |
| Matched account and ultimate parent | | matching step | yes |
| Account owner, CSM, open opportunity | | CRM | yes |
| Partner registration | | partner portal | if partner channel exists |
| Segment (size band) | | enrichment, from ultimate parent | yes |
| Region, country, language | | form, enrichment | yes |
| Product interest | | form, product | optional |
| Fit score, intent or lead score | | scoring model | yes |
| Hand-raise flag (demo or contact request) | | form | yes |

### 3. Matching

| Case | Rule |
|---|---|
| Duplicate lead or contact | merge on email; keep the oldest owner unless inactive |
| Lead domain matches an account | link to that account, at the lowest matching level of the hierarchy |
| Personal email domain | try enrichment; otherwise send to the review queue |
| Subsidiary with a different domain | match through the parent's domain list |
| No match | review queue, not "new company" |

### 4. Ordered rules (first match wins)

| Order | Rule ID | Condition | Assign to | Notes |
|---|---|---|---|---|
| 1 | R01 | open opportunity on the matched account | opportunity owner | |
| 2 | R02 | customer account, same team, upsell or renewal intent | CSM | write the lane rule down |
| 3 | R03 | customer account, new team or new product | account executive for the account | |
| 4 | R04 | owned prospect account | account owner | if the owner is inactive, go to R09 |
| 5 | R05 | partner-registered deal | owner named by the partner programme | collision rule: ___ |
| 6 | R06 | low fit | nurture or self-serve, no person | |
| 7 | R07 | hand-raiser, fit | segment team queue, now | hot SLA |
| 8 | R08 | fit, reached qualification threshold | segment team, then territory, then person | standard SLA |
| 9 | R09 | nothing matched, or owner inactive | named fallback owner and watched queue | fallback SLA |

### 5. Team, territory and person

| Segment | Territory basis | Person selection | Capacity cap | Skip when |
|---|---|---|---|---|
| Enterprise | named accounts | account owner | ___ accounts | on leave |
| Mid-market | region or industry | round robin within territory | ___ new leads a week | on leave, over cap, ramping |
| SMB | pool | round robin | ___ | on leave |

- Assigning an account to a territory doesn't by itself change the account owner in some CRMs; decide which field is the true owner.[^sfterr]
- Built-in round robin assigns evenly and, in HubSpot's case, only to active paid users.[^hsrotate] Capacity weighting, leave and ramp rules usually need extra setup or a routing tool.

### 6. Service levels

Lead service levels themselves are owned by [Lead lifecycle](../connective/lead-lifecycle.md); copy the agreed numbers here.

| Lead tier | First touch within | Accept or reject within | Outcome within | Breach action |
|---|---|---|---|---|
| Hot (hand-raiser) | ___ minutes | ___ | ___ days | alert manager, then reassign |
| Standard | ___ business hours | ___ hours, with reason code | ___ days | reassign |
| Fallback queue | ___ | ___ | ___ | escalate to ___ |

As published examples: GitLab targets a response to new MQLs within 2 working hours;[^gitsla] one consultancy template proposes 15 minutes for hot leads, 2 business hours for standard ones, and accept or reject within 24 hours with a reason.[^pedowitz] Speed matters: in one 2011 audit, companies that tried to reach a lead within an hour were nearly seven times as likely to qualify it as those that waited even an hour longer.[^hbr]

### 7. Reclaim and reassignment

| Trigger | Action | Notice to owner |
|---|---|---|
| owner deactivated | scheduled job moves records to an active rep[^leandata] | none |
| no follow-up and no open opportunity for ___ days | account returns to the pool[^sharecrm] | warning ___ days before |
| rep holds more than ___ claimed accounts | new claims blocked[^sharecrm] | |
| owner misses the SLA | reassign once, log the reason | yes |

### 8. Logging and testing

- Every routed record stores the rule ID that fired and the time of assignment.
- Before release, replay the last ___ weeks of leads through the new rules and compare owners.
- Territory changes take effect at a quarter boundary, with a written rule for open leads and deals.
- Changes go through the [Automation change-control checklist](automation-change-control-checklist.md).

## How to adapt

- **Early-stage:** one owner and one fallback; write down the order anyway so it scales.
- **Product-led:** route accounts that cross a product-usage threshold, not every sign-up.
- **Field and enterprise:** named accounts go to the owner regardless of lead source.
- **Partner channel:** write the collision rule between inbound leads and partner registrations.
- **Tooling:** in one 2026 audit of 114 companies, those with a routing tool replied in about 3.5 hours on average against nearly 13 without.[^workato]

## Pitfalls

- A specific rule placed below a general one, so it never fires.[^sfassign]
- Leads left with a default owner, such as whoever ran the import.[^sfassign]
- Records owned by people who left, with no scheduled reassignment.[^leandata]
- Matching skipped, so leads at customer accounts go to new business.
- Round robin that ignores leave and capacity, so load is uneven.
- No rule ID on the record, so nobody can explain a routing decision.
- Territory redraws mid-quarter that move open deals without a rule.

[^sfassign]: Salesforce Help, set up assignment rules.
[^hsrotate]: HubSpot, assign and rotate record owners using workflows.
[^leandata]: LeanData, reassigning records owned by inactive users.
[^sharecrm]: ShareCRM help, account pool reclaim rules.
[^sfterr]: Salesforce Trailhead, tips for enterprise territory management.
[^workato]: Workato, B2B lead response times across 114 companies.
[^hbr]: Harvard Business Review, The Short Life of Online Sales Leads, 2011.
[^gitsla]: GitLab Handbook, sales development response targets.
[^pedowitz]: Pedowitz Group, what SLAs should exist between sales and marketing.
