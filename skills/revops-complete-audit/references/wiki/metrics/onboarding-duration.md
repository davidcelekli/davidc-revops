---
type: Metric
title: "Onboarding duration"
description: "Days from the start of onboarding (the later of contract start and provisioning complete) to the onboarding exit, reported by product type and tier."
status: stable
tags: [onboarding]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.onboarding_duration
x-revops-synonyms: ["time to onboard"]
x-revops-hint: "Start at the later of contract start and provisioning complete, stop when exit criteria are met; median and 90th percentile days for onboardings completed in the period, by product and tier; report overdue open ones too."
x-revops-spec: { kind: duration, unit: days, aggregation: percentile, stats: [median, p90], clock: calendar, window: period, cohort: completed_in_period, grain: account, excludes: [expansions, open_items], splits: [product, tier], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: gltechwin, resource: /sources/gitlab-technical-win.md }
  - { id: biopenai, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: openaifde, resource: /sources/openai-what-fde-means-2026.md }
  - { id: tnwfde, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: rocketlane, resource: /sources/rocketlane-2025.md }
  - { id: onramp, resource: /sources/onramp-2026.md }
x-revops-relations:
  - { rel: measures, to: /areas/onboarding-implementation.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "the onboarding lead owns the targets; CS ops reports them" }
---

# Onboarding duration

## Definition

How long onboarding takes: from the start of onboarding to the point where the customer leaves the
onboarding programme and moves to ongoing customer success, as with the dedicated onboarding team in the operator's experience.[^operator]

## Formula

This is the wiki's working definition:[^unsourced]

- For each onboarding completed in the period: onboarding-exit timestamp minus the start of onboarding.
- Start: the later of the contract start date and the provisioning-complete date, so waiting for
  access is counted by [Time to provision](time-to-provision.md) instead.
- Exit: the date the exit criteria are met (first value reached, success plan agreed, ongoing owner
  accepted), not a calendar date or the last set-up task.
- Report the median and the 90th percentile in days, by product type and tier, the split the
  operator saw matter most.[^operator]
- Also report open onboardings older than their target, since unfinished onboardings don't appear
  in the completed figures.
- Excluded: expansions onboarding a new product for an existing customer; report those separately.

## When and how it is measured

Monthly, from onboarding start and exit dates on the account or onboarding project record. In the
operator's experience mid-market and enterprise ran separate routes with different durations, so
read it by tier.[^operator]

## Benchmarks

No survey median of onboarding duration was found; one vendor survey gives no duration data at all.[^rocketlane]

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One large software company | Engage the customer within 14 days; complete onboarding within 45 days (own targets) | Undated handbook | GitLab[^glonb] | company |
| Simple workflow product, mid-market | About one week | Operator interviews, 2026 | Operator[^operator] | operator |
| API product the customer must integrate and test | Longer than a workflow product | Operator interviews, 2026 | Operator[^operator] | operator |
| Morgan Stanley's AI deployment with OpenAI | 6–8 weeks of technical set-up plus about 4 months of pilots | 2025 press interview | Business Insider[^biopenai] | practitioner |
| One chip maker's deployment with OpenAI | About 15 forward-deployed engineers, 10+ use cases, production in 3–6 months | 2026, company account | OpenAI[^openaifde] | company |
| OpenAI deployments generally | Custom work fell from about 90% to about 50% of each project with its coding tools | 2026 interview | TNW[^tnwfde] | practitioner |
| Onboarding teams | Share running more than 15 onboardings at once rose from 18% to 31% | 2022 to 2023, vendor survey | Rocketlane[^rocketlane] | vendor |
| Onboarding teams | 69% have a dedicated onboarding function; 57% report to the CRO or RevOps | 2026, vendor survey of 161 onboarding and CS leaders | OnRamp[^onramp] | vendor |
| Simpler products | Onboarding completion above 80% stated as best in class (asserted, not measured) | 2026 | OnRamp[^onramp] | vendor |

## What good looks like

- Onboarding has a written target duration per product type and tier.[^operator]
- For integration products, a technical win before close (technical stakeholders, security included, agree the solution is feasible) should shorten onboarding.[^gltechwin]
- Concurrent onboardings per person are tracked, since that load rose in one survey.[^rocketlane]

## Pitfalls

- An average across product types hides that integration products are slower; split by product.[^operator]
- A fast duration with no first-value check rewards ending onboarding early; read it with [Time to value](time-to-value.md).[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glonb]: GitLab Handbook, "CSM onboarding", undated.
[^gltechwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^biopenai]: Business Insider, interview with an OpenAI executive on its forward-deployed team, 2025-11-28.
[^openaifde]: OpenAI, "What FDE means at OpenAI", 2026-10-22.
[^tnwfde]: TNW, "OpenAI's Colin Jarvis says enterprise AI is stuck on deployment, not models", 2026-09-23.
[^rocketlane]: Rocketlane, "Top 5 trends from the 2025 State of Customer Onboarding report", 2026-11-24 (vendor).
[^onramp]: OnRamp, "The state of onboarding 2026", undated (vendor survey of 161 onboarding and CS leaders).
