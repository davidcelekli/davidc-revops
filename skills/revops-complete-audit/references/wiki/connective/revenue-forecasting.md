---
type: Connective Topic
title: "Revenue forecasting"
description: "How a company predicts what it will close and earn this period: roll-up, forecast categories and their rules, the models (stage-weighted, category-weighted, historical, consumption, renewal and expansion), and how forecast accuracy is measured."
status: stable
tags: [connective, sales, forecasting]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: gitlab-rhythm, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: funnelcast, resource: /sources/funnelcast-forecast-accuracy-claims.md }
  - { id: hackernoon, resource: /sources/hackernoon-health-score.md }
  - { id: sfforecast, resource: /sources/salesforce-forecasting-elements.md }
  - { id: sfth, resource: /sources/salesforce-trailhead-forecasting-setup.md }
  - { id: hsfc, resource: /sources/hubspot-forecast-tool.md }
  - { id: sloftfc, resource: /sources/salesloft-forecast-categories.md }
  - { id: sslip, resource: /sources/salesloft-deal-slippage.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: ktri17, resource: /sources/kellblog-conversion-triangulation-2017.md }
  - { id: kupside, resource: /sources/kellblog-upside-unlikely-2018.md }
  - { id: kboard, resource: /sources/kellblog-board-forecast-2018.md }
  - { id: kvp, resource: /sources/kellblog-vp-forecast-2017.md }
  - { id: pointnine, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: balderton, resource: /sources/balderton-founders-guide-2023.md }
  - { id: frdegnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: gitent, resource: /sources/gitlab-enterprise-manager-operating-rhythm.md }
  - { id: gartner, resource: /sources/gartner-forecast-confidence-2020.md }
  - { id: einstein, resource: /sources/salesforce-einstein-forecasting-2017.md }
  - { id: xactly, resource: /sources/xactly-forecasting-benchmark-2024.md }
  - { id: clari, resource: /sources/clari-salesloft-forecasting-guide.md }
  - { id: fpp3, resource: /sources/hyndman-fpp3-forecast-accuracy.md }
  - { id: fildes09, resource: /sources/fildes-goodwin-ijf-2009-judgmental-adjustments.md }
  - { id: fildes07, resource: /sources/fildes-goodwin-interfaces-2007-judgment.md }
  - { id: clouded, resource: /sources/clouded-judgement-q1-2025.md }
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: mdb10q, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: a16zpod, resource: /sources/a16z-usage-predictable-revenue.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: churnzero, resource: /sources/churnzero-renewal-forecast.md }
  - { id: gainsightrc, resource: /sources/gainsight-renewal-center.md }
  - { id: czlead, resource: /sources/churnzero-cs-leadership-2023.md }
  - { id: gsindex, resource: /sources/gainsight-cs-index-2023.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: echai, resource: /sources/echai-hybrid-comp.md }
  - { id: guidewire, resource: /sources/guidewire-10k-fy2023.md }
x-revops-relations:
  - { rel: part_of, to: /stages/sales-deal-execution.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "category rules, roll-up set-up and forecast snapshots" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "the forecasting method and the number presented to leadership" }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "renewal, expansion and consumption forecast inputs" }
  - { rel: governed_by, to: /connective/pipeline-management.md }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md }
  - { rel: runs_on, to: /connective/data-model.md }
---

# Revenue forecasting

## Summary

**Scope.** How a company predicts what it will close and earn: the roll-up, forecast categories and their evidence rules, the models, and how accuracy is measured. This page is the home of categories and methods. The weekly rhythm of calls is on [Operating cadences](operating-cadences.md); stages, hygiene and coverage are on [Pipeline management](pipeline-management.md).

**What good looks like**

