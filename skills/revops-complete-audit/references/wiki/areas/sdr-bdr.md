---
type: Funnel Area
title: "Business development (SDR/BDR)"
description: "Inbound follow-up and outbound prospecting that turn interest into qualified meetings."
status: stable
tags: [funnel-area, sdr]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
stale_after: "2027-12-11"
sources:
  - { id: gitlab-sdr, resource: /sources/gitlab-sales-development-handbook.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridge, resource: /sources/bridge-group-sdr-2025.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: hbr, resource: /sources/hbr-2011-short-life-online-leads.md }
  - { id: workato, resource: /sources/workato-lead-response.md }
  - { id: gitsdr, resource: /sources/gitlab-sales-development-handbook.md }
  - { id: gitsla, resource: /sources/gitlab-sales-development-sla.md }
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: pedguide, resource: /sources/pedowitz-sla-guide.md }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
  - { id: vis, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: ramp, resource: /sources/pocus-ramp-megan-yen-2024.md }
  - { id: clay, resource: /sources/contrary-clay-2025.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: vercel, resource: /sources/saastr-vercel-coo.md }
  - { id: tunguz, resource: /sources/tunguz-vercel-lead-agent-2025.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: sfagent, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: piper, resource: /sources/salesforce-piper-2026.md }
  - { id: sfsosnews, resource: /sources/salesforce-state-of-sales-2026-news.md }
  - { id: eleven, resource: /sources/techcrunch-11x-2025.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: hubq3, resource: /sources/hubspot-q3-2025-earnings-call.md }
  - { id: decibel, resource: /sources/decibel-technical-bdrs.md }
  - { id: wbd, resource: /sources/wbd-sales-team-pods.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: kellblog, resource: /sources/kellblog-demo-not-a-stage.md }
  - { id: ovbench, resource: /sources/openview-product-benchmarks-2023.md }
  - { id: dbx5, resource: /sources/saastr-databricks-gabrisko-5-2026.md }
  - { id: dbx10, resource: /sources/saastr-databricks-gabrisko-top10-2026.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
x-revops-relations:
  - { rel: part_of, to: /stages/marketing-demand.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "SDR capacity, routing, quota and reporting; the SDR leader runs the team" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "handoff rules and capacity plan where RevOps is unified" }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md }
  - { rel: hands_off_to, to: /areas/sales.md, note: "SDR-H01: a qualified meeting or opportunity, accepted by the account executive" }
  - { rel: hands_off_to, to: /areas/marketing.md, note: "SDR-H02: leads disqualified for timing go back to marketing nurture with a reason and a return date" }
  - { rel: governed_by, to: /connective/lead-lifecycle.md }
  - { rel: governed_by, to: /connective/icp-segmentation-territories.md }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "weekly activity, meeting and pipeline reviews" }
---

# Business development (SDR/BDR)

## Summary

Business development turns inbound interest and outbound prospecting into qualified meetings that an account executive (AE) accepts as opportunities.

What good looks like:

- Hand-raisers are worked within the hour; leads tried within an hour were nearly seven times as likely to qualify as those tried an hour later (2011 research).[^hbr] Response targets and lead stages live on [Lead lifecycle](../connective/lead-lifecycle.md).
- A written definition of a qualified meeting, and an AE acceptance deadline (8 working hours at one public company).[^gitsdr] Documented handoff criteria went with MQL-to-SQL conversion of 18.7% against 11.2% in one agency's client data, a correlation.[^vis]
- SDR credit counts meetings the AE converts, not only meetings held; the 2025 survey median quota is 10 held or 6 converted a month.[^bridge]
- Headcount comes from a bottom-up capacity plan,[^operator] with ramp (about 3 months) and attrition (40% a year, many of them promotions) built in.[^bridge] Median pipeline per SDR was $3.78M a year in that survey, a rise driven by deal size.[^bridge]
- SDRs prospect only accounts no AE owns, and leads at existing customers go to the AE or CSM.[^operator]
- Any AI agent ran in shadow mode against a human baseline before acting alone, as Vercel did for six weeks; all AI SDR results found are self-reported.[^vercel][^tunguz]

