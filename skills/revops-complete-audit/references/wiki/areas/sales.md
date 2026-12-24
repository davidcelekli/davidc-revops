---
type: Funnel Area
title: "Sales"
description: "Running qualified opportunities to signature: deal execution, the technical sale, seller roles, motion and sourcing, consumption and expansion deals, and founder-led sales."
status: stable
tags: [funnel-area, sales]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: gitlab-stage, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: ebsta25, resource: /sources/ebsta-pavilion-2025.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: consensus, resource: /sources/consensus-se-report-2026.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: ramp, resource: /sources/pocus-ramp-megan-yen-2024.md }
  - { id: ramp26, resource: /sources/ramp-60b-2026.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: gabrisko, resource: /sources/saastr-databricks-gabrisko-top10-2026.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: dietrich, resource: /sources/lenny-dietrich-atlassian-2023.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: openai, resource: /sources/openai-what-fde-means-2026.md }
  - { id: bifde, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: tnw, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: a16zfde, resource: /sources/a16z-services-led-growth.md }
  - { id: latent, resource: /sources/latent-space-fde-best-practices.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: gitent, resource: /sources/gitlab-enterprise-manager-operating-rhythm.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: mdb10q, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: mdbcall, resource: /sources/fool-mongodb-q4-fy24-call.md }
  - { id: degnan, resource: /sources/captivateiq-degnan-snowflake-comp-2026.md }
  - { id: gill, resource: /sources/gill-mongodb-usage-comp-2026.md }
  - { id: datadog, resource: /sources/datadog-10q-q3-2026.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: toast, resource: /sources/toast-10k-fy25.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: iconiqsw, resource: /sources/saastr-iconiq-state-of-software-2025.md }
  - { id: a16ztitles, resource: /sources/a16z-forward-deployed-job-titles-2026.md }
  - { id: anthropic, resource: /sources/anthropic-intl-expansion-2025.md }
  - { id: elastic, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: sfagent, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: bvp, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: frdegnan, resource: /sources/firstround-degnan-snowflake-2026.md }
x-revops-relations:
  - { rel: part_of, to: /stages/sales-deal-execution.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "stage rules, CRM process and seller reporting" }
  - { rel: owned_by, to: /roles/enablement-manager.md, note: "discovery, demo and qualification practice" }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md }
  - { rel: reviewed_in, to: /connective/revenue-forecasting.md }
  - { rel: hands_off_to, to: /areas/cpq-quoting.md, note: "SAL-H01: priced opportunity to quote" }
  - { rel: hands_off_to, to: /areas/procurement-security-review.md, note: "SAL-H03: buyer legal, security and data review" }
  - { rel: hands_off_to, to: /areas/deal-desk.md, note: "SAL-H02: non-standard discount or terms" }
  - { rel: hands_off_to, to: /areas/closed-won-handoff.md, note: "SAL-H04: signed deal to booking, provisioning and onboarding" }
  - { rel: hands_off_to, to: /areas/sdr-bdr.md, note: "SAL-H05: rejected or closed-lost opportunity back to nurture or recycle" }
  - { rel: governed_by, to: /connective/lead-lifecycle.md }
  - { rel: governed_by, to: /connective/icp-segmentation-territories.md }
  - { rel: governed_by, to: /connective/pipeline-management.md }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
  - { rel: governed_by, to: /connective/enablement-playbooks.md, note: "discovery guides, demo standards and battlecards" }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "weekly forecast call and deal reviews" }
---

# Sales

## Summary

**Scope.** Sales runs an opportunity from AE acceptance to signature or loss: deal execution, the technical sale, seller roles, motion and sources, usage-priced and expansion deals, and founder-led selling. Stage rules and coverage are on [Pipeline management](../connective/pipeline-management.md); categories and accuracy on [Revenue forecasting](../connective/revenue-forecasting.md).

**What good looks like**

- **The buying group is reached early.** New-business deals involve about 8 stakeholders in one vendor's data, and engaging decision-makers in the first two stages went with win rates about 55% higher, a correlation.[^ebsta25] Know who signs before procurement.[^abel]
- **Price is defended.** Discount is discussed only at negotiation and traded for something; discussing it earlier went with win rates 39% lower in one vendor's data.[^ebsta24][^abel]
- **A technical win is recorded** before the commercial offer when the buyer must build on the product.[^gitwin]
- **Sellers sell.** The average seller spends about 40% of time selling in one vendor survey;[^sfsos] Databricks targets at least 60% with customers.[^gabrisko]
- **Roles are written per segment:** who prospects, closes and expands. 38% of AEs now own renewal or expansion in one survey.[^bridgeae]
- **Usage-priced deals pay for the right thing:** commitments sized to use and new workloads, not oversized commits.[^gill][^mdbcall]
- **Founders sell until it repeats:** first meetings turn into customers at a steady 15–25%, with the founder owning implementation.[^kazanjy][^koomen]

**Top failure modes:** [Single-threaded deals](../failure-modes/single-threaded-deals.md), [Discounting before value is agreed](../failure-modes/early-discounting.md), [Self-serve and sales split](../failure-modes/self-serve-and-sales-split.md), [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md), [Compensation that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md).

**Owners:** usually [sales operations](../roles/sales-operations.md), with the [enablement manager](../roles/enablement-manager.md) for selling practice. **Stage:** [Sales and deal execution](../stages/sales-deal-execution.md).

## Scope

