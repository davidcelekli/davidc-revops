---
type: Funnel Area
title: "Product delivery, onboarding and implementation"
description: "Getting a new customer live and to first value: the sales-to-CSM handoff, the kickoff and success plan, the onboarding team, time to onboard and time to first value, and the handoff into ongoing customer success."
status: stable
tags: [funnel-area, onboarding, implementation, customer-success, handoff]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: little-queuing-law, resource: /sources/little-queuing-law.md }
  - { id: gitlab-transition, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glhandoff, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: glcadence, resource: /sources/gitlab-csm-cadence-ebr.md }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: gltechwin, resource: /sources/gitlab-technical-win.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: tunguz, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: phhealth, resource: /sources/posthog-health-tracking.md }
  - { id: decibel, resource: /sources/decibel-technical-bdrs.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: gdpr, resource: /sources/gdpr-art-28.md }
  - { id: gainratio, resource: /sources/gainsight-csm-ratio-2022.md }
  - { id: onramp, resource: /sources/onramp-2026.md }
  - { id: rocketlane, resource: /sources/rocketlane-2025.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: openaifde, resource: /sources/openai-what-fde-means-2026.md }
  - { id: biopenai, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: tnwfde, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: a16zfde, resource: /sources/a16z-services-led-growth.md }
  - { id: a16zret, resource: /sources/a16z-ai-retention-2025.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: elastic10q, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: veeva, resource: /sources/veeva-10k-fy26.md }
  - { id: steinhoff, resource: /sources/steinhoff-et-al-jams-2025-onboarding-addons.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
x-revops-relations:
  - { rel: part_of, to: /stages/delivery-customer-success.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "process, templates and onboarding reporting; the onboarding team or CSMs run the work" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "where onboarding reports to the CRO or RevOps, as in most teams in one vendor survey" }
  - { rel: hands_off_to, to: /areas/customer-success.md, note: "ONB-H01: onboarded customer, success plan, baseline metrics and first-value date" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# Product delivery, onboarding and implementation

## Summary

Onboarding covers everything between a won deal and a customer who is live, getting value and with
an ongoing customer success manager (CSM).

What good looks like:

- **A written handoff, then two calls.** The seller writes a package with goals, technical needs,
  use case and success measures. An internal call follows, then a three-way call that introduces
  the CSM.[^operator] For large deals, one company brings the CSM in before close.[^glhandoff]
- **A success plan at kickoff.** It records the customer's baseline, a dated success measure and a
  first-value milestone. A check-in follows every two to three weeks.[^operator] One company aims to
  engage within 14 days of the start date.[^glonb]
- **First value is a recorded event, not go-live.** For example, one company counts first value at
  10% of licences in use, with a 30-day target.[^glonb] Vendor-stated "best in class" is under 14
  days, a target rather than a measured norm.[^onramp]
- **Duration targets differ by product type.** In the operator's experience a workflow product took
  about a week to onboard. An API product took longer, because the customer's engineers had to build
  and test the integration.[^operator]
- **Keep the purchase simple at the start.** In a field study at a B2B SaaS provider, bundling more
  add-ons at sale lowered retention during onboarding.[^steinhoff]

Top failure modes:

- [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)
- [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md)
- [Contact only at renewal](../failure-modes/contact-only-at-renewal.md), when no cadence is set
  at exit.

Ownership: the onboarding team or CSMs do the work. [Customer success operations](../roles/customer-success-operations.md)
owns the templates, fields and reporting. The reporting line varies. The operator's onboarding team
reported to the VP of customer success.[^operator] In one vendor survey, 57% of onboarding teams
reported to the CRO or RevOps.[^onramp] Where onboarding sits under the CRO or RevOps, the
[RevOps leader](../roles/revops-leader.md) owns it.

Stage: [Delivery and customer success](../stages/delivery-customer-success.md).

## Scope

The sales-to-CSM handoff, kickoff and success plan, the onboarding team, time to onboard, time to
first value, and the exit into ongoing customer success. It starts after
[Closed-won handoff](closed-won-handoff.md) (booking, provisioning, billing, CWH-H05) and ends where
[Customer success](customer-success.md) takes over. Tickets are on [Customer support](customer-support.md).

## Operator view

From the maintainer's interviews about three B2B software companies, called Company A, Company B and Company C here.[^operator]

- **The seller sets expectations during close.** Before signature, the seller told the customer what
  would happen next and what to expect.[^operator]
- **A written handoff package.** The seller prepared a package for the CSM: the customer's goals,
  technical needs, use case, and how success would be measured.[^operator]
- **Two handoff calls.** First an internal call between seller and CSM. Then a call with the seller,
  the CSM and the customer, where the CSM was formally introduced.[^operator]
- **The kickoff call.** The CSM then ran a kickoff covering the customer's current metrics, what
  success means to them, and the cadence to expect: a check-in every two to three weeks on usage and
  progress.[^operator]
- **A dedicated onboarding team.** Onboarding was run by its own team, reporting to the VP of
  customer success. Mid-market and enterprise customers took different lengths of time.[^operator]
- **Time to onboard followed product complexity.** At Company A, onboarding took about a
  week. At Company B it took longer, because the customer's technical team had to wire the product
  into its own systems and test them.[^operator]
- **Onboarding as a lever on support load.** At Company A, the lowest-tier customers
  raised most tickets. Better onboarding and a self-serve knowledge base let them help themselves,
  freeing time for the largest accounts (see [Customer support](customer-support.md)).[^operator]
- **Time to value is a watched metric.** It sat alongside retention, churn, adoption, satisfaction
  and ticket volume in the customer metrics the teams reviewed.[^operator]

## What good looks like by segment

Only segments where practice really differs are listed.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [SMB](../segments/smb.md) | Many small accounts; pooled tech-touch coverage of 100–500 accounts per CSM.[^tunguz] | A knowledge base and better onboarding let low tiers help themselves, in the operator's experience.[^operator] | Low tiers raise most tickets, as the operator saw before onboarding was improved.[^operator] |
| [Mid-market](../segments/mid-market.md) | A named CSM or onboarding specialist; onboarding in days to weeks.[^operator] | Kickoff with a success plan; check-ins every two to three weeks.[^operator] | Customers go quiet after kickoff with no next meeting booked.[^operator] |
| [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md) | Many stakeholders; one large company introduces the CSM before close.[^glhandoff] A YC partner calls treating implementation as the customer's job the biggest founder mistake in enterprise sales.[^koomen] | The handoff covers objectives, stakeholders, risks, services scope and promises.[^glhandoff][^murphy] | The customer repeats to the CSM what it told sales, or promises surface at kickoff.[^murphy] |
| [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md) | Customers onboard themselves before anyone talks to them.[^twilio][^elastic10q] Datadog's professional services are immaterial.[^ddog10q] | A buyer in the user base without a product-qualified account gets hands-on activation from CS, in one practitioner's model.[^verna] | A sales-assisted upgrade restarts onboarding from scratch.[^unsourced] |
| [Usage-based](../segments/usage-based.md) | Revenue follows consumption, so slow onboarding delays revenue; new customers' consumption is the least predictable.[^revengine][^snowflake] | First value is a consumption milestone in the success plan.[^revengine] | Committed credits sit unused months after go-live.[^unsourced] |
| [Seat subscription](../segments/seat-subscription.md) | One company records first value at 10% of licences used.[^glonb] | A dated licence-activation target in the success plan.[^glonb] | Seats bought but not assigned after the first month.[^unsourced] |
| [Services-heavy](../segments/services-heavy.md) | Implementation is a project; at Veeva, services and other revenue were 16% of fiscal 2026 revenue.[^veeva] | Services scope travels in the handoff, and milestones sit in the success plan.[^glhandoff] | Scope discovered after kickoff; the project overruns.[^unsourced] |
| [API product](../segments/api-product.md) | The customer's engineers must integrate and test, so onboarding takes longer.[^operator] | Integration plan, test environment and named customer engineers agreed at kickoff; progress judged by movement toward production use.[^decibel][^operator] | Keys issued, then weeks of silence while the integration stalls.[^unsourced] |
| [Sensitive data](../segments/sensitive-data.md) | Data can't flow until processing terms and controls are in place.[^gdpr] | The data-processing agreement is signed before data moves.[^gdpr] | Onboarding waits on legal or security after kickoff.[^unsourced] |

### Public comparison: GitLab’s pre-sales to post-sales transition

GitLab documents a transition from pre-sales to post-sales so the receiving team can inherit context for the customer engagement.[^gitlab-transition]

**Check to apply.** Sample handoffs for the confirmed outcome, constraints, next milestone and an accepting owner. Validate that post-sale teams can locate the evidence before comparing time to first value.

### Little’s Law for stable queues

The relationship connects long-run average work in the system, average rate and average time in the same system.[^little-queuing-law] Use a stable, consistently bounded population. The equation describes averages and does not predict SLA percentiles.[^little-queuing-law]

**How to apply it.** If an implementation queue is stable, compare mean open projects with throughput times mean elapsed time, using the same start and finish events. When arrivals outrun departures, measure backlog change and age directly. Check on-time accepted starts separately.

### Forecast clearance from verified queue exits

Define the open state and the event that removes an item from it. Shipment, installation,
validation, acceptance and operational closeout can be separate events. Compare them to the
actual status history before using any event count as completion capacity. Reconcile opening
backlog plus inflows minus verified exits to ending backlog. Keep cancellations, reopenings and
other scope changes visible. For a promised clearance date, freeze the opening backlog and
report the share of those same jobs verified closed by the deadline. Report signed starts due
and their on-time acceptance separately. If exit evidence is missing, assign an implementation
owner to reconcile it and give a conditional plan until staffed completion capacity is verified.[^unsourced]

## Practices

### The sales-to-CSM handoff

The handoff decides how much the CSM knows on day one. At one large company the CSM is introduced
while the deal is still in technical evaluation or proposal, before it closes.[^glhandoff] One
consultant argues the same: bringing the CSM in before close avoids surprises.[^murphy] The
operator's sequence had four steps:[^operator]

1. The seller tells the customer, before signature, what happens next.
2. The seller writes a handoff package: goals, technical needs, use case, and how success will be
   measured.
3. An internal handoff call between seller and CSM.
4. A three-way call where the seller introduces the CSM to the customer.

What the package holds, by source:

| Item | Why it matters |
|---|---|
| Objectives and how success will be measured | Becomes the success plan.[^glhandoff] |
| Stakeholders | The champion may leave; losing the champion is one of the two top causes of churn in one investor's view.[^skok][^glhandoff] |
| Risks and open support issues | The CSM starts with known problems, not surprises.[^glhandoff] |
| Services scope and add-ons sold | Onboarding can be planned and staffed.[^glhandoff] A large add-on bundle is itself an onboarding risk.[^steinhoff] |
| Promises made during the sale | The customer arrives knowing what was promised; the CSM should too.[^murphy] |
| Technical needs and use case | Sets the onboarding route and expected time to onboard.[^operator] |

Booking, provisioning and commercial data live on [Closed-won handoff](closed-won-handoff.md)
(CWH-H05). Service levels for handoffs in general live on [Handoffs](../connective/handoffs.md).

**Examples.** In a 2025 vendor survey, 45% of onboarding teams struggled with information scattered
across tools.[^rocketlane] A YC partner tells of Optimizely closing six-figure deals, then finding at
renewal that customers had not run a single test. His lesson is that the vendor owns
implementation.[^koomen] OpenAI's forward-deployed engineers start engagements with a two-day visit
and are measured on reaching production.[^tnwfde]

**What good looks like**

- Every won deal above a set size has a completed handoff package before the internal call.[^operator]
- Success measures, stakeholders, risks, services scope and promises are fields or a template, not
  call notes.[^glhandoff][^murphy]
- The CSM has met the customer before or at close.[^glhandoff][^operator]
- The handoff lives in one system the onboarding team uses.[^rocketlane]

**Common issues, root causes and fixes**

- **Customers repeat themselves:** the package is free text, or missing. Fix: a required template at
  closed won; see [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md).[^murphy]
- **Promises surface at kickoff:** sellers committed to things not in the package. Fix: a promises
  field reviewed on the internal call; see [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md).[^murphy]
- **CSM meets the customer after close:** nobody owns the introduction. Fix: make the introduction a
  required deal step, at evaluation for large deals.[^glhandoff]

**Metrics teams usually watch**

- Handoff package completeness, and days from closed won to the introduction call.[^operator]
- [Time to value](../metrics/time-to-value.md), split by handoff quality.

### The kickoff call and success plan

The kickoff turns the handoff into a plan the customer agrees to. In the operator's practice, the CSM
asked for the customer's current metrics and what success means to them. The CSM then set the
cadence: a check-in every two to three weeks on usage and progress.[^operator] One large company
holds cadence calls weekly during onboarding and at least every two weeks after.[^glcadence]

A success plan is a short written record, agreed with the customer.[^operator] It holds:

- **Baseline:** the customer's current numbers for what they want to improve.
- **Success measures:** the outcome they want, with a target and a date.
- **First-value milestone:** see [Time to value](../metrics/time-to-value.md).
- **Milestones and owners** on both sides, including customer engineers for integrations.
- **Cadence:** how often you meet, and what triggers an extra meeting.

The plan's adoption and engagement inputs later feed the health score; see the
[Customer health score spec](../templates/customer-health-score-spec.md).

**Examples.** OpenAI's forward-deployed engineers are judged on reaching production and moving a real
customer metric, not on usage.[^tnwfde] A YC partner advises not quoting until heavy implementation
needs are understood.[^koomen]

**What good looks like**

- Kickoff within a set number of days of the start date; one company targets 14.[^glonb]
- Every onboarding account has a plan with a baseline, a dated success measure and a first-value
  milestone, agreed by the customer.[^operator]
- The plan names a production or adoption metric the customer cares about.[^tnwfde]

**Common issues, root causes and fixes**

- **Kickoff without success measures:** the CSM runs a product tour instead of asking about outcomes.
  Fix: an agenda that requires baseline and target; see [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md).[^operator]
- **No baseline:** value can't be shown later. Fix: make the baseline a required field.[^operator]
- **Kickoff before access:** provisioning lags. Fix: check provisioning before booking the kickoff;
  see [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md).[^unsourced]

**Metrics teams usually watch**

- Share of onboarding accounts with a complete success plan.[^operator]
- Days from start date to kickoff.[^glonb]

### The onboarding team and who owns the customer

Onboarding can sit with a dedicated team or with the CSM who will keep the account. In the
operator's experience a dedicated onboarding team reported to the VP of customer success.[^operator]
In one vendor survey of 161 onboarding and CS leaders, 69% had a dedicated onboarding function and
57% of onboarding teams reported to the CRO or RevOps.[^onramp] So the reporting line is contested.

| Model | Fits | Watch for |
|---|---|---|
| Dedicated onboarding team, then CSM | Many onboardings at once; specialist set-up skills. The operator worked with this model.[^operator] | A second handoff at the end of onboarding (ONB-H01).[^operator] |
| CSM onboards their own accounts | Fewer customers; relationship matters from day one.[^unsourced] | Onboarding crowding out existing accounts.[^unsourced] |
| Pooled or digital onboarding | SMB and product-led; pooled tech-touch coverage for SMB.[^tunguz] | No human sees a stalled account.[^unsourced] |
| Forward-deployed engineers | AI-native and complex enterprise products.[^a16zfde][^biopenai] | Engineers become permanent services with no exit.[^openaifde] |

Ongoing CSM ratios are on [Customer success](customer-success.md). No source gives onboarding-team
ratios. The nearest figure is load: teams running more than 15 onboardings at once rose from 18% to
31% between 2022 and 2023 in one vendor survey.[^rocketlane] More of that data is on
[Onboarding duration](../metrics/onboarding-duration.md).

**What good looks like**

- Each onboarding account has one named owner in the CRM from kickoff to exit.[^operator]
- The onboarding team's reporting line and its handoff to the ongoing CSM are written down.[^operator]
- Concurrent onboardings per person are tracked.[^rocketlane]
- Whether onboarding is paid is a decision: over half of teams in one vendor survey planned paid
  advanced packages.[^rocketlane]

**Common issues, root causes and fixes**

- **Nobody owns the account between close and the CSM:** ownership moves on the seller's say-so.
  Fix: an owner field that changes at closed won, by rule.[^unsourced]
- **Two handoffs, twice the loss:** onboarding to CSM is informal. Fix: ONB-H01 with its own
  checklist; see [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md).[^operator]

**Metrics teams usually watch**

- Open onboardings per onboarding specialist.[^rocketlane]
- [Onboarding duration](../metrics/onboarding-duration.md), by tier.[^operator]

### Time to onboard, by product complexity

How long onboarding takes depends most on who has to do the work. In the operator's experience, a
workflow product used by business teams onboarded in about a week. An API product took longer,
because the customer's engineers had to wire it into their systems and test it.[^operator]

| Product type | Who does the work | What sets the pace |
|---|---|---|
| Simple workflow product | Business users, guided by the vendor | Training, configuration, data import.[^operator] |
| API product | The customer's engineers | Their capacity, a test environment, security review of the integration.[^operator] |
| Enterprise AI deployment | Vendor engineers with customer teams | Months: about 6–8 weeks of set-up plus 4 months of pilots in one bank.[^biopenai] |

Durations and targets by company are on [Onboarding duration](../metrics/onboarding-duration.md).

For API products, the technical evaluation before close should already show the integration is
feasible. At one company a technical win means the customer's technical stakeholders, security
included, agree the solution fits and is feasible, with a technical champion in place.[^gltechwin]
A technical seller's job is to move developers toward production use, not just to log
activity.[^decibel]

**What good looks like**

- A target duration per product type and tier, written down.[^operator]
- For integration products, the customer's engineers and a test plan are named at kickoff.[^operator]
- Custom work per onboarding falls as it becomes product or tooling. OpenAI reports a fall from
  about 90% to about 50% of each project.[^tnwfde]

**Common issues, root causes and fixes**

- **One target for every product:** API onboardings look late against a workflow target. Fix:
  targets by product type.[^operator]
- **Integration stalls on the customer side:** their engineers weren't committed. Fix: name them in
  the success plan; confirm feasibility before close.[^gltechwin]
- **Security or legal gates found after kickoff.** Fix: make the data-processing agreement a close
  requirement for sensitive-data deals.[^gdpr]

**Metrics teams usually watch**

- [Onboarding duration](../metrics/onboarding-duration.md), by product type and tier.[^operator]
- [Time to provision](../metrics/time-to-provision.md), which comes before it.

### Time to first value

First value is the first time the customer gets what they bought the product for. It is not
go-live.[^glonb] One company records it when at least 10% of licences are in use, with a 30-day
target.[^glonb] Failing to onboard the customer is one of the two top causes of churn in one
investor's experience.[^skok] Under usage pricing, slow first value also delays revenue.[^revengine][^snowflake]

What sets the first-value event differs by product: licences active for seats,[^glonb] a consumption
level for usage pricing,[^revengine] and the first production call for API products.[^decibel] The
definition, formula and all benchmarks are on [Time to value](../metrics/time-to-value.md).

The research is thin. In a field study at one B2B SaaS provider, bundling more add-on services at
sale lowered retention during onboarding. Moving to leaner communication channels made it worse,
and managers point to perceived complexity as the cause.[^steinhoff] So a large bundle at signature
needs more onboarding contact, not less. For AI products, an investor judges cohorts from month 3,
after early "tourists" leave.[^a16zret]

**What good looks like**

- First value is an event the product or CRM records, not a CSM's judgement.[^glonb]
- Every onboarding account has a first-value target date; accounts that miss it get an extra
  meeting.[^operator]
- Time to value is reviewed by product type alongside retention.[^operator]
- Accounts that bought many add-ons get a richer onboarding channel, not a leaner one.[^steinhoff]

**Common issues, root causes and fixes**

- **Go-live counted as value:** the product is on, but nobody uses it. Fix: a use-based first-value
  event; see [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md).[^glonb]
- **Nobody can see first value:** product data doesn't reach the CRM. Fix: send the first-value
  event to the account record.[^unsourced]
- **Value defined by the vendor, not the customer.** Fix: tie the event to the success plan.[^operator]

**Metrics teams usually watch**

- [Time to value](../metrics/time-to-value.md), which the operator's teams watched.[^operator]
- [Product adoption depth](../metrics/product-adoption-depth.md) after onboarding.[^operator]

### The handoff from onboarding into ongoing customer success

When a dedicated team runs onboarding, there is a second handoff, to the ongoing CSM.[^operator] One
company gives no health score until an account has paid for four months, so a newly onboarded
account may have no score at all.[^phhealth] At another, product use carries half of the health
score, so onboarding outcomes feed it directly.[^glhealth] OpenAI's deployment team aims to make
customers no longer need its engineers for that class of problem, an explicit exit goal.[^openaifde]

**What good looks like**

- Onboarding exits on criteria (first value reached, success plan agreed, owners named), not on a
  date.[^glonb][^operator]
- The exit note records progress against the plan, open risks and tickets, and the next
  meeting.[^glhandoff][^operator]
- The exit note gives the CSM onboarding signals to use until the account has a health
  score.[^phhealth]
- In one vendor survey, 62% of CS leaders lacked real-time visibility into customer progress; the
  exit note closes that gap.[^onramp]

**Common issues, root causes and fixes**

- **The CSM starts blind:** notes stay in the onboarding team's tool. Fix: an exit template on the
  account; see [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md).[^glhandoff]
- **Silence after onboarding:** no cadence set. Fix: book the first ongoing check-in before exit; see
  [Contact only at renewal](../failure-modes/contact-only-at-renewal.md).[^operator]

**Metrics teams usually watch**

- Early churn or downgrade among recently onboarded accounts; see
  [Gross revenue retention](../metrics/gross-revenue-retention.md).[^skok]

## Metrics

- [Time to value](../metrics/time-to-value.md): whether customers reach what they bought the product for, and how fast.
- [Onboarding duration](../metrics/onboarding-duration.md): how long onboarding takes, by product type and tier.
- [Time to provision](../metrics/time-to-provision.md): access comes before onboarding can start.
- [Product adoption depth](../metrics/product-adoption-depth.md): whether onboarding led to use beyond the first use case.
- [Gross revenue retention](../metrics/gross-revenue-retention.md): early churn shows onboarding that failed.

## Failure modes

- [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md): the CSM starts without the goals, promises and stakeholders sales collected.
- [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md): onboarding ends with no agreed measure of value.
- [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md): the customer can't start because access is late.
- [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md): promises outside the paper surface during onboarding.
- [Contact only at renewal](../failure-modes/contact-only-at-renewal.md): no cadence set when onboarding ends.

## Auditor questions

- **ONB-Q01** When a deal closes, what does the CSM receive from the seller, and where is it stored?
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
  - Follow-up: if "we have a call", ask ONB-Q02.
- **ONB-Q02** When does the CSM first meet the customer: before close, at an introduction call, or at kickoff?
  - Ask if: [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md), [Services-heavy](../segments/services-heavy.md)
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- **ONB-Q03** How does the CSM learn what the seller promised, beyond the contract?
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md), [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **ONB-Q04** What happens in the kickoff call? Show me the success plan for your last three new customers.
  - Listen for: [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)
  - Follow-up: if there's no baseline or dated target, ask ONB-Q06.
- **ONB-Q05** Who owns a new customer between close and the end of onboarding, and how does that show in the CRM?
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- **ONB-Q06** How do you define first value for each product, and how do you know when a customer reaches it?
  - Listen for: [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)
- **ONB-Q07** How long does onboarding take, by product and tier, and which onboardings are past target now?
  - Listen for: [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md), [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md)
- **ONB-Q08** For integration products, who on the customer side builds and tests the integration, and when is that agreed?
  - Ask if: [API product](../segments/api-product.md), [Data product](../segments/data-product.md), [Software platform](../segments/software-platform.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)
- **ONB-Q09** What has to be true for onboarding to end, and what does the ongoing CSM receive?
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md), [Contact only at renewal](../failure-modes/contact-only-at-renewal.md)
- **ONB-Q10** For customers that arrive through self-serve or a partner, who onboards them and what do you see of their progress?
  - Ask if: [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md), [Partner channel](../segments/partner-channel.md), [Marketplace](../segments/marketplace.md)
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md), [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)
- **ONB-Q11** What has to be in place before a customer's data can flow into the product, and when is it arranged?
  - Ask if: [Sensitive data](../segments/sensitive-data.md), [Enterprise](../segments/enterprise.md)
  - Listen for: [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)
