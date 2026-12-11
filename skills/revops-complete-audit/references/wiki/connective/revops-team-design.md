---
type: Connective Topic
title: RevOps team design and hiring
description: "Which roles a RevOps team needs, in what order to hire them, how to organise and size the team, by company type."
status: stable
tags: [connective, team-design]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: glvp, resource: /sources/gitlab-vp-field-operations-job.md }
  - { id: glfam, resource: /sources/gitlab-sales-job-families.md }
  - { id: glsops, resource: /sources/gitlab-sales-operations-job-family.md }
  - { id: glcomm, resource: /sources/gitlab-sales-commissions-job-family.md }
  - { id: gldd, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: glsys, resource: /sources/gitlab-sales-systems.md }
  - { id: a16zrevops, resource: /sources/a16z-how-much-invest-revops-2025.md }
  - { id: diorio, resource: /sources/customerthink-diorio-revops-review-2024.md }
  - { id: rwiz, resource: /sources/revenue-wizards-revops-2025.md }
  - { id: mops, resource: /sources/marketingops-rise-of-revops-2025.md }
  - { id: iconiq, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: iconiqgtm25, resource: /sources/iconiq-state-of-gtm-2025.md }
  - { id: santa, resource: /sources/usergems-santa-elena-revops.md }
  - { id: bainrs, resource: /sources/bain-rosetta-stone-2019.md }
  - { id: saastr100, resource: /sources/saastr-first-100-hires.md }
  - { id: saastrops, resource: /sources/saastr-first-sales-ops-hire.md }
  - { id: coopgtme, resource: /sources/revopscoop-podcast-gtm-engineer-2026.md }
  - { id: coopdd, resource: /sources/revopscoop-deal-desk-2025.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: oai, resource: /sources/openai-gtm-postings-2026.md }
  - { id: ramp, resource: /sources/ramp-postings-2026.md }
  - { id: vercelj, resource: /sources/vercel-postings-2026.md }
  - { id: claygtm, resource: /sources/clay-gtm-engineering-2026.md }
  - { id: clayfn, resource: /sources/clay-gtm-engineering-function-2026.md }
  - { id: poyar, resource: /sources/growth-unhinged-gtm-engineer-2025.md }
  - { id: bloom, resource: /sources/bloomberry-gtm-engineering-jobs.md }
  - { id: tunguzv, resource: /sources/tunguz-vercel-lead-agent-2025.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: saastrv, resource: /sources/saastr-vercel-coo.md }
  - { id: deloitte, resource: /sources/deloitte-digital-revops-2024.md }
  - { id: forr26, resource: /sources/forrester-revops-challenges-2026.md }
  - { id: forr23, resource: /sources/forrester-revops-myths-2023.md }
  - { id: forrsf, resource: /sources/forrester-salesforce-revops-maturity-2021.md }
  - { id: tunguzorg, resource: /sources/tunguz-saas-org-structure-2020.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: rcoopstate, resource: /sources/revops-coop-state-2025.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
x-revops-relations:
  - { rel: part_of, to: /stages/revops-operating-system.md }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "the head of RevOps designs the team; at small companies the CEO or sales leader does" }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md, note: "RevOps headcount is part of the GTM plan" }
  - { rel: runs_on, to: /connective/systems.md, note: "systems roles and change control" }
  - { rel: reviewed_in, to: /connective/operating-cadences.md }
---

# RevOps team design and hiring

## Summary

**Scope:** which roles a RevOps (revenue operations) team holds, when to hire each, how the team is organised and how its work is measured.

**What good looks like:**

- **A written mandate before roles.** Define RevOps as a capability first, then design structure.[^forr23] In the one large survey, RevOps most often owns strategy and planning (70%), then compensation, analytics and enablement.[^alex]
- **A first hire by about 8 reps,** earlier with capital,[^saastrops] or when the founder stops being the main seller.[^santa] The first need may be CRM, reporting, forecasting or comp rather than a leader.[^santa] 23% of RevOps people work solo.[^rwiz]
- **Specialise as volume grows.** One investor framework puts about 5 AEs per RevOps person early and about 10 at 51–150 AEs (no sample).[^a16zrevops] Deal desk starts as part of a RevOps role and splits out when volume and complexity rise.[^coopdd]
- **A reporting line with authority.** 38% report to the CRO; at small companies many report to the CEO.[^rwiz] Reporting into Finance is relatively common at consumption-priced companies.[^iconiq]
- **Agents with named owners.** Each AI-assisted workflow needs a named owner for wrong output.[^forr26]