Sales runs an opportunity from the moment an account executive (AE) accepts it to signature or loss.[^operator] It covers how deals are worked and how the selling team is shaped: deal execution, the technical sale (sales engineers, trials and proofs of concept, forward-deployed engineers), seller roles, motion and sources, usage-priced and expansion deals, and founder-led sales.

Shared rules live elsewhere: stages, qualification, hygiene, coverage and win-rate definitions on [Pipeline management](../connective/pipeline-management.md); forecast categories and accuracy on [Revenue forecasting](../connective/revenue-forecasting.md); capacity, quotas and pay on [Go-to-market planning, quotas and compensation](../connective/gtm-planning-quotas.md); lead stages on [Lead lifecycle](../connective/lead-lifecycle.md) and [SDR and BDR](sdr-bdr.md); quotes on [CPQ and quoting](cpq-quoting.md); approvals on [Deal desk](deal-desk.md); buyer reviews on [Procurement and security review](procurement-security-review.md).

## Operator view

This area hasn't had its own operator interview yet. From the maintainer's interviews on pipeline, forecasting, planning and territories, generalised:[^operator]

- **Where an opportunity starts:** a BDR creates it while qualifying a lead, and it becomes a sales qualified opportunity when the AE accepts it at handoff. AEs can also create opportunities directly.
- **Stages, qualification, hygiene and coverage:** the operator's stage set and required fields (executive backer, internal advocate and dated trigger event before leaving the value case; technical sign-off before leaving the trial), the short qualification checklist, the 90-day auto-close and push rules, and coverage of about 4.5 times at a 30% win rate are on [Pipeline management](../connective/pipeline-management.md#operator-view). The weekly forecast call is on [Revenue forecasting](../connective/revenue-forecasting.md).
- **Team shape:** named and strategic accounts at larger companies had pods of one BDR, one AE, one SE and one CSM. Ratios seen: one BDR to 2–3 AEs, 3–5 AEs to one SE.
- **Who reps sold to:** at one company, self-serve accounts got no dedicated rep, and reps worked deals of about $20,000 or more. Reps could claim a capped number of accounts from a shared pool, with the cap set from rep capacity.
- **Credit at a usage-priced company:** new business and upsell were credited on the full amount, renewals only on the increase, and automatic renewals not at all.
- **Enterprise reps** carried more open deals so a slipping deal could be replaced.

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Deal qualification as coaching and buyer enablement

**Situation.** At an infrastructure software vendor, managers needed better evidence about buyer value, the people involved and how a decision would be made.[^operator]

**Operating change.** Sales Ops and Enablement created stage-appropriate MEDDIC prompts in CRM and trained reps to use them for coaching. The information fed a tailored value presentation that the buyer champion could share internally. The decision process informed expected close dates.[^operator]

**Observed result.** Win rates and sales cycles were compared before and after the combined workflow and training rollout, including year-over-year and rep views. Those comparisons did not isolate the effect of individual changes.[^operator]

**Check to apply.** Audit whether an entry captures buyer evidence rather than a completed field. Compare similarly mature cohorts by segment, rep and period. Where coaching is the objective, treat unknown information as a follow-up instead of making every field a stage gate.

## What good looks like by segment

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | Founders sell before product-market fit.[^koomen] | The founder runs sales as experiments, prices from the cost of the problem, and owns implementation until the customer gets value.[^koomen] | Six-figure deals that nobody uses by renewal, as at Optimizely.[^koomen] |
| [SMB](../segments/smb.md) | High volume, short cycles; AE and CS roles merge.[^bridgeae] | Below about $25,000 average deal size, AEs own renewal and expansion as well.[^bridgeae] | Hiring sellers without data on which demand is simple and which is complex, as Vanta's CRO describes.[^vanta] |
| [Mid-market](../segments/mid-market.md) | Inside AEs with pooled or ratio-based SEs.[^consensus] | An AE:SE ratio in the common 3:1–5:1 band, with SEs kept off unqualified demos.[^consensus] | About 37% of demos going to unqualified leads, the survey average.[^consensus] |
| [Enterprise](../segments/enterprise.md) | Larger buying groups, longer cycles, technical and security reviews.[^ebsta25][^abel] | Decision-makers engaged in the first two stages;[^ebsta25] a technical win before the commercial offer.[^gitwin] | Single-threaded late-stage deals; close dates moved more than three times.[^ebsta24] |
| [PLG](../segments/plg.md) | Sales enters from product and billing thresholds.[^posthog] | Reps work only accounts with a realistic path to a threshold, such as $20,000 a year at one company.[^posthog] | Self-serve customers who outgrow it with nobody assigned.[^unsourced] |
| [Hybrid motion](../segments/hybrid-motion.md) | Self-serve and demo-led entry for the same product.[^ramp26][^figma] | Clear rules for when a self-serve account gets a seller, as Figma and Ramp run both paths.[^figma][^ramp26] | Sales and self-serve competing for the same account; see [Self-serve and sales split](../failure-modes/self-serve-and-sales-split.md).[^unsourced] |
| [Usage-based](../segments/usage-based.md) | Commitments, consumption and expansion matter more than the first deal.[^snowflake][^cflt] | Comp rewards new workloads and committed capacity, not only upfront size;[^mdbcall][^snowflake] no commit required before first use.[^gabrisko] | Commitments sized far above use, or reps drifting to the install base.[^gill][^degnan] |
| [Field sales](../segments/field-sales.md) | Long cycles, many stakeholders, account teams.[^gitent] | The full account team consults on chosen deals each month, as at GitLab.[^gitent] | Enterprise ramp of 6–12 months left out of the plan.[^vanta] |
| [Vertical SaaS](../segments/vertical-saas.md) | Local, consultative selling to one industry.[^toast] | Teams organised by customer size, type and geography, as at Toast;[^toast] demos built on industry-like data.[^gabrisko] | A slide deck where buyers expect a working build.[^gabrisko] |
| [Horizontal SaaS](../segments/horizontal-saas.md) | Self-serve land, sales-led enterprise expansion.[^atlassian] | Sales expands large existing customers and does little prospecting, as at Atlassian.[^atlassian][^dietrich] | Field sellers chasing small new logos the self-serve flywheel would win.[^unsourced] |
| [Complex deal](../segments/complex-deal.md) | Many products, approvers and technical risk.[^rippling] | Product specialists join only where buyer, economics and purchase timing differ, as at Rippling.[^rippling] | Generalist reps pitching dozens of products badly.[^rippling] |
| [Services-heavy](../segments/services-heavy.md) | Deployment work is part of winning.[^a16zfde] | Deployment staff measured on reaching production and a business metric, as at OpenAI.[^tnw] | Services given free with no gross-margin tracking.[^a16zfde] |
| [Partner channel](../segments/partner-channel.md) | Partners source and co-sell.[^ebstagtm] | Partner-referred deals tracked as their own source; they scored best on one vendor's efficiency index.[^ebstagtm] | Partner deals invisible in the CRM.[^unsourced] |

