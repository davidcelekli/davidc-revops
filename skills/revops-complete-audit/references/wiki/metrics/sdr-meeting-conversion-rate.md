---
type: Metric
title: "SDR meeting conversion rate"
description: "Share of meetings held by SDRs that the account executive accepts as a qualified opportunity."
status: stable
tags: [sdr, handoff]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.marketing-demand.sdr_meeting_conversion_rate
x-revops-synonyms: ["meeting-to-opportunity conversion"]
x-revops-hint: "Cohort by the date the meeting was held; no-shows leave the denominator and are reported separately, and meetings still inside the AE acceptance window are left out."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: started_in_period, grain: meeting, excludes: [no_shows, items_inside_window], splits: [owner, reason], direction: higher_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridge, resource: /sources/bridge-group-sdr-2025.md }
  - { id: gitsdr, resource: /sources/gitlab-sales-development-handbook.md }
  - { id: vis, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: piper, resource: /sources/salesforce-piper-2026.md }
  - { id: dbx10, resource: /sources/saastr-databricks-gabrisko-top10-2026.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
  - { id: tunguz, resource: /sources/tunguz-vercel-lead-agent-2025.md }
x-revops-relations:
  - { rel: measures, to: /areas/sdr-bdr.md }
  - { rel: input_to, to: /metrics/pipeline-per-sdr.md }
  - { rel: leading_indicator_of, to: /metrics/pipeline-coverage.md, note: "falling conversion shrinks next quarter's pipeline (reasoning; needs a source)" }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# SDR meeting conversion rate

## Definition

Of the meetings SDRs held in a period, the share that the account executive accepted as a qualified opportunity. Surveys call these "stage 0 held" and "stage 1 converted".[^bridge]

## Formula

- Numerator: SDR-held meetings in the cohort that the AE accepted as an opportunity within the acceptance window.
- Denominator: SDR-held meetings in the cohort (exclude no-shows, which are reported separately).
- Cohort: by the date the meeting was held.
- Excluded: meetings still inside the acceptance window.

## When and how it is measured

Weekly per SDR and per AE, with rejection reasons. One public company gives AEs 8 working hours to accept and has managers judge accepted opportunities through pipeline progression.[^gitsdr] Human and AI-booked meetings are measured on the same definition, as Vercel did when it held its agent's conversion against the human team.[^tunguz]

## Benchmarks

No source found publishes measured meeting-to-opportunity conversion with a stated definition. The rows below are proxies, and several measure a different step.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B companies, mostly SaaS (derived from median quotas) | 10 meetings held or 6 converted implies about 60% (derived from quotas, not actuals) | 2025, 351 companies | [^bridge] | survey |
| Early-stage sellers (one practitioner's ramp example) | About 50% of first meetings progress to a second meeting in month 2 | 2022, opinion | [^kazanjy] | practitioner |
| Agency client data | SQL to opportunity median 38.4% (different stage definitions) | 2026, vendor | [^vis] | vendor |
| Same | MQL to SQL 18.7% with documented BDR-to-AE handoff criteria vs 11.2% without (correlation) | 2026, vendor | [^vis] | vendor |
| Rippling (earlier step: outreach to conversion) | Human-led outbound 3–7%, programmatic 0.5–1% | undated talk, one company | [^rippling] | practitioner |
| Databricks (earlier step: outbound response) | Personalised outbound response rose from 1–2% to 6–10% | 2026 talk, one company | [^dbx10] | practitioner |
| Founder-led outbound (earlier step: positive response) | About 5–7% mature; 2–3% sometimes; 8–15% when the founder sends it | 2024, one practitioner's clients | [^abel] | practitioner |
| Qualified's Piper at Salesforce | Converts at 6%, denominator not defined | 2026, vendor | [^piper] | vendor |

## What good looks like

- A written definition of a qualified meeting exists, and the AE accepts or rejects each one within a deadline (8 working hours at one public company).[^gitsdr]
- Documented handoff criteria are in place; they correlate with higher conversion in one dataset.[^vis]
- SDR credit depends on conversion, not meetings held alone.[^bridge]
- **By company type:** introductory-meeting models set higher meeting quotas (16 a month) than fully qualified models (9), implying lower conversion;[^bridge] AI-booked meetings are judged on the human definition.[^tunguz]

## Pitfalls

- AEs who never reject make the rate look perfect; check opportunities closed lost as unqualified soon after.[^unsourced]
- Vendor conversion figures often lack a denominator.[^piper]
- Mixing steps: outreach-to-response, response-to-meeting and meeting-to-opportunity rates aren't comparable.[^rippling][^abel]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^bridge]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06 (survey of 351 companies).
[^gitsdr]: GitLab Handbook, "Sales development", modified 2026-12-01.
[^vis]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (vendor client data).
[^rippling]: SaaStr, Rippling's growth tactics at scale, undated.
[^piper]: Salesforce, "Agentic presales with Qualified's Piper", 2026-07-29 (vendor).
[^dbx10]: SaaStr, Databricks CRO Ron Gabrisko, top 10 learnings, 2026-11-28 (practitioner).
[^abel]: Lenny's Podcast, Jen Abel, founder-led sales, 2024-11-24 (practitioner, client work).
[^kazanjy]: Lenny's Podcast, Pete Kazanjy, "Founder-led sales", 2022-12-15 (practitioner).
[^tunguz]: Tunguz, "Vercel's AI sales agents", 2025-11-30 (self-reported).
