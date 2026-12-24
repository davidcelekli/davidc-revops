---
type: Connective Topic
title: "Enablement: playbooks, SOPs and battlecards"
description: "How the go-to-market process is written down and kept current: rules of engagement, standard operating procedures, playbooks, battlecards and training."
status: stable
tags: [connective]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: crayon24, resource: /sources/crayon-ci-2024.md }
  - { id: crayon25, resource: /sources/crayon-state-of-ci-2025.md }
  - { id: crayon26, resource: /sources/crayon-market-intelligence-2026.md }
  - { id: glcomm, resource: /sources/gitlab-commercial-enablement.md }
  - { id: gldd, resource: /sources/gitlab-deal-desk.md }
  - { id: glmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: glkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: glvp, resource: /sources/gitlab-vp-field-operations-job.md }
  - { id: phsales, resource: /sources/posthog-sales-handbook.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: sfagent, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: sfsupport, resource: /sources/salesforce-agentforce-support-lessons-2025.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: consensus, resource: /sources/consensus-se-report-2026.md }
  - { id: challenger, resource: /sources/salesforce-challenger-summary.md }
  - { id: pedowitz, resource: /sources/pedowitz-sla-guide.md }
  - { id: agroup, resource: /sources/alexander-group-revops-2024.md }
  - { id: deloitte, resource: /sources/deloitte-digital-revops-2024.md }
  - { id: bain, resource: /sources/bain-rosetta-stone-2019.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: ebsta25, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: klue, resource: /sources/klue-win-loss-program.md }
  - { id: fwl, resource: /sources/forrester-win-loss-buyer-feedback-2025.md }
  - { id: clozd, resource: /sources/clozd-crm-loss-reasons.md }
  - { id: clozdg, resource: /sources/clozd-win-loss-guide.md }
  - { id: cv, resource: /sources/corporate-visions-win-loss-feedback.md }
  - { id: cvg, resource: /sources/corporate-visions-win-loss-guide.md }
  - { id: vercel, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: gongwr, resource: /sources/gong-win-rate-definition.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
  - { id: databricks, resource: /sources/saastr-databricks-gabrisko-top10-2026.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: rre, resource: /sources/kellblog-ramped-rep-equivalents-2018.md }
x-revops-relations:
  - { rel: part_of, to: /stages/revops-operating-system.md }
  - { rel: owned_by, to: /roles/enablement-manager.md, note: "playbooks and battlecards (operator)" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "rules of engagement, SOPs and written SLAs (operator)" }
  - { rel: governed_by, to: /connective/handoffs.md, note: "SLA mechanics and breach tracking live there; this page covers the written SLA document" }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md, note: "ramp assumptions that onboarding has to meet" }
  - { rel: governed_by, to: /connective/pipeline-management.md, note: "win rate, loss reasons and competitor fields that battlecards are built and measured from" }
  - { rel: runs_on, to: /connective/systems.md, note: "where the content lives and how reps reach it" }
---

# Enablement: playbooks, SOPs and battlecards

## Summary

How the go-to-market process is written down, kept current and taught: rules of engagement, standard
operating procedures (SOPs), written service-level agreements (SLAs), playbooks, battlecards and rep
onboarding.

What good looks like:

- **One home, named owners.** At the operator's company all content sat in one wiki or ticketing tool;
  RevOps owned rules of engagement, SOPs and SLAs, and enablement owned playbooks and
  battlecards.[^operator] In a consultancy survey of large, mostly manufacturing and distribution companies, 52% of RevOps teams owned training and
  enablement, and 67% had a dedicated enablement programme manager.[^agroup]
- **Change control.** One public company under audit controls needs a
  change-management record before any production automation changes.[^glmops] One current version per
  topic matters more now that AI agents read it: Salesforce's agents invented answers when sources
  conflicted, until duplicate and outdated content was removed.[^sfagent]
- **Battlecards from deal evidence.** The operator's team built them from won-deal
  transcripts.[^operator] In one vendor survey, ad hoc updating was the most common pattern (41%).[^crayon24]
- **Competitive win rate: correlation only.** In a vendor survey, 66% of
  teams tracking competitive-intelligence measures reported a rising competitive win rate, against 24%
  of teams that didn't.[^crayon26]