### Public comparison: MEDDIC coaching versus GitLab’s stage criteria

GitLab’s public sales process includes MEDDPPICC and explicit stage criteria. This provides a different use of qualification from the operator’s coaching-led case.[^gitlab-stage]

**Check to apply.** Decide which facts must be present for a costly handoff and which guide coaching. When a requirement affects advancement, tell the seller what evidence is missing and who can approve an exception.

## Practices

### Deal execution: discovery, multithreading and close plans

Once an AE accepts an opportunity, the work is to confirm the problem, reach everyone who decides, and agree a path to signature with the buyer. The stage gates that check this live on [Pipeline management](../connective/pipeline-management.md).

- **Reach the buying group early.** New-business deals involve about 8 stakeholders and expansion about 5 in one vendor's data; decision-makers engaged in the first two stages went with win rates about 55% higher.[^ebsta25] Know who signs (CFO, legal, a business-unit head or procurement) before entering procurement, which can add 3–4 months.[^abel] Benchmarks are on [Stakeholders per opportunity](../metrics/stakeholders-per-opportunity.md).
- **Record evidence, not activity.** At one operator's company, leaving the value case required an executive backer, an internal advocate and a dated trigger event.[^operator]
- **Don't discount early, and trade every discount.** Discussing discount before negotiation went with win rates 39% lower in one vendor's data.[^ebsta24] One adviser asks whether a 30% discount means removing 30% of the value, and trades discounts for design-partner work or a reference.[^abel]
- **Keep close dates honest and deals updated.** Deals whose close date moved more than three times had win rates 77% lower, and weekly-updated deals were 17% more likely to close.[^ebsta24]
- **Disqualify early.** Top performers in one vendor's data were 24% more likely to drop non-ICP deals early.[^ebsta25]
- **Protect selling time.** Sellers spend about 21% of their day with customers in one vendor's data, and about 40% selling in another's survey.[^ebstagtm][^sfsos] Databricks keeps Tuesday to Thursday for customers, aiming for at least 60%;[^gabrisko] Vercel's COO says the norm has been 30–40% and aims for about 70% with agents.[^grosser]
- **Review deals as a team.** GitLab's monthly forecast calls pick deals for a consult with the whole account team.[^gitent] Snowflake's first sales leader questioned three or four of each leader's biggest deals every week.[^frdegnan]

Vendor figures are relative changes from the vendor's own customers; one is stated as a 113% fall in win rate, which can't be a plain percentage.[^ebstagtm] Read them as direction, not size.

**Goes wrong:** [Single-threaded deals](../failure-modes/single-threaded-deals.md); [Discounting before value is agreed](../failure-modes/early-discounting.md), with approvals through the [Deal desk](deal-desk.md); [Stages that track seller activity](../failure-modes/seller-activity-stages.md); [Stale pipeline](../failure-modes/stale-pipeline.md).

### The technical sale: sales engineers, trials and forward-deployed engineers

Technical products need the buyer's technical people to agree the product fits. GitLab calls this the technical win: the customer's technical stakeholders, security included, agree the solution fits, is feasible and is preferred. A deal can win technically and still be lost.[^gitwin]

- **Sales engineers (SEs)** run demos, technical discovery and evaluations. About 40% of teams in one vendor survey run a 3:1–5:1 AE:SE ratio, lower in enterprise and pooled in SMB; about 37% of demos go to unqualified leads, and burnout was reported by 37%, up from 17%.[^consensus]
- **Trials and POCs** let the buyer prove value; trial-to-paid figures are on [PQA to opportunity rate](../metrics/pqa-to-opportunity-rate.md).[^iconiq26] A secondary write-up of ICONIQ's 2025 survey gives trial-to-paid of 56% for AI-natives above $100M ARR against 32% for traditional SaaS.[^iconiq25] Buyers increasingly expect a working build on industry-like data rather than slides, as at Databricks, where AE candidates build a live demo in the interview.[^gabrisko] One adviser time-boxes early scoped engagements to 90 days.[^abel]
- **Forward-deployed engineers (FDEs)** build inside the customer's environment until the product reaches production. Palantir coined the title in 2011;[^a16ztitles] AI labs and AI-native apps now use it widely.[^a16zfde][^latent]

