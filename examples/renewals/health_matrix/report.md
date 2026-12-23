# Renewals

## For a company like this

Profile: size Mid-market; pricing model Usage-based; offering API product.

What the RevOps wiki says for companies like this, for what this run found first:

- Renewals worked late, through new-business stages (Usage-based; found in this run): Usage-priced renewals hinge on committed against actual consumption, and small self-serve accounts often renew without an opportunity.[unsourced]
- Unclear ownership of expansion (Usage-based; found in this run): Usage-based and hybrid pricing: expansion is often consumption growth, not an opportunity; lanes cover who acts on a commitment upgrade.[a16zcomp: practitioner]
- Usage revenue forecast like bookings (Usage-based; found in this run): Applies to usage-based and hybrid pricing; hybrid companies forecast the fixed part like bookings and the overage like usage.[revengine: practitioner]
- Renewals worked late, through new-business stages (API product, Usage-based; found in this run; wiki page Renewals and expansion): Usage-based, Hybrid pricing, API product: What changes: Customers control when they consume.[snowflake: filing]; What good looks like: Commitment burn is tracked; fast burn opens an early renewal.[operator: operator]; Warning sign: Rollover terms make renewal quotas unreachable, as at early Snowflake.[degnan: practitioner]

What was adapted: Led with the wiki failure modes this run found (Renewals worked late, through new-business stages, Renewal not created when the deal closes, Unclear ownership of expansion, Usage revenue forecast like bookings and 1 more). Kept 4 of 25 wiki lines that name this company's segments; left out lines that name only other segments. No worked case shares an axis with this profile, so none is called closest. Not matched on motion, deal complexity, data sensitivity, market focus: the profile does not give them. From the renewals profile: motion 'sales-led' has no single matching segment, so it is left out. The wiki's guidance chosen and ordered for this profile; the final adaptation is the reader's or agent's to write.

As of 2026-12-01. Read-only: nothing was changed in any system and no one was contacted.

Inputs: contracts (contracts.csv, 40 rows), signals (health_signals.csv, 654 rows), signals_long (signals_long.csv, 1962 rows), arr_movements (arr_movements.csv, 52 rows), usage (usage.csv, 654 rows), opportunities (opportunities.csv, 9 rows).

Summary: 28 open contracts; 0 missed notice windows; 0 notices due in the next 14 days; 3 accounts needing action and 0 on the watch list; 0 renewal quotes over its uplift cap; NRR 69.6% and GRR 69.6% over the trailing 12 months to the end of 2026-Q3.

## Missed notice windows

None: no open contract has a notice deadline that has passed.

## Notices due soon

None in the next 14 days.

## Accounts at risk

Score from the health matrix, fitted to your profile (see the Health matrix section below and health_matrix.md): each signal on 0-100, weighted api_keys_active 56 (56.0%), commitment_burn 44 (44.0%) (weights used: recommended), over the signals each account has. Green 80+, Yellow 60-79, Red under 60 [pack default]. Listed: red, or a champion or sponsor who left or went quiet for more than 60 days [pack default].

Calibration of the health matrix (120 days ahead, against churn, or a month's contraction of 20% or more of the account's ARR): the score with the start weights has AUC 0.98 (predicts), and with the recommended weights now in use AUC 1.00 (in-sample: it flatters them). Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them. api_keys_active alone (AUC 1.00) does as well as the whole score (AUC 0.98): the simpler rule is the better tool. The pack's back-test of the built-in signals alone: tested: does not separate.

Needing action (3): of the listed accounts, those that are red or yellow, lost a champion or sponsor, or show two kinds of signal (a quiet champion plus a single signal scoring under 60); soonest renewal first. Notice window, read as the vendor: while it is open the customer can still give notice, so the save work is most urgent there; once it has passed, an auto-renewing contract renews unless its own terms say otherwise. Annual value adds up all the account's open contracts; Renewal is the first of them.

