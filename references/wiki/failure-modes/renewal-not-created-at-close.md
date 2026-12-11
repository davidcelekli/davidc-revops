---
type: Failure Mode
title: "Renewal not created when the deal closes"
description: "Closing a new-business, upsell or add-on deal doesn't create or update the matching renewal opportunity, so renewals depend on someone remembering and the renewable amount is wrong."
status: stable
tags: [renewals, pipeline, handoff]
x-revops-severity: high
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: gitlabrenew, resource: /sources/gitlab-csm-renewals.md }
  - { id: forrester, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: glcommercial, resource: /sources/gitlab-commercial-enablement.md }
  - { id: mongo10q, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/renewals-expansion.md }
  - { rel: occurs_in, to: /areas/closed-won-handoff.md }
  - { rel: signalled_by, to: /metrics/renewal-opportunity-lead-time.md }
  - { rel: fix_verified_by, to: /metrics/renewal-opportunity-lead-time.md }
  - { rel: causes, to: /failure-modes/renewals-worked-late.md }
---

# Renewal not created when the deal closes

## What happens

The trigger is missing. A new-business deal is won, but no renewal opportunity is created; someone has to remember to make one months later. Or an upsell or add-on closes mid-term and the open renewal isn't updated, so the renewable amount is still the old one. The operator's teams avoided both by creating or updating the renewal at close.[^operator] Renewals then surface late, and renewal rates are calculated on the wrong base.[^gainsight] This page is about the missing trigger at close; what happens when renewals are then worked late is on [Renewals worked late](renewals-worked-late.md).

## Signal

- Won new-business deals with no linked renewal opportunity.[^sfben]
- Renewal opportunities created by hand in the last months of term, which shows as short [renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md).[^gainsight]
- Renewal amounts that don't match the contract plus add-ons, so the amount available to renew is wrong.[^revrenew][^kellogg]
- Co-termed add-ons whose end date differs from the renewal they should join.[^revrenew]

## How to check

- Take every new-business, upsell and add-on deal won in the last four quarters. Count the share with a linked renewal opportunity created within a day of close.[^operator]
- For a sample of open renewals, compare the renewal amount with the contract plus add-ons in billing.[^unsourced]
- Ask REN-Q05.

## Fix

- Create the renewal opportunity automatically when a new-business deal is won: linked to the parent deal, in the first renewal stage, with a close date at term end, and term and auto-renewal fields.[^sfben][^revrenew]
- When an upsell or add-on closes, update the open renewal's amount and products, or create one if the add-on has its own term. One design uses three opportunity types (new, co-term or add-on, renewal) for this reason.[^revrenew]
- Store the original due date apart from the close date, and the renewable amount apart from the new amount.[^gainsight]
- Make renewal, upsell and cross-sell opportunity types that every report recognises.[^forrester]
- Owner: RevOps or the CRM administrator builds it; the renewal owner checks each new record.[^unsourced]
- Common snags: the flow copies fields that differ by business, so decide what carries over;[^sfben] historical deals need a one-off backfill;[^unsourced] automatic renewals still need a record, even if nobody works it.[^operator]

## How to verify the fix

Every won new-business deal from the change date onward has a linked renewal created the same day,[^operator] and renewal planning starts at a fixed point, such as four months before renewal at one public company.[^gitlabrenew]

## What good looks like

- Closing a new-business deal creates its renewal opportunity at once, by automation.[^operator][^sfben]
- Closing an upsell or add-on updates the renewable amount the same day.[^operator][^revrenew]
- Each renewal carries a due date, renewable amount, term and auto-renewal flag.[^gainsight][^revrenew]
- **By company type:** seat subscriptions update seats and tier at each add-on;[^glcommercial] usage contracts carry the commitment and any unused balance, which Snowflake customers can roll over when they buy more;[^snowflake] self-serve monthly plans billed in arrears renew in billing and need no opportunity, as at MongoDB.[^mongo10q]

## Varies by segment

Matters most for annual and multi-year contracts sold by a person, where the renewal is a worked deal.[^revrenew] Self-serve monthly plans renew in billing.[^mongo10q] Usage contracts need the commitment and credits carried over, not just a date.[^snowflake]

[^sfben]: Cook, "Launch renewal opportunities with Salesforce Flow", Salesforce Ben, 2023-02-13.
[^revrenew]: Ignacio, "How to manage renewals in Salesforce?", RevOps Impact, 2023-04-03.
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30.
[^gitlabrenew]: GitLab Handbook, "CSM renewals", undated.
[^forrester]: Forrester, "Forrester debuts next-generation B2B Revenue Waterfall", 2021-05-04.
[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^glcommercial]: GitLab Handbook, "Commercial sales enablement", modified 2026-10-30.
[^mongo10q]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
