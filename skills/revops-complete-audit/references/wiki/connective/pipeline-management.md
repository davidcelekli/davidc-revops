---
type: Connective Topic
title: "Pipeline: stages, hygiene, coverage and win/loss"
description: "How opportunities move from creation to won or lost: stage definitions with entry and exit criteria, required fields, hygiene rules, coverage, conversion, and win/loss analysis."
status: draft
tags: [connective, sales, forecasting, pipeline]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
  - { id: kdemo, resource: /sources/kellblog-demo-not-a-stage.md }
  - { id: hsdeal, resource: /sources/hubspot-deal-pipelines.md }
  - { id: sfforecast, resource: /sources/salesforce-forecasting-elements.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: pointnine, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: firstround, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: gongbant, resource: /sources/gong-bant.md }
  - { id: wbd, resource: /sources/wbd-spiced-and-bowtie.md }
  - { id: meddicc, resource: /sources/meddicc-origin-and-elements.md }
  - { id: perk, resource: /sources/gong-perk-meddpicc-2026.md }
  - { id: spin, resource: /sources/rackham-spin-selling.md }
  - { id: challenger, resource: /sources/salesforce-challenger-summary.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: mdb10q, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: coffee, resource: /sources/coffee-meddic-in-salesforce.md }
  - { id: frdegnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: meddiccnrr, resource: /sources/meddicc-nrr-use-case.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: sfpath, resource: /sources/salesforce-path.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: hsrules, resource: /sources/hubspot-pipeline-rules.md }
  - { id: trailheadval, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: gongpush, resource: /sources/gong-close-date-pushes.md }
  - { id: sloft, resource: /sources/salesloft-pipeline-coverage.md }
  - { id: kcov, resource: /sources/kellblog-coverage-not-inverse-win-rate.md }
  - { id: k3x, resource: /sources/kellblog-coverage-over-3x.md }
  - { id: k30, resource: /sources/kellblog-coverage-short-cycles.md }
  - { id: kenough, resource: /sources/kellblog-enough-pipeline.md }
  - { id: ktogo, resource: /sources/kellblog-to-go-coverage-2021.md }
  - { id: kprog, resource: /sources/kellblog-pipeline-progression-2022.md }
  - { id: kthisnext, resource: /sources/kellblog-this-next-all-quarter-2021.md }
  - { id: ktri17, resource: /sources/kellblog-conversion-triangulation-2017.md }
  - { id: khair, resource: /sources/kellblog-rolling-hairball.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: tunguz, resource: /sources/tunguz-pipeline-analysis-2022.md }
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: rcoop, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: sfcat, resource: /sources/salesloft-forecast-categories.md }
  - { id: gongwr, resource: /sources/gong-win-rate-definition.md }
  - { id: dream, resource: /sources/dreamdata-win-rate.md }
  - { id: lenny, resource: /sources/lenny-poyar-free-to-paid-2023.md }
  - { id: jolt, resource: /sources/hbr-dixon-mckenna-indecision-2022.md }
  - { id: dixonpod, resource: /sources/lenny-dixon-jolt-2024.md }
  - { id: cv, resource: /sources/corporate-visions-win-loss-feedback.md }
  - { id: clozd, resource: /sources/clozd-crm-loss-reasons.md }
  - { id: fwl, resource: /sources/forrester-win-loss-buyer-feedback-2025.md }
  - { id: clozdg, resource: /sources/clozd-win-loss-guide.md }
  - { id: cvg, resource: /sources/corporate-visions-win-loss-guide.md }
  - { id: klue, resource: /sources/klue-win-loss-program.md }
  - { id: crayon, resource: /sources/crayon-state-of-ci-2025.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: gitrenew, resource: /sources/gitlab-commercial-enablement.md }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: hspipes, resource: /sources/hubspot-object-pipelines.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: a16zpod, resource: /sources/a16z-usage-predictable-revenue.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: phsales, resource: /sources/posthog-handbook-new-sales.md }
  - { id: phcrm, resource: /sources/posthog-handbook-crm.md }
  - { id: duoblog, resource: /sources/duolingo-resurrected-users-2017.md }
  - { id: ugout, resource: /sources/usergems-outreach-case.md }
  - { id: uggh, resource: /sources/usergems-greenhouse-case.md }
  - { id: fleet, resource: /sources/fleet-handbook-closed-lost.md }
  - { id: glchamp, resource: /sources/gitlab-handbook-usergems-champions.md }
x-revops-relations:
  - { rel: part_of, to: /stages/sales-deal-execution.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "stage definitions, hygiene rules and the weekly exception reports" }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "validation rules, required fields and automations" }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "coverage, conversion and win-rate analysis" }
  - { rel: governed_by, to: /connective/lead-lifecycle.md }
  - { rel: governed_by, to: /connective/icp-segmentation-territories.md }
  - { rel: runs_on, to: /connective/data-model.md }
---

# Pipeline: stages, hygiene, coverage and win/loss

## Summary

**Scope.** Everything that happens to an opportunity from creation to won or lost: stages and their exit criteria, required fields, hygiene, coverage, conversion and win/loss. This page is the home of stage definitions and coverage rules; forecast categories and methods are on [Revenue forecasting](revenue-forecasting.md).

**What good looks like**

