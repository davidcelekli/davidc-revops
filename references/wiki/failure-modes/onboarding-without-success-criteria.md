---
type: Failure Mode
title: "Onboarding without success criteria"
description: "Onboarding runs with no agreed baseline, success measure or first-value milestone, so nobody can tell whether the customer got value or when onboarding is done."
status: stable
tags: [onboarding, customer-success]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: glhandoff, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: glcadence, resource: /sources/gitlab-csm-cadence-ebr.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: tunguz, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: tnwfde, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: steinhoff, resource: /sources/steinhoff-et-al-jams-2025-onboarding-addons.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/onboarding-implementation.md }
  - { rel: signalled_by, to: /metrics/time-to-value.md }
  - { rel: signalled_by, to: /metrics/onboarding-duration.md }
  - { rel: fix_verified_by, to: /metrics/time-to-value.md }
  - { rel: fix_verified_by, to: /metrics/onboarding-duration.md }
---

# Onboarding without success criteria

## What happens

The kickoff is a product tour. Nobody records the customer's current numbers or what success means
to them, and first value is never defined. Onboarding ends when set-up tasks are done or a date
passes, whether or not the customer gets value, and value can't be shown at a business review or
renewal because there is no baseline.[^operator] A YC partner tells the extreme case: Optimizely
found at renewal that customers had not run a single test.[^koomen] Failing to onboard the customer is
one of the two top churn causes in one investor's experience.[^skok]

Complex purchases raise the stakes. In a field study at one B2B SaaS provider, bundling more add-on
services at sale lowered retention during onboarding, and leaner contact channels made it worse;
managers pointed to perceived complexity.[^steinhoff]

## Signal

- Success plans missing, or without a baseline or a dated target.[^operator]
- No first-value date on onboarded accounts, so [Time to value](../metrics/time-to-value.md) can't be computed.

## How to check

- Ask ONB-Q04, ONB-Q06 and ONB-Q07 on [Onboarding and implementation](../areas/onboarding-implementation.md).
- Open the success plans of the last five new customers and check for a baseline, a dated success measure and a first-value milestone.[^operator]

## Fix

- Carry the success measures from the handoff into the kickoff: the seller records how success will be measured, and the CSM confirms it with the customer.[^glhandoff][^operator]
- A kickoff agenda that asks for the customer's current metrics, what success means to them, and the cadence they can expect (operator practice).[^operator]
- Define first value per product as a recorded event, for example a share of licences in use, as one company does at 10%.[^glonb] Prefer an outcome the customer cares about, the way OpenAI judges its deployment engineers on production use and a moved metric.[^tnwfde]
- End onboarding on criteria (first value reached, plan agreed), not dates.[^unsourced]
- Review the plan at every cadence call; one company meets weekly during onboarding.[^glcadence]
- Where the deal bundled many add-ons, plan a richer, more personal onboarding, not a leaner one.[^steinhoff]
- Owner: the head of onboarding or customer success; RevOps adds the fields and the first-value event.[^unsourced]
- Common snag: success measures written by the CSM, not agreed by the customer. Ask the customer to confirm the plan in writing.[^unsourced]

## How to verify the fix

Every account entering onboarding after the change has a success plan with baseline and target;
time to value can be reported by product and segment, and the share reaching first value on time
rises; [Onboarding duration](../metrics/onboarding-duration.md) is measured to an exit event.

## What good looks like

- Every onboarding account has a written success plan with a baseline, a dated success measure and a first-value milestone.[^operator]
- One company's targets: first value within 30 days and onboarding complete within 45.[^glonb]
- The plan is revisited at each cadence call and handed to the ongoing CSM at exit.[^glcadence]

## Varies by segment

- **Seat-priced:** measure licence activation.[^glonb]
- **Usage-priced:** set a consumption milestone, because new customers' consumption is the least predictable; missing it also delays revenue.[^revengine]
- **Tech-touch SMB and product-led:** plans are templated and criteria are product events, so the failure shows as unmeasured activation.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glonb]: GitLab Handbook, "CSM onboarding", undated.
[^glhandoff]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^glcadence]: GitLab Handbook, "Cadence calls and executive business reviews", undated.
[^skok]: Skok, "Top two reasons for churn", undated.
[^tunguz]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^koomen]: Koomen, "Enterprise sales for founders", Y Combinator, 2024-07-08.
[^tnwfde]: TNW, "OpenAI's Colin Jarvis says enterprise AI is stuck on deployment, not models", 2026-09-23.
[^steinhoff]: Steinhoff, Kim, Kanuri and Palmatier, "Unintended consequences of selling B2B digital subscription add-ons for customer onboarding", Journal of the Academy of Marketing Science 53(5), 2025 (abstract read).
