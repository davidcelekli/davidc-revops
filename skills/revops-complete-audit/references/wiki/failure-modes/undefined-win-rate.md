---
type: Failure Mode
title: "Win rate without a definition"
description: "Win rate is reported without saying whether it counts deals or value, where counting starts, or how no-decision deals are treated, so it can't be compared or trusted."
status: stable
tags: [pipeline, sales]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: cv, resource: /sources/corporate-visions-win-loss-feedback.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: jolt, resource: /sources/hbr-dixon-mckenna-indecision-2022.md }
  - { id: dream, resource: /sources/dreamdata-win-rate.md }
  - { id: gongwr, resource: /sources/gong-win-rate-definition.md }
  - { id: sacks, resource: /sources/sacks-pipeline-metrics-2024.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: lenny, resource: /sources/lenny-poyar-free-to-paid-2023.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gl25811, resource: /sources/gitlab-mr-win-rate-sales-assisted-2019.md }
  - { id: gl33634, resource: /sources/gitlab-mr-close-rate-2019.md }
  - { id: gl49711, resource: /sources/gitlab-mr-win-rate-explanation-2020.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: signalled_by, to: /metrics/opportunity-win-rate.md }
  - { rel: fix_verified_by, to: /metrics/opportunity-win-rate.md }
---

# Win rate without a definition

## What happens

Different reports give different win rates for the same quarter, because there is no standard definition.[^gongwr] New business, expansion and renewal are mixed, though their rates differ widely (19% against 45% in one vendor dataset).[^ebsta] Deals the buyer never decided on are recorded as lost to a competitor, or left open, so the win rate hides the biggest cause of loss: 40–60% of deals end in no decision.[^cv][^jolt] Even a common heuristic of about 20% depends on how a qualified opportunity is defined.[^sacks]

[GitLab](../cases/public-gitlab-win-rate-definition.md)'s public handbook shows a win rate being narrowed, then qualified. In July 2019 both counts were limited to sales-assisted opportunities, where before they covered every closed deal.[^gl25811] In October 2019 a separately named close rate, measured against opportunities created, was added beside win rate.[^gl33634] In May 2020 a note warned that recent periods read high, because only closed deals count and wins tend to close faster than losses.[^gl49711]

## Signal

- Two different win rates for the same period.[^gongwr]
- Renewals inside the new-business win rate.[^ebsta]
- No "no decision" reason.[^cv]
- A win rate counted on deals closed in each period reads higher for the latest periods than for older ones, as GitLab's handbook warns.[^gl49711]
- A growing share of deals marked invalid or disqualified after acceptance.[^unsourced]

## How to check

Ask PIP-Q06 and PIP-Q15. Recompute the win rate under each definition and compare.[^kderail]

## Fix

- Write one definition: starting stage, count or value, cohort or period, and no decision counted as a loss with its own reason.[^gongwr][^dream]
- Report new business, expansion and renewal separately.[^ebsta]
- Leave out only records that were never real deals (duplicates, vendor pitches, junk), through end stages that can't be used after acceptance, as GitLab's "unqualified" and "duplicate" stages work.[^gitlab][^operator]
- Keep no decision and ghosted deals in lost: dropping them moved one example from 30% to 37.5%.[^dream]
- Report a broad win rate including no-decision deals next to the narrow one; in one illustration the same deals gave 66% narrow and 4% broad.[^kderail]
- Owner: RevOps.
- Common snag: a lower but honest win rate is unpopular. Show both for a quarter.[^unsourced]

## How to verify the fix

One win rate, with a stated definition, used in every report.[^gongwr]

## What good looks like

- The written definition sits on the report itself.[^dream]
- Exclusion stages are locked after acceptance, and their use is reported.[^gitlab]
- Narrow and broad rates are reported together.[^kderail]

## Varies by segment

Same in all segments. [Product-led](../segments/plg.md) companies also keep free-to-paid conversion, measured on cohorts, apart from sales win rates.[^lenny]

[^cv]: Corporate Visions, "Using customer feedback to find and fix seller blind spots", 2026-03-16 (vendor).
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025 (vendor).
[^jolt]: Dixon and McKenna, "Stop losing sales to customer indecision", Harvard Business Review, 2022-06-24.
[^dream]: Dean, "Win rate: how to calculate and improve your B2B win rate", Dreamdata, 2026-10-30 (vendor).
[^gongwr]: Gong, win rate definition and win/loss analytics help, undated (vendor).
[^sacks]: Sacks, "The pipeline metrics that matter", 2024-10-29.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^kderail]: Kellogg, "Win rates, close rates and milestone vs. cohort analysis", Kellblog, 2017-11-09.
[^lenny]: Poyar and Rachitsky, "What is a good free-to-paid conversion rate?", Lenny's Newsletter, 2023-08-01.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^gl25811]: GitLab, handbook merge request 25811, "Add clarity to win rate", 2019-07-11.
[^gl33634]: GitLab, handbook merge request 33634, "Adding Close Rate - to differentiate from Win Rate", 2019-10-29.
[^gl49711]: GitLab, handbook merge request 49711, "Explain why recent win rate is high", 2020-05-13.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
