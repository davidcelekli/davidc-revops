---
type: Case Study
title: "Public case: GitLab's published rules for leads of departed owners and ramping SDRs (2023–2025)"
description: "GitLab's public handbook sets where every lead goes when its owner leaves, and how much of the lead flow a new SDR gets each month of ramp; a published practice, not a reported failure."
status: draft
tags: [case, public, routing, lead-lifecycle]
x-revops-case-profile: { ownership: public, era: 2023 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: gitllc, resource: /sources/gitlab-handbook-lead-lifecycle.md }
  - { id: mr120463, resource: /sources/gitlab-mr-sdr-routing-levels-2023.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/unassigned-leads.md }
  - { rel: illustrates, to: /failure-modes/uneven-lead-distribution.md }
  - { rel: illustrates, to: /metrics/unassigned-lead-rate.md }
  - { rel: illustrates, to: /connective/lead-lifecycle.md }
---

# Public case: GitLab's published rules for leads of departed owners and ramping SDRs (2023–2025)

This is a public case, read in GitLab's public handbook and one merged change to it. It shows rules the company wrote to prevent two routing failures; it does not report that the failures happened or what the rules achieved.

## Situation

GitLab routes inbound leads to sales development reps (SDRs and BDRs) through a routing tool, with a round robin pool by region.[^gitllc][^mr120463] Its handbook is public, and changes to it are made through merge requests that carry a reason.[^mr120463]

## What was wrong

- The handbook gives the risk its offboarding rules address: leads owned by inactive users in Salesforce.[^gitllc]
- For new SDRs, the reason given for the February 2023 change was only that routing levels should match a new ramp schedule.[^mr120463] Before it, an SDR went from no leads to half the lead share in month 2 and the full share from month 3.[^mr120463]

## What changed

- When a lead owner leaves or changes role, every lead is reassigned by its status: untouched, inquiry, recycled, disqualified and ineligible leads go to the matching queue; qualifying or qualified leads go to an inactive-user queue.[^gitllc]
- Accepted leads, and MQLs from before 1 February 2023, are set to Recycle with the reason No Response. MQLs from 1 February 2023 on go to the assigned BDR if the account is being actively worked, and otherwise back into the regional round robin.[^gitllc]
- New SDRs now get no leads in month 0, half the lead share in month 1 on a quarter of quota, the full share from month 2 on half quota, and full quota from month 4. A start on or after the third Monday counts that month as month 0, and managers check key metrics before the last step.[^mr120463]

## Results

Neither source reports results: no unassigned-lead counts, response times or rep outcomes before or after.[^gitllc][^mr120463]

## Lessons

- A departure is a routing event: write down, by lead status, where each of the leaver's leads goes, so none sit with an inactive owner.[^gitllc]
- Treat lead share as a setting that changes with ramp month, and set it month by month alongside quota (GitLab's lead share runs ahead of quota).[^mr120463]
- **Check to apply:** count open leads owned by deactivated users or people who changed role in the last 90 days; then, for reps hired in the last six months, compare leads received per month with the written ramp schedule.
- **Evidence boundary:** the company's own published rules with one-line reasons. They show what good practice looks like at one company, not that GitLab had the failures or that the rules fixed them.

## How it transfers

- **What carries over:** Write down, by lead status, where each lead goes when its owner leaves or changes role, and tie a new SDR's lead share to the ramp schedule and quota month by month.[^gitllc][^mr120463]
- **What was specific to this case:** GitLab routes inbound leads through a routing tool with regional round robin pools and publishes these rules in a public handbook changed by merge requests; the sources report no results.[^gitllc][^mr120463]
- **For a smaller or differently priced company:** With two or three SDRs and no routing tool, run the 90-day check by hand: filter open leads by owner against the list of current users, and reassign any held by a leaver to a named person the same week. A product-led company should apply the same rule to product-qualified leads and trial accounts, not only to form fills.

[^gitllc]: GitLab Handbook, "Lead Lifecycle Management", 2025-09-18.
[^mr120463]: GitLab, "SDR Lead Routing Levels Update" (handbook merge request 120463), 2023-02-27.