- **Buyer-verified stages.** Each stage names something the buyer has done and could confirm if asked, with written exit criteria every seller applies the same way.[^kdemo][^firstround] The CRM enforces the few fields that prove each stage; on-screen guidance alone doesn't.[^sfpath][^sfval]
- **Honest close dates.** No past close dates, every push counted, a twice-pushed date reconfirmed with the buyer, and stalled deals closed lost.[^revspire][^gitlab] One operator auto-closed deals after 90 days without activity on a 40–60 day cycle (operator practice).[^operator] In one vendor's data, 31% of open opportunities were past their close date.[^ebsta24]
- **Coverage from history, not a rule.** Required coverage is 1 ÷ the share of pipeline open at a fixed point, such as week 3, that closed won in past quarters. 3 times is folklore; one company hit plan on about 2.5 times.[^kcov] It is set separately for new business, expansion and renewal.[^k3x]
- **One written win-rate definition.** It states where counting starts, count or value, and keeps no-decision deals in lost or reports a broad rate beside the narrow one.[^dream][^kderail] New business and expansion are reported apart: 19% against 45% in one vendor dataset.[^ebsta]
- **Loss reasons from buyers.** Reasons name causes, with no decision as its own reason, and a sample of buyers is interviewed. CRM reasons matched buyers' accounts 15% of the time in one vendor's data.[^clozd][^cvg]

**Top failure modes:** [Stages describe seller activity](../failure-modes/seller-activity-stages.md), [Stale pipeline left open](../failure-modes/stale-pipeline.md), [Fixed coverage rule](../failure-modes/fixed-coverage-rule.md), [Win rate without a definition](../failure-modes/undefined-win-rate.md), [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md).

**Owners:** usually [sales operations](../roles/sales-operations.md) for rules and hygiene, the [CRM administrator](../roles/crm-administrator.md) for enforcement, and a [RevOps analyst](../roles/revops-analyst.md) for coverage and conversion. **Stage:** [Sales and deal execution](../stages/sales-deal-execution.md).

## Scope

From the moment an opportunity is created until it is won or lost, for new business, expansion and renewal. It starts where [Lead lifecycle](lead-lifecycle.md) ends: an SQL becomes an opportunity, and an SQO is the first stage sales has accepted. Forecasting is on [Revenue forecasting](revenue-forecasting.md), the forecast and hygiene meetings on [Operating cadences](operating-cadences.md), and deal approvals on [Deal desk](../areas/deal-desk.md).

## Operator view

From the maintainer's interviews, mainly about a small company selling a technical product to technical buyers. Stage and field names are paraphrased.[^operator]

- **Opportunity creation:** a BDR creates the opportunity while qualifying a lead; it becomes a sales qualified opportunity when the AE accepts it at handoff. AEs can also create opportunities directly.
- **Two stage sets:**
  - New business and upsell: an early screen, needs discovery, a value case, a hands-on trial, a commercial offer, then won or lost.
  - Renewal: a health check, the renewal conversation, pricing and terms, then won or lost.
- **Qualification:** MEDDPICC only at the larger companies. The small company used a short checklist: money, what the buyer wanted to do and why, whether their team could implement it, and timing. Implementation ability mattered because the buyer had to build on the product.
- **Fields required to leave each stage, enforced by validation rules:**

  | Stage | Required before leaving it |
  |---|---|
  | Early screen | market sector; for new business, the checklist answers |
  | Needs discovery | nothing |
  | Value case | an executive backer and an internal advocate (linked contacts), a dated trigger event, data-sensitivity and privacy-agreement questions |
  | Hands-on trial | line items attached, technical sign-off, forecast status |
  | Commercial offer | main quote attached and matching the contract; value equal to the yearly contract amount; invoicing and payment conditions; start date; agreed terms |

- **Hygiene:**
  - Deals with no activity or engagement for 90 days closed as lost automatically. On a 40–60 day cycle this worked as a quarterly clean-up; the window should follow the cycle.
  - Each close-date push increased a counter and needed a reason and a next step. A push out of the quarter moved the deal to best case, and a deal pushed more than twice couldn't be commit.
  - Past a set number of pushes the manager was alerted; manager and rep then requalified the deal with fresh evidence, or closed it lost or moved it to nurture.
  - Open deals older than 1.5 to 2 times the usual cycle were flagged for review.
- **Coverage:** set separately for new business, expansion and renewal, informed by benchmarks from similar companies. With a 30% win rate, about 4.5 times on a clean pipeline (roughly 3 times plus a buffer); volume businesses with lower win rates or many stale deals ran 6–7 times. Enterprise reps carried more open deals so a slipping deal could be replaced.
- **Coverage in planning:** RevOps worked out how many open deals were needed at the start of each quarter from win rates, cycles and coverage. That set pipeline-creation targets and the top-down side of the headcount plan (see [ICP, segmentation and territories](icp-segmentation-territories.md)).
- **Win rate:** won ÷ (won + lost). Duplicates, vendors pitching the company and records that were never real deals were left out; qualified deals that ended in no decision or went silent stayed in lost.
- **Loss reasons:** taken from call-transcript analysis with the rep's notes, then categorised. The rep's reason stayed in the notes; buyer feedback was added alongside, and the category changed if the buyer's account showed a different cause.
- **Opportunity types at a usage-priced company:** new business and upsell were credited on the full amount, renewals on the increase only, and automatic renewals not at all. Types and amounts therefore have to separate new, expansion and renewal revenue (worked example in [Lead lifecycle](lead-lifecycle.md)).

