---
type: Metric
title: "Signed plan acknowledgement rate"
description: "Share of sellers on a commission plan who have signed (and, where required, receipted) the current version before it takes effect."
status: draft
tags: [planning, compensation, legal]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
x-revops-id: revops.revops-operating-system.signed_plan_acknowledgement_rate
x-revops-synonyms: []
x-revops-hint: "Count only signatures on the plan version in force, dated on or before its effective date, over sellers on the plan that date; last year's signature does not count, new joiners count from start date."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: seller, splits: [region], direction: higher_better }
sources:
  - { id: ca2751, resource: /sources/ca-labor-code-2751.md }
  - { id: ny191, resource: /sources/ny-labor-law-191-commission.md }
  - { id: era96, resource: /sources/uk-era-1996-written-particulars.md }
  - { id: cass98, resource: /sources/cass-soc-1998-95-40275-commission.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/gtm-planning-quotas.md }
  - { rel: owned_by, to: /roles/compensation-analyst.md }
---

# Signed plan acknowledgement rate

## Definition

Of the sellers on a commission plan, the share who have signed the current version of the plan (and returned a signed receipt where the law asks for one) before its effective date. Report it by country and US state, because the rule that makes a signature necessary differs.

## Formula

- Signed plan acknowledgement rate = sellers with a signed acknowledgement of the current plan version dated on or before its effective date ÷ sellers on the plan on that date.
- Count a signature only for the version in force; a signature on last year's plan doesn't count.
- New joiners count from their start date.

## When and how it is measured

At the plan's effective date and again 30 days later, from the comp tool or HR system, by country and state. In California a signed copy and a signed receipt are required; in New York the plan must be signed by both sides and kept three years.[^ca2751][^ny191] In the UK the method of calculating pay must be in the written particulars, and changes notified within a month.[^era96] In France, a change to a contractual commission scale needs the seller's agreement, so a signature is the proof.[^cass98]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| California commission sellers | 100% required (signed copy and receipt) | statute in force since 2013 | [^ca2751] | standard |
| New York commission salespersons | 100% required (signed by both) | statute | [^ny191] | standard |
| Other places | no published rate | 2026 | [^unsourced] | none |

## What good looks like

- 100% signed before the effective date wherever a signature is required.[^ca2751][^ny191]
- Each signature is tied to a plan version and date.[^unsourced]
- **By company type:** single-country companies without a signature rule still collect signatures as proof of what was agreed.[^cass98]

## Pitfalls

- Treating a plan that lapsed unsigned as void: in California, an expired contract's terms are presumed to continue until a new one supersedes it.[^ca2751]
- Counting e-mail "acknowledged" clicks as signatures where the law asks for a signed receipt.[^unsourced]

[^ca2751]: California Labor Code, section 2751.
[^ny191]: New York Labor Law, section 191(1)(c).
[^era96]: UK Employment Rights Act 1996, sections 1 and 4.
[^cass98]: French Court of Cassation, social chamber, 28 January 1998, no. 95-40.275.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
