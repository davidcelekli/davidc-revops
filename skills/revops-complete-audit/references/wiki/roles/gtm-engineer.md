---
type: Role
title: GTM engineer
description: "What a GTM engineer builds, where the role sits, when it pays to hire one and how it is measured. Emerging role; evidence mostly vendor."
status: stable
tags: [role, systems, ai]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: claygtm, resource: /sources/clay-gtm-engineering-2026.md }
  - { id: poyar, resource: /sources/growth-unhinged-gtm-engineer-2025.md }
  - { id: bloom, resource: /sources/bloomberry-gtm-engineering-jobs.md }
  - { id: tunguzv, resource: /sources/tunguz-vercel-lead-agent-2025.md }
  - { id: coopgtme, resource: /sources/revopscoop-podcast-gtm-engineer-2026.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: oai, resource: /sources/openai-gtm-postings-2026.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: clayfn, resource: /sources/clay-gtm-engineering-function-2026.md }
  - { id: saastrv, resource: /sources/saastr-vercel-coo.md }
  - { id: contrary, resource: /sources/contrary-clay-2025.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "inside RevOps is most common per one vendor; others sit in Growth, or under a co-founder and head of ops" }
  - { rel: applies_to, to: /segments/inside-sales.md }
  - { rel: applies_to, to: /segments/transactional.md }
---

# GTM engineer

## Summary

A GTM engineer builds revenue workflows in code and AI: enrichment, scoring, routing, outbound and agents. Clay says it coined the term in 2023 and sells the main tool, so most evidence about the role is vendor material.[^claygtm]

- **Growing but small:** under 10 job posts a month in 2024, 45 a month by mid-2025, still about 1 per 14 RevOps posts.[^poyar]
- **Fit:** lower-ACV, sales-led or sales-assisted programmatic plays, not product-led growth. Many companies start with an agency because the return is unproven.[^poyar]
- **Overlap:** 9 of the top 10 responsibilities overlap with RevOps postings; RevOps postings lead with CRM ownership and forecast accuracy, GTM engineer postings with outbound (vendor analysis).[^bloom]
- **What one can do:** at Vercel, one GTM engineer spending about 25–30% of their time built the inbound lead agent; inbound went from 10 SDRs to 1 who reviews its work.[^tunguzv]
- **Verdict on the maintainer's hypothesis:** emerging. Best treated as an evolution of the systems or admin seat,[^coopgtme] not a must-have for every company. See [the hypothesis check](../connective/revops-team-design.md#the-hypothesis-check).

## Responsibilities

- **Data foundation, then models, then activation:** enrichment and clean records; propensity and ICP scores; then outbound and routing (vendor framing).[^claygtm]
- **Enrichment and scoring:** one vendor case says an AI lab tripled enrichment coverage, classified industry with a model and cut opportunity upserts from 3–4 hours to about 10 minutes (vendor case study).[^clayanth]
- **Agents:** building and maintaining lead, research and drafting agents with a human reviewer.[^tunguzv][^grosser] Ownership rules: [AI workflows without an owner](../failure-modes/agent-workflows-without-an-owner.md).
- **Agent operations** at AI labs: one lab hires for GTM operations and agentic workflows, from lead routing to consumption, defining when a person reviews an agent's action;[^oai] another hires an AgentOps engineer for a change pipeline with agentic, human-in-the-loop and AI-assisted lanes.[^anth]
- **Change control:** one vendor's GTM engineering team works in two-week sprints with ticket intake, twice-monthly releases with notes and version-controlled workflows (vendor).[^clayfn] See [Systems](../connective/systems.md).
- Related areas: [SDR and BDR](../areas/sdr-bdr.md) and [Lead lifecycle](../connective/lead-lifecycle.md).

## Skills and tools

- SQL and Python each appear in 38% of postings; HubSpot 52%, Outreach 49%, Salesforce 45%; average 4.11 years' experience asked (vendor analysis of 1,000 postings).[^bloom]
- A technical base with business curiosity, in one practitioner's words.[^coopgtme]
- The AI-lab agent-ops role asks for 8 or more years in sales or revenue operations.[^oai]

## When to hire

- **If only one RevOps hire is possible,** one practitioner would choose a GTM engineer with a technical base and business curiosity.[^coopgtme] Others would start with a cross-functional analyst.[^coopgtme]
- **Start with an agency** while the return is unproven; about 45% of people with the title may work at agencies or as consultants (a figure from a LinkedIn post, not the author's data).[^poyar]
- **Motion test:** sales-led, lower-ACV, high-volume outbound or inbound qualification. Not first in a product-led company.[^poyar]
- **Pay:** median advertised salary $127,500 among postings with ranges (vendor).[^bloom]

## How the role is measured

- Meetings booked, hours saved and trial conversion (vendor).[^claygtm]
- For an agent replacing human work: the same KPIs as the humans it replaces. Vercel's agent was tracked on SDR KPIs, held lead-to-opportunity conversion flat and ran six weeks in shadow mode first.[^tunguzv][^grosser][^saastrv]
- [Automation failure rate](../metrics/automation-failure-rate.md) for what it builds.

## Variations by company type

- **Placement:** inside RevOps is most common (Intercom, Canva, Notion, Anthropic); inside Growth at Ramp, Verkada and Rippling; advice to start in ops and then federate (vendor).[^claygtm]
- **Hybrid self-serve and sales-led:** one vendor's GTM engineering reports to a co-founder and head of ops, with Finance holding forecasting and planning (vendor).[^clayfn]
- **AI-native applications:** Vercel built its lead agent this way.[^tunguzv] Clay itself merged SDR, AE and SE roles into a GTM engineer function.[^contrary]
- **AI labs:** agent operations and GTM systems engineering roles, not the outbound GTM engineer of the vendor definition.[^oai][^anth]
- **Product-led and enterprise field sales:** weaker fit, per one practitioner.[^poyar]

[^claygtm]: Clay, "GTM engineering", 2026-04-21. Vendor.
[^poyar]: Kyle Poyar, Growth Unhinged, "Do you need a GTM engineer?", 2025-09-10.
[^bloom]: Bloomberry, "I analyzed 1000 GTM engineering jobs", 2026-11-10. Vendor; model-classified.
[^tunguzv]: Tomasz Tunguz, on Vercel's AI sales agents (Jeanne Grosser), 2025-11-30. Practitioner.
[^coopgtme]: RevOps Co-op podcast, GTM engineer and RevOps hiring, 2026-08-06. Practitioner; show notes.
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", undated. Vendor case study.
[^grosser]: Lenny's Podcast, Jeanne DeWitt Grosser (Vercel), 2025-11-30. Practitioner.
[^oai]: OpenAI careers, GTM operations postings, read 2026-12-11. Postings expire; presence only.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^clayfn]: Clay, "How we built our GTM engineering function", 2026-04-25. Vendor.
[^saastrv]: SaaStr, "Top 5 learnings from Vercel's COO", 2026. Practitioner write-up.
[^contrary]: Contrary Research, "Clay business breakdown", 2025-07-10.
