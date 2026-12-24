---
type: Case Study
title: "Public case: Siebel misses its quarter on contracts left unsigned in the final days (2005)"
description: "Siebel Systems warned in April 2005 that first quarter revenue would fall well short, because deals slipped in the quarter's last days and some contracts couldn't be finalised."
status: draft
tags: [case, public, forecasting, sales]
x-revops-case-profile: { size: enterprise, offering: software-platform, industry: "CRM software", ownership: public, era: 2005 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: siebel, resource: /sources/siebel-q1-2005-computerworld.md }
  - { id: progress, resource: /sources/progress-q4-fy2026-preliminary.md }
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/forecast-bias.md }
  - { rel: illustrates, to: /connective/revenue-forecasting.md }
  - { rel: illustrates, to: /metrics/signed-paper-coverage.md }
  - { rel: illustrates, to: /metrics/commit-slip-rate.md }
---

# Public case: Siebel misses its quarter on contracts left unsigned in the final days (2005)

This is a public case, read in a trade-press report of the company's preliminary results. The figures are as reported at the time.

## Situation

Siebel Systems sold customer relationship management software, mostly as large license deals that closed at the end of the quarter. In April 2005 it announced preliminary first quarter results.[^siebel]

## What was wrong

- Revenue was expected at $297–300 million, against an analyst consensus of about $337.5 million.[^siebel]
- Siebel put the shortfall down to deals slipping in the quarter's final days: it was unable to finalise some contracts it had been working on.[^siebel]

## What changed

The report covers the warning only. It doesn't describe a change to how deals were forecast.[^siebel]

## Results

The gap between the expected and the reported quarter was about $40 million, roughly 12% of consensus.[^siebel] The same pattern still recurs: in December 2026 Progress Software put a revenue shortfall down to late-quarter slippage into the next fiscal year and a lower than expected close rate.[^progress]

## Lessons

- A deal is not closed until the paper is signed. A published stage model treats a verbal yes as the stage before closed won, and closed won as a signed order form.[^gitstages]
- A forecast built on contracts expected to sign in the last days carries risk that the forecast call should name deal by deal, with the evidence for each signature date.[^siebel]
- **Check to apply:** for every commit deal closing in the last two weeks of the period, list the paper still to be signed, who signs it and the buyer's latest words on timing.
- **Evidence boundary:** a news report of a warning. It doesn't say how Siebel inspected deals, only that the contracts weren't finalised in time.

## How it transfers

- **What carries over:** A deal is not closed until the paper is signed, so commit deals due to sign in the last days of a quarter need evidence for each signature date.[^siebel][^gitstages]
- **What was specific to this case:** Siebel sold CRM software mostly as large license deals that closed at quarter end, and the contracts it could not finalise left expected revenue about $40 million under analysts' consensus.[^siebel]
- **For a smaller or differently priced company:** List each deal forecast to sign in the last two weeks with its unsigned documents and signer; a company with monthly or self-serve contracts should instead track the share of each month's bookings that signs in the last three days.

[^siebel]: Computerworld, "Update: Siebel quarterly results come up short", 2005-04-05 (news report).
[^progress]: Progress Software, preliminary fourth quarter fiscal 2026 results, 2026-12-17 (company release, read as reposted).
[^gitstages]: GitLab Handbook, go-to-market resources, stage definitions (read 2026-12-22).
