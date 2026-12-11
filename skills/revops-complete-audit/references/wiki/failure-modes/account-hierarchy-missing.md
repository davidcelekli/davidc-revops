---
type: Failure Mode
title: "Account hierarchy missing"
description: "Subsidiaries, teams and buying units of one customer sit as separate, unlinked accounts, so segment, roll-ups, routing, customer counts and expansion are all wrong."
status: stable
tags: [data-model, operations]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hsobj, resource: /sources/hubspot-understand-objects.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: ldv, resource: /sources/trailhead-ldv-data-model.md }
  - { id: kchurn, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: ddog, resource: /sources/datadog-10q-q3-2026.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/data-model.md }
  - { rel: occurs_in, to: /connective/icp-segmentation-territories.md }
  - { rel: signalled_by, to: /metrics/duplicate-record-rate.md }
  - { rel: causes, to: /failure-modes/owned-account-leads-misrouted.md }
  - { rel: applies_to, to: /segments/mid-market.md }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/partner-channel.md }
---

# Account hierarchy missing

## What happens

A large customer buys through several teams or subsidiaries, and each is a separate account with
no link to the others. The results, in our reasoning:[^unsourced]

- A small team inside a global company is segmented and routed as a small business.
- Leads at an existing customer go to new-business reps instead of the account owner. See
  [Leads at owned accounts misrouted](owned-account-leads-misrouted.md).
- Nobody can see the whole customer's revenue, renewals or health, so group-level expansion and
  churn are invisible.
- Customer counts are inflated, because every team counts as a customer.

The fix matters for reporting: public companies report customers by spend band (Datadog $100k+ ARR,
Snowflake $1M+ product revenue), which only works when spend rolls up from buying units to the
customer.[^ddog][^snowflake] A common workaround, parking unmatched contacts under one catch-all
account, breaks in Salesforce above 10,000 child records on one parent, causing lock failures and
slow sharing recalculation.[^ldv]

## Signal

- Several accounts with the same company name or related domains and no parent. Domain matching
  alone (HubSpot de-duplicates companies by domain) won't link subsidiaries with other
  domains.[^hsobj]
- Teams of large companies sitting in SMB or mid-market segments.
- Leaders can't answer "how much does this group pay us in total?" from the CRM.
- One "Unassigned" or catch-all account holding thousands of contacts.[^ldv]

## How to check

Ask DMO-Q02 and DMO-Q03 on [Data model](../connective/data-model.md). Then:

- Pick the ten largest customers and look for their other teams and subsidiaries in the CRM.
- Count customer accounts with the ultimate parent field filled in.
- Count accounts whose segment differs from their parent's.

## Fix

- **Model the tree.** Grandparent (the ultimate parent), parent (a company or subsidiary) and child
  (a team or buying unit with its own subscription), as in the operator's set-up.[^operator] Fields
  are in the [GTM data dictionary](../templates/gtm-data-dictionary.md).
- **Load parents** for the largest customers first and link children to them.
- **Write the segment and roll-up rules.** No source settles these. A reasonable default: the
  ultimate parent's size sets the segment, children inherit it and the territory, and exceptions (a
  child that buys on its own) are written down. ARR, pipeline, cases and health roll up to parent
  and grandparent, with parents holding only rolled-up values so nothing is counted twice. Make the
  change at a planning boundary, because it moves accounts between teams and quotas.[^unsourced]
- **Match on entry:** new leads and sign-ups are matched to the right level of the tree before
  routing (see [Lead lifecycle](../connective/lead-lifecycle.md)); never park them under a
  catch-all account.[^ldv]
- **Define "customer"** for counts: the ultimate parent or the buying unit. Twilio, for example,
  counted an active customer account as one with at least $5 of revenue in the last month of a
  period.[^twilio] Decide too whether churn is measured at account level, where expansion offsets
  shrinkage only within the same account.[^kchurn]
- Owner: RevOps, with sales leadership agreeing the segment and ownership rules.
- Common snag: changing segment mid-year moves accounts between quotas (see the rule above).

## How to verify the fix

The share of customer accounts with an ultimate parent rises towards all of them. Accounts whose
segment differs from their parent's are only the written exceptions. Leads at child accounts reach
the account owner, and the catch-all account is empty.

## What good looks like

- Every customer account has an ultimate parent filled in.[^operator]
- Each buying unit with its own subscription is a child account, with its own renewal and owner.[^operator]
- No parent holds more than 10,000 child records.[^ldv]
- The definition of a customer and the level at which churn is measured are written down.[^twilio][^kchurn]
- **By company type:** enterprise and multi-team buyers need the tree most.[^operator] Companies that report spend-band cohorts need roll-ups at parent level.[^ddog][^snowflake]

## Varies by segment

Most serious in enterprise and mid-market, where one group buys through many teams, and in
partner-led sales, where a partner and its customers must be told apart. In product-led companies
the same problem shows as users and workspaces never grouped under one company. This is reasoning,
not measured.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hsobj]: HubSpot Knowledge Base, "Understand objects", undated, read 2026-12-11.
[^twilio]: Twilio, Form S-1, 2016-10-07.
[^ldv]: Salesforce Trailhead, "Design your data model" (large data volumes), undated.
[^kchurn]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^ddog]: Datadog, Form 10-Q for the quarter ended 2026-09-30, 2026-11-04.
[^snowflake]: Snowflake, Form 10-K for fiscal 2026, 2026-03-20.
