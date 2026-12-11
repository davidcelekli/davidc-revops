---
type: Failure Mode
title: "Reviews without actions"
description: "Hygiene reviews, lookbacks and QBRs end in discussion, not in CRM changes or owned commitments, so the same problems return."
status: stable
tags: [operations]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: pn, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: p9rhythm, resource: /sources/pointnine-rhythm-of-the-fight-2019.md }
  - { id: frgtm, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: rog06, resource: /sources/rogelberg-meetings-jap-2006.md }
  - { id: rogmit, resource: /sources/rogelberg-scott-kello-mitsmr-2007.md }
  - { id: perlow, resource: /sources/perlow-hadley-eun-meeting-madness-2017.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: sequoia, resource: /sources/sequoia-board-deck.md }
  - { id: revops, resource: /sources/revops-coop-state-2025.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/operating-cadences.md }
  - { rel: causes, to: /failure-modes/stale-pipeline.md, note: "hygiene fixes agreed but not made" }
  - { rel: signalled_by, to: /metrics/crm-update-cutoff-compliance.md, note: "the same exceptions still open at the cutoff week after week" }
  - { rel: fix_verified_by, to: /metrics/crm-update-cutoff-compliance.md, note: "fewer repeat exceptions at the cutoff" }
---

# Reviews without actions

## What happens

Revenue meetings run on schedule, but nothing they agree is recorded or checked. Hygiene exceptions
aren't fixed in the CRM; the month-end lookback and the QBR recap results and end without owners or
dates, so the same deals, gaps and lessons come up again.[^operator] Research on meetings in
general finds effectiveness, more than count, relates to job attitudes,[^rog06][^rogmit] and 71% of
182 senior managers called meetings unproductive.[^perlow]

## Signal

- The same deals appear on exception reports week after week, so [CRM update cutoff compliance](../metrics/crm-update-cutoff-compliance.md) stays low.[^unsourced]
- Meetings have no written output, or notes without an owner or due date.[^operator]
- No meeting opens by reviewing the previous meeting's actions.[^operator][^pn]
- QBR decks spend most of their time on last quarter's results, little on lessons or next steps.[^operator]
- Leaders' forecast calls are spoken but not stored, so nobody can later be held to them.[^ktri][^operator]

## How to check

- Ask CAD-Q04 and CAD-Q07 on [Operating cadences](../connective/operating-cadences.md).
- Test the rule that every exception is closed by a CRM change before the forecast call: take last
  week's exceptions and count how many were changed in time.[^operator]
- Ask for last quarter's QBR commitments and their status. If no list exists, the failure is
  confirmed.[^operator]

## Fix

- Every meeting ends with written actions, each with one owner and a due date: a CRM task for deal
  fixes, a tracked ticket for process changes.[^operator] First Round's monthly review ends in an
  action plan; Point Nine's quarterly planning in written goals with owners.[^frgtm][^p9rhythm]
- Open each meeting with the previous meeting's actions, as Point Nine's weekly review does against
  last week's commitments;[^pn] open each QBR with last quarter's commitments.[^operator]
- Record each forecast call as a submission so it can be compared with results.[^operator][^ktri]
- Give QBRs more time for lessons and plans than for recapping results.[^operator]
- Owner: the meeting's chair for actions; RevOps for tracking, and for turning repeat exceptions into
  validation rules (inference).[^unsourced]
- Common snag: too many actions. Keep each meeting to a few, so they get done.[^operator]

## How to verify the fix

Each QBR's commitments list shows a status for every item, and fewer deals sit on the same exception
report several weeks running (inference). A completion rate for actions (share done by their due
date) is this wiki's suggestion; no source or metric page measures it yet.[^unsourced]

## What good looks like

- Every meeting in the operating calendar produces a written list of owned, dated actions.[^operator]
- Each meeting starts with the previous one's open actions.[^pn][^operator]
- Board and QBR material reuses existing reports, leaving time to decide rather than assemble.[^sequoia]
- **By company type:** where data problems hurt execution even when data is called good enough (71% in one practitioner survey), recurring data issues need a named owner.[^revops]

## Varies by segment

Most costly where many teams depend on each other's actions, such as hybrid motions and
services-heavy companies (inference).[^unsourced] Point Nine warns startups to keep the cadence going
when busy, since that is when it matters most.[^p9rhythm]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^pn]: DeHart, "Sales forecasts and pipeline reviews", Point Nine, 2020-12.
[^p9rhythm]: Wolfe, "The rhythm of the fight: why a startup needs cadence", Point Nine, 2019-08-30.
[^frgtm]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^rog06]: Rogelberg et al., "'Not another meeting!' Are meeting time demands related to employee well-being?", Journal of Applied Psychology, 2006. Two employee surveys (N=676, N=304).
[^rogmit]: Rogelberg, Scott and Kello, "The science and fiction of meetings", MIT Sloan Management Review, 2007-01.
[^perlow]: Perlow, Hadley and Eun, "Stop the meeting madness", Harvard Business Review, 2017-07. Survey of 182 senior managers.
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^sequoia]: Schreier, "Preparing a board deck", Sequoia, undated.
[^revops]: RevOps Co-op, "The 2025 state of RevOps survey", 2025.
