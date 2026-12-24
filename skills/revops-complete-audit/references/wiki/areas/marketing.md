---
type: Funnel Area
title: "Marketing"
description: "Creating demand and qualified interest: positioning, channels, lead capture, scoring and attribution."
status: stable
tags: [funnel-area, marketing]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
stale_after: "2027-12-11"
sources:
  - { id: world-bank-impact-evaluation, resource: /sources/world-bank-impact-evaluation.md }
  - { id: waterfall, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gartner, resource: /sources/gartner-cmo-spend-2025-martech.md }
  - { id: saascap, resource: /sources/saas-capital-spending-2026.md }
  - { id: bvp, resource: /sources/bvp-scaling-to-100m.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: figma, resource: /sources/figma-s1-2025.md }
  - { id: elastic, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: mongodb, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: toast, resource: /sources/toast-10k-fy25.md }
  - { id: ramp, resource: /sources/ramp-60b-2026.md }
  - { id: anthropic, resource: /sources/anthropic-series-g-2026.md }
  - { id: aleph, resource: /sources/aleph-benchmarkit-cac-2026.md }
  - { id: poyar25, resource: /sources/poyar-saas-benchmarks-2025.md }
  - { id: bvpai, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: iconiq, resource: /sources/iconiq-gtm-2026.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: sixsense, resource: /sources/6sense-buyer-experience-2025.md }
  - { id: b2bi, resource: /sources/linkedin-b2b-institute-95-5.md }
  - { id: mql13, resource: /sources/marketscale-13pct-mql-sql-2026.md }
  - { id: f2p, resource: /sources/growth-unhinged-free-to-paid-2026.md }
  - { id: lenny, resource: /sources/lenny-poyar-free-to-paid-2023.md }
  - { id: ovpql, resource: /sources/openview-pql-guide.md }
  - { id: pql, resource: /sources/productled-pql.md }
  - { id: tcpls, resource: /sources/techcrunch-product-led-sales-2023.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: cursor, resource: /sources/sacra-cursor-100m-2025.md }
  - { id: lovable, resource: /sources/techcrunch-lovable-100m-2025.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: hsattr, resource: /sources/hubspot-attribution-reports.md }
  - { id: gitmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
  - { id: pedguide, resource: /sources/pedowitz-sla-guide.md }
  - { id: rework, resource: /sources/rework-sla-template.md }
  - { id: fw2018, resource: /sources/forrester-demand-waterfall-2018.md }
  - { id: fw2021, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: vercel, resource: /sources/saastr-vercel-coo.md }
  - { id: validity, resource: /sources/validity-crm-data-2025.md }
x-revops-relations:
  - { rel: part_of, to: /stages/marketing-demand.md }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "runs scoring, attribution, lead-source rules and marketing systems" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "owns the shared funnel definitions and the sourced-pipeline report across marketing and sales" }
  - { rel: hands_off_to, to: /areas/sdr-bdr.md, note: "MKT-H01: MQLs and hand-raisers at unowned accounts go to business development" }
  - { rel: hands_off_to, to: /areas/sales.md, note: "MKT-H02: hand-raisers and signals at named or AE-owned accounts go straight to the account executive" }
  - { rel: hands_off_to, to: /areas/customer-success.md, note: "MKT-H03: upsell, early-renewal and new-use-case interest from existing customers goes to the CSM" }
  - { rel: governed_by, to: /connective/lead-lifecycle.md }
  - { rel: governed_by, to: /connective/icp-segmentation-territories.md }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md, note: "the marketing budget and pipeline targets come from the plan" }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "pipeline by source and funnel conversion" }
---

# Marketing

## Summary

Marketing creates demand and turns it into qualified interest that a person or the product can act on; for RevOps that means budget, channel mix, pipeline credit, product-led acquisition and measurement. Lead stages, scoring, routing and lead SLAs live on [Lead lifecycle](../connective/lead-lifecycle.md).

What good looks like:

- **Spend is benchmarked against the same kind of company.** Private B2B SaaS spent a median 8% of ARR on marketing in 2026;[^saascap] large cross-industry enterprises spent 7.7% of revenue.[^gartner] See [Marketing spend ratio](../metrics/marketing-spend-ratio.md).
- **Payback is read by segment, on gross profit.** Median CAC payback was 16 months in one vendor dataset, 11 months under $5K ACV and 22 months at $50–100K.[^aleph] See [CAC payback period](../metrics/cac-payback-period.md).
- **Marketing is judged on pipeline quality, not lead volume.** Sales should accept roughly 70% or more of MQLs;[^operator] one template targets 70–90%.[^pedguide] Channels are compared on win rate, contract value and cycle, not lead count.[^ebsta]
- **Pipeline credit is recorded once and protected.** A lead source is required on import and automation changes go through change control, as in one public company's handbook.[^gitmops] See [Sourced pipeline share](../metrics/sourced-pipeline-share.md).
- **Product sign-ups are scored as product signals.** A product qualified lead passes fit, value and intent tests;[^pql] median free-to-paid conversion within six months was 8% in a 2026 survey of 200 products.[^f2p]

Top failure modes:

- [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md)
- [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md)
- [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md)
- [Stale scoring model](../failure-modes/stale-scoring-model.md)
- [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md)

Usually owned by [marketing operations](../roles/marketing-operations.md), with the [RevOps leader](../roles/revops-leader.md) owning the shared definitions and pipeline report; in the operator's experience marketing and RevOps build the scoring model together and RevOps tests and recalibrates it.[^operator] Part of the [Marketing and demand](../stages/marketing-demand.md) stage.

## Scope

From a RevOps point of view this page covers budget and payback, channel mix and pipeline credit, reach versus in-market demand, product-led acquisition, and measurement and attribution.

Who the company sells to lives on [ICP, segmentation and territories](../connective/icp-segmentation-territories.md). Follow-up of marketing leads belongs to [Business development (SDR/BDR)](sdr-bdr.md). Brand, creative and campaign craft are out of scope except where they change the numbers RevOps reports.

## Operator view

This area hasn't had its own operator interview yet. What follows is operator experience already recorded on the connective pages, generalised:[^operator]

- **A fit gate comes before marketing qualification.** A lead becomes a marketing accepted lead (MAL) on fit alone. It becomes a marketing qualified lead (MQL) on fit, engagement, and lead and account scores over a threshold.[^operator]
- **RevOps owns the scoring model,** sometimes with data scientists or engineers, and recalibrates the scores and the MQL threshold against closed-won deals.[^operator]
- **Hand-raisers skip the queue.** A demo or contact-sales request goes straight to a BDR or an account executive, depending on who owns the account.[^operator]
- **Fit decides who, intent decides when.** High fit and high intent go to sales now; high fit and low intent go to nurture or account-based marketing; low fit goes to self-serve or is ignored.[^operator]
- **A rule of thumb for marketing quality:** sales should accept roughly 70% or more of MQLs. If well under half of accepted leads become qualified, look at scoring and definitions before rep effort.[^operator]
- **Scale the machinery with the company.** Early on, simple A/B/C fit tiers and a few high-value actions. Later, enrichment, intent data and product analytics feeding the CRM, and a predictive model only once there are enough closed deals. Third-party intent is a tiebreaker, not a trigger.[^operator]
- **Self-serve reporting can stay separate from sales reporting, but signals must not.** At one usage-priced company, the product team reported self-serve revenue on its own, while usage trends and buying signals still reached the account's rep.[^operator]