| Company | What they do | Source |
|---|---|---|
| OpenAI | FDE team founded early 2025; 39 engineers with a plan for 52 by end of 2025 | [^bifde] |
| OpenAI | FDEs have no usage-linked incentive; measured on reaching production and moving a real metric | [^tnw] |
| OpenAI | About 15 FDEs on one semiconductor customer, 10+ use cases, production in 3–6 months | [^openai] |
| OpenAI | 22 of 311 open roles (about 7%) were forward-deployed or solutions roles in mid-2025 | [^a16zfde] |
| OpenAI and Morgan Stanley | 6–8 weeks of technical set-up plus about 4 months of pilots; about 98% of advisors adopted it | [^bifde] |
| Decagon | Uses agent product managers to stand up customers' agents | [^a16zfde] |
| Gamma (as reported by SaaStr) | Forward-deployed staff support enterprise customers; about 50 staff and no sales team for most of the run to $100M+ ARR | [^gamma] |
| Salesforce | Staff redeployed to services, forward-deployed engineering, CS and sales after its agent rollout | [^sfagent] |
| Databricks | Top industry use cases implemented quickly with forward-deployed engineers | [^gabrisko] |

Sources disagree on two points. **Custom work:** an OpenAI interview says its coding tool cut custom work from about 90% to about 50% of each project, while OpenAI's own page says it removed about 90% of custom code.[^tnw][^openai] **Reporting line:** one practitioner puts FDEs in product, not sales;[^latent] a16z advises aligning them closely with AEs, and notes implementation leads rarely want quota.[^a16zfde]

**Goes wrong:** SEs on unqualified demos;[^consensus] open-ended POCs with no success criteria;[^abel] [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md); deployment work given free instead of priced and tracked by customer margin;[^a16zfde] [Security review found late](../failure-modes/security-review-found-late.md).

### Seller roles and team design

The main choices are specialised roles or full-cycle sellers, generalists or product overlays, and pods for named accounts.[^ebstagtm][^rippling][^operator] Ratios and capacity maths live on [Go-to-market planning, quotas and compensation](../connective/gtm-planning-quotas.md); attainment and ramp figures on [Quota attainment](../metrics/quota-attainment.md) and [Rep ramp time](../metrics/rep-ramp-time.md).

- **Full-cycle selling is spreading:** 45–46% of businesses in one vendor's report had sellers who prospect, close and grow accounts.[^ebstagtm] 38% of AEs own renewal or expansion, nearly double 2024, most of all below about $25,000 average deal size.[^bridgeae]
- **Product overlays as the catalogue grows:** Rippling added product AEs at about 15 products. A product gets its own team only if it has a different buyer, economics that justify it, and a later purchase pattern; account managers carry revenue and retention quotas.[^rippling]
- **Hire from data:** Vanta's CRO hired the wrong seller profiles because nothing separated simple founder demand from mid-market and complex demand, and says enterprise ramp is 6–12 months even with a known playbook.[^vanta]
- **Leaner teams with AI:** under $25M ARR, high AI adopters ran GTM teams of 13 people against 21,[^iconiq25] and net new ARR per GTM head was $640,000 against $370,000.[^iconiqorg] Databricks kept SDR headcount flat while adding AEs and solutions architects.[^gabrisko]
- **Ratios:** one SDR per 2.4 AEs on average, 1:2 most common;[^bridgesdr] sales-led companies put about 45% of sales headcount in AEs.[^iconiqorg]

| Company | What they do | Source |
|---|---|---|
| Rippling | 1,500+ revenue staff; products grew from 4 to 30+ | [^rippling] |
| Bridge Group AE survey | Median OTE $200,000; ramp 6.2 months; 3.7 years' experience required at hire | [^bridgeae] |
| Ramp | Early team of five sellers, one partnerships person, no marketing; later a 100+ person sales org | [^ramp] |
| Perplexity (as reported) | 5,000 customers with 5 sales staff, per a secondary write-up whose attribution is unclear | [^iconiqsw] |
| Vanta | 100% sales-led from founders to Fortune 100 security chiefs, because trust is central to the purchase | [^vanta] |

**Goes wrong:** [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md);[^bridgeae] too many products for one rep;[^rippling] [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md);[^vanta] [Idle owned accounts](../failure-modes/idle-owned-accounts.md).

### Motion and pipeline sources

Where deals come from changes how they should be worked. Lead routing and stages before acceptance live on [Lead lifecycle](../connective/lead-lifecycle.md); source-mix figures on [Sourced pipeline share](../metrics/sourced-pipeline-share.md).

- **Sources convert differently.** One vendor's efficiency index, (win rate × deal size) ÷ cycle, puts partner referral at 1.3 and paid at 0.68 against an average of 1.[^ebstagtm] AEs generated 19% of pipeline and BDRs 27% in the same data.[^ebstagtm]
- **Product-qualified entry.** At one product-led company, sales leads come from product and billing thresholds, and the test is a realistic path to $20,000 a year.[^posthog]
- **Outbound quality over volume.** Mature outbound gets about 5–7% positive response, and 8–15% when the founder sends it.[^abel] Databricks' personalised outbound rose from 1–2% to 6–10% response.[^gabrisko]