## How it works

### Stages, and their entry and exit criteria

- **Buyer progress, not seller activity.** One practitioner's test: can you confirm the stage by asking the buyer? "Need established" passes; "demo given" doesn't.[^kdemo] Some CRM defaults mix the two, such as "presentation scheduled" next to "decision maker bought-in".[^hsdeal]
- **Each stage needs** entry and exit criteria applied the same way by every seller, the fields that prove them, and a mapping to one forecast category (in Salesforce: pipeline, best case, commit, omitted, closed).[^firstround][^sfforecast] Probabilities come from your own history, and if exceptions become common the stages are redesigned.[^pointnine]
- **How many stages.** A basic early-stage funnel has five: meeting set, meeting held, qualified, an optional trial or pilot, closed won.[^firstround] GitLab publishes a seven-stage enterprise design; leaving discovery stamps the date and value, so size at qualification can be compared with size at close, and a stalled deal is closed and reopened if the buyer returns.[^gitlab] A YC partner argues the founder-stage funnel should run through implementation, because six-figure deals at his company went unused by renewal.[^koomen]
- **Renewals.** HubSpot's rule is a separate pipeline only when the stages differ;[^hspipes] renewal work usually does, so one operator used its own stage set (see Operator view).[^operator] No source publishes a standard renewal stage list.[^gainsight] Create the renewal opportunity automatically when the deal is won, with term and auto-renewal fields;[^sfben][^revrenew] GitLab's smaller-account team starts at day 270 of an annual term.[^gitrenew] Keep the original due date and the renewable amount apart from the close date; they are the base for gross and net renewal rates.[^gainsight]

**Goes wrong:** [Stages describe seller activity](../failure-modes/seller-activity-stages.md); CRM default stages and probabilities never rewritten;[^hsdeal] [Renewals worked late](../failure-modes/renewals-worked-late.md).

### Qualification methods

A qualification method lists what the seller must learn; stages say when each part must be known.

| Method | What it captures | Usual fit | Evidence |
|---|---|---|---|
| BANT | budget, authority, need, timeline | short cycles, lead screening[^gongbant] | none on effectiveness[^gongbant] |
| SPICED | situation, pain, impact, critical event, decision | recurring revenue, including renewals[^wbd] | vendor, no numbers[^wbd] |
| MEDDIC / MEDDPICC | metrics, economic buyer, decision criteria and process, paper process, pain, champion, competition | complex mid-market and enterprise[^gongbant] | vendor case data, correlation only[^perk] |
| SPIN | situation, problem, implication, need-payoff questions | large, complex sales | research from observed calls, read through summaries[^spin] |
| Challenger | teach, tailor, take control | complex sales | a CEB survey of about 6,000 reps, read second-hand[^challenger] |

- **Origins.** MEDDIC is credited to PTC in 1996; paper process and competition were added later.[^meddicc] Snowflake's first sales leader used MEDDPICC as the shared method at every management level.[^frdegnan]
- **Make it checkable.** Give each element a status, and count it "validated" only when the buyer has confirmed it. One published design has one hard gate (economic buyer and pain before proposal) and soft warnings elsewhere.[^coffee]
- **Technical qualification.** When the buyer must build on the product, add a technical win: the buyer's technical people, including security, confirm fit.[^gitwin] One operator required sales-engineer sign-off before the trial stage could be left.[^operator] A product-led company asks about data-processing agreements and security review when qualifying.[^posthog]
- **Renewals and expansion** are qualified as deals of their own, with the champion re-tested.[^meddiccnrr]
- **Evidence:** no independent study shows MEDDPICC causes higher win rates. At one vendor's customer, deals above 80% completeness won about three times as often as those below 50%, a correlation.[^perk]

**Goes wrong:** elements marked known on the rep's belief;[^coffee] no economic buyer late in the deal, see [Single-threaded deals](../failure-modes/single-threaded-deals.md);[^meddicc] technical fit assumed.[^gitwin]

### Required fields and enforcement

- **Fields grow with the stage.** By proposal, the quote and products are attached and the amount matches the quote.[^sfval][^operator] Closed won needs the contract, win reason and competitors; closed lost a reason from a list, the competitor, and written detail above a size line. Every opportunity carries a type from creation.[^gitlab]
- **The competitor field** is the one most often missing: 44% of competitive-intelligence teams in one vendor survey can't see competitors in the CRM.[^crayon]
- **Usage-priced deals** keep the committed amount and expected consumption in separate fields,[^revengine] matching how Snowflake and Confluent separate committed capacity from on-demand use.[^snowflake][^cflt]
- **Showing is not enforcing.** Salesforce Path shows key fields without requiring them.[^sfpath] Enforce through validation rules, or HubSpot stage-required properties and pipeline rules, which can also block skipped stages and backward moves.[^sfval][^hsdeal][^hsrules] Published example rules: no past close dates (on new or changed records), products before an early stage, approval to close large deals.[^sfval][^trailheadval] Write one rule per scenario, with a bypass for data loads.[^trailheadval][^coffee]
- **Don't over-gate.** Sellers spend about 40% of their time selling in one vendor survey, and each required field comes out of it;[^sfsos] placeholder values are the symptom.[^ktogo] Skipped stages were 29% of opportunities and 46% less likely to close in one vendor's data.[^ebsta24]

