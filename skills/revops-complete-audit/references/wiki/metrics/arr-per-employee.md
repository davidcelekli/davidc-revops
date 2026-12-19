---
type: Metric
title: "ARR per employee (ARR per FTE)"
description: "Annual recurring revenue divided by full-time-equivalent headcount."
status: stable
tags: [finance, efficiency, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.arr_per_employee
x-revops-synonyms: ["ARR per FTE"]
x-revops-hint: "ARR at the end of the period divided by full-time-equivalent headcount on the same date; recurring revenue only, and state whether contractors are counted."
x-revops-spec: { kind: amount, unit: currency_per_person, aggregation: ratio_of_sums, window: point_in_time, cohort: active_at_date, grain: company, excludes: [one_off_revenue], direction: higher_better }
sources:
  - { id: scfte, resource: /sources/saas-capital-arr-per-employee-2026.md }
  - { id: bmk, resource: /sources/benchmarkit-2025-site.md }
  - { id: poyar, resource: /sources/poyar-saas-benchmarks-2025.md }
  - { id: bvpai, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: pacesetter, resource: /sources/saastr-iconiq-pacesetter-2026.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: bmkr, resource: /sources/benchmarkit-2025.md }
  - { id: siconiq, resource: /sources/saastr-iconiq-state-of-software-2025.md }
  - { id: s500, resource: /sources/saastr-500k-arr-per-employee.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# ARR per employee (ARR per FTE)

## Definition

Recurring revenue per full-time employee, a measure of how efficiently a company turns people into revenue.[^scfte]

## Formula

- **ARR ÷ employees** at the end of the period, in one survey's glossary.[^bmkr][^scfte]
- **Excluded:** non-recurring revenue, as in the [ARR bridge](arr-bridge.md) definition. State whether contractors are counted; the sources read don't say.

## When and how it is measured

Yearly in the benchmark surveys, by ARR band and funding type.[^scfte][^bmkr]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| private SaaS, 1,000+ companies | Median $141,125 (up from $129,724); $109,644 at $1–3M ARR | 2026 | SaaS Capital[^scfte] | survey |
| same | $152,295 equity-backed vs $177,240 bootstrapped at $5–10M ARR | 2026 | SaaS Capital[^scfte] | survey |
| private B2B SaaS | About $200,000 at $50–100M ARR, $300,000 above $100M (web summary) | 2025 | Benchmarkit[^bmk] | survey |
| private B2B SaaS | $240,000 at $50–100M ARR, $283,379 above $100M (full report; differs from the web summary) | 2025 report | Benchmarkit[^bmkr] | survey |
| ICONIQ portfolio and select public companies | Median up from $182K to $237K over five years | Q2 2025, 127 companies, secondary write-up | SaaStr on ICONIQ[^siconiq] | practitioner |
| commentary citing a16z | 90th percentile about $700K, 75th about $350K; $300K the new "good" and $500K+ "great" (opinion) | undated | SaaStr[^s500] | practitioner |
| AI-native apps | Cursor about $3.3M, Gamma and Lovable about $2M, Glean about $200K (author estimates) | undated | SaaStr[^s500] | practitioner |
| 800 B2B SaaS companies | Best in class $350K at $20–50M, $400K above $50M | 2025 | Poyar[^poyar] | survey |
| AI startups | $1.13M in year one (fastest AI startups); $164K ("Shooting Stars") | 2025 | Bessemer[^bvpai] | practitioner |
| ICONIQ's fastest AI cohort (secondary) | $655K median above $100M ARR | 2026 | ICONIQ via SaaStr[^pacesetter] | practitioner |

## What good looks like

- It rises with scale.[^scfte]
- It is compared within the same ARR band and funding type.[^scfte]
- **By company type:** Bootstrapped companies run higher at every size.[^scfte] AI-native companies run far higher, sometimes with low gross margins.[^bvpai] One survey expects AI-native and agentic companies to run 2–3x higher.[^bmkr]

## Pitfalls

- **Inflated ARR** inflates it.[^contrary]

[^scfte]: SaaS Capital, "2026 Revenue Per Employee Benchmarks", 2026-07-30.
[^bmk]: Benchmarkit, 2025 B2B SaaS benchmarks web report (2024 data), 2025.
[^poyar]: Poyar, "The 2025 SaaS Benchmarks report", Growth Unhinged, 2025-11-12.
[^bvpai]: Bessemer, "The State of AI 2025", 2025-08-13.
[^pacesetter]: Lemkin, SaaStr, on ICONIQ's Pacesetter Index (secondary), 2026-09-18.
[^contrary]: Contrary Research, "Cutting Edges 2026", trend 1, 2026-11.
[^bmkr]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks" (full report), 2025.
[^siconiq]: SaaStr, on ICONIQ's "State of software 2025", undated (secondary; 127 companies).
[^s500]: SaaStr, "$500K ARR per employee is the new $200K", undated (author estimates).
