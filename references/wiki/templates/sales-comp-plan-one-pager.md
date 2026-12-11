---
type: Template
title: "Sales compensation plan one-pager"
description: "A one-page plan document per role: pay mix, quota, crediting, accelerators, decelerators, clawbacks and SPIFFs, with variants for five roles."
status: stable
tags: [template, compensation, quotas]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: agmix, resource: /sources/alexander-group-pay-mix.md }
  - { id: captivate, resource: /sources/captivateiq-clawbacks-2025.md }
  - { id: quotapath, resource: /sources/quotapath-clawbacks.md }
  - { id: forma, resource: /sources/forma-spiffs-2025.md }
  - { id: a16zubc, resource: /sources/a16z-usage-based-comp-2024.md }
  - { id: tunguz, resource: /sources/tunguz-renewal-comp-2016.md }
  - { id: trg57, resource: /sources/fasb-trg-57-commissions-2016.md }
  - { id: wawleak, resource: /sources/worldatwork-plug-the-leak-2026.md }
  - { id: echai, resource: /sources/echai-hybrid-comp.md }
x-revops-relations:
  - { rel: implements, to: /connective/gtm-planning-quotas.md }
  - { rel: implements, to: /failure-modes/comp-pays-wrong-behaviour.md }
  - { rel: implements, to: /failure-modes/unclear-expansion-ownership.md }
  - { rel: implements, to: /metrics/quota-attainment.md }
  - { rel: implements, to: /metrics/quota-to-ote-ratio.md }
  - { rel: owned_by, to: /roles/compensation-analyst.md, note: "with finance and the sales leader" }
---

# Sales compensation plan one-pager

## Purpose

Each seller should be able to read their plan on one page and know what they are paid for. This template gives the page, then a variant table for the five common revenue roles. The design reasoning (quotas, capacity, how incentives play out over time) is on [GTM planning and quotas](../connective/gtm-planning-quotas.md). All numbers below are blanks or defaults to adapt.

## Template

### 1. The one-pager

| Item | Fill in |
|---|---|
| Role and segment | ___ |
| Plan period | ___ (usually the fiscal year, paid monthly or quarterly) |
| On-target earnings (OTE) | base ___ + variable ___ |
| Pay mix | ___ / ___ |
| Quota | ___ per year, split by quarter: Q1 ___% Q2 ___% Q3 ___% Q4 ___% |
| Quota measure | e.g. new ARR, net new ARR, committed contract value, consumed revenue |
| What gets credit | deal types, products, minimum deal size, multi-year treatment |
| What gets no credit | e.g. automatic renewals, contracted step-ups, services, one-time fees |
| Base commission rate | variable ÷ quota = ___% |
| Accelerators | above 100% of quota: ___x rate; above ___%: ___x rate |
| Decelerators | below ___% of quota: ___x rate, or a threshold before any payout |
| Caps | none, or a cap on credit for single deals above ___ |
| When earned | at signature, at go-live, or at payment |
| Clawback | if the customer cancels, doesn't pay or churns within ___ months |
| SPIFFs | name, dates, payout, budget, end date |
| Ramp for new hires | quota relief of ___% for ___ months |
| Split and overlay rules | who else can be credited, and the cap on double credit |
| Disputes | who decides, and by when |

Rules for the page:

- **Pay mix:** set it by how much the role influences the buying decision and whether it owns the close, then check it against market data. Don't let each leader choose.[^agmix]
- **Clawbacks:** common triggers are cancellation, non-payment and churn within a window. One vendor suggests 30–90 days for short-term products and 6–12 months for subscriptions.[^captivate] Another says the most common window is 60–120 days, and suggests recovering from future commissions with a cap of 25–50% of variable pay per pay cycle.[^quotapath] Both are vendors.
- **When paid:** in one vendor's small sample of its customers, 76% paid commission at close.[^captivate]
- **SPIFFs:** typically 2–4 weeks, about 2–3 a year. One leader puts them at 5–10% of the commission budget. A SPIFF that runs all year becomes part of the plan and works less well.[^forma]
- **Accounting:** under US GAAP, commissions are usually capitalised and spread over the contract. In the FASB staff's view, if the renewal commission isn't "commensurate" with the initial one (2% against 6% in its example), the initial commission is spread over expected renewals too.[^trg57] Have finance model the plan before launch.