- **Forecast kept apart from plan and quota.** Most sellers miss quota in recent vendor data, so a sum of quotas runs high.[^ebstagtm] The gap to plan is its own line.[^ktri]
- **Written category rules.** Commit and best case each list the evidence a deal needs, such as a buyer with authority, a start date and a reason to buy now.[^sloftfc] Weights come from the team's own conversion; one practitioner's typical figures are commit about 90%, forecast 70%, upside 33%.[^kupside]
- **Several forecasts compared.** The rep roll-up, the manager call and weighted views sit beside the leader's call, and each gap is explained.[^ktri] Every model beats a naive benchmark.[^fpp3]
- **Revenue types forecast separately.** New business, renewals, expansion and consumption are separate lines.[^sfth][^churnzero] Usage revenue is forecast as committed, expected and variable consumption, each as a range.[^revengine]
- **Accuracy measured from a fixed snapshot,** such as the week-3 commit, with the sign kept so bias shows. A description of common practice supplied by the operator targets within 5–10%, and one practitioner wants the middle call within about ±3–5%.[^operator][^workato] Manager adjustments are written down and checked, because upward adjustments are more often wrong in research on supply-chain forecasts.[^fildes09][^fildes07]

**Top failure modes:** [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md), [Forecast bias](../failure-modes/forecast-bias.md), [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md), [Renewals worked late](../failure-modes/renewals-worked-late.md).

**Owners:** usually [sales operations](../roles/sales-operations.md) for rules and snapshots, the [RevOps leader](../roles/revops-leader.md) for the method, and [customer success operations](../roles/customer-success-operations.md) for renewal and consumption inputs. **Stage:** [Sales and deal execution](../stages/sales-deal-execution.md).

## Scope

How a company predicts what it will close and earn this period and next: the roll-up, forecast categories and what qualifies a deal for each, the models (stage-weighted, category-weighted, historical, consumption, renewal and expansion), and accuracy. Pipeline stages, hygiene and coverage are on [Pipeline management](pipeline-management.md). Targets come from [Go-to-market planning, quotas and compensation](gtm-planning-quotas.md). The forecast call, its timing and the hygiene review before it are on [Operating cadences](operating-cadences.md). [Finance and revenue recognition](../areas/finance-revenue-recognition.md) turns bookings forecasts into revenue.

## Operator view

From the maintainer's interviews.[^operator]

- In planning, RevOps worked out how many open deals were needed at the start of each quarter from win rates, cycles and coverage.
- At a usage-priced company, new business, upsell and renewal increases were credited differently and automatic renewals earned no credit, so the forecast kept these revenue types apart.
- **Weekly call:** each AE's open pipeline, changes of forecast category, close-date pushes and the deals in commit. Meeting timing is on [Operating cadences](operating-cadences.md); the rhythm the operator described:

  | When | Who | What |
  |---|---|---|
  | Weekly, early in the week | rep to manager, then manager to sales leader | each level makes its own call, not a sum of the level below |
  | Weekly, later in the week | sales leader to the chief executive and finance | the company call, with changes since last week explained |
  | Monthly | sales and RevOps | coverage for this quarter and next, against a target |
  | Quarter start | RevOps | a snapshot of commit, used to measure accuracy at quarter end |
  | Last 2–3 weeks of the quarter | managers and the sales leader | commit calls daily or twice a week |
  | Quarterly | leadership to the board | the forecast against plan |

- **Deal reviews apart from forecast calls:** a deal review coaches one deal; a forecast call sets the number. Mixing them makes both long and vague. Every call at every level was recorded.
- **Category rules:**
  - **Commit:** economic buyer confirmed; pricing agreed; close date confirmed by the buyer and backed by a mutual action plan; the buyer's signing process started; no known blockers; manager sign-off.
  - **Commit discipline:** every commit deal that slips gets a short review; a deal pushed more than once needs the manager's approval to go back into commit.
  - **Best case:** qualified, with pain, budget and a champion known; technical fit under way; a plausible date; one or two gaps left. Expect roughly 40–60% to close.
- **Accuracy:** forecast error = |actual − forecast| ÷ actual, tracked separately for commit and best case, aiming for within about 5–10% of the commit set at the start of the quarter.
- **Renewals, expansion and consumption:** CSMs made the call every two weeks from health scores and client contact, ahead of end-of-quarter business reviews. The head of customer success and RevOps then adjusted it with product usage data and their own judgement.

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Forecast review in the system sellers use

**Situation.** In one subscription business, the forecast application and CRM disagreed and the forecast application saw little use. In a separate sales organization, stale opportunities survived in Finance’s forecast after Sales cleaned its pipeline.[^operator]

