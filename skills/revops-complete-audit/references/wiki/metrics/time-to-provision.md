---
type: Metric
title: "Time to provision"
description: "Days from closed won (or the contract start date, if later) to the customer having live access to what they bought."
status: stable
tags: [closed-won, provisioning, onboarding]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.contract-to-cash.time_to_provision
x-revops-synonyms: []
x-revops-hint: "Business days from the later of closed-won and contract start to provisioning complete, for deals provisioned in the period; median and 90th percentile, still-unprovisioned deals left out."
x-revops-spec: { kind: duration, unit: business_days, aggregation: percentile, stats: [median, p90], clock: business_days, window: period, cohort: completed_in_period, grain: opportunity, excludes: [self_serve, open_items], splits: [product, process_mode], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: elasticq, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
x-revops-relations:
  - { rel: measures, to: /areas/closed-won-handoff.md }
  - { rel: measures, to: /areas/onboarding-implementation.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "RevOps owns the measure; the delivery or provisioning team owns the result" }
---

# Time to provision

## Definition

How long a customer waits, after the deal is won, for live access to what they bought: accounts, seats, features, keys, credit balances or a first data delivery. The operator's point of reference is a connected set-up in which the CRM passes provisioning parameters to the product automatically, against one where a technical team retypes them by hand.[^operator]

## Formula

This wiki's suggested definition:[^unsourced]

- For each provisioned deal: provisioning-complete timestamp minus the later of the closed-won timestamp and the contract start date.
- Report the median and the 90th percentile, in business days, for deals provisioned in the period.
- Split standard from custom products, and automatic from manual provisioning.
- Excluded: self-serve purchases the product provisions itself; deals still unprovisioned, which [Won without provisioning](won-without-provisioning.md) counts.

## When and how it is measured

Monthly, from the won date on the opportunity and the completion date in the provisioning system or delivery ticket, reviewed with the delivery team.[^unsourced]

## Benchmarks

No published benchmark was found for sales-assisted deals, so the table (Cohort | Value | Date and sample | Source | Evidence type) has no rows yet. For context: developer products provision on sign-up, with no sales contact, which sets customers' expectations for standard products.[^twilio][^elasticq] GitLab's onboarding targets start later in the journey (first engagement within 14 days of the start date), so they are not a provisioning benchmark.[^glonb]

## What good looks like

- Standard products are provisioned automatically, the same day.[^operator][^unsourced]
- Custom products have a written service level, and the 90th percentile is within it.[^unsourced]
- Provisioning finishes before the kickoff meeting.[^unsourced]
- **By company type:** data products with custom delivery measure to first delivery, with a longer service level.[^operator][^unsourced]

## Pitfalls

These follow from the formula; no source tests them.[^unsourced]

- Averages hide a few deals that waited weeks; use the median and the 90th percentile.
- Measuring from the won date penalises deals with a later start date; use the later of the two.
- Deals never provisioned drop out of this metric, so read it with [Won without provisioning](won-without-provisioning.md).

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^twilio]: Twilio, S-1, 2016-10-07.
[^elasticq]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^glonb]: GitLab Handbook, "CSM onboarding", undated.
