# Renewals

## For a company like this

Profile: pricing model Seat subscription.

What the RevOps wiki says for companies like this, for what this run found first:

- Renewals worked late, through new-business stages (Seat subscription; wiki page Renewals and expansion): Seat subscription: What changes: Renewal turns on seats and tier.[glcommercial: company]; What good looks like: Licence use reviewed at day 270, before the quote.[glcommercial: company]; Warning sign: Paid seats unused until cut at renewal.[unsourced]
- Usage revenue forecast like bookings (Seat subscription; wiki page Finance and revenue recognition): Seat subscription: What changes: Annual invoices in advance.[salesforce: filing]; What good looks like: cRPO reported with growth and currency effects.[salesforce: filing]; Warning sign: Billings read as bookings; a three-year prepay inflates billings.[kellblog: practitioner]
- Usage revenue forecast like bookings (Seat subscription; wiki page Revenue forecasting): Seat subscription: Roll-up: standard weekly roll-up[unsourced]; Main model: category-weighted bookings plus a renewal forecast[churnzero: vendor]; Categories and rules: standard categories[sfforecast: vendor]; Accuracy focus: bookings error and gross retention forecast error[churnzero: vendor]
- Pricing or meter change surprises customers (Seat subscription; wiki page Billing and collections): Seat subscription: What changes: Most customers pay annually in advance.[okta: filing]; What good looks like: Contractual uplifts applied at renewal.[cpaper: vendor]; Warning sign: Uplift agreed in the contract but never invoiced.[unsourced]

What was adapted: Led with the wiki failure modes this run found (Health score never tested against churn). Kept 4 of 4 wiki lines that name this company's segments; left out lines that name only other segments. No worked case shares an axis with this profile, so none is called closest. Not matched on size, motion, offering, deal complexity, data sensitivity, market focus: the profile does not give them. From the renewals profile: motion 'sales-led' has no single matching segment, so it is left out. From the renewals profile: product 'application' has no single matching segment, so it is left out. The wiki's guidance chosen and ordered for this profile; the final adaptation is the reader's or agent's to write.

As of 2026-12-01. Read-only: nothing was changed in any system and no one was contacted.

Inputs: contracts (contracts.csv, 94 rows), contacts (contacts.csv, 1 rows), signals (health_signals.csv, 1524 rows), signals_long (signals_long.csv, 1524 rows), arr_movements (arr_movements.csv, 123 rows).

Summary: 65 open contracts; 0 missed notice windows; 0 notices due in the next 14 days; 18 accounts needing action and 0 on the watch list; 0 renewal quotes over its uplift cap; NRR 68.5% and GRR 68.5% over the trailing 12 months to the end of 2026-Q3.

## Missed notice windows

None: no open contract has a notice deadline that has passed.

## Notices due soon

None in the next 14 days.

## Accounts at risk

Accounts in a segment are scored with that segment's own matrix and bands (By segment, below); the weights here are the company-wide ones, for accounts with no usable segment. Each segment has its own weights, percentiles and bands, so a score of 70 in one does not mean the same risk as 70 in another. Compare bands across segments, not scores: the at-risk list is ranked by band, then annual value (one currency at a time).

Score from the health matrix, fitted to your profile (see the Health matrix section below and health_matrix.md): each signal on 0-100, weighted usage 30 (21.4%), seat_utilisation 25 (17.9%), support 20 (14.3%), nps 15 (10.7%), late_payment 10 (7.1%), champion 20 (14.3%), integrations_live 20 (14.3%) (weights used: start), over the signals each account has. Green 80+, Yellow 60-79, Red under 60 [pack default]. Listed: red, or a champion or sponsor who left or went quiet for more than 60 days [pack default].

Calibration of the health matrix (120 days ahead, against churn, or a month's contraction of 20% or more of the account's ARR): the score with the start weights has AUC 0.80 (predicts). Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them. The pack's back-test of the built-in signals alone: tested: does not separate.

