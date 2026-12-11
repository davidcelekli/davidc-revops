---
type: Failure Mode
title: "Renewals worked late, through new-business stages"
description: "Renewal opportunities aren't created ahead of term end, or run through new-business stages with no due date or renewable amount, so risk is found too late and renewal rates can't be measured."
status: stable
tags: [pipeline, renewals]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: gitrenew, resource: /sources/gitlab-commercial-enablement.md }
  - { id: hspipes, resource: /sources/hubspot-object-pipelines.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: meddiccnrr, resource: /sources/meddicc-nrr-use-case.md }
  - { id: tsia, resource: /sources/tsia-renewal-ownership-2020.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: occurs_in, to: /areas/renewals-expansion.md }
  - { rel: signalled_by, to: /metrics/renewal-opportunity-lead-time.md }
  - { rel: fix_verified_by, to: /metrics/renewal-opportunity-lead-time.md }
---

# Renewals worked late, through new-business stages

## What happens

Renewal opportunities are created by hand close to term end, or not at all, and move through discovery and proposal stages built for new business. Risk shows up in the last month.[^unsourced] Without the original due date and the renewable amount, early, late and shrunken renewals can't be told apart, and gross and net renewal rates can't be calculated.[^gainsight]

## Signal

- Renewal opportunities created in the last 30–60 days of term.[^unsourced]
- Renewals in the same stages and win rate as new business, although HubSpot's own rule is a separate pipeline when the stages differ.[^hspipes]
- No due-date or renewable-amount field.[^gainsight]

## How to check

Ask PIP-Q13. Measure renewal opportunity lead time, and check for a due date separate from the close date.[^gainsight]

## Fix

- Create the renewal opportunity automatically when the deal is won, linked to it, with term and auto-renewal fields.[^sfben][^revrenew]
- Use renewal stages when the work differs. One example: a health check, the renewal conversation, then pricing and terms.[^hspipes][^operator]
- Start renewal work at a set point in the term, such as day 270 of an annual subscription, with a call on usage, seats and tier.[^gitrenew]
- Qualify each renewal as a deal with its own decision process, and re-test the champion.[^meddiccnrr]
- Keep the due date and renewable amount apart from the close date and new amount.[^gainsight]
- Decide who owns renewals; in one poll, 52% used renewal specialists, 28% CSMs and 18% sales executives.[^tsia]
- Owner: RevOps with customer success.
- Common snag: automatic renewals flood the pipeline. Only contracts that need work get a worked opportunity, which also matches who gets credit.[^operator]

## How to verify the fix

Every renewal has an opportunity a set number of days before term end, and gross and net renewal rates can be reported from the CRM.[^gainsight]

## What good looks like

- Renewal opportunities are created automatically at signing, and worked from a written point in the term.[^sfben][^gitrenew]
- Due date and renewable amount are stored apart from the close date and new amount.[^gainsight]

## Varies by segment

Seat subscriptions renew on seat count and tier.[^gitrenew] Usage-priced renewals hinge on committed against actual consumption, and small self-serve accounts often renew without an opportunity.[^unsourced]

[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30 (vendor product documentation).
[^gitrenew]: GitLab Handbook, "Commercial sales enablement", modified 2026-10-30.
[^hspipes]: HubSpot Knowledge Base, "Set up and manage object pipelines", updated 2026-10-22.
[^sfben]: Cook, "Launch renewal opportunities with Salesforce Flow", Salesforce Ben, 2023-02-13.
[^revrenew]: Ignacio, "How to manage renewals in Salesforce?", RevOps Impact, 2023-04-03.
[^meddiccnrr]: MEDDICC, "Increase NRR" use case, undated.
[^tsia]: Johnson, "Who should own renewals inside your org?", TSIA, updated 2020-09-15.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