## What good looks like by segment

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | Founder-led selling | Founder-led sales is the main motion for 44% of companies under $1M ARR in one 2026 survey.[^gu] | Budget set from a large-enterprise benchmark: the best-known one samples mostly $1B+ companies.[^gartner] |
| [SMB](../segments/smb.md) | Small deals, high volume | Product-led entry leads deals under $5K (35%);[^gu] payback is fastest at low contract values (11 months under $5K).[^aleph] | Sales-touched acquisition for deals that can't pay it back.[^bvp] |
| [Mid-market](../segments/mid-market.md) | Inbound and outbound both matter | Inbound (31%) and outbound (25%) lead the $5–50K band;[^gu] written MQL definitions and an SLA with sales.[^pedguide] | MQL acceptance well under about 70%.[^operator] |
| [Enterprise](../segments/enterprise.md) | Buying groups, long cycles | Outbound (31%), inbound (24%) and ABM (19%) lead deals over $50K;[^gu] the lifecycle tracks buying groups, not single leads.[^fw2021] | Lead volume reported for accounts that buy through committees.[^fw2021] |
| [PLG](../segments/plg.md) | The product is the first channel | Free-to-paid measured (median 8% in a 2026 survey);[^f2p] product-qualified leads passed to sales.[^pql] | Sign-ups sent to sales without fit, value and intent tests.[^pql] |
| [Hybrid motion](../segments/hybrid-motion.md), [Usage-based](../segments/usage-based.md) | Self-serve and sales on one base | Low-touch trial and adoption, sales on expansion (Atlassian);[^atlassian] sign-ups and marketplace listings nurtured low-touch (Elastic).[^elastic] | Usage signals that never reach the account's rep.[^operator] |
| [Partner channel](../segments/partner-channel.md) | Partners create demand | Partners measured as a source: at HubSpot, partner-involved customers were about 25% of customers and 49% of revenue.[^hubspot] | Partner-sourced and partner-influenced deals in one field (inference).[^unsourced] |
| [Software platform](../segments/software-platform.md) | Large installed base | Over 90% of Atlassian's FY2026 revenue came from accounts that existed a year earlier.[^atlassian] | A demand plan that covers new logos only.[^fw2021] |
| [API product](../segments/api-product.md), [Data product](../segments/data-product.md) | Developers sign up first | Developer sign-ups treated as product signals; developer products convert free-to-paid at about half the rate of others.[^lenny] | A developer tool judged against a general SaaS conversion benchmark.[^lenny] |

### Public comparison: Forrester’s B2B Revenue Waterfall

Forrester’s framework shifts measurement to opportunities and their buying groups and includes expansion and renewal opportunities.[^waterfall]

**Check to apply.** Keep person-level activity available for diagnosis. Compare opportunity progression and buying-group coverage by motion. Use a controlled comparison before attributing incremental demand to a campaign. The framework describes a measurement design.

### Randomized impact evaluation and difference-in-differences

The handbook explains randomized assignment and difference-in-differences as different ways to estimate a counterfactual.[^world-bank-impact-evaluation] A before-and-after change is insufficient by itself. Difference-in-differences needs a credible comparison and a parallel-trends assumption.[^world-bank-impact-evaluation]

**How to apply it.** Select a randomization unit that limits spillover and predefine the eligible population, outcome, cost and follow-up. When using a nonrandomized comparison, check pre-trends, composition changes and simultaneous interventions. With weak assumptions, describe the result as directional.

## Practices

### Budget and investment level

The budget sets how much pipeline the company can buy. Three numbers frame it: marketing spend as a share of revenue, sales and marketing (S&M) spend as a share of revenue, and CAC payback, the months of gross profit needed to earn back the cost of winning a customer.[^aleph][^saascap]

Product-led public hybrids spend far less on S&M (Atlassian 24%, Datadog 28%) than freemium-plus-sales HubSpot (44%).[^atlassian][^datadog][^hubspot] Venture-backed private companies spend about twice what bootstrapped ones do on marketing for 25% median growth against 20%.[^saascap] All spend figures are on [Marketing spend ratio](../metrics/marketing-spend-ratio.md).

Payback is the check on whether the spend works; payback and net revenue retention were the strongest predictors of profitable growth in one 2025 survey.[^poyar25] In one vendor dataset of 198 companies, median payback was 16 months.[^aleph] AI-native "Supernovas" reached about $40M ARR in year one at about 25% gross margin, so revenue-based payback flatters them.[^bvpai]

**What good looks like**

- Marketing spend is compared with a dated benchmark for the same stage and model, and the benchmark's population is named.[^saascap][^gartner]
- Each segment has its own payback target, for example under 12 months for SMB and under 24 for enterprise.[^bvp]
- **By company type:** vertical software pays back more slowly but shows higher LTV:CAC (5.6x against 4.1x horizontal);[^aleph] low-margin AI products must read payback on gross profit.[^bvpai]

**Common issues, root causes and fixes**