**Operating change.** RevOps built a forecasting view in the CRM with amount, expected close date and category. Managers reviewed movements and reasons weekly and could override the category and date. In the separate organization, RevOps reconciled the cleaned pipeline to Finance’s forecast so Finance could review corrections and Sales could respond to the resulting gap to target.[^operator]

**Observed result.** The first team tracked category coverage and forecast accuracy, both reported as improving over time.[^operator]

**Check to apply.** Preserve rep and manager snapshots, override reasons, target period and cutoff. Compare the forecast with the corresponding actual and track missing categories separately. Trace unreconciled entries to the forecast owner before publishing.

## How it works

### Forecast, plan and quota are different numbers

- **The plan** is the yearly target; **quota** is the plan divided among sellers;[^cichelli] **the forecast** is the best estimate of what will close or be earned.
- **Quota is a poor forecast.** In one vendor's CRM data, 78% of sellers missed quota.[^ebstagtm] Attainment figures and their disagreements are on [Quota attainment](../metrics/quota-attainment.md).
- **Keep the gap to plan as its own line,** and don't tie expense budgets to the forecast, which pushes leaders to inflate it.[^ktri] For a board, show plan, forecast, booked to date, pipeline and to-go coverage, and prefer booked-to-date over commit.[^kboard]
- **Bad forecasts cost money:** wrong spending, discounts approved to hit the quarter, and for public companies corrected guidance.[^gartner] Public companies often guide to the low end of internal projections; about 92% of 60 software companies beat one quarter's revenue consensus in 2025.[^clouded]
- **Discounting can make the number.** At one enterprise software vendor with accelerating commission, sellers timed deals and accepted lower prices, costing an estimated 6–8% of revenue.[^larkin]

**Goes wrong:** forecast raised to match the plan, see [Forecast bias](../failure-modes/forecast-bias.md);[^ktri] quota used as the forecast;[^cichelli] the gap closed by quarter-end discounts.[^larkin]

### Roll-up and snapshots

- **Roll-up:** rep, then manager, then leader. Each manager can adjust the level below; in Salesforce, adjustments change the forecast, not the opportunity.[^sfth] Keep the rep number, the manager's adjustment and the leader's call side by side so each can be measured.[^ktri]
- **Ranges, not one number:** Snowflake's first sales leader had each direct report give a commit (worst case), most likely and stretch number, and questioned three or four of each leader's biggest deals every Monday.[^frdegnan] Workato carries a commit, a middle and a high call and wants the range to converge over the quarter.[^workato]
- **Separate forecasts by revenue type:** new business, expansion, renewal and consumption, with forecast types or filters.[^sfth][^operator]
- **Update discipline:** HubSpot can flag users who haven't updated their forecast within a set number of days (8 by default).[^hsfc]
- **Snapshots:** store each forecast on fixed days (for example the end of week 3); without them, accuracy and category conversion can't be measured later.[^ktri]
- **Write adjustments down.** Requiring managers to justify adjustments in writing and checking the results improves accuracy, in research on forecasting in general.[^fildes07]
- **Rhythm:** the timing of calls, including daily commit calls near quarter end, is on [Operating cadences](operating-cadences.md). GitLab keeps weekly forecast submission, monthly forward-quarter reviews and deal consults with the full account team as separate rhythms. Its month-2 and month-3 reviews run about 2 hours, about 30 days apart, and avoid the last 7–10 days of the quarter.[^gitcmr][^gitent]

**Goes wrong:** only the final number kept, so nobody knows who was right;[^ktri] revenue types mixed;[^sfth] no snapshots;[^ktri] undocumented adjustments.[^fildes07]

### Call, weighted and statistical forecasts

Use several forecasts and compare them.[^ktri]