Top failure modes: [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md), [AI SDR deployed without a baseline](../failure-modes/ai-sdr-without-baseline.md), [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md), [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md), [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md).

Owners: [sales operations](../roles/sales-operations.md) or the [RevOps leader](../roles/revops-leader.md); in the maintainer's experience RevOps built the BDR capacity plan.[^operator] Stage: [Marketing and demand](../stages/marketing-demand.md).

## Scope

The roles go by several names: sales development representative (SDR), business development representative (BDR), or a technical BDR for developer products.[^decibel] It covers inbound follow-up, outbound, the AE handoff, team design and AI agents.

Lead stages, scoring, routing and response SLAs live on [Lead lifecycle](../connective/lead-lifecycle.md). Which accounts an SDR may work is set on [ICP, segmentation and territories](../connective/icp-segmentation-territories.md). Opportunity stages after the AE accepts belong to [Sales](sales.md); headcount and pay plans to [Go-to-market planning, quotas and compensation](../connective/gtm-planning-quotas.md).

## Operator view

This area hasn't had its own operator interview yet. What follows is operator experience already recorded on the connective pages, generalised:[^operator]

- **Hand-raisers go to a BDR or an AE depending on the account.** Everything else reaches a BDR when it becomes an MQL, by territory or round robin.[^operator]
- **The BDR opens the opportunity.** For a BDR-sourced lead, the BDR creates the opportunity, and it becomes a sales qualified opportunity (SQO) when the AE accepts it at handoff. An AE can also create one directly.[^operator]
- **BDRs work only accounts no AE owns,** so the two never prospect the same account. At one company, accounts returned to a shared pool after 60 days with no open opportunity and no engagement.[^operator]
- **Every accepted lead ends with an outcome.** It becomes an SQL, or leaves as nurture (bad timing, with a reason and a cooling period), recycled or disqualified with a reason. None is left unworked.[^operator]
- **Leads at existing customers aren't BDR work.** New business or a new team goes to the AE; an upsell or new use case on the existing agreement goes to the CSM.[^operator]
- **BDR capacity is part of the headcount plan.** RevOps built the plan bottom-up from BDR and AE capacity, ramp and selling hours, and compared it with the top-down plan from the revenue target.[^operator]
- **The numbers change with the motion.** Response targets and SLAs differ between product-led, inbound and outbound teams, and with team size.[^operator]

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Comparable qualification across internal and outsourced teams

**Situation.** An infrastructure subscription vendor used an internal prospecting team and outsourced regional teams. They reported different stages and qualification outcomes, and outreach tools disagreed with CRM records.[^operator]

**Operating change.** RevOps standardized what Sales needed at handoff: a buyer need and use case, reason to act, decision-maker, estimated recurring value, expected close date and source. Teams shared outreach expectations and sequences. Sales took ownership through a handoff with an SLA.[^operator]

**Observed result.** Leadership had a common view of sourced pipeline. The interview reported better forecasting and resource alignment qualitatively.[^operator]

**Check to apply.** Sample handed-off opportunities by region and source. Compare acceptance and qualified conversion over matched cohorts, separate activity volume from buyer readiness, and record missing outreach events and SLA breaches.

## What good looks like by segment

| Segment | What good looks like | Warning sign |
|---|---|---|
| [Early-stage](../segments/early-stage.md) | Founder-led selling is the main motion for 44% of companies under $1M ARR;[^gu] the founder plus a couple of sellers show repeatable conversion before scaling.[^kazanjy] Ramp's first repeatable channel was cold email.[^ramp] | SDRs hired before first meetings convert at a repeatable rate.[^kazanjy] |
| [SMB](../segments/smb.md) | Below about $25K average deal size, roles consolidate (AEs own renewal and expansion), so a separate SDR layer is less common.[^bridgeae] | A full SDR-AE-CSM chain on small deals. |
| [Mid-market](../segments/mid-market.md), [Inside sales](../segments/inside-sales.md) | The classic pod: about 1 SDR to 2–2.4 AEs, aligned to AE territories,[^bridge][^wbd] with written handoff criteria.[^vis] | SDRs paid on meetings the AE never accepts.[^bridge] |
| [Enterprise](../segments/enterprise.md), [Field sales](../segments/field-sales.md) | Outbound and account-based plays lead deals over $50K;[^gu] decision-makers engaged in the first two stages (vendor data).[^ebsta] | SDRs and AEs prospecting the same account.[^operator] |
| [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md) | SDRs work accounts past product thresholds;[^posthog] outreach to free sign-ups went with faster growth (2023 survey).[^ovbench] Gamma's sales began by answering team inbound.[^gamma] | Every sign-up called. |
| [API product](../segments/api-product.md), [Data product](../segments/data-product.md) | Technical BDRs judged on moving developers toward production use, not contact attempts.[^decibel] | Cold calls to developers who signed up to try the product.[^decibel] |
| [Sensitive data](../segments/sensitive-data.md) | Qualification asks about data-processing, health-data and security-review needs.[^posthog] | Security needs found at contract. |

