---
type: Failure Mode
title: "Stale scoring model"
description: "Lead and account scores were set once and never tested against wins, and engagement never decays."
status: stable
tags: [lead-lifecycle]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: vis, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: pedowitz, resource: /sources/pedowitz-sla-guide.md }
  - { id: pocus, resource: /sources/pocus-pql-guide-2021.md }
  - { id: plpql, resource: /sources/productled-pql.md }
  - { id: gu2026, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/mql-acceptance-rate.md }
  - { rel: fix_verified_by, to: /metrics/lead-stage-conversion-rate.md }
---

# Stale scoring model

## What happens

MQLs reflect old activity and old assumptions about fit. Sales stops trusting them and works its own
lists instead (inference; no study measures this directly).[^unsourced]

## Signal

- A falling [MQL acceptance rate](../metrics/mql-acceptance-rate.md), with rejection reasons such as
  "not a fit" or "no interest" rising. This needs sales to give a reason for each rejection, which SLA
  templates require.[^pedowitz]
- MQLs whose last activity is months old.
- Score bands that don't line up with win rates.

## How to check

Ask when the model was last tested (LLC-Q03). Compare score bands with win rates for the last few
quarters, and check whether engagement points decay.

## Fix

Add decay to engagement scores. Recalibrate the threshold against closed-won deals every quarter.
Keep fit and engagement as separate scores, and use third-party intent as a tiebreaker. Owner:
RevOps, with marketing. Common snag: building a predictive model before there are enough won deals to
train it.[^operator]

Product-led companies score fit, value reached in the product and intent, not content engagement.[^plpql]
Thresholds such as the share of an account's users who qualify need testing, and there is no evidence
that merging product and marketing scores into one helps (vendor guide).[^pocus]

## How to verify the fix

The MQL acceptance rate and [MQL-to-SQL conversion](../metrics/lead-stage-conversion-rate.md) rise
after recalibration, and higher score bands win more often than lower ones. In one agency's client
data, companies with formal ICP scoring converted MQLs to SQLs at 21.4%, against 9.8% without it
(vendor data; a correlation, not proof that scoring caused it).[^vis]

## What good looks like

- Fit and engagement are separate scores, and engagement points decay over time.[^operator]
- The MQL threshold is retested against closed-won deals every quarter, and the date of the last test
  is recorded.[^operator]
- In recent quarters, higher score bands win more often than lower ones.
- The signals scored are ones the team acts on; in one 2026 survey, content engagement (52%), website
  visits (42%) and product usage (40%) were the most used.[^gu2026]
- **By company type:** early-stage companies use simple fit tiers and build a predictive model only
  once there are enough won deals to train it. Product-led companies score product usage rather than
  content engagement.[^operator]

## Varies by segment

See the "By company type" line above.[^operator]

[^operator]: Operator interview, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^vis]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (vendor).
[^pedowitz]: Pedowitz Group, "What SLAs should exist between sales and marketing", undated (vendor template).
[^pocus]: Pocus, "Definitive PQL guide, part 3", 2021-11-04 (vendor).
[^plpql]: ProductLed, "How to define PQLs", 2021-09-02 (vendor).
[^gu2026]: Growth Unhinged, "2026 State of B2B GTM report", 2026-10-14 (survey of 300 GTM leaders).