- **ONB-Q12** How many add-ons or modules does a typical new customer buy at signature, and does onboarding change when the bundle is large?
  - Listen for: [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)

## Maturity rubric

| Level | What an auditor can observe |
|---|---|
| 0 | No defined onboarding. The seller emails the CSM, or nobody. Customers ask who to talk to.[^unsourced] |
| 1 | A kickoff happens, but the handoff is a call or chat message. No success plan, no first-value definition.[^unsourced] |
| 2 | A handoff template exists and is mostly filled in. Kickoffs follow an agenda; some accounts have success plans. Onboarding duration is known roughly.[^operator] |
| 3 | The CSM is introduced before or at close. Every account has a success plan with a baseline and dated target. First value is defined per product and measured; targets differ by product type.[^glhandoff][^glonb][^operator] |
| 4 | First-value events flow from the product into the CRM. Onboarding exits on criteria and passes signals into health tracking. Time to value is reviewed against retention by segment.[^glhealth][^phhealth][^operator] |

## Handoffs

- **ONB-H01** Onboarding to ongoing customer success: the onboarding exit.
  - Direction: onboarding team → the ongoing CSM, in [Customer success](customer-success.md).
  - Trigger: exit criteria met: first value reached, success plan agreed.[^glonb][^operator]
  - Owner: the onboarding lead; the receiving CSM accepts.[^operator]
  - Data that must travel: the success plan with progress, baseline metrics, first-value date, stakeholders and changes since close, open risks and tickets, the agreed cadence.[^glhandoff][^operator]
  - Service level: the ongoing CSM holds a first check-in within one cadence cycle (two to three weeks in the operator's practice).[^operator]
  - Failure signal: the CSM asks the customer for goals already recorded; accounts in ongoing CS with no first-value date.[^murphy]
- **ONB-H02** Onboarding to support: the customer's set-up.
  - Direction: onboarding → [Customer support](customer-support.md).
  - Trigger: the customer goes live.[^unsourced]
  - Owner: the onboarding lead.[^unsourced]
  - Data that must travel: tier and support entitlement, configuration or integration details, known issues, support contacts.[^glhandoff]
  - Service level: at go-live, before the first ticket can arrive.[^unsourced]
  - Failure signal: early set-up tickets that onboarding should have covered; better onboarding cut such tickets from low tiers in the operator's experience.[^operator]
- **ONB-H03** Onboarding to product or engineering: blockers and gaps.
  - Direction: onboarding → product or engineering.
  - Trigger: an onboarding is blocked by a product defect or missing feature.[^unsourced]
  - Owner: the onboarding lead raises it; product decides.[^unsourced]
  - Data that must travel: the account, its value, the blocker, the success measure it threatens, any promise made during the sale.[^murphy]
  - Service level: triaged within the onboarding cadence.[^unsourced]
  - Failure signal: onboardings past target for the same product reason.[^unsourced]

## Evidence gaps

- No published benchmark for time to value or onboarding duration was found. GitLab's 14, 30 and 45
  day figures are one company's targets. The under-30-days figure is an investor's opinion, and
  OnRamp's under-14-days figure is a vendor's asserted target.[^glonb][^tunguz][^onramp]
- Apart from one field study on add-on bundling, no peer-reviewed B2B evidence links early usage or
  onboarding quality to retention.[^steinhoff] That study was read from its abstract only.
- Enterprise AI deployment times come from one AI lab's own accounts and press interviews.[^openaifde][^biopenai][^tnwfde]
- The difference between integration and workflow products rests on operator experience only.[^operator]
- No source gives onboarding-team staffing ratios, as opposed to ongoing CSM ratios.[^gainratio][^rocketlane]
- No source tests whether CSM involvement before close improves retention.[^glhandoff][^murphy]
- No source covers partner-led, marketplace or physical-product onboarding, so those segments are left
  out of the table.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glhandoff]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^glonb]: GitLab Handbook, "CSM onboarding", undated.
