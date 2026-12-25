---
type: Template
title: "Reference programme policy"
description: "A fill-in policy for customer references: who is eligible, who approves each request, how often one customer can be asked, what is offered in return and how public endorsements are disclosed."
status: draft
tags: [template, marketing, customer-success, sales, references]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
sources:
  - { id: gitgcp, resource: /sources/gitlab-growth-community-programs.md }
  - { id: gitsales, resource: /sources/gitlab-customer-advocacy-sales-support-2024.md }
  - { id: gitnom, resource: /sources/gitlab-reference-external-nomination-2024.md }
  - { id: ftc255, resource: /sources/ftc-endorsement-guides-16-cfr-255.md }
  - { id: ftcfaq, resource: /sources/ftc-endorsement-faq.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "customer marketing or advocacy runs it; the account owner approves each request" }
---

# Reference programme policy

## Purpose

A reference policy sets who may be asked, who says yes, and how often, so a few happy customers aren't used up by every late-stage deal. It also covers the public side (logos, quotes, case studies), where consumer-protection law applies.

What one public company does:

- One team manages every approved reference (names, logos, case studies, quotes, ROI figures) and approves each request.[^gitgcp]
- Permission is secured in writing, ideally in the order form or licence agreement, or by email.[^gitgcp]
- Before a customer speaks, the team checks the advocate's wider plans and that they haven't been over-activated, to protect the customer's experience.[^gitgcp]
- In 2024, before it rewrote these pages, it allowed a reference call only for opportunities at stage 3 or later, after the account owner approved,[^gitsales] and asked the account owner or CSM to confirm customer sentiment before contacting a self-nominated reference.[^gitnom]

No published figure was found for how often one reference can be asked, so the cap below is left for the company to set.

## Template

All values below are defaults to adapt, not benchmarks.

### 1. Eligibility

| Criterion | Default |
|---|---|
| Live customer for at least ___ months | 6 |
| Health score band | green, or as the [health score spec](customer-health-score-spec.md) defines it |
| No open escalation, dispute or overdue invoice | required |
| Not within ___ days of renewal, unless the renewal is signed | 90 |
| Written permission on file, for each use (call, logo, quote, case study) | required[^gitgcp] |
| Account owner and CSM confirm sentiment before each contact | required[^gitnom] |

### 2. Requests

| Rule | Default |
|---|---|
| Earliest opportunity stage for a reference call | stage ___ (one company used 3)[^gitsales] |
| Who approves each request | the account owner[^gitsales] |
| Maximum asks per reference | ___ per quarter (no published figure found) |
| Lead time for a speaker or press quote | 60 and 30 days at one company[^gitgcp] |
| Every request and use logged | on the account record |

### 3. What is offered in return, and disclosure

| Item | Rule |
|---|---|
| Discount or credit in exchange for being a reference | allowed only if written into the contract; one consultant advises discounting only in exchange for something, such as a two-year reference.[^abel] If that customer is later quoted in public, the discount can be a material connection that must be disclosed[^ftc255] |
| Free product, payment or prizes linked to a public review, quote or post | disclose it clearly in the endorsement[^ftc255] |
| Discount conditional on a positive review | never[^ftcfaq] |
| Employees endorsing the product in public | disclose the relationship[^ftc255] |
| Quoting a customer | the quote reflects their honest view and is not edited to change its meaning[^ftc255] |

The FTC guides and FAQ read for this page cover public endorsements, testimonials and reviews in the US; they don't address private reference calls with a prospect.

## How to adapt

- **Small company with few references:** set the cap low and rotate; track each ask in the CRM from the first reference.
- **Enterprise buyers:** tag references by the [segment](../segments/enterprise.md) axes so a peer of the same size and industry is found fast.
- **Regulated customers:** check what the agreement allows before using a logo or name.
- **Product-led companies:** public reviews matter more than calls; apply the review rules in table 3 to review-site campaigns, and never invite only the happiest customers to review.[^ftc255]

## Pitfalls

- The same three customers on every deal, until they stop replying.
- Asking a customer during a live escalation or before a renewal is signed.
- Discounts given "for being a reference" that are not in the contract, so finance books one deal and the customer remembers another.
- Publishing a quote that was paid for without saying so.

[^gitgcp]: GitLab Handbook, growth community programs (customer references), 2026.
[^gitsales]: GitLab Handbook (deleted 2024), customer advocacy sales support.
[^gitnom]: GitLab Handbook (deleted 2024), customer reference programme external nomination.
[^ftc255]: FTC Endorsement Guides, 16 CFR Part 255 (2023), 255.1, 255.2 and 255.5.
[^ftcfaq]: FTC, Endorsement Guides: what people are asking.
[^abel]: Lenny's Podcast, Jen Abel on founder-led sales, 2024.
