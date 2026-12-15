---
type: Case Study
title: "Operator case: CRM governance with stage gates and canary-tested automations"
description: "One CRM set-up from the operator's experience: account hierarchy, opportunity record types, hard blocks versus warnings, and automations released only after a canary test and a full test."
status: stable
tags: [case, operator, systems, data-model, pipeline]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: illustrates, to: /connective/systems.md }
  - { rel: illustrates, to: /connective/data-model.md }
  - { rel: illustrates, to: /connective/pipeline-management.md }
  - { rel: illustrates, to: /failure-modes/untested-automation-changes.md }
  - { rel: illustrates, to: /failure-modes/unenforced-stage-requirements.md }
  - { rel: illustrates, to: /failure-modes/account-hierarchy-missing.md }
  - { rel: illustrates, to: /failure-modes/undocumented-crm-fields.md }
  - { rel: illustrates, to: /metrics/automation-failure-rate.md }
  - { rel: illustrates, to: /metrics/stage-field-completeness.md }
---

# Operator case: CRM governance with stage gates and canary-tested automations

This is an operator case. It is generalised from the maintainer's interviews and rests on operator evidence only.[^operator] It describes one CRM set-up as the operator gave it. The notes don't tie it to a named employer among the operator's B2B software companies, so this case describes the set-up, not one company's history. Object, field and tool names are left generic.

## Situation

The go-to-market ran on one major CRM. RevOps owned the CRM: its objects, rules and automations.[^operator]

## What was wrong

The notes record no prior problem. The wiki's reading is that each part guards against a known failure: teams at one customer that can't be rolled up ([Account hierarchy missing](../failure-modes/account-hierarchy-missing.md)), deals that move or close without required fields ([Unenforced stage requirements](../failure-modes/unenforced-stage-requirements.md)), and automation changes that break live processes ([Untested automation changes](../failure-modes/untested-automation-changes.md)).

## What changed

- **Objects:** account, contact (no separate lead object), opportunity, and opportunity line items, plus custom objects where the business needed them. A data dictionary described them.[^operator]
- **Account hierarchy:** each team with its own subscription was a child account under a parent. Subsidiary parents rolled up to a top-level account, giving three levels: top-level, parent, child.[^operator]
- **Record types:** accounts were typed as prospect, client, partner, competitor or non-target. Opportunities were typed as new, upsell or renewal.[^operator]
- **Hard blocks and warnings:**
  - Hard blocks were the stage exit criteria. A deal couldn't leave a stage, or close won, with required fields missing. Every deal needed a close date, which couldn't be in the past, a new-revenue amount and a lead source.[^operator]
  - Fields not needed to close, but important for analysis, raised warnings instead of blocking.[^operator]
  - Reports covered patterns across many deals, which no single-record rule can catch.[^operator]
- **Automations:** RevOps automated lead routing, dependent and conditional fields, renewal creation, delivery records after closed won, moving a deal to closed won when the quote was signed, and filling some deal fields from call transcripts.[^operator]
- **Release process:** RevOps built and tested each automation. It ran a canary test first, then a full test, and documented the change in a ticketing tool or a wiki.[^operator]

## Results

- The notes record the set-up and its rules, not a measured result. No error rate, completeness figure or before-and-after comparison was recorded.

## Lessons

- Each rule was put in one of three tiers: block what the stage needs, warn on what analysis needs, report on patterns.[^operator] The [Validation rule and stage-gate catalogue](../templates/validation-rule-catalogue.md) sets this out.
- A child account per buying team let both the team and the whole customer be measured.[^operator]
- Automations went through a canary test and then a full test, and each change was documented.[^operator] The [Automation change-control checklist](../templates/automation-change-control-checklist.md) covers the full process; [Automation failure rate](../metrics/automation-failure-rate.md) shows whether it is working.
- A data dictionary described the objects.[^operator] See the [GTM data dictionary](../templates/gtm-data-dictionary.md) template.

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Agent-assisted updates with evidence and human approval

**Situation.** In a small developer-led company, technical sellers spent time transcribing call details into CRM, and finance and commercial records could diverge.[^operator]

**Operating change.** An agent proposed updates after calls for human approval. A separate control compared signed terms with CRM and Finance records. Usage evidence governed observed consumption. RevOps triaged weekly anomalies and resolved discrepancies after approval. Recurring exceptions were documented or turned into rules.[^operator]

**Observed result.** The operator reported less manual data entry. Estimated amount and expected close date were frequent errors, prompting review of historical proposals against transcripts and records.[^operator]

**Check to apply.** Audit approval decisions by field and source. Track false updates, incorrect abstentions and recurring exceptions. Keep proposed changes distinct from committed writes and verify that the approved record matches the governing evidence.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