**Goes wrong:** [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md); amounts typed by hand instead of from the quote;[^sfval] a rule blocking past dates just produces made-up future dates unless pushes are counted.[^rcoop]

### Pipeline hygiene

- **Close dates:** none in the past; count every push. Win rates fall once a date moves 30 days or more.[^gongpush] Reconfirm a twice-pushed date with the champion and lower its category; no deal is pushed more than twice without a manager review.[^revspire] A large deal slipping two quarters is a suspect, three confirms it.[^khair]
- **Close plans:** the operator traced most pushes to seller-set dates, no access to power, unplanned procurement, legal and security steps, and no compelling event; the fix is a mutual action plan with owners and dates to signature.[^operator][^sfcat]
- **Age and stalls:** thresholds vary and none has evidence behind it: twice the average cycle,[^sloft] or past the 75th percentile time in stage for won deals.[^revspire] Deals with no dated next step are closed lost.[^pointnine] Auto-close early-stage deals with no activity; warn first on later stages.[^rcoop]
- **Calendar gate:** at GitLab, entering month 2 of a quarter, every current-quarter deal must be best case or commit, or its date moves out.[^gitcmr]
- **Rhythm:** practitioners disagree. One suggests 30 minutes a week of updates; another formal scrubs before weeks 3, 6 and 9, warning that continuous scrubbing drifts into none.[^firstround][^ktri17] Weekly-updated deals were 17% more likely to close in one vendor's data.[^ebsta24] The meeting itself is on [Operating cadences](operating-cadences.md).

**Goes wrong:** [Stale pipeline left open](../failure-modes/stale-pipeline.md), because closing dead deals lowers the rep's pipeline;[^rcoop] deals pulled into the quarter, then slipped.[^gitcmr]

### Pipeline coverage: how to calculate it

**Coverage = open qualified pipeline due to close in the period ÷ what is still left to sell.** Tracked weekly in the quarter, Kellogg calls it to-go coverage.[^ktogo] Count only accepted pipeline, remove stale deals, and count new business, expansion and renewal separately.[^k3x][^sloft]

- **How much is needed comes from history.** Take the pipeline open at a fixed point in past quarters (for example week 3), see what share closed won in the quarter, and invert it. 34% conversion means about 2.9 times; Kellogg's last company hit plan on about 2.5 times.[^kcov]
- **The 3 times rule** implies winning a third of pipeline and has no independent evidence behind it; one divided by win rate leaves out slips.[^kcov] A vendor suggests 4–7 times for enterprise teams winning 15–25%.[^sloft]
- **Buffers.** Fixed-point conversion already includes slippage.[^kcov] Needing more than 3 times usually points to uncleaned or low-quality pipeline, or reps holding accounts they don't work; clean first.[^k3x] Survey and practitioner figures are on [Pipeline coverage](../metrics/pipeline-coverage.md).
- **Three horizons.** Read this-quarter, next-quarter and all-quarters pipeline together each week: a slip shows as this quarter down and next up with the total flat. Start each quarter with about 3 times next-quarter coverage.[^kthisnext] Keep quarterly snapshots and read them as a progression chart.[^kprog]
- **Short cycles:** with a cycle of about a month, measure monthly and forecast in layers.[^k30] **Long cycles:** look two quarters ahead.[^sloft] Kellogg's rough ranges give enterprise reps 6–8 deals this quarter and 12–15 in total, against 10–12 and 15–20 for smaller-deal reps.[^kenough]
- **Cycles and conversion together:** if conversion holds but cycles double, pipeline expected this quarter may close about half a year later.[^tunguz]
- **By type and source:** expansion can convert near or above 100%;[^k3x] renewals are tracked against the renewable base;[^gainsight] usage-priced businesses apply coverage to committed new business only.[^revengine] Sources convert differently; one vendor's efficiency index puts partner referral at 1.3 and paid at 0.68.[^ebstagtm]
- **Named examples:** Rippling built pipeline from a human-led outbound team;[^rippling] Atlassian relies on low-touch demand, with sales on large-account expansion;[^atlassian] GitLab managers review each rep's next-quarter coverage with a gap plan.[^gitcmr]

**Goes wrong:** [Fixed coverage rule](../failure-modes/fixed-coverage-rule.md); the multiple raised to cover stale pipeline;[^k3x] rolling four-quarter views that let slipping deals hide.[^kthisnext]

### Conversion and win rates

- **Measure by cohort.** Follow the deals that entered a stage in a period to the end; for planning, Kellogg prefers a cohort close rate.[^kderail]
- **State the definition:** where counting starts, count or value, cohort or period, and how no-decision deals are treated.[^gongwr][^dream]
- **Exclusions:** leave out only records that were never real deals (duplicates, vendors pitching you, junk) through separate end stages, as GitLab's "unqualified" and "duplicate" stages work.[^gitlab][^operator] Lock them after acceptance and report their use, or they hide losses.[^unsourced]
- **Keep no decision in lost,** or report both rates: dropping no-decision deals moved one example from 30% to 37.5%;[^dream] Kellogg's narrow and broad rates for the same deals were 66% and 4%.[^kderail]
- **Separate the motions:** 19% for new business and 45% for expansion in one vendor's benchmark.[^ebsta] Product-led companies measure free-to-paid on cohorts, apart from sales win rates.[^lenny] A founder-led company can treat a steady 15–25% win rate as the sign founder selling has done its job.[^kazanjy] Cycle figures are on [Sales cycle length](../metrics/sales-cycle-length.md).