**The maintainer's six-role hypothesis** (CRM admin, GTM engineer, business analyst, RevOps analyst, deal desk, data scientist) is **refined, not confirmed.** All six exist, but no source links a team's mix of roles to outcomes. The evidence ranks strategy and planning, analytics, compensation and enablement highly. "Business analyst" folds into systems or analytics. The GTM engineer is emerging, on mostly vendor evidence. A data scientist sits inside RevOps mainly at companies over $1B revenue.[^alex][^poyar][^oai] See [the hypothesis check](#the-hypothesis-check).

**Top failure modes:** [RevOps run as a ticket queue](../failure-modes/revops-as-ticket-queue.md), [AI workflows without an owner](../failure-modes/agent-workflows-without-an-owner.md), [Automation changes made without testing](../failure-modes/untested-automation-changes.md), [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).

**Roles:** [RevOps leader](../roles/revops-leader.md) designs the team; the other role pages are listed under [Role families](#role-families). **Stage:** [The RevOps operating system](../stages/revops-operating-system.md).

## Scope

This page covers the RevOps team itself: its mandate, the roles in it, hiring order and triggers, ratios, organisation models, reporting lines, compositions by company type, the effect of AI agents, and how to measure the team. Each role's detail is on its page in `roles/`. Systems change control is on [Systems](systems.md); capacity planning for sellers is on [Planning and quotas](gtm-planning-quotas.md); the intake form is the [RevOps intake template](../templates/revops-intake-and-prioritisation.md).

## Operator view

From the maintainer's interviews, generalised. They describe what the RevOps team owned, not how it was sized or the order in which people were hired; the operator gave no figures on either.[^operator]

- **Systems and automation:** RevOps built CRM automations (routing, conditional fields, renewal creation, delivery records on closed won), tested each with a small canary group and then in full, and documented every one where the team could search it.[^operator] See the case [CRM governance and automation release](../cases/operator-crm-governance-and-automation-release.md).
- **Reporting:** RevOps built dashboards for every team plus CRM hygiene dashboards for missing fields and duplicates, and owned the data-quality review with CRM admins.[^operator]
- **Commercial rules:** RevOps owned the product catalogue and price book,[^operator] and agreed the standard for non-standard deals with finance.[^operator]
- **Deal desk:** a team chat channel staffed by sales managers and RevOps, usually answering the same business day; no dedicated desk.[^operator]
- **Planning and models:** RevOps built the headcount plan bottom-up from seller capacity,[^operator] and owned lead scoring, sometimes with data scientists or engineers.[^operator]
- **Enablement:** tracked battlecard use alongside win rate by competitor.[^operator]

## How it works

### The RevOps mandate and scope

RevOps joins marketing, sales and customer success operations under one set of processes, data and systems. What it owns varies widely.

- **What RevOps owns in the one large survey** (130+ companies, 85% over $1B revenue, self-rated):[^alex]
  - Owns: strategy and planning 70%, compensation management 56%, analytics and reporting 55%, training and enablement 52%.
  - Supports: segmentation and coverage 68%, headcount and role design 57%, quota and territory 56%, deal support, quoting and pricing 55%.
- **Bain's five table-stakes capabilities** for B2B commercial operations are market opportunity definition, GTM strategy and design, incentives and goal setting, pipeline and forecast support, and enablement and training. The fastest growers were 4x as likely to be best in class on them.[^bainrs]
- **One public company's mandate** spans planning, comp design, forecasting, deal approvals, tools, enablement and board material; see [RevOps leader](../roles/revops-leader.md).[^glvp]
- **Admin-only RevOps is common.** 31% of organisations limit RevOps to administrative tasks, and only 10% have optimised it across all GTM functions.[^deloitte] Many RevOps teams report into sales or marketing without strategic authority over them.[^mops]
- **Often left out:** billing operations and finance.[^forrsf]

**What good looks like**

- A written charter names what RevOps owns, what it supports and what it doesn't touch.[^forr23][^unsourced]
- Strategy and planning, analytics, systems, comp and enablement each have a named owner, inside or outside RevOps.[^alex][^bainrs]
- RevOps time is not all requests; at one company, ops team members get at least 50% of their time for their department's strategic project.[^workato]
- **By company type:** early on the mandate is CRM, reporting, forecasting or comp;[^santa] at scale it adds planning, deal desk, commissions and enablement as separate teams.[^glfam]

**Common issues, root causes and fixes**

- **Issue: RevOps is a help desk.** No charter, so every request is equal. Fix: a charter and one intake with scoring. See [RevOps run as a ticket queue](../failure-modes/revops-as-ticket-queue.md).[^deloitte][^mops]
- **Issue: structure designed before the mandate.** Fix: define the capability, then the org chart.[^forr23]
- **Issue: billing and finance outside the model.** Fix: include them in the RevOps scope or name the handoff.[^forrsf]

**Metrics teams usually watch**

- Share of RevOps time on planned projects versus requests (a team measure; no published benchmark).[^workato][^unsourced]
- [Metric definition coverage](../metrics/metric-definition-coverage.md): whether the numbers RevOps owns are defined once.

### Role families

| Family | Role pages | What it covers |
|---|---|---|
| Leadership | [RevOps leader](../roles/revops-leader.md) | Mandate, team design, board material, the plan[^glvp] |
| Strategy and planning | [GTM strategy and planning](../roles/gtm-strategy-planning.md) | Segmentation, coverage, capacity, territories, quotas[^alex] |
| Functional ops | [Sales operations](../roles/sales-operations.md), [Marketing operations](../roles/marketing-operations.md), [Customer success operations](../roles/customer-success-operations.md) | Each function's process, data and reporting[^glfam][^alex] |
| Systems | [CRM administrator](../roles/crm-administrator.md), [Business systems analyst](../roles/business-systems-analyst.md), [GTM engineer](../roles/gtm-engineer.md) | Configuration, requirements, integrations, automation, agents[^glfam][^anth] |
| Analytics and data | [RevOps analyst](../roles/revops-analyst.md), [Analytics engineer](../roles/analytics-engineer.md), [Data scientist](../roles/data-scientist.md) | Reporting, forecasting support, data models, scoring[^alex][^anth] |
| Deal execution | [Deal desk](../roles/deal-desk.md) (with order management) | Non-standard deals, approvals, booking[^glfam] |
| Pay and readiness | [Compensation analyst](../roles/compensation-analyst.md), [Enablement manager](../roles/enablement-manager.md) | Commission plans and payouts; onboarding, training, playbooks[^glcomm][^alex] |

Partner operations and pricing operations exist at some companies (GitLab has channel and alliances specialties; Alexander lists pricing as a RevOps sub-function), but no opened source covers when to add them, so they have no page.[^glsops][^alex]

**What good looks like**

- Every family above has a named owner, even if one person holds several.[^santa]
- At scale, systems split into administrator, engineer and architect, separate from sales operations.[^glfam]
- **By company type:** see [Team compositions by company type](#team-compositions-by-company-type).

**Common issues, root causes and fixes**

- **Issue: one generalist holds systems, analytics and comp for too long.** No trigger for splitting roles. Fix: use the triggers under [Hiring order and triggers](#hiring-order-and-triggers).[^unsourced]
- **Issue: titles overlap.** GTM engineer and RevOps postings share 9 of their top 10 responsibilities (vendor analysis).[^bloom] Fix: define roles by what they own, not by title.

**Metrics teams usually watch**

- Open requests by family and age (a team measure).[^unsourced]

### The hypothesis check

The maintainer proposed that a strong RevOps team has a Salesforce or CRM admin, a GTM engineer, a business analyst, a RevOps analyst, deal desk and a data scientist. No opened source links a mix of roles to outcomes: the outcome studies compare having RevOps, or its maturity, not which roles it holds.[^alex][^deloitte][^forrsf] So each role is judged on how common it is, when it appears and where it sits.

| Proposed role | Verdict | Evidence |
|---|---|---|
| CRM / Salesforce admin | **Supported** | 76% of large companies have a dedicated tools admin.[^alex] GitLab and Anthropic run dedicated systems teams; at scale it splits into admin, engineer and architect.[^glfam][^anth] |
| RevOps analyst | **Supported; the most consistent of the six** | 86% have a reporting and analytics specialist.[^alex] At about $10M ARR, expect a sales ops lead plus at least one analyst.[^saastr100] |
| Deal desk | **Supported, stage-dependent** | Starts as part of a RevOps role and splits out with volume and complexity.[^coopdd] Dedicated desks at GitLab, Anthropic, OpenAI and Vercel.[^glfam][^anth][^oai][^vercelj] No ARR threshold in any source. |
| Business analyst | **Refine: merge** | Appears as a business systems analyst on a systems team,[^anth] or as a reporting analyst.[^glfam][^alex] No source shows a generic "business analyst" as a separate RevOps role. |
| GTM engineer | **Emerging; mostly vendor evidence** | Under 10 posts a month in 2024, 45 a month by mid-2025, still 1 per 14 RevOps posts.[^poyar] Fits sales-led, lower-ACV, programmatic motions, not PLG.[^poyar] Clay coined the term and sells the tool.[^claygtm] |
| Data scientist | **Conditional** | 81% in a sample mostly over $1B revenue.[^alex] At OpenAI and Ramp, data scientists sit in a separate data org.[^oai][^ramp] |

**What the six omit,** ranked equal or higher in the sources: strategy and planning (91% dedicated, 70% owned),[^alex] compensation operations (50% dedicated, 56% owned; dedicated at OpenAI and GitLab),[^alex][^oai][^glcomm] enablement (67% dedicated; a Bain table-stakes capability),[^alex][^bainrs] the leader role, and new AI workflow roles at OpenAI and Anthropic.[^oai][^anth]

**A revised framing.** Three layers, each sourced where marked: one generalist first;[^rwiz][^santa] then a systems owner, an analyst and a planning and comp owner;[^saastr100][^coopgtme] then specialist families, with data science partnered from a central data team.[^glfam][^oai][^ramp] The order of the middle layer is not settled by any source.

**What good looks like**

- The team is designed from the work (planning, systems, analytics, comp, deal desk, enablement), not from a list of titles.[^forr23]
- A data scientist is hired into RevOps only when the company has the data volume and a central data team can't serve it.[^alex][^oai][^unsourced]
- **By company type:** the six-role set fits a sales-led company of some scale; early-stage companies hold most of it in one or two people.[^rwiz][^a16zrevops]

**Common issues, root causes and fixes**

- **Issue: hiring a GTM engineer to fix an undefined process.** The role automates what exists. Fix: write the process and owner first.[^forr23][^unsourced]
- **Issue: a data scientist with no clean data.** Fix: fund data foundations first; one AI lab puts a data engineer for entity resolution inside its GTM systems team.[^anth]

**Metrics teams usually watch**

- [Metric definition coverage](../metrics/metric-definition-coverage.md) and [Forecast accuracy](../metrics/forecast-accuracy.md): what the analytics roles deliver.

### Hiring order and triggers

**The first hire.**

- With capital, hire sales ops at one manager plus 4 reps; at minimum by 8 reps, when the team splits into teams.[^saastrops]
- Hire as early as affordable once there is data and a sales motion, or when the founder stops being the main seller.[^santa] One COO advises founders to bring RevOps in earlier than they think.[^grosser]
- The first need may be CRM setup, reporting, forecasting or comp rather than a leader.[^santa]
- Without data infrastructure, hiring goes wrong: one CRO found 6–8 months after hiring sellers that she had hired the wrong profiles, because no data separated simple from complex demand.[^vanta]

**The second and third hires.** Practitioners disagree. One guest would hire a cross-functional analyst before functional specialists, but would pick a GTM engineer if allowed only one hire; the host hired a systems person first to cover his own gaps.[^coopgtme] Pick the skill the first hire lacks.[^coopgtme]

**By stage.** The sizes by AEs, ARR and company scale are in [Team compositions by company type](#team-compositions-by-company-type). Two ratios exist: about 5 AEs per RevOps person early, rising to about 10 at 51–150 AEs (investor framework, no sample),[^a16zrevops] and 1 sales ops person per 8.7 sellers in XaaS, 12.9 in manufacturing and 7.1 in digital media at large companies (survey; channel sellers included).[^alex] The a16z ratio counts all RevOps per AE; the Alexander ratio counts sales ops per seller of every kind. They are not comparable.[^a16zrevops][^alex] Top sizing factors in the survey: technology investments 79%, workload such as quotes and orders 68%, revenue 54%.[^alex]

**Triggers for splitting roles out:**

- **Deal desk:** slow legal responses, stalled redlines, hard-to-reach approvers, complex bundling, unautomated approvals. Don't staff for one person at quarter-end peaks.[^coopdd]
- **Systems engineering:** technology investment is the top sizing factor.[^alex] Coded automation and agents need engineers.[^anth]
- **Comp operations, analytics engineering, data science:** no opened source gives a trigger.

**What good looks like**

- Each later hire answers a named trigger (volume, a new system, audit) written in the GTM plan.[^coopdd][^alex][^unsourced]
- **By company type:** usage-priced companies spend about 30% of RevOps time on data and reporting, which argues for analytics earlier.[^iconiq]

**Common issues, root causes and fixes**

- **Issue: a senior leader hired first with nobody to build.** Fix: hire for the first need (CRM, reporting, forecasting or comp).[^santa]
- **Issue: no RevOps until the mess is visible.** Fix: hire by about 8 reps.[^saastrops]
- **Issue: headcount sized on quarter-end peaks.** Fix: automate and cross-train.[^coopdd]

**Metrics teams usually watch**

- AEs (or sellers) per RevOps person, stating which ratio is used.[^a16zrevops][^alex]
- [ARR per employee](../metrics/arr-per-employee.md) for the whole GTM team.

### Organisation models and reporting lines

**Three structures.**

| Model | Evidence |
|---|---|
| Centralised cross-functional RevOps | 43% of the survey; cross-functional teams 1.4x as likely to self-rate effective; no dominant structure.[^alex] |
| Embedded or decentralised (ops sit with each function, geography or business unit) | 53% run standalone marketing, sales and service ops; standalone ops are split by geography in 37% and by business unit in 14% (multi-select).[^alex] |
| Hybrid with a centre of excellence | A centre of excellence for data, analytics and technology is often the best fit; RevOps doesn't require centralising headcount.[^forr23] |

Large firms may prefer federated, smaller firms centralised (vendor-commissioned).[^forrsf] One book names three leadership models: one leader over all revenue functions, functional leaders under agreed rules, or merged ops under one executive (read via a review).[^diorio]

**Wider GTM org shape.** In investor surveys, sales-led companies put about 45% of sales headcount in AEs, and AI-forward companies run GTM teams about 20–30% leaner;[^iconiq] AI-native companies put about 31–34% of GTM headcount in post-sales against about 23% at fast-growing non-AI companies.[^iconiqgtm25]

**Reporting line.**

- 38% report directly to the CRO; at smaller companies many report to the CEO.[^rwiz]
- Answers range from CRO to COO to CFO.[^mops] At consumption- or outcome-priced companies, reporting into Finance is relatively common, giving the CFO sight of forecast assumptions.[^iconiq]
- Examples: GitLab's VP of Field Operations reports to the CRO;[^glvp] one company unified GTM operations under a COO of GTM Operations;[^workato] a Ramp GTM operations posting sits in Strategic Finance;[^ramp] Clay's GTM engineering reports to a co-founder and head of ops (vendor).[^clayfn]
- Linkage to sales and marketing matters more than the box on the chart.[^bainrs][^santa]

**What good looks like**

- The RevOps leader reports to whoever owns the whole revenue number, with authority over the processes RevOps runs.[^rwiz][^mops]
- Data, analytics and systems are shared even if functional ops sit with their teams.[^forr23]
- **By company type:** see the reporting-line bullets above.

**Common issues, root causes and fixes**

- **Issue: RevOps reports into one function and serves only it.** 45% of teams prioritise Sales over other functions.[^rwiz] Fix: report to the owner of the whole number.[^unsourced]
- **Issue: no budget or tool authority.** Only a minority control their own budget or tools.[^mops] Fix: give RevOps the GTM tool budget.[^unsourced]

**Metrics teams usually watch**

- Share of requests by function, against the plan.[^unsourced]

### Team compositions by company type

Funding rounds are not what the sources measure: they give reps, AEs or ARR. The round labels below map those anchors by **reasoning**. Basis: **S** sourced, **O** operator, **R** reasoning.

| Company type | Anchor in sources | Composition | Basis |
|---|---|---|---|
| Seed / YC, founder selling | Under 8 reps | Founder or one generalist; GTM automation via an agency first[^poyar]; first ops hire by 8 reps.[^saastrops] | S (anchor), R (label) |
| Series A | 0–25 AEs; up to about $10M ARR | 2–5 RevOps at about 5:1;[^a16zrevops] a sales ops lead plus an analyst near $10M ARR;[^saastr100] deal desk part of a role.[^coopdd] | S, R |
| Series B–C | 26–50 AEs; CRO at $20–50M ARR | 6–7 RevOps at about 7.5:1;[^a16zrevops] a CRO arrives.[^tunguzorg] Separate systems owner, analyst, comp and planning owner (order unsourced).[^unsourced] | S, R |
| Scaled / pre-IPO | 51–150 AEs; $100M+ ARR | 10–15 RevOps at about 10:1, with a VP of RevOps and an analytics and data director;[^a16zrevops] one company's 35: sales ops 5, marketing ops 5, enablement 6, deal desk 3, analytics 3, partner ops 3, CS ops 2, plus comp.[^workato] | S |
| Public enterprise | Mostly $1B+ revenue | Separate families for ops, systems admin and engineer, strategy, planning, analytics, deal desk and order management, commissions, CS ops, partner ops, enablement;[^glfam] 1 sales ops per 8.7 sellers in XaaS;[^alex] data scientist dedicated at 81%.[^alex] | S |

**Variants.**

| Variant | What differs | Basis |
|---|---|---|
| [Product-led](../segments/plg.md) | No opened source on RevOps composition. GTM engineers fit sales-led motions better.[^poyar] GitLab has a separate self-serve operations family.[^glfam] | S (thin) |
| Sales-led, lower ACV | The best fit for GTM engineers and programmatic outbound.[^poyar] | S |
| [Hybrid motion](../segments/hybrid-motion.md) | One roughly 50/50 self-serve and sales-led company put GTM engineering under ops and forecasting in Finance (vendor).[^clayfn] | S (vendor) |
| [Usage-based](../segments/usage-based.md) | RevOps into Finance more common; about 30% of RevOps time on data and reporting;[^iconiq] deal desk handles commit, ramp and consumption terms.[^anth] | S |
| [Seat subscription](../segments/seat-subscription.md) | The model most opened sources describe, such as one public company's job families; no source contrasts it with other pricing models.[^glfam] | S (thin) |
| [Services-heavy](../segments/services-heavy.md) | One AI lab runs GTM strategy and operations for professional services.[^oai] | S (thin) |
| [Marketplace](../segments/marketplace.md) | No opened source. | none |
| [Horizontal](../segments/horizontal-saas.md) vs [vertical](../segments/vertical-saas.md) | No opened source. | none |
| Audited or [sensitive data](../segments/sensitive-data.md) | Commissions roles support SOX audits;[^glcomm] systems pipelines built for "a system under audit";[^anth] CRM changes on a weekly release with compliance review of emergencies.[^glsys] | S |
| AI-native applications | One GTM engineer built Vercel's lead agent;[^tunguzv] Ramp puts quote-to-cash engineering in Engineering;[^ramp] AI-forward GTM teams run about 20–30% leaner.[^iconiq] | S |
| AI labs | Several GTM strategy and operations roles; GTM systems with business systems analysts, integration and AgentOps engineers; regional deal desks; comp ops in RevOps; data science in a separate org.[^oai][^anth] | S (one-day job snapshot) |
| Data infrastructure | No opened source on RevOps composition. | none |

**What good looks like**

- The composition matches the anchor (sellers, ARR) the company is actually at, not the funding round.[^a16zrevops][^saastr100]
- **By company type:** rows marked "none" need evidence before anyone copies them.

**Common issues, root causes and fixes**

- **Issue: copying a public company's org chart early.** Fix: hire for the work the company has now.[^santa]
- **Issue: copying an AI lab's GTM systems team.** Fix: start with an agency and measure.[^poyar]

**Metrics teams usually watch**

- RevOps headcount against the sizing factors (technology, workload, revenue).[^alex]

### AI and agents in the RevOps team

- **Who builds agents.** Frontline reps prototype agents; RevOps scales them.[^iconiq] At Vercel, one GTM engineer spending about 25–30% of their time built the inbound lead agent; inbound went from 10 SDRs to 1 who reviews its work.[^tunguzv][^grosser] Its running cost is reported as about $1,000 a year[^grosser] or under $5,000 a year plus about 20% of an engineer;[^saastrv] the sources disagree.
- **New roles.** OpenAI hires for GTM operations and agentic workflows, defining when a person reviews an agent's action.[^oai] Anthropic hires an AgentOps engineer to build a change pipeline with fully agentic, human-in-the-loop and AI-assisted lanes for a system under audit.[^anth]
- **Ownership.** Each AI-assisted workflow needs a named owner for wrong output, and time saved can be offset by verification elsewhere.[^forr26]
- **Shadow mode.** Vercel ran its lead agent for six weeks in shadow mode before removing the expert from the loop.[^saastrv]
- **What moves to agents:** enrichment, scoring, routing, research and drafting.[^clayanth][^grosser] 25% of RevOps teams use AI for reporting.[^rwiz]
- **Leaner teams.** AI-forward GTM teams run about 20–30% leaner.[^iconiq] No source measures whether RevOps itself shrinks.

**What good looks like**

- Every agent has a named owner, a human-review rule and a measured baseline.[^forr26][^oai][^tunguzv]
- Agent changes go through the same change control as CRM automations.[^anth][^glsys]
- **By company type:** AI labs staff agent operations as a role;[^oai][^anth] smaller companies add it to the GTM engineer or systems owner.[^coopgtme][^unsourced]

**Common issues, root causes and fixes**

- **Issue: agents launched without an owner or baseline.** Fix: see [AI workflows without an owner](../failure-modes/agent-workflows-without-an-owner.md) and [AI SDR deployed without a baseline](../failure-modes/ai-sdr-without-baseline.md).[^forr26][^saastrv]
- **Issue: time saved is spent checking output.** Fix: measure verification time with time saved.[^forr26]

**Metrics teams usually watch**

- [Automation failure rate](../metrics/automation-failure-rate.md), including agent errors.
- Share of agent outputs changed by a reviewer (a team measure).[^unsourced]

### How to measure the RevOps team

No source publishes a scorecard for a RevOps team. The measures below are what the sources measure for individual roles or functions.

- **Outcome measures.** GitLab measures its field operations leader on bookings against plan and field efficiency,[^glvp] and its sales operations family on bookings against plan above 1 and win rate above 30%.[^glsops]
- **Internal service levels.** One public company targets a 6-hour deal-desk response and measured 8 hours 16 minutes over 12,278 cases in one quarter, missing it.[^gldd] Its CRM changes ship in a weekly release.[^glsys] Request cycle time (request received to delivered) has no published benchmark.
- **Forecast accuracy.** One RevOps leader wants the middle forecast call within about 3–5% and the range to converge over the quarter.[^workato] See [Forecast accuracy](../metrics/forecast-accuracy.md).
- **Data quality.** 99% of teams in one practitioner survey report technical data issues.[^rcoopstate]
- **GTM engineering.** Measured by meetings booked, hours saved and trial conversion (vendor).[^claygtm]
- **Adoption.** No opened source gives an adoption benchmark for RevOps tools.

**What good looks like**

- RevOps has a written scorecard covering service levels, forecast accuracy, data quality and adoption, reviewed quarterly.[^unsourced]
- At least one RevOps measure is tied to a revenue outcome.[^glvp][^glsops]
- **By company type:** public companies publish targets and misses for ops functions;[^gldd] early-stage teams can track request age and forecast accuracy only.[^unsourced]

**Common issues, root causes and fixes**

- **Issue: RevOps measured on tickets closed.** Rewards volume over impact. Fix: add outcome measures.[^glsops]
- **Issue: speed measured without accuracy.** Fix: pair turnaround with an accuracy measure, as one public company does.[^gldd]

**Metrics teams usually watch**

- [SLA compliance rate](../metrics/sla-compliance-rate.md) and [Forecast accuracy](../metrics/forecast-accuracy.md); the full list is under [Metrics](#metrics).

## What good looks like by segment

| Segment | Practice | What good looks like | Warning sign |
|---|---|---|---|
| [Early stage](../segments/early-stage.md) | First hire | One generalist by about 8 reps, owning CRM, reporting, forecasting or comp.[^saastrops][^santa] | A senior leader hired with nobody to build, or no ops at 15 reps.[^santa][^saastrops] |
| [Enterprise](../segments/enterprise.md) | Specialised families | Separate systems, planning, analytics, deal desk, commissions and enablement teams.[^glfam] | One analyst carrying comp, forecasting and systems.[^unsourced] |
| [Usage-based](../segments/usage-based.md) | Data-heavy RevOps | About 30% of RevOps time on data and reporting; Finance has sight of forecast assumptions.[^iconiq] | Usage data not reaching the RevOps model.[^unsourced] |
| [Sensitive data](../segments/sensitive-data.md) | Audited change | Systems and comp changes recorded for audit.[^glcomm][^anth] | Agent or automation changes without a record.[^glsys] |

## Metrics

- [SLA compliance rate](../metrics/sla-compliance-rate.md): whether RevOps meets its internal service levels.
- [Forecast accuracy](../metrics/forecast-accuracy.md): the best single test of RevOps process and data.
- [Duplicate record rate](../metrics/duplicate-record-rate.md) and [Stage field completeness](../metrics/stage-field-completeness.md): data quality RevOps owns.
- [Metric definition coverage](../metrics/metric-definition-coverage.md): one definition per number.
- [Automation failure rate](../metrics/automation-failure-rate.md): health of what the systems roles build.
- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md): the deal desk's service level.
- [ARR per employee](../metrics/arr-per-employee.md): GTM efficiency the team supports.

## Failure modes

- [RevOps run as a ticket queue](../failure-modes/revops-as-ticket-queue.md): no mandate, so requests crowd out planning.
- [AI workflows without an owner](../failure-modes/agent-workflows-without-an-owner.md): agents run with nobody accountable for wrong output.
- [Automation changes made without testing](../failure-modes/untested-automation-changes.md): systems roles change the CRM without control.
- [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md): nobody owns the data dictionary.
- [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md): no analytics owner for definitions.
- [Comp pays the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md): comp designed without RevOps input.
- [Quota without capacity](../failure-modes/quota-without-capacity.md): no planning owner.

## Auditor questions

- **RTD-Q01** What does RevOps own, what does it support, and where is that written down?
  - Listen for: [RevOps run as a ticket queue](../failure-modes/revops-as-ticket-queue.md)
  - Follow-up: if "whatever comes in", ask RTD-Q05.
- **RTD-Q02** Who owns each of these: GTM planning and quotas, CRM and systems, reporting and metric definitions, comp administration, deal desk, enablement?
  - Listen for: [Quota without capacity](../failure-modes/quota-without-capacity.md), [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md), [Comp pays the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md)
- **RTD-Q03** How many sellers and AEs do you have, and how many people work in RevOps? When did the first RevOps person join?
  - Ask if: [Early stage](../segments/early-stage.md), [Mid-market](../segments/mid-market.md)
  - Listen for: [RevOps run as a ticket queue](../failure-modes/revops-as-ticket-queue.md)
- **RTD-Q04** Who does RevOps report to, and does it control its own tool budget?
  - Listen for: [RevOps run as a ticket queue](../failure-modes/revops-as-ticket-queue.md)
- **RTD-Q05** How do requests reach RevOps, how are they prioritised, and how long does a typical request take?
  - Listen for: [RevOps run as a ticket queue](../failure-modes/revops-as-ticket-queue.md)
- **RTD-Q06** Who can change the CRM, automations or agents, and how is a change tested and recorded?
  - Listen for: [Automation changes made without testing](../failure-modes/untested-automation-changes.md), [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md)
- **RTD-Q07** Which AI agents or automated workflows touch leads, deals or customers? Who owns each one's mistakes, and what did you measure before it went live?
  - Listen for: [AI workflows without an owner](../failure-modes/agent-workflows-without-an-owner.md), [AI SDR deployed without a baseline](../failure-modes/ai-sdr-without-baseline.md)
- **RTD-Q08** How is the RevOps team itself measured? Show me last quarter's numbers.
  - Listen for: [RevOps run as a ticket queue](../failure-modes/revops-as-ticket-queue.md)
  - Follow-up: ask for forecast accuracy and request cycle time.

## Evidence gaps

- **Composition and outcomes:** no opened source links a team's mix of roles to results. Outcome studies compare having RevOps, or its maturity, and are self-rated or commissioned.[^alex][^deloitte][^forrsf]
- **The one large survey** is mostly companies over $1B revenue across 9+ industries, in an edition labelled manufacturing and distribution.[^alex] Software-company prevalence comes from job postings, which show a role exists, not how common it is.[^oai][^anth]
- **Ratios:** the only per-AE ratio is an investor framework with no sample.[^a16zrevops]
- **GTM engineer:** prevalence and pay figures are mostly vendor (Clay, a job-data vendor); one independent practitioner uses a data provider's counts.[^claygtm][^bloom][^poyar]
- **No opened source** on RevOps composition for product-led-first companies, marketplaces, vertical SaaS or data infrastructure; on timing for comp operations, analytics engineering or data science; on how common AI or agent operations roles are; or on a deal-desk ARR threshold.
- **Reporting-line split** beyond 38% to the CRO is not on an opened page.[^rwiz]
- **Salary bands** by RevOps role: no reliable survey was opened.
- **Request cycle time and RevOps scorecards:** no published benchmark.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^glvp]: GitLab Handbook, "VP, Field Operations" job family, 2026-03-12.
[^glfam]: GitLab Handbook, "Sales job families", 2026-03-04.
[^glsops]: GitLab Handbook, "Sales Operations" job family, 2026-10-30.
[^glcomm]: GitLab Handbook, "Sales Commissions" job family, 2026-03-12.
[^gldd]: GitLab Handbook, deal desk and order management KPI results, 2024-08-16.
[^glsys]: GitLab Handbook, "Sales systems change management", 2026-11-04.
[^a16zrevops]: a16z, "How much should I invest in RevOps?", 2025-02-18. Investor framework; no sample given.
[^diorio]: CustomerThink, review of Diorio and Hummel's RevOps book, 2024-08-15. The book itself was not read.
[^rwiz]: Revenue Wizards, "RevOps in 2025", 2025-02-03. Self-selected survey of 180 RevOps professionals.
[^mops]: MarketingOps.com, "The rise of RevOps", 2025-10-08. Survey.
[^iconiq]: ICONIQ, "Building the modern GTM org", 2026. Survey of 150+ B2B software GTM leaders.
[^iconiqgtm25]: ICONIQ, "The state of go-to-market in 2025", 2025. Investor survey.
[^santa]: UserGems podcast, Rosalyn Santa Elena on the first 100 days of RevOps, undated. Practitioner.
[^bainrs]: Bain & Company, "The Rosetta Stone of commercial operations", 2019-11-13.
[^saastr100]: SaaStr, "What your first 100 hires will look like", undated. Practitioner.
[^saastrops]: SaaStr, "When should you make your first sales ops hire?", undated. Practitioner.
[^coopgtme]: RevOps Co-op podcast, GTM engineer and RevOps hiring, 2026-08-06. Practitioner; show notes.
[^coopdd]: RevOps Co-op, "Building a deal desk function in B2B", 2025-05-13. Practitioner.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^oai]: OpenAI careers, GTM operations postings, read 2026-12-11. Postings expire; presence only.
[^ramp]: Ramp careers, postings, read 2026-12-11. Presence only.
[^vercelj]: Vercel careers, postings, read 2026-12-11. Presence only.
[^claygtm]: Clay, "GTM engineering", 2026-04-21. Vendor.
[^clayfn]: Clay, "How we built our GTM engineering function", 2026-04-25. Vendor.
[^poyar]: Kyle Poyar, Growth Unhinged, "Do you need a GTM engineer?", 2025-09-10.
[^bloom]: Bloomberry, "I analyzed 1000 GTM engineering jobs", 2026-11-10. Vendor; model-classified.
[^tunguzv]: Tomasz Tunguz, on Vercel's AI sales agents (Jeanne Grosser), 2025-11-30. Practitioner.
[^grosser]: Lenny's Podcast, Jeanne DeWitt Grosser (Vercel), 2025-11-30. Practitioner.
[^saastrv]: SaaStr, "Top 5 learnings from Vercel's COO", 2026. Practitioner write-up.
[^deloitte]: Deloitte Digital, "Is RevOps the key to B2B sales growth?", 2024-09-12. Survey of 650 US B2B sales executives.
[^forr26]: Forrester, "One year at Forrester, three familiar RevOps challenges", 2026-12-03.
[^forr23]: Forrester, "Revenue operations: nine myths and two realities", 2023-09-15.
[^forrsf]: Forrester for Salesforce, "The Revenue Operations Maturity Index", 2021-07. Vendor-commissioned survey of 927.
[^tunguzorg]: Tomasz Tunguz, "The structure of a typical SaaS startup", 2020-06-21. Practitioner.
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), 2024-06-10. One company, self-reported.
[^vanta]: First Round Review, Stevie Case (Vanta), 2026. Practitioner.
[^rcoopstate]: RevOps Co-op, "The 2025 state of RevOps survey", 2025.
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", undated. Vendor case study.
