---
type: Case Study
title: "Public case: Salesforce's first year running AI agents in its own support and sales development"
description: "Salesforce's own account of running AI agents on its help site and on dormant leads: what failed, what fixed it, and the results it reported."
status: stable
tags: [case, public, ai-agents, customer-support, sdr-bdr]
x-revops-case-profile: { offering: software-platform, industry: "AI agent software", era: 2025 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: sf1, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: sfsup, resource: /sources/salesforce-agentforce-support-lessons-2025.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/customer-support.md }
  - { rel: illustrates, to: /areas/sdr-bdr.md }
  - { rel: illustrates, to: /connective/systems.md }
  - { rel: illustrates, to: /connective/handoffs.md }
  - { rel: illustrates, to: /failure-modes/ai-sdr-without-baseline.md }
  - { rel: illustrates, to: /failure-modes/no-recycle-path.md }
---

# Public case: Salesforce's first year running AI agents in its own support and sales development

This is a public case. It rests on Salesforce's own accounts of using its own AI agent product, so it is a vendor's self-report. The sources give no denominators for pipeline quality or conversion.[^sf1]

## Situation

Salesforce put AI agents to work on its own help site and on sales development. The support agent launched in October 2024.[^sfsup] A sales development agent worked leads that had gone dormant.[^sf1]

## What was wrong

Salesforce reported several problems in the first year:

- **Bad data, weak answers:** the sales development agent said "I don't know" to about 30% of questions about lead details.[^sf1]
- **Conflicting sources:** when sources disagreed, agents could invent answers.[^sf1]
- **Blunt guardrails:** a block list of competitor names backfired. It stopped the agent answering legitimate questions about integrations with a competitor's product.[^sf1]
- **Too many agents:** the company had built many narrow agents.[^sf1]

## What changed

- **Data clean-up and repeated training** for the sales development agent.[^sf1]
- **Content governance:** rules for content, removal of duplicate and outdated material, and consolidated data.[^sf1] Nearly 740,000 pieces of help content were loaded for the support agent.[^sfsup]
- **Goal-based guidance** replaced the competitor block list.[^sf1]
- **Fewer, broader agents:** the narrow agents were merged into one employee agent and one manager agent, available in the CRM, on the web, by email and in team chat.[^sf1]
- **Reviewing handoffs:** conversations handed to a human were reviewed to find gaps in the knowledge base. About 4% of support conversations went to a human, a rate Salesforce says it does not aim to lower.[^sfsup]

## Results

- The "I don't know" rate on lead details fell from about 30% to under 10%.[^sf1]
- The sales development agent worked more than 43,000 leads and generated $1.7 million of new pipeline from dormant leads.[^sf1]
- The support agent handled more than 1.5 million support requests, most without a human.[^sf1] Salesforce reported it resolving more than 84% of customer questions.[^sfsup]
- Staff were redeployed to professional services, forward-deployed engineering, customer success and sales.[^sf1]
- Salesforce calls data quality the biggest factor in success.[^sfsup]

## Lessons

- Fix the data and the content before judging the agent. The drop in "I don't know" answers came after clean-up, and Salesforce names data quality as the biggest factor.[^sf1][^sfsup]
- Use goals, not keyword block lists, to steer what an agent says.[^sf1]
- Keep a human handoff, and mine the handed-off conversations for missing knowledge.[^sfsup]
- Measure an AI SDR against a baseline and on pipeline quality, not only on volume. These sources give neither.[^sf1] See [AI SDR without a baseline](../failure-modes/ai-sdr-without-baseline.md).
- Dormant leads are a source of pipeline only if there is a path to recycle them. See [No recycle path](../failure-modes/no-recycle-path.md).

## How it transfers

- **What carries over:** Clean the lead data and help content before judging an AI agent, steer it with goals instead of block lists, and review handed-off conversations for missing knowledge.[^sf1][^sfsup]
- **What was specific to this case:** Salesforce ran its own AI agent product at large volume, over 1.5 million support requests and 43,000 leads, and reported the results itself without pipeline-quality denominators.[^sf1]
- **For a smaller or differently priced company:** Measure an AI agent, in a company with a few hundred dormant leads, against a human-worked control group on meetings booked and pipeline created, and audit a sample of its "I don't know" answers for missing fields.

[^sf1]: Salesforce, "From pilot to playbook: what we learned from our first year using Agentforce", 2025.
[^sfsup]: Salesforce, Agentforce customer support lessons learned, 2025.
