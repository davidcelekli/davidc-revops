---
type: Failure Mode
title: "Compensation plan that pays for the wrong behaviour"
description: "Commission, credit and quota rules reward deal timing, discounting, or revenue the seller didn't influence, instead of the outcomes the company wants."
status: stable
tags: [compensation, sales, renewals]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: misra, resource: /sources/misra-nair-quota-removal-2011.md }
  - { id: chung, resource: /sources/chung-steenburgh-sudhir-bonuses-2014.md }
  - { id: guidewire, resource: /sources/guidewire-10k-fy2023.md }
  - { id: a16z, resource: /sources/a16z-usage-based-comp-2024.md }
  - { id: echai, resource: /sources/echai-hybrid-comp.md }
  - { id: captivate, resource: /sources/captivateiq-clawbacks-2025.md }
  - { id: agquota, resource: /sources/alexander-group-quota-practices.md }
  - { id: misratch, resource: /sources/misra-nair-ratchet-2011.md }
  - { id: forum, resource: /sources/forum-sales-incentive-study.md }
  - { id: forma, resource: /sources/forma-spiffs-2025.md }
  - { id: leak, resource: /sources/worldatwork-plug-the-leak-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gill, resource: /sources/gill-mongodb-usage-comp-2026.md }
  - { id: degnan, resource: /sources/captivateiq-degnan-snowflake-comp-2026.md }
  - { id: a16zcomp, resource: /sources/a16z-sales-comp-2015.md }
  - { id: degnanfr, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: wfsof, resource: /sources/doj-wells-fargo-statement-of-facts-2020.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/gtm-planning-quotas.md }
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: occurs_in, to: /areas/renewals-expansion.md }
  - { rel: signalled_by, to: /metrics/quota-attainment.md }
  - { rel: signalled_by, to: /metrics/close-date-push-rate.md, note: "deals held or pulled across period ends" }
  - { rel: fix_verified_by, to: /metrics/quota-attainment.md }
  - { rel: causes, to: /failure-modes/forecast-bias.md, note: "sellers manage deal timing to the plan" }
---

# Compensation plan that pays for the wrong behaviour

## What happens

Sellers do what the plan pays for. Research on real sales forces shows it:

- At an enterprise software vendor, reps timed deals to the quarters where accelerators paid most, and gave bigger discounts then; the cost was an estimated 6–8% of revenue.[^larkin]
- At a contact lens maker, the researchers concluded that reps who had made quota, or couldn't, may have held sales back to the next period; a redesigned plan without the quota raised revenue 9%.[^misra]
- At least one software company says its fourth-quarter order peak comes from sellers chasing annual incentives.[^guidewire]
- The same firm raised quotas about 10% after a beat but cut them only 5.5% after a miss, so beating quota made next quarter harder.[^misratch]

Some effects arrive later:

- **SPIFFs:** in one field study, sales were held back before a contest and drifted back to baseline after it.[^forum] A SPIFF that runs all year becomes part of the plan and works less well.[^forma] Extending, ending or replacing it each leaves a cost.[^operator]
- **Accelerators:** next year, raising an over-performer's quota feels like a penalty, and holding it is unfair to others.[^operator]
- **New-logo pay:** at one technology company, AEs owned renewals but were paid only on new bookings, and churn rose for more than 10 quarters.[^leak]

In recurring and usage-priced businesses the plan can also pay for revenue the seller didn't influence (automatic renewals, self-serve growth), or not pay for the revenue the company most needs (expansion, consumption).[^a16z][^echai][^operator]

In a 2020 statement of facts, [Wells Fargo](../cases/public-wells-fargo-unattainable-sales-goals.md) admitted that certain executives' pay was affected by cross-sell growth, and that employees in its retail Community Bank "gamed" sales to meet goals, receive incentive pay or avoid reprimand.[^wfsof] In about 2012 a senior staff member suggested ending incentive payments tied to accounts never funded and debit cards never used; the sales model was not fundamentally changed.[^wfsof] The statement names sales goals and management pressure as the root cause.[^wfsof]

## Signal

- Bookings bunch in the last weeks of the quarter and year, with deeper discounts there.[^larkin][^guidewire]
- Close dates move across period ends just after a seller makes, or gives up on, quota.[^misra]
- Commission is paid on renewals that renew automatically, or on self-serve revenue with no seller involvement.[^operator][^echai]
- Sellers avoid small first deals in usage-priced products because they pay little.[^a16z]
- Frequent disputes about credit, and many manual exceptions, as in one usage-priced company's third crediting design.[^gill] One consultancy suggests keeping double crediting to 10% or less.[^agquota]
- Incentive payments are tied to accounts or products the customer never funds or uses, as at Wells Fargo.[^wfsof]

## How to check

Ask PLN-Q06 to PLN-Q09. Plot bookings and average discount by week of quarter, the pattern behind the deal-timing finding.[^larkin] List each revenue type (new, expansion, renewal, automatic renewal, self-serve, consumption) and who is paid on it at what rate, as the operator's credit table does.[^operator]

