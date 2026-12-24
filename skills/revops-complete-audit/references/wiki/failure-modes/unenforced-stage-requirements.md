---
type: Failure Mode
title: "Stage requirements that aren't enforced"
description: "Required information for each stage is written down or shown on screen but not enforced, so opportunities advance with blank or placeholder fields."
status: stable
tags: [pipeline, sales]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: hsdeal, resource: /sources/hubspot-deal-pipelines.md }
  - { id: hsrules, resource: /sources/hubspot-pipeline-rules.md }
  - { id: sfpath, resource: /sources/salesforce-path.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: trailheadval, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: coffee, resource: /sources/coffee-meddic-in-salesforce.md }
  - { id: ktogo, resource: /sources/kellblog-to-go-coverage-2021.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: signalled_by, to: /metrics/stage-exit-criteria-met.md, note: "deals in a stage their evidence has not earned" }
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: signalled_by, to: /metrics/stage-field-completeness.md }
  - { rel: fix_verified_by, to: /metrics/stage-field-completeness.md }
  - { rel: causes, to: /failure-modes/unreliable-loss-reasons.md }
---

# Stage requirements that aren't enforced

## What happens

The stage guide lists what must be known, but the CRM lets deals move without it. In Salesforce, Path shows key fields without requiring them.[^sfpath] Reports by competitor, product, amount or close plan are then built on gaps, and placeholder values creep in.[^ktogo] In one vendor's data, 29% of opportunities skipped a stage, and those were 46% less likely to close.[^ebsta24]

## Signal

- Low stage field completeness.[^sfval]
- Late-stage deals with no amount, products, decision-maker or close plan.[^gitlab]
- Deals skipping stages or moving backwards unrecorded.[^hsrules][^ebsta24]

## How to check

Ask PIP-Q03. Measure stage field completeness for each stage, and sample filled values for placeholders.[^ktogo]

## Fix

- Enforce the few fields that prove each stage's exit criteria: stage-required properties or pipeline rules in HubSpot, validation rules in Salesforce.[^hsdeal][^hsrules][^sfval]
- Examples from public documentation: products before passing an early stage, no close dates in the past (on new or changed records only), a reason and competitor on loss, and written detail on large losses.[^sfval][^trailheadval][^gitlab]
- One operator's company enforced, by validation rule, a value case with linked executive backer and advocate, technical sign-off before the trial ended, and a quote matching the contract before the commercial offer closed.[^operator]
- Write one rule per scenario with its own error code, and give integration users a bypass.[^trailheadval][^coffee]
- Owner: RevOps, with the CRM administrator.
- Common snag: too many hard rules produce placeholders, and each required field costs selling time; sellers spend only about 40% of their time selling in one vendor survey.[^sfsos] Start with a few fields per stage.[^unsourced]

## How to verify the fix

Completeness near 100% for new stage moves, with few placeholder values and no unrecorded stage skips.[^sfval][^hsrules]

## What good looks like

- Each stage has a short list of required fields that the CRM enforces.[^hsdeal][^sfval]
- A loss can't be saved without a reason and, on competitive losses, a competitor.[^gitlab]
- Completeness and the quality of values are reviewed together.[^ktogo]

## Varies by segment

The rule is the same everywhere; the field list differs. Enterprise deals add paper process, legal, security and close-plan fields and approval for large deals.[^gitlab][^sfval] Short transactional sales can run one hard gate, such as economic buyer and pain before proposal, with soft warnings elsewhere.[^coffee]

[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^hsdeal]: HubSpot Knowledge Base, "Set up and customize your deal pipelines and deal stages", updated 2026-10-22.
[^hsrules]: HubSpot Knowledge Base, "Set up pipeline rules", updated 2026-09-09.
[^sfpath]: Salesforce Help, "Guide users with Path", undated.
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^trailheadval]: Salesforce Trailhead, "Implement best practices" (validation rules), undated.
[^coffee]: Camplejohn, "How to implement MEDDIC framework inside Salesforce CRM", Coffee, 2026-04-30.
[^ktogo]: Kellogg, "Using to-go coverage to understand pipeline", Kellblog, 2021-04-30.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^sfsos]: Salesforce, "State of Sales", 7th edition, 2026 (vendor survey).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