Needing action (18): of the listed accounts, those that are red or yellow, lost a champion or sponsor, or show two kinds of signal (a quiet champion plus a single signal scoring under 60); red first, then the largest annual value. Notice window, read as the vendor: while it is open the customer can still give notice, so the save work is most urgent there; once it has passed, an auto-renewing contract renews unless its own terms say otherwise. Annual value adds up all the account's open contracts; Renewal is the first of them.

| Account | Matrix | Score | Band | Reasons | Renewal | Bucket | Notice window | Annual value |
|---|---|---|---|---|---|---|---|---|
| Summit 18 | enterprise | 28.3 | Red | health 28.3 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $100,000 |
| Summit 35 | enterprise | 28.3 | Red | health 28.3 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $95,000 |
| Summit 16 | enterprise | 28.3 | Red | health 28.3 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $90,000 |
| Summit 15 | enterprise | 4.3 | Red | health 4.3 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $85,000 |
| Summit 33 | enterprise | 28.3 | Red | health 28.3 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $85,000 |
| Summit 14 | enterprise | 4.3 | Red | health 4.3 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $80,000 |
| Summit 32 | enterprise | 28.3 | Red | health 28.3 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $80,000 |
| Summit 13 | enterprise | 4.3 | Red | health 4.3 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $75,000 |
| Summit 29 | enterprise | 28.3 | Red | health 28.3 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $65,000 |
| Summit 19 | enterprise | 28.3 | Red | health 28.3 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $60,000 |
| Summit 28 | enterprise | 28.3 | Red | health 28.3 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $60,000 |
| Bridge 08 | partner | 19.5 | Red | health 19.5 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $5,800 |
| Corner 16 | small business | 54.0 | Red | health 54.0 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $5,800 |
| Bridge 07 | partner | 19.5 | Red | health 19.5 (red) | 2027-06-01 | Later | open until 2027-04-02 (122 days) | $5,400 |
| Corner 15 | small business | 50.0 | Red | health 50.0 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $5,400 |
| Bridge 05 | partner | 52.3 | Red | health 52.3 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $4,600 |
| Bridge 04 | partner | 19.5 | Red | health 19.5 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $4,200 |
| Corner 17 | small business | 33.0 | Red | health 33.0 (red) | 2027-03-01 | T-90 | open until 2026-12-31 (30 days) | $3,000 |

29 scored accounts have no open contract, so they are left out of this list: Bridge 01, Bridge 02, Bridge 03, Corner 01, Corner 02, Corner 03, Corner 04, Corner 05, ....

## Renewal calendar

Renewals by bucket (open contracts, plus Past renewal: past the renewal date with no renewal recorded) [pack default T-30/T-60/T-90]: T-30 0, T-60 0, T-90 9, Later 56, Past renewal 0. Renewed and ended contracts (29) are under Renewed and ended contracts below.
Notice deadline = renewal date - notice days, for calendar-day notice ("computed"). Business-day notice gets no date: count it with the contract's own calendar. "not found" means a source was read and holds no value; "not assessed" means no deadline could be worked out, and its reason follows it, such as conflicting values (listed under Data notes), an unreadable notice period or no renewal date.