- **Onboarding and ramp.** Average account executive (AE) ramp was 6.2 months in a 2026
  survey of 158 companies.[^bridgeae]

Top failure modes: [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md),
[Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md),
[Win rate without a definition](../failure-modes/undefined-win-rate.md),
[SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md) and
[Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md).

Usually owned by the [enablement manager](../roles/enablement-manager.md) and the
[RevOps leader](../roles/revops-leader.md), who keep the written rules, SOPs, SLAs and playbooks together.[^operator] Part of
[The RevOps operating system](../stages/revops-operating-system.md).

## Scope

What gets written down, where it lives, who owns it and how it stays current; battlecards (one-page
guides to winning against a named competitor) and how they are built and measured; onboarding new reps.

SLA targets, timers and breach alerts are on [Handoffs](handoffs.md). Ramp and capacity are on
[Go-to-market planning, quotas and compensation](gtm-planning-quotas.md). Win rate and loss-reason
definitions are on [Pipeline management](pipeline-management.md),
[Opportunity win rate](../metrics/opportunity-win-rate.md) and
[Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md).

## Operator view

From the maintainer's interviews:[^operator]

- **What was written down:** rules of engagement, lanes, SOPs, SLAs, commitments and expectations
  between teams, competitor battlecards, playbooks by client type, use case, industry and objection,
  step-by-step guides for specific situations, troubleshooting guides, and short screen-recorded
  videos.[^operator]
- **Where and who:** all of it sat in one wiki or ticketing tool, maintained mainly by RevOps and
  enablement. RevOps owned SOPs, rules of engagement and SLAs; enablement owned playbooks and
  battlecards.[^operator]
- **Battlecards:** enablement and RevOps built and maintained them from transcripts of past **won**
  deals, kept them in the same wiki, and enablement measured how often they were used and the win
  rate against each competitor.[^operator]
- **SLAs:** breaches were tracked in CRM and BI dashboards, with team-chat and email alerts to
  managers. That mechanism is described on [Handoffs](handoffs.md).[^operator]

## How it works

### What gets written down

Each kind of content answers a different question a rep or manager asks:

- **Rules of engagement and lanes:** who owns which account, lead or deal, including edge cases. One
  product-led company sends an account to sales on automated product and billing thresholds, with a
  realistic path to $20,000 or more a year as the test.[^phsales]
- **SOPs:** how a recurring task is done. One public handbook says deal desk requests go through a
  support case on the opportunity, not direct messages, and aims to answer within 6 business hours.[^gldd]
- **SLAs as documents:** the written promise between two teams. A consultancy template sets targets
  such as accepting or rejecting a marketing-qualified lead within 24 hours, with a reason.[^pedowitz]
  Timers and breach tracking are on [Handoffs](handoffs.md).
- **Playbooks:** how to run a type of deal, by client type, use case, industry and objection.[^operator]
  One company's qualification playbook asks whether the buyer needs a custom data-processing,
  health-data or master agreement, and whether a security review is needed.[^phsales]
- **Situation guides:** what to do at a specific point, such as one company's renewal call at day 270
  of an annual contract, with what it covers.[^glcomm]
- **Short screen-recorded videos.**[^operator]

Playbooks are more than scripts. In CEB research summarised by a CRM vendor, sellers who teach, tailor
and take control were about 40% of top performers, and about half in complex sales.[^challenger] This
page reads that as favouring playbooks that give reps an insight to tailor over fixed scripts.[^unsourced]

**A second reader: AI agents.** Written content now feeds agents that answer reps and buyers:

- At Salesforce (company account), agents invented answers when knowledge sources conflicted; the fix
  was governance rules, deleting duplicate and outdated content, and consolidating sources. Cleanup and
  iterative training cut the lead agent's "I don't know" rate from 30% to under 10%. A rule-based
  competitor block list backfired, blocking questions about a legitimate integration, and was replaced
  with goal-based guidance.[^sfagent]
- Salesforce's support team reviews conversations handed to a human to find knowledge gaps.[^sfsupport]
- In an investor survey of 150+ go-to-market leaders, frontline reps build prospecting agents and
  post-call summarisers, and RevOps then scales the prototypes.[^iconiqorg]
