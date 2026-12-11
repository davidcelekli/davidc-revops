---
type: Template
title: "Validation rule and stage-gate catalogue"
description: "A catalogue of CRM rules split into hard blocks, warnings and reports, with pseudo-code and one Salesforce-style formula example."
status: stable
tags: [template, systems, validation, pipeline]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: trailheadval, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: coffee, resource: /sources/coffee-meddic-in-salesforce.md }
  - { id: hsrules, resource: /sources/hubspot-pipeline-rules.md }
  - { id: sfpath, resource: /sources/salesforce-path.md }
  - { id: powers, resource: /sources/powers-hard-stop-alerts-2018.md }
  - { id: validity25, resource: /sources/validity-crm-data-2025.md }
  - { id: rcoop, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
x-revops-relations:
  - { rel: implements, to: /connective/systems.md }
  - { rel: implements, to: /connective/pipeline-management.md }
  - { rel: implements, to: /connective/data-model.md }
  - { rel: implements, to: /failure-modes/unenforced-stage-requirements.md }
  - { rel: implements, to: /failure-modes/quote-order-mismatch.md }
  - { rel: implements, to: /failure-modes/stale-pipeline.md }
  - { rel: implements, to: /metrics/stage-field-completeness.md }
  - { rel: implements, to: /metrics/quote-data-integrity.md }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "builds and maintains rules; the sales operations lead approves which are hard blocks" }
---

# Validation rule and stage-gate catalogue

## Purpose

This catalogue lists every rule the CRM enforces, why it exists and how strict it is. It turns the "Required to exit" column of [Opportunity stage definitions](opportunity-stage-definitions.md) into rules, and keeps them reviewable. The choice between hard blocks, warnings and reports is discussed on [Systems](../connective/systems.md); rule mechanics are on [Pipeline management](../connective/pipeline-management.md).

Showing a field is not enforcing it. Salesforce Path, for example, highlights key fields per stage but doesn't require them.[^sfpath]

## Template

### Three tiers

| Tier | Use for | Behaviour |
|---|---|---|
| Hard block | stage exit criteria, closing won, data finance or billing depends on | the save fails with a message |
| Warning | fields useful for analytics but not needed to move the deal | a visible flag, a task, or a daily digest to the owner |
| Report | patterns no single record shows (stale deals, slipped commit, duplicates) | a scheduled exception report reviewed in the [pipeline hygiene review](pipeline-hygiene-checklist.md) |

In a review of 32 health-record studies, hard stops beat soft warnings in three of four head-to-head comparisons, but 11 studies reported workarounds and delays; good results went with heavy user involvement.[^powers] That is evidence by analogy, not from CRMs. Keep hard blocks few, and design them with the reps who hit them. One practitioner design blocks a single stage move and warns elsewhere.[^coffee]

### Catalogue (one row per rule)

| Code | Object | Scenario | Tier | Fires when | Message shown | Bypass | Owner | Added |
|---|---|---|---|---|---|---|---|---|
| OPP-001 | Opportunity | close date in the past on an open deal | hard block | new record or close date changed | "OPP-001: close date can't be in the past." | integration user | | |
| OPP-002 | Opportunity | products missing after the early stages | hard block | stage moves past stage 1 | "OPP-002: add products before leaving this stage." | integration user | | |
| OPP-003 | Opportunity | economic buyer and pain missing at proposal | hard block | stage moves to proposal | "OPP-003: name the economic buyer and the pain." | data loads | | |
| OPP-004 | Opportunity | stage skipped | hard block | stage moves more than one step forward | "OPP-004: stages can't be skipped." | managers | | |
| OPP-005 | Opportunity | closed-won deal reopened | hard block | stage changes from closed won | "OPP-005: closed-won deals are locked; ask RevOps." | RevOps | | |
| OPP-006 | Opportunity | closed won without signed order form or matching primary quote | hard block | stage set to closed won | "OPP-006: attach the signed order form; quote must match." | none | | |
| OPP-007 | Opportunity | closed lost without a loss reason | hard block | stage set to closed lost | "OPP-007: choose a loss reason." | data loads | | |
| OPP-008 | Opportunity | amount differs from primary quote recurring total | hard block | proposal exit, or quote change | "OPP-008: amount must equal the quote's annual recurring value." | integration user | | |
| OPP-009 | Opportunity | commit on a deal pushed more than twice | warning | forecast category set to commit | flag and alert to manager | | | |
| OPP-010 | Opportunity | persona or competitor blank | warning | any stage after 2 | daily digest | | | |
| OPP-R01 | Opportunity | no activity for ___ days | report | weekly | hygiene report | | | |
| OPP-R02 | Opportunity | open deals older than ___ times the median cycle | report | weekly | hygiene report | | | |
| ACC-001 | Account | customer account without ultimate parent | warning | record type set to customer | flag | | | |
| LEAD-001 | Lead or contact | lead source blank on create, including imports | hard block | new record | "LEAD-001: lead source is required." | none | | |