| Renewal | Days | Bucket | Account | Contract | Owner | Auto-renew | Notice deadline | Annual value | Check |
|---|---|---|---|---|---|---|---|---|---|
| 2027-03-01 | 90 | T-90 | Bridge 04 | SG-3084 | Dev Mehta | yes | 2026-12-31 | $4,200 | - |
| 2027-03-01 | 90 | T-90 | Bridge 05 | SG-3085 | Ana Ruiz | yes | 2026-12-31 | $4,600 | - |
| 2027-03-01 | 90 | T-90 | Bridge 06 | SG-3086 | Ben Okoro | yes | 2026-12-31 | $5,000 | - |
| 2027-03-01 | 90 | T-90 | Corner 15 | SG-3015 | Chloe Park | yes | 2026-12-31 | $5,400 | - |
| 2027-03-01 | 90 | T-90 | Corner 16 | SG-3016 | Dev Mehta | yes | 2026-12-31 | $5,800 | - |
| 2027-03-01 | 90 | T-90 | Corner 17 | SG-3017 | Ana Ruiz | yes | 2026-12-31 | $3,000 | - |
| 2027-03-01 | 90 | T-90 | Summit 13 | SG-3057 | Ana Ruiz | yes | 2026-12-31 | $75,000 | - |
| 2027-03-01 | 90 | T-90 | Summit 14 | SG-3058 | Ben Okoro | yes | 2026-12-31 | $80,000 | - |
| 2027-03-01 | 90 | T-90 | Summit 15 | SG-3059 | Chloe Park | yes | 2026-12-31 | $85,000 | - |
| 2027-06-01 | 182 | Later | Bridge 07 | SG-3087 | Chloe Park | yes | 2027-04-02 | $5,400 | - |
| 2027-06-01 | 182 | Later | Bridge 08 | SG-3088 | Dev Mehta | yes | 2027-04-02 | $5,800 | - |
| 2027-06-01 | 182 | Later | Civic 01 | SG-3089 | Ana Ruiz | yes | 2027-04-02 | $3,000 | - |
| 2027-06-01 | 182 | Later | Civic 02 | SG-3090 | Ben Okoro | yes | 2027-04-02 | $3,400 | - |
| 2027-06-01 | 182 | Later | Civic 03 | SG-3091 | Chloe Park | yes | 2027-04-02 | $3,800 | - |
| 2027-06-01 | 182 | Later | Corner 18 | SG-3018 | Ben Okoro | yes | 2027-04-02 | $3,400 | - |
| 2027-06-01 | 182 | Later | Corner 19 | SG-3019 | Chloe Park | yes | 2027-04-02 | $3,800 | - |
| 2027-06-01 | 182 | Later | Corner 20 | SG-3020 | Dev Mehta | yes | 2027-04-02 | $4,200 | - |
| 2027-06-01 | 182 | Later | Corner 21 | SG-3021 | Ana Ruiz | yes | 2027-04-02 | $4,600 | - |
| 2027-06-01 | 182 | Later | Corner 22 | SG-3022 | Ben Okoro | yes | 2027-04-02 | $5,000 | - |
| 2027-06-01 | 182 | Later | Corner 23 | SG-3023 | Chloe Park | yes | 2027-04-02 | $5,400 | - |
| 2027-06-01 | 182 | Later | Corner 24 | SG-3024 | Dev Mehta | yes | 2027-04-02 | $5,800 | - |
| 2027-06-01 | 182 | Later | Corner 25 | SG-3025 | Ana Ruiz | yes | 2027-04-02 | $3,000 | - |
| 2027-06-01 | 182 | Later | Corner 26 | SG-3026 | Ben Okoro | yes | 2027-04-02 | $3,400 | - |
| 2027-06-01 | 182 | Later | Corner 27 | SG-3027 | Chloe Park | yes | 2027-04-02 | $3,800 | - |
| 2027-06-01 | 182 | Later | Corner 28 | SG-3028 | Dev Mehta | yes | 2027-04-02 | $4,200 | - |
| 2027-06-01 | 182 | Later | Corner 29 | SG-3029 | Ana Ruiz | yes | 2027-04-02 | $4,600 | - |
| 2027-06-01 | 182 | Later | Corner 30 | SG-3030 | Ben Okoro | yes | 2027-04-02 | $5,000 | - |
| 2027-06-01 | 182 | Later | Corner 31 | SG-3031 | Chloe Park | yes | 2027-04-02 | $5,400 | - |
| 2027-06-01 | 182 | Later | Corner 32 | SG-3032 | Dev Mehta | yes | 2027-04-02 | $5,800 | - |
| 2027-06-01 | 182 | Later | Corner 33 | SG-3033 | Ana Ruiz | yes | 2027-04-02 | $3,000 | - |
| 2027-06-01 | 182 | Later | Corner 34 | SG-3034 | Ben Okoro | yes | 2027-04-02 | $3,400 | - |
| 2027-06-01 | 182 | Later | Corner 35 | SG-3035 | Chloe Park | yes | 2027-04-02 | $3,800 | - |
| 2027-06-01 | 182 | Later | Corner 36 | SG-3036 | Dev Mehta | yes | 2027-04-02 | $4,200 | - |
| 2027-06-01 | 182 | Later | Corner 37 | SG-3037 | Ana Ruiz | yes | 2027-04-02 | $4,600 | - |
| 2027-06-01 | 182 | Later | Corner 38 | SG-3038 | Ben Okoro | yes | 2027-04-02 | $5,000 | - |
| 2027-06-01 | 182 | Later | Corner 39 | SG-3039 | Chloe Park | yes | 2027-04-02 | $5,400 | - |
| 2027-06-01 | 182 | Later | Corner 40 | SG-3040 | Dev Mehta | yes | 2027-04-02 | $5,800 | - |
| 2027-06-01 | 182 | Later | Corner 41 | SG-3041 | Ana Ruiz | yes | 2027-04-02 | $3,000 | - |
| 2027-06-01 | 182 | Later | Corner 42 | SG-3042 | Ben Okoro | yes | 2027-04-02 | $3,400 | - |
| 2027-06-01 | 182 | Later | Corner 43 | SG-3043 | Chloe Park | yes | 2027-04-02 | $3,800 | - |
| 2027-06-01 | 182 | Later | Corner 44 | SG-3044 | Dev Mehta | yes | 2027-04-02 | $4,200 | - |
| 2027-06-01 | 182 | Later | Plain 01 | SG-3092 | Ana Ruiz | yes | 2027-04-02 | $3,000 | - |
| 2027-06-01 | 182 | Later | Plain 02 | SG-3093 | Ben Okoro | yes | 2027-04-02 | $3,400 | - |
| 2027-06-01 | 182 | Later | Summit 16 | SG-3060 | Dev Mehta | yes | 2027-04-02 | $90,000 | - |
| 2027-06-01 | 182 | Later | Summit 17 | SG-3061 | Ana Ruiz | yes | 2027-04-02 | $95,000 | - |
| 2027-06-01 | 182 | Later | Summit 18 | SG-3062 | Ben Okoro | yes | 2027-04-02 | $100,000 | - |
| 2027-06-01 | 182 | Later | Summit 19 | SG-3063 | Chloe Park | yes | 2027-04-02 | $60,000 | - |
| 2027-06-01 | 182 | Later | Summit 20 | SG-3064 | Dev Mehta | yes | 2027-04-02 | $65,000 | - |
| 2027-06-01 | 182 | Later | Summit 21 | SG-3065 | Ana Ruiz | yes | 2027-04-02 | $70,000 | - |
| 2027-06-01 | 182 | Later | Summit 22 | SG-3066 | Ben Okoro | yes | 2027-04-02 | $75,000 | - |
| 2027-06-01 | 182 | Later | Summit 23 | SG-3067 | Chloe Park | yes | 2027-04-02 | $80,000 | - |
| 2027-06-01 | 182 | Later | Summit 24 | SG-3068 | Dev Mehta | yes | 2027-04-02 | $85,000 | - |
| 2027-06-01 | 182 | Later | Summit 25 | SG-3069 | Ana Ruiz | yes | 2027-04-02 | $90,000 | - |
| 2027-06-01 | 182 | Later | Summit 26 | SG-3070 | Ben Okoro | yes | 2027-04-02 | $95,000 | - |
| 2027-06-01 | 182 | Later | Summit 27 | SG-3071 | Chloe Park | yes | 2027-04-02 | $100,000 | - |
| 2027-06-01 | 182 | Later | Summit 28 | SG-3072 | Dev Mehta | yes | 2027-04-02 | $60,000 | - |
| 2027-06-01 | 182 | Later | Summit 29 | SG-3073 | Ana Ruiz | yes | 2027-04-02 | $65,000 | - |
| 2027-06-01 | 182 | Later | Summit 30 | SG-3074 | Ben Okoro | yes | 2027-04-02 | $70,000 | - |
| 2027-06-01 | 182 | Later | Summit 31 | SG-3075 | Chloe Park | yes | 2027-04-02 | $75,000 | - |
| 2027-06-01 | 182 | Later | Summit 32 | SG-3076 | Dev Mehta | yes | 2027-04-02 | $80,000 | - |
| 2027-06-01 | 182 | Later | Summit 33 | SG-3077 | Ana Ruiz | yes | 2027-04-02 | $85,000 | - |
| 2027-06-01 | 182 | Later | Summit 34 | SG-3078 | Ben Okoro | yes | 2027-04-02 | $90,000 | - |
| 2027-06-01 | 182 | Later | Summit 35 | SG-3079 | Chloe Park | yes | 2027-04-02 | $95,000 | - |
| 2027-06-01 | 182 | Later | Summit 36 | SG-3080 | Dev Mehta | yes | 2027-04-02 | $100,000 | - |
| 2027-06-01 | 182 | Later | Twofold | SG-3094 | Ana Ruiz | yes | 2027-04-02 | $3,000 | - |

