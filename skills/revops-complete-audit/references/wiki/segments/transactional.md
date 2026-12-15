---
type: Segment
title: "Transactional"
description: "One-off sales with no contract term."
status: stable
tags: [segment, model]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: paypal-filing, resource: /sources/paypal-results-fy25.md }
  - { id: paypal, resource: /sources/paypal-results-fy25.md }
  - { id: etsy, resource: /sources/etsy-10k-fy25.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: fpp3, resource: /sources/hyndman-fpp3-forecast-accuracy.md }
  - { id: gongbant, resource: /sources/gong-bant.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: zoom, resource: /sources/zm-10k-fy2026.md }
  - { id: cmchurn, resource: /sources/chartmogul-ai-churn-wave.md }
  - { id: kshort, resource: /sources/kellblog-coverage-short-cycles.md }
  - { id: hygiene, resource: /sources/revopscoop-pipeline-hygiene.md }
---

# Transactional

## Definition

Working definition: One-off sales with no contract term.[^unsourced]

## How practice differs

- **Evidence is thin:** no source on one-off, no-term sales has been read yet. The evidence below is on short or no-commitment subscriptions, used as the nearest analogue.
- **Short commitments retain less:** month-to-month contracts had median net retention of 100% and gross retention of 89%, against 103% and 94% for multi-year, in a 2025 survey of 1,000+ private SaaS companies.[^saascap] Annual plans showed net retention 10–20 points higher than monthly in one vendor's billing data.[^cmchurn]
- **Churn is measured monthly:** Zoom reports average monthly churn for its self-serve Online customers: 2.8% in fiscal 2026.[^zoom]
- **Short cycles break quarterly coverage:** with a cycle of about 30 days, most of a quarter's deals do not exist when it starts, so coverage is measured monthly.[^kshort]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company or cohort | What they do | Number | Source |
|---|---|---|---|
| Month-to-month SaaS contracts (cohort, analogue) | No term commitment | Median net retention 100%, gross 89% (2025) | [^saascap] |
| Zoom Online (analogue) | Self-serve monthly plans | Average monthly churn 2.8% (fiscal 2026) | [^zoom] |

No sourced example of a company selling one-off products with no term has been found yet.

## What good looks like

- **Payments have separate measures of volume, yield and margin:** PayPal reported $1.79T of payment volume, $33.2B of net revenues and $15.5B of non-GAAP transaction margin dollars for FY2025. Overall transaction count fell 4% while the count excluding payment service provider transactions grew 6%. Reconcile volume, net fee revenue, processing cost and losses by product and merchant cohort before changing pricing or acquisition spend.[^paypal]
- **Retention uses expected purchase cadence:** define the repeat window from a mature acquisition cohort and track time to second purchase and reactivation. About half of Etsy marketplace buyers purchased once in 2025, so applying a monthly subscription churn rule to that pattern would obscure frequency.[^etsy]

- **Pipeline:** 3–5 short stages with BANT or a similar light method.[^gongbant] Early-stage deals with no recent activity close automatically.[^hygiene]
- **Roles:** below about $25,000 deal size, AE and CSM roles are often merged.[^bridgeae]
- **Forecasting:** the forecast is built in layers (open deals, early demand already in the funnel, planned demand generation), and its error is checked against a seasonal naive benchmark.[^kshort][^fpp3]
- **Repeat purchase tracking:** where customers can leave at any time, churn is reported monthly, as Zoom does for its self-serve plans.[^zoom]
- **By company type:** compared with term subscriptions, month-to-month buyers retain less (median net retention 100% against 103% for multi-year), so repeat purchase is tracked monthly rather than forecast as renewals.[^saascap][^zoom]

### Evidence gaps

- No source on one-off sales operations: stage design, repeat-purchase rates and forecast methods for no-term sales are unsourced.

### Public comparison: PayPal’s transaction mix and margin

PayPal presents payment volume, revenue and transaction margin dollars, and shows how the transaction growth picture changes with the transaction population.[^paypal-filing]

**Check to apply.** Compare comparable products and customer cohorts and bridge costs before interpreting a yield movement. Company-defined margin is a disclosure measure and does not establish a target.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^fpp3]: Hyndman and Athanasopoulos, "Forecasting: principles and practice", 3rd edition, online, read 2026-12-11.
[^gongbant]: Costet, "BANT", Gong blog, 2022-09-19.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", survey, 2025-09.
[^zoom]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^cmchurn]: ChartMogul, "SaaS retention: the AI churn wave", vendor data, 2025-12-10.
[^kshort]: Kellblog, "Pipeline coverage and forecast with a 30-day sales cycle", 2023-07-26.
[^hygiene]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^paypal]: PayPal FY2025 earnings release.
[^etsy]: Etsy Form 10-K for FY2025.

[^paypal-filing]: PayPal FY2025 earnings release.
