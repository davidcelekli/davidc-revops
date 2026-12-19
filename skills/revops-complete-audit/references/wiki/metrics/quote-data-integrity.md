---
type: Metric
title: "Quote data integrity"
description: "A set of four exception counts: quotes with no opportunity, advanced or won opportunities with no quote, quotes with blank product or price, and quote–opportunity mismatches."
status: stable
tags: [cpq, quoting, data-quality]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.quote_data_integrity
x-revops-synonyms: ["quote exception report"]
x-revops-hint: "Four separate checks, each a count and a share of its own base: orphan quotes, advanced or won deals with no primary quote, incomplete quote lines, and quote-opportunity mismatches; report won deals separately."
x-revops-spec: { kind: composite, unit: count, aggregation: formula, window: stated, cohort: none, grain: quote, excludes: [test_accounts, self_serve], splits: [owner, team], inputs: [], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
x-revops-relations:
  - { rel: measures, to: /areas/cpq-quoting.md }
  - { rel: measures, to: /connective/data-model.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "RevOps worked the weekly exception report in the operator's company" }
---

# Quote data integrity

## Definition

Four exception counts that together show whether quotes live in the system, are tied to the right
deal, and carry complete, matching data. The operator watched all four.[^operator] Each is reported
as a count and as a share of its base; a healthy value for each is close to zero.

1. **Orphan quotes:** quotes not linked to any opportunity.
2. **Missing quotes:** opportunities at or past the proposal stage, or won, with no primary quote.
3. **Incomplete quotes:** quotes with a line that has no product, no quantity, or a blank or zero
   price that wasn't approved as free.
4. **Quote–opportunity mismatches:** opportunities whose amount, products, term, currency or start
   date differ from the primary quote.[^operator]

## Formula

| Check | Numerator | Denominator | Window | Exclude |
|---|---|---|---|---|
| Orphan quotes | quotes with no opportunity | quotes created | created in the period | test and template quotes |
| Missing quotes | opportunities at proposal stage or later, or won, with no primary quote | opportunities at those stages | open now, plus won in the period | self-serve orders that never had a sales quote |
| Incomplete quotes | quotes with any line missing product, quantity or price | quotes sent | sent in the period | lines approved as free |
| Mismatches | opportunities whose amount, products, term, currency or start date differ from the primary quote | opportunities with a primary quote | open now, plus won in the period | differences under a rounding tolerance |

The exclusions are this wiki's choice, and won deals are reported separately because a mismatch on
a won deal goes on to billing.[^unsourced]

## When and how it is measured

- A weekly exception report from the CRM and quoting tool, by rep and team, worked down by RevOps.[^operator]
- Validation rules prevent many exceptions at source, for example blocking stage moves without
  products.[^sfval] A public handbook requires billing and contract details at its proposal stage.[^gitlab]

## Benchmarks

No published benchmark for any of the four counts was found. The nearest figure measures what these
checks try to prevent: orders rejected by finance.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One large, enterprise-leaning software company | target: 95% of opportunities submitted to finance approved without rejection; one quarter reached 95.64% (137 rejections) | fiscal 2023, one quarter | GitLab KPI page[^gitkpi] | company |

## What good looks like

- No quote exists without an opportunity, because quotes can only be created from one.[^operator]
- Every opportunity at the proposal stage or later has a primary quote with products.[^sfval][^gitlab]
- Won opportunities match their primary quote on amount, products, term and dates before booking.[^operator]
- **By company type:** data products add a check that delivery parameters are filled in.[^operator]

## Pitfalls

- If the opportunity amount is set automatically from the quote, the amount check always passes;
  check products, term and dates too.[^unsourced]
- Low counts can mean quotes are still made outside the system; check missing quotes first.[^unsourced]
- These counts don't measure leakage in money; sample won deals through to invoice for that. An
  analyst firm names manual quote-to-contract transfer as a leakage cause.[^mgi]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^gitkpi]: GitLab Handbook, "Deal desk and order management KPI results", modified 2024-08-16.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
