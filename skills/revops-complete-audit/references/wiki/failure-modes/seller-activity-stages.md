---
type: Failure Mode
title: "Stages describe seller activity, not buyer progress"
description: "Opportunity stages are named after things the seller does (demo, proposal sent) and have no exit criteria, so a stage says little about whether the buyer will buy."
status: stable
tags: [pipeline, sales]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: hsdeal, resource: /sources/hubspot-deal-pipelines.md }
  - { id: kdemo, resource: /sources/kellblog-demo-not-a-stage.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: pointnine, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: firstround, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: signalled_by, to: /metrics/opportunity-stage-conversion.md }
  - { rel: fix_verified_by, to: /metrics/opportunity-stage-conversion.md }
  - { rel: causes, to: /failure-modes/unenforced-stage-requirements.md }
  - { rel: causes, to: /failure-modes/fixed-coverage-rule.md }
---

# Stages describe seller activity, not buyer progress

## What happens

Stages track the seller's calendar. A deal reaches "proposal" because a proposal was sent, not because the buyer agreed a need, a budget or a decision process. Probabilities and forecast categories hang off stages, so the forecast inherits the error.[^kdemo] Default CRM stages mix seller events, such as "presentation scheduled", with buyer states.[^hsdeal]

## Signal

- Stage names are seller actions, such as "demo given".[^kdemo]
- No written exit criteria, or criteria that each seller applies differently.[^firstround]
- Exceptions to the stage rules are common.[^pointnine]
- Stage conversion doesn't predict wins, and stage-weighted forecasts miss: in one example the stage-weighted value was 20% low.[^ktri]

## How to check

Ask PIP-Q01 and PIP-Q02. Pick ten open deals and ask what the buyer has done to be in each stage; the test is whether the stage could be confirmed by asking the buyer.[^kdemo]

## Fix

- Redefine each stage by what the buyer has done or confirmed.[^kdemo]
- Write entry and exit criteria for each stage, applied the same way by every seller, and map the qualification method's elements to stages, as GitLab's published stages do.[^firstround][^gitlab]
- Set stage probabilities from your own conversion history, not defaults.[^ktri]
- Measure conversion at each stage, and overhaul the stages if exceptions become common.[^pointnine]
- Owner: RevOps with sales leadership.
- Common snag: reps resist losing "progress" when deals move back.[^unsourced]

## How to verify the fix

Stage conversion by cohort starts to predict wins, the stage-weighted forecast moves closer to the result, and fewer deals skip stages; skipped-stage deals were 46% less likely to close in one vendor's data.[^ktri][^ebsta24]

## What good looks like

- Each stage can be checked by asking the buyer, and two reps given the same deal put it in the same stage.[^kdemo][^firstround]
- Stage probabilities come from the company's own history.[^ktri]

## Varies by segment

Matters most for long, multi-person sales, which can justify seven or more buyer-verified stages, as GitLab's does.[^gitlab] A basic early-stage funnel has five stages, one of them optional.[^firstround]

[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^hsdeal]: HubSpot Knowledge Base, "Set up and customize your deal pipelines and deal stages", updated 2026-10-22.
[^kdemo]: Kellogg, "Sorry, but demo is not a sales cycle stage", Kellblog, 2021-12-15.
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^pointnine]: Point Nine, "Sales forecasts and pipeline reviews", 2020-12.
[^firstround]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
