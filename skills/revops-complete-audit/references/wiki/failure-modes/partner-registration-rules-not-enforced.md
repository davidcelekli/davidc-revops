---
type: Failure Mode
title: "Partner registration rules not enforced"
description: "Partner credit and discounts are paid on registrations that expired, came second, were filed after the deal was already in the pipeline, or don't exist, because nobody checks the programme's own rules at booking."
status: draft
tags: [partners, deal-desk, sales]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitw, resource: /sources/gitlab-channel-working-with-gitlab.md }
  - { id: gitops, resource: /sources/gitlab-channel-operations.md }
  - { id: sem, resource: /sources/semgrep-deal-registration-rules.md }
  - { id: nf, resource: /sources/nightfall-deal-registration-terms.md }
  - { id: msft, resource: /sources/microsoft-partner-center-register-deals.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/deal-desk.md }
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: causes, to: /failure-modes/pipeline-credit-disputed.md }
  - { rel: signalled_by, to: /metrics/partner-credit-coverage.md }
  - { rel: signalled_by, to: /metrics/registration-conflict-rate.md }
  - { rel: fix_verified_by, to: /metrics/partner-credit-coverage.md }
---

# Partner registration rules not enforced

## What happens

Programmes publish rules: a protection term from approval with a limited extension,[^gitw] one sourced registration per opportunity and the discount following it,[^gitops] no registration for deals already in the vendor's pipeline,[^sem] first registering partner only and no tenders after publication.[^nf] When nothing checks them at booking, credit and discount follow whoever asked, and disputes surface at payout.[^unsourced]

## Signal

Partner discounts on deals with no linked registration; two partners claiming one account; renewals credited to a new partner with no customer instruction.[^unsourced]

## How to check

Ask DDK-Q12. Join last quarter's partner-credited wins to their registrations and count those with no approved registration active on the booking date, in the programme's time zone.[^msft]

## Fix

Check registration status, term and conflicts at approval and again at booking; write the programme's rules (term start, extensions, time zone, tender rule) into one config; list exceptions for approval.[^unsourced] Owner: deal desk with partner operations.

## How to verify the fix

Partner credit coverage reaches 100% of won partner-credited deals, and registration conflicts are resolved at approval.

## What good looks like

- Every partner discount and sourced credit traces to an approved, active registration.[^gitops]
- Conflicts are found when the second registration arrives, not at payout.[^unsourced]

## Varies by segment

Matters most in channel-heavy and marketplace motions, and where cloud co-sell programmes add their own registration rules.[^msft]

[^gitw]: GitLab Handbook, channel partners: working with GitLab (company programme).
[^gitops]: GitLab Handbook, channel operations (company programme).
[^sem]: Semgrep, deal registration program rules (company programme).
[^nf]: Nightfall AI, deal registration terms (company programme).
[^msft]: Microsoft Partner Center, register deals (company programme).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