| Account | Score | Band | Reasons | Renewal | Bucket | Notice window | Annual value |
|---|---|---|---|---|---|---|---|
| Halloway | 37.6 | Red | health 37.6 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $12,000 |
| Marchetti | 41.6 | Red | health 41.6 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $13,000 |
| Pellow | 44.6 | Red | health 44.6 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $14,000 |

12 scored accounts have no open contract, so they are left out of this list: Abbotsley, Brantham, Catterick, Dalby, Rendle, Saltmarsh, Tamsin Labs, Ulverby, ....

## Renewal calendar

Renewals by bucket (open contracts, plus Past renewal: past the renewal date with no renewal recorded) [pack default T-30/T-60/T-90]: T-30 0, T-60 0, T-90 3, Later 25, Past renewal 0. Renewed and ended contracts (12) are under Renewed and ended contracts below.
Notice deadline = renewal date - notice days, for calendar-day notice ("computed"). Business-day notice gets no date: count it with the contract's own calendar. "not found" means a source was read and holds no value; "not assessed" means no deadline could be worked out, and its reason follows it, such as conflicting values (listed under Data notes), an unreadable notice period or no renewal date.

| Renewal | Days | Bucket | Account | Contract | Owner | Auto-renew | Notice deadline | Annual value | Check |
|---|---|---|---|---|---|---|---|---|---|
| 2027-03-01 | 90 | T-90 | Halloway | HM-2001 | Ana Ruiz | yes | 2026-12-31 | $12,000 | - |
| 2027-03-01 | 90 | T-90 | Marchetti | HM-2002 | Ben Okoro | yes | 2026-12-31 | $13,000 | - |
| 2027-03-01 | 90 | T-90 | Pellow | HM-2003 | Chloe Park | yes | 2026-12-31 | $14,000 | - |
| 2027-06-01 | 182 | Later | Alnmouth | HM-2038 | Ben Okoro | yes | 2027-04-02 | $14,000 | - |
| 2027-06-01 | 182 | Later | Bewdley | HM-2039 | Chloe Park | yes | 2027-04-02 | $15,000 | - |
| 2027-06-01 | 182 | Later | Cromer | HM-2040 | Dev Mehta | yes | 2027-04-02 | $16,000 | - |
| 2027-06-01 | 182 | Later | Eskdale | HM-2017 | Ana Ruiz | yes | 2027-04-02 | $14,000 | - |
| 2027-06-01 | 182 | Later | Felsham | HM-2018 | Ben Okoro | yes | 2027-04-02 | $15,000 | - |
| 2027-06-01 | 182 | Later | Gisburn | HM-2019 | Chloe Park | yes | 2027-04-02 | $16,000 | - |
| 2027-06-01 | 182 | Later | Hexby | HM-2020 | Dev Mehta | yes | 2027-04-02 | $17,000 | - |
| 2027-06-01 | 182 | Later | Ilsington | HM-2021 | Ana Ruiz | yes | 2027-04-02 | $18,000 | - |
| 2027-06-01 | 182 | Later | Jevington | HM-2022 | Ben Okoro | yes | 2027-04-02 | $12,000 | - |
| 2027-06-01 | 182 | Later | Kirkham | HM-2023 | Chloe Park | yes | 2027-04-02 | $13,000 | - |
| 2027-06-01 | 182 | Later | Langtoft | HM-2024 | Dev Mehta | yes | 2027-04-02 | $14,000 | - |
| 2027-06-01 | 182 | Later | Mawgan | HM-2025 | Ana Ruiz | yes | 2027-04-02 | $15,000 | - |
| 2027-06-01 | 182 | Later | Nettleham | HM-2026 | Ben Okoro | yes | 2027-04-02 | $16,000 | - |
| 2027-06-01 | 182 | Later | Orleton | HM-2027 | Chloe Park | yes | 2027-04-02 | $17,000 | - |
| 2027-06-01 | 182 | Later | Pentney | HM-2028 | Dev Mehta | yes | 2027-04-02 | $18,000 | - |
| 2027-06-01 | 182 | Later | Quarrel Digital | HM-2004 | Dev Mehta | yes | 2027-04-02 | $15,000 | - |
| 2027-06-01 | 182 | Later | Quidhampton | HM-2029 | Ana Ruiz | yes | 2027-04-02 | $12,000 | - |
| 2027-06-01 | 182 | Later | Rillaton | HM-2030 | Ben Okoro | yes | 2027-04-02 | $13,000 | - |
| 2027-06-01 | 182 | Later | Stalham | HM-2031 | Chloe Park | yes | 2027-04-02 | $14,000 | - |
| 2027-06-01 | 182 | Later | Tibberton | HM-2032 | Dev Mehta | yes | 2027-04-02 | $15,000 | - |
| 2027-06-01 | 182 | Later | Ugthorpe | HM-2033 | Ana Ruiz | yes | 2027-04-02 | $16,000 | - |
| 2027-06-01 | 182 | Later | Vowchurch | HM-2034 | Ben Okoro | yes | 2027-04-02 | $17,000 | - |
| 2027-06-01 | 182 | Later | Wetwang | HM-2035 | Chloe Park | yes | 2027-04-02 | $18,000 | - |
| 2027-06-01 | 182 | Later | Yarpole | HM-2036 | Dev Mehta | yes | 2027-04-02 | $12,000 | - |
| 2027-06-01 | 182 | Later | Zeals | HM-2037 | Ana Ruiz | yes | 2027-04-02 | $13,000 | - |

