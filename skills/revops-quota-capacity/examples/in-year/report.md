# Quota, capacity and comp review

Plan year from 2027-01-01; last year read as 2026-01-01 to 2026-12-31. Currency USD. Read-only: nothing was changed and no plan was sent.

Lenses: scaling, sales-led, seat or subscription pricing.

## Findings

- **high** (QC-PLAN-1) the plan of record (FY2027 plan of record v1, approved 2026-12-01) needs a reforecast: bookings to date are 80% of the plan's own phasing at 2 month-ends running (the plan expects 100%); 1 planned seat(s) still empty at least 1 month(s) after the expected start (the plan expected 2 in seat by now), worth $338,178 of this year's capacity; 4 quota-role leaver(s) since plan start against 0.9 expected from the plan's attrition rate; projected year-end coverage 79% (the plan is built to reach 100% of the target). Issue it as a new named version beside the plan of record, never by overwriting it, and change quotas only through the plan's written relief rule. Metric: reforecast triggers fired = 4 (threshold any trigger: pace under 90% of planned-to-date at 2 month-ends running; a planned seat empty 1 month(s) past its expected start; leavers at 1.5x the allowance and 2+ more; projected coverage under 90%. High under 85% projected coverage [pack default]; pack defaults (the wiki's reforecast trigger matrix); Kaemingk, FP&A Trends 2025 (practitioner): give a revised plan a distinct name; Workday Adaptive Planning docs (vendor): lock a version as the budget of record).
- **medium** (QC-COMP-law_DE) Germany (5 sellers): where a works council exists it co-determines pay structure: introducing or changing a remuneration method, including its components and weighting, needs its agreement unless a statute or collective agreement already governs the matter; if they can't agree, the conciliation board decides and its ruling replaces the agreement. New tracking or dashboards that feed the plan may need agreement separately. Metric: plan change requirement = structure changed: yes; works council yes; no agreement date (threshold the required step shown in the files before the change takes effect; BetrVG §87(1) Nr. 10 and §87(2); §87(1) Nr. 6 for monitoring tools [standard]).
- **medium** (QC-COMP-law_FR) France (3 sellers): a commission formula that is part of the employment contract can't be changed without each employee's agreement, even if the new one is said to be more favourable; get it in writing for proof. Ask counsel whether the works council (CSE, 50+ employees) must be consulted first: the code names working conditions, not pay, so that is a question, not a rule. Metric: plan change requirement = structure changed: yes; formula in the contract: yes; share who agreed: 70% (threshold the required step shown in the files before the change takes effect; Cass. soc. 28.01.1998, n° 95-40.275; Code du travail L2312-8 as a question for counsel [standard]).
- **medium** (QC-COMP-law_US-CA) California (2 sellers): commission pay needs a written contract that states how commissions are computed and paid; each seller gets a signed copy and the employer keeps a signed receipt. A plan that lapses while work goes on is presumed to continue until it is superseded. Metric: plan change requirement = measured from the acknowledgements file: signed and receipted this plan version (FY2027 sales plan (invented)) by the effective date 2027-01-01: 1 of 2 (50%); by 2027-01-31: 1 of 2 (50%); not signed: Ethan Brooks (signed another version only); the comp plan's typed share, 80%, is not used (threshold the required step shown in the files before the change takes effect; Cal. Labor Code §2751 [standard]).
- **review** (QC-COMP-law_DE) Germany (5 sellers): where the contract ties variable pay to targets, set or agree them at the start of the period: targets the employer culpably never agreed, or set too late to steer the year, can in principle turn into damages claims for the lost variable pay. Metric: plan change requirement = targets communicated 2027-02-15, after the plan took effect 2027-01-01 (threshold the required step shown in the files before the change takes effect; BAG 17.12.2020, 8 AZR 149/20; BAG 19.02.2025, 10 AZR 57/24 [standard]).
- **review** (QC-COMP-law_EU) EU member states (11 sellers): commissions and bonuses are pay; the criteria used to set pay and pay progression must be easily accessible to workers and objective and gender-neutral, workers may ask for pay levels by sex, and variable pay feeds gap reporting (first reports from 150+ workers due 7 June 2027). The directive binds through national law, due by 7 June 2026: check the national law in force. Metric: plan change requirement = countries: DE, FR, NL; pay-setting criteria published to workers: no (threshold the required step shown in the files before the change takes effect; Directive (EU) 2023/970 arts. 3(1)(a), 6, 7, 9 and 34 [standard]).
- **review** (QC-COMP-law_FR) France (3 sellers): objectives the employer sets under its management power can be changed only if they are achievable and communicated to the employee at the start of the period. Metric: plan change requirement = targets communicated 2027-02-15, after the plan took effect 2027-01-01 (threshold the required step shown in the files before the change takes effect; Cass. soc. 02.03.2011, n° 08-44.977 [standard]).
- **review** (QC-COMP-law_GB) Great Britain (2 sellers): the written statement must give the method of calculating pay, and a change must be notified in writing no later than one month after it; once in force, dismissing someone for refusing a change to a pay measure, or to re-engage them on it, is automatically unfair, with a narrow financial-difficulty exception. Commencement of that section is not confirmed: re-check it. Metric: plan change requirement = structure changed: yes; the files can't show the written notice (threshold the required step shown in the files before the change takes effect; ERA 1996 ss.1(4)(a) and 4; Employment Rights Act 2025 s.28, new ERA 1996 s.104I (commencement not confirmed) [standard]).
- **review** (QC-COMP-law_accounting) Accounting (18 sellers): a commission that is an incremental cost of obtaining a contract is capitalised when expected to be recovered and amortised as the goods or services transfer (or expensed when that period is a year or less); changing what triggers a payment changes what is capitalised and over what period: involve accounting before launch. Metric: plan change requirement = structure changed: yes: payment triggers may have changed (threshold the required step shown in the files before the change takes effect; IFRS 15 paras 91-94 and 99; ASC 340-40-25-1 to 25-4 [standard]).
- **review** (QC-COMP-law_scope) Countries not covered (1 seller): the skill's table covers Germany, the Netherlands, France, Great Britain, California, New York and the EU pay transparency directive only: check local law for these sellers. Metric: plan change requirement = countries the table doesn't cover: JP (1) (threshold the required step shown in the files before the change takes effect; not covered by the skill).

## Top-down vs bottom-up

| Plan | Value | How |
|---|---|---|
| Target (top-down) | $11,500,000 | target in the settings |
| Deals needed | 185 | target / average deal size $62,020 (mean of 186 new deals last year) |
| Opportunities needed | 742 | deals / win rate; never a fixed coverage multiple |
| Capacity, gross (bottom-up) | $12,261,236 | heads as they are, known departures kept |
| Capacity, net (bottom-up) | $11,757,701 | after attrition and backfill |
| Capacity coverage | 1.02 | net capacity / target |
| Gap | -$257,701 | target - net capacity |
| Hires to close it | 0 | one AE approved at plan start adds $338,178 (starts after 3 months to hire, then ramps) |
| Quota sum | $11,700,000 | quota-role reps in seat at plan start |

Utilisation last year: 1.05 (actual credited bookings $13,055,200 / capacity re-run on the actual roster $12,448,633). One practitioner sees mature teams settle around 0.8; well below that points to slow hiring or under-use, not a capacity shortfall.

Credited bookings, attainment, productivity and capacity count new business and expansion only (the quota types in the settings). This is how the report measures output; what the comp plan pays on is listed apart.

## Reforecast triggers

Does the plan of record need a reforecast?

Plan of record: FY2027 plan of record v1, approved 2026-12-01. Year so far: 6 complete month(s), to 2027-06-30.
Credited bookings to date $4,232,000: 80% of planned-to-date $5,290,000 (the target spread by the plan's quarterly split, as given), and 74% of the model's own net capacity to date $5,722,753. The pace trigger uses planned-to-date.
Bookings in another currency this year are left out, never converted or added: €52,000 (1 rows).

| Trigger | Measured | Plan assumption | Threshold | Fired | Detail |
|---|---|---|---|---|---|
| T1 pace | $4,232,000 | $5,290,000 | below 90% of planned-to-date at each of the last 2 month-ends [pack default] | yes | 2027-05-31: $3,670,800 of $4,370,000 (84%); 2027-06-30: $4,232,000 of $5,290,000 (80%) |
| T2 seats | 1 | 2 | a planned seat still empty 1 month(s) after its expected start [pack default] | yes | AE Enterprise approved 2026-12-01: expected 2027-03-01, filled by Marta Weber from 2027-03-15; AE Enterprise approved 2027-01-01: expected 2027-04-01, still empty. The empty seats were meant to deliver $338,178 this year |
| T3 attrition | 4 | 0.88 | 1.5x the plan's allowance and at least 2 more [pack default] | yes | leavers: Lena Hartmann (AE) 2027-02-26, Camille Laurent (AE) 2027-03-31, Harry Clarke (AE) 2027-05-14, Owen Walsh (AE) 2027-06-11; expected 0.9 from the plan's yearly rate over 6.0 months; unplanned starts (backfills): Lucas Moreau (AE) 2027-05-03 |
| T4 projection | $9,063,016 | $11,500,000 | projected coverage below 90% of target [pack default] | yes | bookings to date $4,232,000 + $4,831,016 the model expects in the 6 month(s) left, from the roster as of 2027-06-30 (leavers gone, actual starts in, 1 overdue empty planned seat(s) starting 3 months from now) = 79% of the target |

When a trigger fires, reforecast the number as a new named version beside the plan of record, never by editing the plan of record. Change quotas only through the plan's written relief rule: mid-year plan changes carry legal and trust costs (see Plan change rules by country).

## Capacity by role

| Role | Segment | Heads | Ramping | Planned hires | RREs | Productivity (yearly) | Capacity net | Quota sum |
|---|---|---|---|---|---|---|---|---|
| AE | Enterprise | 2 | 0 | 2 | 2.9 | $724,250 (median of 16 ramped AEs) | $2,123,270 | $1,900,000 |
| AE | Mid-market | 14 | 0 | 0 | 13.4 | $717,400 (median of 14 ramped AEs in Mid-market) | $9,634,431 | $9,800,000 |
- Planned: 1 AE Enterprise approved 2026-12-01, starting 2027-03-01 ($395,602 each this year).
- Planned: 1 AE Enterprise approved 2027-01-01, starting 2027-04-01 ($338,178 each this year).

## Ramp and attrition

| Role | Ramp measured | Ramp used | Attrition measured | Leavers (vol / invol / promo / not stated) | Rate used |
|---|---|---|---|---|---|
| AE | not measured | 6.2-month linear [default] | 12% | 2 (1 / 1 / 0 / 0) | 12% (measured, last 12 months) |

Survey cross-checks: AE ramp 6.2 months (Bridge Group 2026), SDR ramp 3.0 months and SDR attrition 40% (Bridge Group 2025), AE attrition about 20-25% (Tunguz). Survey ramp is self-reported: the measured curve wins where it exists.

## Attainment (ramped reps, whole period)

16 reps: 75% at or above quota; median 103%, 25th-75th percentile 101%-106%, mean 104%. The top 4 of 16 reps brought 29% of credited bookings. For context: 48% of AEs at quota (Bridge Group 2026, survey); about a fifth in CRM vendor data that counts every seller.

Left out: Lucas Moreau: not in seat during the window; Marta Weber: not in seat during the window; Ruth Evans: left during the window; Tom Fischer: left during the window.

## Quota-to-OTE by segment

| Segment band | Reps | Median ratio | Band | Outside |
|---|---|---|---|---|
| Enterprise | 2 | 4.5x | 4-5x | none |
| Mid-market | 14 | 4.4x | 4-5x | none |

## Seasonality and timing

Weighted split of credited bookings by fiscal quarter: Q1 22%, Q2 25%, Q3 24%, Q4 29% (from 2 past year(s), weights [0.5, 0.3], latest first).
Plan split: Q1 22, Q2 24, Q3 24, Q4 30.

Last 14 days of each quarter: 16% of credited bookings (an even spread would be 15%).

## Comp plan audit

| Check | Role | Status | Finding | Evidence |
|---|---|---|---|---|
| credit:auto_renewal | AE | ok | automatic renewals earn no credit | credit rate 0 on automatic renewals |
| credit:step_up | AE | ok | contracted step-ups earn no credit | credit rate 0 on contracted step-ups |
| accelerators | AE | ok | accelerators up to 1.5x | 1.25x above 100%, 1.5x above 125% |
| clawback | AE | ok | clawback window 90 days | clawback days 90 |
| double_credit_measured | all | ok | 0.0% of credited bookings credited twice | no split deals |

SPIFFs:

None listed.

The draft one-pager is in comp_one_pager.md.

## Plan change rules by country

Not legal advice: this lists what the law in each seller's country requires before a plan change takes effect and what the files show, never whether the change is lawful. Confirm with employment counsel in each country.

Quota-role sellers in seat at plan start or after, by country: DE 5, FR 3, GB 2, JP 1, NL 3, US-CA 2, US-NY 2.

| Country | Sellers | What is required | What the files show | Status | Source |
|---|---|---|---|---|---|
| DE | 5 | where a works council exists it co-determines pay structure: introducing or changing a remuneration method, including its components and weighting, needs its agreement unless a statute or collective agreement already governs the matter; if they can't agree, the conciliation board decides and its ruling replaces the agreement. New tracking or dashboards that feed the plan may need agreement separately | structure changed: yes; works council yes; no agreement date | flag | BetrVG §87(1) Nr. 10 and §87(2); §87(1) Nr. 6 for monitoring tools [standard] |
| DE | 5 | where the contract ties variable pay to targets, set or agree them at the start of the period: targets the employer culpably never agreed, or set too late to steer the year, can in principle turn into damages claims for the lost variable pay | targets communicated 2027-02-15, after the plan took effect 2027-01-01 | review | BAG 17.12.2020, 8 AZR 149/20; BAG 19.02.2025, 10 AZR 57/24 [standard] |
| NL | 3 | adopting or changing a remuneration system for a group of workers needs the works council's (ondernemingsraad) consent, asked in writing with reasons, unless a collective agreement already regulates it; without consent or the cantonal court's permission the decision is void if the council invokes that in writing within a month. A group commission plan is likely such a system (an application of the text: counsel to confirm). A works council is mandatory from 50 workers | structure changed: yes; works council yes; consent 2026-12-10 | recorded | WOR art. 27(1)(c), (2)-(5) and art. 2(1) [standard] |
| NL | 3 | without a written change clause an employee is in principle not bound to accept a change to employment terms: it takes agreement, or a reasonable proposal the employee can reasonably be expected to accept (the leading ruling concerned a change of role, so applying it to pay is an extension); with a written clause the employer still needs an interest weighty enough that the employee's must yield | written change clause: yes; a weighty interest is still needed | recorded | BW 7:613; HR 11.07.2008, ECLI:NL:HR:2008:BD1847 [standard] |
| FR | 3 | a commission formula that is part of the employment contract can't be changed without each employee's agreement, even if the new one is said to be more favourable; get it in writing for proof. Ask counsel whether the works council (CSE, 50+ employees) must be consulted first: the code names working conditions, not pay, so that is a question, not a rule | structure changed: yes; formula in the contract: yes; share who agreed: 70% | flag | Cass. soc. 28.01.1998, n° 95-40.275; Code du travail L2312-8 as a question for counsel [standard] |
| FR | 3 | objectives the employer sets under its management power can be changed only if they are achievable and communicated to the employee at the start of the period | targets communicated 2027-02-15, after the plan took effect 2027-01-01 | review | Cass. soc. 02.03.2011, n° 08-44.977 [standard] |
| GB | 2 | the written statement must give the method of calculating pay, and a change must be notified in writing no later than one month after it; once in force, dismissing someone for refusing a change to a pay measure, or to re-engage them on it, is automatically unfair, with a narrow financial-difficulty exception. Commencement of that section is not confirmed: re-check it | structure changed: yes; the files can't show the written notice | review | ERA 1996 ss.1(4)(a) and 4; Employment Rights Act 2025 s.28, new ERA 1996 s.104I (commencement not confirmed) [standard] |
| US-CA | 2 | commission pay needs a written contract that states how commissions are computed and paid; each seller gets a signed copy and the employer keeps a signed receipt. A plan that lapses while work goes on is presumed to continue until it is superseded | measured from the acknowledgements file: signed and receipted this plan version (FY2027 sales plan (invented)) by the effective date 2027-01-01: 1 of 2 (50%); by 2027-01-31: 1 of 2 (50%); not signed: Ethan Brooks (signed another version only); the comp plan's typed share, 80%, is not used | flag | Cal. Labor Code §2751 [standard] |
| US-NY | 2 | a commission salesperson's terms must be in writing, signed by both the employer and the seller, and kept for at least 3 years, covering how commissions are calculated, any recoverable draw and payment on termination | measured from the acknowledgements file: signed this plan version (FY2027 sales plan (invented)) by the effective date 2027-01-01: 2 of 2 (100%); by 2027-01-31: 2 of 2 (100%) | recorded | NY Labor Law §191(1)(c) [standard] |
| EU | 11 | commissions and bonuses are pay; the criteria used to set pay and pay progression must be easily accessible to workers and objective and gender-neutral, workers may ask for pay levels by sex, and variable pay feeds gap reporting (first reports from 150+ workers due 7 June 2027). The directive binds through national law, due by 7 June 2026: check the national law in force | countries: DE, FR, NL; pay-setting criteria published to workers: no | review | Directive (EU) 2023/970 arts. 3(1)(a), 6, 7, 9 and 34 [standard] |
| JP | 1 | the skill's table covers Germany, the Netherlands, France, Great Britain, California, New York and the EU pay transparency directive only: check local law for these sellers | countries the table doesn't cover: JP (1) | review | not covered by the skill |
| all | 18 | a commission that is an incremental cost of obtaining a contract is capitalised when expected to be recovered and amortised as the goods or services transfer (or expensed when that period is a year or less); changing what triggers a payment changes what is capitalised and over what period: involve accounting before launch | structure changed: yes: payment triggers may have changed | review | IFRS 15 paras 91-94 and 99; ASC 340-40-25-1 to 25-4 [standard] |

## Signed plan acknowledgements

Measured from the acknowledgements file (acknowledgements.csv) against the plan version in force, FY2027 sales plan (invented): sellers with a signed acknowledgement of the plan version in force, dated on or before the date (a joiner after the effective date is due by their start date; in California the signed receipt is needed too) / quota-role sellers in seat that day; measured at the plan's effective date and 30 days later, by country and US state. A signature on another version, or with no date, doesn't count.

| Country | On the plan 2027-01-01 | Signed by then | Rate | On the plan 2027-01-31 | Signed by then | Rate |
|---|---|---|---|---|---|---|
| DE | 4 | 2 | 50% | 4 | 3 | 75% |
| FR | 2 | 2 | 100% | 2 | 2 | 100% |
| GB | 2 | 1 | 50% | 2 | 1 | 50% |
| JP | 1 | 0 | 0% | 1 | 0 | 0% |
| NL | 3 | 3 | 100% | 3 | 3 | 100% |
| US-CA | 2 | 1 | 50% | 2 | 1 | 50% |
| US-NY | 2 | 2 | 100% | 2 | 2 | 100% |
| All | 16 | 11 | 69% | 16 | 12 | 75% |

Not signed: Ethan Brooks (US-CA, signed another version only), Jonas Albrecht (DE, not signed), Kenji Mori (JP, signed, no date).
Signed after their due date: Anke Vogel (DE, 2027-01-20, due 2027-01-01), Harry Clarke (GB, 2027-02-10, due 2027-01-01), Lucas Moreau (FR, 2027-05-12, due 2027-05-03).

## Lenses

- Seat or subscription pricing: quota on new and expansion ARR; no consumption crediting question.

## Data notes

- bookings in another currency, left out (never converted or added): €52,000 (1 rows)
- inside the plan year (as of 2027-06-30): the plan sections read the roster as it stood at plan start (2 later start(s) and 4 later end date(s) set aside); the year so far is read in the reforecast triggers
- acknowledgements for people not on the roster (not counted): Dana Contractor

Thresholds name their source where they are used. Pack defaults are this pack's own choices with no study behind their size.