- **Blended payback hides a bad segment:** a fast SMB motion averages out a slow enterprise one. Fix: report payback by contract value, where it ranges from 11 to 22 months in one dataset.[^aleph]
- **Benchmarks from the wrong population:** an enterprise-wide marketing figure used for a seed-stage software company. Fix: compare with a benchmark for the same stage and model, and say which.[^gartner][^saascap]
- **Payback on revenue, not gross profit:** AI products with thin margins look efficient on revenue. Fix: compute payback on gross margin.[^bvpai]

**Metrics teams usually watch**

- [Marketing spend ratio](../metrics/marketing-spend-ratio.md), marketing and S&M.
- [CAC payback period](../metrics/cac-payback-period.md), by segment.
- [Sourced pipeline share](../metrics/sourced-pipeline-share.md): how much new pipeline the spend created.

### Channel mix and pipeline sources

Channels differ in the pipeline they create, not only its volume. One vendor's index of channel efficiency, win rate times contract value divided by cycle length, puts partner referrals (1.3x) and organic inbound (1.2x) well ahead of events (0.78x) and paid media (0.68x).[^ebsta] Which channel leads depends on deal size.[^gu] In high-growth companies, sales- and channel-generated pipeline together is 60–80% of the total against 15–20% from marketing.[^iconiq]

Two reporting rules keep channel data usable. Record who sourced the demand separately from the channel it came through, and lock the sourced-by value at creation (an inference from how credit fights arise; no source states it).[^unsourced] Enforce the lead-source value on import; one public company does this with a validation rule and puts any change to production marketing automation through change management.[^gitmops]

Named examples:

- **HubSpot:** Solutions Partners and the customers they referred were about 25% of customers and 49% of revenue in FY2025; its INBOUND event drew 13,000+ in-person registrants.[^hubspot]
- **Atlassian:** word of mouth and low-touch demand generation drive trial, adoption and initial expansion, which the filing says lowers acquisition cost.[^atlassian]
- **Toast:** a high-volume marketing engine plus local, consultative sales.[^toast]
- **Anthropic:** sold through AWS Bedrock, Google Vertex AI and Microsoft Foundry, as well as directly.[^anthropic]

**What good looks like**

- Pipeline is reported by sourced-by value and by channel, as two fixed-list fields.[^unsourced]
- Existing customers are in the demand plan: 52% of new revenue came from existing accounts in one dataset.[^ebsta][^fw2021]

**Common issues, root causes and fixes**

- **Credit fights over pipeline:** one field mixes who created the demand with how it arrived. Fix: two fields and one agreed report. See [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md).[^gitmops]
- **Spend follows lead volume:** cheap, low-quality channels win budget. Fix: judge channels on pipeline and win rate. See [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md).[^ebsta]

**Metrics teams usually watch**

- [Sourced pipeline share](../metrics/sourced-pipeline-share.md), by source and channel.
- [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md) by channel.
- Win rate and contract value by channel.[^ebsta]

### Reach and in-market demand

Most buyers aren't buying at any given time. LinkedIn's B2B Institute estimates that about 95% of a category's buyers are out of market, from how rarely companies replace things like computers or banks.[^b2bi] An intent-data vendor's survey of nearly 4,000 buyers found the winner was on the first shortlist 95% of the time, and first contact came 61% of the way through the journey.[^sixsense] Both sources sell into the answer.

So attribution undercounts reach,[^sixsense] and lead generation should aim at the few in market while reach builds preference with the rest.[^b2bi]

**What good looks like**

- The plan separates reach (future buyers) from capture (buyers in market now), each with a budget and a measure.[^b2bi]
- Campaign effects are judged over a buying cycle; 96% of B2B marketers expected the main effect within two weeks.[^b2bi]
- **By company type:** product-led companies build reach through the product and word of mouth, as Atlassian does;[^atlassian] enterprise sellers need to be on the shortlist before the buyer calls.[^sixsense]

**Common issues, root causes and fixes**

- **Reach cut because attribution can't see it:** fix by judging reach over a buying cycle.[^sixsense][^b2bi]

**Metrics teams usually watch**

- Share of buyers who knew the company before first contact (self-reported).[^sixsense]

### Product-led acquisition

In product-led companies the product is the first channel: a free plan or trial creates users, and usage tells sales which accounts are worth a conversation.[^pql][^tcpls] A product qualified lead (PQL) meets three tests: fit with the ideal customer profile, value (the user has reached activation) and intent, such as visiting the pricing page.[^pql] PQLs are often said to convert at 15–30%, but that figure comes from a now-closed investor's guide with no dataset behind it.[^ovpql] In a 2026 survey, 40% of GTM leaders acted on product usage as a signal.[^gu]