## Auto-renew traps

Auto-renewing open contracts whose notice deadline has passed (Missed window) or falls within 30 days (Deadline close) [pack default window]. With no notice basis, the calendar-day date is the latest possible one; if a business-day reading (notice days x 7/5, rounded up, holidays ignored) falls in the window or has passed, it is At risk if business days; a stated business-day notice is checked the same way, with no calendar date. A notice only works if it follows the contract's own notice terms (who, how, where).

| Trap | Account | Contract | Notice deadline | Renewal | Annual value | What |
|---|---|---|---|---|---|---|
| Deadline close | Halloway | HM-2001 | 2026-12-31 | 2027-03-01 | $12,000 | notice is due in 30 days |
| Deadline close | Marchetti | HM-2002 | 2026-12-31 | 2027-03-01 | $13,000 | notice is due in 30 days |
| Deadline close | Pellow | HM-2003 | 2026-12-31 | 2027-03-01 | $14,000 | notice is due in 30 days |

## Uplift

No contract has both a planned renewal price and an uplift cap or escalator to compare.

Not compared: not assessed: planned renewal price (28).

ARR at stake by bucket (annual value of open contracts and of those past their renewal date with no renewal recorded; each currency on its own):

| Bucket | Currency | Contracts | Annual value | Cap allows (contracts) | Planned (contracts) |
|---|---|---|---|---|---|
| T-90 | USD | 3 | 39,000 | no usable cap | 0 (0) |
| Later | USD | 25 | 375,000 | no usable cap | 0 (0) |

Cap allows is the most the price may rise, added up over the contracts with a usable cap (their number is in brackets). The other contracts have no cap on file or one that can't be used: that is not a cap of 0.

## Usage commitments

Burn ratio = (consumed / committed) / (days elapsed / days in the commitment period); above 1 the commitment runs out before the period ends. Where a contract grants its commitment a year at a time (commitment period annual), the period is the current contract year and the commitment is that year's grant, as the commitment-burn-rate definition says for multi-year deals; with no commitment period given, the period is the whole term from start to renewal date, and the row says so. A monthly minimum is not assessed here. Early renewal: ratio 1.2 or more, or a run-out date (at the last 3 months' pace) before the period ends; Slow burn: 0.8 or less [pack default thresholds; formula from the commitment-burn-rate working definition]. Pay-as-you-go accounts have no commitment to burn.

