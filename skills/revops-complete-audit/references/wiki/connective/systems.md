---
type: Connective Topic
title: "Systems"
description: "Which system is the record for which object, how the systems pass data between them, and how automations, rules and AI agents on top of them are built, changed and governed."
status: stable
tags: [connective]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: nist-ai-rmf-1, resource: /sources/nist-ai-rmf-1.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: sfarch, resource: /sources/salesforce-architects-record-triggered.md }
  - { id: sfflows, resource: /sources/salesforce-trailhead-flows-pro.md }
  - { id: sffault, resource: /sources/salesforce-trailhead-fault-paths.md }
  - { id: hsorg, resource: /sources/hubspot-organize-workflows.md }
  - { id: gitlabsys, resource: /sources/gitlab-sales-systems.md }
  - { id: gitlabmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: nintex, resource: /sources/nintex-docusign-connect.md }
  - { id: natwest, resource: /sources/natwest-autosumm-2025.md }
  - { id: powers, resource: /sources/powers-hard-stop-alerts-2018.md }
  - { id: sfvalprac, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: posthog, resource: /sources/posthog-crm-handbook.md }
  - { id: rcoopstate, resource: /sources/revops-coop-state-2025.md }
  - { id: sos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: rvren, resource: /sources/revengine-renewals-salesforce.md }
  - { id: hsobj, resource: /sources/hubspot-understand-objects.md }
  - { id: hsrules, resource: /sources/hubspot-pipeline-rules.md }
  - { id: coffee, resource: /sources/coffee-meddic-in-salesforce.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: sfassign, resource: /sources/salesforce-assignment-rules.md }
  - { id: gitlabgtm, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: sfagent1, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: sfagentsup, resource: /sources/salesforce-agentforce-support-lessons-2025.md }
  - { id: hubq3, resource: /sources/hubspot-q3-2025-earnings-call.md }
  - { id: iconiqgtm, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: validity25, resource: /sources/validity-crm-data-2025.md }
  - { id: hightouch, resource: /sources/hightouch-dear-crm-2022.md }
  - { id: fivetran, resource: /sources/fivetran-acquires-census-2025.md }
  - { id: bvpai, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: ldv, resource: /sources/trailhead-ldv-data-model.md }
  - { id: glrhythm, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: redman, resource: /sources/redman-mitsmr-data-quality-2017.md }
  - { id: rwiz, resource: /sources/revenue-wizards-revops-2025.md }
  - { id: clayfn, resource: /sources/clay-gtm-engineering-function-2026.md }
  - { id: anthgtm, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: oaigtm, resource: /sources/openai-gtm-postings-2026.md }
x-revops-relations:
  - { rel: part_of, to: /stages/revops-operating-system.md }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "automations, validation rules and change control in most teams" }
  - { rel: owned_by, to: /roles/business-systems-analyst.md, note: "systems of record and integrations once there are several systems" }
  - { rel: owned_by, to: /roles/gtm-engineer.md, note: "coded workflows and AI agents in AI-forward or scaled teams" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/pipeline-management.md }
  - { rel: governed_by, to: /connective/lead-lifecycle.md }
---

# Systems

## Summary

Which system holds the record for each revenue object, how data passes between systems, and how
the automations, validation rules and AI agents on top are built, changed and governed.

- **Integrations act on final events only.** A signature integration firing on every envelope status
  can attach the contract several times.[^nintex] Closed won creates the renewal and delivery
  records.[^sfben][^operator]
- **Automations fail visibly.** One entry point per object, since trigger order is not
  guaranteed;[^sfarch] fault paths to one error handler;[^sffault] automations with errors in 7 days
  or idle for 90 are reviewed.[^hsorg]
- **One change path:** ticket, sandbox, test as each user, business-owner sign-off, scheduled release,
  emergencies reviewed later.[^gitlabsys][^sfflows] The operator ran a canary test before the full
  test and documented every automation.[^operator]
- **Three tiers of rules:** hard blocks for stage entry and exit, warnings for analytics fields,
  reports for patterns.[^operator] In health records, hard stops beat soft warnings in three of four
  head-to-head studies, but badly designed ones were worked around.[^powers]