| Company | What they do | Source |
|---|---|---|
| Rippling | 150-person human-led outbound SDR team in about 18 months; human-led outbound converted 3–7% vs 0.5–1% programmatic; outbound drives 50%+ of revenue | [^rippling] |
| Ramp | Cold email was the first repeatable channel; customers converted within 30 days of a meeting. By 2026, self-serve sign-up and demo-led sales from startup to enterprise | [^ramp][^ramp26] |
| ICONIQ 2026 | Projected self-serve revenue about 20% at high-growth companies against about 10% at peers | [^iconiq26] |
| Atlassian | Word of mouth and low-touch demand bring trial and first expansion; sales expands large enterprises | [^atlassian] |
| Figma | Self-serve plus direct sales for set-up, upgrades and expansion | [^figma] |
| Elastic | Users sign up or download with no sales contact, or buy through cloud marketplaces | [^elastic] |
| Gamma (as reported by SaaStr) | Sales began as clean-up of unanswered team inbound; inbound now split between people and AI agents | [^gamma] |
| Salesforce | An SDR agent worked 43,000+ dormant leads and produced $1.7M of new pipeline | [^sfagent] |
| Vercel | One GTM engineer built an inbound lead agent; inbound SDR work went from 10 people to 1 who reviews its drafts | [^grosser] |

**Goes wrong:** [Self-serve and sales split](../failure-modes/self-serve-and-sales-split.md);[^posthog] programmatic outbound replacing research;[^rippling] source not recorded at creation.[^unsourced]

### Selling usage-priced and expansion deals

In usage-priced businesses, the first signature is often a commitment that customers then consume. Snowflake's customers sign capacity contracts of one to four years or use on-demand, and consumption often exceeds the commitment.[^snowflake] Sales has to sell the right commitment and keep finding new workloads.[^mdbcall]

- **Expansion is a large share of new revenue:** 52% came from existing accounts in one vendor's 2025 report.[^ebsta25] Datadog attributed about 70% of its revenue increase to existing customers;[^datadog] over 90% of Atlassian's fiscal 2026 revenue came from customers who existed a year earlier.[^atlassian]
- **Don't make commitment a gate.** Databricks advises against requiring a commit before first use, and asks for one once usage spreads across departments; making users free sharply raised consumption.[^gabrisko]
- **Pay design is contested.** Snowflake's 10-K ties comp to consumption and new capacity;[^snowflake] its former sales leader wouldn't pay on on-demand use and kept a minimum of eight new logos per rep a year, and says pipeline dried up within 2–3 years when new-logo work was devalued.[^degnan] MongoDB moved from commit-based credit (oversizing) and run-rate credit (pulled-forward renewals) to net ARR,[^gill] and told investors it made upfront commitments less important.[^mdbcall] The design detail is on [Go-to-market planning, quotas and compensation](../connective/gtm-planning-quotas.md).
- **Billing differs by channel:** MongoDB bills self-serve monthly on usage while sales-led customers sign annual contracts.[^mdb10q] Confluent says its shift to a consumption-oriented sales model tempers near-term net retention.[^cflt]
| Company | What they do | Source |
|---|---|---|
| Snowflake | 10-K says comp must drive consumption and new capacity contracts; net revenue retention 125%; 733 customers above $1M trailing revenue | [^snowflake] |
| MongoDB | 3,080 customers above $100,000 ARR | [^mdb10q] |
| MongoDB | Strategic accounts programme to double; focus on new workloads | [^mdbcall] |
| Confluent | Net revenue retention 114% | [^cflt] |
| Datadog | Land and expand; customers expand self-service; 86% use two or more products | [^datadog] |
| Figma | Net dollar retention 136% in 2025 | [^figma] |

- **Hybrid pricing is common:** 48% of ICONIQ's respondents use it as their main model, and AE pay increasingly includes net dollar retention.[^iconiq26]

**Goes wrong:** [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md);[^gill] [Usage forecast treated as bookings](../failure-modes/usage-forecast-as-bookings.md); new logos neglected;[^degnan] [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md).

### Founder-led and early-stage sales

Before product-market fit, selling is a founder's job, a different job from sales after it.[^koomen]

- **Know when it has worked:** first meetings turn into customers at roughly 15–25%, and the founder plus a couple of sellers show similar rates before scaling.[^kazanjy]
- **Price from the problem,** and treat each pricing conversation as an experiment.[^koomen]
- **Own implementation.** Koomen calls leaving implementation to the customer the biggest mistake: Optimizely closed six-figure deals and found at renewal that customers hadn't run a single test.[^koomen]
- **Find one repeatable channel.** At Ramp it was cold email.[^ramp]
- **Pick up inbound even without a sales team,** as Gamma's first sales work did with unanswered team inbound.[^gamma]
- **Bring in RevOps early,** because data and process show what works, as Vercel's COO advises.[^grosser]
- **Efficiency varies widely.** In one investor's sample of 20 AI startups, the fastest reached about $1.13M ARR per employee in year one at about 25% gross margin, against about $164,000 at about 60% for a steadier group.[^bvp]

**Goes wrong:** sales hired before the founder has a repeatable pitch;[^kazanjy] deals closed but value never reached;[^koomen] wrong seller profiles hired without data.[^vanta]