| Flag | Account | Contract | Renewal | Commitment | Measured over | Used | Period elapsed | Burn ratio | Runs out | What |
|---|---|---|---|---|---|---|---|---|---|---|
| Early renewal | Orleton | HM-2027 | 2027-06-01 | $34,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 78.6% | 75.1% | 1.05 | 2027-04-25 | burn ratio 1.05; at the last 3 months' pace the commitment runs out 2027-04-25, 37 days before the renewal: open an early renewal with a bigger commitment before it runs out |
| Slow burn | Halloway | HM-2001 | 2027-03-01 | $24,000 | 2025-06-01 to 2027-02-28 (whole term, no period given) | 18.8% | 85.9% | 0.22 | 2033-05-24 | burn ratio 0.22: about 78% of the commitment may go unused; plan adoption now, the renewal may shrink (check rollover terms) |
| Slow burn | Marchetti | HM-2002 | 2027-03-01 | $26,000 | 2025-06-01 to 2027-02-28 (whole term, no period given) | 18.7% | 85.9% | 0.22 | 2033-05-24 | burn ratio 0.22: about 78% of the commitment may go unused; plan adoption now, the renewal may shrink (check rollover terms) |
| Slow burn | Pellow | HM-2003 | 2027-03-01 | $28,000 | 2025-06-01 to 2027-02-28 (whole term, no period given) | 18.8% | 85.9% | 0.22 | 2033-05-23 | burn ratio 0.22: about 78% of the commitment may go unused; plan adoption now, the renewal may shrink (check rollover terms) |
| On pace | Alnmouth | HM-2038 | 2027-06-01 | $28,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.5% | 75.1% | 1.02 | 2027-05-16 | burn ratio 1.02 |
| On pace | Bewdley | HM-2039 | 2027-06-01 | $30,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.3% | 75.1% | 1.02 | 2027-05-23 | burn ratio 1.02 |
| On pace | Cromer | HM-2040 | 2027-06-01 | $32,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.9% | 75.1% | 1.02 | 2027-05-14 | burn ratio 1.02 |
| On pace | Eskdale | HM-2017 | 2027-06-01 | $28,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.7% | 75.1% | 1.02 | 2027-05-11 | burn ratio 1.02 |
| On pace | Felsham | HM-2018 | 2027-06-01 | $30,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 77.6% | 75.1% | 1.03 | 2027-05-03 | burn ratio 1.03 |
| On pace | Gisburn | HM-2019 | 2027-06-01 | $32,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 77.4% | 75.1% | 1.03 | 2027-05-12 | burn ratio 1.03 |
| On pace | Hexby | HM-2020 | 2027-06-01 | $34,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.4% | 75.1% | 1.02 | 2027-05-20 | burn ratio 1.02 |
| On pace | Ilsington | HM-2021 | 2027-06-01 | $36,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 77.9% | 75.1% | 1.04 | 2027-05-14 | burn ratio 1.04 |
| On pace | Jevington | HM-2022 | 2027-06-01 | $24,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.7% | 75.1% | 1.02 | 2027-05-15 | burn ratio 1.02 |
| On pace | Kirkham | HM-2023 | 2027-06-01 | $26,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.8% | 75.1% | 1.02 | 2027-05-17 | burn ratio 1.02 |
| On pace | Langtoft | HM-2024 | 2027-06-01 | $28,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.3% | 75.1% | 1.02 | 2027-05-17 | burn ratio 1.02 |
| On pace | Mawgan | HM-2025 | 2027-06-01 | $30,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.4% | 75.1% | 1.02 | 2027-05-16 | burn ratio 1.02 |
| On pace | Nettleham | HM-2026 | 2027-06-01 | $32,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 78.0% | 75.1% | 1.04 | 2027-05-07 | burn ratio 1.04 |
| On pace | Pentney | HM-2028 | 2027-06-01 | $36,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.4% | 75.1% | 1.02 | 2027-05-10 | burn ratio 1.02 |
| On pace | Quarrel Digital | HM-2004 | 2027-06-01 | $30,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.6% | 75.1% | 1.02 | 2027-05-12 | burn ratio 1.02 |
| On pace | Quidhampton | HM-2029 | 2027-06-01 | $24,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.7% | 75.1% | 1.02 | 2027-05-20 | burn ratio 1.02 |
| On pace | Rillaton | HM-2030 | 2027-06-01 | $26,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 77.3% | 75.1% | 1.03 | 2027-05-09 | burn ratio 1.03 |
| On pace | Stalham | HM-2031 | 2027-06-01 | $28,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.6% | 75.1% | 1.02 | 2027-05-15 | burn ratio 1.02 |
| On pace | Tibberton | HM-2032 | 2027-06-01 | $30,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.7% | 75.1% | 1.02 | 2027-05-13 | burn ratio 1.02 |
| On pace | Ugthorpe | HM-2033 | 2027-06-01 | $32,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 77.1% | 75.1% | 1.03 | 2027-05-11 | burn ratio 1.03 |
| On pace | Vowchurch | HM-2034 | 2027-06-01 | $34,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 77.1% | 75.1% | 1.03 | 2027-05-10 | burn ratio 1.03 |
| On pace | Wetwang | HM-2035 | 2027-06-01 | $36,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.4% | 75.1% | 1.02 | 2027-05-16 | burn ratio 1.02 |
| On pace | Yarpole | HM-2036 | 2027-06-01 | $24,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 76.4% | 75.1% | 1.02 | 2027-05-18 | burn ratio 1.02 |
| On pace | Zeals | HM-2037 | 2027-06-01 | $26,000 | 2025-06-01 to 2027-05-31 (whole term, no period given) | 77.8% | 75.1% | 1.04 | 2027-05-06 | burn ratio 1.04 |