Free-to-paid has no metric page yet, so its figures stay here:

| Cohort | Figure | Source |
|---|---|---|
| 200 B2B products, Jan 2026 | Median free-to-paid within 6 months 8%; top 20% convert at 10x the bottom 20%; card-required trials about 30% | [^f2p] |
| Survey, 2023 | "Good": freemium self-serve 3–5%, freemium with sales assist 5–7%, free trial 8–12%; developer products about half | [^lenny] |
| 150+ GTM leaders, 2026 | Free trial or proof of concept to paid about 50%, up from about 36% | [^iconiq] |

Named examples:

- **Figma:** began charging in 2017 and hired its first sales rep in 2018; 95% of the Fortune 500 used it, but only 24% of the Global 2000 spent over $100K.[^figma]
- **Datadog:** free tier and trials, self-service expansion; 4,310 customers over $100K ARR held 90% of ARR.[^datadog]
- **MongoDB, Ramp:** self-serve sign-up and sales-led contracts side by side.[^mongodb][^ramp]
- **Cursor, Lovable, Gamma:** AI-native products past $100M ARR largely on self-serve (estimates or company-reported).[^cursor][^lovable][^gamma]

**What good looks like**

- Free-to-paid is measured on cohorts of new accounts within six months, against a benchmark for the same entry model.[^f2p]
- PQLs are written as fit, value and intent tests, and only accounts that pass reach a person.[^pql]
- The self-serve retention gap is known: median gross retention was 87% for self-service and 90% for direct in a 2025 survey.[^highalpha]
- **By company type:** developer products need their own benchmark;[^lenny] AI-native apps can grow fast on self-serve but face low switching costs.[^bvpai]

**Common issues, root causes and fixes**

- **Sign-ups counted as MQLs:** the product funnel is forced into a form-fill model. Fix: score fit, value and intent, and pass accounts. See [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md).[^pql]
- **Plan migrations that cost revenue:** Lovable lost $1.5M ARR in one day after moving Team users to a cheaper tier. Fix: model migrations before launch.[^lovable]

**Metrics teams usually watch**

- Free-to-paid conversion within six months, by entry model.[^f2p]
- [PQA conversion to opportunity](../metrics/pqa-to-opportunity-rate.md).

### Measurement, attribution and benchmarks

Attribution assigns credit for pipeline and revenue to marketing touches. CRMs offer first-touch, last-touch, linear, time-decay and data-driven models, and report attribution at contact creation, deal creation and revenue.[^hsattr] No model sees what happens before first contact.[^sixsense]

The widely quoted 13% "MQL to SQL" rate traces to 2014 CRM data that measured lead to opportunity and never used the terms MQL or SQL.[^mql13] Other published figures range from about 14% to 68%, mostly because stage definitions differ; they are compared on [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md). Marketing and sales should agree common definitions of MQL and the stages after it.[^fw2018]

Examples:

- **Anthropic** (vendor case study): every inbound lead, from forms, cloud marketplaces and the API, is enriched, personal emails are mapped to work emails, and a model writes industry and score fields; enrichment coverage tripled.[^clayanth]
- **Vercel** (self-reported): an internal content agent made 96% of major marketing content updates.[^vercel]
- In a 2025 vendor survey, 76% of CRM users said less than half their CRM data was accurate and complete.[^validity]

**What good looks like**

- Every funnel benchmark quoted names its stage definitions, population and date.[^mql13]
- Attribution is reported at creation, deal and revenue level, with the model named on each report.[^hsattr]
- Every inbound lead, including product and marketplace sign-ups, is enriched and matched to an account before scoring.[^clayanth]
- **By company type:** buying-group sellers attribute to opportunities and accounts;[^fw2021] product-led companies attribute sign-ups and activation.[^pql]

**Common issues, root causes and fixes**

- **Quoting a benchmark that measures something else:** fix by naming the definitions behind every benchmark.[^mql13]
- **One attribution model treated as truth:** last touch gives all credit to the final step. Fix: show two models side by side. See [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md).[^hsattr]
- **Scoring on bad data:** fix by enriching and matching to accounts before scoring.[^validity][^clayanth]