### Public comparison: GitLab’s acceptance and pipeline-credit review

GitLab documents inbound and outbound service levels, a structured BDR-to-AE handoff and a recurring audit of credited opportunities.[^gitlab-sdr]

**Check to apply.** Sample whether qualifying evidence existed at acceptance, whether the handoff clock used work hours as defined, and whether credited engagement predated the purchase. Company targets apply to GitLab’s operating model.

## Practices

### Inbound follow-up and qualification

Inbound leads lose value within the hour;[^hbr] most companies are still slow (figures on [Time to first touch](../metrics/time-to-first-touch.md)).[^workato] Response targets, stage rules and recycle rules are set on [Lead lifecycle](../connective/lead-lifecycle.md). The SDR team's job: reach each lead within its tier's target, qualify against written criteria, and give every lead an outcome.[^shoutex][^operator]

#### Examples

| Company | What they do | Source |
|---|---|---|
| GitLab (handbook, 2026) | Accounts flagged as qualified by automation must be accepted or disputed by the SDR the same day; no more than 10% of tasks past due | [^gitsla] |
| PostHog (handbook) | Sales leads come from product and billing thresholds; the test is a realistic path to $20,000 or more a year | [^posthog] |
| Anthropic (vendor case study) | Inbound is auto-enriched and scored by Claude; the opportunity upsert dropped from 3–4 hours to about 10 minutes | [^clayanth] |

**What good looks like**

- Hand-raisers get a first attempt within the hour, and the CRM shows it.[^hbr][^gitsla]
- Every MQL is accepted or disputed within a set window.[^gitsla]
- Several touches run before a lead is closed out.[^pedguide]
- **By company type:** product-led teams work only accounts above a value threshold;[^posthog] developer products send sign-ups to technical BDRs rather than cold calls.[^decibel]

**Common issues, root causes and fixes**

- **Slow first touch:** no routing tool, or batch routing. Fix: route instantly and alert (about four times faster in one vendor audit). See [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md).[^workato]
- **Leads never closed out:** no deadline for an outcome. Fix: an outcome by day 10 or 14 (SDR-H02). See [No path back from nurture](../failure-modes/no-recycle-path.md).[^shoutex]
- **Customer leads in the SDR queue:** the lead wasn't matched to its account. Fix: match before routing. See [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md).[^operator]

**Metrics teams usually watch**

- [Time to first touch](../metrics/time-to-first-touch.md), by intent tier.
- [Lead disposition coverage](../metrics/lead-disposition-coverage.md): whether every lead gets an outcome.
- [Time to assignment](../metrics/time-to-assignment.md): routing delay, separate from SDR delay.

### Outbound prospecting and signals

Outbound leads large deals: in one 2026 survey it was the top motion for deals over $50K (31%), ahead of inbound (24%) and account-based marketing (19%).[^gu] The same survey says inboxes are saturated and AI SDRs haven't lived up to the early hype.[^gu] Teams respond with smaller lists, better timing signals and personalised research.[^gu][^clay][^dbx10] The most acted-on signals are first-party: content engagement (52%), website visits (42%) and product usage (40%).[^gu]

#### Examples and benchmarks

