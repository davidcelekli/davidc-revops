---
type: Failure Mode
title: "Fixed coverage rule"
description: "Pipeline coverage is set at a fixed multiple, such as 3 times, whatever the company's own conversion, cycle length or segment."
status: stable
tags: [pipeline, sales]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: kcov, resource: /sources/kellblog-coverage-not-inverse-win-rate.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: sloft, resource: /sources/salesloft-pipeline-coverage.md }
  - { id: k3x, resource: /sources/kellblog-coverage-over-3x.md }
  - { id: k30, resource: /sources/kellblog-coverage-short-cycles.md }
  - { id: ktogo, resource: /sources/kellblog-to-go-coverage-2021.md }
  - { id: ktri17, resource: /sources/kellblog-conversion-triangulation-2017.md }
  - { id: kenough, resource: /sources/kellblog-enough-pipeline.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: xlsec, resource: /sources/sec-spruce-power-xl-fleet-order-2023.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: signalled_by, to: /metrics/pipeline-coverage.md }
  - { rel: fix_verified_by, to: /metrics/pipeline-coverage.md }
---

# Fixed coverage rule

## What happens

Leaders ask for 3 times coverage because it is the common rule, which has no independent evidence behind it.[^kcov][^sloft] A team that converts 20% of its pipeline needs far more, and one that converts 40% needs less, so plans end up short or padded.[^kcov] Kellogg lists "forcing 3x as a target" among the common pipeline mistakes, and warns that 3x to-go coverage is likely too high late in the quarter.[^ktogo] Raising the multiple also hides the real problem: in one vendor's data, pipeline generation rose 23% while revenue fell.[^ebsta24]

At [XL Fleet](../cases/public-xl-fleet-stale-pipeline.md), officers directed salespeople to build pipeline of three to five times a given annual revenue target, as a sales tool.[^xlsec] Investors were told projections applied a historical conversion rate of one-third to the pipeline; the SEC found the company did not use any historical conversion rate.[^xlsec]

## Signal

- One coverage target for every team, segment and opportunity type.[^k3x]
- Coverage "met" while targets are missed.[^ebsta24]
- Nobody can say where the target came from.[^kcov]
- A conversion rate is quoted for the pipeline that nobody can trace to the company's own closed periods, as at XL Fleet.[^xlsec]

## How to check

Ask PIP-Q05. Compute historical conversion from a fixed point in the period and compare its inverse with the target.[^kcov][^ktri17]

## Fix

- Set coverage from history: 1 ÷ the share of pipeline open at a fixed point (for example week 3) that closed won in past periods. One company's 34% conversion implied about 2.9x, and it hit plan on about 2.5x.[^kcov]
- Set it separately by segment and opportunity type; expansion can convert close to or above 100%.[^k3x]
- Count only accepted pipeline and remove stale deals first. A need for well above 3x usually points to unclean or low-quality pipeline; fix that rather than adding a buffer.[^k3x]
- Fixed-point conversion already includes slipped deals, so it needs no extra slippage buffer.[^kcov] One operator added a buffer to one divided by win rate instead: about 4.5x at a 30% win rate.[^operator]
- Measure monthly with short cycles,[^k30] and apply coverage only to committed new business in usage-priced businesses.[^revengine]
- Owner: RevOps with finance.
- Common snag: too little history in a new segment, or under a new sales leader, who can use only rates from their own tenure. Use a stated range until there is history.[^ktri17]

## How to verify the fix

Coverage at the start of a period predicts the result within an agreed range.[^kcov]

## What good looks like

- Each segment and opportunity type has its own target, and the calculation is written down.[^kcov]
- Survey averages are read as context, not targets: about 3.7–3.8x in one 2025 investor survey.[^iconiq25]

## Varies by segment

Enterprise teams with low win rates carry higher multiples by value but fewer deals by count, spread over more quarters.[^kenough][^sloft] Teams with cycles of about 30 days measure monthly.[^k30] Usage-priced expansion shouldn't use coverage at all.[^revengine]

[^kcov]: Kellogg, "Target pipeline coverage is not the inverse of win rate", Kellblog, 2024-06-09.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^sloft]: Salesloft, "Pipeline coverage ratio", 2026-06-19 (vendor).
[^k3x]: Kellogg, "What a pipeline coverage target of >3x says to me", Kellblog, 2021-03-13.
[^k30]: Kellogg, "What do pipeline coverage and forecast mean when your sales cycle is 30 days?", Kellblog, 2023-07-26.
[^ktogo]: Kellogg, "Using to-go coverage to understand pipeline", Kellblog, 2021-04-30.
[^ktri17]: Kellogg, "Using pipeline conversion rates as triangulation forecasts", Kellblog, 2017-11-14.
[^kenough]: Kellogg, "Do we have enough pipeline?", Kellblog, 2019-11-01.
[^iconiq25]: SaaStr, "Top 10 learnings from ICONIQ's 2025 B2B SaaS report", undated (secondary summary of an investor survey).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^xlsec]: US Securities and Exchange Commission, order in the matter of Spruce Power Holding Corporation (formerly XL Fleet), Release No. 33-11247, 2023-09-28.
