---
type: Metric
title: "Idle owned account rate"
description: "Share of accounts with an owner but no open opportunity and no activity for longer than the agreed period."
status: stable
tags: [territories, segmentation]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.idle_owned_account_rate
x-revops-synonyms: ["dormant account rate"]
x-revops-hint: "Owned accounts with no open opportunity and no activity in the last N days / owned accounts, with N set beyond the sales cycle; count accounts owned by deactivated users separately."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: account, excludes: [inactive_owner_records], splits: [owner, team], direction: lower_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: sharecrm, resource: /sources/sharecrm-pool-reclaim.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
x-revops-relations:
  - { rel: measures, to: /connective/icp-segmentation-territories.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Idle owned account rate

## Definition

Of the accounts reps own, the share with no open opportunity and no engagement for longer than an
agreed period. This is the condition the maintainer's pool rule used to return an account to the
pool,[^operator] and the condition pool tools use to reclaim one: no follow-up and no win within a
set period.[^sharecrm]

## Formula

- Numerator: owned accounts with no open opportunity and no activity in the last N days.
- Denominator: owned accounts.
- Set N from the sales cycle. The maintainer used 60 days, well beyond the cycle.[^operator]
- Count records owned by deactivated users separately; they are idle by definition.[^leandata]

## When and how it is measured

Monthly, per rep and per team. The same query can drive automatic reclaim, with a warning to the
owner first.[^sharecrm]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Pool tool default | Per-rep cap example: 10 accounts; reclaim period set by the administrator | 2025 product docs | [^sharecrm] | vendor |
| One company, shared pool | Reclaim after 60 days of silence with no open opportunity | operator experience | [^operator] | operator |

No published benchmark for the rate itself was found.

## What good looks like

- The idle period is written down and set from the sales cycle.[^operator]
- Idle accounts go back to a pool or another rep after that period, after a warning to the
  owner.[^sharecrm]
- No account is owned by a deactivated user; a scheduled job reassigns them.[^leandata]
- **By company type:** long-cycle named accounts can be quiet for months, so they get a longer
  period or a listed exception; short-cycle pools use short periods (inference).[^unsourced]

## Pitfalls

- Automated emails count as activity in some CRMs, which hides idle accounts; count only work a
  person did.[^unsourced]
- A cooling-off rule stops a rep reclaiming the same account straight away; without it, reclaim can
  be gamed.[^sharecrm]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interview, 2026-12-10, generalised.
[^sharecrm]: ShareCRM help, account pool reclaim rules, 2025-10-30 (vendor).
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated (vendor).
