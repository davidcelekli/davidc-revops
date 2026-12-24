---
type: Funnel Area
title: "Customer success"
description: "Driving adoption and outcomes, and spotting risk and expansion early."
status: stable
tags: [funnel-area, customer-success, health-score, retention, expansion]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: bowtie, resource: /sources/wbd-spiced-and-bowtie.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: glcadence, resource: /sources/gitlab-csm-cadence-ebr.md }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: glrenew, resource: /sources/gitlab-csm-renewals.md }
  - { id: gltrans, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: glcomm, resource: /sources/gitlab-commercial-enablement.md }
  - { id: phhealth, resource: /sources/posthog-health-tracking.md }
  - { id: phsales, resource: /sources/posthog-sales-handbook.md }
  - { id: thesis, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: tunguz, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: gsratio, resource: /sources/gainsight-csm-ratio-2022.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: cz23, resource: /sources/churnzero-cs-leadership-2023.md }
  - { id: benchmarkit, resource: /sources/benchmarkit-2025.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: a16zcomp, resource: /sources/a16z-usage-based-comp-2024.md }
  - { id: poyar, resource: /sources/poyar-usage-comp-2021.md }
  - { id: meddiccnrr, resource: /sources/meddicc-nrr-use-case.md }
  - { id: waw, resource: /sources/worldatwork-plug-the-leak-2026.md }
  - { id: pocus, resource: /sources/pocus-poyar-pls-2023.md }
  - { id: mehta, resource: /sources/saastr-mehta-cs-2025.md }
  - { id: kbcm, resource: /sources/successcoaching-kbcm-coverage.md }
  - { id: hackernoon, resource: /sources/hackernoon-health-score.md }
  - { id: bain, resource: /sources/bain-cs-crossroads.md }
  - { id: intercomcs, resource: /sources/intercom-cs-transformation-2026.md }
  - { id: iconiqteams, resource: /sources/saastr-iconiq-state-of-software-2025.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: cfltcall, resource: /sources/cflt-q3-2025-call.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: a16zret, resource: /sources/a16z-ai-retention-2025.md }
  - { id: a16zfde, resource: /sources/a16z-services-led-growth.md }
  - { id: openaifde, resource: /sources/openai-what-fde-means-2026.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: neslin, resource: /sources/neslin-et-al-defection-detection-2006.md }
  - { id: ascarza, resource: /sources/ascarza-retention-futility-2018.md }
  - { id: berner, resource: /sources/firstround-berner-cs-2024.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
  - { id: vpcs, resource: /sources/saastr-vp-cs-quotas.md }
  - { id: tunguzcomp, resource: /sources/tunguz-csm-comp-2015.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
x-revops-relations:
  - { rel: part_of, to: /stages/delivery-customer-success.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "health score, tiers, cadence reporting and coverage planning; CSMs and the CS leader run the work" }
  - { rel: owned_by, to: /roles/data-scientist.md, note: "health-score calibration where a data team exists; otherwise a RevOps analyst" }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md }
  - { rel: reviewed_in, to: /connective/revenue-forecasting.md }
  - { rel: hands_off_to, to: /areas/renewals-expansion.md, note: "CSM-H01, CSM-H03: renewal readiness, risk and churn records" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# Customer success

## Summary

Customer success (CS) keeps customers using the product between the end of onboarding and the
renewal, and finds risk and growth early.

What good looks like:

- **Regular contact by tier, plus risk triggers.** The operator's teams ran near-weekly check-ins
  for high-touch accounts and about every three weeks at another. A fall in usage or health
  triggered an extra call.[^operator] Their summary: the secret to renewals is regular contact, not
  waiting for the renewal date.[^operator]
- **A health score built for the business model and tested against churn.** Inputs differed by
  company, and weights were checked against actual churn.[^operator] Usage is not automatically
  predictive: in one study it raised a churn model's accuracy only from 0.592 to 0.604
  (0.5 is a coin toss).[^thesis] Judge save plays by whether they change outcomes, because the
  riskiest customers are not always the best targets.[^ascarza] Use the
  [Customer health score spec](../templates/customer-health-score-spec.md).
- **Coverage sized from cadence.** Survey medians are about 10.5 accounts per CSM in enterprise,
  35 in mid-market and 110 in SMB.[^kbcm]
- **Written ownership lanes.** In the operator's model, CSMs owned renewal, upsell and expansion,
  and sales owned net-new only.[^operator] The renewal-ownership rule itself lives on
  [Renewals and expansion](renewals-expansion.md).
- **Judged on retained revenue.** One investor says to measure CS on renewal rate and total
  revenue from managed customers.[^lemkin13]

Top failure modes:

- [Health score never tested against churn](../failure-modes/health-score-not-validated.md)
- [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md)
- [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md)
- [Churn not classified](../failure-modes/churn-not-classified.md)

Ownership: CSMs and the CS leader run the work. [Customer success operations](../roles/customer-success-operations.md)
owns tiers, the score, cadence reporting and coverage plans. A
[data scientist](../roles/data-scientist.md) or RevOps analyst often runs calibration.

Stage: [Delivery and customer success](../stages/delivery-customer-success.md).

## Scope

Health scores, check-in cadence, business reviews, CSM coverage, and expansion discovery between the
end of onboarding and the renewal. The sales handoff and kickoff are on
[Onboarding and implementation](onboarding-implementation.md). Renewal opportunities, renewal
ownership, forecasting and churn classification are on [Renewals and expansion](renewals-expansion.md).
Tickets are on [Customer support](customer-support.md).

## Operator view

From the maintainer's interviews about three B2B software companies, called Company A, Company B and Company C here.[^operator]

- **Handoff into CS:** the seller prepared a handoff package (goals, technical needs, use case and
  how success would be measured), held an internal call with the CSM, then introduced the CSM to
  the client. The CSM's kickoff covered the client's current metrics, what success meant to them
  and the check-in cadence to expect.[^operator]
- **Health scores differed by company:**[^operator]
  - Company C used product usage, adoption depth (number of integrations and
    number of products used) and engagement.[^operator]
  - Company A used usage, the share of the client's intended users active in the
    product, the share of accounts connected through partner integrations, and engagement.[^operator]
  - Company B used usage, engagement, number of use cases, willingness to recommend, the
    client's own business health and the number of relationships held inside the client.[^operator]
  - At each, scores and weights were calibrated and checked against actual churn.[^operator]
- **Cadence:** near-weekly high-touch check-ins at Company A; about every three
  weeks at Company B. Falling usage or health triggered extra check-ins.[^operator]
- **Renewals:** work started 120 days before the renewal date, earlier for riskier accounts.
  The CSM owned it; in larger companies a renewals team next to RevOps did. "The secret" was
  regular contact, not waiting for the renewal.[^operator]
- **Clear lanes:** CSMs owned all upsell, expansion and renewal; sales owned only net-new. The
  regular CSM conversations surfaced new needs and use cases, which started upsell and
  expansion conversations.[^operator]
- **Usage pricing:** higher consumption, overage and faster burn-down of prepaid credits made an
  early renewal with a higher credit limit or bigger commitment more likely.[^operator]
- **Metrics watched:** gross and net revenue retention, logo churn, time to value, adoption,
  satisfaction or recommend scores, and ticket volume.[^operator]

## What good looks like by segment

Only segments where practice really differs are listed. Coverage figures are in "Coverage ratios"
below.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | Founders or a first CSM cover every account. One investor says hire the first CSM once there is one large or a few mid-size customers.[^lemkin13] One CS leader says start with one or two.[^berner] | CS owns renewals at most companies under $5M revenue in one vendor survey.[^cz23] | Too few renewals to test a score, but a weighted formula is built anyway; review each churned account instead.[^hackernoon] |
| [SMB](../segments/smb.md) | Pooled, tech-touch coverage.[^tunguz] | Automated email and in-product contact, with a human called in by risk triggers.[^tunguz] | Named CSMs assigned to small accounts they can never call.[^tunguz] |
| [Mid-market](../segments/mid-market.md) | Reviews twice a year in one investor's rules of thumb.[^tunguz] | A tiered cadence such as every two to three weeks, plus risk-triggered calls.[^operator] | The same cadence for every account.[^tunguz] |
| [Enterprise](../segments/enterprise.md) | Few accounts per CSM; quarterly reviews.[^tunguz] | Near-weekly contact, several relationships per account, a quarterly executive review.[^operator][^tunguz] | One relationship per account; the champion leaves and nobody knows.[^skok] |
| [PLG](../segments/plg.md) | Usage is visible in the product; one product-led company scores health on engagement and stickiness.[^phhealth] | Product signals, grouped by account, decide when a human joins.[^pocus][^phsales] Where a buyer is in the user base but the account isn't product-qualified, CS runs hands-on activation.[^verna] | Large self-serve accounts with no owner.[^unsourced] |
| [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md) | Revenue follows consumption. Datadog credits its net retention to usage growth at existing customers, and MongoDB its growth to consumption by large customers.[^ddog10k][^mongodb] | Usage trends drive check-ins and expansion forecasts, not open opportunities.[^revengine][^operator] | Overage grows but nobody proposes a bigger commitment.[^operator] |
| [API product](../segments/api-product.md), [Software platform](../segments/software-platform.md) | Adoption is keys, products called and use cases.[^operator] Datadog reports 61% of customers on four or more products.[^ddog10q] | Health includes use cases live, products in use, and both technical and business contacts.[^operator] | A customer uses one module and is scored healthy.[^operator] |
| [Complex deal](../segments/complex-deal.md) | Several buyers and promises made during the sale.[^murphy] | The success measures from the sale are checked at each review.[^murphy][^gltrans] | Reviews report activity, not the outcomes the customer bought for.[^meddiccnrr] |

### Public comparison: Winning by Design’s Bowtie and SPICED

Winning by Design uses the Bowtie to describe a recurring revenue lifecycle through adoption, retention and expansion, and SPICED to structure customer discovery around context, impact and the buying decision.[^bowtie]

**Check to apply.** Carry buyer outcomes from discovery into onboarding and review them during renewal planning. Check customer outcomes separately from adoption volume. This is an author-described framework.

## Practices

### Health score inputs by business model

A health score is a number or colour band that estimates how likely a customer is to renew and
grow. It decides where CSMs spend time, so its inputs should reflect how customers in this business
get value.[^operator] The spec to fill in is the [Customer health score spec](../templates/customer-health-score-spec.md).

| Input | What it captures | Where it matters most |
|---|---|---|
| Product usage | How much the customer uses the product | Every software model; it is the revenue itself under usage pricing[^snowflake] |
| [Adoption depth](../metrics/product-adoption-depth.md) | Licences active, products used, API keys, use cases, integrations | Platforms, API and workflow products[^operator] |
| Engagement | Meetings attended, replies, training | High-touch tiers[^operator][^glhealth] |
| Relationships | Contacts held inside the client; whether the champion is still there | Enterprise; losing the champion is a top churn cause in one investor's view[^skok][^operator] |
| Client business health | Whether the customer's own business is growing, shrinking or changing owner | Clients exposed to their own market[^operator] |
| Willingness to recommend | A survey score such as NPS | Contested: the operator used it; one investor says NPS is of little use for CS[^operator][^lemkin13] |
| Outcomes and risks | Goals met, CSM sentiment, open risks, support tickets | Common in sales-led scores[^glhealth] |

Public examples: GitLab weights product use 50% and risk 25%, and scores more than 15 tickets a month
red.[^glhealth] PostHog scores 0–10 on engagement and stickiness, only after four paid
months.[^phhealth] Neither shows its score predicts churn.

**What good looks like**

- Each input has a written definition tied to how customers in this model get value.[^operator]
- The CSM's own risk view is a separate field, not hidden inside the formula.[^glhealth]
- New accounts are scored against onboarding goals until they have enough history.[^phhealth][^glonb]

**Common issues, root causes and fixes**

- **Generic inputs copied from a template.** Fix: start from what churned customers stopped doing;
  see [Health score never tested against churn](../failure-modes/health-score-not-validated.md).[^hackernoon]
- **Logins counted as adoption.** Fix: count actions tied to the use case, and depth across
  products; see [Product adoption depth](../metrics/product-adoption-depth.md).[^operator]
- **No relationship data.** Fix: count active contacts by role, and flag when the champion leaves.[^skok]

**Metrics teams usually watch**

- [Product adoption depth](../metrics/product-adoption-depth.md) and [Health score churn lift](../metrics/health-score-churn-lift.md).[^operator]

### Calibrating the health score against churn

A score is only useful if red accounts churn more than green ones. Calibration tests that and
adjusts inputs and weights until the score separates the two; the operator's teams did this against
actual churn.[^operator] The method is in the [Customer health score spec](../templates/customer-health-score-spec.md):
score monthly snapshots, not today's score,[^hackernoon] group renewals by due date rather than close
date,[^gainsight] compare [lift](../metrics/health-score-churn-lift.md) and AUC (0.5 is a coin toss)
with a one-line "usage dropped" rule,[^hackernoon] and leave unavoidable churn out.[^operator]

**What the research says.**

- **Usage may add little.** In a doctoral study of 3,959 annual subscriptions at one software
  vendor, usage data raised a churn model's AUC only from 0.592 to 0.604.[^thesis]
- **Method matters in money.** In a churn-modelling tournament on wireless-carrier data, accuracy
  differences between methods changed a retention campaign's profit by hundreds of thousands of
  dollars. Models lost little accuracy three months after calibration, which supports scheduled
  recalibration rather than constant change.[^neslin] This is a consumer analogy.
- **Risk is not the same as response.** In two field experiments, targeting customers by their
  predicted response to a save offer beat targeting the highest-risk customers.[^ascarza] So use
  the score to find accounts, but judge each save playbook against a holdout group that did not
  get it.

Benchmarks and the practitioner simulation are on [Health score churn lift](../metrics/health-score-churn-lift.md).
Neither GitLab nor PostHog publishes a validation figure for its score.[^glhealth][^phhealth][^unsourced]

**What good looks like**

- Score snapshots exist for at least four past quarters.[^hackernoon]
- Lift, missed churn and false alarms are reported at least once a year, and every weight change
  cites a test.[^operator][^neslin]
- The score beats a one-line usage rule; an AUC around 0.7 or more is the practitioner bar.[^hackernoon]
- Save playbooks are judged against a holdout, not by whether red accounts were contacted.[^ascarza]

**Common issues, root causes and fixes**

- **Weights never revisited.** Fix: a scheduled calibration owned by CS operations or RevOps; the
  wiki suggests yearly.[^neslin]
- **No history to test.** Fix: snapshot monthly from now on.[^hackernoon]
- **Churn reasons not recorded.** Fix: a required churn type and reason; see
  [Churn not classified](../failure-modes/churn-not-classified.md).[^operator]
- **Score looks predictive because CSMs already knew.** Fix: test with and without CSM
  sentiment.[^glhealth][^unsourced]

**Metrics teams usually watch**

- [Health score churn lift](../metrics/health-score-churn-lift.md), with missed churn and false alarms.[^hackernoon]
- [Gross revenue retention](../metrics/gross-revenue-retention.md) and [logo churn rate](../metrics/logo-churn-rate.md), the outcomes tested against.[^operator]

### Check-in cadence by tier

Regular contact is how CS finds risk and new needs before the renewal.[^operator] Cadence is set by
tier, and tiers by account value and complexity.[^tunguz]

| Tier | Typical cadence | Evidence |
|---|---|---|
| High-touch | Weekly or near-weekly | One operator's high-touch tier;[^operator] one company runs weekly calls during onboarding[^glcadence] |
| Mid-touch | Every two to three weeks | The operator's teams;[^operator] one company's minimum is every two weeks after onboarding[^glcadence] |
| Tech-touch or pooled | No named CSM; emails, webinars, in-product guidance, a pooled team | One investor's rules of thumb[^tunguz] |

Each check-in covers usage, progress against the kickoff goals, and what has changed in the
customer's business.[^operator] In a 2025 Bain survey, CSMs spent about 65% of their time on work
that could be automated, while companies added CS staff and net retention fell.[^bain]

**What good looks like**

- Every account has a tier and a target cadence, and a report lists accounts past their cadence.[^operator]
- High-touch accounts meet at least every two weeks after onboarding.[^glcadence][^operator]
- CSM time is audited before headcount is added.[^bain]

**Common issues, root causes and fixes**

- **Contact only at renewal:** too many accounts per CSM, or no owner after onboarding. Fix: a tiered
  cadence sized to the team; see [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md).[^operator]
- **Same cadence for everyone.** Fix: tier by value and complexity, and pool the smallest accounts.[^tunguz]
- **Check-ins with no agenda.** Fix: usage, goals, changes, risks, needs.[^operator]

**Metrics teams usually watch**

- Share of accounts contacted within cadence, and [Idle owned account rate](../metrics/idle-owned-account-rate.md) for customer accounts.[^operator]

### Risk-triggered checks and business reviews

**Risk-triggered checks.** A fall in usage or health starts an extra check-in.[^operator] Triggers
include a drop in usage or adoption depth, a lower health band, the champion leaving,[^skok] and a
spike in tickets (more than 15 a month is red at one company).[^glhealth] Under usage pricing the
opposite also triggers a call: consumption well ahead of plan makes an early, bigger renewal
likely.[^operator] Snowflake says consumption often runs ahead of commitment and customers can buy
more or renew early.[^snowflake]

Large accounts need their own alert: Datadog disclosed reduced usage from its largest customer,[^ddog10q]
Confluent sized one large customer's move on-premises,[^cfltcall] and MongoDB names slow consumption
as a risk.[^mongodb] One CS leader adds a joint red-accounts meeting with sales.[^berner]

**Business reviews.** A business review (often quarterly, called a QBR or executive business review)
looks back at value delivered and forward at goals. One investor suggests quarterly reviews for
high-touch accounts and twice a year for mid-market.[^tunguz] A review should test the outcomes
promised in the sale, with CS owning the evidence.[^meddiccnrr] One company's four-month renewal
prompt is a natural point for a renewal-focused review.[^glrenew]

**What good looks like**

- Triggers are written down and create a task for the account owner; each task closes with an
  outcome.[^operator]
- Reviews report progress against the success measures from handoff and kickoff.[^gltrans][^operator]
- Red accounts are reviewed jointly with sales.[^berner]

**Common issues, root causes and fixes**

- **Alerts nobody acts on.** Fix: fewer triggers, each tested, routed to the owner with a due date.[^ascarza][^unsourced]
- **Surges ignored.** Fix: a consumption-ahead-of-plan trigger that starts a commitment talk.[^operator]
- **Reviews as product demos.** Fix: start from the goals recorded at kickoff; see
  [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md).[^murphy]

**Metrics teams usually watch**

- Trigger tasks closed on time, and reviews held against plan, by tier.[^operator]
- [Commitment burn rate](../metrics/commitment-burn-rate.md) for usage-priced accounts.[^operator]

### Coverage ratios

Coverage is how many accounts, or how much recurring revenue, one CSM carries. It sets which cadence
is affordable. This page is the home for CSM coverage figures. All come from vendors, investors or
a secondary read of a survey.

| Tier or segment | Accounts per CSM | ARR per CSM | Source |
|---|---|---|---|
| Enterprise, survey median | 10.5 | $2.5M | KeyBanc and Sapphire, via a secondary page[^kbcm] |
| Mid-market, survey median | 35 | $1.6M | Same[^kbcm] |
| SMB, survey median | 110 | $1.2M | Same[^kbcm] |
| High-touch (contracts over $100K) / mid ($10–100K) / low (under $10K) | about 22 / 49 / 144 | median $1.4M, top quarter $4.2M | Vendor customer data[^gsratio] |
| High-touch enterprise / mid-market / pooled SMB | 10–30 / 30–75 / 100–500+ | | Investor's rules of thumb[^tunguz] |
| Early / growth / scale stage | | $1–2M / $2–4M / $4M+; CS spend 8–12% / 5–8% / 3–5% of ARR | Vendor CEO's rules of thumb[^mehta] |
| Any SaaS | | about one CSM per $2M ARR; CS and support about 10% of revenue | Investor's rule (2013)[^lemkin13] |

High-growth AI-natives put 31% of GTM headcount in post-sales, against 23% at traditional
SaaS.[^iconiqteams] One CS leader calls ratios rules of thumb set by contract value, stage, languages
and support need,[^berner] so work them back from the cadence.[^operator]

**What good looks like**

- Each tier has a target ratio derived from its cadence.[^berner][^operator]
- ARR per CSM rises and CS cost as a share of ARR falls with scale.[^mehta]
- Ratios are near survey medians for the segment, or the gap is explained by cadence.[^kbcm]

**Common issues, root causes and fixes**

- **Ratio set by budget, not cadence.** Fix: show the cadence the budget buys, per tier; see
  [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md).[^operator]
- **Revenue-only ratios.** Fix: set ratios by tier, counting accounts and revenue.[^gsratio]
- **No pooled tier.** Fix: a tech-touch tier for the smallest accounts.[^tunguz]

**Metrics teams usually watch**

- Accounts and recurring revenue per CSM, by tier.[^gsratio]
- [Net revenue retention](../metrics/net-revenue-retention.md) by tier, to see whether coverage pays.[^lemkin13]

### Expansion discovery and ownership lanes

Expansion is more revenue from existing customers: more seats, more products, a bigger commitment.
At the median company in one survey it was 40% of new recurring revenue.[^benchmarkit] About 70% of
Datadog's revenue increase came from existing customers in Q3 2026,[^ddog10q] and over 90% of
Atlassian's fiscal 2026 revenue came from accounts it had a year earlier.[^atlassian] Retention and
expansion benchmarks are on [Net revenue retention](../metrics/net-revenue-retention.md).

**Discovery.** The operator's teams found expansion in regular check-ins, which surfaced new needs
and use cases.[^operator] Under usage pricing, consumption ahead of commitment is itself the signal;
one practitioner forecasts expansion from usage trends rather than pipeline.[^revengine][^operator]

**Ownership lanes.** Who owns renewal is decided on [Renewals and expansion](renewals-expansion.md),
which also holds the survey data on ownership models. CS needs two things from that rule: a named
owner for upsell, cross-sell and net-new at existing customers, and pay that matches it. In the
operator's model CSMs owned renewal, upsell and expansion, and sales owned net-new only.[^operator]
One public company's customer success team covers renewals, upsell and cross-sell.[^datadog]

How to pay CS is contested:

- Retention first, expansion second; 120%+ net retention as a top-tier goal with 80–90% gross
  retention as the floor (one investor).[^lemkin13][^vpcs]
- KPIs such as renewal rate, expansion rate and adoption rather than renewal quotas, unless CS runs
  renewals (one CS leader).[^berner]
- About 80% of bonus weight on non-revenue items such as value and relationship (one company).[^tunguzcomp]

Paying sellers on bookings while they own renewals went with years of rising churn in one
consultancy's case.[^waw] Under usage pricing, pay where people change the outcome;[^a16zcomp] pay on
bookings alone invites overselling.[^poyar] Compensation design is on
[Planning and quotas](../connective/gtm-planning-quotas.md).

**What good looks like**

- A written rule names the owner of renewal, upsell, cross-sell and net-new at existing
  customers.[^operator]
- Requests to buy more route to the account owner, not the new-business queue.[^operator]
- Every expansion opportunity records the check-in or signal that started it.[^operator]
- Pay for each lane matches its ownership.[^waw][^berner]

**Common issues, root causes and fixes**

- **Nobody owns expansion, or two teams do.** Fix: a one-page rule and matching routing; see
  [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md).[^operator]
- **Expansion leads in the new-business queue.** Fix: route by account owner; see
  [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md).[^operator]
- **Usage growth not turned into commitment.** Fix: a trigger when consumption runs ahead.[^operator]

**Metrics teams usually watch**

- [Net revenue retention](../metrics/net-revenue-retention.md), with expansion shown by owner.[^operator]
- [Commitment burn rate](../metrics/commitment-burn-rate.md) for usage-priced accounts.[^operator]

### AI and technical coverage in customer success

AI tools take over routine CSM work, and AI-native vendors add hands-on technical staff after the
sale, often called forward-deployed engineers (FDEs: engineers who work inside the customer's team
to get the product into production).[^bain][^a16zfde]

In a 2025 Bain survey, nearly 70% of CS leaders were not using AI in a meaningful way.[^bain] In a
2026 vendor survey, 82% of service leaders had invested in AI but only 10% reported mature
deployment.[^intercomcs] In ICONIQ's 2026 survey, high AI adopters reported $1.1M of net expansion per
post-sales employee against $600K at low adopters, a correlation only.[^iconiqorg] OpenAI put about
15 FDEs on one customer, reached production in 3–6 months, and aims for customers to stop needing
FDEs for that problem.[^openaifde] An investor notes that annual contracts lock AI customers in, so
usage and adoption warn earlier than renewal dates.[^a16zret]

**What good looks like**

- The CSM time audit names which tasks AI now does, and freed time moves into cadence or
  expansion.[^bain]
- AI in CS is judged on retention outcomes, not tool adoption.[^bain][^intercomcs]
- Technical post-sale staff have a written exit goal.[^openaifde]

**Common issues, root causes and fixes**

- **AI stuck in pilots.** Fix: one workflow at a time, measured on time saved and retention.[^bain]
- **More CSMs, lower net retention.** Fix: audit time before hiring.[^bain]
- **FDEs become permanent services.** Fix: production and handover dates in the success plan.[^openaifde]

**Metrics teams usually watch**

- Net and gross revenue retention before and after an AI rollout, and share of CSM time on
  customer-facing work.[^bain]

Who may be asked to be a reference, and how often, is set in the [Reference programme policy](../templates/reference-programme-policy.md).

## Metrics

- [Health score churn lift](../metrics/health-score-churn-lift.md): whether the score predicts churn.
- [Product adoption depth](../metrics/product-adoption-depth.md): a common score input.
- [Gross revenue retention](../metrics/gross-revenue-retention.md): the main outcome CS is judged on.
- [Net revenue retention](../metrics/net-revenue-retention.md): whether discovery turns into growth.
- [Logo churn rate](../metrics/logo-churn-rate.md): customers lost, whatever their size.
- [Time to value](../metrics/time-to-value.md): first value, defined on the onboarding page.
- [Customer satisfaction score](../metrics/customer-satisfaction-score.md): a health input where responses allow.
- [Commitment burn rate](../metrics/commitment-burn-rate.md): the expansion and risk signal under usage pricing.
- [Idle owned account rate](../metrics/idle-owned-account-rate.md): customer accounts with no recent contact.
- [Net Promoter Score](../metrics/net-promoter-score.md): relationship sentiment, read by who answered and never in place of usage and renewal evidence.

## Failure modes

- [Health score never tested against churn](../failure-modes/health-score-not-validated.md): the score drives CSM time without evidence it predicts anything.
- [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md): risk and expansion found too late.
- [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md): expansion missed or fought over between sales and CS.
- [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md): the CSM starts without the goals and promises from the sale.
- [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md): reviews have nothing to measure value against.
- [Churn not classified](../failure-modes/churn-not-classified.md): the score can't be tested on avoidable churn.
- [Renewals worked late](../failure-modes/renewals-worked-late.md): what happens downstream when CS finds risk late.
- [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md): expansion leads sent to new-business sellers.

## Auditor questions

- **CSM-Q01** What goes into your customer health score, and why those inputs?
  - Listen for: [Health score never tested against churn](../failure-modes/health-score-not-validated.md)
  - Follow-up: if "logins and tickets", ask how adoption depth and relationships are captured.
- **CSM-Q02** When did you last check the score against which customers actually churned, and what did you change?
  - Skip if: CSM-Q01 found no health score.
  - Listen for: [Health score never tested against churn](../failure-modes/health-score-not-validated.md), [Churn not classified](../failure-modes/churn-not-classified.md)
  - Follow-up: if never, ask how many churned accounts last year were green a quarter before renewal.
- **CSM-Q03** How often does a CSM speak with each tier of customer, and where can I see the last contact date?
  - Listen for: [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md)
  - Follow-up: if "it depends on the CSM", ask CSM-Q04.
- **CSM-Q04** How many accounts and how much recurring revenue does each CSM carry, and how was that number set?
  - Listen for: [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md)
- **CSM-Q05** What makes a CSM call a customer outside the regular cadence? Show me the last few alerts and what happened.
  - Listen for: [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md), [Health score never tested against churn](../failure-modes/health-score-not-validated.md)
- **CSM-Q06** When consumption runs ahead of a customer's commitment or credits, who notices and what do they do?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [API product](../segments/api-product.md), [Data product](../segments/data-product.md)
  - Listen for: [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md), [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md)
- **CSM-Q07** What happens in a business review, and how does it check the outcomes the customer bought for?
  - Ask if: [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md), [Services-heavy](../segments/services-heavy.md)
  - Listen for: [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md), [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- **CSM-Q08** Who owns renewal, upsell, cross-sell and net-new at an existing customer? Is it written down?
  - Listen for: [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md)
  - Follow-up: if "it depends", ask for the last expansion deal and who got credit.
- **CSM-Q09** When a customer asks to buy more, where does that request go, and how fast does it reach the owner?
  - Listen for: [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md), [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md)
- **CSM-Q10** How do large self-serve or product-led accounts get a CSM, and at what threshold?
  - Ask if: [Product-led](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md), [SMB](../segments/smb.md)
  - Listen for: [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md)
- **CSM-Q11** When does renewal work start, and what does CS pass to whoever runs the renewal?
  - Listen for: [Renewals worked late](../failure-modes/renewals-worked-late.md), [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md)
- **CSM-Q12** How do you know a save playbook works? Is any at-risk group left untreated for comparison?
  - Skip if: CSM-Q01 found no health score.
  - Listen for: [Health score never tested against churn](../failure-modes/health-score-not-validated.md)

## Maturity rubric

| Level | What an auditor can observe |
|---|---|
| 0 | No tiers, no health score. Customers hear from the company at renewal or when they complain.[^unsourced] |
| 1 | CSMs are assigned, but cadence is up to each one. A health colour is set by hand. Last contact dates aren't in the CRM.[^unsourced] |
| 2 | Tiers with a target cadence and accounts-per-CSM ratio. A formula health score on the account record. Business reviews for the top tier.[^tunguz][^glhealth] |
| 3 | Risk triggers create tasks automatically. Expansion and renewal lanes are written down and routing follows them. Renewal planning starts about four months out.[^operator][^glrenew] |
| 4 | Score snapshots are stored and the score is calibrated against actual churn at least yearly. Save plays are tested against a holdout. Cadence compliance, lift, retention and expansion are reported by tier and owner.[^operator][^ascarza] |

## Handoffs

The move from onboarding into ongoing customer success is ONB-H01 on
[Onboarding and implementation](onboarding-implementation.md).

- **CSM-H01** Customer success to renewals: renewal readiness.
  - Direction: customer success → [Renewals and expansion](renewals-expansion.md).
  - Trigger: a set time before the renewal date: 120 days in the operator's teams, earlier for at-risk accounts; one company prompts at four months.[^operator][^glrenew]
  - Owner: the CSM, or a renewals team where one exists.[^operator][^cz23]
  - Data that must travel: health band and trend, adoption depth, relationships and champion status, open risks, value delivered against goals, any expansion need.[^operator][^glcomm]
  - Service level: risk view recorded on the renewal opportunity before the renewal conversation starts.[^operator]
  - Failure signal: renewals that discover a new decision-maker or a churn decision already made.[^unsourced]
- **CSM-H02** Customer success to the expansion owner: expansion signal.
  - Direction: customer success → whoever owns expansion under the rule of engagement (the CSM themself, an account manager or sales).
  - Trigger: a new need or use case found in a check-in, or consumption running ahead of commitment.[^operator]
  - Owner: named in the rule of engagement.[^operator]
  - Data that must travel: the need, the contacts, current usage and commitment, and the source of the signal.[^operator]
  - Service level: an opportunity or task created within days of the signal.[^unsourced]
  - Failure signal: expansion opportunities that change owner, or needs raised in check-ins with no follow-up. See [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md).
- **CSM-H03** Customer success to renewals: churn record.
  - Direction: customer success → [Renewals and expansion](renewals-expansion.md) and RevOps.
  - Trigger: a renewal closed lost.[^operator]
  - Owner: the CSM.[^operator]
  - Data that must travel: churn type (avoidable or unavoidable), reason and a written explanation.[^operator]
  - Service level: recorded when the renewal is closed lost.[^operator]
  - Failure signal: lost renewals with no reason, so the health score can't be calibrated. See [Churn not classified](../failure-modes/churn-not-classified.md).

## Evidence gaps

- **Health scores:** the direct B2B evidence is one vendor's subscriptions;[^thesis] the churn-model
  research is consumer data, so it supports the method by analogy.[^neslin][^ascarza]
- **NPS and client business health as inputs** rest on the operator; one investor disputes NPS.[^operator][^lemkin13]
- **Cadence and coverage** rest on one handbook, investors, vendor data and a secondary survey read.[^glcadence][^tunguz][^gsratio][^kbcm]
- **AI in CS** and **business reviews**: no source shows an effect on retention.[^bain]
- **How to pay CS:** three conflicting practitioner views, no outcome data.[^lemkin13][^berner][^tunguzcomp]
- Sensitive-data, partner, marketplace and physical-product segments are omitted for lack of evidence.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glhealth]: GitLab Handbook, "Customer health scoring", undated.
[^glcadence]: GitLab Handbook, "Cadence calls" and executive business reviews, undated.
[^glonb]: GitLab Handbook, "CSM onboarding", undated.
[^glrenew]: GitLab Handbook, "CSM renewals", undated.
[^gltrans]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^glcomm]: GitLab Handbook, "Commercial sales enablement" (customer journey), undated.
[^phhealth]: PostHog Handbook, "Customer health tracking", undated.
[^phsales]: PostHog Handbook, product-led lead qualification and new sales, undated.
[^thesis]: Sanchez Ramirez, doctoral thesis, University of Lille, chapter on churn prediction, 2026-01-30.
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^murphy]: Murphy, "The handoff is where CS goes to die", 2026.
[^tunguz]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^gsratio]: Mehta and Reddy, "What is the right CSM to customer ratio?", Gainsight, 2022-07-29 (vendor).
[^gainsight]: Gainsight, "Configure Renewal Center", product documentation, undated.
[^cz23]: ChurnZero, "2023 customer success leadership study", 2023-10 (vendor survey).
[^benchmarkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^datadog]: Datadog, Form S-1 registration statement, 2019-08.
[^snowflake]: Snowflake, Form 10-K for fiscal 2026.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^a16zcomp]: Regan and Morrissey, "Usage-based sales compensation", Andreessen Horowitz, 2024-02.
[^poyar]: Poyar, "How to overcome the challenges of switching to usage-based pricing", TechCrunch, 2021-02.
[^meddiccnrr]: MEDDICC, "Increase net revenue retention" use case, undated (vendor).
[^waw]: Corish and Parrinello, "Plug the leak", WorldatWork Workspan Daily, 2026-04.
[^pocus]: Pocus, product-led sales AMA with Kyle Poyar, 2023-02.
[^mehta]: SaaStr, "The top 10 customer success metrics investors really care about in 2025", undated (Gainsight CEO).
[^kbcm]: SuccessCOACHING, "Customer success coverage data: the retention reckoning", 2026-07 (secondary read of the KeyBanc and Sapphire survey).
[^hackernoon]: Hackernoon, "Your customer health score is probably astrology", 2026-10-27.
[^bain]: Bain, "Customer success at a crossroads: evolve with AI or fade away", 2025-12-17.
[^intercomcs]: Intercom, "Customer Service Transformation Report 2026", 2026-01-28 (vendor).
[^iconiqteams]: SaaStr, "ICONIQ's State of Software in 2025", undated.
[^ddog10k]: Datadog, 10-K for 2025, filed 2026.
[^ddog10q]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^cfltcall]: Confluent, Q3 2025 earnings call transcript, 2025-10-27.
[^atlassian]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^a16zret]: Andreessen Horowitz, "AI retention benchmarks", 2025-09-10.
[^a16zfde]: Andreessen Horowitz, "Trading margin for moat", 2025-06-04.
[^openaifde]: OpenAI, "What FDE means at OpenAI", 2026-10-22.
[^iconiqorg]: ICONIQ, "Building the modern GTM org", 2026 (survey).
[^neslin]: Neslin et al., "Defection detection", Journal of Marketing Research, 2006 (wireless carrier; analogy).
[^ascarza]: Ascarza, "Retention futility", Journal of Marketing Research, 2018 (field experiments; abstract read).
[^berner]: First Round Review, In Depth, Stephanie Berner, "A customer success masterclass", 2024-02-01 (practitioner).
[^lemkin13]: Lemkin, "Customer success managers: hire early and no squishy goals", SaaStr, c. 2013 (practitioner).
[^vpcs]: Lemkin, "What quotas should my VP of Customer Success and VP of Product have?", SaaStr, undated (practitioner).
[^tunguzcomp]: Tunguz, "Customer success compensation", 2015-06 (one company's CSM bonus weights).
[^verna]: Verna, product-led sales guide, 2023.

[^bowtie]: Winning by Design, SPICED and Bowtie.
