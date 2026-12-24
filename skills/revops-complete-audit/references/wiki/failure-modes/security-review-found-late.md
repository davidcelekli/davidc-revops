---
type: Failure Mode
title: "Security review found late"
description: "The buyer's security, privacy or vendor review is discovered after the commercial terms are agreed, so a deal the forecast counted as closing slips by weeks."
status: stable
tags: [procurement, security, pipeline]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
  - { id: gitassure, resource: /sources/gitlab-customer-assurance.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: phsales, resource: /sources/posthog-sales-handbook.md }
  - { id: sfcat, resource: /sources/salesloft-forecast-categories.md }
  - { id: sig, resource: /sources/sig-2025.md }
  - { id: caiq, resource: /sources/csa-caiq.md }
  - { id: pocus, resource: /sources/pocus-poyar-pls-2023.md }
  - { id: forr24, resource: /sources/forrester-state-business-buying-2024.md }
  - { id: forr26, resource: /sources/forrester-state-business-buying-2026.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: blq2, resource: /sources/fool-blackline-q2-2026-call.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/procurement-security-review.md }
  - { rel: occurs_in, to: /connective/pipeline-management.md }
  - { rel: signalled_by, to: /metrics/security-review-cycle-time.md }
  - { rel: signalled_by, to: /metrics/close-date-push-rate.md }
  - { rel: fix_verified_by, to: /metrics/security-review-cycle-time.md }
  - { rel: fix_verified_by, to: /metrics/commit-slip-rate.md }
  - { rel: causes, to: /failure-modes/stale-pipeline.md }
---

# Security review found late

## What happens

The rep agrees price and terms with the business buyer. Then the buyer's procurement team sends a security questionnaire, asks for a SOC 2 report (an independent auditor's report on the seller's security controls) and a data-processing agreement, and opens a vendor review.[^operator] Nobody planned for it, so the close date moves, committed deals slip out of the quarter, and repeated pushes feed stale pipeline.[^unsourced]

**Root causes.** The rep plans only to the business buyer's yes, but buying groups are large: about 13 people on average, and procurement is a decision-maker 53% of the time (public summaries of Forrester surveys).[^forr24][^forr26] 91% of purchases stall at some point, and the buyer's own purchasing process is the third most common reason.[^forr24] Qualification has no question about security review, so the security team learns of the deal when the questionnaire lands.[^operator]

**The delay is not small.** At one public company's own buying process, security review starts only after the supplier completes the questionnaire, which often takes one to two weeks; the security, compliance and privacy reviews then take 4–14 days each.[^gitproc] Standard questionnaires are long: the full SIG has 1,936 questions and SIG Lite 128; CAIQ v4 has 261.[^sig][^caiq] One consultant says, from her client work, that procurement can add three to four months to an enterprise deal.[^abel] On its Q2 2026 call, [BlackLine](../cases/public-blackline-security-review-slips.md)'s management said about $8 million of deals expected to close in the quarter slipped as buyers ran longer evaluations that brought in security, risk, compliance and IT staff, alongside spending reviews and build-versus-buy assessments; it did not split the figure by cause or say when in each deal the reviews began.[^blq2] Its CEO put the lengthening of enterprise cycles from these combined causes at about 40–45 days, as an approximate figure.[^blq2]

## Signal

- Questionnaires arrive after the deal is in commit, and late-quarter pushes give "security review" or "legal" as the reason.[^unsourced]
- The security or trust team hears about a deal for the first time when a questionnaire lands, with a deadline of days.[^unsourced]
- Deals expected to close slipping, with buyers' security, risk or compliance review among the reasons, while enterprise cycles lengthen; BlackLine reported both in Q2 2026.[^blq2]

## How to check

- Ask PSC-Q03 and PSC-Q04 on the [procurement, security and compliance review](../areas/procurement-security-review.md) page.
- Pull the last two quarters' deals that had a security review and compare the request date with the date the deal entered commit; a request after commit is a late find. Compare [security review cycle time](../metrics/security-review-cycle-time.md) and [close-date push rate](../metrics/close-date-push-rate.md) for deals with and without a review.

## Fix

- **Ask in qualification** whether the buyer will run a security review, needs a custom data-processing or master agreement, or handles health data, as one product-led company's checklist does.[^phsales] Ask how the buyer's purchasing works for a contract this size, and who signs.[^operator][^abel]
- **Put the review in the close plan** (or mutual action plan, a dated plan agreed with the buyer), with security, privacy, legal, vendor onboarding and signature steps. One vendor says a deal should not be in commit until the buyer understands the purchase process and a mutual action plan is under way;[^sfcat] one public company requires a written close plan at its proposal stage.[^gitstages]
- **Count security as part of the technical win,** so the buyer's security stakeholders agree the solution fits early.[^gitwin]
- **Send the trust pack first.** A trust centre with the SOC 2 report and a penetration-test summary, and sellers pointed to self-service material before they ask the security team.[^gitassure] One buyer says uploading a SOC 2 report and an ISO 27001 certificate speeds approval.[^gitproc]
- **Keep a library of answers** to SIG, CAIQ and past custom questionnaires, so most answers are reused.[^unsourced] BlackLine's response to its slipped deals included prepared answers for sales teams to the new security and governance questions.[^blq2]
- Owner: sales leadership for the qualification and close-plan rules; RevOps for fields and validation; the security or trust team for the answer library.[^unsourced]
- Common snag: the qualification question is answered "unknown" and never revisited. Make review status a required field before the late stages.[^unsourced] See [stage requirements that aren't enforced](unenforced-stage-requirements.md).

## How to verify the fix

- More reviews are requested before commit, [security review cycle time](../metrics/security-review-cycle-time.md) falls, and [commit slip rate](../metrics/commit-slip-rate.md) falls for deals with a review.[^unsourced]

## What good looks like

- Every opportunity above the segment's size floor records at qualification whether a security review, DPA or master agreement is expected.[^phsales]
- No deal enters commit without a close plan that includes the buyer's security and procurement steps.[^sfcat][^gitstages]
- A trust centre gives the SOC 2 report and standard documents without a call to the security team.[^gitassure]

## Varies by segment

- **Enterprise, complex deals and sensitive data:** reviews are near certain and long; plan them from discovery.[^gitproc][^phsales]
- **Mid-market:** shorter reviews, often answered from the trust centre alone.[^unsourced]
- **SMB and product-led:** usually no review, but when a self-serve account grows, procurement and legal steps appear and need a person.[^pocus]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitproc]: GitLab Handbook, "Procurement", modified 2026-11-04.
[^gitassure]: GitLab Handbook, "Customer assurance activities", modified 2026-11-04.
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^gitstages]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^phsales]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^sfcat]: Salesloft, "Defining sales forecast categories", 2021-12-20.
[^sig]: Shared Assessments, "What's new in the 2025 SIG", 2024-10-31.
[^caiq]: Cloud Security Alliance, "What is CAIQ?", 2021-09-01.
[^pocus]: Pocus, "Product-led sales AMA with Kyle Poyar", 2023-02-20.
[^forr24]: Forrester, "The State Of Business Buying, 2024", blog summary, 2024-12-04 (survey).
[^forr26]: Forrester, "The State Of Business Buying" 2026, blog summary, 2026-01-21 (survey).
[^abel]: Jen Abel on Lenny's Podcast, "The ultimate guide to founder-led sales", 2024-11-24 (practitioner, self-reported).
[^blq2]: The Motley Fool, "BlackLine (BL) Q2 2026 Earnings Call Transcript", 2026-08-11 (management commentary).