## Metrics

- [Opportunity win rate](../metrics/opportunity-win-rate.md)
- [Sales cycle length](../metrics/sales-cycle-length.md)
- [Sales velocity](../metrics/sales-velocity.md)
- [Stakeholders per opportunity](../metrics/stakeholders-per-opportunity.md)
- [Opportunity stage conversion](../metrics/opportunity-stage-conversion.md)
- [Pipeline coverage](../metrics/pipeline-coverage.md)
- [Close-date push rate](../metrics/close-date-push-rate.md)
- [Commit slip rate](../metrics/commit-slip-rate.md)
- [Stage field completeness](../metrics/stage-field-completeness.md)
- [Loss reason quality](../metrics/loss-reason-quality.md)
- [Forecast accuracy](../metrics/forecast-accuracy.md) and [Forecast category conversion](../metrics/forecast-category-conversion.md)
- [Quota attainment](../metrics/quota-attainment.md) and [Quota to OTE ratio](../metrics/quota-to-ote-ratio.md)
- [Rep ramp time](../metrics/rep-ramp-time.md), [Seller attrition rate](../metrics/seller-attrition-rate.md) and [Capacity coverage](../metrics/capacity-coverage.md)
- [PQA to opportunity rate](../metrics/pqa-to-opportunity-rate.md)
- [Deal profile by segment](../metrics/deal-profile-by-segment.md), [Territory potential balance](../metrics/territory-potential-balance.md) and [Idle owned account rate](../metrics/idle-owned-account-rate.md)
- [Average contract value](../metrics/average-contract-value.md): the deal-size input to sales velocity and capacity plans; state the annualisation rule.

## Failure modes

- [Single-threaded deals](../failure-modes/single-threaded-deals.md)
- [Discounting before value is agreed](../failure-modes/early-discounting.md)
- [Stages that track seller activity](../failure-modes/seller-activity-stages.md) and [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md)
- [Stale pipeline](../failure-modes/stale-pipeline.md)
- [Forecast bias](../failure-modes/forecast-bias.md) and [Forecast without category rules](../failure-modes/forecast-without-category-rules.md)
- [Undefined win rate](../failure-modes/undefined-win-rate.md) and [Unreliable loss reasons](../failure-modes/unreliable-loss-reasons.md)
- [Security review found late](../failure-modes/security-review-found-late.md)
- [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md) and [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md)
- [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md), [Quota without capacity](../failure-modes/quota-without-capacity.md) and [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md)
- [Self-serve and sales split](../failure-modes/self-serve-and-sales-split.md) and [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md)
- [Idle owned accounts](../failure-modes/idle-owned-accounts.md)

## Auditor questions

- **SAL-Q01** Walk me through your last three won and last three lost deals: who did you speak to on the buyer's side, and when did you first meet the person who signed?
  - Ask if: [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md), [Field sales](../segments/field-sales.md)
  - Listen for: [Single-threaded deals](../failure-modes/single-threaded-deals.md)
  - Follow-up: if the signer appeared only at negotiation, ask SAL-Q02.
- **SAL-Q02** What must be true, and recorded, before a deal can move into the value or proposal stage?
  - Listen for: [Stages that track seller activity](../failure-modes/seller-activity-stages.md), [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md)
- **SAL-Q03** At what stage do reps first talk about discount, and who approves it?
  - Listen for: [Discounting before value is agreed](../failure-modes/early-discounting.md), [Unclear discount authority](../failure-modes/unclear-discount-authority.md)
- **SAL-Q04** How many open deals have a close date in the past, or have been pushed more than three times? What happens to them?
  - Listen for: [Stale pipeline](../failure-modes/stale-pipeline.md), [Forecast bias](../failure-modes/forecast-bias.md)
- **SAL-Q05** How do you record a technical win, and what must a trial or POC prove before it ends?
  - Ask if: [API product](../segments/api-product.md), [Data product](../segments/data-product.md), [Software platform](../segments/software-platform.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md), [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md)
- **SAL-Q06** How are sales engineers or deployment engineers assigned to deals, and how is their work measured?
  - Ask if: [Enterprise](../segments/enterprise.md), [Mid-market](../segments/mid-market.md), [Services-heavy](../segments/services-heavy.md), [Complex deal](../segments/complex-deal.md)
  - Skip if: [Early-stage](../segments/early-stage.md)
  - Listen for: [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md), [Quota without capacity](../failure-modes/quota-without-capacity.md)
- **SAL-Q07** For each segment, who prospects, who closes and who expands an account? Where is that written?
  - Listen for: [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md), [Idle owned accounts](../failure-modes/idle-owned-accounts.md)
- **SAL-Q08** When does a self-serve or product-led account get a seller, and what happens if the customer is mid-purchase?
  - Ask if: [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Self-serve and sales split](../failure-modes/self-serve-and-sales-split.md)
- **SAL-Q09** Can you show win rate, deal size and cycle by pipeline source for last quarter?
  - Listen for: [Undefined win rate](../failure-modes/undefined-win-rate.md), [Unreliable loss reasons](../failure-modes/unreliable-loss-reasons.md)
- **SAL-Q10** What are sellers paid on for usage-priced deals: commitment, consumption, or both? How do you stop oversized commitments?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md)
  - Listen for: [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md), [Usage forecast treated as bookings](../failure-modes/usage-forecast-as-bookings.md)
