---
type: Case Study
title: "Public case: GitLab narrows and qualifies its win rate in its public handbook (2019–2021)"
description: "GitLab's public handbook narrowed its win rate to sales-assisted deals, added a separate close rate, and warned that recent win rates read high; a services team later wrote down its own win rate."
status: draft
tags: [case, public, pipeline, reporting]
x-revops-case-profile: { era: 2019 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: gl25811, resource: /sources/gitlab-mr-win-rate-sales-assisted-2019.md }
  - { id: gl33634, resource: /sources/gitlab-mr-close-rate-2019.md }
  - { id: gl49711, resource: /sources/gitlab-mr-win-rate-explanation-2020.md }
  - { id: gl93503, resource: /sources/gitlab-mr-ps-win-rate-2021.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/undefined-win-rate.md }
  - { rel: illustrates, to: /metrics/opportunity-win-rate.md }
  - { rel: illustrates, to: /metrics/metric-definition-coverage.md }
  - { rel: illustrates, to: /connective/reporting-dashboards.md }
---

# Public case: GitLab narrows and qualifies its win rate in its public handbook (2019–2021)

This is a public case, read in merged changes to GitLab's public handbook. Each change is dated and shows the wording before and after. Only one of the four changes changed the win rate definition itself, only one gives a written reason beyond its title, and none says how far the reported number moved.

## Situation

GitLab publishes its company handbook, including the definitions of its sales measures, and changes it through merge requests. In mid-2019 its sales page defined win rate as closed won opportunities against all closed opportunities, won and lost, in a period, with a target of over 30%.[^gl25811]

## What was wrong

- The earlier definition counted every closed opportunity, whether or not sales was involved.[^gl25811]
- A rate measured against opportunities created needed its own name, to keep it apart from win rate.[^gl33634]
- Measured by period on closed deals only, the rate read high for recent months, because wins close faster than losses.[^gl49711]
- In 2021 the professional services team needed a quarterly win rate and wrote down its own rules, tracking it outside the CRM because its managers lacked the control they needed there.[^gl93503]

## What changed

- July 2019: both counts were limited to sales-assisted opportunities; the 30% target stayed.[^gl25811]
- October 2019: a close rate was added beside win rate, with closed won, sales-assisted opportunities measured against those created in the period, and a dashboard showing both was being built.[^gl33634]
- May 2020: a note under the definition warned that recent periods overstate the rate and that older periods better show the actual win rate.[^gl49711]
- November 2021: the professional services team wrote down its own win rate, closed won over closed won plus closed lost, set from the linked CRM opportunity's status but tracked in scoping issues.[^gl93503]

## Results

As of May 2020 the sales page held two named rates, win rate and close rate, and a written warning about reading recent periods.[^gl33634][^gl49711] The changes don't report the rate before and after, so the effect on the number isn't known.[^gl25811][^gl49711]

## Lessons

- A win rate needs its population (which deals count), its denominator (closed or created) and its timing (period or cohort) written down. GitLab had to fix each of these in turn.[^gl25811][^gl33634][^gl49711]
- A rate counted on deals closed in a period favours recent wins; a cohort view, or a warning like GitLab's, avoids a false rise.[^gl49711]
- A team-level rate for a different population is fine when, as here, its population and formula are written down; the risk is a rate kept outside the CRM that nobody else can reproduce.[^gl93503]
- **Check to apply:** recompute last quarter's win rate three ways (all closed deals, sales-assisted closed deals, and the cohort of deals created two quarters earlier) and ask which one each dashboard shows.
- **Evidence boundary:** the merge requests show the definitions and their dates. They don't show the reported rates, the internal discussion behind most changes, or whether decisions changed as a result.

## How it transfers

- **What carries over:** A win rate needs its population, its denominator and its timing written down, and a period view of closed deals reads high for recent months because wins close faster than losses.[^gl25811][^gl33634][^gl49711]
- **What was specific to this case:** GitLab keeps its sales definitions in a public handbook and changes them through dated merge requests, so each change is visible; it limited win rate to sales-assisted deals, and its services team kept its own rate outside the CRM.[^gl25811][^gl93503]
- **For a smaller or differently priced company:** Write the win rate formula on the dashboard itself and recompute it from the CRM for one quarter; a company with few deals should use a cohort of deals created at least one sales cycle ago, because a handful of recent wins moves a period rate a lot.

[^gl25811]: GitLab, handbook merge request 25811, "Add clarity to win rate", 2019-07-11.
[^gl33634]: GitLab, handbook merge request 33634, "Adding Close Rate - to differentiate from Win Rate", 2019-10-29.
[^gl49711]: GitLab, handbook merge request 49711, "Explain why recent win rate is high", 2020-05-13.
[^gl93503]: GitLab, handbook merge request 93503, "adds win rate calculation", 2021-11-23.