| Company or cohort | What they do or the number | Source |
|---|---|---|
| Rippling (undated talk) | 150-person human-led outbound SDR team built in about 18 months; 1,300 outbound demos in a month; outbound over 50% of revenue | [^rippling] |
| Same | Human-led outbound converts at 3–7%, programmatic outreach at 0.5–1% | [^rippling] |
| Databricks (2026 talk) | SDR headcount held flat while AEs and solutions architects were added; personalised outbound response rose from 1–2% to 6–10% | [^dbx10] |
| Monaco (2026 talk, AI-native start-up) | One SDR books about 400 outbound meetings a month; research, signals and email are automated, cold calling stays human | [^dbx5] |
| Founder-led outbound (practitioner) | Mature outbound reaches about 5–7% positive response; 8–15% when the founder sends it | [^abel] |
| Clay customers (2025) | Rippling doubled cold-email performance (2023); OpenAI's enrichment coverage went from 40% to 80% | [^clay] |

**What good looks like**

- Outbound targets unowned ICP accounts showing a timing signal.[^operator][^gu]
- SDRs know their conversion from account to prospect to conversation to opportunity.[^gitsdr]
- Human and automated outreach are measured separately.[^rippling]
- Quality conversations, not activity counts, are the leading measure: the 2025 median was 4.1 a day against 112 activities.[^bridge]
- **By company type:** scaled hybrids run large human outbound teams;[^rippling] AI-heavy companies automate research and keep people on calls.[^dbx5]

**Common issues, root causes and fixes**

- **Activity without conversations:** SDRs measured on calls and emails sent. Fix: measure quality conversations and conversion to opportunity.[^bridge][^gitsdr]
- **Automated volume that burns the market:** programmatic sequences replace research. Fix: compare human and automated conversion and cap automated volume.[^rippling][^gu]
- **SDRs prospecting owned accounts:** ownership rules don't separate SDR and AE work. Fix: SDRs prospect only unowned accounts. See [Accounts held but not worked](../failure-modes/idle-owned-accounts.md).[^operator]

**Metrics teams usually watch**

- [SDR meeting conversion rate](../metrics/sdr-meeting-conversion-rate.md).
- [Pipeline per SDR](../metrics/pipeline-per-sdr.md).
- Quality conversations per SDR per day.[^bridge]

### The meeting handoff to the account executive

The handoff needs a written definition of a qualified meeting, an AE acceptance step and a deadline.[^gitsdr][^vis] Handoff service levels in general live on [Handoffs](../connective/handoffs.md).

SDR quotas are counted in meetings held ("stage 0") or in meetings the AE converts to a first-stage opportunity ("stage 1").[^bridge] One public company anchors SDR goals to sales-accepted opportunities and stage-1 net ARR, not meetings alone.[^gitsdr] Stages should describe the buyer's progress; a meeting held is a seller activity.[^kellblog]

#### Examples and benchmarks

| Company or cohort | What they do or the number | Source |
|---|---|---|
| Bridge Group, 351 companies (2025) | Median monthly quota 10 meetings held (16.0 introductory model, 9.0 fully qualified) or 6 converted; down 40% since 2018 | [^bridge] |
| GitLab (handbook, 2026) | AEs accept handed-off opportunities within 8 working hours; leaving discovery marks the opportunity sales-qualified, stamps a date and snapshots its value | [^gitsdr][^gitstages] |
| Agency client data (2026, vendor) | MQL to SQL 18.7% with documented BDR-to-AE criteria, 11.2% without (correlation) | [^vis] |

**What good looks like**

- A written definition of a qualified meeting, agreed by SDR and AE leaders.[^vis]
- The AE accepts or rejects each handoff within a deadline, with a reason.[^gitsdr]
- Sales managers judge accepted opportunities through pipeline progression, not meeting counts.[^gitsdr]
- **By company type:** introductory-meeting models set higher meeting quotas than fully qualified ones;[^bridge] enterprise teams hand over decision-makers engaged early (vendor data);[^ebsta] product-led teams hand over accounts past product thresholds.[^posthog]

**Common issues, root causes and fixes**

