---
type: Metric
title: "Duplicate record rate"
description: "Share of account, contact and lead records that duplicate another record of the same object, by a written matching key."
status: stable
tags: [data-model, operations]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.revops-operating-system.duplicate_record_rate
x-revops-synonyms: ["duplicate rate"]
x-revops-hint: "Per object, on the written matching key: records in a match group minus one survivor per group, divided by all active records; parent and child accounts and personal email domains are not duplicates."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: record, excludes: [inactive_records, personal_email_domains, hierarchy_children], splits: [object, record_source], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hsobj, resource: /sources/hubspot-understand-objects.md }
  - { id: validity, resource: /sources/validity-crm-data-2024.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: dream, resource: /sources/dreamdata-win-rate.md }
  - { id: sos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: sfagent1, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: trailheaddq, resource: /sources/trailhead-data-quality-assess.md }
  - { id: redman, resource: /sources/redman-mitsmr-data-quality-2017.md }
  - { id: ldv, resource: /sources/trailhead-ldv-data-model.md }
x-revops-relations:
  - { rel: measures, to: /connective/data-model.md }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "runs matching rules and merges" }
---

# Duplicate record rate

## Definition

For each object (accounts, contacts, leads), the share of records that match another record of
the same object on the written matching key. Duplication is one of five standard data-quality
dimensions, beside age, completeness, accuracy and consistency.[^trailheaddq]

## Formula

- **Numerator:** records that match at least one other record on the matching key, minus one
  "survivor" per group, so the rate counts surplus copies.[^unsourced]
- **Denominator:** all active records of that object.
- **Matching key:** email for contacts and leads, domain for accounts, as HubSpot de-duplicates
  them.[^hsobj] Add name and country where subsidiaries share a domain.
- **Window:** the active database at a point in time, plus the rate among records created in the
  last month, which shows whether entry controls work. The "Friday afternoon measurement" (review
  the last 100 records created) is a cheap way to sample new records.[^redman]
- **Excluded:** archived records and personal email domains. In our reasoning, parent and child
  accounts in a hierarchy share a company but are not duplicates, so exclude them too.[^unsourced]
- Duplicate opportunities are counted separately, through a duplicate end stage like GitLab's,
  which its accepted-deal counts filter out.[^gitlab]

## When and how it is measured

On a CRM hygiene dashboard showing missing fields and duplicates, owned by RevOps, alongside each
team's own dashboards.[^operator] Split by object and by record source (form, import, enrichment,
sign-up, manual) to find where duplicates enter; fixing errors where records are created beats
cleaning them later.[^redman]

## Benchmarks

No published benchmark for the rate itself was found. Surveys rank duplicates among the top
problems, without a rate:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| CRM users and admins | duplicates among the top data problems, with incomplete, missing, incorrect and expired data; 55% of admins have no full-time person for data quality | 2024, 631 respondents | [^validity] | vendor survey |
| Sales teams using AI agents | duplicates among the top five data issues; 46% say data quality hurts their sales | 2026 | [^sos] | vendor survey |
| Department records (any data, not CRM-only) | nearly half of newly created records had critical errors; 3% of collections within an acceptable error rate | 2017, 75 executives each reviewing 100 records | [^redman] | independent study |
| Salesforce, its own agents | duplicate and conflicting content made agents invent answers; removing it was part of the fix | 2025 | [^sfagent1] | company-reported |

## What good looks like

- A matching key is written down for each object, and new records are checked against it on entry.[^hsobj][^redman]
- The rate is on a hygiene dashboard with a named owner.[^operator]
- The rate among newly created records falls over time, showing entry controls work.[^redman]
- Duplicate opportunities leave through their own stage and are left out of win rates.[^gitlab][^dream]
- Duplicates are cleared from anything an AI agent reads before it goes live.[^sfagent1]
- **By company type:** enterprise businesses also watch account duplicates across subsidiaries, which a missing hierarchy hides; see [Account hierarchy missing](../failure-modes/account-hierarchy-missing.md). Unmatched contacts should not be parked under one catch-all account, which breaks above 10,000 child records in Salesforce.[^ldv]

## Pitfalls

In our reasoning:[^unsourced]

- A tight key misses near-duplicates ("Acme Inc" and "Acme"); a loose one flags subsidiaries and
  different people sharing an inbox.
- Merging can lose history or consent records; check what survives a merge.
- Counting all records in a group, not the surplus, overstates the rate.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hsobj]: HubSpot Knowledge Base, "Understand objects", undated, read 2026-12-11.
[^validity]: Validity, "The state of CRM data management in 2024", 2024-05. Vendor survey.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^dream]: Dreamdata, "How to calculate and improve your B2B win rate", 2026-10-30.
[^sos]: Salesforce, "State of Sales", 7th edition, 2026. Vendor survey.
[^sfagent1]: Salesforce, "From pilot to playbook: what we learned from our first year using Agentforce", 2025-09-18. Company-reported.
[^trailheaddq]: Salesforce Trailhead, "Assess the quality of data", undated. Vendor documentation.
[^redman]: Redman, "Seizing opportunity in data quality", MIT Sloan Management Review, 2017-11-27.
[^ldv]: Salesforce Trailhead, "Design your data model" (large data volumes), undated.
