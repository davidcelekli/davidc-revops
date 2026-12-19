# Deal desk report

Data as of 2026-11-30. 110 won deals, 50 lost, 0 open (left out of win rates). Policy: default (no policy supplied).

Not legal, tax or accounting advice. Every exception below is *possible* and needs finance to confirm.

## Data check

- Deals file: 244 rows, 160 deals, close dates 2025-01-07 to 2026-10-03.
- Expected columns missing: none.
- Duplicate deal and product lines: 0.
- Date order, decided once per file from all its date columns: deals no day/month dates (ISO or month names), nothing to decide; invoices no day/month dates (ISO or month names), nothing to decide.
- The export states no currency, so amounts are plain numbers.

## Rule checks

Approval tiers: none up to 10%, Manager up to 20%, VP Sales up to 30%, CFO above; a discount exactly at a limit stays in the lower tier ("reps up to 20%", Larkin [research]). Bands [pack default], shaped like HubSpot [company] and Resonate [vendor] examples; 30% line: McKinsey [practitioner].
- Approved below the level the discount needed: **32** (29% of won deals; 95% interval 21-38%).
- Non-standard terms or custom lines with no approval recorded (every one needs one, whatever the discount): **5**.
- Discount of 10% [pack default] or more with no reason code (Ibbaka [practitioner]: a reason on every discount): **34**
- List price more than 0.5% [pack default] off the price book, or net more than 1.0% [pack default] off list x (1 - discount): **15**
- Special terms needing review (free months, opt-outs and the like; payment terms and lengths are counted below): **19**
- Products not in the price book, read as custom (non-catalogue) lines that need a recorded approval and a feasibility check: **0**
- Approved after the deal closed (`approved_at` later than the close date): **0**
- A line discounted into a higher approval tier than the deal (lines of 10% [pack default] or more of deal value set the level): **1**
- Payment terms other than annual_upfront or net_30 [pack default]: **44**; terms outside 12-36 months [pack default]: **13**
- Multi-year deals discounted more than 20 points beyond the 12-month median of 16.8% (SaaStr [practitioner]: an extra 10-20% is typical for multi-year): **1**
- Effective discount (free months count as no revenue) reaching a higher approval tier than the headline discount, so the effective rate sets the level [pack default]: **11**
- Discounted deals with no discount expiry date (a renewal inherits the discount): **20**

Full list: `deal_checks.csv` (worst first).

## Discounting

