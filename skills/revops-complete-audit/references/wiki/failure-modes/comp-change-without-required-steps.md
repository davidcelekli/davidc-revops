---
type: Failure Mode
title: "Comp plan changed without the required steps"
description: "A commission plan or its targets are changed, or issued late, without the works-council agreement, employee consent, signed written plan or timing that the law in each seller's country requires."
status: draft
tags: [planning, compensation, legal]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
sources:
  - { id: betrvg, resource: /sources/betrvg-87-codetermination.md }
  - { id: bag84, resource: /sources/bag-1-abr-57-82-commission.md }
  - { id: bag20, resource: /sources/bag-8-azr-149-20-target-agreement.md }
  - { id: bag25, resource: /sources/bag-10-azr-57-24-late-targets.md }
  - { id: bw613, resource: /sources/bw-7-613-unilateral-change.md }
  - { id: wor27, resource: /sources/wor-27-consent-right.md }
  - { id: stoof, resource: /sources/hr-2008-stoof-mammoet.md }
  - { id: cass98, resource: /sources/cass-soc-1998-95-40275-commission.md }
  - { id: cass11, resource: /sources/cass-soc-2011-08-44977-objectives.md }
  - { id: l2312, resource: /sources/code-travail-l2312-8-cse.md }
  - { id: era96, resource: /sources/uk-era-1996-written-particulars.md }
  - { id: era25, resource: /sources/uk-era-2025-s28-restricted-variations.md }
  - { id: ca2751, resource: /sources/ca-labor-code-2751.md }
  - { id: ny191, resource: /sources/ny-labor-law-191-commission.md }
  - { id: eupt, resource: /sources/eu-pay-transparency-directive-2023-970.md }
  - { id: asc340, resource: /sources/asc-340-40-contract-costs.md }
  - { id: a16zcomp, resource: /sources/a16z-sales-comp-2015.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: cass24, resource: /sources/cass-soc-2024-22-22709-objectives.md }
  - { id: jensen, resource: /sources/jensen-v-ibm-2006.md }
  - { id: fessler, resource: /sources/fessler-v-ibm-2020.md }
  - { id: niksun, resource: /sources/hills-v-niksun-2016.md }
  - { id: cichelli, resource: /sources/cichelli-worldatwork-midyear-change-2022.md }
  - { id: glcomp, resource: /sources/gitlab-sales-comp-plan-fy21.md }
  - { id: kpn, resource: /sources/kpn-works-council-2009-target-threshold.md }
  - { id: civ, resource: /sources/captivateiq-incentive-comp-2026.md }
  - { id: hbs09, resource: /sources/hbs-breisig-2009-performance-pay-agreements.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/gtm-planning-quotas.md }
  - { rel: signalled_by, to: /metrics/signed-plan-acknowledgement-rate.md }
  - { rel: fix_verified_by, to: /metrics/signed-plan-acknowledgement-rate.md }
  - { rel: causes, to: /failure-modes/comp-pays-wrong-behaviour.md }
---

# Comp plan changed without the required steps

## What happens

Most comp guidance assumes a plan change is an announcement. In many countries it isn't. A new plan goes out in January, or targets arrive in March, and the company finds afterwards that a works council had to agree, that sellers' contracts fixed the old formula, or that a signed written plan was required. The change can then be void, unenforceable, or a damages claim. This is not legal advice: the rules below say what to check, and employment counsel in each country decides.

