---
type: Role
title: Deal desk
description: "Who staffs a deal desk (deal desk analysts and order management), when it splits out of RevOps, where it reports and how it is measured."
status: stable
tags: [role, deal-desk]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: glfam, resource: /sources/gitlab-sales-job-families.md }
  - { id: coopdd, resource: /sources/revopscoop-deal-desk-2025.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: oai, resource: /sources/openai-gtm-postings-2026.md }
  - { id: vercelj, resource: /sources/vercel-postings-2026.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: gldd, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/sales-operations.md, note: "historically via sales ops; at one public company under the senior director of sales operations" }
  - { rel: reports_to, to: /roles/revops-leader.md, note: "also seen under the CFO or CRO; one AI lab keeps deal strategy roles in Finance" }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
---

# Deal desk

## Summary

Deal desk staff (deal desk analysts and specialists, with order management at larger companies) review non-standard deals, route approvals and check that what is booked matches what was signed. The practice is on [Deal desk](../areas/deal-desk.md); this page is about the people.[^glfam][^coopdd]

- **It starts as a fraction of a RevOps person's time** and becomes its own function as volume or workload grows.[^coopdd]
- **Triggers:** slow legal responses, stalled redlines, hard-to-reach approvers, complex bundling, unautomated approvals.[^coopdd]
- **Dedicated desks** exist at GitLab (deal desk and order management specialists under a deal desk manager), Anthropic (an international team of three mirroring an Americas desk), OpenAI and Vercel.[^glfam][^anth][^oai][^vercelj] One scaled company ran a deal desk of 3 inside about 35 GTM operations staff.[^workato]
- **Measured on** time from contract submission to finance approval;[^coopdd] one public company targets 6 hours and measures approval accuracy too.[^gldd]
- **No ARR threshold** for a dedicated desk appears in any source.

## Responsibilities

- **Review non-standard deals** against a written standard: discounts beyond a band, custom terms, product, payment and billing combinations.[^operator] See [Deal desk](../areas/deal-desk.md) and the [Discount approval matrix template](../templates/discount-approval-matrix.md).
- **Structure complex deals:** one AI lab's desk handles multi-year, consumption, commit and ramp structures.[^anth]
- **Order management:** check bookings against signed contracts before they reach billing; at one public company specialists in both report to a deal desk manager.[^glfam] See [Booked deal differs from contract](../failure-modes/booked-deal-differs-from-contract.md).
- **Intake:** one channel or queue for requests; the [Deal desk intake form template](../templates/deal-desk-intake-form.md).

## Skills and tools

- Pricing, contract and revenue-recognition literacy; CPQ and CRM.[^unsourced]
- Cross-training in CRM admin or analytics, so peaks don't fall on one person.[^coopdd]

## When to hire

- Keep it inside a RevOps role until the triggers above bite.[^coopdd]
- In the operator's team the desk was a chat channel staffed by sales managers and RevOps, usually answering the same business day; no dedicated desk.[^operator]
- Headcount depends on automation, deal and pricing complexity and volume. Don't size for one person at quarter-end peaks.[^coopdd]
- Deal support, quoting and pricing is supported by 55% of RevOps teams in large companies.[^alex]

## How the role is measured

- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md): one public company targets 6 hours and averaged 8 hours 16 minutes over 12,278 cases in one quarter, missing it.[^gldd]
- Approval accuracy: 95% of opportunities submitted to finance approved without rejection, at the same company.[^gldd]
- Speed and accuracy together, as in the operator's team.[^operator]
- [Non-standard deal share](../metrics/non-standard-deal-share.md) as a sign of whether the standard fits.

## Variations by company type

- **Early stage:** founder or first RevOps hire; the triggers have not yet appeared.[^coopdd]
- **Mid-market:** a channel with a policy, reviewed by sales managers and RevOps, as in the operator's team.[^operator]
- **Enterprise and public:** a dedicated team with order management and a service level.[^glfam][^gldd]
- **Usage-based and AI labs:** commit, ramp and consumption structures; regional desks; deal strategy partly in Finance.[^anth][^oai]

[^glfam]: GitLab Handbook, "Sales job families", 2026-03-04.
[^coopdd]: RevOps Co-op, "Building a deal desk function in B2B", 2025-05-13. Practitioner.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^oai]: OpenAI careers, GTM operations postings, read 2026-12-11. Postings expire; presence only.
[^vercelj]: Vercel careers, postings, read 2026-12-11. Presence only.
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), 2024-06-10. One company, self-reported.
[^gldd]: GitLab Handbook, deal desk and order management KPI results, 2024-08-16.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
