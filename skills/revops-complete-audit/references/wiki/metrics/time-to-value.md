---
type: Metric
title: "Time to value"
description: "Days from a new customer's start date to the first-value event defined for their product."
status: stable
tags: [onboarding, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.time_to_value
x-revops-synonyms: ["TTV", "time to first value"]
x-revops-hint: "Start at the later of contract start and provisioning complete; stop at a first-value event fixed per product in advance, not go-live. Report the share of the cohort past target without value beside the median."
x-revops-spec: { kind: duration, unit: days, aggregation: percentile, stats: [median, p90], clock: calendar, window: period, cohort: started_in_period, grain: account, excludes: [renewals, expansions, unconverted_trials], splits: [product, segment], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: tunguz, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: onramp, resource: /sources/onramp-2026.md }
  - { id: openaifde, resource: /sources/openai-what-fde-means-2026.md }
  - { id: biopenai, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: tnwfde, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: a16zret, resource: /sources/a16z-ai-retention-2025.md }
  - { id: revcat, resource: /sources/revenuecat-ai-retention.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: elastic10q, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: steinhoff, resource: /sources/steinhoff-et-al-jams-2025-onboarding-addons.md }
x-revops-relations:
  - { rel: measures, to: /areas/onboarding-implementation.md }
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: leading_indicator_of, to: /metrics/gross-revenue-retention.md, note: "failed onboarding is a top cause of churn in practitioner experience; no controlled study" }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "onboarding lead defines first value per product; CS ops reports it" }
---

# Time to value

## Definition

How long a new customer takes to reach first value: the first time they get what they bought the
product for, recorded as an event defined in advance for each product. It is not go-live or the end
of set-up.[^unsourced] One large company records first value when at least 10% of licences are in
use.[^glonb]

## Formula

This is the wiki's working definition:[^unsourced]

- For each new customer: first-value timestamp minus the start date (the later of the contract start
  date and the provisioning-complete date).
- First-value event, fixed per product before measuring:
  - seat subscription: a set share of licences active (10% at one company);[^glonb]
  - workflow product: the first real workflow run end to end;
  - API product: the first production call from the customer's own system;
  - data product: the first delivery loaded and used;
  - usage-priced: a consumption level agreed in the success plan.
- Report the median and the 90th percentile in days, by product type and segment, for customers who
  started in the period.
- Report next to it the share of the cohort that has not reached first value by its target date.
  Without this, customers who never reach value drop out of the median.
- Excluded: renewals, expansions to existing accounts, and trials that never converted.

## When and how it is measured

Monthly, by start-date cohort, from the product event or CRM milestone that marks first value.
The operator's teams reviewed it next to retention, churn, adoption and satisfaction.[^operator]

## Benchmarks

No benchmark from measured data across companies was found. The rows are one company's targets,
opinion, vendor surveys and named cases.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One large seat-based software company | First value at 10% of licences in use, target within 30 days of start | Undated handbook | GitLab[^glonb] | company |
| General | Under 30 days called strong onboarding | 2025, opinion with no data | Tunguz[^tunguz] | practitioner |
| Simpler products | Target under 14 days to first value, onboarding completion above 80%, satisfaction 4.5/5 or more after onboarding | 2026, asserted best-in-class targets, not derived from data | OnRamp[^onramp] | vendor |
| Teams that digitised onboarding | Time to value cut by 25% or more on average | 2026, vendor survey of 161 onboarding and CS leaders | OnRamp[^onramp] | vendor |
| Companies that cut onboarding investment | 57% saw churn rise within six months (a correlation) | Same survey | OnRamp[^onramp] | vendor |
| Simple workflow product vs API product | About a week; longer for an API product the customer must integrate and test | Operator interviews, 2026 | Operator[^operator] | operator |
| Morgan Stanley, via OpenAI | 6–8 weeks of technical set-up plus about 4 months of pilots; about 98% adviser adoption | 2025 press interview | Business Insider[^biopenai] | practitioner |
| One chip maker, via OpenAI | 3–6 months to production, 10+ use cases, about 48% time saved on test generation | 2026, company account | OpenAI[^openaifde] | company |
| AI products | Judge cohorts from month 3, after early "tourists" leave | 2025, investor method note | a16z[^a16zret] | practitioner |
| Consumer AI apps, monthly plans | 57.9% of high-retention apps' subscribers renewed the first time vs 30.2% for low-retention apps | 2026, vendor app data | RevenueCat[^revcat] | vendor |
| Elastic | Users can sign up or download with no sales interaction, so value can start at signup | 10-Q, quarter to 2026-10-31 | Elastic[^elastic10q] | filing |
| Optimizely, told by a YC partner | Some customers had run no test a year later, at renewal | 2024 talk | YC[^koomen] | practitioner |

## What good looks like

- First value is defined per product as an event recorded in the product or CRM, not a CSM's judgement.[^glonb]
- Every new customer has a first-value target date; accounts past it get an extra check-in, as in the operator's practice.[^operator]
- Value is an outcome the customer cares about (production use, adoption, a moved metric), the way OpenAI judges its deployment engineers.[^tnwfde]
- Usage-priced companies tie first value to consumption, because new customers' consumption is the least predictable revenue.[^revengine] Developer products can reach value at signup.[^twilio]
- What was sold is read as an onboarding risk: in one B2B SaaS field study, bundling more add-on services at sale lowered retention during onboarding, and moving those customers to leaner contact channels made it worse.[^steinhoff]

## Pitfalls

- Counting go-live or set-up complete as value makes the number look good while customers don't use the product.[^unsourced]
- The median covers only customers who reached value; always report the share who haven't.[^unsourced]
- One target for every product makes integration products look late; set targets by product type.[^operator]
- The link to churn is practitioner experience, not controlled evidence: failed onboarding is a top churn cause in one investor's view, and a vendor survey links cutting onboarding to rising churn.[^skok][^onramp] The one peer-reviewed B2B study found is about what was sold, not about speed.[^steinhoff]
- Vendor targets such as under 14 days are asserted, not measured; don't present them as benchmarks.[^onramp]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glonb]: GitLab Handbook, "CSM onboarding", undated.
[^tunguz]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^skok]: Skok, "Top two reasons for churn", undated.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^twilio]: Twilio, S-1, 2016-10-07.
[^onramp]: OnRamp, "The state of onboarding 2026", undated (vendor survey of 161 onboarding and CS leaders).
[^openaifde]: OpenAI, "What FDE means at OpenAI", 2026-10-22.
[^biopenai]: Business Insider, interview with an OpenAI executive on its forward-deployed team, 2025-11-28.
[^tnwfde]: TNW, "OpenAI's Colin Jarvis says enterprise AI is stuck on deployment, not models", 2026-09-23.
[^a16zret]: Andreessen Horowitz, "AI retention benchmarks", 2025-09-10.
[^revcat]: RevenueCat, "AI app retention study", 2026-08-18 (vendor).
[^koomen]: Koomen, "Enterprise sales for founders", Y Combinator, 2024-07-08.
[^elastic10q]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^steinhoff]: Steinhoff, Kim, Kanuri and Palmatier, "Unintended consequences of selling B2B digital subscription add-ons for customer onboarding", Journal of the Academy of Marketing Science 53(5), 2025 (abstract read).
