---
type: Failure Mode
title: "Forecast call on stale data"
description: "The weekly forecast call runs before the pipeline is updated and cleaned, so the number rests on old close dates, stages and amounts."
status: stable
tags: [operations, forecasting, pipeline]
x-revops-severity: high
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: ff, resource: /sources/flowfuse-forecast-review.md }
  - { id: frgtm, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: pn, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: balderton, resource: /sources/balderton-founders-guide-2023.md }
  - { id: hsfc, resource: /sources/hubspot-forecast-tool.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: rcoop, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: validity, resource: /sources/validity-crm-data-2024.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/operating-cadences.md }
  - { rel: occurs_in, to: /connective/revenue-forecasting.md }
  - { rel: signalled_by, to: /metrics/crm-update-cutoff-compliance.md }
  - { rel: signalled_by, to: /metrics/close-date-push-rate.md }
  - { rel: fix_verified_by, to: /metrics/crm-update-cutoff-compliance.md }
  - { rel: fix_verified_by, to: /metrics/forecast-accuracy.md }
  - { rel: causes, to: /failure-modes/forecast-bias.md, note: "stale deals let optimistic calls go unchallenged" }
---

# Forecast call on stale data

## What happens

The forecast call is held before reps have updated their deals, or with no update deadline at all.
Past close dates, old stages and old amounts flow into the number. Reps then correct deals during the
call, so the number changes while it is being discussed and can't be traced back to the
records.[^operator] One vendor found 31% of opportunities in its customer data past their close
date, which shows how much stale data a call can inherit.[^ebsta24]

## Signal

- No written CRM update cutoff, or one that is often ignored.[^operator]
- Reps updating deals during or after the call.[^operator]
- Clean-up happens inside the forecast call; in the operator's view, mixing the two makes both
  worse.[^operator]
- Users flagged in the CRM as not having updated their forecast (HubSpot's default flag is 8
  days).[^hsfc]

## How to check

- Ask CAD-Q02 and CAD-Q03 on [Operating cadences](../connective/operating-cadences.md).
- Compare forecast-field history with the call time over a few weeks: how many forecast deals
  changed after the cutoff, or during the call?[^unsourced]
- At the call time, count forecast deals that break the operator's exception rules: past close
  date, missing next step, no activity in the stale window.[^operator]

For a disputed forecast, confirm what the submitted call was meant to predict, its reporting scope and its target horizon. Reconstruct the published cutoff and bridge later changes separately before the current forecast is approved. In hardware or milestone-based models, verify booking eligibility independently from delivery, acceptance and revenue timing. A booking or CRM category alone does not establish the recognition period.[^unsourced]

## Fix

- Set a fixed weekly cutoff before the forecast call; updates after it don't count that
  week.[^operator] First Round suggests sellers spend 30 minutes a week updating stages and close
  dates and submit commit and best case before the forecast meeting;[^frgtm] FlowFuse asks reps to
  update the CRM forecast before its weekly review.[^ff]
- Run a hygiene review between the cutoff and the call, from exception reports prepared by RevOps,
  and close each exception with a CRM change.[^operator]
- Take a snapshot at the cutoff and run the call from it, so each number traces to records and
  accuracy can be measured later.[^operator][^ktri]
- Keep the scrub, forecast call and deal reviews separate as the team grows;[^balderton] Point Nine
  instead runs one weekly review covering hygiene and the forecast.[^pn] How often to scrub is
  disputed; see [Operating cadences](../connective/operating-cadences.md#weekly-pipeline-hygiene-review).
- Owner: RevOps sets the cutoff and reports; sales managers enforce it.[^operator]
- Common snag: updates that only touch the record (a new close date with no reason) to pass the
  check. Pair the cutoff with a push counter and a required reason.[^operator][^rcoop]

## How to verify the fix

[CRM update cutoff compliance](../metrics/crm-update-cutoff-compliance.md) rises and stays high,
forecast deals with past close dates at the call fall towards zero, and
[forecast accuracy](../metrics/forecast-accuracy.md) measured from the locked snapshot improves over
the following quarters (the expected effect; not measured by any source).[^unsourced]

## What good looks like

- A written cutoff exists, and most in-scope deals are current at that time each week.[^operator]
- The forecast call starts after the hygiene review and uses a snapshot taken at the cutoff.[^operator]
- No deal is edited during the call; changes are recorded as actions for after it.[^operator]
- Each week's call can be traced to the snapshot it was made from.[^ktri][^operator]
- **By company type:** short-cycle teams can enforce the cutoff mostly by automation, such as auto-close rules and push counters.[^rcoop] Where CRM data is widely distrusted (in one vendor survey, 24% of admins said less than half their data was accurate and complete), the cutoff matters more.[^validity]

## Varies by segment

Worse in mid-market and enterprise teams with several layers of roll-up, where an old record can pass
through three calls unchanged (inference).[^unsourced] Less relevant to self-serve and consumption
revenue, which is forecast from product and billing data rather than from deals (inference).[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^ff]: FlowFuse Handbook, "Forecast review", undated, read 2026-12-11.
[^frgtm]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^pn]: DeHart, "Sales forecasts and pipeline reviews", Point Nine, 2020-12.
[^balderton]: Kellogg and Lavner, "Founder's guide to B2B sales", Balderton Capital, 2023.
[^hsfc]: HubSpot Knowledge Base, "Set up the forecast tool", updated 2026-09-09.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 2024-02.
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^rcoop]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^validity]: Validity, "The state of CRM data management in 2024", 2024-05.
