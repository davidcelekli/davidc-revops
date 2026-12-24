---
type: Template
title: "Customer communication rule"
description: "A rule and checklist for what never reaches a customer: internal discount authority and margins, other customers' data and prices, and unreleased roadmap promises, across people, documents and AI tools."
status: draft
tags: [template, enablement, sales, deal-desk, compliance]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
sources:
  - { id: safe, resource: /sources/gitlab-safe-framework.md }
  - { id: gitcode, resource: /sources/gitlab-code-of-conduct-2026.md }
  - { id: ifrs15eu, resource: /sources/eu-ifrs15-regulation-2016-1905.md }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: moffatt, resource: /sources/bccrt-moffatt-v-air-canada-2024.md }
  - { id: gdpr28, resource: /sources/gdpr-art-28.md }
x-revops-relations:
  - { rel: implements, to: /failure-modes/side-terms-outside-deal-desk.md }
  - { rel: implements, to: /failure-modes/custom-deal-without-feasibility-check.md }
  - { rel: implements, to: /failure-modes/agent-workflows-without-an-owner.md }
  - { rel: owned_by, to: /roles/enablement-manager.md, note: "enablement publishes it; legal and the deal desk own the content" }
---

# Customer communication rule

## Purpose

One rule, stated once and taught to everyone who talks to customers: nothing internal reaches a customer. "Internal" here means three things:

1. **How price is decided:** discount bands, approval thresholds, floor prices and margins.
2. **Other customers:** their names, data, contract amounts and prices.
3. **The unreleased roadmap:** features, dates and commitments not yet released.

Why each one matters, from the sources read for this page:

- **Other customers' information.** One public company's code of conduct says staff are entrusted with customers' confidential information, including customer lists, and must keep to confidentiality agreements; its disclosure framework classes customer information such as logos and spend, and a large customer's contract amount, as confidential.[^gitcode][^safe] Under the EU GDPR, where the seller processes a customer's personal data it may act only on that customer's documented instructions under a written processing contract.[^gdpr28]
- **Roadmap promises.** Under IFRS 15 the promises in a contract can include ones implied by an entity's specific statements, if they create a valid expectation at the time of contracting.[^ifrs15eu] One company requires approval from several stakeholders, including executives, before any deal depends on a future product or feature.[^gitdd]
- **Statements by tools.** A Canadian tribunal held an airline responsible for what its website chatbot told a customer and rejected the argument that the chatbot was a separate entity.[^moffatt] See [Air Canada chatbot ruling](../cases/public-air-canada-chatbot-liability.md).
- **How price is decided.** No outside source was found for keeping discount authority from customers; this part is a rule the company chooses. The pack's reasoning: a buyer who knows the bands can negotiate to the top of them.

## Template

### 1. The rule (one line, published in the playbook)

> We never share with a customer: how our prices and discounts are approved, anything about another customer, or any feature or date that is not yet released, unless the owner below has approved it in writing.

### 2. Categories, examples and owners

| Category | Never shared | May share | Owner who can approve an exception |
|---|---|---|---|
| Price decisions | discount bands, approver names and limits, floor prices, margins, "my manager can go to ___%" | the price offered, and that approval is needed | deal desk |
| Other customers | names without written permission, logos, contract amounts, prices, usage, incidents | approved references and published case studies (see [Reference programme policy](reference-programme-policy.md)) | customer marketing and legal |
| Roadmap | unreleased features, dates, "it's coming next quarter" | the public roadmap with its own disclaimer | product leader and legal, as a contract term if at all |
| Internal process | forecast category, quota pressure, quarter-end timing | none | sales leader |

### 3. Where it is enforced

| Channel | Control |
|---|---|
| Proposals, order forms, emails | deal desk checks for roadmap language and other customers' names before approval |
| Shared screens and demo environments | demo data only; no live customer records |
| AI assistants, chatbots and drafted replies | the rule is in the system instructions; outputs that quote prices, roadmap or other customers go to a human; someone owns the tool, see [Agent workflows without an owner](../failure-modes/agent-workflows-without-an-owner.md) |
| Support and success calls | the same rule in the support playbook |
| Breach | reported to legal, corrected in writing to the customer, and logged |

## How to adapt

- **Small company:** the founder approves every exception; the one-line rule is still worth writing down for the first hires.
- **Public company:** add material non-public information, such as a large customer win or loss, which one company classes as sensitive.[^safe]
- **Regulated or sensitive-data customers:** add the data categories in your processing agreements to the "other customers" row.
- **Partner and reseller channels:** decide whether partners may see price bands, and bind them to the same rule if they can.

## Pitfalls

- A rule nobody trains, so it shows up only after a leak.
- Roadmap promised in email to close the quarter, which the deal desk never sees; see [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).
- Case-study names used in a pitch before permission is signed.
- An AI assistant trained on the CRM that answers a prospect with another customer's price.

[^safe]: GitLab Handbook, SAFE framework ("Sensitive", "Financial").
[^gitcode]: GitLab Code of Business Conduct and Ethics, 2026 ("Confidentiality", "Fair Dealing").
[^ifrs15eu]: Commission Regulation (EU) 2016/1905 adopting IFRS 15, paragraph 24.
[^gitdd]: GitLab Handbook, Deal Desk.
[^moffatt]: BC Civil Resolution Tribunal, Moffatt v. Air Canada, 2024 BCCRT 149, para 27.
[^gdpr28]: GDPR Article 28.