**Goes wrong:** [Win rate without a definition](../failure-modes/undefined-win-rate.md); no-decision deals dropped;[^dream] motions mixed into one average.[^ebsta]

### Won and lost reasons, and win/loss analysis

- **No decision is the biggest hidden loss.** 40–60% of deals end with buyers who never decided;[^jolt] in one analysis of 2.5 million conversations, 44% of those were status-quo preference and 56% indecision.[^dixonpod] 24% of deals recorded as lost to a competitor were, to the buyer, a decision not to buy.[^cv]
- **Rep reasons are unreliable,** though only vendors have measured it: CRM reasons matched the buyer's account 15% of the time, and 44% named an outcome rather than a cause.[^clozd] Seller and buyer reasons differ 50–70% of the time in another vendor's data.[^cv]
- **Structure:** a short list of causes with no decision as its own reason, more than one reason allowed, the competitor required on competitive losses, and win reasons too.[^clozd][^gitlab]
- **Ask buyers:** 15–30 minute interviews on strategic deals, short surveys after close, call-transcript analysis, ideally through a third party,[^fwl] within 30 days.[^cvg] Interviews get 15–30% acceptance against 3–5% for surveys, and 25–30 per segment show the pattern.[^clozdg] Human interviews suit strategic deals, AI-led interviews the rest.[^klue]
- **Keep both reasons.** One vendor tracks a "truth rate", how often the CRM reason matches the buyer's,[^cvg] which needs the rep's reason kept beside the buyer-confirmed one.[^operator]

**Goes wrong:** [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md); reasons from the rep alone instead of notes, transcripts and buyer feedback.[^clozdg]

### Lost deals: when to come back

Closing a deal honestly and coming back to it later are two separate rules. PostHog closes any deal with no specific next step; waiting for the customer to return is not a next step.[^phsales] GitLab, at closed lost, asks the seller to find a time to follow up, using the expiry date of the buyer's current contract, and opens a new opportunity if the buyer re-engages.[^gitlab] Many lost reasons expire: 40–60% of deals end with buyers who never decided,[^jolt] budgets reset, and a competitor's contract comes up for renewal.

- **Record when to come back, not only why.** A revisit date set from the reason (the competitor's contract end, the buyer's next budget cycle, the release that closes a product gap), an owner, and an explicit "do not revisit" for reasons that don't expire. GitLab records the product area on product-maturity losses;[^gitlab] PostHog has lost renewals set a reminder tied to a roadmap change.[^phcrm]
- **Reopen or start again.** Fleet reopens the original opportunity if the buyer re-engages within 90 days, and reviews every deal lost the previous week in a weekly "Closed (for now)" meeting.[^fleet]
- **A returning buyer is a new opportunity, linked to the old loss,** so the [Lost-deal return rate](../metrics/lost-deal-return-rate.md) and the win rate of returned deals can be measured.[^gitlab]
- **Former champions who change jobs** are a second list. GitLab creates a lead at the new company and puts recent moves to strong-fit accounts first.[^glchamp] Vendors report pipeline from tracking job moves, with no control group: about $1.2 million of pipeline from 5,000+ tracked moves at one customer, $1.6 million won across 27 opportunities at another.[^ugout][^uggh]
- **Measure returns, not only re-contacts.** Duolingo defines a return by a fixed absence window and found returning users less likely than new ones to stay; the same discipline applies to reopened deals.[^duoblog] No published study compares the win rate of reopened B2B deals with new business.

**What good looks like:**
- Every closed-lost record has a cause-level reason, a revisit date or "do not revisit", and an owner.[^gitlab]
- Deals with no next step are closed, not parked open until the revisit date.[^phsales]
- One person works a short, ranked list of losses whose date has passed, late-stage losses first, each with the dated reason for returning.[^unsourced]
- Returned opportunities are linked to the loss and their win rate is reported beside the overall win rate.[^gitlab]
- **By company type:** enterprise deals revisit around the competitor's contract term; high-volume and product-led teams automate the revisit and keep sellers for late-stage losses.[^unsourced]

**Common issues, root causes and fixes:**
- **Issue:** lost deals whose reason has expired are never revisited. Root cause: closed lost records a reason but no date or owner. Fix: a revisit date set from the reason, and a ranked list on a fixed rhythm. See [Lost deals never reopened](../failure-modes/lost-deals-never-reopened.md).[^gitlab]
- **Issue:** the payoff of revisiting can't be shown. Root cause: returning buyers' deals aren't linked to the old loss, or are counted as new logos. Fix: link them and report the return rate by reason.[^gitlab]
- **Issue:** lost accounts sit with sellers who have left. Root cause: no reassignment on departure. Fix: reassign before the list goes out.[^unsourced]
- **Issue:** sellers re-contact deals lost for no need or poor fit. Root cause: no "do not revisit" rule. Fix: mark reasons that don't expire.[^unsourced]

**Metrics teams usually watch:**
- [Lost-deal return rate](../metrics/lost-deal-return-rate.md), by loss reason and stage lost at.
- Win rate of returned opportunities, beside the overall [Opportunity win rate](../metrics/opportunity-win-rate.md).
- [Loss reason quality](../metrics/loss-reason-quality.md): a revisit can't be planned on a blank reason.