- **Meetings the AE won't work:** no agreed criteria, and SDRs paid on meetings held. Fix: written criteria and credit on acceptance. See [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md).[^vis][^bridge]
- **Handoffs that sit unaccepted:** no deadline for the AE. Fix: an acceptance window, reported weekly.[^gitsdr]
- **Stages that record activity:** "demo held" is a stage. Fix: stages defined by buyer progress with exit criteria.[^kellblog]

**Metrics teams usually watch**

- [SDR meeting conversion rate](../metrics/sdr-meeting-conversion-rate.md).
- [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md): SQL to opportunity, by source.
- Time from meeting to AE acceptance.[^gitsdr]

### Team design, ratios, pay and ramp

SDR team design is a capacity decision. The main source, a survey of 351 B2B companies (mostly North American SaaS, median revenue $47M), describes common practice, not the best ratio.[^bridge] Pods by motion are common; one practitioner's example pairs one SDR with two AEs and grows by adding pods.[^wbd] Ratios, ramp and attrition figures live on [Rep ramp time](../metrics/rep-ramp-time.md), [Seller attrition rate](../metrics/seller-attrition-rate.md) and [Pipeline per SDR](../metrics/pipeline-per-sdr.md).

#### Examples and benchmarks

| Company or cohort | What they do or the number | Source |
|---|---|---|
| Bridge Group, 351 companies (2025) | 1 SDR to 2.4 AEs, stable since 2018 (most common 1:2); 82% aligned to AE territories; SDRs per first-line manager from 3.6 under $5M revenue to 8.1 at $500M+ | [^bridge] |
| Same | Median OTE $80K at a 68:32 split ($55K base, $25K variable); ramp and attrition are on their metric pages | [^bridge] |
| Vendor dataset (2025) | 45–46% of businesses moved to full-cycle sellers; BDRs generate 27% of pipeline and AEs 19% | [^ebstagtm] |
| Databricks (2026 talk) | Keeps a human SDR team as an academy feeding future AEs, though outbound is heavily automated | [^dbx5] |
| Clay (2025) | Merged SDR, AE and SE roles into a "GTM engineer" function | [^clay] |
| Vercel (2026, self-reported) | SDR quotas rose 30% the quarter after automating 30 SDR workflows | [^vercel] |

**What good looks like**

- SDR headcount comes from the capacity plan, with survey ratios only as a cross-check.[^operator][^bridge]
- Quota and pay reward accepted pipeline, and pipeline per SDR is read against deal size.[^bridge]
- **By company type:** small-deal companies consolidate roles;[^bridgeae] AI-native companies merge roles or automate SDR workflows;[^clay][^vercel] some scaled companies keep SDRs as an AE talent pipeline.[^dbx5]

**Common issues, root causes and fixes**

- **Ratio copied from a survey:** the plan starts from 1:2.4. Fix: start from AE capacity and meetings needed. See [Quotas set top-down without a capacity check](../failure-modes/quota-without-capacity.md).[^bridge][^operator]
- **Attrition left out of the plan:** 40% a year means constant hiring. Fix: model ramp and attrition. See [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md).[^bridge]
- **Paid on meetings, not pipeline.** Fix: pay on meetings the AE converts. See [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md).[^bridge]

**Metrics teams usually watch**

- [Pipeline per SDR](../metrics/pipeline-per-sdr.md).
- [Rep ramp time](../metrics/rep-ramp-time.md) and [Seller attrition rate](../metrics/seller-attrition-rate.md), split by reason.
- [Quota attainment](../metrics/quota-attainment.md): share of SDRs at quota.

### AI agents in business development

AI agents now answer and qualify inbound, re-engage dormant leads and research accounts; 55% of sales organisations used AI for prospecting in one vendor survey.[^sfsosnews] Every result below is self-reported by the company or vendor, and none was independently measured.[^tunguz][^sfagent][^piper] The pattern that recurs: run the agent alongside people, hold conversion at the human baseline, then move people to work the agent can't do.[^vercel][^tunguz][^grosser]

#### Examples and benchmarks