## Auto-renew traps

Auto-renewing open contracts whose notice deadline has passed (Missed window) or falls within 30 days (Deadline close) [pack default window]. With no notice basis, the calendar-day date is the latest possible one; if a business-day reading (notice days x 7/5, rounded up, holidays ignored) falls in the window or has passed, it is At risk if business days; a stated business-day notice is checked the same way, with no calendar date. A notice only works if it follows the contract's own notice terms (who, how, where).

| Trap | Account | Contract | Notice deadline | Renewal | Annual value | What |
|---|---|---|---|---|---|---|
| Deadline close | Bridge 04 | SG-3084 | 2026-12-31 | 2027-03-01 | $4,200 | notice is due in 30 days |
| Deadline close | Bridge 05 | SG-3085 | 2026-12-31 | 2027-03-01 | $4,600 | notice is due in 30 days |
| Deadline close | Bridge 06 | SG-3086 | 2026-12-31 | 2027-03-01 | $5,000 | notice is due in 30 days |
| Deadline close | Corner 15 | SG-3015 | 2026-12-31 | 2027-03-01 | $5,400 | notice is due in 30 days |
| Deadline close | Corner 16 | SG-3016 | 2026-12-31 | 2027-03-01 | $5,800 | notice is due in 30 days |
| Deadline close | Corner 17 | SG-3017 | 2026-12-31 | 2027-03-01 | $3,000 | notice is due in 30 days |
| Deadline close | Summit 13 | SG-3057 | 2026-12-31 | 2027-03-01 | $75,000 | notice is due in 30 days |
| Deadline close | Summit 14 | SG-3058 | 2026-12-31 | 2027-03-01 | $80,000 | notice is due in 30 days |
| Deadline close | Summit 15 | SG-3059 | 2026-12-31 | 2027-03-01 | $85,000 | notice is due in 30 days |