### 2. Variants by role (defaults to adapt)

| Role | Typical quota measure | What earns credit | Accelerators | Clawback | Watch out for |
|---|---|---|---|---|---|
| New-business AE | new ARR or first-year contract value | new logos; first contract only | yes, above quota | churn or non-payment inside the window | paying only on new logos can starve renewals |
| Account manager (expansion) | net new ARR from existing customers | upsell, cross-sell, early renewals with added spend | yes | downgrade inside the window | crediting automatic step-ups that needed no work |
| CSM with renewal | gross retention, plus expansion | renewals (rate on renewal), increase on renewal | modest | not usual | a renewal rate set far below the new-business rate |
| SDR | qualified meetings or accepted opportunities | opportunities sales accepts; bonus on won | per meeting above target | meeting not accepted or no-show | paying on volume that sales rejects |
| Consumption seller | committed revenue, consumed revenue, or both | commit at signing; usage growth above commit | yes | commit not consumed | overselling commits ahead of real usage |

Evidence for the variants:

- **Renewal pay:** in one 2016 practitioner analysis, about 60% of companies paid commission on renewals, at about 3% of contract value against about 7–8% for new business and upsell.[^tunguz]
- **Renewals left unpaid:** in one published case, a global technology company had more than 10 quarters of rising churn while AEs owned renewals but were paid only on new bookings. Options it describes include a renewal add-on rate, a renewal hurdle that unlocks a higher accelerator, and paying on net growth.[^wawleak]
- **Usage-based:** customers often start small and grow, so paying only on large annual contracts pays for the wrong things. Pay for the stages where sellers change the outcome.[^a16zubc]
- **Hybrid self-serve:** if self-serve revenue lands in a seller's account and the seller played a part, credit it and size quota to include it; audit a sample each quarter and pay on retained expansion.[^echai]

## How to adapt

- **Early stage:** one plan per role, simple measure, no more than two accelerator tiers. Review after two quarters.
- **Product-led or hybrid:** write the rule for self-serve revenue in seller accounts before the plan launches.
- **Usage-based:** decide committed vs consumed crediting first; everything else follows from it. See [Usage forecast counted as bookings](../failure-modes/usage-forecast-as-bookings.md).
- **Separate renewal team:** move retention measures to that team's plan and remove renewal credit from AEs, so nobody is paid twice.
- **Multi-year deals:** state whether years two and three earn credit, and at what rate.

## Pitfalls

- Plans that change mid-year, so sellers stop trusting the page.
- Crediting rules written in a spreadsheet only the analyst understands. Write examples on the page.
- SPIFFs that never end and become entitlements.
- Accelerators with no cap on single large deals.
- Paying on bookings that never go live, with no clawback.
- No renewal or retention measure anywhere in the plan. See [Comp pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md).

[^agmix]: Alexander Group, setting pay mix with a structured approach.
[^captivate]: CaptivateIQ, sales commission clawbacks, 2025 (vendor).
[^quotapath]: QuotaPath, clawback policy playbook (vendor).
[^forma]: Forma.ai, the expert guide to SPIFFs, 2025 (vendor).
[^a16zubc]: Andreessen Horowitz, usage-based sales compensation, 2024.
[^tunguz]: Tomasz Tunguz, compensation for new sales, upsell and renewals, 2016.
[^trg57]: FASB Transition Resource Group, memo 57, 2016.
[^wawleak]: WorldatWork, plug the leak, 2026.
[^echai]: How the best companies pay reps in a hybrid or product-led motion.