[^glcadence]: GitLab Handbook, "Cadence calls and executive business reviews", undated.
[^glhealth]: GitLab Handbook, "Customer health scoring", undated.
[^gltechwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^murphy]: Murphy, "The handoff is where CS goes to die", Sixteen Ventures, 2026-03-23.
[^tunguz]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^skok]: Skok, "Top two reasons for churn", undated.
[^phhealth]: PostHog Handbook, "Customer health tracking", undated.
[^decibel]: Decibel, "Selling to developers and the role of technical BDRs", undated.
[^twilio]: Twilio, S-1, 2016-10-07.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^gdpr]: GDPR, Article 28 (processor), 2016.
[^gainratio]: Mehta and Reddy, "What is the right CSM to customer ratio?", Gainsight, 2022-07-29.
[^onramp]: OnRamp, "The state of onboarding 2026", undated (vendor survey of 161 onboarding and CS leaders).
[^rocketlane]: Rocketlane, "Top 5 trends from the 2025 State of Customer Onboarding report", 2026-11-24 (vendor).
[^koomen]: Koomen, "Enterprise sales for founders", Y Combinator, 2024-07-08.
[^openaifde]: OpenAI, "What FDE means at OpenAI", 2026-10-22.
[^biopenai]: Business Insider, interview with an OpenAI executive on its forward-deployed team, 2025-11-28.
[^tnwfde]: TNW, "OpenAI's Colin Jarvis says enterprise AI is stuck on deployment, not models", 2026-09-23.
[^a16zfde]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^a16zret]: Andreessen Horowitz, "AI retention benchmarks", 2025-09-10.
[^ddog10q]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^elastic10q]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^veeva]: Veeva Systems, 10-K for fiscal 2026, filed 2026-03-20.
[^steinhoff]: Steinhoff et al., "Unintended consequences of selling B2B digital subscription add-ons for customer onboarding", Journal of the Academy of Marketing Science, 2025 (field study, one B2B SaaS provider; abstract read).
[^verna]: Verna, product-led sales guide, 2023.

[^gitlab-transition]: GitLab Handbook, Pre-sales and post-sales transition.

[^little-queuing-law]: John D. C. Little’s Operations Research paper.