The published Salesforce sample rules include several of these: products required before passing an early stage, no close date in the past, no moving backwards after approval, and approval to close deals above a set amount.[^sfval] GitLab enforces a loss reason, and the competitor when lost to one, through validation rules.[^gitlab] HubSpot can require properties per stage and stop deals skipping stages or moving back, but super admins, workflows and the API can bypass most of those rules.[^hsrules]

### Pseudo-code for a stage-exit rule

```text
RULE OPP-003 "economic buyer and pain at proposal"
WHEN   stage IS CHANGED
AND    new stage = "Commercials proposed"
AND    (economic_buyer IS EMPTY OR pain IS EMPTY)
AND    current user NOT IN bypass_group          -- data loads, integrations
THEN   BLOCK SAVE with message on field economic_buyer:
       "OPP-003: name the economic buyer and the pain before proposing."
```

```text
RULE OPP-001 "no past close date on open deals"
WHEN   (record IS NEW OR close_date IS CHANGED)    -- old records stay editable
AND    is_closed = FALSE
AND    close_date < TODAY
THEN   BLOCK SAVE with message on field close_date: "OPP-001: close date can't be in the past."
```

### One Salesforce-style formula example

Shown only as one common example. A Salesforce validation rule blocks the save when the formula is true. `Economic_Buyer__c`, `Pain__c` and `Bypass_Validation__c` are illustrative custom fields.

```text
AND(
  ISCHANGED(StageName),
  ISPICKVAL(StageName, "Commercials Proposed"),
  OR( ISBLANK(Economic_Buyer__c), ISBLANK(Pain__c) ),
  NOT($Permission.Bypass_Validation__c)
)
```

Error message: "OPP-003: name the economic buyer and the pain before proposing." Show it on the economic buyer field.

### Rules for writing rules

- One scenario per rule, a unique code in the message, and the message shown on the field.[^trailheadval]
- Fire only on new or changed records, so old records don't block edits.[^trailheadval]
- Use the field's prior value to stop records leaving a locked state such as closed won.[^trailheadval]
- Give data loads and integrations a bypass permission.[^coffee]
- Test every new rule against a copy of recent records before release; see [Automation change-control checklist](automation-change-control-checklist.md).

## How to adapt

- **Early-stage:** five rules are enough: close date not in the past, amount on qualification, loss reason, signed order form at close won, lead source on create.
- **Enterprise, long cycles:** add gates for security review status and procurement before contracting.
- **Usage-priced:** add commit amount, overage rate and start date checks at proposal; block a closed-won deal with no billing account.
- **HubSpot or other CRMs:** stage-required properties and pipeline rules do the same job as validation rules.[^hsrules]
- **Stale deals:** prefer automation plus a report to a hard block. One practitioner community auto-closes stale early-stage deals and warns before closing later-stage ones, with a manager override.[^rcoop]

## Pitfalls

- Too many hard blocks. In one 2025 vendor survey, 37% said staff regularly make up CRM data to tell leaders what they want to hear; every block on a field reps can't truly fill raises that risk.[^validity25]
- Rules that fire on every save, so editing an old deal fails.[^trailheadval]
- No bypass for integrations, so a sync fails silently overnight.
- Messages without a code, so nobody can find which rule fired.
- Rules added without a catalogue row, so nobody knows why they exist a year later.
- Workflows and the API bypassing pipeline rules without anyone knowing.[^hsrules]
- Stage skipping left unchecked: in one vendor dataset, deals that skipped a stage were 46% less likely to close.[^ebsta24]

[^sfval]: Salesforce Help, sample opportunity management validation rules.
[^trailheadval]: Salesforce Trailhead, validation rule best practices.
[^coffee]: Coffee, how to implement MEDDIC inside Salesforce.
[^hsrules]: HubSpot, set up pipeline rules and conditional stage properties.
[^sfpath]: Salesforce Help, guide users with Path.
[^powers]: Powers et al., hard-stop alerts in electronic health records, JAMIA 2018.
[^validity25]: Validity, State of CRM Data Management, 2025.
[^rcoop]: RevOps Co-op, 9 easy fixes for better pipeline hygiene.
[^ebsta24]: Ebsta and Pavilion, B2B sales benchmarks 2024.
[^gitlab]: GitLab Handbook, go-to-market resources (opportunity types and stages).