| Company or cohort | What they do or the number | Source |
|---|---|---|
| Vercel (2025–2026, self-reported) | Inbound qualification went from 10 people to 1 (US) who reviews the agent's drafts, plus about 20% of a person for other regions (9 moved to outbound); six weeks in shadow mode; conversion held flat against humans; built by one GTM engineer part-time | [^vercel][^tunguz][^grosser] |
| Same, cost (sources disagree) | Under $5K a year plus 20% of an engineer, or about $1,000 a year | [^vercel][^grosser] |
| Salesforce (2025, vendor using its own product) | SDR agent worked 43,000+ leads, $1.7M new pipeline from dormant leads; "I don't know" answers fell from 30% to under 10% after data cleanup | [^sfagent] |
| Qualified's Piper at Salesforce (2026, vendor) | Live after 30 days; converts at 6% (denominator not defined); 60+ meetings a week | [^piper] |
| HubSpot (Q3 2025 call) | Prospecting Agent used by 6,400 customers, engaging over 1M prospects | [^hubq3] |
| ICONIQ (2026, anonymised) | A voice AI SDR handles over 90% of one company's EMEA inbound before a human | [^iconiqorg] |
| Bridge Group (2025) | AI SDRs appear as a category for the first time, at 1% of respondents | [^bridge] |
| 11x (Mar 2025 report) | Reported as claiming $14M ARR when contracts past a 3-month break clause were about $3M; the company disputed it | [^eleven] |

**What good looks like**

- An agent runs in shadow mode against human results before it acts alone.[^vercel]
- Its conversion is reported on the human baseline's definition, and a named person reviews its work.[^tunguz][^grosser]
- **By company type:** inbound triage is the common first use;[^vercel][^piper] dormant-lead re-engagement suits large databases.[^sfagent]

**Common issues, root causes and fixes**

- **Agent launched with no baseline.** Fix: shadow mode and a fixed conversion definition. See [AI SDR deployed without a baseline](../failure-modes/ai-sdr-without-baseline.md).[^vercel][^tunguz]
- **Agent answers from bad data.** Fix: clean knowledge first and track the fallback rate.[^sfagent]
- **Vendor revenue claims taken at face value.** Fix: check contract terms and references.[^eleven]

**Metrics teams usually watch**

- [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md): agent against human, same cohort definition.
- [SDR meeting conversion rate](../metrics/sdr-meeting-conversion-rate.md): whether agent-booked meetings convert.
- Agent fallback rate: share of conversations the agent can't answer.[^sfagent]

## Metrics

- [Pipeline per SDR](../metrics/pipeline-per-sdr.md): the team's output measure.
- [SDR meeting conversion rate](../metrics/sdr-meeting-conversion-rate.md): meetings the AE accepts.
- [Time to first touch](../metrics/time-to-first-touch.md) and [Lead disposition coverage](../metrics/lead-disposition-coverage.md): speed and outcome of inbound work.
- [Time to assignment](../metrics/time-to-assignment.md), [Unassigned lead rate](../metrics/unassigned-lead-rate.md), [Lead reassignment rate](../metrics/lead-reassignment-rate.md), [Lead distribution balance](../metrics/lead-distribution-balance.md): routing.
- [Rep ramp time](../metrics/rep-ramp-time.md) and [Seller attrition rate](../metrics/seller-attrition-rate.md): the capacity inputs.
- [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md): SAL to SQL and SQL to opportunity.
- [Sourced pipeline share](../metrics/sourced-pipeline-share.md): business development's share of new pipeline.

## Failure modes

- [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md): meetings the AE rejects.
- [AI SDR deployed without a baseline](../failure-modes/ai-sdr-without-baseline.md): agent impact unknown.
- [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md): inbound goes cold.
- [No path back from nurture](../failure-modes/no-recycle-path.md): leads never return.
- [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md): customer leads in the SDR queue.
- [Accounts held but not worked](../failure-modes/idle-owned-accounts.md): SDRs locked out of idle accounts.
- [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md): the team is always short.
- [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md): pay for meetings, not pipeline.
- [Outbound sent without a consent check](../failure-modes/outbound-without-consent-check.md): sends that need consent go without one.

## Auditor questions

- **SDR-Q01** What happens in the first hour after a demo request? Show me the last ten and their first-touch times.
  - Listen for: [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md)