## Uplift

No contract has both a planned renewal price and an uplift cap or escalator to compare.

Not compared: not assessed: planned renewal price (65).

ARR at stake by bucket (annual value of open contracts and of those past their renewal date with no renewal recorded; each currency on its own):

| Bucket | Currency | Contracts | Annual value | Cap allows (contracts) | Planned (contracts) |
|---|---|---|---|---|---|
| T-90 | USD | 9 | 268,000 | no usable cap | 0 (0) |
| Later | USD | 56 | 1,872,800 | no usable cap | 0 (0) |

Cap allows is the most the price may rise, added up over the contracts with a usable cap (their number is in brackets). The other contracts have no cap on file or one that can't be used: that is not a cap of 0.

## Retention

**NRR 68.5% and GRR 68.5%** over the trailing 12 months to the end of 2026-Q3 (2025-10-01 to 2026-09-30), on the 94 accounts that held $3,125,200 of ARR on 2025-10-01.

NRR = recurring revenue at the end of the 12 months from the accounts paying at the start (expansion, contraction and churn counted) / their recurring revenue at the start; GRR = the same with expansion left out and each account's losses capped at its starting amount. Accounts that joined inside the window are left out. This is the cohort method and 12-month window of the RevOps wiki's net revenue retention and gross revenue retention pages, and the figure to compare with annual benchmarks.

| 12 months to the end of | Window | ARR at start | NRR | GRR | Logos lost | Status |
|---|---|---|---|---|---|---|
| 2026-Q2 | 2025-07-01 to 2026-06-30 | $3,125,200 | 83.2% | 83.2% | 17 of 94 | ok |
| 2026-Q3 | 2025-10-01 to 2026-09-30 | $3,125,200 | 68.5% | 68.5% | 29 of 94 | ok |