- **AI agents get clean data and a human handoff.** After clean-up, Salesforce's SDR agent's "I don't
  know" rate fell from 30% to under 10%;[^sfagent1] its support agent hands about 4% of conversations
  to a person.[^sfagentsup]

Top failure modes: [Automation changes made without testing](../failure-modes/untested-automation-changes.md),
[Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md),
[Renewal not created at close](../failure-modes/renewal-not-created-at-close.md),
[Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md),
[Quotes made outside the CRM](../failure-modes/quotes-outside-the-crm.md).

Owned by the [CRM administrator](../roles/crm-administrator.md), with a
[business systems analyst](../roles/business-systems-analyst.md) for integrations and a
[GTM engineer](../roles/gtm-engineer.md) for coded workflows and agents. Stage:
[RevOps operating system](../stages/revops-operating-system.md).

## Scope

Systems of record and integrations; what to automate; building and changing automations; hard
blocks, warnings and reports; hygiene as a systems problem; AI agents. Elsewhere: objects,
duplicates, field ownership and the data dictionary on [Data model](data-model.md); fields per stage
on [Pipeline management](pipeline-management.md); routing and lead SLAs on
[Lead lifecycle](lead-lifecycle.md); staffing on [RevOps team design](revops-team-design.md).
Templates: [automation change-control checklist](../templates/automation-change-control-checklist.md),
[validation rule catalogue](../templates/validation-rule-catalogue.md),
[lead and account routing spec](../templates/lead-account-routing-spec.md).

## Operator view

From the maintainer's interviews:[^operator]

- **Who built automations:** RevOps built them and tested them, first with a small canary test (a
  few records or users), then with a full test. Every automation was documented in a wiki or
  ticketing tool.[^operator]