**Metrics teams usually watch**

- [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md), by cohort, source and segment.
- [MQL acceptance rate](../metrics/mql-acceptance-rate.md).
- Enrichment match rate: share of inbound records matched to an account.[^clayanth]

Customer references, logos and quotes follow the [Reference programme policy](../templates/reference-programme-policy.md).

## Metrics

- [Sourced pipeline share](../metrics/sourced-pipeline-share.md): how much new pipeline marketing, BDRs, AEs, partners and the product each create.
- [Marketing spend ratio](../metrics/marketing-spend-ratio.md): spend as a share of revenue, against a benchmark for the same stage.
- [CAC payback period](../metrics/cac-payback-period.md): whether acquisition spend earns itself back, by segment and contract value.
- [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md): whether marketing's leads move through the funnel.
- [MQL acceptance rate](../metrics/mql-acceptance-rate.md): whether sales accepts what marketing sends.
- [PQA conversion to opportunity](../metrics/pqa-to-opportunity-rate.md): whether product signals reach sales.
- [Time to first touch](../metrics/time-to-first-touch.md): whether demand marketing paid for is followed up while it is warm.
- [Pipeline created](../metrics/pipeline-created.md): how much qualified pipeline each period adds, by source, before any share is computed.
- [Cost per lead](../metrics/cost-per-lead.md) and [Cost per opportunity](../metrics/cost-per-opportunity.md): what demand costs at each step; judge leads by what they turn into.
- [Marketing ROI](../metrics/marketing-roi.md): return on spend by channel, on gross profit and with an attribution window longer than the sales cycle.

## Failure modes

- [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md): targets reward leads, not pipeline, so quality falls.
- [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md): nobody trusts the sourced-pipeline number.
- [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md): marketing and sales count MQLs differently.
- [Stale scoring model](../failure-modes/stale-scoring-model.md): the MQL threshold no longer predicts wins.
- [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md): product sign-ups and marketing leads never meet.
- [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md): demand marketing paid for goes cold.
- [Outbound sent without a consent check](../failure-modes/outbound-without-consent-check.md): sends that need consent go without one.
- [Opt-outs not honoured in time](../failure-modes/opt-outs-not-honoured.md): unsubscribed people keep getting email.
- [Bulk email sent without meeting mailbox provider rules](../failure-modes/bulk-sender-rules-unmet.md): campaigns land in spam.

## Auditor questions

- **MKT-Q01** How much do you spend on marketing, and on sales and marketing together, as a share of revenue? What do you compare it with?
  - Listen for: [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md)
  - Follow-up: ask for the benchmark's population and date.
- **MKT-Q02** What is your CAC payback, by segment, and is it calculated on revenue or gross margin?
  - Skip if: [Early-stage](../segments/early-stage.md)
  - Listen for: [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md)
- **MKT-Q03** What is marketing's target: leads, MQLs, pipeline or revenue?
  - Listen for: [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md)
  - Follow-up: if "MQLs", ask MKT-Q04.
- **MKT-Q04** What share of last quarter's MQLs did sales accept, and how many became opportunities?
  - Listen for: [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md), [Stale scoring model](../failure-modes/stale-scoring-model.md), [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md)
- **MKT-Q05** How do you record who sourced an opportunity and which channel it came through? Can a later touch or an import overwrite it?
  - Listen for: [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md)
- **MKT-Q06** Show me pipeline by source for the last four quarters. Do marketing, sales and finance agree with the numbers?
  - Listen for: [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md)
- **MKT-Q07** Which attribution model do your reports use, and how do you see influence before first contact?
  - Skip if: [Early-stage](../segments/early-stage.md)
  - Listen for: [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md)
- **MKT-Q08** Which funnel benchmarks do you quote, and how are their stages defined?
  - Listen for: [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md)
- **MKT-Q09** What is your free-to-paid conversion within six months, and what makes a sign-up worth a sales conversation?
  - Ask if: [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md), [Usage-based](../segments/usage-based.md), [API product](../segments/api-product.md)
  - Listen for: [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md)
- **MKT-Q10** When a demo request arrives tonight, who gets it and how fast?
  - Listen for: [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md)