| Forecast | How it is made | Known behaviour |
|---|---|---|
| Rep roll-up | the sum of reps' calls | tends to be optimistic[^ktri] |
| Manager call | each manager's judgement on their team | most accurate in one practitioner's experience[^ktri] |
| Leader call | the sales leader's number | a gap from the managers usually means a big deal or budget pressure[^ktri] |
| Stage-weighted | amount × a probability per stage | needs probabilities from your own history[^ktri][^hsfc] |
| Category-weighted | amount × a weight per category | did better than stage-weighted in one practitioner's example[^ktri] |
| Pipeline conversion | pipeline at week N × trailing average conversion at week N | e.g. $25.0M at week 3 × about 25%[^ktri17] |
| Statistical or AI | a model trained on CRM history | launch claims with no published test; flags consistently optimistic or pessimistic forecasters[^einstein] |

- **Conversion forecasts miss new and pulled-in deals:** in one quarter, 30 of 56 closed deals weren't in the week-3 pipeline.[^ktri17] Seasonal businesses use the same quarter's past rates, and a new sales leader can use only rates from their own tenure.[^ktri17]
- **Data is the constraint.** Only 45% of sales leaders and sellers had high confidence in their forecast in a 2020 survey, with poor CRM data a main reason.[^gartner] The top roadblock in a 2024 vendor survey (66%) was reaching historical CRM data.[^xactly]
- **Judgement helps when it is large and evidence-based.** In supply-chain research, large adjustments improved accuracy, small ones often hurt, and upward ones were much less likely to help.[^fildes09]
- No independent study comparing AI forecasts with manager calls was found.[^clari][^einstein]

**Goes wrong:** one number with no cross-check;[^ktri] weights never set from history;[^ktri] poor CRM data under every method, see [Stale pipeline left open](../failure-modes/stale-pipeline.md).[^gartner]

### Forecast categories and what qualifies a deal

The main CRMs ship the same core categories. In Salesforce each stage maps to one by default and the mapping can be changed;[^sfforecast][^sfth] HubSpot reads a category's meaning from its position in the list, not its name.[^hsfc]

| Category | Means | Evidence a deal needs (example rules) |
|---|---|---|
| Omitted | left out of the forecast | unqualified, or known not to close this period[^sloftfc][^hsfc] |
| Pipeline | low likelihood this period | still being qualified or worked[^sloftfc] |
| Best case | could close if things go well | qualified, with a contract and close plan, but still needing work[^sloftfc] |
| Most likely (optional) | between best case and commit | Salesforce offers it[^sfth] |
| Commit | expected to close this period | a buyer with authority, a start date, a mutual action plan, a known purchase process and a reason to buy now, in one vendor's checklist[^sloftfc] |
| Closed | won or lost in the period | closed won or lost[^sloftfc] |

- **Cumulative roll-ups:** a commit forecast includes commit plus closed; a best case forecast everything from best case up.[^sfth]
- **Weights differ by source.** One practitioner's typical rates are commit 90%, forecast 70%, upside 33%, unlikely 5%;[^kupside] another reaches best case only about 20% of the time;[^kvp][^kboard] the operator expected 40–60% of best case.[^operator] "Best case" can mean a category of deals or a total the leader might reach, so say which. Figures are on [Forecast category conversion](../metrics/forecast-category-conversion.md).
- **Upside gets neglected:** about 75% of upside and unlikely deals are lost while management attends to commit. One fix is a non-quota manager working upside deals in the last month.[^kupside] Point Nine counts upside conservatively, for example 30% of in-play value.[^pointnine]
- **Push rules:** a pushed deal shouldn't stay in commit. Lower a twice-pushed deal until the date is reconfirmed with the champion; no early-stage deal in commit.[^revspire] The push rules themselves are on [Pipeline management](pipeline-management.md).
- **Calendar gate:** at GitLab, after the first month of the quarter, every current-quarter deal is best case or commit, or leaves the quarter.[^gitcmr]
- **Stage suggests, rep confirms:** let the stage set a default category and have the rep confirm commit by hand.[^hsfc][^unsourced]

**Goes wrong:** [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md); commit weight taken on trust, while one vendor's own posts give 90% and 60–80%;[^sloftfc][^sslip] renamed HubSpot categories that keep their old meaning.[^hsfc]

### Forecast models