- In a vendor survey of 423 presales staff, about 37% of demos went to unqualified or under-qualified
  leads, and each demo took 6–10+ hours to prepare.[^consensus]

**What good looks like**

- Rules of engagement cover the edge cases, such as the written threshold at which a self-serve account goes to sales.[^phsales]
- Every SLA in use is written down with its target and, as in one consultancy template, a reason required on rejection; it matches [Handoffs](handoffs.md).[^pedowitz]
- Playbooks exist by client type, use case, industry and objection, not only by product.[^operator]
- Requests follow one written route, not direct messages.[^gldd]
- Content any AI agent reads has one current version per topic.[^sfagent]
- **By company type:** product-led companies write down when a self-serve account becomes a sales lead;[^phsales] one developer-tools company puts data-processing and security-review questions into qualification;[^phsales] companies running agents on their own content treat knowledge governance as enablement work.[^sfagent]

**Common issues, root causes and fixes**

- **Requests go through direct messages:** the SOP exists but isn't enforced. Fix: one request channel, as in the case-on-the-opportunity rule.[^gldd]
- **Conflicting copies of the same rule:** nobody retired the old version. Fix: governance rules, delete duplicates and consolidate sources, as Salesforce did for its agents.[^sfagent]
- **Lists of banned topics that block legitimate answers:** rules written as keywords. Fix: goal-based guidance.[^sfagent]

**Metrics teams usually watch**

- [Enablement content usage](../metrics/enablement-content-usage.md): whether reps open the content that exists.
- [SLA compliance rate](../metrics/sla-compliance-rate.md): whether the written SLAs are met.

What never reaches a customer is stated once in the [Customer communication rule](../templates/customer-communication-rule.md).

### Where it lives, who owns it and how it stays current

In a CRM vendor's survey, reps
spent more than half their time on non-selling work, teams used eight tools on average, only 34% used
one all-in-one platform and 42% of reps felt overwhelmed by too many tools.[^sfsos] Salesforce
consolidated many narrow agents into one employee agent and one manager agent, embedded in team chat,
the CRM, the web and email.[^sfagent]

**Who owns it.** The operator's split is in the Operator view. Published evidence:

- In a consultancy survey of 130+ large companies (mostly manufacturing and distribution), 52% of RevOps
  teams owned training and enablement, and 67% had a dedicated enablement programme manager.[^agroup]
- At GitLab, the VP of Field Operations owns sales tools, Field Enablement and the Sales Handbook.[^glvp]
- Workato's leader described a field readiness and enablement team of 6 inside a go-to-market operations
  group of about 35 (self-reported).[^workato]
- Bain lists enablement and training among five table-stakes commercial capabilities.[^bain] In a
  Deloitte survey of 650 US B2B sales executives, firmly established RevOps organisations were more
  than twice as likely to invest significantly in sales enablement (consultancy, correlation).[^deloitte]

**Keeping it current.** One public
company under audit controls needs a change-management record before any production automation
changes.[^glmops] The same company requires every KPI definition to name its source and formula and sit
in the owning team's handbook section, so other pages link rather than copy.[^glkpi] Adding an
"affected content" line to each change record, and versioning rules of engagement and SLAs with an
effective date, is this page's recommendation.[^unsourced]

**What good looks like**

- One home for all content, maintained by RevOps and enablement, as at the operator's company.[^operator]
- Each KPI or field definition sits in its owning team's section and other pages link to it, as GitLab requires.[^glkpi]
- Changes to production automations go through a change record first.[^glmops]
- A sales executive sponsors the competitive programme; only 48% have one in a vendor survey, and those report 76% higher effectiveness (correlation).[^crayon25]
- **By company type:** large companies usually have a dedicated enablement role (67% in one survey);[^agroup] at Workato enablement was a team of 6 inside go-to-market operations;[^workato] public companies under audit controls already keep change records that can carry the content step.[^glmops]

**Common issues, root causes and fixes**

- **Content spread across too many tools** (see the survey figures above).[^sfsos] Fix: one home for all content, as the operator's team used.[^operator]
- **Battlecards and pages updated ad hoc:** no owner or schedule; ad hoc was the most common battlecard pattern (41%) in one vendor survey.[^crayon24] Fix: a named owner, review date and triggers. See [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md).
- **Playbook field definitions differ from the CRM.** Fix: one home per definition, as GitLab requires for KPIs.[^glkpi] See [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md).
- **Content updated months after the process changed:** see [Untested automation changes](../failure-modes/untested-automation-changes.md) for the change record.[^glmops]

