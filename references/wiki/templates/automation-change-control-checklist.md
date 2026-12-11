---
type: Template
title: "Automation change-control checklist"
description: "A checklist for changing CRM and GTM automations safely: request, design, sandbox build, canary test, full test, release notes and rollback."
status: stable
tags: [template, systems, change-management]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: gitlabsys, resource: /sources/gitlab-sales-systems.md }
  - { id: gitlabmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: sfarch, resource: /sources/salesforce-architects-record-triggered.md }
  - { id: sffault, resource: /sources/salesforce-trailhead-fault-paths.md }
  - { id: sfflows, resource: /sources/salesforce-trailhead-flows-pro.md }
  - { id: rcoop25, resource: /sources/revops-coop-state-2025.md }
x-revops-relations:
  - { rel: implements, to: /connective/systems.md }
  - { rel: implements, to: /failure-modes/untested-automation-changes.md }
  - { rel: implements, to: /metrics/automation-failure-rate.md }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "a business systems analyst or GTM engineer in larger teams" }
---

# Automation change-control checklist

## Purpose

CRM automations route leads, create renewals, fill fields and block bad data. A change that breaks one can silently corrupt records for weeks. In one survey, legacy automations causing unexpected behaviour were among the data problems teams named.[^rcoop25] This checklist puts the change-management practice on [Systems](../connective/systems.md) into a form a team can follow for every change.

## Template

Copy one checklist per change into the ticket.

### 1. Request

- [ ] Ticket opened before any work starts. Under financial-control (SOX) rules, a change to a production automation needs a change record first.[^gitlabmops]
- [ ] Requester and business owner named.
- [ ] Problem stated in one sentence, with the metric or report it affects.
- [ ] Priority and size set through [RevOps intake](revops-intake-and-prioritisation.md).
- [ ] Change class: standard (scheduled release), minor (fast path) or emergency.

### 2. Design

- [ ] Written plan: who it affects, when it fires, what it needs, what it does, and why.[^sfflows]
- [ ] Objects, fields and existing automations it touches, listed from the [data dictionary](gtm-data-dictionary.md).
- [ ] Order of execution checked. Keep one entry point per object and don't mix tool types on it; the platform does not guarantee the order of several triggers.[^sfarch]
- [ ] Error handling designed: every record and action step has a fault path with a useful message. Without one, a failing automation stops, shows a generic error and emails an admin.[^sffault]
- [ ] Reports or dashboards that depend on the changed fields identified.
- [ ] Rollback plan written before building.

### 3. Build in a sandbox

- [ ] Built in a sandbox, never in production. Edits made straight in production can be overwritten.[^sfflows]
- [ ] Coded automation in source control, with tests and code analysis.[^sfarch]
- [ ] Peer review by a second builder.

### 4. Test

- [ ] Test cases written: normal path, each branch, missing data, bulk load, and a record owned by an inactive user.
- [ ] Tested as each type of user that will trigger it.[^sfflows]
- [ ] Business owner signs off in the sandbox.[^gitlabsys]
- [ ] **Canary:** release to a small set of records or users first, and watch for a set period. In the maintainer's experience, a canary test came before the full test.[^operator] No published CRM source describes canary tests, so treat this as operator practice.
- [ ] **Full test:** run against a full copy of data or a full user group; compare record counts and field values before and after.

### 5. Release

- [ ] Released in the scheduled window. One public company ships CRM changes weekly, with sign-offs due two days before and senior approval for late additions.[^gitlabsys]
- [ ] Release notes published: what changed, who is affected, what users must do differently, and who to contact.
- [ ] Documentation updated where the team keeps automation records (a wiki or ticketing tool, in the maintainer's experience).[^operator]
- [ ] Emergency changes labelled for later review.[^gitlabsys]

### 6. After release

- [ ] Error emails and failure logs checked daily for one week; track [automation failure rate](../metrics/automation-failure-rate.md).
- [ ] Business owner reviews the change after release.[^gitlabsys]
- [ ] Ticket closed with a link to the release notes.

### 7. Rollback

- [ ] Trigger defined: for example any data loss, or error rate above ___% of runs.
- [ ] Steps: deactivate the new version, reactivate the previous one, and repair records changed in between using the before snapshot.
- [ ] Who may roll back without further approval: ___.
- [ ] Post-incident note within ___ business days.

## How to adapt

- **Early stage:** a short ticket, a sandbox test and a second person's check is enough. Skip the release calendar but keep the rollback plan.
- **Public company or audit controls:** keep every record and run the full path for every change, including emergency review.[^gitlabmops][^gitlabsys]
- **High automation density:** more than about 30 automations on one object or large record volumes suit a coded trigger framework rather than many flows.[^sfarch]
- **Marketing automation and routing tools:** apply the same checklist; a broken routing rule leaves leads unassigned within minutes.

## Pitfalls

- Quick fixes in production because the process feels slow. Offer a fast path for small changes instead. See [Automation changes made without testing](../failure-modes/untested-automation-changes.md).
- Testing only as an admin, who bypasses validation rules and sharing settings.
- No before snapshot, so a bad change cannot be repaired.
- Release notes nobody reads. Put the one thing users must do differently in the first line.
- Old automations never retired, so two versions fight over the same field.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^gitlabsys]: GitLab Handbook, sales systems change management.
[^gitlabmops]: GitLab Handbook, marketing operations (automation change management).
[^sfarch]: Salesforce Architects, record-triggered automation decision guide.
[^sffault]: Salesforce Trailhead, handle flow errors with fault paths.
[^sfflows]: Salesforce Trailhead, implement flows like a pro.
[^rcoop25]: RevOps Co-op, the 2025 state of RevOps survey.