### Opportunity types: new, expansion and renewal

- **Types and amounts must separate new, expansion and renewal revenue,** because commission, coverage and win rates differ.[^operator] GitLab's types: new account, new subscription at an existing account, add-on, and renewal, where only the change counts as new value.[^gitlab]
- **Usage-priced businesses** also separate commitment from expected consumption.[^revengine] An "expansion" there can be a new commitment, an early renewal or more consumption: Snowflake's customers sign one- to four-year capacity contracts or use on-demand.[^snowflake] MongoDB bills self-serve customers monthly in arrears while sales-led customers sign annual contracts.[^mdb10q]
- **Multi-product companies** add overlay opportunities: Rippling's product AEs co-sell with new-logo reps and account managers.[^rippling]
- **Expansion is large:** in one vendor's 2025 report, 52% of new revenue came from existing accounts.[^ebstagtm]

**Goes wrong:** types not separated, so renewals and add-ons lack a prior amount;[^gitlab] automatic renewals created as worked opportunities flood the pipeline.[^operator]

## What good looks like by segment

Only segments where practice really differs are listed.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | founder sells; little history | about five stages with exit criteria, tracked from day one, in a spreadsheet if need be;[^firstround] the funnel runs through implementation[^koomen] | deals closed that nobody uses by renewal[^koomen] |
| [SMB](../segments/smb.md) and [simple deals](../segments/simple-deal.md) | short cycles, high volume | light qualification such as BANT;[^gongbant] monthly coverage;[^k30] automated auto-close[^rcoop] | quarterly coverage read on day one of a 30-day-cycle business[^k30] |
| [Enterprise](../segments/enterprise.md) and [complex deals](../segments/complex-deal.md) | long cycles, buying groups, technical risk | buyer-verified stages with a technical win;[^gitlab][^gitwin] two-quarter coverage view;[^sloft] managers check large deals slipping two quarters[^khair] | single-threaded late-stage deals; 30 large deals per rep[^kenough] |
| [Product-led](../segments/plg.md) and [hybrid motion](../segments/hybrid-motion.md) | sales enters from product data | opportunity opened from usage and billing thresholds;[^posthog] free-to-paid kept apart from sales win rate[^lenny] | self-serve and sales funnels counted twice[^unsourced] |
| [Usage-based](../segments/usage-based.md) | revenue follows consumption | committed and expected consumption in separate fields;[^revengine] coverage on committed new business only;[^revengine] no settled method yet[^a16zpod] | one amount field mixing commitment and consumption[^unsourced] |
| [Sensitive data](../segments/sensitive-data.md) | security and privacy reviews | data-processing and security questions asked at qualification[^posthog][^operator] | close dates pushed for review at the last stage[^unsourced] |

## Metrics

- [Pipeline coverage](../metrics/pipeline-coverage.md): whether open pipeline can reach the target.
- [Opportunity stage conversion](../metrics/opportunity-stage-conversion.md): whether each stage predicts the next.
- [Opportunity win rate](../metrics/opportunity-win-rate.md): won ÷ closed, with a stated definition.
- [Sales cycle length](../metrics/sales-cycle-length.md): acceptance to close.
- [Close-date push rate](../metrics/close-date-push-rate.md): how honest close dates are.
- [Commit slip rate](../metrics/commit-slip-rate.md): how much of commit didn't close.
- [Stage field completeness](../metrics/stage-field-completeness.md): whether stage evidence is recorded.
- [Loss reason quality](../metrics/loss-reason-quality.md): whether losses can be learned from.
- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md): whether renewals start early enough.
- [Lost-deal return rate](../metrics/lost-deal-return-rate.md): whether lost deals whose reason expired come back.

## Failure modes

- [Stages describe seller activity, not buyer progress](../failure-modes/seller-activity-stages.md)
- [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md)
- [Stale pipeline left open](../failure-modes/stale-pipeline.md)
- [Fixed coverage rule](../failure-modes/fixed-coverage-rule.md)
- [Win rate without a definition](../failure-modes/undefined-win-rate.md)
- [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md)
- [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md)
- [Lost deals never reopened](../failure-modes/lost-deals-never-reopened.md)

## Auditor questions

- **PIP-Q01** Walk me through your opportunity stages. For each, what has the buyer done to be in it?
  - Listen for: [Stages describe seller activity, not buyer progress](../failure-modes/seller-activity-stages.md)
- **PIP-Q02** Which qualification method do you use, and how is it mapped to stages and fields?
  - Listen for: [Stages describe seller activity, not buyer progress](../failure-modes/seller-activity-stages.md)
- **PIP-Q03** What must be filled in before a deal can move stage, and what stops a rep moving it
  without?
  - Listen for: [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md)
- **PIP-Q04** What happens to a deal whose close date has passed, or that has had no activity for a
  month?
  - Listen for: [Stale pipeline left open](../failure-modes/stale-pipeline.md)
- **PIP-Q05** What coverage do you target, and where did that number come from?
  - Listen for: [Fixed coverage rule](../failure-modes/fixed-coverage-rule.md)
- **PIP-Q06** How do you calculate win rate? Where do no-decision deals go?
  - Listen for: [Win rate without a definition](../failure-modes/undefined-win-rate.md)
- **PIP-Q07** How are loss reasons recorded, and who checks them?
  - Listen for: [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md)