- **Germany:** where a works council exists, it co-determines pay structure, including introducing and changing remuneration methods, and a conciliation board decides if the two sides can't agree.[^betrvg] For a commission scheme paid in points per deal, setting the points per deal is co-determined.[^bag84] Failing to agree targets the contract requires, or setting them too late to motivate, gives sellers a claim for damages; in one case targets came after about three quarters of the period.[^bag20][^bag25]
- **Netherlands:** changing a remuneration system needs the works council's consent (works councils are mandatory from 50 workers), and a decision without consent or court permission can be void.[^wor27] Without a written change clause, a seller need not accept a change unless the proposal is reasonable and acceptance can reasonably be required; with a clause, the employer needs a weighty interest.[^stoof][^bw613]
- **France:** a contractual mode of pay, such as a commission scale, can't be changed without the seller's agreement, even if the employer says the new one is better.[^cass98] Objectives the contract leaves to the employer can be reset if achievable and communicated at the start of the period.[^cass11] Whether the works council (CSE) must be consulted first is a question for counsel.[^l2312]
- **United Kingdom:** the method of calculating pay is a written particular, and a change must be notified in writing within a month.[^era96] A 2025 act makes dismissal for refusing a change to a pay measure automatically unfair once in force; its commencement was not confirmed in December 2026.[^era25]
- **United States:** California requires a written commission contract stating how commissions are computed and paid, a signed copy and a signed receipt; when a plan lapses, its terms are presumed to continue.[^ca2751] New York requires the terms in writing, signed by both sides and kept three years.[^ny191]
- **European Union:** variable pay counts as pay under the pay transparency directive; pay-setting criteria must be accessible, objective and gender-neutral, and national laws were due by 7 June 2026.[^eupt]

## Signal

- The plan or quotas are issued after the plan year starts, or changed during it.[^bag25][^cass11]
- Sellers in several countries are on one plan, and nobody can say which needed works-council agreement or individual consent.[^betrvg][^wor27][^cass98]
- California or New York sellers have no signed copy of the current plan.[^ca2751][^ny191]
- The plan's criteria (quota method, accelerators, territory assignment) aren't written down where sellers can read them.[^eupt]

## How to check

Ask PLN-Q18. List sellers by country (and US state); for each, check whether the change needed works-council agreement or consent, individual agreement, a signed written plan, or targets issued at the period start, and whether the files show it was done. Measure the [Signed plan acknowledgement rate](../metrics/signed-plan-acknowledgement-rate.md). revops-quota-capacity lists these steps by country when the roster has a country column and the comp plan describes the change.

## Fix

- **Start the change calendar from the country with the longest process,** not from the plan year: works-council negotiation in Germany or consent in the Netherlands has a timeline the employer doesn't control.[^betrvg][^wor27]
- **Separate what changes:** a change to the formula, weighting or rates is a structure change; resetting targets the contract leaves to the employer is not, if they are achievable and issued at the period start.[^cass98][^cass11]
- **Issue targets at the start of the period,** every period.[^bag25][^cass11] In France, objectives the employer sets alone and doesn't communicate at the start of the period cost the maximum variable pay.[^cass24]
- **Make the plan, the presentation and what managers say match.** IBM's discretion clauses defeated contract and wage claims, but plan slides that promised uncapped earnings let sellers' fraud claims go ahead; see [the IBM case](../cases/public-ibm-uncapped-commissions.md).[^jensen][^fessler]
- **Write down why each discretionary decision was made.** An English court substituted its own commission split when the employer, despite an absolute-discretion clause, gave no evidence of how it decided.[^niksun]
- **In Germany, write the change rules into the works agreement.** An analysis of 156 German works agreements on performance pay found 23 commission and bonus schemes, 15 of them for sales or field staff; most allow targets to change mid-year by mutual agreement, measure the old targets pro rata, and send disputes to a joint committee.[^hbs09]
- **To change a plan mid-year, end it and start a new one:** pay the old plan pro rata to the change date, launch a partial-year plan, collect new signatures, and never apply the new plan to past results.[^cichelli] GitLab's archived plan made signing the participant schedule a condition of taking part and set a 90-day appeal window with a 45-day decision.[^glcomp]
- **Get the paperwork right:** signed plans and receipts where required, written particulars updated within a month in the UK, criteria published for EU sellers.[^ca2751][^ny191][^era96][^eupt]
- **Bring in accounting before changing when commissions are earned,** since that decides which are capitalised and over what period.[^asc340]
- **Avoid mid-year changes altogether** where possible: they cost trust as well as legal risk.[^a16zcomp]
- Owner: the compensation analyst or head of sales operations, with HR and employment counsel in each country.
- Common snag: one global plan document with no record of which countries' steps were done.[^unsourced]
- Common snag: assuming every change needs works-council consent. A Dutch appeal court, in summary proceedings, held that the works council had not shown that raising one sales target's threshold from 75% to 85% changed the pay system, so it had no consent right; the collective agreement's separate duty to discuss targets with the council first did not give it one.[^kpn]
- Common snag: changes reach sellers late. In a vendor survey only 12% of companies could put a plan change in place within two weeks.[^civ]

