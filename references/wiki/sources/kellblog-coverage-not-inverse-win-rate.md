---
type: Source
title: "Kellblog: target pipeline coverage is not the inverse of win rate"
description: "A former software chief executive on why coverage targets shouldn't be set as one divided by win rate (June 2024)."
status: stable
tags: [source, pipeline]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-10T00:00:00Z" }
resource: https://www.kellblog.com/target-pipeline-coverage-is-not-the-inverse-of-win-rate/
x-revops-published: "2024-06-09"
x-revops-read: "2026-12-10"
x-revops-evidence: practitioner
x-revops-licence: "All rights reserved; summarised only"
---

# Kellblog: target pipeline coverage is not the inverse of win rate

## What it is

A blog post by Dave Kellogg.

## What it supports

- Setting coverage as one divided by win rate is flawed: win rate is defined in different ways, leaves out deals that slip, and is measured at the wrong moment for planning.
- He uses pipeline conversion from a fixed point in the quarter instead: new recurring revenue closed, divided by the pipeline open in week 3, averaged over past quarters. His example: 34% conversion implies about 2.9 times coverage.
- 3 times is the common rule of thumb. His last company hit plan at about 2.5 times.
- A rule of thumb: win a third, lose a third, slip a third.
- Inverting win rate is wrong due to definitional ambiguity, excluded slips and timing
- Cited benchmark: win rate falling 23% to 19% moved implied coverage from 4.3x to 5.3x
- Proposes week-3 pipeline conversion (new ARR / week-3 pipeline); 9-quarter average 34% implies about 2.86x coverage
- Author's last company consistently hit plan with 2.5x coverage
- Rule of thumb: about a third of deals won, a third lost, a third slipped

## Limits and bias

- One company's data and one person's view.
