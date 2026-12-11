---
type: Failure Mode
title: "Undocumented CRM fields"
description: "CRM fields are added on request with no written meaning, allowed values, owner or user, so people fill them in differently, reports disagree and nobody dares remove anything."
status: stable
tags: [data-model, operations]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: validity, resource: /sources/validity-crm-data-2024.md }
  - { id: rcoop25, resource: /sources/revops-coop-state-2025.md }
  - { id: gartner, resource: /sources/gartner-forecast-confidence-2020.md }
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: gitmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: trailheadval, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: trailheaddq, resource: /sources/trailhead-data-quality-assess.md }
  - { id: redman, resource: /sources/redman-mitsmr-data-quality-2017.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/data-model.md }
  - { rel: occurs_in, to: /connective/systems.md }
  - { rel: signalled_by, to: /metrics/stage-field-completeness.md }
  - { rel: fix_verified_by, to: /metrics/metric-definition-coverage.md }
  - { rel: causes, to: /failure-modes/conflicting-metric-definitions.md }
---

# Undocumented CRM fields

## What happens

Fields get added whenever someone asks, and nobody writes down what each means, what values are
allowed, who fills it in, or which reports use it. Then:

- Teams fill in fields differently, so reports built on them disagree. See
  [Conflicting metric definitions](conflicting-metric-definitions.md). Gartner named missing
  data-quality standards as one cause of poor CRM data.[^gartner]
- Nobody removes a field or automation, in case something depends on it. Old automations then
  behave unexpectedly, which a RevOps survey names among common data problems.[^rcoop25]
- Nobody owns the data, so errors are corrected downstream again and again instead of where they
  are created.[^redman]

## Signal

- Many custom fields that are rarely filled in, or fields with similar names ("Segment",
  "Segment 2").[^unsourced]
- People ask RevOps what a field means, or two teams' reports show different numbers.
- No list of fields, or one nobody has updated in a long time.

## How to check

Ask DMO-Q08 and DMO-Q09 on [Data model](../connective/data-model.md). Then:

- List the fields each business use (each key report, automation and handoff) needs, as Trailhead
  suggests as the first step of a data-quality check.[^trailheaddq]
- For those fields, check whether each has a definition, allowed values and an owner.
- Measure completeness (share of blanks) and age (last modified) for each.[^trailheaddq]

## Fix

- **Create a data dictionary** for key fields, starting from the
  [GTM data dictionary](../templates/gtm-data-dictionary.md) template. The operator's company kept
  one.[^operator]
- **Mark each field's control level:** hard block (stage entry and exit), warning (analytics), or
  report only.[^operator] Record the rules in the
  [validation rule catalogue](../templates/validation-rule-catalogue.md), with one scenario per rule
  and a coded message on the field.[^trailheadval]
- **Put field and automation changes through change control,** with the dictionary entry in the
  same change. GitLab requires a change ticket for production automations.[^gitmops]
- **Keep metric definitions apart** from field definitions, each naming its source and owner, as
  GitLab does for its KPIs.[^gitlabkpi]
- **Name an owner in the business** for data quality, not IT.[^redman]
- Common snag: the dictionary is written once and never updated. In our reasoning, the fix is to
  make updating it part of every field change, and to hide unused fields for a period before
  deleting them.[^unsourced]

## How to verify the fix

[Metric definition coverage](../metrics/metric-definition-coverage.md) rises; key fields all have
dictionary entries and owners; [Stage field completeness](../metrics/stage-field-completeness.md)
rises for the fields that matter.

## What good looks like

- A data dictionary exists and covers every field used in reports or automations.[^operator]
- Each field has an owner and a control level: hard block, warning or report.[^operator]
- Field and automation changes go through change control.[^gitmops]
- Someone is named as responsible for CRM data quality; in one vendor survey 55% of admins had no full-time person for it.[^validity]
- **By company type:** a public company under audit controls puts field and automation changes through change control.[^gitmops] See below for other segments.

## Varies by segment

In our reasoning, it is worse in companies with many teams, acquisitions or several CRM admins over
the years. Early-stage companies feel it less but build it in fast, and need only a short list of
key fields; sensitive-data companies also mark which fields hold personal data.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^validity]: Validity, "The state of CRM data management in 2024", 2024-05. Vendor survey.
[^rcoop25]: RevOps Co-op with Openprise, "The 2025 state of RevOps survey", 2025.
[^gartner]: Gartner, "Gartner says less than 50% of sales leaders and sellers have high confidence in forecasting accuracy", press release, 2020-02-12.
[^gitlabkpi]: GitLab Handbook, "Company KPIs", modified 2026-09-24.
[^gitmops]: GitLab Handbook, "Marketing operations" (automation change management), modified 2026-11-04.
[^trailheadval]: Salesforce Trailhead, "Validation rule best practices", undated.
[^trailheaddq]: Salesforce Trailhead, "Assess the quality of data", undated. Vendor documentation.
[^redman]: Redman, "Seizing opportunity in data quality", MIT Sloan Management Review, 2017-11-27.