- **Stage-weighted:** each deal × its stage's historical win probability. It is wrong when stages don't reflect buyer progress or the probabilities are CRM defaults.[^ktri]
- **Category-weighted:** the same with category weights; better than stage-weighted in one practitioner's example.[^ktri]
- **Historical and time-series:** last period, the same period last year, or a trend. It is the benchmark any other forecast must beat,[^fpp3] and suits many small deals and seasonality; Guidewire's orders peak in the fourth quarter.[^guidewire]
- **Consumption, for usage-based revenue.** Revenue is recognised as customers consume, they control timing and can use more than committed,[^snowflake] and companies in this model say visibility of timing is limited.[^mongodb] One practitioner splits revenue into committed minimums, expected consumption from customers with enough history, and variable consumption, each as a range, using pipeline only for new committed business.[^revengine] Snowflake forecasts from observed customer behaviour and revises each quarter.[^snowcall] State the run-rate window: MongoDB annualises 90 days for direct customers and 30 for self-serve; Confluent the last three months.[^mdb10q][^cflt] Snowflake expects about 46% of its roughly $9.8B of remaining performance obligations to become revenue within 12 months, from historical consumption patterns;[^snowflake] Confluent expects about 57% of $1,459.7M within 12 months, excluding pay-as-you-go.[^cflt] In a 2026 vendor survey, 40% of sellers with usage pricing struggled to forecast revenue.[^sfsos] There is no settled method yet.[^a16zpod]
- **Renewal and expansion, from the installed base.** Forecast renewals, upsell, downsell and churn separately, "in or out" or weighted by probability, and report gross retention beside net so expansion doesn't hide churn.[^churnzero] Base rates are on [Gross revenue retention](../metrics/gross-revenue-retention.md) and [Net revenue retention](../metrics/net-revenue-retention.md); one vendor dataset not yet there gives gross retention of 82%.[^ebsta] Keep the renewal due date apart from the close date.[^gainsightrc] Forecast usage-priced expansion from usage trends, not pipeline,[^revengine] and give self-serve revenue in a seller's account its own line so it isn't counted twice.[^echai]

**Goes wrong:** CRM default weights, see [Stages describe seller activity](../failure-modes/seller-activity-stages.md);[^ktri] no naive benchmark;[^fpp3] [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md); net retention hiding churn;[^churnzero] [Renewals worked late](../failure-modes/renewals-worked-late.md).

### Who forecasts renewals, expansion and consumption

- **Ownership follows company size.** CS teams owned renewals at 75% of companies under $5 million revenue and 59% at $5–49 million; larger companies moved them to dedicated teams or account managers.[^czlead] Another vendor survey put renewal ownership at 42% CS, 33% account management and 15% sales.[^gsindex] 38% of AEs own renewal or expansion, mostly below about $25,000 average deal size, and then the forecast moves into the sales roll-up.[^bridgeae]
- **Three common set-ups (operator view):** most commonly, a CSM owns renewals and churn risk and the seller owns expansion as pipeline; at smaller companies and lower-value segments, a commercial CSM owns both, so separate the two numbers; at larger companies, a dedicated renewals team calls renewals with CSM health and usage as inputs.[^operator]
- **Make the inputs explicit:** keep the CSM's call, the usage-based adjustment and the final number side by side, like the sales roll-up.[^ktri][^operator] Check whether health scores predicted the churn that happened before trusting a forecast built on them: test past score snapshots against churn in the following 90 days, not today's score against past churn.[^hackernoon]
- **Finance's role:** where revenue isn't locked at signature, RevOps reporting into finance is relatively common, so the CFO sees forecast assumptions.[^iconiqorg] GitLab's account view shows health, usage, billing and open opportunities together.[^gitcmr]

**Goes wrong:** nobody owns the expansion number;[^czlead] [health score never tested against churn](../failure-modes/health-score-not-validated.md);[^hackernoon] usage adjustments undocumented.[^fildes07]

### Measuring forecast accuracy

