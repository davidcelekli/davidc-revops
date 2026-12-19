# Renewals

As of 2026-12-01. Read-only: nothing was changed in any system and no one was contacted.

Inputs: contracts (contracts.csv, 4 rows), opportunities (opportunities.csv, 4 rows), adoption (adoption.csv, 11 rows), activity (activity.csv, 6 rows).

Summary: 4 open contracts; 0 missed notice windows; 0 notices due in the next 14 days; 0 accounts needing action and 0 on the watch list; 0 renewal quotes over its uplift cap.

## Missed notice windows

None: no open contract has a notice deadline that has passed.

## Notices due soon

None in the next 14 days.

## Accounts at risk

Health score: each signal on 0-100, weighted usage 30 (25%), seat_utilisation 25 (20.8%), support 20 (16.7%), nps 15 (12.5%), late_payment 10 (8.3%), champion 20 (16.7%) [pack default, unsourced], over the signals each account has. The weights sum to 120, not 100: each is relative, and an account's score is divided by the weights of the signals it has, so only the shares in brackets count. The five usage, seat, support, NPS and payment weights make 100 and the champion's 20 sits on top, so the back-test, which leaves the champion out, keeps the same base. Green 80+, Yellow 60-79, Red under 60 [pack default]. Listed: red, or a champion or sponsor who left or went quiet for more than 60 days [pack default].

Back-test: not tested on your data: no signals file, so there is no score to test.

Not assessed: no signals or contacts file.

## Renewal calendar

Renewals by bucket (open contracts, plus Past renewal: past the renewal date with no renewal recorded) [pack default T-30/T-60/T-90]: T-30 1, T-60 0, T-90 1, Later 2, Past renewal 0.
Notice deadline = renewal date - notice days, for calendar-day notice ("computed"). Business-day notice gets no date: count it with the contract's own calendar. "not found" means a source was read and holds no value; "not assessed" means no deadline could be worked out, and its reason follows it, such as conflicting values (listed under Data notes), an unreadable notice period or no renewal date.

| Renewal | Days | Bucket | Account | Contract | Owner | Auto-renew | Notice deadline | Annual value | Check |
|---|---|---|---|---|---|---|---|---|---|
| 2026-12-20 | 19 | T-30 | Sorrelby | K-03 | Tom Reyes | not assessed (no auto_renew column in contracts.csv) | not assessed: notice period (no notice_days column in contracts.csv) | $64,000 | - |
| 2027-02-01 | 62 | T-90 | Hazelmoor | K-01 | Ines Vale | not assessed (no auto_renew column in contracts.csv) | not assessed: notice period (no notice_days column in contracts.csv) | $48,000 | - |
| 2027-05-15 | 165 | Later | Pennick | K-02 | Ines Vale | not assessed (no auto_renew column in contracts.csv) | not assessed: notice period (no notice_days column in contracts.csv) | $30,000 | - |
| 2027-11-03 | 337 | Later | Wrenfold | K-04 | Tom Reyes | not assessed (no auto_renew column in contracts.csv) | not assessed: notice period (no notice_days column in contracts.csv) | $22,000 | - |

## Auto-renew traps

Auto-renewing open contracts whose notice deadline has passed (Missed window) or falls within 30 days (Deadline close) [pack default window]. With no notice basis, the calendar-day date is the latest possible one; if a business-day reading (notice days x 7/5, rounded up, holidays ignored) falls in the window or has passed, it is At risk if business days; a stated business-day notice is checked the same way, with no calendar date. A notice only works if it follows the contract's own notice terms (who, how, where).

None found.

Count by hand (no exact date is given):

- Sorrelby (K-03), renews 2026-12-20: notice period not assessed and auto-renew not assessed: if it renews on its own, any notice may already be due; read the contract's renewal clause
- Hazelmoor (K-01), renews 2027-02-01: notice period not assessed and auto-renew not assessed: if it renews on its own, any notice may already be due; read the contract's renewal clause
- Pennick (K-02), renews 2027-05-15: notice period not assessed and auto-renew not assessed: if it renews on its own, any notice may already be due; read the contract's renewal clause

## Uplift

No contract has both a planned renewal price and an uplift cap or escalator to compare.

Not compared: not assessed: planned renewal price (4).

ARR at stake by bucket (annual value of open contracts and of those past their renewal date with no renewal recorded; each currency on its own):

| Bucket | Currency | Contracts | Annual value | Cap allows (contracts) | Planned (contracts) |
|---|---|---|---|---|---|
| T-30 | USD | 1 | 64,000 | no usable cap | 0 (0) |
| T-90 | USD | 1 | 48,000 | no usable cap | 0 (0) |
| Later | USD | 2 | 52,000 | no usable cap | 0 (0) |

