---
type: Segment
title: "Sensitive data"
description: "Data sensitivity axis: the product stores or processes personal, financial, health or other regulated data, so privacy agreements and security reviews are standard steps in a sale."
status: stable
tags: [segment, data-sensitivity]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: cio, resource: /sources/a16z-enterprise-ai-cio-2025.md }
  - { id: stanford, resource: /sources/stanford-codex-ai-vendor-contracts-2025.md }
  - { id: aicaiq, resource: /sources/csa-ai-caiq.md }
  - { id: caiq, resource: /sources/csa-caiq.md }
  - { id: gitassure, resource: /sources/gitlab-customer-assurance.md }
  - { id: ironclad, resource: /sources/ironclad-contracting-benchmark-2025.md }
  - { id: veeva, resource: /sources/veeva-10k-fy26.md }
  - { id: harvey, resource: /sources/harvey-550m-2026.md }
  - { id: vanta, resource: /sources/csa-vanta-security-questionnaires-2025.md }
  - { id: gdpr28, resource: /sources/gdpr-art-28.md }
  - { id: hsrules, resource: /sources/hubspot-pipeline-rules.md }
  - { id: hygiene, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: clozd, resource: /sources/clozd-crm-loss-reasons.md }
---

# Sensitive data

## Definition

Working definition: the product stores or processes data the buyer must protect by law or contract, such as personal, financial or health data. Buyers then require privacy agreements (for example a data-processing agreement), security questionnaires or reviews, and sometimes certifications, before they sign. It is one of two values on the data-sensitivity axis, with [Low data sensitivity](low-data-sensitivity.md).[^unsourced]

## How practice differs

- **Qualification:** ask early whether a custom data-processing, health-data or master agreement and a security review are needed.[^posthog] One operator required data-sensitivity and privacy-agreement answers before a deal left its value-case stage.[^operator]
- **Stages:** the buyer's security people take part in the technical win.[^gitwin] Security and legal review appear as planned steps in the close plan, not surprises.[^operator]
- **Hygiene and forecasting:** in one operator's practice, close dates allowed for review time and commit required the review to have started.[^operator]
- **Questionnaires take real effort:** standard questionnaires such as SIG and CAIQ run to hundreds of questions, and one vendor article puts each at 5–15 hours, with no source given.[^vanta] It cites a second-hand figure that only 34% of third-party risk staff believe the answers.[^vanta]
- **Standard questionnaires:** buyers often send a standard questionnaire.[^caiq] The Cloud Security Alliance's CAIQ version 4 has 261 questions, and a 124-question Lite version exists.[^caiq] An AI version (AI-CAIQ 1.1.0) was released in October 2025.[^aicaiq]
- **Self-service security material:** GitLab publishes security documents such as its SOC 2 Type 2 report and a penetration-test summary in a trust centre, and directs sellers to that material before they ask the security team.[^gitassure]
- **How AI labs and AI-native apps fit:** AI vendors face extra review.[^cio] Enterprise buyers now evaluate AI like other software, with security and cost weighted more heavily, in a 2025 survey of 100 CIOs.[^cio] AI vendor contracts differ from SaaS norms on data rights and liability: 92% claim data-use rights beyond service delivery against 63% in the wider market, 88% cap liability against 81%, and only 33% indemnify IP claims, in one legal review.[^stanford]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company or cohort | What they do | Number | Source |
|---|---|---|---|
| GitLab | Trust centre with SOC 2 Type 2 report and pen-test summary; sellers self-serve first | No figure disclosed | [^gitassure] |
| AI vendor contracts (cohort) | Contract terms against SaaS norms | Data-use rights beyond service 92% against 63%; liability caps 88% against 81% (2025) | [^stanford] |
| Harvey (legal AI) | Sells to law firms and in-house legal teams | 80% of Am Law 100 firms (Sep 2026, company figure) | [^harvey] |
| Veeva (life sciences) | Software for a regulated industry, with a large services line | Services and other 16% of fiscal 2026 revenue | [^veeva] |

## What good looks like

- **Privacy paper is ready:** a data-processing agreement template covers what GDPR requires of processors: subject, duration, purpose, data types, sub-processor approval, deletion at the end and audits.[^gdpr28]
- **Qualification and stages:** privacy-agreement and security questions are answered at qualification.[^posthog][^operator] Review status is a required field before late stages, which CRM stage rules can enforce.[^hsrules]
- **Forecasting:** close dates allow for review time, and commit needs the reviews to have started (operator practice).[^operator] Close-date pushes are counted, so late reviews show up.[^hygiene]
- **Loss reasons are checked:** security and compliance losses are confirmed with the buyer, since CRM loss reasons matched the buyer's own reason only 15% of the time in one vendor study.[^clozd]
- **Security self-service:** standard security documents sit in a trust centre that sellers point to before raising a review, as at GitLab.[^gitassure] A pre-filled standard questionnaire (CAIQ, or AI-CAIQ for AI products) is kept current.[^caiq][^aicaiq]
- **Benchmarks to check against:** contract execution averaged 42 days in one vendor benchmark of unstated scope; the figure could not be re-checked on the public page.[^ironclad] AI deals plan for negotiation over data-use rights and IP indemnity, which most AI vendor contracts handle differently from SaaS.[^stanford]
- **By company type:** compared with [low data sensitivity](low-data-sensitivity.md), security review and privacy paper are planned steps in the close.[^gitwin][^posthog] AI labs and AI-native apps face data-rights and AI-specific questionnaires on top of the usual review; vertical vendors in regulated industries (legal, life sciences) sell into buyers whose own rules drive the review.[^stanford][^aicaiq][^harvey][^veeva]

### Evidence gaps

- No source measures how much security review lengthens sales cycles or lowers win rates.

[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^cio]: Andreessen Horowitz, "How 100 enterprise CIOs are building and buying gen AI in 2025", 2025-06-10.
[^stanford]: Stanford CodeX, "Navigating AI vendor contracts and the future of law", 2025-03-21.
[^aicaiq]: Cloud Security Alliance, "AI Consensus Assessments Initiative Questionnaire (AI-CAIQ)", 2025-10-16.
[^caiq]: Cloud Security Alliance, "What is CAIQ?", 2021-09-01.
[^gitassure]: GitLab Handbook, "Customer assurance activities", modified 2026-11-04.
[^ironclad]: Ironclad, "2025 Contracting benchmark report" (landing page), vendor, 2025.
[^veeva]: Veeva Systems, 10-K for the year to 31 January 2026, filed 2026-03-20.
[^harvey]: Harvey, "Harvey raises $550M at a $15.5B valuation", company announcement, 2026-09-09.
[^vanta]: Cloud Security Alliance blog, "Why security questionnaires are a familiar but ineffective norm for assessing risk", vendor, 2025-04-02.
[^gdpr28]: Regulation (EU) 2016/679 (GDPR), Article 28, "Processor", 2016.
[^hsrules]: HubSpot, "Set up pipeline rules and conditional stage properties", product documentation, 2026-09-09.
[^hygiene]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^clozd]: Clozd, "5 lies your CRM is telling you about your buyers", vendor, 2023-04-21.