**Metrics teams usually watch**

- [Enablement content usage](../metrics/enablement-content-usage.md), by page and team.
- Share of pages with an owner and an in-date review: pages in date ÷ live pages.[^unsourced]

### Building and refreshing battlecards

Competition is common: in a 2025 vendor survey of 400+ competitive-intelligence staff, 68% of deals
were competitive.[^crayon25] Other figures from these surveys are on
[Competitive win rate](../metrics/competitive-win-rate.md) and
[Enablement content usage](../metrics/enablement-content-usage.md).

What to build them from:

- **Won-deal transcripts:** what worked against each competitor, as the operator's team did.[^operator]
- **Buyer feedback after won and lost deals:** interviews of 15–30 minutes, short surveys right after
  close, and call transcript analysis, with a third party for objectivity.[^fwl] Match the method to
  deal value: human interviews on strategic deals, AI-led interviews or surveys on the rest, and call
  analysis where the evidence is already recorded.[^klue][^clozdg]
- **Agents over recorded conversations:** Vercel runs agents over call recordings, team chat and email
  to find why deals were lost, such as never reaching the economic buyer (self-reported).[^vercel]
- **Not seller-recorded loss data alone.** One vendor found the CRM competitor wrong in nearly 7 of 10
  lost deals;[^clozd] another found 24% of deals recorded as lost to a competitor were, to the buyer, a
  decision not to buy.[^cv] Both are vendor figures without a published method.

No source read describes building battlecards from lost-deal evidence; the win-loss sources gather it
but don't mention battlecards. Adding it alongside won-deal transcripts is this page's inference.[^unsourced]

**What good looks like**

- Each battlecard is built from transcripts of real deals.[^operator]
- Refresh runs on a schedule, not only ad hoc;[^unsourced] ad hoc was the most common pattern in one vendor survey.[^crayon24]
- The competitor field is filled on competitive deals and checked against buyer feedback, tracking a "truth rate".[^cvg][^clozd]
- Competitive updates reach sellers often; daily in the best-rated programmes of one vendor survey (correlation).[^crayon25]
- **By company type:** enterprise and complex-deal teams with few large deals can afford buyer interviews;[^klue][^fwl] high-volume teams lean on AI-led interviews, surveys and call analysis, knowing surveys get 3–5% response against 15–30% for interviews, and findings saturate at about 25–30 interviews per segment (vendor figures).[^klue][^clozdg]

**Common issues, root causes and fixes**

- **Wrong competitor list:** the CRM competitor field is blank or wrong.[^clozd] Fix: require it on competitive deals and track how often it matches what buyers say.[^cvg]
- **No-decision losses recorded as competitive losses:** the rep picked a competitor to close the record.[^cv] Fix: a separate no-decision outcome, as on [Pipeline management](pipeline-management.md).[^kderail]
- **Battlecards refreshed only ad hoc.** See [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md).[^crayon24]

**Metrics teams usually watch**

- [Competitive win rate](../metrics/competitive-win-rate.md), by competitor.
- [Loss reason quality](../metrics/loss-reason-quality.md), since battlecards depend on it.

### Measuring use and competitive win rate

- **Use:** how often reps open the content. The operator's enablement team measured it for
  battlecards.[^operator] Tying use to the opportunity, so it can be read against outcomes, is this
  page's recommendation.[^unsourced] Definitions are on
  [Enablement content usage](../metrics/enablement-content-usage.md).
- **Competitive win rate:** the win rate on closed deals where a named competitor was recorded, by
  competitor, with the same definition as [Opportunity win rate](../metrics/opportunity-win-rate.md).
  Details and benchmarks are on [Competitive win rate](../metrics/competitive-win-rate.md).

The link between them is correlation: 66% of teams tracking competitive-intelligence measures reported a
rising competitive win rate, against 24% of teams that didn't, in a vendor survey.[^crayon26]

**What good looks like**