- **MKT-Q11** How much of the plan covers existing customers, and how do partner-sourced leads reach the CRM?
  - Ask if: [Partner channel](../segments/partner-channel.md), [Software platform](../segments/software-platform.md), [Marketplace](../segments/marketplace.md)
  - Listen for: [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md)
- **MKT-Q12** Which countries do you email, and what consent basis do you record for each contact, with its date and source?
  - Listen for: [Outbound sent without a consent check](../failure-modes/outbound-without-consent-check.md)
- **MKT-Q13** When someone unsubscribes in one tool, how fast does every other sending tool stop emailing them?
  - Listen for: [Opt-outs not honoured in time](../failure-modes/opt-outs-not-honoured.md)
- **MKT-Q14** Which domains send in bulk, and are they authenticated with SPF, DKIM and DMARC? Do marketing emails carry one-click unsubscribe?
  - Listen for: [Bulk email sent without meeting mailbox provider rules](../failure-modes/bulk-sender-rules-unmet.md)

## Maturity rubric

- **0 — None:** no lead stages or source fields; marketing reports clicks and form fills; nobody can say how much pipeline marketing created.[^unsourced]
- **1 — Counting leads:** MQLs are counted and targeted, but marketing and sales define them differently, and the lead source is free text.[^fw2018]
- **2 — Defined:** written stage definitions, an SLA with sales, and MQL acceptance reported against a target such as 70–90%.[^pedguide][^shoutex]
- **3 — Pipeline-based:** marketing is targeted on pipeline, not leads; channels are judged on win rate and contract value; payback is reported by segment; the source field is enforced on import.[^ebsta][^aleph][^gitmops]
- **4 — Managed:** spend is planned from payback and pipeline targets; scoring is recalibrated against closed-won deals; product signals and marketing leads meet in one account model; a scoring audit is triggered automatically when rejections rise.[^operator][^rework]

## Handoffs

- **MKT-H01** Marketing → [Business development (SDR/BDR)](sdr-bdr.md).
  - Trigger: a lead reaches MQL, or a hand-raiser arrives from an account no AE owns.[^operator]
  - Owner: marketing until routed; the BDR once assigned.[^operator]
  - Data that must travel: source, recent activity and fit, with every lead;[^shoutex] lead and account score; matched account.[^operator]
  - Service level: the lead SLAs (response time by tier, accept-or-reject window) are set on [Lead lifecycle](../connective/lead-lifecycle.md).
  - Failure signal: MQL acceptance well under about 70%;[^operator] leads with no outcome after 10 days.[^shoutex]
- **MKT-H02** Marketing → [Sales](sales.md).
  - Trigger: a hand-raiser or strong signal at an account an AE owns, or a named enterprise account.[^operator]
  - Owner: the account executive.[^operator]
  - Data that must travel: the same as MKT-H01,[^shoutex] plus the open opportunity if there is one (inference).[^unsourced]
  - Service level: the hand-raiser tier on [Lead lifecycle](../connective/lead-lifecycle.md).
  - Failure signal: leads at owned accounts landing in the BDR queue (inference). See [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md).[^unsourced]
- **MKT-H03** Marketing → [Customer success](customer-success.md).
  - Trigger: interest in an upsell, early renewal, more products or a new use case from the same team on an existing agreement.[^operator]
  - Owner: the CSM.[^operator]
  - Data that must travel: the activity, the product of interest, the current contract.[^unsourced]
  - Service level: not sourced; use the hand-raiser tier on [Lead lifecycle](../connective/lead-lifecycle.md).
  - Failure signal: customers contacted by new-business reps about products they already own.[^unsourced]

## Evidence gaps