- **PIP-Q08** Do you ask buyers why you won or lost? What changed because of it?
  - Listen for: [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md)
- **PIP-Q09** How are new business, expansion and renewal kept apart in pipeline, coverage and win
  rate?
  - Listen for: [Win rate without a definition](../failure-modes/undefined-win-rate.md)
- **PIP-Q10** How do you cover consumption revenue with pipeline, as opposed to committed contracts?
  (Forecasting it is FCS-Q07.)
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md)
  - Listen for: [Fixed coverage rule](../failure-modes/fixed-coverage-rule.md)
- **PIP-Q11** When does a self-serve account become an opportunity, and what stage does it start in?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md)
- **PIP-Q12** What automations run on opportunities, and who reviews pipeline each week?
  - Listen for: [Stale pipeline left open](../failure-modes/stale-pipeline.md)
- **PIP-Q13** Do renewals have their own stages? When, and how, is a renewal opportunity created?
  - Listen for: [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md)
- **PIP-Q14** What happens to a deal's forecast category when its close date is pushed? Can a
  deal pushed several times stay in commit?
  - Listen for: [Stale pipeline left open](../failure-modes/stale-pipeline.md)
- **PIP-Q15** What is left out of win rate, how is it marked, and who can mark it?
  - Listen for: [Win rate without a definition](../failure-modes/undefined-win-rate.md)
- **PIP-Q16** How do you confirm the buyer can technically use the product, and who signs that
  off?
  - Ask if: [API product](../segments/api-product.md), [Data product](../segments/data-product.md), [Enterprise](../segments/enterprise.md)
  - Listen for: [Stages describe seller activity, not buyer progress](../failure-modes/seller-activity-stages.md)
- **PIP-Q17** When a buyer interview gives a different loss reason, what happens to the CRM
  reason?
  - Listen for: [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md)

- **PIP-Q18** When a deal is lost for timing, budget, no decision or to a competitor, who decides when
  to come back to it, and where is that date recorded?
  - Listen for: [Lost deals never reopened](../failure-modes/lost-deals-never-reopened.md)
- **PIP-Q19** When a lost buyer, or a former champion at a new company, comes back, how is the new
  opportunity linked to the old one, and do you know how often lost deals return and win?
  - Listen for: [Lost deals never reopened](../failure-modes/lost-deals-never-reopened.md)

## Evidence gaps

