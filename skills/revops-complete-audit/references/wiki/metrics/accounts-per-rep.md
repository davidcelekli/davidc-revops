---
type: Metric
title: "Accounts per rep"
description: "Number of accounts owned by each rep, compared with the range for the rep's deal-size band."
status: draft
tags: [capacity, territories]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.renewal-expansion.accounts_per_rep
x-revops-synonyms: ["book size"]
x-revops-hint: "Accounts owned per rep; compare with a range for the median deal size (practitioner ranges: $1M+ 2-6, $500K-$1M 6-20, $50K-$500K 20-50, $10K-$50K 50-150)."
x-revops-spec: { kind: count, unit: count, aggregation: count, window: point_in_time, cohort: active_at_date, grain: seller, splits: [owner, segment], direction: band }
sources:
  - { id: wbd, resource: /sources/winning-by-design-target-account-list.md }
  - { id: li, resource: /sources/linkedin-account-prioritizer-2023.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/icp-segmentation-territories.md }
  - { rel: leading_indicator_of, to: /metrics/idle-owned-account-rate.md }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Accounts per rep

## Definition

How many accounts a rep owns, read against what the deal size allows. A book far above the range leaves accounts idle; far below leaves capacity unused.[^wbd]

## Formula

- Per rep: accounts owned at the as-of date.[^unsourced]
- Band: the range for the median annual contract value of the rep's customers.[^wbd]

## When and how it is measured

Quarterly, at territory planning, and when books change.[^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| $1M+ ACV | 2-6 accounts | practitioner blueprint | [^wbd] | practitioner |
| $500K-$1M ACV | 6-20 accounts | practitioner blueprint | [^wbd] | practitioner |
| $50K-$500K ACV | 20-50 accounts | practitioner blueprint | [^wbd] | practitioner |
| $10K-$50K ACV | 50-150 accounts | practitioner blueprint | [^wbd] | practitioner |
| LinkedIn account directors | 5 to 60+ accounts | 2023 paper | [^li] | company |

## What good looks like

- Every rep's book sits inside its band, or the reason it doesn't is written down.[^unsourced]

## Pitfalls

- The ranges are a consultancy's guidance, not measured benchmarks.[^wbd]
- Pooled or overlay coverage makes book counts misleading.[^unsourced]

[^wbd]: Winning by Design, calculating your target account list (practitioner).
[^li]: Jena, Yang and Tan, KDD 2023 (company paper).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