Quarterly NRR and GRR cover one quarter each, so they are not comparable with annual benchmarks. GRR = (starting - contraction - churn) / starting; NRR = (starting + expansion - contraction - churn) / starting, counting only accounts that held ARR at the period start (accounts new in the period are outside both). Dividing the period totals by the same start gives a bridge figure, which can differ; it is in retention.csv as bridge_nrr_pct / bridge_grr_pct. Logo churn counts accounts that went to zero; revenue churn is churned ARR / starting ARR. The 95% interval is for logo churn, a share of accounts; GRR and NRR are ratios of money and have none.

Amounts in USD.

| Quarter | Starting | Quarterly NRR | Quarterly GRR | Logo churn | Revenue churn | Status |
|---|---|---|---|---|---|---|
| 2025-Q3 | $3,125,200 | 100.0% | 100.0% | 0 of 94 (0.0%, 95% CI 0.0%-3.9%) | 0.0% | ok |
| 2025-Q4 | $3,125,200 | 100.0% | 100.0% | 0 of 94 (0.0%, 95% CI 0.0%-3.9%) | 0.0% | ok |
| 2026-Q1 | $3,125,200 | 100.0% | 100.0% | 0 of 94 (0.0%, 95% CI 0.0%-3.9%) | 0.0% | ok |
| 2026-Q2 | $3,125,200 | 83.2% | 83.2% | 17 of 94 (18.1%, 95% CI 11.6%-27.1%) | 16.8% | ok |
| 2026-Q3 | $2,601,000 | 82.3% | 82.3% | 12 of 77 (15.6%, 95% CI 9.1%-25.3%) | 17.7% | ok |

By start cohort, the quarter in which an account's first ARR was added. These rates run from the cohort's start to the end of the quarter shown, not over one quarter like the table above. ARR at start is what the cohort held at the end of its first quarter or, for accounts already there when the file begins, at the beginning of the file.

| Cohort | Up to the end of | ARR at start | NRR since start | GRR since start | Logos lost since start | Status |
|---|---|---|---|---|---|---|
| before 2025-06 | 2026-Q3 | $3,125,200 | 68.5% | 68.5% | 29 of 94 | ok |

Monthly figures and every cohort quarter are in retention.csv.

- the movements state no currency: amounts are read in USD, the currency of their accounts' contracts
- 2025-Q2 is only partly in the file (1 of 3 months), so it has no quarter row, and no cohort row ends in it

## Renewed and ended contracts

For the record; nothing here needs a notice. All 29 have renewal dates still ahead: already renewed, or cancelled before it.

