---
type: Failure Mode
title: "Decks built by hand"
description: "All-hands, QBR and board decks are rebuilt each time from exports and spreadsheets instead of from a standing dashboard, so numbers drift between decks and preparation eats days."
status: stable
tags: [reporting, operations]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: sequoia, resource: /sources/sequoia-board-deck.md }
  - { id: battery23, resource: /sources/battery-dashboards-board-2023.md }
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: a16zmore, resource: /sources/a16z-16-more-metrics-2015.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: sacks, resource: /sources/sacks-board-meeting-2021.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: dbtsl, resource: /sources/dbt-semantic-layer-docs.md }
  - { id: hyesware, resource: /sources/firstround-yesware-transparency-2015.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /connective/reporting-dashboards.md }
  - { rel: occurs_in, to: /connective/operating-cadences.md }
  - { rel: causes, to: /failure-modes/conflicting-metric-definitions.md, note: "each hand rebuild re-derives the formula" }
  - { rel: signalled_by, to: /metrics/metric-definition-coverage.md, note: "deck metrics with no dictionary entry" }
  - { rel: fix_verified_by, to: /metrics/metric-definition-coverage.md }
---

# Decks built by hand

## What happens

Before each all-hands, quarterly review or board meeting, someone exports CRM reports to
spreadsheets, fixes them by hand and pastes charts into slides. Each deck derives its numbers again,
so the board, the all-hands and the weekly dashboard can show different values, and the work starts
late.[^unsourced] One venture firm advises the opposite: reuse the weekly management reports for the
board rather than building new ones.[^sequoia] Moving data between systems by hand is also a named
cause of revenue leakage in one research firm's framing.[^mgi]

## Signal

- Deck numbers can't be traced to a saved report, dashboard component or dictionary entry, against
  one public company's rule that every KPI names its source and formula.[^gitlabkpi]
- Two decks for the same quarter show different values for the same metric.[^unsourced]
- The KPI pack changes shape from quarter to quarter, where one investor asks for the same standard
  pack every time.[^sacks]

## How to check

Ask RPT-Q06. Pick three numbers from the last board deck and ask where each came from. If the
answer is "a spreadsheet", ask who built it and whether the same spreadsheet fed the all-hands
deck. Check deck metrics against the dictionary with
[metric definition coverage](../metrics/metric-definition-coverage.md).

## Fix

- **One standing dashboard:** build all-hands and board reporting from a dashboard fed by the reports
  teams use weekly. In one operator's company RevOps built both decks from a dedicated all-hands and
  board dashboard in the CRM.[^operator] Use the
  [board and all-hands deck outline](../templates/board-and-all-hands-deck-outline.md) and a
  [dashboard spec](../templates/dashboard-spec.md) for it.
- **Every number defined once:** each deck number comes from a named component and the definition in
  the metric dictionary;[^gitlabkpi] a shared metric layer lets every tool query the same definition.[^dbtsl]
- **Same pack every quarter:** send the standard KPI pack, and the spreadsheet behind it, with the deck.[^sacks][^kboard]
- **No cumulative charts:** show period values, since revenue and bookings should never be charted
  cumulatively.[^a16zmore]
- **Owner and snag:** RevOps builds the dashboard and finance reconciles revenue, cash and retention
  before the board deck goes out; finance data that isn't in the CRM should be loaded, not typed.
  This split is the wiki's reasoning.[^unsourced]

## How to verify the fix

Each number in the next board deck traces to a dashboard component and a dictionary entry,[^gitlabkpi]
and the all-hands and board decks agree on every shared metric.

## What good looks like

- A single all-hands and board dashboard exists.[^operator]
- Board materials reuse weekly management reports.[^sequoia]
- Weekly dashboards look forward and quarterly board slides look back,[^battery23] yet both read the
  same underlying reports.[^sequoia]
- The all-hands shows the board's numbers within a week of the meeting.[^hyesware]
- **By company type:** An early-stage board can take a memo built from the same reports instead of
  slides.[^sequoia] A public company reviews about ten KPIs at each quarterly board meeting, each with
  a written source and formula.[^gitlabkpi]

## Varies by segment

Worse where revenue sits outside the CRM, such as usage-based companies whose consumption lives in
billing or product systems; see [Reporting and dashboards](../connective/reporting-dashboards.md).

[^sequoia]: Schreier, "Preparing a board deck", Sequoia, undated.
[^battery23]: Battery Ventures, "Must-have dashboards and board slides for Series B companies", 2023.
[^gitlabkpi]: GitLab Handbook, "Company KPIs", modified 2026-09-24.
[^a16zmore]: a16z, "16 more startup metrics", 2015-09-23.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^sacks]: Sacks, "The SaaS board meeting", 2021-03-04.
[^kboard]: Kellogg, "The first three slides of a SaaS board deck", Kellblog, 2020-05-10.
[^dbtsl]: dbt Labs, "dbt Semantic Layer" documentation, 2026-09-29 (vendor documentation).
[^hyesware]: First Round Review, Yesware on radical transparency, 2015-06-29.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