- **Compare like with like:** the forecast at a fixed snapshot against the result, for each stream. Keep the sign: a run of under-forecasts is sandbagging, a run of over-forecasts optimism.[^fpp3]
- **Use several measures:** percentage error breaks down for small or zero actuals, so also report error in currency and a scaled error against a naive benchmark (below 1 means better).[^fpp3]
- **Measure each method and forecaster separately,** and correct consistent bias.[^ktri][^einstein]
- **Targets:** practitioners measure new-business accuracy as the week-3 forecast against the result.[^balderton] At VP level, one practitioner wants a number with 90% confidence of being beaten.[^kboard] When a handful of large deals make up much of the quarter, it's very hard to forecast accurately,[^funnelcast] so targets should widen.[^unsourced] Survey figures, which disagree, are on [Forecast accuracy](../metrics/forecast-accuracy.md): 20% of respondents in one vendor survey said they usually land within 5%.[^xactly]
- **Say whose forecast:** finance and sales report different accuracy in the same survey.[^xactly]
- **Check margin:** report quarter-end discounts next to accuracy, because steep accelerators lead sellers to accept lower prices.[^larkin]

**Goes wrong:** the result compared with the final week's number;[^ktri] only percentage error reported;[^fpp3] sign dropped, see [Forecast bias](../failure-modes/forecast-bias.md);[^fpp3] the number hit by discounting.[^larkin]

## What good looks like by segment

Segments with no source at all were dropped; cells marked unsourced are reasoning to be tested.

| Segment | Roll-up | Main model | Categories and rules | Accuracy focus |
|---|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | founder or leader reviews the forecast weekly against commitments[^pointnine] | deal by deal; one vendor's rule of thumb is 25+ closed deals a period, from a pipeline of 100+, for a business to start to be forecastable, and still not hyper-accurately[^funnelcast] | forecast = closed + commit + a conservative share of upside[^pointnine] | ranges, not points[^unsourced] |
| [Enterprise](../segments/enterprise.md) and [complex deals](../segments/complex-deal.md) | weekly calls plus monthly consults on selected deals with the full account team[^gitent] | manager call, checked against weighted views[^ktri] | commit needs the signing process known and started[^operator] | a few deals decide the quarter; watch quarter-end discounting[^larkin] |
| [Product-led](../segments/plg.md) and [hybrid motion](../segments/hybrid-motion.md) | self-serve forecast apart from sellers'[^unsourced] | historical for self-serve, pipeline for sales-assisted deals[^unsourced] | no double count of self-serve revenue in seller accounts[^echai] | error by lane[^unsourced] |
| [Usage-based](../segments/usage-based.md) and [hybrid pricing](../segments/hybrid-pricing.md) | finance-led, with RevOps relatively often reporting to finance[^iconiqorg] | committed, expected and variable consumption, as ranges[^revengine] | categories only for new committed deals[^revengine] | consumption error apart from bookings[^unsourced]; visibility is limited[^mongodb] |
| [Seat subscription](../segments/seat-subscription.md) | standard weekly roll-up[^unsourced] | category-weighted bookings plus a renewal forecast[^churnzero] | standard categories[^sfforecast] | bookings error and gross retention forecast error[^churnzero] |
| [Sensitive data](../segments/sensitive-data.md) | security and legal review status in the call[^unsourced] | standard | commit needs reviews started[^operator] | pushes from late reviews tracked[^unsourced] |

### Public comparison: GitLab’s in-quarter forecast and out-quarter pipeline reviews

GitLab’s commercial managers review Commit and Best Case weekly and use separate out-quarter discussions for coverage and pipeline gaps.[^gitlab-rhythm]

**Check to apply.** Check whether the weekly forecast reconciles to a locked cutoff, and capture a different set of actions for future-quarter pipeline creation. Avoid importing coverage thresholds as benchmarks.

## Metrics

- [Forecast accuracy](../metrics/forecast-accuracy.md): how far each forecast was from the result.
- [Forecast category conversion](../metrics/forecast-category-conversion.md): whether each category closes at its assumed rate.
- [Commit slip rate](../metrics/commit-slip-rate.md): how much of commit didn't close.
- [Close-date push rate](../metrics/close-date-push-rate.md): deals that keep moving out of the period.
- [Pipeline coverage](../metrics/pipeline-coverage.md): whether open pipeline can reach the number.
- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md): whether renewals are forecast early enough.

## Failure modes

