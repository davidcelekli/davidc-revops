---
type: Template
title: "Renewal playbook and churn reason codes"
description: "A renewal timeline from T-120 (T-180 for large or complex renewals) to the renewal date, the renewal record set-up, renewal outcomes, and a list of avoidable and unavoidable churn reason codes."
status: stable
tags: [template, renewals, churn]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: gitren, resource: /sources/gitlab-csm-renewals.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
  - { id: tsia, resource: /sources/tsia-renewal-ownership-2020.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: implements, to: /areas/renewals-expansion.md }
  - { rel: implements, to: /areas/customer-success.md }
  - { rel: implements, to: /failure-modes/renewal-not-created-at-close.md }
  - { rel: implements, to: /failure-modes/renewals-worked-late.md }
  - { rel: implements, to: /failure-modes/churn-not-classified.md }
  - { rel: implements, to: /failure-modes/contact-only-at-renewal.md }
  - { rel: implements, to: /metrics/renewal-opportunity-lead-time.md }
  - { rel: implements, to: /metrics/logo-churn-rate.md }
  - { rel: implements, to: /metrics/gross-revenue-retention.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "the renewal owner (CSM, renewals team or account manager) runs it; CS operations or RevOps maintains it" }
---

# Renewal playbook and churn reason codes

## Purpose

Renewals go wrong when the work starts too late and when nobody records why customers leave. This playbook sets a dated timeline, the CRM set-up that makes it visible, and a fixed list of churn reasons split into avoidable and unavoidable. The practices behind it are on [Renewals and expansion](../areas/renewals-expansion.md).

## Template

### 1. Who owns the renewal

Write one name per segment. Ownership varies: in one quick poll, 52% used renewal specialists, 28% CSMs and 18% sales executives.[^tsia]

| Segment | Renewal owner | Expansion owner | Escalation |
|---|---|---|---|
| Enterprise | | | |
| Mid-market | | | |
| SMB or self-serve | automated, with ___ | | |

### 2. The renewal record

- Create the renewal opportunity automatically when a new-business or expansion deal closes won, linked to the deal it renews, with a close date at the end of the term.[^sfben][^revrenew]
- Keep a **renewal due date** (the contract end date) separate from the close date, so early and late renewals show.[^gainsight]
- Store the **amount up for renewal** separately from the expected amount; it is the denominator for gross and net renewal rates.[^gainsight]
- Copy term, auto-renew flag, uplift and notice period from the closed deal. What else carries over differs by business.[^sfben]
- In the maintainer's experience, the renewal opportunity was created as soon as a new-business or upsell deal closed won.[^operator]

### 3. Timeline (default start T-120; T-180 for large or complex renewals)

The default start is 120 days out, as the operator observed and close to GitLab's four-month prompt.[^operator][^gitren] Add the T-180 step only for large, multi-year or complex renewals; no published source gives that figure, so treat it as a judgement to test.[^unsourced]

| When | Step | Owner | Output |
|---|---|---|---|
| T-180 days (option: large, multi-year or complex renewals only) | Confirm the economic buyer and champion are still in place; check health trend and usage against what was sold | renewal owner | risk rating set |
| T-120 days (default start) | Renewal plan agreed with the account team: target outcome (flat, expand, downgrade risk), pricing approach, stakeholders | renewal owner, CSM, AM | plan on the renewal record |
| T-90 days | Value review with the customer: outcomes against the success criteria from the handoff; surface expansion needs | CSM | review notes; expansion opportunity if any |
| T-60 days | Proposal or quote sent; uplift and any changes approved through the deal desk | renewal owner | quote on the renewal record |
| T-30 days | Negotiation and paperwork; procurement and security steps under way; check the notice period | renewal owner | signed, or escalated |
| T-0 | Closed won or closed lost with outcome, reason and explanation | renewal owner | outcome recorded |

Published and operator anchors for the timeline:

- GitLab prompts the CSM four months before renewal to plan it with the account team; where a renewals manager is involved, they contact the customer 10 weeks before.[^gitren]
- In the maintainer's experience, renewal work started 120 days out, earlier for accounts at risk, and regular contact every two to three weeks mattered more than the renewal window itself.[^operator]

### 4. Outcomes

| Outcome | CRM result | Counted against gross retention |
|---|---|---|
| Early renewal | closed won, due date kept | no |
| Automatic renewal | closed won | no |
| Renewal, same or higher | closed won | no |
| Downgrade | closed won, lost amount recorded | yes, the lost amount |
| Churn | closed lost, churn outcome | yes, in full |

Forecast renewals, upsell, downsell and churn separately; net retention can hide churn behind expansion, gross retention keeps it visible.[^czforecast]

### 5. Churn reason codes

Required on every closed-lost renewal and every downgrade: type (avoidable or unavoidable), one reason code, and a written explanation. In the maintainer's experience the CSM grouped churn as avoidable or unavoidable and filled in the reason and explanation.[^operator] The list below is a default to adapt.

| Code | Type | Reason | Typical fix owner |
|---|---|---|---|
| A1 | avoidable | failed or slow onboarding; never reached first value | onboarding |
| A2 | avoidable | champion or sponsor left and was not replaced | CSM |
| A3 | avoidable | low adoption; product used by too few people | CSM, product |
| A4 | avoidable | missing capability the customer needed | product |
| A5 | avoidable | product quality or reliability problems | engineering |
| A6 | avoidable | poor support experience | support |
| A7 | avoidable | price or value: customer did not see value for the money | CSM, pricing |
| A8 | avoidable | moved to a competitor (name it in a separate field) | product, sales |
| A9 | avoidable | sold to the wrong customer or use case | sales, marketing |
| U1 | unavoidable | acquired or merged; buyer standardised on another tool | none |
| U2 | unavoidable | customer closed down or went bankrupt | none |
| U3 | unavoidable | project or programme ended as planned | none |
| U4 | unavoidable | budget cut across the company, unrelated to value | none |
| U5 | unavoidable | regulatory or legal change outside the company's control | none |

One practitioner names failed onboarding and losing the champion as the two most common causes of churn, which is why they head the avoidable list.[^skok]

## How to adapt

- **Self-serve and monthly plans:** there is no renewal conversation. Capture the reason in the product at cancellation and map it to the same codes.
- **Usage-based pricing:** add a step at T-120 comparing consumption with the commitment. Fast burn-down points to an early renewal with a bigger commitment; slow burn-down points to downgrade risk.
- **Multi-year contracts:** run the T-180 step at every anniversary too, not only at term end.
- **Enterprise:** hold an exit conversation for every avoidable loss and review the codes each quarter.

## Pitfalls

- The renewal opportunity is created by hand, late or not at all. See [Renewal not created at close](../failure-modes/renewal-not-created-at-close.md).
- Close date used as due date, so early renewals inflate one quarter and empty the next.
- Everything coded unavoidable because the owner picks the flag with no check. Spot-check flags against the written explanation each quarter.
- Reason codes that name the outcome ("budget", "competitor") but not the cause. Keep a separate competitor field and ask why.
- The customer hears from the company only at renewal. See [Customer contacted only at renewal](../failure-modes/contact-only-at-renewal.md).

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^gitren]: GitLab Handbook, CSM renewals.
[^revrenew]: RevOps Impact, how to manage renewals in Salesforce.
[^sfben]: Salesforce Ben, launch renewal opportunities with Salesforce Flow.
[^gainsight]: Gainsight, configure Renewal Center.
[^czforecast]: ChurnZero, customer renewal forecast.
[^tsia]: TSIA, who should own renewals inside your org?, 2020.
[^skok]: David Skok, top two reasons for churn.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
