---
type: Segment
title: "Two-sided marketplace"
description: "The company runs a marketplace: it onboards sellers or suppliers on one side and buyers or users on the other, and may charge each side differently."
status: stable
tags: [segment, model]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: upwork-filing, resource: /sources/upwork-10k-fy25.md }
  - { id: upwork, resource: /sources/upwork-10k-fy25.md }
  - { id: etsy, resource: /sources/etsy-10k-fy25.md }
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

Marketplace operators report distinct measures for activity, gross value and monetization. At Upwork, the number of active clients fell while spend per active client and Marketplace take rate rose in FY2025. A single revenue trend would hide these different movements.[^upwork]

- **Cloud marketplaces are a sales channel, not this segment:** buying software through AWS, Azure or Google Cloud marketplaces is covered under [Partner and channel](partner-channel.md). Respondents to one vendor survey expected marketplace share of revenue to rise from 20% to 32%.[^tackle]
- **App marketplaces inside software platforms:** in 2015 Atlassian had no direct sales force and relied on word of mouth, channel partners and a marketplace.[^atlf1] Its marketplace revenue grew by $21.4M in fiscal 2026, reported within other revenue.[^team]
- **Earning on volume between two parties:** payments-led vertical software is a useful comparison. Toast processed $195.1B of payments volume in 2025. Use the [transactional](transactional.md) segment to diagnose payments volume, fee yield and cost.[^toast]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Upwork | Marketplace for clients and talent | $682.9M Marketplace revenue and 18.7% Marketplace take rate (FY2025) | [^upwork] |
| Etsy | Retail marketplace | About 7% of active buyers accounted for about 40% of marketplace gross merchandise sales (FY2025) | [^etsy] |
| Atlassian | App marketplace inside a software platform | Marketplace revenue up $21.4M in fiscal 2026 | [^team] |
| Toast (analogue, not a marketplace) | Earns on payments volume between restaurants and diners | Payments volume $195.1B in 2025 (+23%) | [^toast] |

## What good looks like

- **Separate acquisition, matching and monetization:** name the qualifying activity and time window for each side. Compare buyer first-to-second purchase and seller first fulfilled order by cohort. Investigate fill rate, time to match, cancellations and repeat orders by market or category. These are diagnostic measures suggested by the activity and frequency patterns in the filings.[^etsy][^upwork]
- **Reconcile the clocks and scope:** measure gross transaction value, recognized platform revenue and settlements separately. For take rate, use revenue and volume from the same eligible transactions and disclose the treatment of refunds, fees, ads and incentives. Upwork divides Marketplace revenue by Marketplace GSV and reports a separate whole-company GSV figure.[^upwork]
- **Reporting:** marketplace revenue is visible as its own figure, as Atlassian discloses its marketplace growth within other revenue.[^team]

### Evidence gaps

- Comparable supply-side sales capacity, match conversion and take-rate ranges by marketplace category remain open. Use each filing's figures as examples of metric construction.

### Public comparison: Upwork’s take-rate and activity bridge

Upwork reported a higher Marketplace take rate and explained that ads and other monetization products contributed. Its take rate uses Marketplace activity rather than company-wide service volume.[^upwork-filing]

**Check to apply.** Compare like revenue components and eligible volume before inferring better matching. Review both buyer activity and spend per active buyer and check cancellation or fulfillment separately.

[^operator]: Operator interview, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^atlf1]: Atlassian, F-1 registration statement, 2015-11.
[^toast]: Toast, 10-K for 2025, filed 2026-02-18.
[^a16zvert]: Andreessen Horowitz, "Vertical SaaS: now with AI inside", 2024-09-20.
[^tackle]: Tackle, "2025 State of cloud GTM report", vendor survey, 2025-10.
[^upwork]: Upwork Form 10-K for FY2025.
[^etsy]: Etsy Form 10-K for FY2025.

[^upwork-filing]: Upwork FY2025 Form 10-K.
