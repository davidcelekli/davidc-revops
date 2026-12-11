---
type: Template
title: "Opportunity stage definitions"
description: "Fill-in stage tables for new business, expansion and renewal opportunities: buyer milestone, entry and exit criteria, required fields, forecast category and probability."
status: stable
tags: [template, pipeline, stages]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: kdemo, resource: /sources/kellblog-demo-not-a-stage.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: sfforecast, resource: /sources/salesforce-forecasting-elements.md }
  - { id: hsdeal, resource: /sources/hubspot-deal-pipelines.md }
  - { id: hspipes, resource: /sources/hubspot-object-pipelines.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: meddicc, resource: /sources/meddicc-origin-and-elements.md }
  - { id: gitrenew, resource: /sources/gitlab-csm-renewals.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
x-revops-relations:
  - { rel: implements, to: /connective/pipeline-management.md }
  - { rel: implements, to: /areas/sales.md }
  - { rel: implements, to: /areas/renewals-expansion.md }
  - { rel: implements, to: /failure-modes/seller-activity-stages.md }
  - { rel: implements, to: /failure-modes/unenforced-stage-requirements.md }
  - { rel: implements, to: /failure-modes/renewals-worked-late.md }
  - { rel: implements, to: /metrics/opportunity-stage-conversion.md }
  - { rel: implements, to: /metrics/stage-field-completeness.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "sales operations drafts; the sales leader signs off" }
---

# Opportunity stage definitions

## Purpose

Stage definitions say what must be true for a deal to sit in each stage. A good stage is a buyer milestone you could confirm by asking the buyer, not a seller activity such as "demo given".[^kdemo] Each stage needs explicit exit criteria, the fields that prove them, and one forecast category. The reasoning is on [Pipeline management](../connective/pipeline-management.md); this page is the form to fill in.

## Template

The stage names, fields and probabilities below are defaults to adapt. Set probabilities from your own conversion history; CRM defaults (HubSpot's run from 20% to 100%) aren't based on your data.[^hsdeal] Most CRMs let you map each stage to a forecast category: pipeline, best case, commit, omitted or closed.[^sfforecast]

### Header for every stage set

- Record type this set applies to:
- Owner of the definitions:
- Qualification method used (for example MEDDPICC: metrics, economic buyer, decision criteria, decision process, paper process, pain, champion, competition):[^meddicc]
- Date of last review:

### New business

| # | Stage (buyer milestone) | Entry criteria | Exit criteria (buyer-verified) | Required to exit | Forecast category | Probability |
|---|---|---|---|---|---|---|
| 0 | Accepted | meets the accepted-opportunity definition; first meeting booked | buyer confirms a problem worth solving and agrees to discovery | account, contact role, lead source, estimated amount, close date | pipeline | ___% |
| 1 | Need confirmed | discovery held | buyer confirms pain, impact and timing; champion identified | pain, metrics, champion, timing | pipeline | ___% |
| 2 | Value agreed | need confirmed | buyer agrees the value case and names decision criteria and process | economic buyer, decision criteria, decision process, critical event | best case or pipeline | ___% |
| 3 | Solution validated | evaluation scoped | buyer confirms technical fit; evaluation success criteria met | products added, technical sign-off, competitor | best case | ___% |
| 4 | Commercials proposed | solution validated | buyer accepts the proposal in principle; paper process known | primary quote, amount equals annual recurring value, billing and payment terms, start date, close plan | commit (if commit rules met) | ___% |
| 5 | Contracting | proposal accepted | contract agreed; signature date confirmed by the buyer | legal status, approvals complete | commit | ___% |
| W | Closed won | signed order form | none | signed order form, matching quote, win reason | closed | 100% |
| L | Closed lost | any stage | none | loss reason, competitor if any, detail above a size line | omitted | 0% |

Snapshot the amount and date when a deal leaves stage 1, so deal size at qualification can be compared with deal size at close. GitLab does this.[^gitlab] GitLab's own published design has seven numbered stages plus closed won, closed lost, unqualified and duplicate.[^gitlab]

Add "Unqualified" and "Duplicate" as closed outcomes that don't count as losses, and allow "Unqualified" only before acceptance, as GitLab does.[^gitlab]

### Expansion (upsell, cross-sell, add-on)

Use the new-business set with these changes, or a shorter set if the work is shorter:

| # | Stage | Exit criteria | Required to exit | Forecast category |
|---|---|---|---|---|
| 1 | Opportunity identified | customer confirms a new use case, team or volume need | use case, sponsor, expected amount | pipeline |
| 2 | Scoped | customer agrees scope and value | products, amount, close date | best case |
| 3 | Proposed | customer accepts the proposal in principle | primary quote, co-term or new term decided | commit (if rules met) |
| W/L | Closed | | win or loss reason | closed or omitted |

Track expansion at product line level as well as deal level; one practitioner notes that an add-on can also be a downgrade.[^revrenew]

### Renewal

Use a separate stage set only if the process differs; HubSpot's rule is a separate pipeline only when the stages differ.[^hspipes]

| # | Stage | Exit criteria | Required to exit | Forecast category |
|---|---|---|---|---|
| 1 | Risk assessed | health, usage and stakeholders reviewed | health band, risk notes, renewal owner | pipeline |
| 2 | Renewal discussed | customer confirms intent and any change in scope | expected renewal amount, upsell or downsell | best case |
| 3 | Terms agreed | price, term and paper agreed | quote, uplift, term | commit |
| W | Closed won | renewed (early, automatic or negotiated) | renewal amount, renewal type | closed |
| L | Closed lost (churn) | customer has left or downgraded to zero | churn type and reason, see [Renewal playbook and churn codes](renewal-playbook-and-churn-codes.md) | omitted |

Renewal-only fields: the original due date, kept apart from the close date, and the renewable amount, which is the base for renewal rates.[^gainsight] Create the renewal opportunity automatically when the original deal is won, with a close date at the end of the term.[^sfben][^revrenew] GitLab prompts the CSM to plan the renewal four months before it is due.[^gitrenew]

## How to adapt

- **Short, transactional sales:** three to five stages are enough. Merge "need confirmed" and "value agreed".
- **Long, technical enterprise sales:** keep separate stages for technical validation and contracting, and add a procurement and security milestone.
- **Product-led:** start the stage set when a product qualified account is accepted; implementation progress can replace discovery.
- **Usage-priced renewals:** the renewal stage set turns on committed amount against actual consumption; add consumption to date and forecast burn as renewal fields.
- **Enforcement:** turn each "Required to exit" cell into a rule in the [Validation rule catalogue](validation-rule-catalogue.md). In one vendor dataset, 29% of opportunities skipped a stage and those were 46% less likely to close; a no-skip rule addresses that.[^ebsta24]

## Pitfalls

- Stages named after seller actions ("demo held", "proposal sent") that a deal can pass without the buyer doing anything.[^kdemo]
- Probabilities copied from CRM defaults and never recalibrated.[^hsdeal]
- One stage set reused for renewals, so renewal work starts too late.
- Required fields shown on the page but not enforced.
- No snapshot at qualification, so slippage and deal-size change can't be measured.[^gitlab]
- So many required fields that reps type placeholders.

[^kdemo]: Kellblog, demo is not a sales cycle stage.
[^gitlab]: GitLab Handbook, go-to-market resources (opportunity types and stages).
[^sfforecast]: Salesforce Help, forecasting elements.
[^hsdeal]: HubSpot, set up and customise deal pipelines and stages.
[^hspipes]: HubSpot, set up and manage object pipelines.
[^gainsight]: Gainsight, configure Renewal Center.
[^sfben]: Salesforce Ben, launch renewal opportunities with Salesforce Flow.
[^revrenew]: RevOps Impact, how to manage renewals in Salesforce.
[^meddicc]: MEDDICC, who created MEDDIC, and the MEDDPICC elements.
[^gitrenew]: GitLab Handbook, CSM renewals.
[^ebsta24]: Ebsta and Pavilion, B2B sales benchmarks 2024.
