---
type: Source
title: "Your customer health score is probably astrology: here's how to test it"
description: "Malek Damiri (RevOps lead), HackerNoon, 27 Oct 2026"
status: stable
tags: [source, deep-research]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
resource: https://hackernoon.com/your-customer-health-score-is-probably-astrology-heres-how-to-test-it
x-revops-published: "2026-10-27"
x-revops-read: "2026-12-11"
x-revops-evidence: practitioner
x-revops-licence: "All rights reserved; summarised only"
---

# Your customer health score is probably astrology: here's how to test it

## What it is

Practitioner method for validating health scores, with simulated data.

## What it supports

- Test scores with point-in-time snapshots labelled by churn within 90 days, not today's score against past churn
- AUC of roughly 0.7 or more is useful for churn; 0.5 is a coin flip
- In the simulated example the health score had AUC 0.556, below usage trend at 0.643 and a one-line usage-drop rule at 0.589
- Ticket count scored 0.434, pointing the wrong way

## Limits and bias

Simulated data; method only