| Renewal | Account | Contract | Status | Auto-renew | Annual value |
|---|---|---|---|---|---|
| 2027-06-01 | Bridge 01 | SG-3081 | ended (status column: Cancelled) | yes | $3,000 |
| 2027-06-01 | Bridge 02 | SG-3082 | ended (status column: Cancelled) | yes | $3,400 |
| 2027-06-01 | Bridge 03 | SG-3083 | ended (status column: Cancelled) | yes | $3,800 |
| 2027-06-01 | Corner 01 | SG-3001 | ended (status column: Cancelled) | yes | $3,000 |
| 2027-06-01 | Corner 02 | SG-3002 | ended (status column: Cancelled) | yes | $3,400 |
| 2027-06-01 | Corner 03 | SG-3003 | ended (status column: Cancelled) | yes | $3,800 |
| 2027-06-01 | Corner 04 | SG-3004 | ended (status column: Cancelled) | yes | $4,200 |
| 2027-06-01 | Corner 05 | SG-3005 | ended (status column: Cancelled) | yes | $4,600 |
| 2027-06-01 | Corner 06 | SG-3006 | ended (status column: Cancelled) | yes | $5,000 |
| 2027-06-01 | Corner 07 | SG-3007 | ended (status column: Cancelled) | yes | $5,400 |
| 2027-06-01 | Corner 08 | SG-3008 | ended (status column: Cancelled) | yes | $5,800 |
| 2027-06-01 | Corner 09 | SG-3009 | ended (status column: Cancelled) | yes | $3,000 |
| 2027-06-01 | Corner 10 | SG-3010 | ended (status column: Cancelled) | yes | $3,400 |
| 2027-06-01 | Corner 11 | SG-3011 | ended (status column: Cancelled) | yes | $3,800 |
| 2027-06-01 | Corner 12 | SG-3012 | ended (status column: Cancelled) | yes | $4,200 |
| 2027-06-01 | Corner 13 | SG-3013 | ended (status column: Cancelled) | yes | $4,600 |
| 2027-06-01 | Corner 14 | SG-3014 | ended (status column: Cancelled) | yes | $5,000 |
| 2027-06-01 | Summit 01 | SG-3045 | ended (status column: Cancelled) | yes | $60,000 |
| 2027-06-01 | Summit 02 | SG-3046 | ended (status column: Cancelled) | yes | $65,000 |
| 2027-06-01 | Summit 03 | SG-3047 | ended (status column: Cancelled) | yes | $70,000 |
| 2027-06-01 | Summit 04 | SG-3048 | ended (status column: Cancelled) | yes | $75,000 |
| 2027-06-01 | Summit 05 | SG-3049 | ended (status column: Cancelled) | yes | $80,000 |
| 2027-06-01 | Summit 06 | SG-3050 | ended (status column: Cancelled) | yes | $85,000 |
| 2027-06-01 | Summit 07 | SG-3051 | ended (status column: Cancelled) | yes | $90,000 |
| 2027-06-01 | Summit 08 | SG-3052 | ended (status column: Cancelled) | yes | $95,000 |
| 2027-06-01 | Summit 09 | SG-3053 | ended (status column: Cancelled) | yes | $100,000 |
| 2027-06-01 | Summit 10 | SG-3054 | ended (status column: Cancelled) | yes | $60,000 |
| 2027-06-01 | Summit 11 | SG-3055 | ended (status column: Cancelled) | yes | $65,000 |
| 2027-06-01 | Summit 12 | SG-3056 | ended (status column: Cancelled) | yes | $70,000 |

## Health matrix

Fitted to your profile (pricing seat, motion sales-led, product application); weights used: start. This is the company-wide matrix; accounts in a segment below use their own. In the score: usage 21.4%, seat_utilisation 17.9%, support 14.3%, nps 10.7%, late_payment 7.1%, champion 14.3%, integrations_live 14.3%. Full matrix: health_matrix.md.