- **What was automated:**
  - lead routing;
  - dependent and conditional fields (fields that appear, or become required, based on another
    field's value);
  - creating the renewal opportunity;
  - creating delivery records once a deal was closed won;
  - moving a deal to closed won when the quote was signed;
  - partly filling deal fields from call transcripts, to keep deal data clean.[^operator]
- **Validation:**
  - Rules mainly blocked moving stages, and closing won, without the required fields.
  - They also required a close date, blocked close dates in the past, and required the new-revenue
    amount and the lead source.[^operator]
- **Three tiers:**
  - Hard blocks were the stage entry and exit criteria.
  - Warnings covered fields not needed to close a deal but important for analytics.
  - Reports gave views across many opportunities, for wider insight.[^operator]
- **Alerts:** missed service levels were tracked in CRM and BI dashboards, with alerts to managers
  in a team chat tool and by email.[^operator]
- **Hygiene:** the RevOps team kept dedicated hygiene dashboards (see
  [Reporting and dashboards](reporting-dashboards.md)).[^operator]

## How it works

### Systems of record and how data passes

- **System of record:** here, the one system whose copy of an object wins when two disagree. A
  reasonable default: the CRM owns accounts, contacts and opportunities; quoting owns quotes;
  e-signature the signed document; billing invoices; the product usage; the support tool tickets;
  the warehouse holds reporting copies.[^unsourced] CRMs now ship quotes, invoices and subscriptions
  as standard objects, so the split is a choice to write down.[^hsobj]
- **Integrations pass data at set events:** signature updates the opportunity;[^nintex] closed won
  creates billing and delivery records.[^operator] One e-signature integration, unless limited to
  completed envelopes, runs several times per signing and attaches the contract each time.[^nintex]
- **The warehouse as a hub:** usage, billing and support data modelled in the warehouse and pushed
  back into the CRM ("reverse ETL"). Vendor material and one acquisition, not
  outcomes.[^hightouch][^fivetran] GitLab keeps the forecast in the CRM, health and usage in a
  customer-success platform, and joins them in one account view.[^glrhythm]

**What good looks like**

- One system is declared the source of truth for each object, as GitLab does for its forecast.[^glrhythm]
- Integrations act only on final events, and a repeat event creates no second record.[^nintex]
- **By company type:** usage-based companies feed usage from the warehouse into CRM and
  billing;[^hightouch] AI-native startups try CRMs that log activity without rep entry.[^bvpai]

**Common issues, root causes and fixes**

- **Quotes built outside the CRM:** quoting not tied to the opportunity. Fix: see [Quotes made outside the CRM](../failure-modes/quotes-outside-the-crm.md).[^unsourced]
- **Delivery retyped after close:** no integration. Fix: see [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md).[^operator]
- **Duplicate records from one event:** fires on every status. Fix: final status only.[^nintex]
- **Too many tools:** each team buys its own; only 34% run one platform (vendor survey). Fix: a system-of-record table and a consolidation plan.[^sos]

**Metrics teams usually watch**

- [Quote data integrity](../metrics/quote-data-integrity.md): quotes and opportunities agree.
- [Booking accuracy](../metrics/booking-accuracy.md): systems agree with the signed paper.
- [Won without provisioning](../metrics/won-without-provisioning.md): delivery integration works.

### What to automate in the CRM

Automate steps that follow a clear rule and happen often; leave judgement, such as forecast
category, to people. That is our reasoning, consistent with the operator's list.[^unsourced]

- **Lead routing:** rules and SLAs are on [Lead lifecycle](lead-lifecycle.md); specify them with the
  [lead and account routing spec](../templates/lead-account-routing-spec.md). Unmatched records go to
  the default owner.[^sfassign]
- **Dependent fields:** for example a competitor field only when the loss reason is "lost to
  competitor".[^operator][^gitlabgtm]
- **Renewal creation:** closed won creates a linked renewal opportunity a year out, with term and
  auto-renewal fields.[^sfben][^rvren][^posthog]
- **Delivery records and closed won on signature:** the operator automated both;[^operator] an
  e-signature integration can set the stage on signing.[^nintex]
- **Housekeeping:** one company reassigns an untouched task after 10 days, then closes
  it;[^posthog] records of leavers are reassigned automatically.[^leandata]
- **Whole tasks** go to agents: see [AI agents in GTM operations](#ai-agents-in-gtm-operations).

**What good looks like**

- Every renewable won deal has a linked renewal opportunity, created automatically.[^sfben][^rvren]
- Every won deal has a delivery record, created without retyping (operator practice).[^operator]
- Automations reps build for themselves reach RevOps, which scales the useful ones.[^iconiqgtm]
- **By company type:** services-heavy companies need scope and hours on the delivery record, an
  inference from the operator's delivery automation.[^operator][^unsourced]

**Common issues, root causes and fixes**

- **Renewals forgotten:** creation depends on memory. Fix: see [Renewal not created at close](../failure-modes/renewal-not-created-at-close.md).[^sfben]
- **Won deals never delivered:** no record after close. Fix: automate it and report won deals without one. See [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md).[^operator][^unsourced]
- **Leads stuck with a default owner:** no rule matched.[^sfassign] Fix: see [Unassigned leads](../failure-modes/unassigned-leads.md).
- **Rep-built automations nobody maintains:** they break when the rep leaves. Fix: RevOps adopts them.[^iconiqgtm]

**Metrics teams usually watch**

- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md): renewals exist early enough.
- [Time to provision](../metrics/time-to-provision.md): closed won to customer access.
- [Time to assignment](../metrics/time-to-assignment.md): routing speed.

### Filling deal fields from call transcripts, with human review

- Reps spend about 40% of their time selling (vendor survey).[^sos] The operator filled deal fields
  partly from call transcripts to keep data clean.[^operator]
- **Closest evidence, from banking service calls:** a bank summarised about 12,000 calls a month,
  saving about 15 minutes each. Of 300+ reviewed summaries, 89% needed no edits and about one in ten
  needed a fix.[^natwest]
- **Typed data is weak too:** 37% in a vendor survey say staff regularly make up CRM data.[^validity25]

**What good looks like**

- The model proposes; the deal owner confirms before values reach forecast or stage-gate fields. In
  our reasoning, by analogy with the bank's review of its summaries.[^natwest][^unsourced]
- Each value records its call and whether a person confirmed it; in our reasoning, the edit rate
  can't be measured otherwise.[^unsourced]
- **By company type:** sensitive-data companies check consent and processing first (see
  [Sensitive data](../segments/sensitive-data.md)).[^unsourced]

**Common issues, root causes and fixes**

- **Values saved without review:** the model writes straight to the field. Fix: propose, then confirm.[^natwest][^unsourced]
- **Nobody knows which values came from a model:** no flag. Fix: store the source call and a confirmation flag.[^unsourced]
- **Made-up typed values:** reps type what leaders want. Fix: compare typed and captured values.[^validity25][^unsourced]

**Metrics teams usually watch**

- Edit rate: share of AI-proposed values a person changed, by field.[^natwest]
- [Stage field completeness](../metrics/stage-field-completeness.md), before and after.

### Building automations well

Mostly CRM vendors' own guidance, not measured outcomes.[^sfarch][^sfflows]

- **Tool by load:** point-and-click flows for lightly automated objects; a coded trigger framework
  above about 30 automations or at large volumes.[^sfarch]
- **One entry point per object.** Several triggers run in no guaranteed order; small automations in a
  set order beat one giant one.[^sfarch] Routing rules too: the first match wins.[^sfassign]
- **Plan, then test against the plan:** who, when, inputs, action, why.[^sfflows]
- **Fault paths:** without one, a failing flow shows a generic error and emails an admin. Send errors
  to one reusable handler.[^sffault]
- **Failing and idle automations:** one product filters errors in the last 7 days and workflows idle
  for 90.[^hsorg] Legacy automations misbehaving is a reported problem.[^rcoopstate]
- **Data skew:** over 10,000 children under one parent causes lock failures; avoid catch-all
  "Unassigned" accounts.[^ldv]
- **Alerts:** the operator sent missed-service-level alerts to managers by chat and email.[^operator]

**What good looks like**

- One entry point, or a documented order, per object.[^sfarch]
- Every automation has a purpose, an owner and a fault path to one place.[^sfflows][^sffault]
- Failing and idle automations are found with the 7-day and 90-day filters and reviewed on a
  schedule.[^hsorg][^unsourced]
- **By company type:** dense-automation companies move to code with tests and source control.[^sfarch]

**Common issues, root causes and fixes**

- **Automations collide:** several tools on one object. Fix: one entry point. See [Automation changes made without testing](../failure-modes/untested-automation-changes.md).[^sfarch]
- **Generic errors:** no fault path. Fix: one error handler.[^sffault]
- **Orphaned automations:** never documented. Fix: scheduled review.[^hsorg][^rcoopstate][^unsourced]
- **Routing spread across tools:** see [Routing rules nobody can explain](../failure-modes/opaque-routing-rules.md).[^sfassign]

**Metrics teams usually watch**

- [Automation failure rate](../metrics/automation-failure-rate.md): runs that error, and automations failing or idle.
- Automations per object, against about 30 for a coded framework.[^sfarch]
- Largest child count per parent, against 10,000.[^ldv]

### Change management

The step-by-step path is the
[automation change-control checklist](../templates/automation-change-control-checklist.md). The
evidence behind it is one public company, vendor training and operator experience; none measures
outcomes.[^gitlabsys][^sfflows][^operator]

- **Ticket, sandbox, sign-off:** each change is a ticket, built and tested in a sandbox, signed off and
  reviewed after release by the business owner who asked.[^gitlabsys] Edits made straight in
  production can be overwritten; test as each user.[^sfflows]
- **Canary, then full test:** the operator tested on a few records or users first, then in full, and
  documented every automation in a wiki or ticketing tool. No published CRM source describes canary
  tests.[^operator]
- **Release rhythm:** GitLab releases weekly, sign-offs two days before, with emergency changes
  labelled and reviewed.[^gitlabsys] Clay releases twice monthly with notes from version-controlled
  workflows (vendor, about itself).[^clayfn]
- **Audit controls:** under SOX (US financial controls), a production automation change needs a
  change record first.[^gitlabmops] Anthropic is hiring to build a deployment pipeline with agentic,
  human-in-the-loop and AI-assisted lanes for its audited GTM system (job posting).[^anthgtm]
- **Capacity:** 23% of RevOps professionals in one survey work solo.[^rwiz] Ratios are on
  [RevOps team design](revops-team-design.md).

**What good looks like**

- No edits in the live CRM; every change has a ticket, test record, sign-off and release date.[^gitlabsys][^sfflows]
- Small-group test first, then full; every automation documented (operator practice).[^operator]
- **By company type:** public companies keep a record of every production change.[^gitlabmops] A
  reasonable early-stage default is a short ticket, a sandbox test and a second person's
  check.[^unsourced]

**Common issues, root causes and fixes**

- **Quick fixes in production:** the process is too slow. Fix: a fast path, with emergencies labelled and reviewed. See [Automation changes made without testing](../failure-modes/untested-automation-changes.md).[^gitlabsys]
- **Changes nobody can explain:** no documentation. Fix: document every automation.[^operator]
- **Audit findings:** production changes without a record. Fix: record first.[^gitlabmops]

**Metrics teams usually watch**

- Share of changes with a ticket, test and sign-off.[^gitlabsys]
- Emergency changes per quarter.[^gitlabsys]
- [Automation failure rate](../metrics/automation-failure-rate.md) in the week after each release.

### Hard blocks, warnings and reports

This page is the home for choosing the tier; list each rule in the
[validation rule catalogue](../templates/validation-rule-catalogue.md). Fields per stage are on
[Pipeline management](pipeline-management.md).

- **Three tiers (operator practice):** hard blocks for stage entry and exit and closing won; warnings
  for analytics fields; reports for patterns across deals.[^operator]
- **Few hard gates:** one practitioner design blocks only the move to proposal without an economic
  buyer and pain.[^coffee]
- **Analogy from health records:** across 32 studies, hard stops mostly improved outcomes and beat
  soft warnings in three of four head-to-head studies. Eleven reported workarounds or delays; good
  results went with user involvement and design in rounds.[^powers]
- **Our reading:** block the few things that must be true, designed with the people who hit them.
  Not a tested CRM result.[^unsourced]
- **Rule design:** error on the field; fire only on new or changed records; use the prior value to
  stop closed-won deals being reopened.[^sfvalprac] In one CRM, admins, workflows and the API bypass
  most pipeline rules.[^hsrules]
- **Agents:** a competitor block list stopped Salesforce's agent answering legitimate integration
  questions; goal-based guidance replaced it.[^sfagent1]

**What good looks like**

- Every rule is labelled block, warning or report; each block traces to a stage criterion.[^operator]
- Blocks are few, plainly worded and designed with reps.[^coffee][^powers][^sfvalprac]
- **By company type:** enterprise deals add approval blocks on large deals.[^sfval]

**Common issues, root causes and fixes**

- **Analytics fields made mandatory:** Fix: move them to warnings or reports.[^operator]
- **Placeholder values:** blocks designed without users. Fix: involve reps; see [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md).[^powers][^validity25]
- **Old records can't be saved:** Fix: fire on new or changed values only.[^sfvalprac]
- **Blunt rules block good cases:** Fix: test each block on past records first.[^sfagent1][^unsourced]

**Metrics teams usually watch**

- [Stage field completeness](../metrics/stage-field-completeness.md): whether blocks and warnings work.
- Rule hit rate and placeholder ("TBD") rate; in our reasoning, high values show a rule is too strict.[^unsourced]

### CRM hygiene and data quality

The state of CRM data, duplicates, field ownership and the data dictionary are on
[Data model](data-model.md). This subsection keeps what is a systems problem.

- **Fix at creation:** remove root causes where records are created, and make the business
  responsible.[^redman]
- **Imports and integrations obey the rules:** one public company enforces lead source on
  import;[^gitlabmops] bypasses by workflows and the API need watching.[^hsrules]
- **Dashboards:** the operator's team kept hygiene
  dashboards ([Reporting and dashboards](reporting-dashboards.md)).[^operator]
- **Agents expose bad data:** after clean-up, Salesforce's SDR agent's "I don't know" rate fell from
  30% to under 10%.[^sfagent1]

**What good looks like**

- Fields an agent will read are cleaned before rollout.[^sfagent1][^sfagentsup]
- Imports obey required fields, or their bypasses are known.[^gitlabmops][^hsrules]
- **By company type:** product-led companies, with many self-created records, match them at creation
  (see [Data model](data-model.md)).[^redman][^unsourced]

**Common issues, root causes and fixes**

- **Imports bring in bad data:** they skip validation. Fix: enforce on import.[^gitlabmops]
- **AI rollout on dirty data:** Fix: clean first, track "I don't know".[^sfagent1]
- **Undefined fields or stale deals:** see [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md) and [Stale pipeline left open](../failure-modes/stale-pipeline.md).

**Metrics teams usually watch**

- [Duplicate record rate](../metrics/duplicate-record-rate.md): hygiene outcome.
- [Idle owned-account rate](../metrics/idle-owned-account-rate.md): accounts owned but not worked.
- Agent "I don't know" rate, a direct read on data quality.[^sfagent1]

### AI agents in GTM operations

An **AI agent** here takes a task from start to finish on a language model and hands off to a person
when it can't. It inherits the systems' data quality.[^sfagent1] Companies hand agents support
questions, dormant leads, prospecting, data work and inbound triage.[^sfagentsup][^hubq3][^iconiqgtm][^gamma]
Results are on the [Salesforce agents case](../cases/public-salesforce-ai-agents-first-year.md),
[SDR and BDR](../areas/sdr-bdr.md) and [Customer support](../areas/customer-support.md).

**Governance in the published cases:**

- **Clean sources first.** Conflicting knowledge made Salesforce's agents invent answers; it
  consolidated sources and deleted duplicate content.[^sfagent1]
- **Keep a human handoff.** About 4% of Salesforce support conversations go to a person, and those
  are reviewed for knowledge gaps. It resolves over 84%, against about 62%+ across HubSpot customers
  (both company-reported).[^sfagentsup][^hubq3]
- **Define when a person reviews an agent's action:** a named role at OpenAI (job posting).[^oaigtm]
- **Consolidate:** Salesforce merged narrow agents into one employee and one manager agent.[^sfagent1]

**What good looks like**

- Each agent has an owner, a job, the records it may change and a handoff rule.[^sfagentsup][^oaigtm][^unsourced]
- Resolution, handoff and "I don't know" rates are tracked from day one.[^sfagentsup][^sfagent1]
- Agent changes to stage, amount or forecast category are proposed, then confirmed; our reasoning,
  by analogy with transcript fields.[^unsourced]
- **By company type:** AI-native self-serve companies such as Gamma run inbound through agents from
  the start.[^gamma]

**Common issues, root causes and fixes**

- **Agent invents answers:** conflicting sources. Fix: consolidate.[^sfagent1]
- **Handoff rate pushed to zero:** Fix: accept a small rate and mine those cases.[^sfagentsup]
- **Rollout blocked by data:** 45% of CRM users say their data isn't AI-ready. Fix: clean up before the pilot.[^validity25]

**Metrics teams usually watch**

- Resolution and human-handoff rates.[^sfagentsup][^hubq3]
- "I don't know" rate.[^sfagent1]
- [Automation failure rate](../metrics/automation-failure-rate.md), extended to agent runs.

### NIST AI Risk Management Framework

Its four functions address governance, context, measurement and management of AI risks.[^nist-ai-rmf-1] The framework is voluntary guidance. It does not certify a deployment or authorize a write.[^nist-ai-rmf-1]

**How to apply it.** For a CRM or support agent, define which fields and actions it can propose, who approves consequential changes, how evidence is recorded, and how operators pause or reverse an error. Sample accepted and rejected actions and review performance by field or ticket tier.

## What good looks like by segment

Only segments where practice really differs.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Enterprise](../segments/enterprise.md) | custom terms and approvals[^unsourced] | approval blocks;[^sfval] one forecast system plus an account view[^glrhythm] | [booking differs from contract](../failure-modes/booked-deal-differs-from-contract.md) |
| [Product-led](../segments/plg.md) | sign-ups create records[^posthog] | inbound split between people and agents[^gamma] | duplicate contacts (see [Data model](data-model.md)) |
| [Usage-based](../segments/usage-based.md) | data work is about 30% of RevOps time[^iconiqgtm] | usage from warehouse to CRM and billing[^hightouch] | [unbilled usage](../failure-modes/unbilled-usage.md) |
| [Services-heavy](../segments/services-heavy.md) | delivery is the product[^unsourced] | delivery record with scope and hours on close[^operator][^unsourced] | [won deals with no delivery record](../failure-modes/manual-provisioning-after-close.md) |

