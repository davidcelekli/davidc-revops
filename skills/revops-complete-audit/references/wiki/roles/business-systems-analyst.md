---
type: Role
title: Business systems analyst
description: "What a business systems analyst on a GTM systems team does, how it differs from a RevOps analyst, and when to hire one."
status: stable
tags: [role, systems]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: glfam, resource: /sources/gitlab-sales-job-families.md }
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: coopgtme, resource: /sources/revopscoop-podcast-gtm-engineer-2026.md }
  - { id: ramp, resource: /sources/ramp-postings-2026.md }
  - { id: glsys, resource: /sources/gitlab-sales-systems.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: santa, resource: /sources/usergems-santa-elena-revops.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "usually via a GTM or business systems manager; at some companies systems sit in Engineering" }
---

# Business systems analyst

## Summary

A business systems analyst (BSA) turns what the revenue team needs into requirements and designs for the GTM systems, then checks that what was built does the job. It sits on the systems team, between the business and the admins and engineers.[^anth]

- **Evidence is thin.** In the opened sources the role appears by name only in one AI lab's GTM systems team, alongside software engineers and integration engineers.[^anth]
- **"Business analyst" in the maintainer's hypothesis** maps here or to the [RevOps analyst](revops-analyst.md). No opened source shows a generic business analyst as a separate RevOps role, so the hypothesis check recommends merging it into systems or analytics.[^anth][^glfam][^alex]
- **Related roles:** a practitioner describes the GTM engineer as the admin plus business requirements and strategy, which overlaps with the BSA's work.[^coopgtme]
- **Elsewhere,** quote-to-cash business systems engineering sits in Engineering at one fintech.[^ramp]

## Responsibilities

- **Requirements:** take a request through the RevOps intake, write who asked, why and what it should do, and get a business owner to sign off.[^glsys] The intake form is the [RevOps intake template](../templates/revops-intake-and-prioritisation.md).
- **Process design across systems:** how data passes from CRM to quoting, signature, billing and delivery; see [Systems](../connective/systems.md) and [Handoffs](../connective/handoffs.md).[^unsourced]
- **Testing and acceptance:** test as each user type in a sandbox before release.[^glsys]
- **Documentation:** the data dictionary and process maps; see the [GTM data dictionary template](../templates/gtm-data-dictionary.md).[^unsourced]

## Skills and tools

- Requirements writing, process mapping and enough SQL to check data after a change.[^unsourced]
- Working knowledge of the CRM, quoting and billing tools, and of the data model.[^anth]

## When to hire

- No source gives a trigger. Reasoning: when the systems team has admins or engineers who build, and requests arrive faster than anyone can specify them; until then the admin or a [GTM engineer](gtm-engineer.md) does the analysis.[^unsourced]
- Technology investment is the top RevOps sizing factor in large companies (79%).[^alex]

## How the role is measured

- Share of changes that pass acceptance first time, and request cycle time; no published benchmark.[^unsourced]
- [Automation failure rate](../metrics/automation-failure-rate.md) after releases the BSA specified.[^unsourced]

## Variations by company type

- **AI labs:** named on the GTM systems team of one lab.[^anth]
- **Public, sales-led:** one company's business systems families are administrator, engineer and architect, with no separate analyst family.[^glfam]
- **Fintech:** quote-to-cash systems engineering in Engineering.[^ramp]
- **Early and growth stage:** no opened source; the work sits with the admin or generalist.[^santa]

[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^glfam]: GitLab Handbook, "Sales job families", 2026-03-04.
[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^coopgtme]: RevOps Co-op podcast, GTM engineer and RevOps hiring, 2026-08-06. Practitioner; show notes.
[^ramp]: Ramp careers, postings, read 2026-12-11. Presence only.
[^glsys]: GitLab Handbook, "Sales systems change management", 2026-11-04.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^santa]: UserGems podcast, Rosalyn Santa Elena on the first 100 days of RevOps, undated. Practitioner.