- **Reopened deals:** no research, filing or dated survey compares the win rate of reopened lost deals with new business; job-change figures come from vendor case studies without control groups.
- **Coverage multiples:** no independent benchmark by segment. 3 times is folklore, 4–7 times for enterprise is vendor arithmetic, and buffers rest on the operator and vendor arithmetic.
- **Stage design:** the buyer-verified principle rests on practitioners and one company's handbook; Forrester and SiriusDecisions primary work wasn't found. No standard renewal stage list or creation point exists.
- **Qualification methods:** SPIN and Challenger research was read through summaries; MEDDPICC, SPICED and BANT have only vendor or correlational evidence.
- **Hygiene thresholds:** no source gives evidence for any auto-close window, age or push threshold. Practitioners disagree on weekly hygiene versus three formal scrubs a quarter.
- **Loss reasons:** only win/loss vendors have measured rep against buyer reasons, and no source says whether to overwrite the CRM reason after an interview.
- **Cross-company figures** (win rates, slippage, stage skips) come from one vendor's customer CRMs and investor surveys, which disagree on whether cycles are lengthening. No public company discloses its own win rate or coverage.
- **Usage-based, services-heavy and partner pipelines:** one practitioner framework plus filings; an investor podcast says no settled method exists.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^kazanjy]: Lenny's Podcast, "Founder-led sales", with Pete Kazanjy, 2022-12-15 (self-reported).
[^kdemo]: Kellogg, "Sorry, but demo is not a sales cycle stage", Kellblog, 2021-12-15.
[^hsdeal]: HubSpot Knowledge Base, "Set up and customize your deal pipelines and deal stages", updated 2026-10-22.
[^sfforecast]: Salesforce Help, "Salesforce forecasting elements", undated.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^pointnine]: Point Nine, "Sales forecasts and pipeline reviews", 2020-12.
[^firstround]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^gongbant]: Costet, "BANT", Gong blog, 2022-09-19.
[^wbd]: Winning by Design, "The SPICED framework", 2022-04-15, and "Bowtie standard", 2026-01-22 (vendor).
[^meddicc]: MEDDICC, "Who created MEDDIC" and home page, undated.
[^perk]: Gong customer story, MEDDPICC adoption and win rates, 2026-11-19 (vendor).
[^spin]: Rackham, SPIN Selling, 1988; Huthwaite International interview, 2026.
[^challenger]: Bennett, "Challenger sales model", Salesforce blog, 2017-03-22, summarising CEB research.
[^cflt]: Confluent, 10-K for fiscal 2025, filed 2026-02-11.
[^mdb10q]: MongoDB, 10-Q for the quarter ended 2026-10-31.
[^coffee]: Camplejohn, "How to implement MEDDIC framework inside Salesforce CRM", Coffee, 2026-04-30.
[^frdegnan]: First Round, "Snowflake's first sales hire on scaling from $0 to $3.5B", with Chris Degnan, 2026-02-26 (self-reported).
[^meddiccnrr]: MEDDICC, "Increase NRR" use case, undated.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^sfpath]: Salesforce Help, "Guide users with Path", undated.
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^hsrules]: HubSpot Knowledge Base, "Set up pipeline rules", updated 2026-09-09.
[^trailheadval]: Salesforce Trailhead, "Implement best practices" (validation rules), undated.
[^gongpush]: Gong Labs, "Your CRM close date isn't giving you the full picture", 2021-06-24 (vendor).
[^sloft]: Salesloft, "Pipeline coverage ratio", 2026-06-19 (vendor).
[^kcov]: Kellogg, "Target pipeline coverage is not the inverse of win rate", Kellblog, 2024-06-09.
[^k3x]: Kellogg, "What a pipeline coverage target of >3x says to me", Kellblog, 2021-03-13.
[^k30]: Kellogg, "What do pipeline coverage and forecast mean when your sales cycle is 30 days?", Kellblog, 2023-07-26.
[^kenough]: Kellogg, "Do we have enough pipeline?", Kellblog, 2019-11-01.
[^ktogo]: Kellogg, "Using to-go coverage to understand pipeline", Kellblog, 2021-04-30.
[^kprog]: Kellogg, "The pipeline progression chart", Kellblog, 2022-05-14.
[^kthisnext]: Kellogg, "Using this/next/all-quarter analysis to understand your pipeline", Kellblog, 2021-04-30.
[^ktri17]: Kellogg, "Using pipeline conversion rates as triangulation forecasts", Kellblog, 2017-11-14.
[^khair]: Kellogg, "Detecting and eliminating the rolling hairball", Kellblog, 2017-07-20.
[^kderail]: Kellogg, "Win rates, close rates and milestone vs. cohort analysis", Kellblog, 2017-11-09.
[^tunguz]: Tunguz, "Pipeline analysis playbook", 2022-08-18.
[^revspire]: Revspire, "Pipeline hygiene: rules, weekly checklist and metrics", updated 2026-10-27.
[^rcoop]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^sfcat]: Salesloft, "Defining sales forecast categories", 2021-12-20 (vendor).
[^gongwr]: Gong, win rate definition and win/loss analytics help, undated (vendor).
[^dream]: Dean, "Win rate: how to calculate and improve your B2B win rate", Dreamdata, 2026-10-30 (vendor).
[^lenny]: Poyar and Rachitsky, "What is a good free-to-paid conversion rate?", 2023-08-01.
[^jolt]: Dixon and McKenna, "Stop losing sales to customer indecision", Harvard Business Review, 2022-06-24.
[^dixonpod]: Lenny's Podcast, "The surprising truth about what closes deals", with Matt Dixon, 2024-05-30.
[^cv]: Corporate Visions, "Using customer feedback to find and fix seller blind spots", 2026-03-16 (vendor).
[^clozd]: Clozd, "5 lies your CRM is telling you about your buyers", 2023-04-21 (vendor).
[^fwl]: Forrester, "Your secret weapon for your win/loss program", 2025-12-05.
[^clozdg]: Kaestner, "Win-loss analysis guide", Clozd, updated 2026-08 (vendor).
[^cvg]: Rius, "How to conduct win-loss analysis", Corporate Visions, updated 2026-07-30 (vendor).
[^klue]: McQueen, "What is win-loss analysis, and how do you build a program?", Klue, 2026-07-20 (vendor).
[^crayon]: Crayon, "2025 State of CI report", 2025 (vendor survey).
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^gitrenew]: GitLab Handbook, "Commercial sales enablement", modified 2026-10-30.
[^gitcmr]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas summarised, no text reused).
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30 (vendor product documentation).
[^hspipes]: HubSpot Knowledge Base, "Set up and manage object pipelines", updated 2026-10-22.
[^sfben]: Cook, "Launch renewal opportunities with Salesforce Flow", Salesforce Ben, 2023-02-13.
[^revrenew]: Ignacio, "How to manage renewals in Salesforce?", RevOps Impact, 2023-04-03.
[^a16zpod]: Andreessen Horowitz podcast, "Predictable revenue and usage-based pricing", 2024-06-10.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025 (vendor).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^ebstagtm]: Ebsta and Pavilion, "GTM Benchmarks 2025", 655,000 opportunities across 387 companies, 2025 (vendor).
[^sfsos]: Salesforce, "State of Sales", 7th edition, 2026 (vendor survey).
[^koomen]: Koomen, "Enterprise sales for founders", Y Combinator, 2024-07-08.
[^rippling]: SaaStr, "The revenue playbook: Rippling's top 3 growth tactics at scale", undated (practitioner talk).
[^atlassian]: Atlassian, 10-K for fiscal 2026.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^phsales]: PostHog Handbook, "New business sales", read 2026-12-18.
[^phcrm]: PostHog Handbook, "Managing our CRM", read 2026-12-18.
[^duoblog]: Walsh, "Back from the brink: what Duolingo learned about its resurrected users", Duolingo, 2017-08-30.
[^ugout]: UserGems, customer story: Outreach, 2024-12-23 (vendor).
[^uggh]: UserGems, customer story: Greenhouse, 2024-11-12 (vendor).
[^fleet]: Fleet Device Management handbook, go-to-market operations and sales pages, read 2026-12-18.
[^glchamp]: GitLab Handbook, "UserGems" (past champions), updated 2026-09-21.