- mismatch: Integrations live (share of the key integrations when listed) is scored, but it does not fit this business (product application); it is left out of the score unless you weight it yourself (you did)
- predicts nothing: usage predicts nothing on this history (AUC 0.62, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it
- predicts nothing: seat_utilisation predicts nothing on this history (AUC 0.55, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it
- predicts nothing: support predicts nothing on this history (AUC 0.53, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it
- wrong direction: nps points the wrong way (AUC 0.37, below the coin-toss band): accounts scoring better on it churned more; test the reverse direction before weighting it
- predicts nothing: late_payment predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it
- predicts nothing: support_by_tier predicts nothing on this history (AUC 0.42, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it

Calibration of the health matrix (120 days ahead, against churn, or a month's contraction of 20% or more of the account's ARR): the score with the start weights has AUC 0.80 (predicts). Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them.

### By segment

Each segment has its own weights, percentiles and bands, so a score of 70 in one does not mean the same risk as 70 in another. Compare bands across segments, not scores: the at-risk list is ranked by band, then annual value. Every account and its matrix: health_accounts.csv.

| Matrix | Accounts | Profile | Weights in the score | Weights used | Bands | Calibration |
|---|---|---|---|---|---|---|
| company-wide | 94 | pricing seat, motion sales-led, product application | usage 21.4%, seat_utilisation 17.9%, support 14.3%, nps 10.7%, late_payment 7.1%, champion 14.3%, integrations_live 14.3% | start | Green 80-100, Red 0-60 | AUC 0.80, predicts |
| small business | 44 | pricing seat, motion plg, segment smb, product application | usage 83.3%, champion 16.7% | recommended | Green 85-100, Red 0-65 | AUC 0.88, predicts |
| enterprise | 36 | pricing seat, motion sales-led, segment enterprise, product application | champion 16.7%, integrations_live 83.3% | recommended | Green 80-100, Red 0-60 | AUC 0.76, predicts |
| partner | 8 | pricing seat, motion sales-led, product application | champion 16.7%, integrations_live 83.3% | recommended, company-wide | Green 80-100, Red 0-60 | AUC 0.93, small sample; falls back to: company-wide calibration |

- **behaves differently by segment**: usage predicts in small business (AUC 1.00, 14 events in 44 accounts) but points the wrong way in enterprise (AUC 0.07, 12 events in 36 accounts): weight it by segment, not company-wide
- **behaves differently by segment**: integrations_live predicts in enterprise (AUC 1.00, 12 events in 36 accounts) but predicts nothing in small business (AUC 0.39, 14 events in 44 accounts): weight it by segment, not company-wide
- partner: This segment's own history is too small to calibrate, so no weights are recommended for it. Company-wide, all segments together, the score has AUC 0.80 (predicts); that is not evidence about this segment; the company-wide recommended weights are in use
- on the company-wide matrix: 6 accounts (conflicting segments 1, no segment 2, segment not in the profile 3): Civic 01, Civic 02, Civic 03, Plain 01, Plain 02, Twofold
- labels to add to a segment's `labels` in the profile: Public sector (3)
- conflicting segments for Twofold (contracts: SMB; contacts: Enterprise): fix the records
- 6 customers in arr_movements with no usable segment: in the company-wide calibration only

## Adoption depth, contact and churn reasons

### Product adoption depth

Units in active use in the window / units bought, per account and unit (wiki working definition): licences with a qualifying action / licensed seats, products above a minimum use / products on the contract. Source: seats_used / seats_purchased in the signals file; it doesn't state a window, so each figure is taken as covering 30 days. Left out: 0 still onboarding (under 90 days [pack default] or marked so), 0 test or sandbox rows.

| Unit | Accounts | Bought | In active use | Depth | Median account |
|---|---|---|---|---|---|
| seats | 65 | 5866 | 5797 | 98.8% | 99.1% |

Lowest depth:

| Account | Unit | Depth | Bought | In use | Change (points) | Renewal |
|---|---|---|---|---|---|---|
| Bridge 07 | seats | 80.0% | 10 | 8 | 0.0 | 2027-06-01 |
| Corner 37 | seats | 80.0% | 10 | 8 | 0.0 | 2027-06-01 |
| Plain 01 | seats | 80.0% | 10 | 8 | -10.0 | 2027-06-01 |
| Twofold | seats | 80.0% | 10 | 8 | -20.0 | 2027-06-01 |
| Civic 02 | seats | 81.8% | 11 | 9 | -18.2 | 2027-06-01 |
| Corner 26 | seats | 81.8% | 11 | 9 | -18.2 | 2027-06-01 |
| Corner 44 | seats | 81.8% | 11 | 9 | -9.1 | 2027-06-01 |
| Plain 02 | seats | 81.8% | 11 | 9 | -18.2 | 2027-06-01 |
| Civic 03 | seats | 83.3% | 12 | 10 | 0.0 | 2027-06-01 |
| Corner 33 | seats | 83.3% | 12 | 10 | -8.3 | 2027-06-01 |

Limits: a login is not adoption: depth is only as good as the action that counts as active in your data; the signals file doesn't say over how many days a seat counts as used. No benchmark across companies exists.

### Contact only at renewal

Not assessed: needs a customer activity file (customer meetings: account, date, type).

### Churn reasons

Lost renewals 2025-12-02 to 2026-12-01 (churn rows of the ARR movements): 29. Blank or catch-all reason: 0.0% (0 of 29; 95% CI 0.0-11.7%; small sample) (0 blank, 0 catch-all).
- Churn outcome filled: not assessed: no such column
- Avoidable or unavoidable flag filled: not assessed: no such column
- Written explanation filled: not assessed: no such column

## Data notes

Nothing to note.