- No open benchmark gives inbound, outbound and partner shares of pipeline by stage or motion; the only split found covers high-growth companies and combines sales with partners.[^iconiq]
- No source states the "two fields, locked at creation" rule for sourced-by and channel; it rests on inference.
- No clean MQL-to-SQL benchmark with stated definitions exists.[^mql13]
- CAC payback isn't broken out by motion (product-led vs sales-led) or for AI-native companies.[^aleph]
- Reach and pre-contact evidence comes from an ad platform and an intent-data vendor, each with an interest in the result.[^b2bi][^sixsense]
- AI labs' top of funnel is described only in vendor case studies and company announcements.[^clayanth][^anthropic]
- Free-to-paid conversion has no metric page; its figures sit on this page.
- This area hasn't had its own operator interview.[^operator]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gartner]: MarTech, report on Gartner's 2025 CMO Spend Survey, 2025-05 (survey; read through a secondary report).
[^saascap]: SaaS Capital, "2026 Spending Benchmarks for Private B2B SaaS Companies", 2026-06-10 (survey).
[^bvp]: Bessemer Venture Partners, "Scaling to $100 million", 2021-09-21.
[^hubspot]: HubSpot, Form 10-K for fiscal 2025, filed 2026-02-11.
[^atlassian]: Atlassian, Form 10-K for fiscal 2026, filed 2026-08-14.
[^datadog]: Datadog, Form 10-K for the year ended 2025-12-31.
[^figma]: Figma, Form S-1, 2025.
[^elastic]: Elastic, Form 10-Q for the quarter ended 2026-10-31.
[^mongodb]: MongoDB, Form 10-Q for the quarter ended 2026-10-31.
[^toast]: Toast, Form 10-K for the year ended 2025-12-31.
[^ramp]: Ramp, "Ramp at $60B", 2026-10-15 (company).
[^anthropic]: Anthropic, Series G announcement, 2026-02-12 (company).
[^aleph]: Aleph and Benchmarkit, CAC payback benchmarks, 2026-06-01 (vendor; 198 companies reported payback).
[^poyar25]: Poyar, "The 2025 SaaS Benchmarks report: five key takeaways", 2025-11-12 (survey).
[^bvpai]: Bessemer Venture Partners, "The State of AI 2025", 2025-08-13 (20 startups).
[^iconiq]: ICONIQ, "State of Go-to-Market 2026" (150+ GTM leaders).
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor; 655K opportunities).
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
[^sixsense]: 6sense, "2025 B2B Buyer Experience Report" (vendor; nearly 4,000 buyers).
[^b2bi]: LinkedIn B2B Institute, "The 95-5 Rule", undated.
[^mql13]: MarketScale, on the origin of the 13% MQL-to-SQL benchmark, 2026-11-24.
[^f2p]: Growth Unhinged, ChartMogul and ProductLed, free-to-paid conversion study, 2026-02-04 (200 products).
[^lenny]: Poyar and Rachitsky, "What is a good free-to-paid conversion rate?", Lenny's Newsletter, 2023-08-01.
[^ovpql]: OpenView, "Your guide to product qualified leads", undated (read through an archive).
[^pql]: ProductLed, "How to define PQLs", 2021-09-02 (vendor).
[^tcpls]: Heim, "The rise of product-led sales", TechCrunch, 2023-01-25.
[^clayanth]: Clay, Anthropic enrichment case study, undated (vendor).
[^cursor]: Sacra, "Cursor at $100M ARR", 2025-02-05 (third-party estimate).
[^lovable]: TechCrunch, Lovable at $100M ARR, 2025-07-23 (company-reported figures).
[^gamma]: SaaStr, Gamma at $100M ARR without a sales team, undated.
[^highalpha]: High Alpha, "2025 SaaS Benchmarks Report", 2025 (survey).
[^hsattr]: HubSpot Knowledge Base, "Create attribution reports", 2026-12-04 (vendor documentation).
[^gitmops]: GitLab Handbook, "Marketing operations", modified 2026-11-04.
[^shoutex]: ShoutEx, "Marketing and sales SLA", data checked 2026-09-26.
[^pedguide]: The Pedowitz Group, "What SLAs should exist between sales and marketing", undated.
[^rework]: Rework, "Marketing–sales SLA template", updated 2026-05-04.
[^fw2018]: Forrester blog on the Demand Waterfall, 2018-05-17.
[^fw2021]: Forrester press release, B2B Revenue Waterfall, 2021-05-04.
[^vercel]: SaaStr, "Top 5 learnings from Vercel's COO", 2026.
[^validity]: Validity, "State of CRM Data Management in 2025", 2025-07-10 (vendor survey).

[^waterfall]: Forrester, B2B Revenue Waterfall announcement.

[^world-bank-impact-evaluation]: World Bank’s Impact Evaluation in Practice, second edition.