- **SAL-Q11** How many new logos does each rep close a year, and is that rising or falling against expansion?
  - Ask if: [Usage-based](../segments/usage-based.md), [Enterprise](../segments/enterprise.md)
  - Listen for: [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md)
- **SAL-Q12** Who sells today, the founder or a team? What would a new seller have to follow?
  - Ask if: [Early-stage](../segments/early-stage.md)
  - Listen for: [Stages that track seller activity](../failure-modes/seller-activity-stages.md), [Quota without capacity](../failure-modes/quota-without-capacity.md)
- **SAL-Q13** How long do new AEs take to ramp, and how many left last year? Is that in the plan?
  - Skip if: [Early-stage](../segments/early-stage.md)
  - Listen for: [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md)

## Maturity rubric

- **0 — None:** no written stages or qualification; deals live in reps' heads or spreadsheets; nobody can list last quarter's losses.[^unsourced]
- **1 — Informal:** stages exist in the CRM, but reps move deals on activity; one contact per deal is common; discount offered whenever asked.[^ebsta24][^unsourced]
- **2 — Written:** stage exit criteria, a qualification checklist and role ownership by segment are written; technical wins and trials have criteria on paper.[^operator][^gitwin]
- **3 — Enforced:** the CRM requires buyer contacts, trigger event and technical sign-off before late stages; discount fields locked before negotiation; close-date pushes counted and reviewed weekly.[^operator][^ebsta24][^gitcmr]
- **4 — Managed:** win rate, cycle, deal size and velocity reported by source, segment and seller; multithreading and push rates reviewed in deal reviews; the playbook, roles and pay are changed from that evidence each quarter.[^ebstagtm][^gitent][^unsourced]

## Handoffs

- **SAL-H01** Sales → [CPQ and quoting](cpq-quoting.md).
  - Trigger: the opportunity reaches the commercial offer stage with products agreed.[^operator]
  - Owner: the AE builds or requests the quote.[^unsourced]
  - Data that must travel: products and quantities, term, billing frequency, start date, and the contacts who will sign.[^operator]
  - Service level: the quote matches the opportunity before it is sent.[^operator]
  - Failure signal: quotes built outside the CRM, or quote and opportunity amounts that differ.[^unsourced]
- **SAL-H02** Sales → [Deal desk](deal-desk.md).
  - Trigger: a discount above the rep's band, or any non-standard term.[^unsourced]
  - Owner: the AE submits; the deal desk decides.[^unsourced]
  - Data that must travel: discount requested and the give-get, terms requested, segment, close date. Full detail is on the deal desk page as DDK-H01.[^unsourced]
  - Service level: set by the deal desk.[^unsourced]
  - Failure signal: discounts agreed in email before approval.[^unsourced]
- **SAL-H03** Sales → [Procurement and security review](procurement-security-review.md).
  - Trigger: the buyer asks for a security questionnaire, data-processing terms or legal review, ideally flagged at qualification.[^posthog]
  - Owner: the AE coordinates; security and legal answer.[^unsourced]
  - Data that must travel: what data the customer will share, the buyer's review process and dates, and the target close date.[^posthog][^operator]
  - Service level: started early enough that the review doesn't set the close date; procurement alone can add 3–4 months.[^abel]
  - Failure signal: close dates pushed for security or legal review at the last stage. See [Security review found late](../failure-modes/security-review-found-late.md).[^unsourced]
- **SAL-H04** Sales → [Closed-won handoff](closed-won-handoff.md).
  - Trigger: the contract is signed and the opportunity is marked won.[^unsourced]
  - Owner: the AE completes the handoff; onboarding or CS accepts it.[^unsourced]
  - Data that must travel: signed terms, the buyer's success criteria and technical win notes, contacts in the buying group, and any promises made.[^gitwin][^koomen]
  - Service level: before the customer's kickoff.[^unsourced]
  - Failure signal: onboarding re-asks the customer what they bought for, the cost Koomen's Optimizely example shows.[^koomen] See [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md).
- **SAL-H05** Sales → [SDR and BDR](sdr-bdr.md) or marketing nurture.
  - Trigger: the AE rejects an opportunity, or closes it lost or no-decision with the contact still in the ICP.[^operator]
  - Owner: the AE records the reason; the SDR team or marketing takes the contact back.[^unsourced]
  - Data that must travel: rejection or loss reason, the contacts engaged, and a date to re-engage.[^unsourced]
  - Service level: within the lead lifecycle's recycle rules.[^unsourced]
  - Failure signal: lost contacts never re-engaged. See [No recycle path](../failure-modes/no-recycle-path.md).[^unsourced]

## Evidence gaps