- Competitive win rate is reported by competitor, with a stated definition (narrow or broad, see [Pipeline management](pipeline-management.md)) and the number of deals behind each rate.[^gongwr][^kderail]
- Small samples are flagged; one tool's win-loss report needs at least 100 closed deals.[^gongwr]
- Each competitor's rate is shown next to the overall new-business win rate,[^unsourced] which was 19% in one vendor dataset of 655,000 opportunities.[^ebsta25]
- Use and win rate are read together as a prompt for questions, not proof that a battlecard works.[^crayon26]
- **By company type:** the fewer deals a team closes per competitor, the harder it is to reach the 100 closed deals one tool needs for a report.[^gongwr]

**Common issues, root causes and fixes**

- **Win rate credited to the battlecard:** a rising rate is read as proof. Fix: report it as correlation.[^crayon26]
- **Rates built on wrong competitor data:** the field is unreliable.[^clozd] Fix: check a sample against buyer feedback first.[^cvg]
- **No definition:** each report computes the rate differently. See [Win rate without a definition](../failure-modes/undefined-win-rate.md).[^gongwr][^kderail]

**Metrics teams usually watch**

- [Competitive win rate](../metrics/competitive-win-rate.md).
- [Enablement content usage](../metrics/enablement-content-usage.md).
- [Opportunity win rate](../metrics/opportunity-win-rate.md), as the baseline.

### Onboarding new reps with this content

Two published examples of certification:

- Databricks tests AE candidates on a live product demo for a chosen account and a CEO-level industry
  pitch, and certifies reps on both through the year.[^databricks]
- Evolv's annual report (a filing) lists sales certifications, with a new deal desk policy and contract
  attestations, among fixes for a control weakness, so that all financially significant terms reach
  finance before signing.[^evolv]

Average AE ramp was 6.2 months in a 2026 survey, the longest it has recorded.[^bridgeae] More ramp
figures are on [Rep ramp time](../metrics/rep-ramp-time.md); how ramp feeds capacity is on
[Go-to-market planning, quotas and compensation](gtm-planning-quotas.md).

**What good looks like**

- Reps are certified on what matters most to the company, such as the demo and pitch at Databricks[^databricks] or the deal terms finance must see at Evolv.[^evolv]
- Ramp is judged early on leading indicators; one practitioner's month-2 example is 10–20 first meetings with about half moving to a second.[^kazanjy]
- Ramp is counted in ramped rep equivalents, so partly ramped reps aren't counted as full capacity; in one worked example 25 reps were 17.5 equivalents.[^rre]
- **By company type:** SDR ramp is about half AE ramp in the same consultancy's surveys;[^bridgesdr][^bridgeae] enterprise ramp is longer (see the segment table).

**Common issues, root causes and fixes**

- **Ramp assumed, not measured:** the plan uses a guess. Fix: measure ramp from the team's own hires, in ramped rep equivalents.[^rre] See [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md).
- **Ramp judged only on closed deals.** Fix: judge it early on leading indicators, such as first meetings and how many move to a second.[^kazanjy]
- **Sellers agree terms finance never sees:** no certification on the deal rules. Fix: certification and attestation, as in the filing above.[^evolv]

**Metrics teams usually watch**

- [Rep ramp time](../metrics/rep-ramp-time.md), by hiring cohort.
- [Enablement content usage](../metrics/enablement-content-usage.md) by new reps in their first months.

## What good looks like by segment

Only segments where a source or the operator shows a real difference are listed; the rest follow the
practice above.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Enterprise](../segments/enterprise.md) | few large deals; seller ramp 6–12 months in one CRO's account[^vanta] | buyer interviews on strategic deals feed loss and competitor evidence[^klue][^fwl] | battlecards built on seller loss reasons, which differ from buyers' 50–70% of the time (vendor)[^cv] |
| [SMB](../segments/smb.md) and [transactional](../segments/transactional.md) | high deal volume | win-loss evidence from AI-led interviews, surveys and call analysis[^klue][^clozdg] | relying on surveys alone, which get 3–5% response against 15–30% for interviews (vendor)[^clozdg] |
| [Product-led](../segments/plg.md) and [hybrid motion](../segments/hybrid-motion.md) | sales follows product usage[^phsales] | written product and billing thresholds for when an account goes to sales[^phsales] | every new signup treated as a lead[^verna] |
| [Seat subscription](../segments/seat-subscription.md) | renewals follow the contract timeline[^glcomm] | situation guides for each point, such as a day-270 renewal call[^glcomm] | — |
| [Sensitive data](../segments/sensitive-data.md) | deals may need custom data-processing or health-data agreements and a security review[^phsales] | qualification asks about them early, as at one developer-tools company[^phsales] | — |

