---
type: Failure Mode
title: "SDR handoff without agreed criteria"
description: "SDRs hand meetings to account executives with no written definition of a qualified meeting and no acceptance step, so many are rejected or quietly dropped."
status: stable
tags: [sdr, handoff]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: vis, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: gitsdr, resource: /sources/gitlab-sales-development-handbook.md }
  - { id: bridge, resource: /sources/bridge-group-sdr-2025.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: kellblog, resource: /sources/kellblog-demo-not-a-stage.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/sdr-bdr.md }
  - { rel: signalled_by, to: /metrics/sdr-meeting-conversion-rate.md }
  - { rel: fix_verified_by, to: /metrics/pipeline-per-sdr.md }
  - { rel: causes, to: /failure-modes/stale-pipeline.md, note: "unqualified meetings become opportunities nobody works" }
---

# SDR handoff without agreed criteria

## What happens

SDRs book meetings and AEs decide case by case whether to work them, with no recorded reason. When SDR quota counts meetings held, one common survey model,[^bridge] SDRs optimise for the meeting and AEs for the deal.[^unsourced] Accepted opportunities then sit unworked or close as unqualified weeks later. Stages that record a seller activity ("meeting held") rather than buyer progress make this worse.[^kellblog]

## Signal

- The share of SDR meetings that become opportunities is low or unknown ([SDR meeting conversion rate](../metrics/sdr-meeting-conversion-rate.md)).
- Handoffs have no acceptance date or rejection reason.[^gitsdr]

## How to check

Ask SDR-Q02 and SDR-Q03. Take last quarter's SDR meetings and count how many the AE accepted, how fast, and with what recorded reason.

## Fix

Write a definition of a qualified meeting with SDR and AE leaders, and put it in the CRM as required fields.[^vis] Add an acceptance step with a deadline; one public company gives AEs 8 working hours after the qualifying meeting, and judges accepted opportunities through pipeline progression.[^gitsdr] Credit SDRs on meetings the AE converts, not only meetings held; surveys show quota is counted either way.[^bridge] Write stages as buyer progress with exit criteria.[^kellblog] Where the BDR creates the opportunity, make the AE's acceptance the point it becomes a sales qualified opportunity.[^operator]

Owner: the SDR and sales leaders, with RevOps building the fields and reports. Common snag: AEs accept everything to avoid friction, so watch early closed-lost reasons.[^unsourced]

## How to verify the fix

SDR meeting conversion is reported weekly with rejection reasons, and [Pipeline per SDR](../metrics/pipeline-per-sdr.md) holds or rises on accepted pipeline only.[^gitsdr][^bridge]

## What good looks like

- A written definition of a qualified meeting, agreed by SDR and AE leaders. In one agency's client data, documented BDR-to-AE criteria went with MQL-to-SQL conversion of 18.7% against 11.2% (vendor data, correlation).[^vis]
- Every handoff is accepted or rejected within a deadline, with a reason.[^gitsdr]
- SDR quota counts converted meetings or accepted pipeline.[^bridge]
- Decision-makers are engaged in the first two stages; that went with 55% higher win rates in one vendor's data.[^ebsta]
- **By company type:** product-led teams hand over accounts past product and billing thresholds rather than meetings.[^posthog]

## Varies by segment

Matters most for inside-sales and mid-market pods with dedicated SDRs. Where the BDR creates the opportunity and the AE accepts it at handoff, as in the maintainer's experience, acceptance is the control point.[^operator] Below about $25K average deal size roles tend to consolidate, so this handoff is less common.[^bridgeae]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^vis]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (vendor client data).
[^gitsdr]: GitLab Handbook, "Sales development", modified 2026-12-01.
[^bridge]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06 (survey of 351 companies).
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor).
[^kellblog]: Kellogg, "Demo is not a sales cycle stage", Kellblog, 2021-12-15.
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22 (survey).
