---
type: Metric
title: "Automation failure rate"
description: "Share of CRM automation runs in a period that end in an error, plus a count of active automations that failed or ran nothing at all."
status: stable
tags: [systems, automation, crm]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.revops-operating-system.automation_failure_rate
x-revops-synonyms: ["workflow error rate"]
x-revops-hint: "Failed runs / all runs in the period, counted per automation; runs stopped on purpose by a condition or validation rule are not failures. Also count active automations with errors in 7 days and idle ones with no runs in 90."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: none, grain: automation, excludes: [intentional_stops], direction: lower_better }
sources:
  - { id: hsorg, resource: /sources/hubspot-organize-workflows.md }
  - { id: sffault, resource: /sources/salesforce-trailhead-fault-paths.md }
  - { id: gitlabsys, resource: /sources/gitlab-sales-systems.md }
  - { id: rcoopstate, resource: /sources/revops-coop-state-2025.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/systems.md }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "RevOps or sales systems; a GTM engineer where workflows are coded" }
---

# Automation failure rate

## Definition

How often the automations in a CRM (flows, workflows, triggers and the integrations that write to
it) fail when they run, and how many are broken or idle. The inputs come from CRM product features
and error handling, described in vendors' documentation; no source measures outcomes.[^hsorg][^sffault]

## Formula

- **Run failure rate:** runs that ended in an error in the period ÷ all runs in the period, counted
  per automation so one noisy automation is visible. Count weekly, and leave out runs stopped on
  purpose by a condition or a validation rule working as designed. These choices are our
  reasoning, not a published standard.[^unsourced]
- **Automations with errors:** active automations with at least one error in the last 7 days. One CRM
  vendor's product offers this filter.[^hsorg]
- **Idle automations:** switched on but ran nothing in the last 90 days; the same vendor offers a
  90-day filter.[^hsorg]

## When and how it is measured

- From the CRM's automation error logs and admin error emails. Without a fault path, a failing flow
  stops, shows the user a generic error and emails an administrator, so the emails count only if
  someone collects them.[^sffault]
- Read it weekly and after every release, next to the release record, so a jump can be traced to a
  change. GitLab's weekly release with a record of each change makes that possible; the reading
  rhythm is our reasoning.[^gitlabsys][^unsourced]
- In the operator's experience, RevOps owned the automations and their testing, so RevOps owns this
  number.[^operator]
- Process for changes: [automation change-control checklist](../templates/automation-change-control-checklist.md).

## Benchmarks

No benchmark rate found. What exists:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One CRM vendor's product | filters for workflows with errors in the last 7 days, and off or idle for 90 days; these are product windows, not targets | 2026, product documentation | [^hsorg] | vendor |
| RevOps practitioners | legacy automations causing unexpected behaviour named among reported data problems; no rate given | 2025, practitioner survey | [^rcoopstate] | survey |

## What good looks like

- Failures land in one shared error handler, not one admin's inbox.[^sffault]
- The 7-day error and 90-day idle filters (or their equivalent) are checked on a schedule.[^hsorg]
- In our reasoning: every active automation has a named owner; none fails for more than a week
  without a ticket; idle ones are switched off or documented each month; and a post-release rise
  is traced to its change.[^unsourced]
- **By company type:** a public company under audit controls keeps the record of each change and
  emergency fix, so a failure can be tied to a reviewed change.[^gitlabsys]

## Pitfalls

- A low failure rate can hide automations that run "successfully" but write wrong values; check the
  outcome too, for example [renewals created](renewal-opportunity-lead-time.md) for every won deal.
  Counting validation-rule blocks as failures pushes teams to loosen good rules. Integrations
  writing through an API may log errors in the other system, so collect both. All three are our
  reasoning.[^unsourced]
- Without a fault path, a failure reaches only an admin's email, so an uncollected inbox reads as
  zero failures.[^sffault]

[^hsorg]: HubSpot Knowledge Base, "Organise your workflows", 2026-09-09.
[^sffault]: Salesforce Trailhead, "Handle flow errors with fault paths", undated.
[^gitlabsys]: GitLab Handbook, "Sales systems change management", 2026-11-04.
[^rcoopstate]: RevOps Co-op, "The 2025 state of RevOps survey", 2025.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