- **SDR-Q02** What makes a meeting qualified, and where is that written?
  - Listen for: [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md)
  - Follow-up: if "the AE decides", ask SDR-Q03.
- **SDR-Q03** How does the AE accept a handed-off meeting, how fast, and what share were rejected last quarter?
  - Listen for: [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md)
- **SDR-Q04** What is an SDR's quota counted in: activities, meetings held, or meetings the AE converts?
  - Listen for: [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md), [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md)
- **SDR-Q05** Which accounts may an SDR prospect, and what stops an SDR and an AE working the same account?
  - Ask if: [Inside sales](../segments/inside-sales.md), [Field sales](../segments/field-sales.md), [Enterprise](../segments/enterprise.md)
  - Listen for: [Accounts held but not worked](../failure-modes/idle-owned-accounts.md), [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md)
- **SDR-Q06** What happens to a lead the SDR disqualifies for timing? When does it come back?
  - Listen for: [No path back from nurture](../failure-modes/no-recycle-path.md)
- **SDR-Q07** How did you decide how many SDRs to hire, and how does the plan handle ramp, promotion and attrition?
  - Skip if: [Early-stage](../segments/early-stage.md)
  - Listen for: [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md)
- **SDR-Q08** How much pipeline does each SDR create a year, and how many of their meetings become opportunities?
  - Skip if: SDR-Q07 found no SDR team.
  - Listen for: [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md)
- **SDR-Q09** Which signals decide who an SDR contacts this week?
  - Listen for: [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md)
- **SDR-Q10** Do any AI agents answer, qualify or contact leads? How was their conversion compared with people before they went live?
  - Listen for: [AI SDR deployed without a baseline](../failure-modes/ai-sdr-without-baseline.md)
  - Follow-up: ask who reviews the agent's conversations and how often.
- **SDR-Q11** Which sign-ups or product accounts do SDRs contact, and what do they offer developers?
  - Ask if: [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md), [API product](../segments/api-product.md), [Data product](../segments/data-product.md)
  - Listen for: [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md)
- **SDR-Q12** Before a sequence launches, how do you check that each contact's country and recipient type allow it, and where does a bought list's consent come from?
  - Listen for: [Outbound sent without a consent check](../failure-modes/outbound-without-consent-check.md)

## Maturity rubric

- **0 — None:** no SDR function; founders or AEs prospect ad hoc.[^unsourced]
- **1 — Activity-driven:** SDRs exist and are measured on calls and emails sent; meetings are handed over with no written criteria.[^unsourced]
- **2 — Defined:** written qualification criteria, tiered response targets, AE acceptance with a deadline, and territory alignment.[^gitsla][^gitsdr][^bridge]
- **3 — Pipeline-based:** quota and pay count converted meetings or pipeline; conversion at each step is reported; ramp and attrition are in the capacity plan.[^bridge][^gitsdr][^operator]
- **4 — Managed:** signals decide outreach; human and automated outreach are measured separately; any AI agent went live after a shadow period against a human baseline and is reviewed by a named person.[^gu][^rippling][^vercel]

## Handoffs

- **SDR-H01** Business development → [Sales](sales.md).
  - Trigger: the SDR holds a qualifying meeting and creates the opportunity.[^operator]
  - Owner: the SDR until the AE accepts; then the AE.[^operator][^gitsdr]
  - Data that must travel: account, contacts met, pain, timing, next step, source, and the fields the written criteria require.[^vis][^unsourced]
  - Service level: AE acceptance within 8 working hours of the meeting at one public company.[^gitsdr]
  - Failure signal: [SDR meeting conversion rate](../metrics/sdr-meeting-conversion-rate.md) falls or rejections go unrecorded. See [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md).[^gitsdr]
- **SDR-H02** Business development → [Marketing](marketing.md).
  - Trigger: the SDR closes a lead as nurture (bad timing) or recycled.[^operator]
  - Owner: marketing, for nurture.[^operator]
  - Data that must travel: the reason, the cooling period and the return date.[^operator]
  - Service level: by day 10 or 14 every lead has an outcome.[^shoutex]
  - Failure signal: nurtured leads that never come back; see [Recycled lead reactivation rate](../metrics/recycled-lead-reactivation-rate.md) and [No path back from nurture](../failure-modes/no-recycle-path.md).[^unsourced]

