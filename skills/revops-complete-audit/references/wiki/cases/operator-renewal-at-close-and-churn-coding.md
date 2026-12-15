---
type: Case Study
title: "Operator case: renewal opportunities created at close, with churn coded avoidable or unavoidable"
description: "A renewal practice in which every won deal creates its renewal, work starts 120 days out, and every loss gets a coded reason."
status: stable
tags: [case, operator, renewals, data-model]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: illustrates, to: /areas/renewals-expansion.md }
  - { rel: illustrates, to: /connective/data-model.md }
  - { rel: illustrates, to: /failure-modes/renewal-not-created-at-close.md }
  - { rel: illustrates, to: /failure-modes/churn-not-classified.md }
  - { rel: illustrates, to: /failure-modes/renewals-worked-late.md }
  - { rel: illustrates, to: /failure-modes/contact-only-at-renewal.md }
  - { rel: illustrates, to: /metrics/renewal-opportunity-lead-time.md }
  - { rel: illustrates, to: /metrics/logo-churn-rate.md }
---

# Operator case: renewal opportunities created at close, with churn coded avoidable or unavoidable

This is an operator case. It is generalised from the maintainer's interviews and rests on operator evidence only.[^operator] The notes describe this as the operator's renewal practice at B2B software companies. They don't say which detail came from which company, so this case describes the practice, not one company's history. The renewal stage set comes from one of them, a usage-priced B2B software company.[^operator]

## Situation

Customer success managers (CSMs) owned renewals, upsell and expansion. Sales owned only net-new customers. At larger companies, a dedicated renewals team next to RevOps owned renewals instead.[^operator]

## What was wrong

The notes record no prior problem that this practice replaced. The wiki's reading is that it guards against two failures: renewals nobody sees until they are due ([Renewal not created at close](../failure-modes/renewal-not-created-at-close.md)), and churn that is counted but not explained ([Churn not classified](../failure-modes/churn-not-classified.md)).

## What changed

- **Renewal created at close:** when a new-business or upsell opportunity closed won, the matching renewal opportunity was created at once.[^operator]
- **A renewal stage set of its own** at that company, paraphrased: a risk check, the renewal conversation, pricing and terms, then won or lost.[^operator]
- **Start date:** renewal work started 120 days before the renewal date. The more at risk the account, the earlier the outreach.[^operator]
- **Contact all year:** CSMs spoke with customers every two to three weeks, not only near the renewal. In the operator's words, regular contact was "the secret".[^operator]
- **Outcomes coded the same way every time:**
  - Early renewal, automatic renewal and negotiated renewal: renewal closed won.[^operator]
  - Churn: renewal closed lost, with a churn outcome.[^operator]
- **Churn classification:** every churn was marked avoidable or unavoidable, with a reason from a list and a written explanation by the CSM.[^operator]

## Results

- The regular CSM conversations surfaced new needs and use cases, which started upsell and expansion conversations.[^operator]
- The team watched gross and net revenue retention, logo churn, time to value, adoption, satisfaction scores and ticket volume.[^operator]
- No measured before-and-after figure was recorded in the notes.

## Lessons

- The renewal was created the moment the deal closed.[^operator] That puts every renewal in the pipeline from day one and makes [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md) measurable.
- Riskier accounts were contacted earlier than 120 days.[^operator]
- Every churn was coded avoidable or unavoidable, with a reason and a note.[^operator] Without that, [logo churn](../metrics/logo-churn-rate.md) shows how much was lost but not what to fix.
- Templates to reuse: [Renewal playbook and churn reason codes](../templates/renewal-playbook-and-churn-codes.md) and [Opportunity stage definitions](../templates/opportunity-stage-definitions.md).

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Onboarding outcomes as inputs to renewal health

**Situation.** A data subscription provider needed to identify renewal risks and expansion opportunities throughout the customer lifecycle.[^operator]

**Operating change.** Onboarding agreed success measures with the customer. CSMs reviewed usage, progress against goals, blockers and new use cases in regular business reviews. RevOps moved a spreadsheet health model into CRM, where renewal reminders and deteriorating signals prompted review. Commercial and technical issues had different escalation owners.[^operator]

**Observed result.** The operator reported healthier renewal conversations, upsells and early renewals. Predictive accuracy and incremental lift were not measured in the interview.[^operator]

**Check to apply.** Capture the score before intervention, preserve missing inputs, and compare mature cohorts. Audit whether follow-up happened, whether customer outcomes improved and whether usage is comparable across products.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
