---
type: Failure Mode
title: "Forecast by gut, with no category rules"
description: "Forecast categories exist in the CRM but have no written evidence rules, so each rep's commit means something different and the forecast is a guess."
status: stable
tags: [forecasting, sales]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: sfforecast, resource: /sources/salesforce-forecasting-elements.md }
  - { id: sfth, resource: /sources/salesforce-trailhead-forecasting-setup.md }
  - { id: hsfc, resource: /sources/hubspot-forecast-tool.md }
  - { id: sloftfc, resource: /sources/salesloft-forecast-categories.md }
  - { id: gartner, resource: /sources/gartner-forecast-confidence-2020.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: kupside, resource: /sources/kellblog-upside-unlikely-2018.md }
  - { id: pointnine, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: kboard, resource: /sources/kellblog-board-forecast-2018.md }
  - { id: frdegnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: fildes07, resource: /sources/fildes-goodwin-interfaces-2007-judgment.md }
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: signalled_by, to: /metrics/commit-evidence-coverage.md, note: "commit deals whose evidence does not meet the category rule" }
  - { rel: occurs_in, to: /connective/revenue-forecasting.md }
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/forecast-category-conversion.md }
  - { rel: signalled_by, to: /metrics/commit-slip-rate.md }
  - { rel: signalled_by, to: /metrics/close-date-push-rate.md }
  - { rel: fix_verified_by, to: /metrics/forecast-accuracy.md }
  - { rel: causes, to: /failure-modes/forecast-bias.md }
---

# Forecast by gut, with no category rules

## What happens

Both main CRMs ship forecast categories (pipeline, best case, commit, closed) and let stages map to them, but neither says what evidence a deal needs to be in commit.[^sfforecast][^hsfc] Without written rules, reps place deals by feeling, managers adjust by feeling, and nobody can check or improve the number.[^unsourced] Only 45% of sales leaders and sellers had high confidence in their forecast in a 2020 survey, with poor CRM data a main cause.[^gartner] Even the word "best case" means a category to some teams and a total to others.[^pointnine][^kboard]

## Signal

- Nobody can say what a deal needs to be in commit.[^sloftfc]
- Categories are set only by stage mapping, or only by hand, with no check between them.[^hsfc]
- Commit conversion swings widely from rep to rep and quarter to quarter.[^ktri]
- Deals in commit have pushed close dates.[^revspire]

## How to check

Ask FCS-Q02 and FCS-Q03. Pull the last four quarters' snapshots and compute conversion by category and by rep.[^ktri]

## Fix

- **Write evidence rules for each category.** A vendor's commit checklist: a buyer with authority, a confirmed start date, a mutual action plan, an understood purchase process and a reason to buy now.[^sloftfc] One operator added: pricing agreed, signing started, no known blockers, manager sign-off.[^operator]
- **Name the numbers.** One CRO asked each leader for a commit (worst case), a most likely and a stretch number every week.[^frdegnan]
- **Let stages suggest, not decide.** Map stages to default categories, let reps move a deal only within the rules, and record manager adjustments separately.[^sfth] Forecasting research advises written reasons for every judgmental adjustment, and tracking whether they helped.[^fildes07]
- **Keep pushed and early deals out of commit,** and lower a twice-pushed deal's category until the date is reconfirmed.[^revspire]
- **Measure conversion by category and use it as weights.** Practitioner weights run commit about 90%, forecast 70%, upside about 33%.[^kupside][^ktri]
- **Owner:** RevOps with sales leadership.
- **Common snag:** rules too strict empty commit and push reps to keep a private forecast. Start with three or four checks.[^unsourced]

## How to verify the fix

Commit conversion settles in a narrow band, and error at the fixed snapshot falls over two to four quarters.[^ktri]

## What good looks like

- Each category has written evidence rules, and any rep and manager give the same answer to "what does a deal need to be in commit?".[^sloftfc]
- Manager adjustments are recorded apart from the rep number, with a reason.[^sfth][^fildes07]
- Conversion by category is measured from snapshots and used as weights.[^ktri]

## Varies by segment

- [Enterprise](../segments/enterprise.md) and [complex deals](../segments/complex-deal.md): commit also needs the buyer's signing process known and started.[^operator]
- [SMB](../segments/smb.md) and high-volume teams forecast more from rates than deal by deal, so category rules matter less.[^unsourced]

[^sfforecast]: Salesforce Help, "Salesforce forecasting elements", undated.
[^sfth]: Salesforce Trailhead, "Configure sales forecasting in Salesforce", undated.
[^hsfc]: HubSpot Knowledge Base, "Set up the forecast tool", updated 2026-09-09.
[^sloftfc]: Salesloft, "Defining sales forecast categories", 2021-12-20 (vendor).
[^gartner]: Gartner, press release on forecast confidence, 2020-02-12.
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^kupside]: Kellogg, "How to sales manage upside and unlikely deals", Kellblog, 2018-07-11.
[^pointnine]: Point Nine, "Sales forecasts and pipeline reviews", 2020-12.
[^kboard]: Kellogg, "How to present a quarterly sales forecast to your SaaS company board", Kellblog, 2018-09-17.
[^frdegnan]: First Round, "Snowflake's first sales hire on scaling from $0 to $3.5B", with Chris Degnan, 2026-02-26 (self-reported).
[^fildes07]: Fildes and Goodwin, "Against your better judgment?", Interfaces, 2007 (abstract; forecasting in general, not sales).
[^revspire]: Revspire, "Pipeline hygiene: rules, weekly checklist and metrics", updated 2026-10-27.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
