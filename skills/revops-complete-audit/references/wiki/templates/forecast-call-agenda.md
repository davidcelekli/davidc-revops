---
type: Template
title: "Forecast call agenda and forecast category definitions"
description: "A weekly forecast call agenda, written rules for commit, best case and pipeline, and the inspection questions to ask of each deal."
status: stable
tags: [template, forecasting, cadence]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: sloftfc, resource: /sources/salesloft-forecast-categories.md }
  - { id: hsfc, resource: /sources/hubspot-forecast-tool.md }
  - { id: kvp, resource: /sources/kellblog-vp-forecast-2017.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: glrhythm, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: sourcegraph, resource: /sources/sourcegraph-handbook-ops.md }
  - { id: balderton, resource: /sources/balderton-founders-guide-2023.md }
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: ff, resource: /sources/flowfuse-forecast-review.md }
x-revops-relations:
  - { rel: implements, to: /connective/revenue-forecasting.md }
  - { rel: implements, to: /connective/operating-cadences.md }
  - { rel: implements, to: /failure-modes/forecast-without-category-rules.md }
  - { rel: implements, to: /failure-modes/forecast-bias.md }
  - { rel: implements, to: /failure-modes/forecast-call-on-stale-data.md }
  - { rel: implements, to: /metrics/forecast-accuracy.md }
  - { rel: implements, to: /metrics/forecast-category-conversion.md }
  - { rel: implements, to: /metrics/commit-slip-rate.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "RevOps prepares; the sales leader runs the call" }
---

# Forecast call agenda and forecast category definitions

## Purpose

A forecast call sets the number for the period, on data that was cleaned first. This template gives the category rules to publish, a 45–60 minute agenda, and the questions to ask of each deal. How forecasts roll up and how accuracy is measured are on [Revenue forecasting](../connective/revenue-forecasting.md); where the call sits in the week is on [Operating cadences](../connective/operating-cadences.md). Run the [Pipeline hygiene checklist](pipeline-hygiene-checklist.md) before it.

## Template

### 1. Forecast categories (publish these)

Common tools ship the same set: pipeline, best case, commit, closed and omitted.[^sloftfc] In HubSpot, what a category means follows its position in the list, not its name.[^hsfc]

| Category | Meaning | Entry rules (defaults to adapt) | Who can set it |
|---|---|---|---|
| Commit | will close this period | buyer with authority confirmed; start date confirmed; mutual action plan under way; buyer's purchase process known; reason to buy now; pricing agreed; no open blocker | rep proposes, manager approves |
| Best case | could close this period if open gaps are closed | qualified with known pain, budget and champion; technical fit under way; plausible date; one or two named gaps | rep |
| Pipeline | real opportunity, not expected this period | passed acceptance; next step dated | rep |
| Omitted | not counted | lost, duplicate, or parked | rep or RevOps |
| Closed | won this period | signed and booked | system |

The commit checklist above follows one vendor's list (authority, start date, mutual action plan, purchase process, reason to buy now).[^sloftfc] That vendor tells reps to expect about 90% of commit to close.[^sloftfc] One practitioner treats the sales leader's forecast as a number they beat about 9 times in 10, and best case as one they reach about 20% of the time.[^kvp] Measure your own conversion per category rather than adopting these.

Push rules to add:

- A close date pushed twice or more lowers the category until the date is reconfirmed with the champion; no deal pushed more than twice without a manager review.[^revspire]
- No early-stage deal in commit.[^revspire]
- From month 2 of the quarter, every current-quarter deal is in best case or commit, or its close date moves out, as GitLab requires.[^glrhythm]

### 2. Agenda (45–60 minutes, weekly)

| Minutes | Item | Input |
|---|---|---|
| 5 | The number: closed, commit, best case, gap to target | roll-up snapshot taken at the CRM cutoff |
| 10 | What changed since last week, deal by deal | week-over-week change report |
| 15 | Top deals: path to close, risks | top 10–20 deals by amount |
| 5 | Slipped and new commit deals | commit change list |
| 5 | Renewals and expansion due this period | renewal forecast |
| 5 | Gap closing: which best-case deals can move up, and what it takes | best-case list |
| 5 | Each leader's own call, recorded | submission form |

- Sellers submit call, best case and commit weekly, and the numbers should match the CRM.[^sourcegraph]
- Keep pipeline scrubs, forecast calls and deal reviews as separate meetings.[^balderton]
- Review this month, the next two months and the full-year pipeline, as one handbook does.[^ff]

### 3. Inspection questions

For a commit deal:

- Who signs, and have we spoken to them this month?
- What happens on the buyer's side between now and signature, step by step, with dates?
- Has procurement, legal or security review started? What is still open?
- Is the price agreed in writing? Is any approval still pending on our side?
- What is the buyer's reason to sign this period rather than next?
- How many times has the close date moved, and why?

For a best-case deal:

- Which one or two gaps stop this being commit, and who closes them by when?
- Is there a champion, and have they confirmed the date?
- What would have to be true for this to close this period?

For the roll-up:

- What is the gap between the rep sum, the manager sum and a stage- or category-weighted expected value? Gaps between methods are questions for the leader.[^ktri]
- Which deals explain the change since last week?

### 4. Outputs

- Categories updated in the CRM, commit approved by the manager.
- Each level's call recorded, so accuracy can be measured later by person.[^ktri]
- Risk notes and actions as CRM tasks with owners and dates.

## How to adapt

- **Short sales cycles (SMB, transactional):** forecast monthly; the category rules can be lighter, but the commit rule stays written.
- **Enterprise:** add a separate out-quarter review. GitLab runs month-2 and month-3 reviews of about 2 hours, about 30 days apart, never in the last 7–10 days of the quarter.[^glrhythm]
- **End of quarter:** run commit calls daily or twice weekly in the final weeks.
- **Usage-based revenue:** forecast committed and consumed revenue separately; consumption is a model, not a category call. See [Revenue forecasting](../connective/revenue-forecasting.md).

## Pitfalls

- Categories without written rules, so commit means different things per rep.
- The call runs on data that wasn't cleaned first.
- Deal coaching takes over the call.
- Numbers said aloud and never recorded, so accuracy can't be measured.
- Weights for categories copied from a vendor rather than measured from your history.

[^sloftfc]: Salesloft, defining sales forecast categories (vendor).
[^hsfc]: HubSpot Knowledge Base, set up the forecast tool (vendor).
[^kvp]: Dave Kellogg, how to train your VP of sales to think about the forecast, 2017.
[^ktri]: Dave Kellogg, using triangulation forecasts, 2021.
[^glrhythm]: GitLab Handbook, commercial sales manager operating rhythm.
[^sourcegraph]: Sourcegraph Handbook, deal desk and forecasting.
[^balderton]: Balderton, founder's guide to B2B sales, 2023.
[^revspire]: Revspire, pipeline hygiene rules (vendor).
[^ff]: FlowFuse Handbook, forecast review.
