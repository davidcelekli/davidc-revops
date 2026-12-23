---
type: Failure Mode
title: "AI workflows without an owner"
description: "AI agents and AI-assisted workflows touch leads, deals or customers, but nobody is named as owner of their mistakes, there is no human-review rule and no change control."
status: stable
tags: [revops-team, ai, automation]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: forr26, resource: /sources/forrester-revops-challenges-2026.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: iconiq, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: saastrv, resource: /sources/saastr-vercel-coo.md }
  - { id: oai, resource: /sources/openai-gtm-postings-2026.md }
  - { id: tunguzv, resource: /sources/tunguz-vercel-lead-agent-2025.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: glsys, resource: /sources/gitlab-sales-systems.md }
  - { id: coopgtme, resource: /sources/revopscoop-podcast-gtm-engineer-2026.md }
  - { id: crt, resource: /sources/bccrt-moffatt-v-air-canada-2024.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/revops-team-design.md }
  - { rel: occurs_in, to: /connective/systems.md }
  - { rel: signalled_by, to: /metrics/automation-failure-rate.md }
  - { rel: fix_verified_by, to: /metrics/automation-failure-rate.md }
---

# AI workflows without an owner

## What happens

Reps, marketers or a GTM engineer build agents for research, enrichment, routing, drafting or replies. They go live without a named owner, a rule for when a person reviews the output, or the change control used for CRM automations. When an agent is wrong, nobody is accountable, and the time saved is quietly spent checking its work elsewhere.[^forr26][^unsourced]

Frontline reps now prototype agents and RevOps is expected to scale them,[^iconiq] so the number of agents grows faster than ownership rules.[^unsourced]

An agent's wrong answer can become the company's liability. In 2024 a Canadian tribunal held Air
Canada liable for its website chatbot's wrong bereavement-fare answer: the bot said a reduced rate
could be claimed within 90 days of the ticket being issued, while the policy page it linked to said
the policy did not apply after travel.[^crt] The tribunal rejected Air Canada's argument that it could not
be liable for the chatbot, found it had not taken reasonable care that the chatbot was accurate, and
ordered it to pay $812.02 ([case](../cases/public-air-canada-chatbot-liability.md)).[^crt] The
decision does not say how Air Canada owned or reviewed the chatbot.[^crt]

## Signal

- No agent has a named owner for wrong output.[^forr26]
- Agents were switched on without a shadow period or a human baseline; see [AI SDR deployed without a baseline](ai-sdr-without-baseline.md).[^saastrv]
- [Automation failure rate](../metrics/automation-failure-rate.md) doesn't include agent errors.[^unsourced]
- An agent's answers differ from the written policy or price page they should match, as Air Canada's chatbot did from the bereavement page it linked to.[^crt]

## How to check

- Ask RTD-Q07 on [RevOps team design](../connective/revops-team-design.md) and SYS-Q04 on [Systems](../connective/systems.md).
- List each agent with its owner, review rule, baseline and last change record.

## Fix

- **Name an owner for each AI workflow,** accountable for wrong output.[^forr26]
- **Write when a person reviews:** one AI lab's agent-workflow role defines when a person reviews an agent's action.[^oai]
- **Run in shadow mode against a baseline:** Vercel ran its lead agent for six weeks in shadow mode, tracked it on the same KPIs as the SDRs, and kept one person reviewing its drafts.[^saastrv][^tunguzv]
- **Change control:** one AI lab builds a change pipeline with fully agentic, human-in-the-loop and AI-assisted lanes for a system under audit.[^anth] Smaller teams can apply the CRM change path on [Systems](../connective/systems.md).[^glsys]
- **Owner:** the [GTM engineer](../roles/gtm-engineer.md) or systems owner builds; the [RevOps leader](../roles/revops-leader.md) sets the rules.
- **Common snag:** verification work offsets the time saved; measure both.[^forr26]

## How to verify the fix

- Every agent has an owner, a review rule and a change record.[^forr26][^oai]
- Agent outcomes match or beat the human baseline on the same KPIs.[^tunguzv]
- [Automation failure rate](../metrics/automation-failure-rate.md) includes agent errors and stays flat after releases.[^unsourced]

## What good looks like

- An inventory of agents with owners.[^forr26]
- A written human-review rule per agent.[^oai]
- Shadow mode and a baseline before full launch.[^saastrv]
- Agent changes tested and recorded like CRM changes.[^anth][^glsys]
- **By company type:** AI labs staff agent operations as roles;[^oai][^anth] smaller companies give it to the GTM engineer or systems owner.[^coopgtme]

## Varies by segment

- **Audited or sensitive-data companies:** change records for agents are audit evidence.[^anth]
- **High-volume inbound:** agents replace the most human work, so baselines matter most.[^tunguzv]

[^forr26]: Forrester, "One year at Forrester, three familiar RevOps challenges", 2026-12-03.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^iconiq]: ICONIQ, "Building the modern GTM org", 2026. Survey of 150+ B2B software GTM leaders.
[^saastrv]: SaaStr, "Top 5 learnings from Vercel's COO", 2026. Practitioner write-up.
[^oai]: OpenAI careers, GTM operations postings, read 2026-12-11. Postings expire; presence only.
[^tunguzv]: Tomasz Tunguz, on Vercel's AI sales agents (Jeanne Grosser), 2025-11-30. Practitioner.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^glsys]: GitLab Handbook, "Sales systems change management", 2026-11-04.
[^coopgtme]: RevOps Co-op podcast, GTM engineer and RevOps hiring, 2026-08-06. Practitioner; show notes.
[^crt]: British Columbia Civil Resolution Tribunal, "Moffatt v. Air Canada, 2024 BCCRT 149", 2024-02-14.