- Win rates, cycles and stakeholder counts come mostly from one vendor's customer data and investor surveys; no independent, segmented benchmark was found. Figures are on the metric pages.[^ebstagtm][^iconiq26]
- Multithreading and early-discount evidence is correlational vendor data; no study shows adding contacts or delaying discount causes wins.[^ebsta25][^ebsta24]
- Seller-time figures disagree (about 21%, 30–40%, 40%) because they measure different things: time with customers against time selling.[^ebstagtm][^grosser][^sfsos]
- FDE team sizes are public only for OpenAI; other labs and AI-native apps don't disclose deployment headcount.[^bifde][^anthropic]
- No primary source for current consumption comp plans at Snowflake, Databricks, Datadog or ClickHouse; the Snowflake and MongoDB accounts are former employees' views.[^degnan][^gill]
- The founder-led threshold (15–25% win rate) is one practitioner's view, and no source gives when to make the first sales hire.[^kazanjy]
- No named-company figures on demo-to-close or POC success rates; trial conversion comes from investor surveys.[^iconiq26][^iconiq25]
- Several handoff service levels and owners are still unsourced, and the operator hasn't been interviewed on sales itself.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^ebsta25]: Ebsta and Pavilion, GTM Benchmarks 2025, 655,000 opportunities worth $48B plus 2,000+ sales leaders surveyed, mostly 2024 data (vendor; correlational).
[^ebstagtm]: Ebsta and Pavilion, GTM Benchmarks 2025, same report, 655,000 opportunities across 387 companies (vendor; relative percentages).
[^ebsta24]: Ebsta and Pavilion, B2B sales benchmarks 2024, 4.2 million opportunities from its customers' CRMs, 2024-02 (vendor).
[^iconiq26]: ICONIQ, State of Go-to-Market 2026, survey of GTM leaders, undated page (investor survey).
[^iconiq25]: SaaStr, "GTM in the age of AI: top 10 learnings from ICONIQ's 2025 B2B SaaS report", undated (secondary write-up of an investor survey).
[^iconiqorg]: ICONIQ, "Building the modern GTM org", 150+ B2B software GTM leaders, 2026 (investor survey).
[^bridgeae]: The Bridge Group, 2026 AE models, motions and metrics report, 158 B2B companies, 2026-06-22 (survey).
[^bridgesdr]: The Bridge Group, 2025 SDR models and metrics report, 351 companies, 2025-02-06 (survey).
[^consensus]: Consensus, 2026 Sales Engineering Compensation and Workload Report, 2026-04-29 (vendor survey).
[^rippling]: SaaStr, "The revenue playbook: Rippling's top 3 growth tactics at scale", write-up of a SaaStr Annual 2025 session with Rippling's CRO, undated.
[^ramp]: Pocus, "Scaling go-to-market: lessons from building a revenue engine at Ramp", 2024-02-27 (vendor-hosted interview).
[^ramp26]: Ramp, announcement of $2B annualised revenue, 2026-10-15 (company).
[^koomen]: Koomen, "Enterprise sales for founders", Y Combinator, 2024-07-08.
[^kazanjy]: Lenny's Podcast, "Founder-led sales", with Pete Kazanjy, 2022-12-15 (self-reported).
[^abel]: Lenny's Podcast, "The ultimate guide to founder-led sales", with Jen Abel, 2024-11-24 (self-reported from client work).
[^gabrisko]: SaaStr, "Top 10 learnings from Databricks CRO Ron Gabrisko", 2026-11-28 (secondary write-up of a podcast; self-reported).
[^grosser]: Lenny's Podcast, "What world-class GTM looks like in 2026", with Jeanne DeWitt Grosser, 2025-11-30 (self-reported).
[^dietrich]: Lenny's Podcast, "How to achieve hypergrowth", with Carilu Dietrich, 2023-04-30 (self-reported).
[^vanta]: First Round Review, In Depth podcast with Vanta's CRO Stevie Case, 2026-02-19 (self-reported).
[^gamma]: SaaStr, Gamma at $100M+ ARR with no sales team, undated.
[^openai]: OpenAI, "What FDE means at OpenAI", 2026-10-22 (company).
[^bifde]: Business Insider, interview with OpenAI's FDE lead, 2025-11-28.
[^tnw]: The Next Web, interview with OpenAI's Colin Jarvis, 2026-09-23.
[^a16zfde]: a16z, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^latent]: Latent Space, "The rise of the forward deployed engineer and how to do the job right", undated.
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^gitcmr]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas only).
[^gitent]: GitLab Handbook, "Enterprise area sales manager handbook", undated (CC BY-SA 4.0; ideas only).
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^cflt]: Confluent, 10-K for fiscal 2025, filed 2026-02-11.
[^mdb10q]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^mdbcall]: MongoDB, Q4 fiscal 2024 earnings call transcript, 2024-03-07.
[^degnan]: CaptivateIQ, interview with Snowflake's former CRO Chris Degnan on comp mistakes, 2026-07-23 (one former executive's account).
[^gill]: Gill, "How to pay sales on usage", on MongoDB's compensation stages, 2026-04-28 (one former employee's account).
[^datadog]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^atlassian]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^figma]: Figma, 10-K for fiscal 2025, filed 2026-02-18.
[^toast]: Toast, 10-K for fiscal 2025, filed 2026-02-18.
[^sfsos]: Salesforce, State of Sales, 7th edition, 2026 (vendor survey).
[^iconiqsw]: SaaStr, write-up of ICONIQ State of Software 2025, undated (secondary; some figures are SaaStr's own).
[^a16ztitles]: a16z, "Forward deployed job titles", 2026-01-27.
[^anthropic]: Anthropic, international expansion announcement, 2025-09-26 (company).
[^elastic]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^sfagent]: Salesforce, "What we learned from our first year using Agentforce", 2025-09-18 (company, own use).
[^bvp]: Bessemer Venture Partners, State of AI 2025, 20 high-growth AI startups, 2025-08-13 (investor).
[^frdegnan]: First Round, "Snowflake's first sales hire on scaling from $0 to $3.5B", with Chris Degnan, 2026-02-26 (self-reported).

[^gitlab-stage]: GitLab Handbook, sales stages and go-to-market resources.