Cap allows is the most the price may rise, added up over the contracts with a usable cap (their number is in brackets). The other contracts have no cap on file or one that can't be used: that is not a cap of 0.

## Retention

Not assessed: no arr_movements file.

## Renewal opportunities and expansion ownership

Renewals due in the next 180 days need a renewal opportunity created at least 120 days before the renewal date [pack default from the operator's T-120; no benchmark exists]; self-serve and pay-as-you-go contracts renew in billing and are not checked.

Median lead time 495 days (renewal date - opportunity created, n=1); under 120 days: 0.0% (0 of 1; 95% CI 0.0-79.3%; small sample); 2 renewals with no opportunity counted apart. Worked lead time (renewal date - first activity on the opportunity): not assessed: the opportunities have no first activity date column.

Renewal opportunities that name a contract or account in the contracts file: 25.0% (1 of 4; 95% CI 4.6-69.9%; small sample).

| Contract | Account | Renewal | Days | Opportunity | Lead days | Flag |
|---|---|---|---|---|---|---|
| K-03 | Sorrelby | 2026-12-20 | 19 |  |  | No renewal opportunity |
| K-01 | Hazelmoor | 2027-02-01 | 62 |  |  | No renewal opportunity |

Won new business with no renewal opportunity created within 1 day of close (last 12 months): none.

Expansion ownership (0 open expansion opportunities; no written rule given, so only a missing owner role or mixed roles within a segment are flagged: there is no single right owner):

No ownership gaps found.

## Adoption depth, contact and churn reasons

### Product adoption depth

Units in active use in the window / units bought, per account and unit (wiki working definition): licences with a qualifying action / licensed seats, products above a minimum use / products on the contract. Source: adoption file; window 30 days. Left out: 1 still onboarding (under 90 days [pack default] or marked so), 1 test or sandbox rows.

| Unit | Accounts | Bought | In active use | Depth | Median account |
|---|---|---|---|---|---|
| api keys | 1 | 1 | 1 | 100.0% | 100.0% |
| products | 2 | 4 | 3 | 75.0% | 75.0% |
| seats | 3 | 250 | 119 | 47.6% | 55.0% |

Lowest depth:

| Account | Unit | Depth | Bought | In use | Change (points) | Renewal |
|---|---|---|---|---|---|---|
| Sorrelby | seats | 25.0% | 120 | 30 | - | 2026-12-20 |
| Sorrelby | products | 50.0% | 2 | 1 | - | 2026-12-20 |
| Hazelmoor | seats | 55.0% | 80 | 44 | -20.0 | 2027-02-01 |
| Pennick | seats | 90.0% | 50 | 45 | - | 2027-05-15 |
| Pennick | api keys | 100.0% | 1 | 1 | - | 2027-05-15 |
| Pennick | products | 100.0% | 2 | 2 | - | 2027-05-15 |

Limits: a login is not adoption: depth is only as good as the action that counts as active in your data. No benchmark across companies exists.

### Contact only at renewal

Customer accounts with no logged meeting: 33.3% (1 of 3; 95% CI 6.1-79.2%; small sample) in the last 90 days, 66.7% (2 of 3; 95% CI 20.8-93.9%; small sample) in the last 60 days. New customers (contract started in the last 90 days) left out: 1.

| Account | Owner | Last meeting | Days since | Renewal | Flag |
|---|---|---|---|---|---|
| Sorrelby | Tom Reyes | 2026-06-02 | 182 | 2026-12-20 | no meeting in 90 days |
| Hazelmoor | Ines Vale | 2026-09-18 | 74 | 2027-02-01 | no meeting in 60 days |

Activity types not read as a meeting: Email (1). Add any that are to meeting types.

Limits: meetings that were held but not logged look like no contact: sync calendars first; pooled or in-product contact for small accounts is not a meeting.

### Churn reasons

Lost renewals 2025-12-02 to 2026-12-01 (renewal opportunities): 3. Blank or catch-all reason: 66.7% (2 of 3; 95% CI 20.8-93.9%; small sample) (1 blank, 1 catch-all).
- Churn outcome filled: 66.7% (2 of 3; 95% CI 20.8-93.9%; small sample)
- Avoidable or unavoidable flag filled: 33.3% (1 of 3; 95% CI 6.1-79.2%; small sample)
- Written explanation filled: 33.3% (1 of 3; 95% CI 6.1-79.2%; small sample)

## Data notes

Nothing to note.