## Retention

**NRR 69.6% and GRR 69.6%** over the trailing 12 months to the end of 2026-Q3 (2025-10-01 to 2026-09-30), on the 40 accounts that held $595,000 of ARR on 2025-10-01.

NRR = recurring revenue at the end of the 12 months from the accounts paying at the start (expansion, contraction and churn counted) / their recurring revenue at the start; GRR = the same with expansion left out and each account's losses capped at its starting amount. Accounts that joined inside the window are left out. This is the cohort method and 12-month window of the RevOps wiki's net revenue retention and gross revenue retention pages, and the figure to compare with annual benchmarks.

| 12 months to the end of | Window | ARR at start | NRR | GRR | Logos lost | Status |
|---|---|---|---|---|---|---|
| 2026-Q2 | 2025-07-01 to 2026-06-30 | $595,000 | 83.4% | 83.4% | 6 of 40 | ok |
| 2026-Q3 | 2025-10-01 to 2026-09-30 | $595,000 | 69.6% | 69.6% | 12 of 40 | ok |

Quarterly NRR and GRR cover one quarter each, so they are not comparable with annual benchmarks. GRR = (starting - contraction - churn) / starting; NRR = (starting + expansion - contraction - churn) / starting, counting only accounts that held ARR at the period start (accounts new in the period are outside both). Dividing the period totals by the same start gives a bridge figure, which can differ; it is in retention.csv as bridge_nrr_pct / bridge_grr_pct. Logo churn counts accounts that went to zero; revenue churn is churned ARR / starting ARR. The 95% interval is for logo churn, a share of accounts; GRR and NRR are ratios of money and have none.

Amounts in USD.

| Quarter | Starting | Quarterly NRR | Quarterly GRR | Logo churn | Revenue churn | Status |
|---|---|---|---|---|---|---|
| 2025-Q3 | $595,000 | 100.0% | 100.0% | 0 of 40 (0.0%, 95% CI 0.0%-8.8%) | 0.0% | ok |
| 2025-Q4 | $595,000 | 100.0% | 100.0% | 0 of 40 (0.0%, 95% CI 0.0%-8.8%) | 0.0% | ok |
| 2026-Q1 | $595,000 | 100.0% | 100.0% | 0 of 40 (0.0%, 95% CI 0.0%-8.8%) | 0.0% | ok |
| 2026-Q2 | $595,000 | 83.4% | 83.4% | 6 of 40 (15.0%, 95% CI 7.1%-29.1%) | 16.6% | ok |
| 2026-Q3 | $496,000 | 83.5% | 83.5% | 6 of 34 (17.6%, 95% CI 8.3%-33.5%) | 16.5% | ok |

