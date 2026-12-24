---
type: Failure Mode
title: "Stale pipeline left open"
description: "Opportunities with past or repeatedly pushed close dates, or no activity, stay open, inflating pipeline and coverage."
status: stable
tags: [pipeline, sales]
x-revops-severity: high
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gongpush, resource: /sources/gong-close-date-pushes.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: trailheadval, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: sloft, resource: /sources/salesloft-pipeline-coverage.md }
  - { id: rcoop, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: khair, resource: /sources/kellblog-rolling-hairball.md }
  - { id: kthisnext, resource: /sources/kellblog-this-next-all-quarter-2021.md }
  - { id: ktri17, resource: /sources/kellblog-conversion-triangulation-2017.md }
  - { id: pointnine, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: firstround, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: weflow, resource: /sources/weflow-pipeline-health.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: xlsec, resource: /sources/sec-spruce-power-xl-fleet-order-2023.md }
x-revops-relations:
  - { rel: signalled_by, to: /metrics/days-since-buyer-evidence.md, note: "the buyer has gone quiet while the deal stays open" }
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: signalled_by, to: /metrics/close-date-push-rate.md }
  - { rel: fix_verified_by, to: /metrics/close-date-push-rate.md }
  - { rel: signalled_by, to: /metrics/commit-slip-rate.md }
  - { rel: causes, to: /failure-modes/fixed-coverage-rule.md }
---

# Stale pipeline left open

## What happens

Reps keep dead deals open, because closing them lowers their pipeline. Close dates slide from quarter to quarter, and coverage looks healthy while the real pipeline is thin.[^unsourced] Kellogg calls the large deals that slip every quarter a "rolling hairball", and notes that rolling four-quarter views let them hide.[^khair][^kthisnext] Win rates fall once close dates move by 30 days or more.[^gongpush] In one vendor's data, 31% of open opportunities were past their close date.[^ebsta24]

At [XL Fleet](../cases/public-xl-fleet-stale-pipeline.md), the SEC found over 90% of a pipeline of over $220 million cited to investors from September 2020 was speculative, including stale opportunities that had not been updated and entries created by salespeople terminated in the first half of 2020.[^xlsec] The CRM it came from was used to organise and motivate the sales team, not to project revenue.[^xlsec]

## Signal

- Open deals with past close dates, or pushed several times.[^ebsta24]
- Deals older than twice the usual sales cycle.[^sloft]
- No next step or recent activity.[^pointnine]
- More all-quarters opportunities per rep than one person can work, about 15–20 in one practitioner's view.[^kthisnext]
- Open opportunities created by salespeople who have since left, as at XL Fleet.[^xlsec]

## How to check

Ask PIP-Q04 and PIP-Q14. Measure close-date push rate and the share of deals older than twice the cycle.[^sloft]

## Fix

- **Block past close dates** on new or changed records.[^sfval][^trailheadval]
- **Count pushes.** A scheduled flow can move overdue dates out 30 days and add one to a counter.[^rcoop] Reconfirm a twice-pushed date with the champion and lower its category; no deal is pushed a third time without a manager review.[^revspire] One operator also required a reason and next step with every push and kept deals pushed more than twice out of commit.[^operator]
- **Close stalled deals as lost,** including deals with no next step, and open a new opportunity if the buyer returns.[^gitlab][^pointnine]
- **Auto-close early-stage deals with no activity;** for later stages, warn first and give managers an override.[^rcoop] No source gives the number of days. One operator used 90 days with no activity on a 40–60 day cycle, which worked as a quarterly clean-up.[^operator]
- **Flag by time in stage,** for example 1.5 times the stage average with no recent activity, or past the 75th percentile for won deals.[^weflow][^revspire]
- **Check large slipping deals with the customer:** two quarters of slip is a suspect, three confirms it.[^khair]
- **Scrub on a rhythm.** Practitioners disagree: one suggests 30 minutes a week of updates, another formal scrubs before weeks 3, 6 and 9, warning that continuous scrubbing drifts into none.[^firstround][^ktri17]
- Owner: RevOps and sales managers.
- Common snag: blocking past dates produces made-up future dates, so watch push counts too.[^rcoop]

## How to verify the fix

Close-date push rate and the past-due share fall. Coverage drops at first, then predicts results better.[^unsourced]

## What good looks like

- No open opportunity has a close date in the past, and every deal has a dated next step.[^sfval][^pointnine]
- Each deal carries a push count, and twice-pushed deals sit in a lower category until the buyer confirms the date.[^revspire]
- After the first month of the quarter, every current-quarter deal is best case or commit, or moves out, as at GitLab.[^gitcmr]
- Every open deal is updated at least weekly; weekly-updated deals were 17% more likely to close in one vendor's data.[^ebsta24]

## Varies by segment

Worse in long enterprise cycles, where age thresholds scale with the cycle and large deals can sit open for quarters.[^khair] Usage-priced expansion is forecast from usage, not kept as open opportunities.[^revengine]

[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^gongpush]: Gong Labs, "Your CRM close date isn't giving you the full picture", 2021-06-24 (vendor).
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^trailheadval]: Salesforce Trailhead, "Implement best practices" (validation rules), undated.
[^sloft]: Salesloft, "Pipeline coverage ratio", 2026-06-19 (vendor).
[^rcoop]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^revspire]: Revspire, "Pipeline hygiene: rules, weekly checklist and metrics", updated 2026-10-27.
[^khair]: Kellogg, "Detecting and eliminating the rolling hairball", Kellblog, 2017-07-20.
[^kthisnext]: Kellogg, "Using this/next/all-quarter analysis to understand your pipeline", Kellblog, 2021-04-30.
[^ktri17]: Kellogg, "Using pipeline conversion rates as triangulation forecasts", Kellblog, 2017-11-14.
[^pointnine]: Point Nine, "Sales forecasts and pipeline reviews", 2020-12.
[^firstround]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^weflow]: Stelzer, "How to measure sales pipeline health", Weflow, 2026-10-26.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^gitcmr]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas summarised, no text reused).
[^xlsec]: US Securities and Exchange Commission, order in the matter of Spruce Power Holding Corporation (formerly XL Fleet), Release No. 33-11247, 2023-09-28.
