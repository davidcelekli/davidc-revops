---
type: Case Study
title: "Public case: MongoDB's three attempts at paying sellers on a usage product"
description: "How MongoDB's sales pay moved from contract value to commitments, then run rate, then the greater of the two, and what each version made sellers do."
status: stable
tags: [case, public, usage-based, compensation]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gill, resource: /sources/gill-mongodb-usage-comp-2026.md }
  - { id: mdb10k, resource: /sources/mongodb-10k-fy2026.md }
  - { id: mdbcall, resource: /sources/fool-mongodb-q4-fy24-call.md }
x-revops-relations:
  - { rel: illustrates, to: /connective/gtm-planning-quotas.md }
  - { rel: illustrates, to: /connective/revenue-forecasting.md }
  - { rel: illustrates, to: /failure-modes/comp-pays-wrong-behaviour.md }
  - { rel: illustrates, to: /failure-modes/usage-forecast-as-bookings.md }
  - { rel: illustrates, to: /metrics/net-revenue-retention.md }
  - { rel: illustrates, to: /metrics/quota-attainment.md }
---

# Public case: MongoDB's three attempts at paying sellers on a usage product

This is a public case. The pay-plan history comes from a personal account by someone who worked inside the company, with no payout figures or exact dates for each stage.[^gill] The business facts come from MongoDB's 10-K and an earnings call.

## Situation

MongoDB launched Atlas, its cloud database, in 2016. Before Atlas, reps were credited on new annual contract value.[^gill] Atlas revenue is recognised mainly on usage, and the company says its visibility into the timing is limited.[^mdb10k] Atlas grew to 73% of total revenue in fiscal 2026, from 66% two years earlier.[^mdb10k]

Self-serve Atlas customers pay monthly in arrears on usage. Sales-led Atlas customers usually sign annual contracts paid in advance, or are invoiced monthly in arrears.[^mdb10k]

## What was wrong

Each version of the plan changed what sellers did:[^gill]

- **Stage 1, paid on commitments:** crediting on committed amounts led to oversized commitments, weeks of sales-engineer time spent sizing deals, and top-up deals.
- **Stage 2, paid on run rate above commitment:** reps pulled renewals forward and then faced clawbacks.
- **Stage 3, paid on the greater of run rate or commitment:** crediting moved earlier, so quotas rose, and churn had to be handled through manual exceptions.

The same account notes that crediting on gross usage, the approach it cites at AWS, is simple, but pays reps on retention and makes quota-setting hard.[^gill]

## What changed

- **Plan metric:** the plan metric became net ARR.[^gill]
- **Less weight on upfront commitment:** on the fiscal 2024 fourth-quarter call, the CFO said the sales incentive structure was changed to reduce the importance of upfront commitments.[^mdbcall]
- **New workloads:** the CEO said the company was focused on acquiring new workloads and was tuning incentives toward it. The company planned to double its strategic accounts programme.[^mdbcall]
- **How ARR is measured:** for Atlas, ARR annualises the prior 90 days of usage for direct-sales customers and the prior 30 days for self-serve products.[^mdb10k]

## Results

- Net ARR expansion was about 121% at 31 January 2026.[^mdb10k]
- The company expects more Atlas contracts billed monthly in arrears without upfront commitments.[^mdb10k]
- The sources don't give payout figures or measure the effect of each plan change.[^gill]

## Lessons

- Every crediting rule on a usage product has a side effect. Commit-based crediting inflates commitments; run-rate crediting invites timing games.[^gill]
- Decide what the seller actually changes (winning a new workload, or growing an existing one) and pay for that.[^mdbcall]
- Write the ARR definition down for usage revenue, including the look-back window.[^mdb10k] The [Revenue metric definitions in SQL](../templates/revenue-metrics-sql.md) template has a place for it.
- Template to reuse: the consumption-seller variant in the [Sales comp plan one-pager](../templates/sales-comp-plan-one-pager.md).

[^gill]: Insider account of MongoDB Atlas comp plan evolution, 2026.
[^mdb10k]: MongoDB, Form 10-K, fiscal 2026.
[^mdbcall]: MongoDB, Q4 fiscal 2024 earnings call transcript.
