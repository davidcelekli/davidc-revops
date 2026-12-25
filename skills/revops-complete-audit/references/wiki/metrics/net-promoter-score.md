---
type: Metric
title: "Net Promoter Score (NPS)"
description: "Share of respondents who would recommend the company (9–10 on a 0–10 scale) minus the share who would not (0–6), from −100 to +100."
status: draft
tags: [customer-success, retention, survey]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.net_promoter_score
x-revops-synonyms: ["NPS", "net promoter"]
x-revops-hint: "% of responses scoring 9–10 minus % scoring 0–6, on a 0–10 recommend question, as a whole number from −100 to +100; keep relationship and transactional surveys apart and report the response rate and who answered."
x-revops-spec: { kind: score, unit: points, aggregation: formula, window: period, cohort: completed_in_period, grain: survey_response, excludes: [duplicates], splits: [segment, tier, role], inputs: [], direction: higher_better }
sources:
  - { id: reichheld03, resource: /sources/reichheld-hbr-2003-one-number.md }
  - { id: bain3, resource: /sources/bain-net-promoter-3-0-2021.md }
  - { id: keiningham, resource: /sources/keiningham-2007-jm-nps-growth.md }
  - { id: morganrego, resource: /sources/morgan-rego-2006-mksc-loyalty-metrics.md }
  - { id: dehaan, resource: /sources/dehaan-verhoef-wiesel-2015-ijrm-feedback-metrics.md }
  - { id: baehre, resource: /sources/baehre-2022-jams-nps-sales-growth.md }
  - { id: qualtrics, resource: /sources/qualtrics-relational-transactional-nps-2021.md }
  - { id: cgauge, resource: /sources/customergauge-b2b-nps-benchmarks-2026.md }
  - { id: survicate, resource: /sources/survicate-nps-benchmarks-2026.md }
  - { id: pstg, resource: /sources/pstg-10k-fy2026.md }
  - { id: progyny, resource: /sources/progyny-10k-2025.md }
  - { id: avepoint, resource: /sources/avepoint-10k-2025.md }
  - { id: cwan, resource: /sources/cwan-10k-2025.md }
  - { id: dixon, resource: /sources/dixon-freeman-toman-hbr-2010-effort.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "survey programme, sampling and reporting" }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
---

# Net Promoter Score (NPS)

## Definition

Respondents answer how likely they are, from 0 to 10, to recommend the company. Those answering 9–10 are promoters, 7–8 passives and 0–6 detractors; NPS is the percentage of promoters minus the percentage of detractors.[^bain3] It can range from −100 to +100.[^cwan] Frederick Reichheld of Bain introduced the question in Harvard Business Review in December 2003, arguing that companies were measuring satisfaction when they should measure loyalty.[^reichheld03] About two-thirds of the Fortune 1000 used it by 2021.[^bain3]

**Not the same as CSAT.** [Customer satisfaction score](../metrics/customer-satisfaction-score.md) is a percentage of satisfied answers to a survey sent after one resolved support ticket. NPS is a score, not a percentage, asks about the whole relationship, and is usually sent on a regular cycle rather than after an event.[^qualtrics] A transactional NPS after a touchpoint exists, but it is a different survey and should be reported apart from relationship NPS.[^qualtrics]

## Formula

- **Score:** (responses scoring 9–10 ÷ all responses × 100) − (responses scoring 0–6 ÷ all responses × 100).[^bain3]
- **Population:** responses to one survey type (relationship or transactional) completed in the period.[^qualtrics]
- **Window:** the survey period: relationship surveys run annually, six-monthly or quarterly;[^qualtrics] this wiki reports transactional NPS monthly.[^unsourced]
- **Excluded:** duplicate responses from the same person in the same wave.[^unsourced]
- **Report beside it:** number of responses, response rate, and whether a third party ran the survey; reported scores often leave these out.[^bain3]
- **Account-level B2B NPS:** compute per respondent, then also roll up per account, and weight by the account's revenue when deciding where to act.[^cgauge]

## When and how it is measured

