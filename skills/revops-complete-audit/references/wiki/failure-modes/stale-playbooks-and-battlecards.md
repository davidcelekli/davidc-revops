---
type: Failure Mode
title: "Stale playbooks and battlecards"
description: "Rules of engagement, SOPs, playbooks and battlecards were never written, or have no owner, review date or refresh trigger, so they drift from current processes, prices and competitors, and reps stop using them."
status: stable
tags: [enablement, sales]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: crayon24, resource: /sources/crayon-ci-2024.md }
  - { id: crayon25, resource: /sources/crayon-state-of-ci-2025.md }
  - { id: crayon26, resource: /sources/crayon-market-intelligence-2026.md }
  - { id: glmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: glkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: klue, resource: /sources/klue-win-loss-program.md }
  - { id: fwl, resource: /sources/forrester-win-loss-buyer-feedback-2025.md }
  - { id: vercel, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: clozd, resource: /sources/clozd-crm-loss-reasons.md }
  - { id: sfagent, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: sfsupport, resource: /sources/salesforce-agentforce-support-lessons-2025.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: agroup, resource: /sources/alexander-group-revops-2024.md }
  - { id: fca, resource: /sources/fca-rbs-natwest-mortgage-final-notice-2014.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/enablement-playbooks.md }
  - { rel: signalled_by, to: /metrics/enablement-content-usage.md }
  - { rel: fix_verified_by, to: /metrics/enablement-content-usage.md }
  - { rel: fix_verified_by, to: /metrics/competitive-win-rate.md, note: "a trend to watch, not proof the fix worked" }
---

# Stale playbooks and battlecards

## What happens

Some rules are never written at all: rules of engagement, lanes and SOPs live in people's heads, and
disputes are settled case by case.[^operator][^unsourced] Other content is written once, as a project,
and nobody owns it afterwards. Prices, systems and competitors change and the
pages don't. Reps stop trusting the library and ask a colleague, and new hires learn the old
process.[^unsourced] At RBS and NatWest, a June 2011 internal review noted that the mortgage sales
process had no clear owner, and no action followed; that month compliance found parts of the
advisers' sales guide needed updating and twice suggested a full review, which never happened.[^fca]
Ownership was settled only in October 2012, and internal audit later recorded that the lack of an
accountable executive had led to the process not being updated regularly
([case](../cases/public-rbs-natwest-unowned-sales-guide.md)).[^fca] That was consumer mortgage
advice and a process guide, not a battlecard.[^fca] In one competitive-intelligence vendor's survey, ad hoc was the most common way
battlecards were updated (41%),[^crayon24] and in a later edition about a third of teams spent
significant time updating them.[^crayon25] When AI agents read the content, staleness shows faster: at
Salesforce, conflicting sources led agents to invent answers until duplicate and outdated content was
removed.[^sfagent]

## Signal

- Battlecards updated only ad hoc, the most common pattern (41%) in one vendor survey.[^crayon24]
- Production automations changed without a change record, which one public company forbids.[^glmops]
- Conflicting or duplicate copies of the same content, the problem Salesforce found behind its agents' invented answers.[^sfagent]
- Questions reps or customers can't get answered from the content, visible in conversations handed to a human.[^sfsupport]
- Battlecards checked against a CRM competitor field that is itself often wrong.[^clozd]
- Process changes that reach sellers without training: RBS and NatWest changed their mortgage sales
  process from 31 January 2012 and did not train advisers on it until late December 2012.[^fca]

## How to check

Ask ENB-Q01, ENB-Q02, ENB-Q03, ENB-Q05 and ENB-Q07. Pull the content list with owners and review dates.
Compare the battlecard list with the competitors on deals in the last two quarters, after checking a
sample of the competitor field, which one vendor found wrong in nearly 7 of 10 lost deals.[^clozd] Pick
three recent system or pricing changes and check whether the related pages changed.

## Fix

- Give every kind of content an owner: enablement for playbooks and battlecards; RevOps for SOPs, rules of engagement and SLAs.[^operator] Give each page a review date and report overdue pages to owners.[^unsourced] At RBS and NatWest, compliance recommended a new adviser guide with a clear owner responsible for maintaining and updating it and annual testing of advisers on it; it was introduced in late December 2012.[^fca]
- Keep one home per rule or definition and link to it, as GitLab requires for KPI definitions;[^glkpi] delete duplicates and outdated copies.[^sfagent]
- Route system and pricing changes through a change record, as one public company must;[^glmops] adding an "affected content" line to that record is this page's recommendation.[^unsourced]
- Refresh battlecards from current deal evidence, not memory: the operator's team used won-deal transcripts;[^operator] win-loss programmes gather buyer feedback after won and lost deals;[^fwl][^klue] Vercel runs agents over calls and email to find why deals were lost (self-reported).[^vercel] Using lost-deal evidence in battlecards is inference; see [Enablement](../connective/enablement-playbooks.md).

## How to verify the fix

Re-run the checks above. Content use per opportunity rises and spreads across more pages; see
[Enablement content usage](../metrics/enablement-content-usage.md). Competitive win rate is watched
over several quarters as a trend; the evidence linking competitive programmes to it is a vendor
correlation, not proof.[^crayon26]

## What good looks like

- Changes to production automations go through a change record first.[^glmops]
- Each KPI or field definition has one home and other pages link to it, as GitLab requires.[^glkpi]
- Battlecards are built from transcripts of real deals.[^operator]
- **By company type:** public companies under audit controls already keep change records that can carry the content step;[^glmops] large companies usually have a dedicated enablement role to own the library (67% in one consultancy survey);[^agroup] companies running agents on their content need one current version per topic.[^sfagent]

## Varies by segment

Worst where things change fast. Companies feeding content to AI agents feel it first.[^sfagent] At
usage-priced companies, stale pricing guidance lands on sellers who already struggle: 40% find revenue
hard to forecast and 39% find usage hard to predict, in one vendor survey.[^sfsos]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^crayon24]: Crayon, "State of competitive intelligence", 2024.
[^crayon25]: Crayon, "2025 State of CI report", 2025 (400+ responses; vendor).
[^crayon26]: Crayon, "State of market intelligence", 2026.
[^glmops]: GitLab Handbook, "Marketing operations" (automation change management), modified 2026-11-04.
[^glkpi]: GitLab Handbook, "Company KPIs", 2026-09-24.
[^klue]: McQueen, "What is win-loss analysis, and how do you build a program?", Klue, 2026-07-20.
[^fwl]: Forrester, "Your secret weapon for your win/loss program", 2025-12-05.
[^vercel]: Lenny's Podcast, Jeanne DeWitt Grosser (COO, Vercel), 2025-11-30 (self-reported).
[^clozd]: Clozd, "5 lies your CRM is telling you about your buyers", 2023-04-21.
[^sfagent]: Salesforce, "From pilot to playbook: what we learned from our first year using Agentforce", 2025-09-18 (company account).
[^sfsupport]: Salesforce, "Agentforce customer support lessons learned", 2025-04-22 (company account).
[^sfsos]: Salesforce, "State of Sales", 7th edition, 2026.
[^fca]: Financial Conduct Authority, "Final Notice: The Royal Bank of Scotland plc and National Westminster Bank Plc", 2014-08-27.
[^agroup]: Alexander Group, "Revenue operations: manufacturing and distribution research findings report", 2024 (130+ companies; consultancy).