## How to verify the fix

For each country with sellers, the record shows the required step and its date before the plan's effective date; the [Signed plan acknowledgement rate](../metrics/signed-plan-acknowledgement-rate.md) is 100% where a signature is required; targets are dated on or before the period start.

## What good looks like

- A country-by-country checklist runs with the plan calendar, owned by one person.[^unsourced]
- Structure changes are agreed with works councils or sellers before the effective date; target resets are issued at the period start.[^betrvg][^wor27][^cass98][^cass11]
- Every seller who must sign has signed the current plan.[^ca2751][^ny191]
- Plan criteria are written, accessible and gender-neutral for EU sellers.[^eupt]
- **By company type:** a single-country US company mostly needs signed plans in states that require them;[^ca2751][^ny191] a company with sellers in Germany, the Netherlands or France plans ahead for works councils and consent.[^betrvg][^wor27][^cass98]

## Varies by segment

The rules depend on where sellers work, not on segment or pricing model. Companies under 50 workers in the Netherlands have no mandatory works council, and EU gap reporting starts at 100 workers.[^wor27][^eupt]

[^betrvg]: German Works Constitution Act, section 87, gesetze-im-internet.de, read 2026-12-18.
[^bag84]: Federal Labour Court, 13 March 1984, 1 ABR 57/82, as quoted in later decisions.
[^bag20]: Federal Labour Court, 17 December 2020, 8 AZR 149/20.
[^bag25]: Federal Labour Court, 19 February 2025, 10 AZR 57/24.
[^bw613]: Dutch Civil Code, article 7:613, wetten.overheid.nl, version of 2026-12-09.
[^wor27]: Dutch Works Councils Act, article 27, wetten.overheid.nl, version of 2023-02-18.
[^stoof]: Dutch Supreme Court, 11 July 2008, ECLI:NL:HR:2008:BD1847.
[^cass98]: French Court of Cassation, social chamber, 28 January 1998, no. 95-40.275.
[^cass11]: French Court of Cassation, social chamber, 2 March 2011, no. 08-44.977.
[^l2312]: French Labour Code, article L2312-8, Legifrance.
[^era96]: UK Employment Rights Act 1996, sections 1 and 4.
[^era25]: UK Employment Rights Act 2025, section 28.
[^ca2751]: California Labor Code, section 2751.
[^ny191]: New York Labor Law, section 191(1)(c).
[^eupt]: Directive (EU) 2023/970 on pay transparency, 2023-05-17.
[^asc340]: FASB, ASU 2014-09, ASC 340-40.
[^a16zcomp]: a16z, "Sales compensation: beware you get what you ask for", 2015-07-23.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^cass24]: French Court of Cassation, social chamber, 31 January 2024, no. 22-22.709.
[^jensen]: Jensen v. IBM, 454 F.3d 382 (4th Cir. 2006).
[^fessler]: Fessler v. IBM, 959 F.3d 146 (4th Cir. 2020).
[^niksun]: Hills v Niksun Inc [2016] EWCA Civ 115.
[^cichelli]: Cichelli, WorldatWork Workspan Daily, 2022-02-24 (practitioner).
[^glcomp]: GitLab, fiscal 2021 sales compensation plan, archived handbook, 2021.
[^kpn]: The Hague Court of Appeal, 30 June 2009, ECLI:NL:GHSGR:2009:BJ1417.
[^civ]: CaptivateIQ, state of incentive compensation survey, 2026-05-19 (vendor).
[^hbs09]: Breisig, "Leistung und Erfolg als Basis für Entgelte", Hans-Böckler-Stiftung, 2009.