## Metrics

- [Automation failure rate](../metrics/automation-failure-rate.md): automations failing or idle.
- [Duplicate record rate](../metrics/duplicate-record-rate.md): hygiene outcome.
- [Stage field completeness](../metrics/stage-field-completeness.md): whether blocks work.
- [Quote data integrity](../metrics/quote-data-integrity.md): quote vs opportunity.
- [Booking accuracy](../metrics/booking-accuracy.md): systems vs signed paper.
- [Won without provisioning](../metrics/won-without-provisioning.md): delivery automation.
- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md): renewal automation.

## Failure modes

- [Automation changes made without testing](../failure-modes/untested-automation-changes.md): the main failure here.
- [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md): missing blocks.
- [Renewal not created at close](../failure-modes/renewal-not-created-at-close.md): broken automation.
- [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md): no delivery integration.
- [Quotes made outside the CRM](../failure-modes/quotes-outside-the-crm.md): record bypassed.
- [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md): systems out of step.
- [Routing rules nobody can explain](../failure-modes/opaque-routing-rules.md): routing without order.
- [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md): no data dictionary.
- [Stale pipeline left open](../failure-modes/stale-pipeline.md): common hygiene failure.

## Auditor questions

- **SYS-Q01** For accounts, contacts, opportunities, quotes, contracts, invoices, usage and tickets,
  which system is the record? Where is that written down?
  - Listen for: [Quotes made outside the CRM](../failure-modes/quotes-outside-the-crm.md), [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **SYS-Q02** What happens automatically when a deal closes won? What is created, in which system,
  and who notices if it isn't?
  - Listen for: [Renewal not created at close](../failure-modes/renewal-not-created-at-close.md), [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md)
- **SYS-Q03** What moves a deal to closed won: a person, a signature or a payment? Can one signing
  trigger it twice?
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **SYS-Q04** Walk me through the last change to an automation or rule. Where was it built, how was
  it tested, who signed it off and where is it documented?
  - Listen for: [Automation changes made without testing](../failure-modes/untested-automation-changes.md)
- **SYS-Q05** How do you find out an automation has failed or stopped running? Who gets the error,
  and how many automations are switched on but idle?
  - Listen for: [Automation changes made without testing](../failure-modes/untested-automation-changes.md)
- **SYS-Q06** How many automations fire on the opportunity object, in which tools, and in what order?
  - Listen for: [Automation changes made without testing](../failure-modes/untested-automation-changes.md), [Routing rules nobody can explain](../failure-modes/opaque-routing-rules.md)
- **SYS-Q07** Which requirements block a stage move, which only warn, and which do you check in
  reports? Who decided, and did reps help design the blocks?
  - Listen for: [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md)
- **SYS-Q08** Which deal fields are filled from call recordings or transcripts? Who checks them
  before they count, and how often are they changed?
  - Listen for: [AI follows instructions hidden in customer text](../failure-modes/ai-follows-instructions-in-customer-text.md)
- **SYS-Q09** Who owns CRM data quality, how much of their time is it, and which exception reports
  do they review each week?
  - Listen for: [Stale pipeline left open](../failure-modes/stale-pipeline.md), [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md)
- **SYS-Q10** How does usage get from the product into the CRM and billing, and how fresh is it?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [API product](../segments/api-product.md), [Data product](../segments/data-product.md), [Product-led](../segments/plg.md)
- **SYS-Q11** If you're public or preparing for an audit: what record exists for each change to a
  production automation, and how are emergency changes reviewed?
  - Listen for: [Automation changes made without testing](../failure-modes/untested-automation-changes.md)
- **SYS-Q12** Which AI agents act on your leads, customers or CRM records? For each, who owns it,
  what may it change, when does it hand off to a person, and what are its resolution, handoff and
  "I don't know" rates?
  - Listen for: [Automation changes made without testing](../failure-modes/untested-automation-changes.md), [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md), [AI follows instructions hidden in customer text](../failure-modes/ai-follows-instructions-in-customer-text.md)
- **SYS-Q13** How many RevOps people support how many AEs, who do they report to, and do they control
  the tools they run? (Ratios and reporting lines: [RevOps team design](revops-team-design.md).)
  - Listen for: [Automation changes made without testing](../failure-modes/untested-automation-changes.md)

## Evidence gaps

- **Systems of record:** no source says which system should own which object or how to design
  integrations; that split is labelled reasoning. Evidence on warehouse-centric stacks is vendor
  material and one acquisition.
- **Canary tests:** operator experience only. Most other guidance is vendor documentation, not outcomes.
- **Hard blocks vs warnings:** the only outcome evidence is the health-records analogy.
- **Transcript-filled fields:** accuracy figures come only from banking service calls.
- **Automation failure rates:** no benchmark for failure or idle rates.
- **Release rhythm and audit controls:** GitLab, Clay (vendor) and one job posting only; no survey of
  mid-market practice.
- **AI agents:** results are company-reported or survey correlations. No failure-mode page yet for an
  agent acting on bad data or without a handoff rule, for model-filled fields saved without review
  (SYS-Q08), or for a stale usage feed (SYS-Q10).

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^sfarch]: Salesforce Architects, "Record-triggered automation decision guide", undated.
[^sfflows]: Salesforce Trailhead, "Implement flows like a pro", undated.
[^sffault]: Salesforce Trailhead, "Handle flow errors with fault paths", undated.
[^hsorg]: HubSpot Knowledge Base, "Organise your workflows", 2026-09-09.
[^gitlabsys]: GitLab Handbook, "Sales systems change management", 2026-11-04.
[^gitlabmops]: GitLab Handbook, "Marketing operations" (automation change management), 2026-11-04.
[^nintex]: Nintex, "DocuSign Connect for Salesforce", product documentation, undated.
[^natwest]: Gupta et al., "AUTOSUMM", automatic call summaries at NatWest, ACL 2025 industry track, 2025-07.
[^powers]: Powers et al., "Hard-stop alerts in electronic health records", JAMIA, 2018.
[^sfvalprac]: Salesforce Trailhead, "Validation rule best practices", undated.
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^posthog]: PostHog Handbook, "How sales uses the CRM", undated.
[^rcoopstate]: RevOps Co-op, "The 2025 state of RevOps survey", 2025.
[^sos]: Salesforce, "State of Sales", 7th edition, 2026. Vendor survey.
[^sfben]: Salesforce Ben, "Launch renewal opportunities with Salesforce Flow", 2023-02-13.
[^rvren]: RevOps Impact, "How to manage renewals in Salesforce", 2023-04-03.
[^hsobj]: HubSpot Knowledge Base, "Understand objects", undated.
[^hsrules]: HubSpot, "Set up pipeline rules and conditional stage properties", 2026-09-09.
[^coffee]: Coffee, "How to implement MEDDIC inside Salesforce", 2026-04-30.
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated.
[^sfassign]: Salesforce Help, "Set up assignment rules", undated.
[^gitlabgtm]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^sfagent1]: Salesforce, "From pilot to playbook" (first year using Agentforce), 2025-09-18. Company-reported.
[^sfagentsup]: Salesforce, "Agentforce customer support lessons learned", 2025-04-22. Company-reported.
[^hubq3]: HubSpot, Q3 2025 earnings call transcript, 2025-11-05. Company-reported product figures.
[^iconiqgtm]: ICONIQ, "Building the modern GTM org", 2026. Survey of 150+ GTM leaders.
[^validity25]: Validity, "State of CRM data management in 2025", 2025-07-10. Vendor survey.
[^hightouch]: Hightouch, "Dear CRM", 2022-09-19. Vendor.
[^fivetran]: Fivetran, "Fivetran signs agreement to acquire Census", 2025-05-01.
[^bvpai]: Bessemer Venture Partners, "The state of AI 2025", 2025-08-13.
[^ldv]: Salesforce Trailhead, "Design your data model" (large data volumes), undated.
[^glrhythm]: GitLab Handbook, "Commercial sales manager operating rhythm", undated.
[^gamma]: SaaStr, Gamma's CEO on reaching $100M ARR without a sales team, undated.
[^redman]: Redman, "Seizing opportunity in data quality", MIT Sloan Management Review, 2017-11-27.
[^rwiz]: Revenue Wizards, "RevOps in 2025", 2025-02-03. Self-selected survey of 180 RevOps professionals.
[^clayfn]: Clay, "How we built our GTM engineering function", 2026-04-25. Vendor, about itself.
[^anthgtm]: Anthropic careers, GTM systems job postings, read 2026-12-11. Postings expire.
[^oaigtm]: OpenAI careers, GTM operations job postings, read 2026-12-11. Postings expire.

[^nist-ai-rmf-1]: NIST AI 100-1, AI Risk Management Framework 1.0.