By start cohort, the quarter in which an account's first ARR was added. These rates run from the cohort's start to the end of the quarter shown, not over one quarter like the table above. ARR at start is what the cohort held at the end of its first quarter or, for accounts already there when the file begins, at the beginning of the file.

| Cohort | Up to the end of | ARR at start | NRR since start | GRR since start | Logos lost since start | Status |
|---|---|---|---|---|---|---|
| before 2025-06 | 2026-Q3 | $595,000 | 69.6% | 69.6% | 12 of 40 | ok |

Monthly figures and every cohort quarter are in retention.csv.

- the movements state no currency: amounts are read in USD, the currency of their accounts' contracts
- 2025-Q2 is only partly in the file (1 of 3 months), so it has no quarter row, and no cohort row ends in it

## Renewed and ended contracts

For the record; nothing here needs a notice. All 12 have renewal dates still ahead: already renewed, or cancelled before it.

| Renewal | Account | Contract | Status | Auto-renew | Annual value |
|---|---|---|---|---|---|
| 2027-06-01 | Abbotsley | HM-2013 | ended (status column: Cancelled) | yes | $17,000 |
| 2027-06-01 | Brantham | HM-2014 | ended (status column: Cancelled) | yes | $18,000 |
| 2027-06-01 | Catterick | HM-2015 | ended (status column: Cancelled) | yes | $12,000 |
| 2027-06-01 | Dalby | HM-2016 | ended (status column: Cancelled) | yes | $13,000 |
| 2027-06-01 | Rendle | HM-2005 | ended (status column: Cancelled) | yes | $16,000 |
| 2027-06-01 | Saltmarsh | HM-2006 | ended (status column: Cancelled) | yes | $17,000 |
| 2027-06-01 | Tamsin Labs | HM-2007 | ended (status column: Cancelled) | yes | $18,000 |
| 2027-06-01 | Ulverby | HM-2008 | ended (status column: Cancelled) | yes | $12,000 |
| 2027-06-01 | Vosper | HM-2009 | ended (status column: Cancelled) | yes | $13,000 |
| 2027-06-01 | Wainfleet | HM-2010 | ended (status column: Cancelled) | yes | $14,000 |
| 2027-06-01 | Yelland | HM-2011 | ended (status column: Cancelled) | yes | $15,000 |
| 2027-06-01 | Zennor | HM-2012 | ended (status column: Cancelled) | yes | $16,000 |

## Health matrix

Fitted to your profile (pricing usage, motion sales-led, segment mid-market, product api); weights used: recommended. The at-risk list above uses this score. In the score: api_keys_active 56.0%, commitment_burn 44.0%. Full matrix: health_matrix.md.