- [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md)
- [Forecast bias: sandbagging and happy ears](../failure-modes/forecast-bias.md)
- [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md)
- [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md)
- [Stale pipeline left open](../failure-modes/stale-pipeline.md), which inflates every pipeline-based forecast.

## Auditor questions

- **FCS-Q01** Walk me through a forecast week. Who submits what, on which day, and how does it roll
  up to the number the company reports?
  - Listen for: [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md)
- **FCS-Q02** What does a deal need to be in commit, and in best case? Where is that written down?
  - Listen for: [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md)
- **FCS-Q03** Besides the leader's call, which other forecasts do you look at (weighted pipeline,
  history, a tool's prediction)? What do you do when they disagree?
  - Listen for: [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md)
- **FCS-Q04** Over the last four quarters, how far was the week-3 forecast from the result? Is any
  team or person always high or always low?
  - Listen for: [Forecast bias: sandbagging and happy ears](../failure-modes/forecast-bias.md)
- **FCS-Q05** What share of commit closed last quarter, and what share of best case?
  - Listen for: [Forecast bias: sandbagging and happy ears](../failure-modes/forecast-bias.md)
- **FCS-Q06** How are renewals, expansion and churn forecast, by whom, and how far ahead?
  - Listen for: [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md)
- **FCS-Q07** How do you forecast consumption revenue, as opposed to committed contracts? How far
  off was it last year?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md)
  - Listen for: [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md)
- **FCS-Q08** How is self-serve revenue forecast, and how do you avoid counting it again in sellers'
  forecasts?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md)
- **FCS-Q09** Is the forecast ever raised to match the plan, or are budgets tied to it?
  - Listen for: [Forecast bias: sandbagging and happy ears](../failure-modes/forecast-bias.md)
- **FCS-Q10** Are deal reviews and forecast calls separate meetings? What changes in the last two or
  three weeks of the quarter?
  - Listen for: [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md)
- **FCS-Q11** When a commit deal slips, what happens next? Who approves putting a pushed deal back
  into commit?
  - Listen for: [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md), [Forecast bias: sandbagging and happy ears](../failure-modes/forecast-bias.md)
- **FCS-Q12** Who owns the renewal and expansion number in each segment, and what inputs (health
  score, usage, CSM call) go into it? Has the health score been checked against past churn?
  - Listen for: [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md)

## Evidence gaps

