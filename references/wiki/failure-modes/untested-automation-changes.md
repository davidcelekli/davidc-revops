---
type: Failure Mode
title: "Automation changes made without testing"
description: "CRM automations, rules and integrations are changed straight in the live system, without a sandbox test, sign-off or record, so changes break routing, renewals or data and nobody can say what changed."
status: stable
tags: [systems, automation, crm]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: sfflows, resource: /sources/salesforce-trailhead-flows-pro.md }
  - { id: sfarch, resource: /sources/salesforce-architects-record-triggered.md }
  - { id: sffault, resource: /sources/salesforce-trailhead-fault-paths.md }
  - { id: gitlabsys, resource: /sources/gitlab-sales-systems.md }
  - { id: gitlabmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: hsorg, resource: /sources/hubspot-organize-workflows.md }
  - { id: rcoopstate, resource: /sources/revops-coop-state-2025.md }
  - { id: sfagent1, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: clayfn, resource: /sources/clay-gtm-engineering-function-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /connective/systems.md }
  - { rel: signalled_by, to: /metrics/automation-failure-rate.md }
  - { rel: fix_verified_by, to: /metrics/automation-failure-rate.md }
---

# Automation changes made without testing

## What happens

An admin or a well-meaning manager edits a flow, workflow, validation rule or integration directly in
the live CRM. Nobody tests it as each type of user, nobody signs it off, and nothing records why it
changed. Edits made straight in production can be overwritten later by work built
elsewhere.[^sfflows] Where several automations of different kinds fire on one object, the platform
does not guarantee their order, so a change to one can break another.[^sfarch] A practitioner survey
names legacy automations causing unexpected behaviour among the problems teams report.[^rcoopstate]
Most evidence here is vendor guidance, one public company's handbook and operator
experience.[^sfflows][^gitlabsys][^operator]

AI agents add a new version of this failure. Salesforce put a competitor block list on its own
agent; it then refused legitimate questions about a Microsoft Teams integration, and was replaced
with goal-based guidance.[^sfagent1]

## Signal

- Users report generic error messages when saving records: the sign of a flow failing without a
  fault path.[^sffault]
- Several automations, of different kinds, fire on the same object.[^sfarch]
- Automations that are switched on but ran nothing for 90 days, or show errors in the last 7
  days.[^hsorg]
- In our reasoning: errors rise in the week after a change, and nobody can list what changed in
  the CRM last month or who approved it.[^unsourced]

## How to check

- Ask SYS-Q04 and SYS-Q05 on [Systems](../connective/systems.md).
- Pull the CRM's change history for the last quarter and match each change to the ticket,
  sandbox test and sign-off that GitLab's process requires.[^gitlabsys]
- Measure [Automation failure rate](../metrics/automation-failure-rate.md) by week and look for jumps
  after releases (our reasoning).[^unsourced]

## Fix

Use the [automation change-control checklist](../templates/automation-change-control-checklist.md)
(request, design, sandbox, canary and full test, release, rollback). The parts with evidence:

- **One path for every change:** a ticket stating who asked and why; build in a sandbox; test as
  each type of user; sign-off by the business owner; then release.[^gitlabsys][^sfflows]
- **Test in two steps:** in the operator's practice, RevOps first ran a small canary test (a few
  records or a small group of users), then a full test, and documented every automation in a wiki
  or ticketing tool. This rests on operator experience only.[^operator]
- **A release rhythm:** GitLab ships CRM changes weekly, sign-offs due two days before; urgent
  changes are labelled emergencies and reviewed afterwards.[^gitlabsys] Clay releases twice a month
  with notes, from version-controlled workflows (vendor, about itself).[^clayfn]
- **Fault handling:** fault paths that show a useful message and reach one shared error
  handler.[^sffault] Source control and tests for coded automation.[^sfarch]
- **Owner:** RevOps or sales systems, with business owners signing off.[^gitlabsys][^operator]
- **Common snag:** the process gets so heavy that people go round it with quick fixes in production.
  GitLab's answer is an emergency path that is logged and reviewed rather than banned.[^gitlabsys]

## How to verify the fix

- Every change in the CRM's change history matches a ticket, a sandbox test and a sign-off, as
  GitLab requires.[^gitlabsys]
- [Automation failure rate](../metrics/automation-failure-rate.md) no longer jumps after releases.
  No benchmark exists for a normal post-release rise; this check is our reasoning.[^unsourced]

## What good looks like

- No automation or rule is edited directly in the live CRM; every change is built and tested in a
  sandbox against a written plan (who, when, inputs, action, why).[^sfflows][^gitlabsys]
- The business owner who asked signs off and reviews the result after release.[^gitlabsys]
- In the operator's practice, changes were tested on a small group first, then in full, and documented.[^operator]
- **By company type:** a public company under financial-control (SOX) rules needs a
  change-management record before any production automation changes.[^gitlabmops] A reasonable
  early-stage version is a short ticket, a sandbox test and a second person's check, still
  recorded.[^unsourced]

## Varies by segment

- Strictest at public companies under audit controls, where the record of each change is evidence
  for auditors.[^gitlabmops]
- In our reasoning, it matters most where automations run without a person watching (high-volume
  transactional and product-led motions), and costs more per incident on enterprise deals, where a
  broken renewal or delivery automation hits fewer but larger deals.[^unsourced]

[^sfflows]: Salesforce Trailhead, "Implement flows like a pro", undated.
[^sfarch]: Salesforce Architects, "Record-triggered automation decision guide", undated.
[^sffault]: Salesforce Trailhead, "Handle flow errors with fault paths", undated.
[^gitlabsys]: GitLab Handbook, "Sales systems change management", 2026-11-04.
[^gitlabmops]: GitLab Handbook, "Marketing operations" (automation change management), 2026-11-04.
[^hsorg]: HubSpot Knowledge Base, "Organise your workflows", 2026-09-09.
[^rcoopstate]: RevOps Co-op, "The 2025 state of RevOps survey", 2025.
[^sfagent1]: Salesforce, "From pilot to playbook: what we learned from our first year using Agentforce", 2025-09-18. Company-reported.
[^clayfn]: Clay, "How we built our GTM engineering function", 2026-04-25. Vendor, about itself.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
