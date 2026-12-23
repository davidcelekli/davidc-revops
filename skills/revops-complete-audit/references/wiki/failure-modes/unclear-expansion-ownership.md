---
type: Failure Mode
title: "Unclear ownership of expansion"
description: "Nobody has decided whether sales or customer success owns upsell, cross-sell and renewal at existing customers, so expansion is missed, fought over or paid twice."
status: stable
tags: [customer-success, expansion, renewals, compensation]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: cz23, resource: /sources/churnzero-cs-leadership-2023.md }
  - { id: cz25, resource: /sources/churnzero-revenue-leadership-2025.md }
  - { id: gsindex, resource: /sources/gainsight-cs-index-2023.md }
  - { id: tsia, resource: /sources/tsia-renewal-ownership-2020.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: waw, resource: /sources/worldatwork-plug-the-leak-2026.md }
  - { id: a16zcomp, resource: /sources/a16z-usage-based-comp-2024.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: berner, resource: /sources/firstround-berner-cs-2024.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
  - { id: lemkinvp, resource: /sources/saastr-vp-cs-quotas.md }
  - { id: tunguzcomp, resource: /sources/tunguz-csm-comp-2015.md }
x-revops-relations:
  - { rel: signalled_by, to: /metrics/expansion-headroom.md, note: "headroom on accounts nobody is working" }
  - { rel: occurs_in, to: /areas/customer-success.md }
  - { rel: occurs_in, to: /areas/renewals-expansion.md }
  - { rel: signalled_by, to: /metrics/lead-reassignment-rate.md, note: "expansion leads moved between sales and CS" }
  - { rel: fix_verified_by, to: /metrics/opportunity-win-rate.md, note: "expansion win rate, cut by opportunity type and owner" }
  - { rel: fix_verified_by, to: /metrics/net-revenue-retention.md, note: "reported by owner" }
  - { rel: causes, to: /failure-modes/owned-account-leads-misrouted.md }
---

# Unclear ownership of expansion

## What happens

A customer asks for more seats, a new product or a bigger commitment. Sales thinks it is theirs
because it is new revenue; the CSM thinks it is theirs because it is their account. Either both chase
it or each assumes the other will, and credit disputes take management time.[^unsourced]

There is no single right owner, and surveys disagree. In one vendor survey CS owned renewals at 48%
of companies and expansion at 43%;[^cz23] a later survey by the same vendor found most respondents say
CS owns renewals while sales or account management focus on expansion.[^cz25] Another vendor survey
found CS owned renewals at 42% of companies, account management at 33% and sales at 15%.[^gsindex] A
research body's quick poll found renewal specialists most common, at 52%.[^tsia] What fails is leaving
it undecided. The rule for who owns renewals lives on [Renewals and expansion](../areas/renewals-expansion.md).

## Signal

- Expansion opportunities that change owner after creation, or two owners claiming credit; see [Lead reassignment rate](../metrics/lead-reassignment-rate.md).
- Upsell leads from existing customers routed to new-business sellers; see [Leads at owned accounts misrouted](owned-account-leads-misrouted.md).
- A pay plan that rewards sellers for new bookings while they also own renewals, with no consequence for churn; one consultancy describes such a case alongside years of rising churn.[^waw]

## How to check

- Ask CSM-Q08 and CSM-Q09 on the [Customer success](../areas/customer-success.md) page.
- Compare the written rules of engagement, if any, with who owns last quarter's expansion opportunities.

## Fix

- **Write the lanes down.** Common models:
  - CS owns renewal, upsell and expansion; sales owns only net-new logos. The operator ran this, with CSM check-ins uncovering new needs.[^operator]
  - A customer success team owns renewals, upsell and cross-sell next to separate sales teams for new customers, as one public company described.[^datadog]
  - CS owns renewal and adoption; account managers or sales own expansion.[^cz25][^gsindex]
  - Renewal specialists own renewals; expansion goes to sales or account management.[^tsia]
- **Pay for the lane.** Compensation follows the real owner. One practitioner pays CS on renewal %, expansion % and adoption rather than explicit renewal quotas, unless CS actually runs renewals.[^berner] Another measures CS on retention and revenue from managed customers, bonus on retention first and expansion second, with gross retention of 80–90% as the floor.[^lemkin13][^lemkinvp] Practice disagrees: one company's CSM bonus put about 80% on non-revenue items such as adoption and value delivered.[^tunguzcomp] Under usage pricing, pay at the stages where people change the outcome.[^a16zcomp]
- **Route by account.** Leads at customer accounts go to the account owner; see [Leads at owned accounts misrouted](owned-account-leads-misrouted.md).
- **Owner:** the CRO or CEO decides; RevOps writes the rule into routing and opportunity types.[^unsourced]
- **Common snag:** the rule is written but routing and pay plans are not updated, so behaviour doesn't change.[^unsourced]

## How to verify the fix

Expansion opportunities keep their first owner, and expansion win rate and
[net revenue retention](../metrics/net-revenue-retention.md) are reported by owner and hold or
improve. Expansion should convert clearly above new business: 45% against 19% in one benchmark.[^ebsta]

## What good looks like

- A one-page rule of engagement names the owner of renewal, upsell, cross-sell and net-new, with edge cases; the operator's companies kept such clear lanes.[^operator]
- Whoever owns renewals carries some consequence for churn in their pay.[^waw]
- Small companies often give CS the renewal; larger ones more often add renewal teams or account managers.[^cz23]

## Varies by segment

- **Usage-based and hybrid pricing:** expansion is often consumption growth, not an opportunity; lanes cover who acts on a commitment upgrade.[^a16zcomp]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^cz23]: ChurnZero, "2023 customer success leadership study", 2023-10 (vendor).
[^cz25]: ChurnZero, "2025 customer revenue leadership study", 2025-10 (vendor).
[^gsindex]: Gainsight, "Highlights from the Customer Success Index 2023", 2023-10-19 (vendor).
[^tsia]: Johnson, "Who should own renewals inside your org?", TSIA, updated 2020-09-15.
[^datadog]: Datadog, Form S-1 registration statement, 2019-08.
[^waw]: Corish and Parrinello, "Plug the leak", WorldatWork Workspan Daily, 2026-04.
[^a16zcomp]: Regan and Morrissey, "Usage-based sales compensation", Andreessen Horowitz, 2024-02.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025.
[^berner]: First Round Review, In Depth, "A customer success masterclass" with Stephanie Berner, 2024-02-01.
[^lemkin13]: Lemkin, "Customer success managers: hire early and no squishy goals", SaaStr, c. 2013.
[^lemkinvp]: Lemkin, "What quotas should my VP of Customer Success and VP of Product have?", SaaStr, undated.
[^tunguzcomp]: Tunguz, "Customer success compensation", 2015-06-11 (one company's plan).