## Fix

- Pay for the stages where sellers change the outcome; for usage-priced products that may mean paying on the first commitment and on expansion, not only large annual deals.[^a16z]
- Credit renewals on the increase only, pay nothing on automatic renewals and contracted step-ups, and credit early renewals to the person who works them, as one usage-priced company did.[^operator]
- Credit self-serve revenue only where the seller played a part, within a time window, and audit a sample.[^echai]
- Use quarterly pacing bonuses and payments above quota with care: research found both help, but steep accelerators also invite timing games.[^chung][^larkin]
- Add clawbacks for cancellation and non-payment within a stated window.[^captivate]
- Owner: sales compensation (RevOps, finance, HR), approved by sales leadership.
- Owner detail and plan format: see the [Sales compensation plan one-pager](../templates/sales-comp-plan-one-pager.md).
- Common snag: every change creates winners and losers. Stress-test the plan against scenarios, give reps a model of their earnings, and don't change it mid-year.[^a16zcomp]

## How to verify the fix

Bookings and discounts spread more evenly across the quarter, credit disputes fall, and the revenue types the company wants grow. In our reasoning, give it two to four quarters, and track gross retention for a year or more where renewal pay changed.[^unsourced]

## What good looks like

- A written table lists each revenue type (new, expansion, renewal, automatic renewal, self-serve, consumption), who is credited and at what rate. Automatic renewals and contracted step-ups pay nothing.[^operator]
- Self-serve revenue is credited only where a seller played a part, within a stated window, and a sample is audited.[^echai]
- Bookings and average discount by week of quarter show no sharp spike in the last weeks.[^larkin][^guidewire]
- The plan has a written clawback for cancellation and non-payment within a stated window.[^captivate]
- Every plan change is stress-tested before launch and not changed mid-year.[^a16zcomp]
- **By company type:** usage-priced businesses pay on the first commitment and on expansion, not only large annual deals.[^a16z] Product-led and hybrid companies need a clear self-serve credit rule.[^echai] Enterprise plans need the most care on accelerators, because long cycles let sellers control timing.[^larkin]

## Varies by segment

- [Usage-based](../segments/usage-based.md) and [product-led](../segments/plg.md): crediting consumption and self-serve revenue is the main design problem.[^a16z][^echai] At MongoDB, by one former sales-operations leader's account, paying on commitments led to oversized deals and top-up deals, and paying on run rate above the commitment led reps to pull renewals forward and to clawbacks.[^gill] At Snowflake, by its former CRO's account, devaluing new-logo business before the IPO sent reps to the installed base, and new-logo pipeline dried up within two to three years.[^degnan] Earlier, renewal quotas became unreachable once customers could roll unused consumption over; a top rep quit and the renewal quota was dropped.[^degnanfr]
- [Enterprise](../segments/enterprise.md): long cycles give sellers most control over timing.[^larkin]
- [Partner and channel](../segments/partner-channel.md): double crediting between direct and partner sellers; no source read.[^unsourced]

[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^misra]: Stanford GSB, "Eliminating sales quotas may stimulate profits", 2011-09-01, on Misra and Nair.
[^chung]: Chung, Steenburgh and Sudhir, "Do bonuses enhance sales productivity?", Marketing Science, 2014 (abstract).
[^guidewire]: Guidewire Software, 10-K for fiscal 2023.
[^a16z]: Andreessen Horowitz, "Usage-based sales compensation", 2024-02-08.
[^echai]: eChai, "How do the best companies pay reps in a hybrid or product-led motion", undated.
[^captivate]: CaptivateIQ, "Sales commission clawbacks", 2025-05-07.
[^agquota]: Alexander Group, "Five best sales quotas practices", about 2015.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^misratch]: Misra and Nair, "A structural model of sales-force compensation dynamics", Quantitative Marketing and Economics, 2011.
[^forum]: Forum for People Performance Management and Measurement, "An exploratory study of sales incentive programs", undated.
[^forma]: Forma.ai, "The expert guide to SPIFFs", updated 2025-07-04.
[^leak]: Corish and Parrinello, "Plug the leak: sales comp strategies to avert recurring revenue churn", WorldatWork, 2026-04-16.
[^gill]: Gill, "How to pay sales on usage", 2026-04-28 (one former sales-operations leader's account of MongoDB).
[^degnan]: CaptivateIQ, "Chris Degnan on the comp mistakes fast-growing companies make", 2026-07-23 (one former CRO's account).
[^a16zcomp]: Andreessen Horowitz, "Sales compensation: beware you get what you ask for", 2015-07-23 (practitioner).
[^degnanfr]: First Round, "Snowflake's first sales hire on scaling from $0 to $3.5B", Chris Degnan, 2026-02-26 (one former CRO's account).
[^wfsof]: US Department of Justice, "Exhibit A: Statement of Facts" (Wells Fargo deferred prosecution agreement), 2020-02-21.