- mismatch: Seat utilisation (seats used / bought) is scored, but it does not fit this business (pricing usage); it is left out of the score
- missing: Products or modules in use fits this business (stated profile) but is not in your data: add it as a long-format signal (products_used)
- predicts nothing: usage predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- predicts nothing: seat_utilisation predicts nothing on this history (AUC 0.63, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- predicts nothing: support predicts nothing on this history (AUC 0.62, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- predicts nothing: nps predicts nothing on this history (AUC 0.55, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- predicts nothing: late_payment predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- predicts nothing: integrations_live predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- predicts nothing: support_by_tier predicts nothing on this history (AUC 0.57, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- predicts nothing: webinars_attended predicts nothing on this history (AUC 0.40, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it

Calibration of the health matrix (120 days ahead, against churn, or a month's contraction of 20% or more of the account's ARR): the score with the start weights has AUC 0.98 (predicts), and with the recommended weights now in use AUC 1.00 (in-sample: it flatters them). Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them. api_keys_active alone (AUC 1.00) does as well as the whole score (AUC 0.98): the simpler rule is the better tool.

## Renewal opportunities and expansion ownership

Renewals due in the next 180 days need a renewal opportunity created at least 120 days before the renewal date [pack default from the operator's T-120; no benchmark exists]; self-serve and pay-as-you-go contracts renew in billing and are not checked.

Median lead time 370.5 days (renewal date - opportunity created, n=2); under 120 days: 50.0% (1 of 2; 95% CI 9.5-90.5%; small sample); 1 renewal with no opportunity counted apart. Worked lead time (renewal date - first activity on the opportunity): not assessed: the opportunities have no first activity date column.

| Owner | Renewals | Median lead days | Under 120 days |
|---|---|---|---|
| Ana Ruiz | 1 | 101 | 100.0% (1 of 1; 95% CI 20.7-100.0%; small sample) |
| Ben Okoro | 1 | 640 | 0.0% (0 of 1; 95% CI 0.0-79.3%; small sample) |

| Contract | Account | Renewal | Days | Opportunity | Lead days | Flag |
|---|---|---|---|---|---|---|
| HM-2001 | Halloway | 2027-03-01 | 90 | R-1 | 101 | Created late |
| HM-2003 | Pellow | 2027-03-01 | 90 |  |  | No renewal opportunity |

Won new business with no renewal opportunity created within 1 day of close (last 12 months): D-9 (Pellow, renewal opportunity created nowhere: create it automatically at close).

Expansion ownership (5 open expansion opportunities; no written rule given, so only a missing owner role or mixed roles within a segment are flagged: there is no single right owner):

| Opportunity | Account | Segment | Owner | Role | Flag | What |
|---|---|---|---|---|---|---|
| X-3 | Eskdale | Mid-market | Ben Okoro | AE | Mixed owners | Mid-market expansion is owned by 2 CSM, 1 AE: decide one lane and write it down |
| X-4 | Felsham | Mid-market | Dev Mehta |  | No owner role | no owner role: say whether CS, account management or sales owns it, and write the lane down |

## Adoption depth, contact and churn reasons

### Product adoption depth

Units in active use in the window / units bought, per account and unit (wiki working definition): licences with a qualifying action / licensed seats, products above a minimum use / products on the contract. Source: seats_used / seats_purchased in the signals file; it doesn't state a window, so each figure is taken as covering 30 days. Left out: 0 still onboarding (under 90 days [pack default] or marked so), 0 test or sandbox rows.

| Unit | Accounts | Bought | In active use | Depth | Median account |
|---|---|---|---|---|---|
| seats | 28 | 1786 | 1725 | 96.6% | 96.2% |

Lowest depth:

| Account | Unit | Depth | Bought | In use | Change (points) | Renewal |
|---|---|---|---|---|---|---|
| Marchetti | seats | 90.2% | 41 | 37 | -4.9 | 2027-03-01 |
| Quarrel Digital | seats | 90.7% | 43 | 39 | -4.7 | 2027-06-01 |
| Nettleham | seats | 93.8% | 65 | 61 | 0.0 | 2027-06-01 |
| Orleton | seats | 93.9% | 66 | 62 | -4.5 | 2027-06-01 |
| Rillaton | seats | 94.2% | 69 | 65 | -1.4 | 2027-06-01 |
| Bewdley | seats | 94.9% | 78 | 74 | -1.3 | 2027-06-01 |
| Halloway | seats | 95.0% | 40 | 38 | 5.0 | 2027-03-01 |
| Ilsington | seats | 95.0% | 60 | 57 | -3.3 | 2027-06-01 |
| Jevington | seats | 95.1% | 61 | 58 | -1.6 | 2027-06-01 |
| Langtoft | seats | 95.2% | 63 | 60 | -1.6 | 2027-06-01 |

Limits: a login is not adoption: depth is only as good as the action that counts as active in your data; the signals file doesn't say over how many days a seat counts as used. No benchmark across companies exists.

### Contact only at renewal

Not assessed: needs a customer activity file (customer meetings: account, date, type).

### Churn reasons

Lost renewals 2025-12-02 to 2026-12-01 (churn rows of the ARR movements): 12. Blank or catch-all reason: 0.0% (0 of 12; 95% CI 0.0-24.3%; small sample) (0 blank, 0 catch-all).
- Churn outcome filled: not assessed: no such column
- Avoidable or unavoidable flag filled: not assessed: no such column
- Written explanation filled: not assessed: no such column

## Data notes

Nothing to note.
