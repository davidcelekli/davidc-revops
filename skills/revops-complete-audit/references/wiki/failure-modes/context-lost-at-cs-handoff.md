---
type: Failure Mode
title: "Context lost at the CS handoff"
description: "The customer success manager starts without the goals, success measures, stakeholders, risks and promises the seller collected, so the customer repeats themselves and onboarding starts from scratch."
status: stable
tags: [onboarding, customer-success, handoff]
x-revops-severity: high
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glhandoff, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: glrhythm, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: ipass, resource: /sources/starmer-ipass-nejm-2014.md }
  - { id: steinhoff, resource: /sources/steinhoff-et-al-jams-2025-onboarding-addons.md }
  - { id: rocketlane, resource: /sources/rocketlane-2025.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/onboarding-implementation.md }
  - { rel: occurs_in, to: /areas/closed-won-handoff.md }
  - { rel: occurs_in, to: /connective/handoffs.md }
  - { rel: signalled_by, to: /metrics/time-to-value.md }
  - { rel: signalled_by, to: /metrics/onboarding-duration.md }
  - { rel: fix_verified_by, to: /metrics/time-to-value.md }
  - { rel: causes, to: /failure-modes/onboarding-without-success-criteria.md, note: "the success measures agreed in the sale never reach the kickoff" }
---

# Context lost at the CS handoff

## What happens

The seller knows why the customer bought, who matters, what was promised and how the customer will
judge success. Little of it reaches the customer success manager (CSM). The customer repeats
themselves, onboarding aims at the wrong outcome, and promises surface late.[^murphy] It can happen
twice where a separate onboarding team hands over to an ongoing CSM, as in the operator's
experience.[^operator] In one vendor survey, 45% of onboarding teams struggled with information
scattered across tools.[^rocketlane]

Failing to onboard the customer and losing the champion are the two top churn causes in one
investor's experience; both get harder when the handoff loses goals and stakeholders.[^skok] What
was sold matters too: in one B2B SaaS field study, bundling more add-ons at sale lowered retention
during onboarding, so the bundle belongs in the handoff as a risk.[^steinhoff]

## Signal

- Customers repeating to the CSM what they told sales.[^murphy]
- Slow adoption after go-live, and renewals at risk early in the term.[^murphy]
- Promises discovered at kickoff or at renewal.[^murphy]
- Won deals with no handoff record, or a free-text note only.[^unsourced]

## How to check

- Ask ONB-Q01, ONB-Q03 and ONB-Q09 on [Onboarding and implementation](../areas/onboarding-implementation.md).
- Pull the last ten won deals and check whether success measures, stakeholders, risks, services scope and promises are recorded where the CSM can see them.[^glhandoff]
- Ask a CSM what one recent customer bought the product to achieve, without looking it up.

## Fix

- A required handoff template at closed won: objectives and how success will be measured, stakeholders, risks, services scope, open support issues, promises, technical needs and use case.[^glhandoff][^operator]
- Bring the CSM in before close for larger deals, during evaluation or proposal.[^glhandoff][^murphy]
- An internal seller-CSM call once the template is complete, then a three-way introduction with the customer (operator practice).[^operator]
- Use the same structure for the onboarding-to-CSM exit (ONB-H01). In hospitals, a standard written-and-verbal handoff structure cut medical errors by 23% without lengthening handoffs, an analogy for why a fixed template works.[^ipass]
- Owner: the head of customer success, with RevOps building the template and the closed-won rule.[^unsourced]
- Common snag: sellers fill the template with one line to get past the rule. Have the CSM accept or return the handoff, and report returns.[^unsourced]

## How to verify the fix

Handoff completeness on won deals stays near full for a quarter, [Time to value](../metrics/time-to-value.md)
stops varying with the seller who closed the deal, and customers report fewer repeated questions at kickoff.[^murphy]

## What good looks like

- The record holds objectives and success measures, stakeholders, risks, services scope and open issues.[^glhandoff]
- The customer arrives knowing what was promised and what the first 30 days look like.[^murphy]
- The CSM engages the customer within a target window; one company targets 14 days from the start date.[^glonb]
- The extended account team reviews the account together each quarter from one shared view, as GitLab does.[^glrhythm]

## Varies by segment

- **Enterprise and complex deals:** worst with many stakeholders and promises; bring the CSM in before close.[^glhandoff] Leaving implementation to the customer can mean, as at Optimizely, customers who never used the product by renewal.[^koomen]
- **API and data products:** add technical contacts and integration needs, in the operator's experience.[^operator]
- **Product-led and self-serve:** the risk moves to upgrades, where an account that grew without a seller has no handoff at all.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glhandoff]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^murphy]: Murphy, "The handoff is where CS goes to die", Sixteen Ventures, 2026-03-23.
[^skok]: Skok, "Top two reasons for churn", undated.
[^glonb]: GitLab Handbook, "CSM onboarding", undated.
[^koomen]: Koomen, "Enterprise sales for founders", YC Library, 2024-07-08.
[^glrhythm]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas only).
[^ipass]: Starmer et al. (I-PASS Study Group), "Changes in medical errors after implementation of a handoff program", New England Journal of Medicine, 2014-11 (clinical analogy).
[^steinhoff]: Steinhoff, Kim, Kanuri and Palmatier, "Unintended consequences of selling B2B digital subscription add-ons for customer onboarding", Journal of the Academy of Marketing Science 53(5), 2025 (abstract read).
[^rocketlane]: Rocketlane, "Top 5 trends from the 2025 State of Customer Onboarding report", 2026-11-24 (vendor).
