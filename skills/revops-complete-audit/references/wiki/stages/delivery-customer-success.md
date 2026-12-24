---
type: Stage
title: Delivery and customer success
description: "Layer 1 hub for delivery and customer success: onboarding and implementation, ongoing customer success, and customer support, from kickoff to the run-up to renewal."
status: stable
x-revops-order: 4
tags: [stage, onboarding, customer-success, support]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: glhandoff, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: kbcm, resource: /sources/successcoaching-kbcm-coverage.md }
  - { id: thesis, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: dixon, resource: /sources/dixon-freeman-toman-hbr-2010-effort.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
  - { id: cz23, resource: /sources/churnzero-cs-leadership-2023.md }
  - { id: hackernoon, resource: /sources/hackernoon-health-score.md }
  - { id: tunguz, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: datadogs1, resource: /sources/datadog-s1-2019.md }
  - { id: phhealth, resource: /sources/posthog-health-tracking.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
  - { id: phsupport, resource: /sources/posthog-customer-support.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: decibel, resource: /sources/decibel-technical-bdrs.md }
  - { id: veeva, resource: /sources/veeva-10k-fy26.md }
  - { id: gdpr, resource: /sources/gdpr-art-28.md }
  - { id: openaifde, resource: /sources/openai-what-fde-means-2026.md }
  - { id: a16zret, resource: /sources/a16z-ai-retention-2025.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: brynjolfsson, resource: /sources/brynjolfsson-li-raymond-genai-at-work-2023.md }
  - { id: finmetrics, resource: /sources/intercom-fin-metrics-2026.md }
  - { id: klarna, resource: /sources/klarna-ai-2024.md }
  - { id: steinhoff, resource: /sources/steinhoff-et-al-jams-2025-onboarding-addons.md }
  - { id: ascarza, resource: /sources/ascarza-retention-futility-2018.md }
  - { id: freshworks, resource: /sources/freshworks-cx-benchmark-2026.md }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
---

# Delivery and customer success

## Summary

This stage covers everything from a won deal's kickoff to the run-up to renewal: onboarding and implementation until the customer is live and getting value, ongoing customer success (CS) that keeps them using the product and spots risk and growth early, and customer support. It follows [Contract to cash](contract-to-cash.md) and feeds [Renewal and expansion](renewal-expansion.md).

What good looks like across the stage:

- **The customer never repeats themselves.** A written handoff package, an internal call, then a three-way call that introduces the customer success manager (CSM) (operator practice);[^operator] for large deals, one company brings the CSM in before close.[^glhandoff]
- **First value is a recorded event, not go-live.** One company counts first value at 10% of licences in use, with a 30-day target.[^glonb]
- **Contact is regular, tiered and triggered by risk,** not saved for the renewal (operator practice).[^operator] Survey medians are about 10.5 accounts per CSM in enterprise, 35 in mid-market and 110 in SMB.[^kbcm]
- **The health score is tested against churn.** In one study, usage raised a churn model's accuracy only from 0.592 to 0.604, where 0.5 is a coin toss.[^thesis]
- **Support is tiered by value and measured on effort,** not only satisfaction: in a study of more than 75,000 service customers, effort predicted loyalty best.[^dixon]

The main failures are context lost at the CS handoff, onboarding without success criteria, an untested health score, contact only at renewal, and untiered support load. CSMs, onboarding and support teams do the work; customer success operations owns tiers, scores, fields and reporting.

## Areas and topics in this stage

- [Product delivery, onboarding and implementation](../areas/onboarding-implementation.md): how a won customer becomes live and gets first value, with a success plan and a clean exit to ongoing CS.
- [Customer success](../areas/customer-success.md): contact cadence by tier, health scores, coverage ratios, ownership lanes and how CS is judged.
- [Customer support](../areas/customer-support.md): tickets tied to accounts, response targets by plan, tiering by value, AI in support and what tickets tell CS and product.

## What good looks like

**Early-stage companies.** One investor says hire the first CSM once there is one large or a few mid-size customers.[^lemkin13] CS owns renewals at most companies under $5M revenue in one vendor survey.[^cz23] With too few renewals to test a weighted score, review each churned account instead.[^hackernoon]

**SMB, mid-market and enterprise.** SMB coverage is pooled and tech-touch, with a person called in by risk triggers.[^tunguz] In the operator's teams, mid-market check-ins ran every two to three weeks after a kickoff with a success plan, and high-touch accounts were contacted near-weekly.[^operator] Enterprise accounts need several relationships each and a quarterly executive review;[^tunguz] with one relationship per account, the champion can leave and nobody notices.[^skok] Treating implementation as the customer's job is the biggest founder mistake in enterprise sales, in one YC partner's view.[^koomen] Few accounts carry most revenue: at one public company about 590 customers were about 72% of run-rate revenue.[^datadogs1]

**Product-led and hybrid companies.** Usage is visible in the product; one product-led company scores health on engagement and stickiness.[^phhealth] Where a buyer is in the user base but the account isn't product-qualified, CS runs hands-on activation.[^verna] Support targets rise with the paid plan: one company publishes first-response targets of 72 hours on pay-as-you-go down to 8 hours for enterprise, on working days.[^phsupport]

**Usage-based, API and platform companies.** Revenue follows consumption, so slow onboarding delays revenue and usage trends drive check-ins and expansion forecasts.[^revengine] Datadog credits its net retention to usage growth at existing customers,[^ddog10k] and 61% of its customers use four or more products.[^ddog10q] MongoDB credits growth to consumption by large customers.[^mongodb] API products onboard more slowly because the customer's engineers must integrate and test (operator practice);[^operator] progress is judged by movement toward production use.[^decibel]

**Seat subscription.** The success plan carries a dated licence-activation target, as in the 10%-of-licences rule above.[^glonb]

**Services-heavy companies.** Implementation is a project; at Veeva, services and other revenue were 16% of fiscal 2026 revenue.[^veeva] Services scope travels in the handoff.[^glhandoff]

**Sensitive data.** The data-processing agreement is signed before data moves, and support works on customer data only under documented instructions.[^gdpr]

**AI labs and AI-native companies.** OpenAI put about 15 forward-deployed engineers on one customer, reached production in 3–6 months, and aims for customers to stop needing them for that problem.[^openaifde] Annual contracts lock AI customers in, so usage and adoption warn earlier than renewal dates.[^a16zret]

**AI in customer success and support, at any company.** In one 2026 survey, high AI adopters reported $1.1M of net expansion per post-sales employee against $600K at low adopters, a correlation only.[^iconiqorg] An AI assistant for human support agents raised issues resolved per hour by 15% on average in a field study.[^brynjolfsson] For autonomous agents, report the share of all conversations resolved without a person, not the vendor's resolution rate.[^finmetrics] Klarna's AI assistant handled about two-thirds of service chats in its first month (company-reported).[^klarna]

**Across all types.** Keep the purchase simple at the start: in a field study, bundling more add-ons at sale lowered retention during onboarding.[^steinhoff] Judge save plays by whether they change outcomes, because the riskiest customers are not always the best targets.[^ascarza]

## Key metrics

| Metric | What it tells you | Headline benchmark |
|---|---|---|
| [Time to value](../metrics/time-to-value.md) | How fast a customer reaches the first recorded value | 10% of licences in use within 30 days, one company's target[^glonb] |
| [Onboarding duration](../metrics/onboarding-duration.md) | How long onboarding takes from kickoff to exit | Complete within 45 days, one company's target[^glonb] |
| [Product adoption depth](../metrics/product-adoption-depth.md) | How much of the product a customer uses | 61% of Datadog customers on four or more products[^ddog10q] |
| [Health score churn lift](../metrics/health-score-churn-lift.md) | Whether the health score predicts churn | Usage raised model accuracy (AUC) only from 0.592 to 0.604 in one study[^thesis] |
| [First response time](../metrics/first-response-time.md) | Whether support answers within the plan's target | Median about 30 minutes, software companies on one help-desk platform (vendor)[^freshworks] |
| [Tickets per account by tier](../metrics/tickets-per-account-by-tier.md) | Whether support effort matches revenue | 1–5 tickets a month green, more than 15 red, one company's health score[^glhealth] |
| [Customer satisfaction score](../metrics/customer-satisfaction-score.md) | Whether support interactions satisfy | Median 88.6%, one help-desk platform's data (vendor)[^freshworks] |

## Top failure modes

- [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md): the customer repeats what they told sales, and promises surface at kickoff.
- [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md): go-live is declared but nobody knows if the customer got value.
- [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md): onboarding starts late because access isn't ready.
- [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md): delivery finds out what was promised after signature.
- [Health score never tested against churn](../failure-modes/health-score-not-validated.md): green accounts churn.
- [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md): risk is found too late to fix.
- [Support load with no tiers](../failure-modes/untiered-support-load.md): the smallest customers take the time the largest need.
- [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md): CS and sales both claim, or both ignore, growth.

## Handoffs in and out

Each handoff is defined on the area page it leaves; [Handoffs](../connective/handoffs.md#index-of-handoffs-defined-on-area-pages) indexes them and holds the service levels.

| Code | Direction | Crosses the stage boundary? | Defined on |
|---|---|---|---|
| CWH-H02, CWH-H05 | Provisioning and the kickoff package → delivery, onboarding and CS | In, from Contract to cash | [Closed-won handoff](../areas/closed-won-handoff.md#handoffs) |
| BIL-H02 | Billing and payment signals → customer success | In, from Contract to cash | [Billing](../areas/billing-collections.md#handoffs) |
| MKT-H03 | Expansion interest from marketing → CSM | In, from Marketing and demand | [Marketing](../areas/marketing.md#handoffs) |
| SUP-H04 | Closed won and onboarding → support (entitlement and tier record) | In, from Contract to cash | [Customer support](../areas/customer-support.md#handoffs) |
| ONB-H01, ONB-H02, SUP-H01, SUP-H02 | Onboarding exit to CS and support; escalations and ticket data to CS and the health score | Inside the stage | [Onboarding](../areas/onboarding-implementation.md#handoffs), [Support](../areas/customer-support.md#handoffs) |
| ONB-H03, SUP-H03 | Blockers, bugs and feature requests → product and engineering | Out, to product (outside the funnel) | [Onboarding](../areas/onboarding-implementation.md#handoffs), [Support](../areas/customer-support.md#handoffs) |
| CSM-H01, CSM-H02, CSM-H03 | Renewal readiness, expansion signals and churn records → renewals and the expansion owner | Out, to Renewal and expansion | [Customer success](../areas/customer-success.md#handoffs) |

## Go deeper

- **Additional cases.** [Street Group: Concurrent onboarding capacity](../cases/public-street-onboarding-capacity.md), [Intercom: Narrow AI support pilot and escalation](../cases/public-intercom-support-pilot.md), [Snyder Performance Engineering: Wholesale order handoff](../cases/public-snyder-wholesale-fulfillment.md).
- **Templates:** [Closed-won handoff package](../templates/closed-won-handoff-package.md), [Customer health score spec](../templates/customer-health-score-spec.md), [Month-end lookback and QBR agenda](../templates/month-end-lookback-and-qbr-agenda.md) (CS version), [Reference programme policy](../templates/reference-programme-policy.md).
- **Cases:** [Support tiering and a health score checked against churn](../cases/operator-support-tiering-and-health-score.md), [Salesforce's first year running AI agents](../cases/public-salesforce-ai-agents-first-year.md), [Datadog's land-and-expand model](../cases/public-datadog-land-and-expand.md).
- **Roles:** [Customer success operations](../roles/customer-success-operations.md), [Data scientist](../roles/data-scientist.md), [CRM administrator](../roles/crm-administrator.md), [RevOps analyst](../roles/revops-analyst.md), [RevOps leader](../roles/revops-leader.md).
- **Segments:** [Enterprise](../segments/enterprise.md), [SMB](../segments/smb.md), [PLG](../segments/plg.md), [API product](../segments/api-product.md), [Services-heavy](../segments/services-heavy.md), [Sensitive data](../segments/sensitive-data.md).
- **Further reading:** [Customer success and retention](../further-reading.md#customer-success-and-retention); [GTM engineering and AI in GTM](../further-reading.md#gtm-engineering-and-ai-in-gtm).

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^glhandoff]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^glonb]: GitLab Handbook, "CSM onboarding", undated.
[^kbcm]: SuccessCOACHING, "Customer success coverage data: the retention reckoning", 2026-07 (secondary read of the KeyBanc and Sapphire survey).
[^thesis]: Sanchez Ramirez, doctoral thesis, chapter on churn prediction, 2026-01-30.
[^dixon]: Dixon, Freeman and Toman, "Stop trying to delight your customers", Harvard Business Review, 2010 (more than 75,000 service customers; vendor-adjacent).
[^lemkin13]: Lemkin, "Customer success managers: hire early and no squishy goals", SaaStr, c. 2013 (practitioner).
[^cz23]: ChurnZero, "2023 customer success leadership study", 2023-10 (vendor survey).
[^hackernoon]: Hackernoon, "Your customer health score is probably astrology", 2026-10-27.
[^tunguz]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^koomen]: Koomen, "Enterprise sales for founders", YC, 2024-07-08.
[^datadogs1]: Datadog, Form S-1, 2019.
[^phhealth]: PostHog Handbook, "Customer health tracking", undated.
[^verna]: Verna, "B2B product-led sales guide", 2023-04-14.
[^phsupport]: PostHog Handbook, "Customer support", undated.
[^revengine]: RevOps Impact, "Forecasting in a usage based world", 2026-01-31.
[^ddog10k]: Datadog, 10-K for 2025.
[^ddog10q]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^decibel]: Decibel, "Selling to developers and the role of technical BDRs", undated.
[^veeva]: Veeva Systems, 10-K for the year ended 2026-01-31, filed 2026-03-20.
[^gdpr]: Regulation (EU) 2016/679 (GDPR), Article 28, 2016.
[^openaifde]: OpenAI, "What FDE means at OpenAI", 2026-10-22.
[^a16zret]: Andreessen Horowitz, "AI retention benchmarks", 2025-09-10.
[^iconiqorg]: ICONIQ, "The modern GTM organization", 2026 (survey of 150+ B2B software GTM leaders).
[^brynjolfsson]: Brynjolfsson, Li and Raymond, "Generative AI at work", 2023 (field study, 5,172 support agents at one firm).
[^finmetrics]: Intercom, "Update to Fin performance metrics", 2026-08-31 (vendor).
[^klarna]: Klarna, "Klarna AI assistant handles two-thirds of customer service chats in its first month", 2024-02-27.
[^steinhoff]: Steinhoff et al., "Unintended consequences of selling B2B digital subscription add-ons for customer onboarding", Journal of the Academy of Marketing Science, 2025 (field study, one B2B SaaS provider; abstract read).
[^ascarza]: Ascarza, "Retention futility: targeting high-risk customers might be ineffective", Journal of Marketing Research, 2018-02.
[^freshworks]: Freshworks, "Customer service benchmark report 2026", 2026 (vendor).
[^glhealth]: GitLab Handbook, "Customer health scoring", undated.