- Weighted average discount: **14.4%**; median 17.4%; 81% of deals discounted.
- By band: 0% 21, 0-10% 10, 10-20% 38, 20-30% 36, 30%+ 5.
- By segment (value-weighted): Enterprise 14.1% (median 16.6%, n=44), Mid-market 13.7% (median 15.0%, n=46), Startups 21.3% (median 20.1%, n=20); simple mean per deal (each deal counted once, not by value): Enterprise 14.4%, Mid-market 13.7%, Startups 20.7%.
- By product (weighted): Platform seat 14.5% (110 deals), Premium support 12.3% (23 deals), Reconciliation add-on 13.5% (38 deals).
- Last 14 days [pack default] of the quarter: 18 deals averaging 22.4% vs 13.9% for the rest of the quarter (simple mean per deal; value-weighted 19.8% vs 13.5%). InsideSales Labs found lower win rates at quarter end (2017, general B2B [vendor]); it gives no day window.
- Week of quarter (fiscal year starts in month 1; value-weighted discount, deals in brackets; simple means per deal are in the JSON): wk 1 23.0% (6), wk 2 13.1% (8), wk 3 9.3% (9), wk 4 7.6% (6), wk 5 14.4% (10), wk 6 8.8% (8), wk 7 17.2% (11), wk 8 16.1% (6), wk 9 8.6% (3), wk 10 13.4% (13), wk 11 13.4% (11), wk 12 16.1% (8), wk 13 20.9% (11).
- Discounts near an approval line (within 2 points [pack default]; flagged at 5+ deals under and 3x as many under as over [pack default]): 10% line: 10 just under, 5 just over; 20% line: 19 just under, 6 just over (**discounts cluster just under the 20% approval line**); 30% line: 6 just under, 1 just over (**discounts cluster just under the 30% approval line**).
- Exceptions granted again and again (on 20% [pack default] or more of won deals, overall or in a segment with 10+ won deals [pack default]): price_lock on 14 of 44 (32%, 95% interval 20-47%) Enterprise deals; payment terms: monthly on 10 of 44 (23%, 95% interval 13-37%) Enterprise deals; payment terms: net_60 on 10 of 46 (22%, 95% interval 12-36%) Mid-market deals.
- Round-number discounts (multiples of 5%): 33% of discounted deals (flag above 40% [pack default]; Winning by Design [practitioner]).
- Deal size and term explain **5%** of the variation in discount (flag under 30% [pack default]; Ibbaka's dispersion test [practitioner]).

| Rep | Deals | Weighted discount | Median | Simple mean | vs team (simple mean) |
|---|---|---|---|---|---|
| R07 | 17 | 23.9% | 25.0% | 25.5% | 1.67x **outlier** |
| R01 | 10 | 17.5% | 16.9% | 17.5% | 1.15x |
| R02 | 16 | 13.0% | 18.4% | 14.3% | 0.93x |
| R06 | 13 | 16.6% | 15.0% | 14.2% | 0.93x |
| R08 | 16 | 14.0% | 15.0% | 13.5% | 0.88x |
| R05 | 17 | 12.6% | 15.0% | 13.3% | 0.87x |
| R04 | 11 | 12.5% | 9.1% | 10.6% | 0.7x |
| R03 | 10 | 8.6% | 8.5% | 9.8% | 0.64x |

Weighted discount: sum(list x discount) / sum(list) on each deal's first-year list value, one-time fees included, the same base as the overall weighted discount; the wiki asks for the total contract value, which differs only for ramp deals, over the rep's won deals, 100% discounts left out (the wiki's average discount). Simple mean: each deal counted once, whatever its size. Outlier: a simple mean 1.5x the team's simple mean with 5+ deals [pack default]; compare the weighted column before calling it behaviour.

| Discount band | Deals | Win rate | 95% interval |
|---|---|---|---|
| 0% | 26 | 81% | 62-91% (small sample) |
| 0-10% | 23 | 44% | 26-63% (small sample) |
| 10-20% | 61 | 62% | 50-73% |
| 20-30% | 44 | 82% | 68-90% |
| 30%+ | 6 | 83% | 44-97% (small sample) |

Overall win rate 69% (95% interval 61-75%; Wilson score interval, small sample under 30 [pack default]; open deals left out). At a 14.4% average discount each win brings in 14.4% less, so discounting only pays if it lifts win rate by at least 17% in relative terms (for example from 20% to 23%), before counting lower renewals (Winning by Design's break-even arithmetic [practitioner]). Win rate by band above is not proof either way: bigger or more competitive deals get bigger discounts.

## Price realization

Net as a share of price-book list, weighted by deal value (won deals, annual values): **85.6%** overall. Full table: `realization.csv`.
- By quarter: 2025-Q1 86.3% (17), 2025-Q2 84.0% (20), 2025-Q3 90.7% (18), 2025-Q4 88.8% (11), 2026-Q1 82.6% (17), 2026-Q2 82.6% (13), 2026-Q3 85.8% (13), 2026-Q4 69.9% (1).
- By segment: Enterprise 85.9% (44), Mid-market 86.3% (46), Startups 78.7% (20).
- Lowest reps: R07 76.1% (17 deals), R01 82.5% (10 deals), R06 83.4% (13 deals).

## What happens in practice: discounts by approver

| Approver | Deals | Range | Median |
|---|---|---|---|
| none | 19 | 5.0-18.6% | 9.5% |
| Manager | 39 | 10.0-29.1% | 17.7% |
| VP Sales | 29 | 20.0-33.6% | 25.0% |
| CFO | 2 | 36.6-45.0% | 40.8% |

## Proposed approval matrix (defaults to adjust)

| Discount | Approver |
|---|---|
| 0-10% | none |
| 10-20% | Manager |
| 20-30% | VP Sales |
| 30%+ | CFO |

Non-standard terms (opt_out, mfn, uncapped_liability, free_months, ramp, termination_for_convenience, roadmap, custom_product, custom_delivery) go one level up [pack default] and to finance or legal, whatever the discount. Payment terms other than annual_upfront or net_30, terms outside 12-36 months and multi-year discounts more than 20 points above 12-month deals are flagged for review.

## Booked vs billed

- Possible leakage: **468,270**; possible timing differences: 109,463; possible overbilling (customer risk): 0.
- 18 exceptions in `reconciliation_exceptions.csv`, largest first.
- Method: invoices are spread over contract years by the days their service period overlaps each year; the year in progress is compared pro rata, with one billing period of slack. Tolerance 2.0% [pack default]; billing start gap over 30 days [pack default], read as a timing difference up to 90 days [pack default]; missing invoices read as timing up to 45 days [pack default].

- D0160 (Account 160): no invoice, possible leakage, 288,000. contract started 2025-02-19, 649 days ago, no invoice found.
- D0087 (Account 087): no invoice, possible leakage, 147,840. contract started 2026-02-03, 300 days ago, no invoice found.
- D0045 (Account 045): late billing start, possible timing difference — check the service start date, 25,750. billing starts 2025-08-14, 45 days after contract start 2025-06-30; check the service start date; the invoices follow the later date, so contract years are measured from it.
- D0010 (Account 010): late billing start, possible timing difference — check the service start date, 19,001. billing starts 2026-05-12, 45 days after contract start 2026-03-28; check the service start date; the invoices follow the later date, so contract years are measured from it.
- D0083 (Account 083): late billing start, possible timing difference — check the service start date, 15,896. billing starts 2025-04-30, 45 days after contract start 2025-03-16; check the service start date; the invoices follow the later date, so contract years are measured from it.
- D0076 (Account 076): late billing start, possible timing difference — check the service start date, 14,937. billing starts 2025-06-17, 45 days after contract start 2025-05-03; check the service start date; the invoices follow the later date, so contract years are measured from it.
- D0091 (Account 091): late billing start, possible timing difference — check the service start date, 10,251. billing starts 2025-08-15, 45 days after contract start 2025-07-01; check the service start date; the invoices follow the later date, so contract years are measured from it.
- D0066 (Account 066): late billing start, possible timing difference — check the service start date, 10,138. billing starts 2025-10-01, 45 days after contract start 2025-08-17; check the service start date; the invoices follow the later date, so contract years are measured from it.
- D0004 (Account 004): late billing start, possible timing difference — check the service start date, 9,764. billing starts 2026-03-28, 45 days after contract start 2026-02-11; check the service start date; the invoices follow the later date, so contract years are measured from it.
- D0025 (Account 025): uplift not applied, possible leakage, 7,560. year 2 billed 108,000 at the year 1 rate; contract has a 7% uplift.

## Recommendation candidates

- **this week:** Enforce discount approval in the quoting tool so a quote can't be sent without the required approver. Why: 32 of 110 won deals (29%) were approved below the level their discount needed. Measure: share of deals approved at the right level. Owner: RevOps. Effort: M.
- **this quarter:** Route every non-standard term and custom line through the deal desk before the quote is sent, as structured fields with a recorded approval; custom lines also get a product or engineering feasibility sign-off. Why: 5 deals carry non-standard terms or custom lines with no approval. Measure: share of non-standard deals with every approval recorded before close. Owner: deal desk and finance. Effort: M.
- **this week:** Finance to review the reconciliation exceptions, largest first **(decision for you)**. Why: 468,270 of possible leakage across 9 exceptions. Measure: amount confirmed and invoiced; exceptions closed. Owner: finance. Effort: M.
- **this quarter:** Require a discount reason code from 10% (multi-year, volume, competitive, reference, strategic). Why: 34 discounted deals (31% of won deals, flag above 20% [pack default]) have no reason, so discounts can't be tied to anything received in return. Measure: share of discounted deals with a reason code. Owner: RevOps. Effort: S.
- **this quarter:** Review R07's discounting with their manager; consider one approval level higher for a quarter **(decision for you)**. Why: average discount 25.5% across 17 deals, 1.67x the team average (flag at 1.5x with 5+ deals [pack default]). Measure: R07's average discount and win rate next quarter. Owner: sales leader. Effort: S.
- **this quarter:** Add an end-of-quarter guardrail: no new discount bands in the last two weeks without the next approver up **(decision for you)**. Why: deals closed in the last 14 days of a quarter averaged 22.4% off vs 13.9% otherwise (flag at 3+ points [pack default]). Measure: gap between late-quarter and other discounts. Owner: sales leader. Effort: S.
- **this quarter:** Publish discount bands tied to deal size and term, with a give-get list (longer term, prepayment, case study, volume commitment) **(decision for you)**. Why: deal size and term explain only 5% of discount variation (flag under 30% [pack default]). Measure: share of discount variation explained by size and term. Owner: RevOps and finance. Effort: M.
- **this week:** Lock list prices to the price book in the quoting tool. Why: 15 deals have a list or net price that doesn't match the price book or the discount. Measure: price mismatches per month. Owner: RevOps. Effort: S.
- **this quarter:** Review the 19 deals discounted just under the 20% approval line and consider approval by deal-level margin, not the discount line alone **(decision for you)**. Why: discounts cluster just under the 20% approval line: 19 won deals at 18-20% vs 6 at 20-22% (window 2 points [pack default]; flag at 5+ under and 3x as many under as over [pack default]). Measure: won deals just under vs just over the 20% line. Owner: RevOps and finance. Effort: S.
- **this quarter:** Review the 6 deals discounted just under the 30% approval line and consider approval by deal-level margin, not the discount line alone **(decision for you)**. Why: discounts cluster just under the 30% approval line: 6 won deals at 28-30% vs 1 at 30-32% (window 2 points [pack default]; flag at 5+ under and 3x as many under as over [pack default]). Measure: won deals just under vs just over the 30% line. Owner: RevOps and finance. Effort: S.
- **this quarter:** price_lock: make it a standard option with set rules, or stop granting it **(decision for you)**. Why: granted on 14 of 44 (32%) won deals in the Enterprise segment (flag at 20% of won deals, overall or in a segment with 10+ won deals [pack default]). Measure: share of won deals carrying price_lock as an exception. Owner: RevOps and finance. Effort: S.
- **this quarter:** payment terms: monthly: make it a standard option with set rules, or stop granting it **(decision for you)**. Why: granted on 10 of 44 (23%) won deals in the Enterprise segment (flag at 20% of won deals, overall or in a segment with 10+ won deals [pack default]). Measure: share of won deals carrying payment terms: monthly as an exception. Owner: RevOps and finance. Effort: S.
- **this quarter:** payment terms: net_60: make it a standard option with set rules, or stop granting it **(decision for you)**. Why: granted on 10 of 46 (22%) won deals in the Mid-market segment (flag at 20% of won deals, overall or in a segment with 10+ won deals [pack default]). Measure: share of won deals carrying payment terms: net_60 as an exception. Owner: RevOps and finance. Effort: S.
- **this quarter:** Make billing start a required field at close and pass the booked terms to billing before the first invoice. Why: some contracts started billing more than 30 days [pack default] after their start date. Measure: days from contract start to first invoice. Owner: RevOps and finance. Effort: S.

## Non-standard deal share

- 100 of 110 won deals (91%) carried at least one non-standard element; by value 90% of 10,994,180.

| Quarter | Non-standard | Share | By value | Every approval before signature |
|---|---|---|---|---|
| 2025-Q1 | 17 of 17 | 100% | 100% of 1,644,711 | not assessed |
| 2025-Q2 | 19 of 20 | 95% | 96% of 1,715,859 | not assessed |
| 2025-Q3 | 15 of 18 | 83% | 81% of 2,231,461 | not assessed |
| 2025-Q4 | 10 of 11 | 91% | 87% of 939,700 | not assessed |
| 2026-Q1 | 16 of 17 | 94% | 91% of 1,943,707 | not assessed |
| 2026-Q2 | 12 of 13 | 92% | 92% of 1,192,876 | not assessed |
| 2026-Q3 | 10 of 13 | 77% | 80% of 1,179,294 | not assessed |
| 2026-Q4 | 1 of 1 | 100% | 100% of 146,573 | not assessed |

- By type (a deal can count in several): discount above band 77, payment terms 44, term length or ramp 13, other term 32.
- Not assessed: billing frequency (needs each deal's billing frequency and the list of approved ones).
- Approvals: needs each deal's approver and approval date, or the approval requests log.
- Automatic renewals on unchanged terms: can't be told apart in this export, so any are still in the base.
- A low share can mean terms are agreed off the record: sample signed contracts each quarter.
