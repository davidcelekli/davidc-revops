---
type: Funnel Area
title: "Billing"
description: "Billing, for the test wiki."
status: stable
generated: { by: "agent/bench", at: "2026-12-01T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: part_of, to: /stages/contract-to-cash.md }
---

# Billing

## Summary

About badges.[^operator]

## Scope

About badges.[^operator]

## Operator view

About badges.[^operator]

## What good looks like by segment

About badges.[^operator]

## Practices

About badges.[^operator]

## Metrics

About badges.[^operator]

## Failure modes

- [Uncounted](../failure-modes/uncounted.md)

## Auditor questions

- **BIL-Q01** Who counts the badges before an invoice goes out?
  - Listen for: [Uncounted](../failure-modes/uncounted.md)
  - Follow-up: ask to see the last one.
- **BIL-Q02** How old is the oldest open badge dispute?
  - Listen for: [Uncounted](../failure-modes/uncounted.md)
  - Follow-up: ask to see the last one.
- **BIL-Q03** Where is the badge price kept?
  - Listen for: [Uncounted](../failure-modes/uncounted.md)
  - Follow-up: ask to see the last one.
- **BIL-Q04** How is badge usage metered?
  - Ask if: [Usage-based](../segments/usage-based.md)
  - Listen for: [Uncounted](../failure-modes/uncounted.md)
  - Follow-up: ask to see the last one.
- **BIL-Q05** Who may cancel a badge?
  - Listen for: [Uncounted](../failure-modes/uncounted.md)
  - Follow-up: ask to see the last one.

## Maturity rubric

- **0 None:** Nobody counts.
- **1 Informal:** Someone counts.
- **2 Written:** There is a list.
- **3 Enforced:** Billing checks it.
- **4 Managed:** The count is reviewed monthly.

## Handoffs

- **BIL-H01** to finance: the badge count.

## Evidence gaps

None known.

[^operator]: Operator interview, anonymised.
