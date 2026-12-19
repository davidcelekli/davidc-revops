---
type: Metric
title: "Contract cycle time"
description: "Days from sending the contract or order form to full signature, split by deal size and by whose paper was used."
status: stable
tags: [procurement, legal, deal-desk]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.contract_cycle_time
x-revops-synonyms: ["time to signature"]
x-revops-hint: "Calendar days from the first contract or order form sent to full signature; report median and 80th percentile, split by deal size, segment and paper, leaving out click-through, self-serve and automatic renewals."
x-revops-spec: { kind: duration, unit: days, aggregation: percentile, stats: [median, p80], clock: calendar, window: period, cohort: closed_in_period, grain: contract, excludes: [self_serve, automatic_renewals], splits: [deal_size, segment, paper], direction: lower_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: cpaper, resource: /sources/common-paper-benchmark.md }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: wccterms, resource: /sources/worldcc-negotiated-terms-2024.md }
  - { id: ironclad, resource: /sources/ironclad-contracting-benchmark-2025.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
x-revops-relations:
  - { rel: measures, to: /areas/procurement-security-review.md }
  - { rel: measures, to: /areas/deal-desk.md }
  - { rel: input_to, to: /metrics/sales-cycle-length.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "with legal, which owns the negotiation itself" }
---

# Contract cycle time

## Definition

The time from the first contract or order form sent to the buyer until both sides have signed. It shows how long paperwork and negotiation add to the sales cycle.[^unsourced]

## Formula

- Per deal: signature date minus the date the first contract or order form was sent, in calendar days; report the median and 80th percentile, because a few long negotiations skew the mean.[^unsourced]
- Split by deal-size band, segment and paper (standard, standard with redlines, customer's own); exclude click-through, self-serve and automatic renewals.[^unsourced]

## When and how it is measured

Monthly and per quarter, from the date stamps in the e-signature tool or contract system, joined to the opportunity. Track it next to the share of deals with redlines ([non-standard deal share](non-standard-deal-share.md)).[^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Small businesses on standard templates | median time to sign about 3 days | 2024; agreements on one contract-software vendor's platform, mostly smaller technology companies, not negotiated contracts | Common Paper[^cpaper] | vendor |
| Enterprises on standard templates | median about 4 days 9 hours | same | Common Paper[^cpaper] | vendor |
| One public company as buyer | legal review 3–21 days (1–3+ weeks for a new vendor); negotiation about 12 days | handbook, 2026-11-04; one company's buy-side process | GitLab[^gitproc] | company |
| Enterprise deals, consultant's clients | procurement can add 3–4 months | 2024; self-reported from her client work, no dataset | Jen Abel[^abel] | practitioner |
| Contracts on one vendor's platform | 42 days average time to execute; scope and start point not defined | 2025; landing page of a gated report. The wiki's fact-check could not find the figure on the page, so treat it as unverified | Ironclad[^ironclad] | vendor |

No independent benchmark of negotiated B2B software contract cycles by segment was found. The vendor figures differ by an order of magnitude, most likely because one covers standard templates and the other doesn't define its scope.

## What good looks like

- Deals below the redline floor sign standard paper, so their cycle is days, not weeks.[^phrules][^gitstages][^cpaper]
- Enterprise contract cycles are planned in the close plan from the buyer's own legal timelines.[^gitproc][^operator]
- Delays are tagged by clause, so the playbook is fixed where most time goes; liability, price and indemnification are the most negotiated terms.[^wccterms]

## Pitfalls

- Starting the clock at "verbal yes" in one team and at "contract sent" in another makes numbers incomparable.[^unsourced]
- A short cycle can mean legal is waving terms through; read it with the share of deviations approved.[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^cpaper]: Common Paper, "Contract benchmark", second edition, 2024 (vendor).
[^gitproc]: GitLab Handbook, "Procurement", modified 2026-11-04.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^gitstages]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^wccterms]: World Commerce & Contracting, "Most negotiated terms", 2024.
[^ironclad]: Ironclad, "2025 Contracting benchmark report" (landing page), 2025 (vendor; figure unverified).
[^abel]: Jen Abel on Lenny's Podcast, "The ultimate guide to founder-led sales", 2024-11-24 (practitioner, self-reported).