Relationship NPS on a fixed cycle (annual, six-monthly or quarterly), avoiding peak sales periods and the days after a specific purchase; transactional NPS after defined touchpoints such as onboarding or a support contact.[^qualtrics] In B2B, survey several layers of decision-makers and users in each account and treat a missing answer from a key stakeholder as a signal in itself.[^cgauge] Store responses on the contact and the account so they can be split by segment, tier and role.[^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B companies, median | 44 (39 in 2025, 36 in 2021); B2C 47 | Jan–Sep 2026; 156 B2B of 265 companies, 969 surveys, 30+ responses each | Survicate[^survicate] | vendor |
| SaaS companies, median | 33 (29 in 2025; 33 in 2021) | 2026; 76 companies, 387 surveys | Survicate[^survicate] | vendor |
| B2B programmes by sector | Healthcare 65 (63 blended) highest; telecommunications 34 blended, lowest | May–Jul 2026; 340 B2B programmes, 40+ countries, self-reported | CustomerGauge[^cgauge] | vendor |

**Where sources disagree.** The two vendor datasets differ in who is counted (survey-tool customers against self-reported CX programmes), so a B2B median of 44 and sector figures from 34 (telecoms, blended) to 65 (healthcare, 2026 survey) are not comparable.[^survicate][^cgauge]

### Named companies and their definitions

Companies that disclose NPS in filings rarely say how it was measured.

| Company | Type/lens | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|---|
| Everpure (PSTG) | Storage and data management platform | Certified customer NPS | Certifier and method not named in the part read | 84 | 2025-12-31[^pstg] |
| Progyny | Women's health and family-building benefits, contracted with employers | NPS | Members (patients), not the employer clients who buy | +81 fertility; +79 pharmacy benefit | 2025-12-31[^progyny] |
| AvePoint | B2B SaaS | NPS | Compared with a vendor's B2B SaaS benchmark; no exact figure | above 50 | 2025[^avepoint] |
| Clearwater Analytics | B2B SaaS | NPS | −100 to +100; clients of named products who choose to respond | called industry-leading; no value found in the part read | 2025[^cwan] |

## What good looks like

- Relationship and transactional NPS are reported separately, each with its response count and response rate.[^qualtrics][^bain3]
- NPS is not tied to frontline bonuses, which led staff to chase scores; surveys are anonymous or run by a third party to limit coaching and response bias.[^bain3]
- In B2B, several roles per account answer and the score is shown per account, weighted by revenue when prioritising.[^cgauge]
- NPS is read with retention data, not as a substitute: in peer-reviewed tests, top-2-box satisfaction predicted retention best and NPS did not beat other measures.[^dehaan][^keiningham]
- **By company type:** B2B medians sit near 44 and SaaS near 33 in one vendor's data.[^survicate] Single examples from filings sit far higher: Progyny, whose respondents are end users of an employer-paid benefit, reports +81;[^progyny] Everpure, a storage and data management platform, reports a certified 84.[^pstg]

## Pitfalls

- **Read as a growth forecast.** The originators point to growth: across 11 firms they featured, median shareholder return over a decade was five times the US median.[^bain3] Independent tests are less kind. The original claim that NPS predicts growth better than other measures did not replicate in the industries Reichheld cited;[^keiningham] in US consumer data, net promoters showed little or no predictive value while average satisfaction predicted best.[^morganrego] A later study found NPS predicted sales growth only when measured on all potential customers, not customers alone.[^baehre]
- **Mixing survey types.** A transactional score after a good support case and a relationship score on the whole company are different numbers.[^qualtrics]
- **Response bias and gaming.** Samples can be biased and open to coaching, especially when not anonymous; reported scores often omit sample size and response rate.[^bain3] One public company describes its own respondents as clients who choose to respond.[^cwan]
- **Who answers matters.** In B2B the user, the buyer and the economic buyer can score very differently; Progyny's scores come from members, not the employers who pay.[^progyny][^cgauge]
- **Not a CS success measure on its own.** One practitioner calls NPS of little use as a customer success metric and measures renewals instead.[^lemkin13] For service interactions, see the effort and satisfaction evidence on the [CSAT page](../metrics/customer-satisfaction-score.md).[^dixon]

[^reichheld03]: Reichheld, "The one number you need to grow", Harvard Business Review, 2003-12.
[^bain3]: Reichheld, Darnell and Burns, "Net Promoter 3.0", Bain & Company, 2021-10-18.
[^keiningham]: Keiningham, Cooil, Andreassen and Aksoy, "A longitudinal examination of Net Promoter and firm revenue growth", Journal of Marketing, 2007.
[^morganrego]: Morgan and Rego, "The value of different customer satisfaction and loyalty metrics in predicting business performance", Marketing Science, 2006-09.
[^dehaan]: de Haan, Verhoef and Wiesel, "The predictive ability of different customer feedback metrics for retention", International Journal of Research in Marketing, 2015.
[^baehre]: Baehre, O'Dwyer, O'Malley and Lee, "The use of Net Promoter Score (NPS) to predict sales growth", Journal of the Academy of Marketing Science, 2022-01.
[^qualtrics]: Qualtrics, "Transactional vs relational NPS", 2021-01-09 (vendor).
[^cgauge]: Luck, "B2B NPS benchmarks by industry", CustomerGauge, 2026-08-28 (vendor).
[^survicate]: Survicate, "NPS benchmarks 2026", 2026-11-20 (vendor).
[^pstg]: Everpure, 10-K for fiscal 2026, filed 2026-03-25.
[^progyny]: Progyny, 10-K for 2025, filed 2026-02-27.
[^avepoint]: AvePoint, 10-K for 2025, filed 2026-02-26.
[^cwan]: Clearwater Analytics, 10-K for 2025, filed 2026-02-18.
[^dixon]: Dixon, Freeman and Toman, "Stop trying to delight your customers", Harvard Business Review, 2010-07.
[^lemkin13]: Lemkin, "Customer success managers: hire early and no squishy goals", SaaStr, 2013.
[^unsourced]: The agent's reasoning; needs a source.
