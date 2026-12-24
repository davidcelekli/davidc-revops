---
type: Failure Mode
title: "Accounts held but not worked"
description: "Reps own more accounts than they can work, with no cap or expiry, so good accounts sit idle and other reps and BDRs can't touch them."
status: stable
tags: [territories, segmentation]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: sharecrm, resource: /sources/sharecrm-pool-reclaim.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: sfetm, resource: /sources/salesforce-territory-management-tips.md }
x-revops-relations:
  - { rel: signalled_by, to: /metrics/accounts-per-rep.md, note: "books larger than the deal size allows leave accounts idle" }
  - { rel: occurs_in, to: /connective/icp-segmentation-territories.md }
  - { rel: signalled_by, to: /metrics/idle-owned-account-rate.md }
  - { rel: fix_verified_by, to: /metrics/idle-owned-account-rate.md }
  - { rel: causes, to: /failure-modes/unassigned-leads.md }
---

# Accounts held but not worked

## What happens

Ownership never expires and has no cap. Reps keep accounts in case they turn hot, and accounts of
people who left stay with them. BDRs can't prospect those accounts, and inbound leads route to an
owner who isn't working them.[^unsourced] The maintainer's fix was the opposite design: a capped
pool, BDRs only on accounts no AE owns, and reclaim after 60 days of silence.[^operator]

## Signal

- A high [idle owned account rate](../metrics/idle-owned-account-rate.md).
- Records owned by deactivated users.[^leandata]
- BDRs complaining that every good account is taken.[^unsourced]

## How to check

Ask ICP-Q05 and ICP-Q06. Count owned accounts with no open opportunity or activity beyond the
agreed period, and records owned by inactive users. Check whether territory and owner agree; in
Salesforce they are separate fields and drift apart.[^sfetm]

## Fix

- Cap how many accounts one rep can hold; set the cap from rep capacity, not a round
  number.[^sharecrm][^operator]
- Return accounts to a pool after a period with no follow-up or win, with a warning first and a
  cooling-off period before the same rep can reclaim.[^sharecrm]
- Set the period beyond the sales cycle; the maintainer used 60 days.[^operator]
- Reassign the records of people who leave on a schedule.[^leandata]
- Owner: RevOps.
- Common snag: automated activity resets the clock, so count only real touches.[^unsourced]

## How to verify the fix

The idle owned account rate falls, no records sit with deactivated users, and BDRs have a steady
supply of unowned accounts.[^leandata][^unsourced]

## What good looks like

- Each rep has a written cap on how many accounts they can hold.[^sharecrm]
- Idle accounts return to a pool automatically after a warning.[^sharecrm]
- The idle period is longer than the sales cycle.[^operator]
- Nothing is owned by people who have left.[^leandata]
- **By company type:** caps and reclaim matter most in pool models with many accounts per
  rep.[^sharecrm] The period follows the sales cycle, so long cycles need a longer one.[^operator]

## Varies by segment

Worst in pool and named-account models with many accounts per rep; little relevance under pure
round robin, where nobody owns accounts (inference).[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interview, 2026-12-10, generalised.
[^sharecrm]: ShareCRM help, account pool reclaim rules, 2025-10-30 (vendor).
[^leandata]: LeanData, "Reassigning inactive owned records", undated (vendor).
[^sfetm]: Salesforce Trailhead, "Get tips and tricks for enterprise territory management", undated (vendor).