## Metrics

- [Enablement content usage](../metrics/enablement-content-usage.md): whether reps use the content that exists, per deal.
- [Competitive win rate](../metrics/competitive-win-rate.md): how often deals against a named competitor are won.
- [Opportunity win rate](../metrics/opportunity-win-rate.md): the baseline and definition competitive win rate builds on.
- [Loss reason quality](../metrics/loss-reason-quality.md): battlecards and competitive win rates are only as good as loss data.
- [Rep ramp time](../metrics/rep-ramp-time.md): the outcome onboarding is meant to shorten.
- [SLA compliance rate](../metrics/sla-compliance-rate.md): whether the SLAs written here are met.

## Failure modes

- [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md): content with no owner or review date drifts from how things work now.
- [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md): battlecards built on wrong loss and competitor data.
- [Win rate without a definition](../failure-modes/undefined-win-rate.md): competitive win rates that can't be compared.
- [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md): written SLAs that nobody measures.
- [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md): playbooks and the CRM disagree about what fields mean.
- [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md): onboarding time not reflected in capacity.

## Auditor questions

- **ENB-Q01** What is written down about how you sell: rules of engagement, SOPs, SLAs, playbooks?
  Show me the one a new rep reads first.
  - Listen for: [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md)
  - Follow-up: if "it's mostly in people's heads", ask ENB-Q02 about ownership.
- **ENB-Q02** Where does it live, who owns each kind of content, and when was each last reviewed?
  - Listen for: [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md)
- **ENB-Q03** When a system, price or process changes, how does the related content get updated, and
  how do reps hear about it?
  - Listen for: [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md), [Untested automation changes](../failure-modes/untested-automation-changes.md)
- **ENB-Q04** Which SLAs between teams are written down, and where is the written version that a breach
  is measured against?
  - Listen for: [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md)
- **ENB-Q05** How are battlecards built? Do they use won deals, lost deals, buyer feedback, or all
  three? When was the last one refreshed?
  - Listen for: [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md), [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md)
- **ENB-Q06** How is the competitor recorded on a deal, and how often is it right? What is your win
  rate against each of your top competitors, and how many deals is each rate based on?
  - Listen for: [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md), [Win rate without a definition](../failure-modes/undefined-win-rate.md)
- **ENB-Q07** How do you know whether reps use the playbooks and battlecards, and on which deals?
  - Listen for: [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md)
- **ENB-Q08** Walk me through a new rep's first month. Which content do they learn, how is it checked,
  and how long does ramp take, by cohort?
  - Listen for: [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md), [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md)
- **ENB-Q09** What are the written rules for when a self-serve account goes to a seller, and who
  decides disputes?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md), [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md)
- **ENB-Q10** What are the written lanes for partner-sourced and co-sold deals?
  - Ask if: [Partner and channel](../segments/partner-channel.md)
  - Listen for: [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md)

## Evidence gaps

- **Review cadence and versioning:** no source read says how often enablement content should be
  reviewed or how rules should be versioned. Change records (GitLab) are the nearest evidence; the
  "affected content" step and versioning are recommendations.
- **Ownership:** survey evidence (Alexander Group, a mostly manufacturing and distribution sample) and
  two company accounts (GitLab, Workato). No software-specific survey of who owns enablement was read.
- **Battlecards:** survey figures come from one competitive-intelligence vendor (Crayon, 2024, 2025 and
  2026). No named-company battlecard programme with figures, and no source on how to build a
  battlecard. Using lost-deal evidence is inference.
- **Battlecard effect on win rate:** only vendor correlations; no controlled study was read.
- **Content usage:** no benchmark or source on how to measure use, or what level is healthy.
- **Training effect:** no journal study of sales training or reinforcement was found; one forgetting-curve
  replication was read but had a single subject. No source links onboarding content to shorter ramp.