## Evidence gaps

- All AI SDR results are self-reported or contested; no independent, controlled study was found, and Vercel's two cost figures disagree.[^vercel][^grosser][^eleven]
- SDR ratios, quotas and pay come from one survey that skews to North American SaaS.[^bridge]
- No source ties SDR pay design (meetings held vs converted) to outcomes.
- The 2011 speed-to-lead research predates chat and scheduling tools; the recent audit is a vendor sample of 114 companies.[^hbr][^workato]
- Outbound conversion figures come from single companies' talks and one practitioner's clients.[^rippling][^dbx10][^abel]
- No YC-published outbound or SDR benchmarks were found, and no measured meeting-to-opportunity conversion with a stated definition.
- This area hasn't had its own operator interview.[^operator]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^bridge]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06 (survey of 351 companies).
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22 (survey).
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor).
[^ebstagtm]: Ebsta and Pavilion, "GTM Benchmarks 2025", org-model pages (vendor).
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
[^hbr]: Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", Harvard Business Review, March 2011.
[^workato]: Workato, "B2B lead response times across 114 companies", 2026-03-19 (vendor).
[^gitsdr]: GitLab Handbook, "Sales development", modified 2026-12-01.
[^gitsla]: GitLab Handbook, sales development response targets, 2026.
[^gitstages]: GitLab Handbook, opportunity types and stages, 2026.
[^pedguide]: The Pedowitz Group, "What SLAs should exist between sales and marketing", undated.
[^shoutex]: ShoutEx, "Marketing and sales SLA", data checked 2026-09-26.
[^vis]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (vendor client data).
[^rippling]: SaaStr, Rippling's growth tactics at scale, undated.
[^ramp]: Pocus, interview on Ramp's revenue engine, 2024-02-27.
[^clay]: Contrary Research, "Clay business breakdown", 2025-07-10.
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", undated (vendor case study).
[^vercel]: SaaStr, "Top 5 learnings from Vercel's COO", 2026 (self-reported).
[^tunguz]: Tunguz, "Vercel's AI sales agents", 2025-11-30 (self-reported).
[^grosser]: Lenny's Podcast, Jeanne DeWitt Grosser (Vercel COO), 2025-11-30 (self-reported).
[^sfagent]: Salesforce, "From pilot to playbook", first year using Agentforce, 2025-09-18 (vendor using its own product).
[^piper]: Salesforce, "Agentic presales with Qualified's Piper", 2026-07-29 (vendor).
[^sfsosnews]: Salesforce, State of Sales 2026 announcement (vendor survey).
[^eleven]: TechCrunch, report on 11x customer claims, 2025-03-24 (anonymous sources; disputed).
[^iconiqorg]: ICONIQ, "Building the modern GTM org", 2026 (survey; anonymised anecdotes).
[^hubq3]: HubSpot, Q3 2025 earnings call, 2025-11-05.
[^decibel]: Decibel, "Selling to developers and the role of technical BDRs", undated.
[^wbd]: Winning by Design, "How to build a powerful sales team", undated.
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^gamma]: SaaStr, Gamma's CEO on $100M ARR without a sales team, undated.
[^kellblog]: Kellogg, "Demo is not a sales cycle stage", Kellblog, 2021-12-15.
[^ovbench]: OpenView, "2023 Product Benchmarks Report", 2023 (read through an archive).
[^dbx5]: SaaStr, Databricks CRO Ron Gabrisko, 5 learnings, 2026-10-28 (practitioner; Monaco is the host's company).
[^dbx10]: SaaStr, Databricks CRO Ron Gabrisko, top 10 learnings, 2026-11-28 (practitioner).
[^abel]: Lenny's Podcast, Jen Abel, founder-led sales, 2024-11-24 (practitioner, client work).
[^kazanjy]: Lenny's Podcast, Pete Kazanjy, "Founder-led sales", 2022-12-15 (practitioner).

[^gitlab-sdr]: GitLab Handbook, Sales Development.
