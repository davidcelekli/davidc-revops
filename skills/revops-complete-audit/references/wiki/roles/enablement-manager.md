---
type: Role
title: Enablement manager
description: "What a sales enablement manager owns, where the role sits relative to RevOps, when to hire one and how it is measured."
status: stable
tags: [role, enablement]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: glvp, resource: /sources/gitlab-vp-field-operations-job.md }
  - { id: bainrs, resource: /sources/bain-rosetta-stone-2019.md }
  - { id: oai, resource: /sources/openai-gtm-postings-2026.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: deloitte, resource: /sources/deloitte-digital-revops-2024.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: glfam, resource: /sources/gitlab-sales-job-families.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "field enablement sits under the VP of field operations at one public company; at one AI lab enablement roles sit under Go To Market instead" }
---

# Enablement manager

## Summary

An enablement manager (sales enablement, field readiness) gets sellers and customer-facing teams ready: onboarding, training, playbooks, battlecards and certification.[^alex][^glvp]

- **Prevalence:** 67% of large companies have a dedicated sales enablement and training programme manager; RevOps owns training and enablement in 52% (survey, mostly over $1B revenue).[^alex]
- **Table stakes:** enablement and training is one of Bain's five foundational commercial capabilities.[^bainrs]
- **Placement varies:** under the VP of field operations at one public company;[^glvp] under Go To Market rather than RevOps at one AI lab.[^oai] One scaled company ran field readiness and enablement as its largest GTM operations sub-team, about 6 of 35.[^workato]
- Organisations with firmly established RevOps were more than 2x as likely to invest significantly in sales enablement (survey).[^deloitte]
- **Not in the maintainer's six-role hypothesis;** see [the hypothesis check](../connective/revops-team-design.md#the-hypothesis-check).

## Responsibilities

- **Onboarding and ramp** for new sellers; see [Rep ramp time](../metrics/rep-ramp-time.md).[^unsourced]
- **Playbooks, SOPs and battlecards,** kept current; detail on [Enablement, playbooks and SOPs](../connective/enablement-playbooks.md).[^glvp]
- **Competitive readiness:** in the operator's team, enablement tracked battlecard use alongside win rate by competitor.[^operator] See [Competitive win rate](../metrics/competitive-win-rate.md).
- **Launch readiness** for new products and pricing.[^unsourced]
- **The sales handbook** at one public company, under the field operations leader.[^glvp]

## Skills and tools

- Instructional design and coaching, content and learning tools, and enough funnel data to target training where conversion drops.[^unsourced]

## When to hire

- No source gives a threshold. Reasoning: when new sellers join faster than managers can train them, or ramp time lengthens; plan the capacity in [Planning and quotas](../connective/gtm-planning-quotas.md).[^unsourced]

## How the role is measured

- [Rep ramp time](../metrics/rep-ramp-time.md) and [Enablement content usage](../metrics/enablement-content-usage.md).
- [Competitive win rate](../metrics/competitive-win-rate.md) alongside battlecard use, as in the operator's team.[^operator]
- See [Stale playbooks and battlecards](../failure-modes/stale-playbooks-and-battlecards.md).

## Variations by company type

- **Scaled private:** a field readiness team inside GTM operations.[^workato]
- **Public, sales-led:** field enablement under field operations.[^glvp][^glfam]
- **AI labs:** many enablement roles, including technical enablement, under Go To Market.[^oai] Another lab lists enablement leads.[^anth]

[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^glvp]: GitLab Handbook, "VP, Field Operations" job family, 2026-03-12.
[^bainrs]: Bain & Company, "The Rosetta Stone of commercial operations", 2019-11-13.
[^oai]: OpenAI careers, GTM operations postings, read 2026-12-11. Postings expire; presence only.
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), 2024-06-10. One company, self-reported.
[^deloitte]: Deloitte Digital, "Is RevOps the key to B2B sales growth?", 2024-09-12. Survey of 650 US B2B sales executives.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^glfam]: GitLab Handbook, "Sales job families", 2026-03-04.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