- **Forecast accuracy:** no independent benchmark of actual error by segment. Surveys measure confidence (Gartner, 2020) or self-reported error (Xactly, 2024, vendor), and a vendor blog's figure has no method. No company discloses its internal forecast error.
- **Judgement and adjustments:** the research on adjustments (Fildes and Goodwin) studies supply-chain and general forecasting, read from abstracts; no study covers sales managers.
- **AI forecasting:** only vendor claims, with no published test against manager calls.
- **Category weights:** practitioners' figures and the operator's rules disagree on best case (about 20%, 33% or 40–60%); no research on which evidence predicts closing.
- **Consumption forecasting:** one practitioner framework, filings and one earnings call; an investor podcast says there is no settled method.
- **Renewal forecasting:** vendor methods only; no independent evidence that health scores predict renewals. Surveys on who owns renewals are vendor-run and disagree.
- **Missing segments:** services, partner, marketplace, physical-product and transactional SMB forecasting have no source and were dropped from the segment table.
- **To move:** one vendor's 82% gross retention figure belongs on [Gross revenue retention](../metrics/gross-revenue-retention.md).
- **Not yet interviewed:** which forecast models the operator compared, and how far off they were.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^sfforecast]: Salesforce Help, "Salesforce forecasting elements", undated.
[^sfth]: Salesforce Trailhead, "Configure sales forecasting in Salesforce", undated.
[^hsfc]: HubSpot Knowledge Base, "Set up the forecast tool", updated 2026-09-09.
[^sloftfc]: Salesloft, "Defining sales forecast categories", 2021-12-20 (vendor).
[^sslip]: Salesloft, "What is deal slippage", 2020-01-09 (vendor).
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^ktri17]: Kellogg, "Using pipeline conversion rates as triangulation forecasts", Kellblog, 2017-11-14.
[^kupside]: Kellogg, "How to sales manage upside and unlikely deals", Kellblog, 2018-07.
[^kboard]: Kellogg, "How to present a quarterly sales forecast to your SaaS company board", Kellblog, 2018-09.
[^kvp]: Kellogg, "How to train your VP of sales to think about the forecast", Kellblog, 2017-05-10.
[^pointnine]: Point Nine, "Sales forecasts and pipeline reviews", 2020-12.
[^balderton]: Kellogg and Lavner, "Founder's guide to B2B sales", Balderton Capital, 2023.
[^frdegnan]: First Round, "Snowflake's first sales hire on scaling from $0 to $3.5B", with Chris Degnan, 2026-02-26 (self-reported).
[^workato]: RevOps FM, ep. 36, with Cody Guymon of Workato, 2024-06-10 (self-reported).
[^gitcmr]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas summarised, no text reused).
[^gitent]: GitLab Handbook, "Enterprise area sales manager handbook", undated (CC BY-SA 4.0; ideas summarised, no text reused).
[^gartner]: Gartner, "Gartner says less than 50% of sales leaders and sellers have high confidence in forecasting accuracy", press release, 2020-02-12.
[^einstein]: Salesforce, "Salesforce introduces Sales Cloud Einstein Forecasting", press release, 2017-09-19 (vendor).
[^xactly]: Xactly, "2024 sales forecasting benchmark report", survey of 405 North American sales and finance staff, 2024-07 (vendor survey).
[^clari]: Clari, "Sales forecasting guide", blog, 2020-02-04 (vendor; no method stated).
[^fpp3]: Hyndman and Athanasopoulos, "Forecasting: principles and practice", 3rd edition, online, read 2026-12-11.
[^fildes09]: Fildes, Goodwin, Lawrence and Nikolopoulos, "Effective forecasting and judgmental adjustments", International Journal of Forecasting, 2009 (abstract; supply-chain forecasts, an analogy).
[^fildes07]: Fildes and Goodwin, "Against your better judgment?", Interfaces, 2007 (abstract; forecasting in general, not sales).
[^clouded]: Ball, "A look back at Q1 '25 public cloud software earnings", Clouded Judgement, 2025-06 (investor newsletter).
[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^ebstagtm]: Ebsta and Pavilion, "GTM Benchmarks 2025", 655,000 opportunities, 2025 (vendor).
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025 (vendor).
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22 (survey).
[^revspire]: Revspire, "Pipeline hygiene: rules, weekly checklist and metrics", updated 2026-10-27.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, corrected transcript, 2025-05-21.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^mdb10q]: MongoDB, 10-Q for the quarter ended 2026-10-31.
[^cflt]: Confluent, 10-K for fiscal 2025, filed 2026-02-11.
[^a16zpod]: Andreessen Horowitz podcast, "Predictable revenue and usage-based pricing", 2024-06-10.
[^sfsos]: Salesforce, "State of Sales", 7th edition, 2026 (vendor survey).
[^churnzero]: Lu, "Customer renewal forecast", ChurnZero, 2023-05-25, updated 2025-12-17 (vendor).
[^gainsightrc]: Gainsight, "Configure Renewal Center", 2026-11-30 (vendor product documentation).
[^czlead]: ChurnZero, "2023 customer success leadership study", 2023 (vendor survey).
[^gsindex]: Gainsight, "Highlights from the Customer Success Index 2023", 2023-10-19 (vendor survey).
[^iconiqorg]: ICONIQ, "Building the modern GTM org", survey of 150+ GTM leaders, 2026 (investor survey).
[^echai]: eChai, "How do the best companies pay reps in a hybrid or product-led motion", undated.
[^guidewire]: Guidewire Software, 10-K for fiscal 2023.

[^gitlab-rhythm]: GitLab Handbook, Commercial Sales Manager Operating Rhythm.
[^funnelcast]: Kantor, "How to reality-check hyper-accurate sales forecast claims", Funnelcast, 2025-10-19 (vendor).
[^hackernoon]: Damiri, Hackernoon, "Your customer health score is probably astrology: here's how to test it", 2026-10-27 (practitioner; simulated data).