- **Playbook design:** the Challenger finding is a secondary vendor summary of 2011 research.
- **AI-driven enablement:** Salesforce's account is one company's; an analyst prediction on AI
  enablement and stage speed was blocked and is not cited.
- **Segments:** no source showed how enablement differs for early-stage, mid-market, usage-based,
  partner-led, marketplace, data, API, physical-product or services companies, or for complex deals
  beyond the Challenger summary.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^crayon24]: Crayon, "State of competitive intelligence", 2024.
[^crayon25]: Crayon, "2025 State of CI report", 2025 (400+ responses, December 2024 to February 2025; vendor).
[^crayon26]: Crayon, "State of market intelligence", 2026.
[^glcomm]: GitLab Handbook, "Commercial sales enablement" (customer journey), modified 2026-10-30.
[^gldd]: GitLab Handbook, "Deal desk" (support hours and request channel), modified 2026-10-12.
[^glmops]: GitLab Handbook, "Marketing operations" (automation change management), modified 2026-11-04.
[^glkpi]: GitLab Handbook, "Company KPIs", 2026-09-24.
[^glvp]: GitLab Handbook, "VP, Field Operations" job family, 2026-03-12.
[^phsales]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^verna]: Verna, "B2B product-led sales guide", 2023-04-14.
[^sfsos]: Salesforce, "State of Sales", 7th edition, 2026.
[^sfagent]: Salesforce, "From pilot to playbook: what we learned from our first year using Agentforce", 2025-09-18 (company account).
[^sfsupport]: Salesforce, "Agentforce customer support lessons learned", 2025-04-22 (company account).
[^iconiqorg]: ICONIQ, "Building the modern GTM org", 2026 (150+ B2B software GTM leaders).
[^consensus]: Consensus, "2026 sales engineering compensation and workload report", 2026-04-29 (423 presales professionals; vendor).
[^challenger]: Bennett, "The Challenger sales model", Salesforce blog, 2017-03-22, summarising CEB research.
[^pedowitz]: Pedowitz Group, "What SLAs should exist between sales and marketing", undated.
[^agroup]: Alexander Group, "Revenue operations: manufacturing and distribution research findings report", 2024 (130+ companies; consultancy).
[^deloitte]: Deloitte Digital, "Is RevOps the key to B2B sales growth?", 2024-09-12 (650 US B2B sales executives; consultancy).
[^bain]: Bain, "The Rosetta Stone of commercial operations", 2019-11-13.
[^workato]: RevOps FM, episode 36, Workato GTM operations leader, 2024-06-10 (self-reported).
[^ebsta25]: Ebsta and Pavilion, "GTM Benchmarks 2025" (655K opportunities, 387 companies; vendor).
[^klue]: McQueen, "What is win-loss analysis, and how do you build a program?", Klue, 2026-07-20.
[^fwl]: Forrester, "Your secret weapon for your win/loss program", 2025-12-05.
[^clozd]: Clozd, "5 lies your CRM is telling you about your buyers", 2023-04-21.
[^clozdg]: Kaestner, "Win-loss analysis guide", Clozd, updated 2026-08.
[^cv]: Corporate Visions, "Using customer feedback to find and fix seller blind spots", 2026-03-16.
[^cvg]: Rius, "How to conduct win-loss analysis", Corporate Visions, updated 2026-07-30.
[^vercel]: Lenny's Podcast, Jeanne DeWitt Grosser (COO, Vercel), 2025-11-30 (self-reported).
[^gongwr]: Gong, win rate definition and win/loss analytics help, undated.
[^kderail]: Kellogg, "Win rates, close rates and milestone vs. cohort analysis", Kellblog, 2017-11-09.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^vanta]: First Round, Stevie Case (CRO, Vanta), 2026-02-19 (practitioner).
[^kazanjy]: Lenny's Podcast, Pete Kazanjy, "Founder-led sales", 2022-12-15 (practitioner).
[^databricks]: SaaStr, "Top 10 learnings from Databricks CRO Ron Gabrisko", 2026-11-28 (secondary write-up).
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, 2026-03 (filing).
[^rre]: Kellogg, "The use of ramped rep equivalents in sales analytics and modelling", Kellblog, 2018-07-17.
