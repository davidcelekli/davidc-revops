---
type: Failure Mode
title: "AI SDR deployed without a baseline"
description: "An AI agent answers, qualifies or contacts leads without a measured human baseline, a shadow period or a named reviewer, so nobody can tell whether it helps or harms."
status: stable
tags: [sdr, automation, ai]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: vercel, resource: /sources/saastr-vercel-coo.md }
  - { id: tunguz, resource: /sources/tunguz-vercel-lead-agent-2025.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: sfagent, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: piper, resource: /sources/salesforce-piper-2026.md }
  - { id: eleven, resource: /sources/techcrunch-11x-2025.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: validity, resource: /sources/validity-crm-data-2025.md }
  - { id: bridge, resource: /sources/bridge-group-sdr-2025.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/sdr-bdr.md }
  - { rel: signalled_by, to: /metrics/sdr-meeting-conversion-rate.md }
  - { rel: fix_verified_by, to: /metrics/lead-stage-conversion-rate.md }
  - { rel: causes, to: /failure-modes/slow-untiered-lead-response.md, note: "leads the agent can't handle fall through with no human fallback" }
---

# AI SDR deployed without a baseline

## What happens

A team buys or builds an AI agent to answer inbound, qualify leads or send outbound, and turns it on for all traffic without first measuring human conversion. Nobody can then tell whether the agent converts better or worse, and wrong answers go unseen: one vendor found its own agent answered "I don't know" to 30% of lead questions before data cleanup.[^sfagent] Practitioners report AI SDRs haven't lived up to the early hype.[^gu] Adoption is still early: AI SDRs were 1% of respondents in one 2025 survey.[^bridge]

## Signal

- No pre-launch conversion figure on a written cohort definition.
- Agent results reported on a different definition from human ones, such as a "conversion" with no denominator.[^piper]
- No named reviewer of agent conversations, and no tracked fallback ("I don't know") rate.[^sfagent]

## How to check

Ask SDR-Q10. Request the human baseline, the agent's conversion on the same cohort definition, the share of conversations the agent couldn't answer, and who reviews them.

## Fix

Measure the human baseline first. Run the agent in shadow mode alongside people before it acts alone, as Vercel did for six weeks, and hold lead-to-opportunity conversion at the human level before moving people to other work.[^vercel][^tunguz] Track the agent on the same SDR KPIs as the people it replaces.[^grosser] Clean and consolidate the knowledge it uses: conflicting sources made one vendor's agents invent answers, and cleanup cut its "I don't know" rate from 30% to under 10%.[^sfagent] Name a reviewer; at Vercel one former SDR reviews the agent's drafts.[^grosser] When buying, check references and contract terms: one AI SDR start-up was reported to count trial-like contracts as recurring revenue.[^eleven]

Owner: the SDR leader, with RevOps or a GTM engineer. Common snag: CRM data isn't ready; 45% said theirs wasn't ready for AI in one vendor survey.[^validity]

## How to verify the fix

The agent's lead-to-opportunity conversion is reported weekly on the human baseline's definition and stays at or above it, and its fallback rate falls.[^tunguz][^sfagent]

## What good looks like

- A human baseline on a written cohort definition exists before launch, and the agent is tracked on the same KPIs.[^grosser]
- The agent ran in shadow mode before acting alone.[^vercel]
- One named person reviews agent output.[^tunguz][^grosser]
- The fallback rate is tracked and falls.[^sfagent]
- **By company type:** inbound triage is the most common first use;[^vercel][^piper] large databases use agents to re-engage dormant leads (Salesforce reports $1.7M of new pipeline, self-reported).[^sfagent]

## Varies by segment

Risk is highest where inbound volume is high and each lead is valuable, because errors scale quickly; enterprise and complex-deal teams should keep a human on the first conversation with named accounts.[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^vercel]: SaaStr, "Top 5 learnings from Vercel's COO", 2026 (self-reported).
[^tunguz]: Tunguz, "Vercel's AI sales agents", 2025-11-30 (self-reported).
[^grosser]: Lenny's Podcast, Jeanne DeWitt Grosser (Vercel COO), 2025-11-30 (self-reported).
[^sfagent]: Salesforce, "From pilot to playbook", first year using Agentforce, 2025-09-18 (vendor using its own product).
[^piper]: Salesforce, "Agentic presales with Qualified's Piper", 2026-07-29 (vendor).
[^eleven]: TechCrunch, report on 11x customer claims, 2025-03-24 (anonymous sources; disputed).
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
[^validity]: Validity, "State of CRM Data Management in 2025", 2025-07-10 (vendor survey).
[^bridge]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06 (survey of 351 companies).
