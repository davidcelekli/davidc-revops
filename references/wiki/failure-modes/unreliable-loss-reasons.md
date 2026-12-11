---
type: Failure Mode
title: "Loss reasons nobody can learn from"
description: "Loss reasons are a single picklist chosen by the rep, often naming an outcome, with no detail and no buyer feedback, so win/loss analysis repeats the reps' view."
status: stable
tags: [pipeline, sales]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: clozd, resource: /sources/clozd-crm-loss-reasons.md }
  - { id: cv, resource: /sources/corporate-visions-win-loss-feedback.md }
  - { id: fwl, resource: /sources/forrester-win-loss-buyer-feedback-2025.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: clozdg, resource: /sources/clozd-win-loss-guide.md }
  - { id: cvg, resource: /sources/corporate-visions-win-loss-guide.md }
  - { id: klue, resource: /sources/klue-win-loss-program.md }
  - { id: jolt, resource: /sources/hbr-dixon-mckenna-indecision-2022.md }
  - { id: dixonpod, resource: /sources/lenny-dixon-jolt-2024.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: crayon, resource: /sources/crayon-state-of-ci-2025.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: signalled_by, to: /metrics/loss-reason-quality.md }
  - { rel: fix_verified_by, to: /metrics/loss-reason-quality.md }
---

# Loss reasons nobody can learn from

## What happens

Reps pick "price" or "went with a competitor" to close the record. The reason names an outcome, not a cause, so analysis says the company loses on price and product, pricing and training act on that. Win/loss vendors find CRM reasons matched the buyer's account only 15% of the time, and that 44% named an outcome rather than a cause; the competitor recorded was wrong in nearly 7 of 10 lost deals in one sample.[^clozd] The biggest cause is often hidden: 40–60% of deals end in no decision, split in one analysis between status-quo preference (44%) and buyer indecision (56%).[^jolt][^dixonpod]

## Signal

- Most losses coded to a few broad reasons, or "other".[^clozd]
- No "no decision" reason, and no detail text.[^cv]
- No buyer interviews or surveys.[^fwl]
- Competitor field blank on competitive losses; 44% of teams in one vendor survey can't see competitors in the CRM.[^crayon]

## How to check

Ask PIP-Q07, PIP-Q08 and PIP-Q17. Measure loss reason quality, interview a handful of lost buyers, and compare.[^fwl][^cvg]

## Fix

- Split the picklist into cause-level reasons, with "no decision" as its own reason, and allow more than one reason per loss.[^clozd][^cv]
- Require the competitor on competitive losses, and written detail on large losses.[^gitlab]
- Build each reason from the rep's notes and call transcripts, then categorise it, as one operator did; some companies now run agents over calls and email to find causes such as never reaching the economic buyer.[^operator][^grosser]
- Ask buyers within 30 days, through a neutral party: human interviews for strategic deals, AI-led interviews or surveys for the rest. Interviews get 15–30% acceptance against 3–5% for surveys.[^cvg][^klue][^clozdg]
- When an interview disagrees, keep the rep's reason and add a buyer-confirmed one, so the truth rate can be tracked.[^cvg]
- Review results each quarter with product, marketing and sales.[^unsourced]
- Owner: RevOps or product marketing.
- Common snag: buyers who agree to interviews differ from those who don't.[^unsourced]

## How to verify the fix

Loss reason quality rises, and the truth rate between buyer and CRM reasons improves.[^cvg]

## What good looks like

- Reasons are cause-level, with few losses coded "other".[^clozd]
- Rep and buyer reasons are both kept.[^cvg]

## Varies by segment

Enterprise teams with few, large deals interview on most strategic losses; high-volume teams use surveys or AI-led interviews.[^klue][^clozdg] About 25–30 interviews per segment show the pattern.[^clozdg] Product-led companies also capture cancellation reasons in the product.[^unsourced]

[^clozd]: Clozd, "5 lies your CRM is telling you about your buyers", 2023-04-21 (vendor).
[^cv]: Corporate Visions, "Using customer feedback to find and fix seller blind spots", 2026-03-16 (vendor).
[^fwl]: Forrester, "Your secret weapon for your win/loss program", 2025-12-05.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^clozdg]: Kaestner, "Win-loss analysis guide", Clozd, updated 2026-08 (vendor).
[^cvg]: Rius, "How to conduct win-loss analysis", Corporate Visions, updated 2026-07-30 (vendor).
[^klue]: McQueen, "What is win-loss analysis, and how do you build a program?", Klue, 2026-07-20 (vendor).
[^jolt]: Dixon and McKenna, "Stop losing sales to customer indecision", Harvard Business Review, 2022-06-24.
[^dixonpod]: Lenny's Podcast, "The surprising truth about what closes deals", with Matt Dixon, 2024-05-30.
[^grosser]: Lenny's Podcast, "What world-class GTM looks like in 2026", with Jeanne DeWitt Grosser, 2025-11-30 (self-reported).
[^crayon]: Crayon, "2025 State of CI report", 2025 (vendor survey).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
