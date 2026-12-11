---
type: Segment
title: "Two-sided marketplace"
description: "The company runs a marketplace: it onboards sellers or suppliers on one side and buyers or users on the other, and may charge each side differently."
status: stable
tags: [segment, model]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: team, resource: /sources/atlassian-10k-fy2026.md }
  - { id: atlf1, resource: /sources/atlassian-f1-2015.md }
  - { id: toast, resource: /sources/toast-10k-fy25.md }
  - { id: a16zvert, resource: /sources/a16z-vertical-saas-ai-inside.md }
  - { id: tackle, resource: /sources/tackle-state-cloud-gtm-2025.md }
---

# Two-sided marketplace

## Definition

Working definition: the company runs a marketplace. It onboards sellers or suppliers on one side and buyers or users on the other, and may charge each side differently.[^operator]

## How practice differs

No primary source on a two-sided marketplace's sales or RevOps practice has been read. This section lists sourced analogues only.

- **Cloud marketplaces are a sales channel, not this segment:** buying software through AWS, Azure or Google Cloud marketplaces is covered under [Partner and channel](partner-channel.md). Respondents to one vendor survey expected marketplace share of revenue to rise from 20% to 32%.[^tackle]
- **App marketplaces inside software platforms:** in 2015 Atlassian had no direct sales force and relied on word of mouth, channel partners and a marketplace.[^atlf1] Its marketplace revenue grew by $21.4M in fiscal 2026, reported within other revenue.[^team]
- **Earning on volume between two parties:** vertical software that processes payments earns on volume flowing between businesses and their customers. Toast, a [Vertical SaaS](vertical-saas.md) company rather than a marketplace, processed $195.1B of payments volume in 2025.[^toast] a16z says over 80% of Toast's revenue came from fintech products, and that AI could add a further 2–10x to vertical SaaS take rate.[^a16zvert]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Atlassian | App marketplace inside a software platform | Marketplace revenue up $21.4M in fiscal 2026 | [^team] |
| Toast (analogue, not a marketplace) | Earns on payments volume between restaurants and diners | Payments volume $195.1B in 2025 (+23%) | [^toast] |

## What good looks like

- **One funnel per side (working view):** supply and demand each have their own lifecycle, ICP, pipeline and targets, and conversion is measured per side. No source has been read on this.[^unsourced]
- **Forecasting:** transaction volume is reported alongside revenue, as payments-led software reports payments volume.[^toast]
- **Reporting:** marketplace revenue is visible as its own figure, as Atlassian discloses its marketplace growth within other revenue.[^team]

### Evidence gaps

- No filing, survey or practitioner source on two-sided marketplace go-to-market has been read: supply-side sales capacity, demand-side conversion and take-rate benchmarks are all missing.

[^operator]: Operator interview, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^atlf1]: Atlassian, F-1 registration statement, 2015-11.
[^toast]: Toast, 10-K for 2025, filed 2026-02-18.
[^a16zvert]: Andreessen Horowitz, "Vertical SaaS: now with AI inside", 2024-09-20.
[^tackle]: Tackle, "2025 State of cloud GTM report", vendor survey, 2025-10.
