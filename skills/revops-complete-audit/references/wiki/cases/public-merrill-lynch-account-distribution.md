---
type: Case Study
title: "Public case: Merrill Lynch account distributions that rewarded past success (2012)"
description: "A US appeals court let black brokers challenge, as a class, Merrill Lynch's rule of handing departing brokers' accounts to the brokers with the best records; the case settled for $160 million with changes to account distribution."
status: draft
tags: [case, public, routing, lead-lifecycle]
x-revops-case-profile: { size: enterprise, industry: "securities brokerage", era: 2012 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: mcr, resource: /sources/mcreynolds-v-merrill-lynch-2012.md }
  - { id: chc, resource: /sources/clearinghouse-mcreynolds-merrill-settlement.md }
  - { id: nbc, resource: /sources/nbc-merrill-160m-settlement-2013.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/uneven-lead-distribution.md }
  - { rel: illustrates, to: /metrics/lead-distribution-balance.md }
  - { rel: illustrates, to: /connective/lead-lifecycle.md }
---

# Public case: Merrill Lynch account distributions that rewarded past success (2012)

This is a public case, read in a US appeals court opinion, a case database summary and a news report. It concerns accounts reassigned when a broker left, not inbound leads, and the court made no finding of discrimination.

## Situation

Merrill Lynch had about 15,000 brokers in 600 branch offices, overseen by 135 Complex Directors.[^mcr] When a broker left, the client accounts were handed to other brokers in the same branch, who competed for them.[^mcr] About 700 black brokers, current and former, sued in 2005, saying the firm's policies left them with lower pay.[^mcr][^nbc]

## What was wrong

- The company set the rules for the competition: brokers won accounts on their record of revenue generated and of clients retained, and local managers could add criteria of their own.[^mcr]
- Brokers formed their own teams, and a new team member was credited with part of the team's existing revenue, which counted towards winning distributions.[^mcr]
- Accounts won fed the broker's performance evaluation, and so pay and promotion.[^mcr]
- The plaintiffs argued this made a cycle: brokers kept out of good teams produced less revenue, won fewer accounts, and did worse in each later round.[^mcr] The suit alleged that lucrative accounts were diverted to white brokers.[^nbc]

## What changed

- On 24 February 2012 the Seventh Circuit reversed the refusal to certify a class, so the effect of the two company-wide policies could be decided once for all 700 brokers. It said it was not suggesting there was discrimination or that the policies had a racial effect.[^mcr]
- Merrill Lynch agreed in August 2013 to settle for $160 million.[^nbc] The court approved the settlement on 6 December 2013; its programmatic relief included changes to the distribution of accounts, coaching for African American advisors and a business development fund, for three years.[^chc]

## Results

The settlement fund was $160 million, with $25 million set aside for extraordinary claims.[^chc] No source read here says what the new distribution rules were or whether the gap in pay closed.[^chc]

## Lessons

- A rule that hands new demand to whoever did best last time compounds early differences, so later comparisons between reps partly measure the allocation, not the rep. That is the cycle the plaintiffs described and the court thought worth testing class-wide.[^mcr]
- Allocation rules set centrally, with local discretion on top, are still the company's rules: the court treated them as company-wide practices open to challenge.[^mcr]
- **Check to apply:** for every distribution of accounts or leads in the last year, list who received what, the rule used and the score that won; compare shares by rep tenure, team and demographic group, and test whether last period's allocation predicts this period's performance ranking.
- **Evidence boundary:** the court ruled only on class certification and found no discrimination; the settlement summary says account distribution changed but not how. Reassigned accounts are not inbound leads, though the distribution rule works the same way.

## How it transfers

- **What carries over:** A rule that gives new accounts to whoever did best last time compounds early differences, so test whether last period's allocation predicts this period's ranking.[^mcr]
- **What was specific to this case:** Merrill Lynch had about 15,000 brokers in 600 branches, reassigned departing brokers' accounts under company criteria that local managers could add to, and settled a class action for $160 million.[^mcr][^chc]
- **For a smaller or differently priced company:** List, in a team of five to twenty reps, every account or lead handed out in the last year with the rule and score used, and compare shares by tenure and team; the same compounding can show within a few quarters.

[^mcr]: US Court of Appeals for the Seventh Circuit, "McReynolds v. Merrill Lynch, Pierce, Fenner & Smith, Inc.", No. 11-3639, 2012-02-24.
[^chc]: Civil Rights Litigation Clearinghouse, "McReynolds v. Merrill Lynch & Co." case summary, 2018-03-18 (latest listed update).
[^nbc]: NBC News, "Merrill Lynch agrees to settle racial bias suit for $160 million", 2013-08-28 (news report).
