# Customer health matrix

As of 2026-12-01. Mode: pack default (no profile and only the built-in signals: the score is the pack's health score; state a profile to fit it). Weights used: start.

## Profile

| Dimension | Value | How |
|---|---|---|
| pricing | hybrid | detected: commitments and seat columns |
| motion |  | not stated |
| segment |  | not stated |
| product |  | not stated |

## 1. Definition

| Item | Value |
|---|---|
| Unit scored | account |
| Scale | 0-100 |
| Bands | Green 80-100, Yellow 60-80, Red 0-60 |
| Refresh | each run; keep monthly snapshots so the score can be tested |
| Not scored | accounts paying for fewer than 4 months (left out of the calibration) |
| Band needs | 50% of the weight present |
| Outcome it predicts | churn, or a month's contraction of 20% or more of the account's ARR, read 120 days ahead |
| Owner of definition | CS operations |
| Owner of actions | the account's CSM |

## 2. Inputs and weights

| Signal | Group | Weight | Share | Direction | Scale | Fits profile | Source |
|---|---|---|---|---|---|---|---|
| Usage trend (logins this 30 days vs the last) (`usage`) | Product use | 30 | 25.0% | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Seat utilisation (seats used / bought) (`seat_utilisation`) | Adoption depth | 25 | 20.8% | higher is healthier | built-in | yes | [company](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/product-adoption-depth.md) |
| Support load (open tickets) (`support`) | Support | 20 | 16.7% | test the direction | built-in | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Willingness to recommend (NPS answer) (`nps`) | Sentiment | 15 | 12.5% | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Payment behaviour (days late) (`late_payment`) | Commercial | 10 | 8.3% | test the direction | built-in | yes | [pack default](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/customer-health-score-spec.md) |
| Champion or sponsor still there and active (`champion`) | Relationship | 20 | 16.7% | higher is healthier | built-in | yes | [practitioner](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Consumption vs commitment (burn ratio, capped at 1) (`commitment_burn`) | Commercial | 0 | not in score | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/commitment-burn-rate.md) |
| Support load within the account's value tier (open tickets ranked in its third) (`support_by_tier`) | Support | 0 | not in score | lower | percentile within tier (annual value thirds) | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |

Start weights are [pack default]: shapes to copy, not proven weights. The calibration below says which ones the history supports.

## Flags

- **note**: logins are not adoption: count actions tied to the use case where you have them
- **note**: commitment burn is available and calibrated below, but not in the score: state pricing usage or hybrid in a profile to score it

## 3. Bands and actions

| Band | Trigger | Action | Owner | Within (days) |
|---|---|---|---|---|
| Green | none | normal cadence; look for expansion | CSM |  |
| Yellow | entered yellow, or fell 10+ points in 30 days | extra check-in; review the success plan | CSM | 14 |
| Red | entered red | risk plan with the manager; executive sponsor call | CSM and CS manager | 7 |
| Any | renewal within 120 days and not green | add to the renewal risk review | renewal owner | weekly |
| Any (usage) | burn ratio 1.2+ or run-out before renewal | open the early-renewal talk with a bigger commitment | account owner | 14 |

## 4. Calibration

Each account's signals 120 days before its outcome (churn, or a month's contraction of 20% or more of the account's ARR), movements 2025-01 to 2026-11: 11 churns and 0 contractions. Left out: 1 unavoidable churns, 0 outcomes on accounts too new. AUC is the chance an account that churned or shrank scored below one that stayed (0.5 is a coin toss; about 0.7 or more is useful, a practitioner bar from simulated data). A signal predicts only when its AUC is outside the coin-toss band (0.5 plus or minus 1.96 no-signal standard errors for its sample). Lift is the event rate of the lowest-scoring third over the rate of all.

| Signal | Accounts | Events | AUC | Lift (lowest third) | Verdict | Recommended weight |
|---|---|---|---|---|---|---|
| usage | 58 | 11 | 0.92 | 2.64 | predicts | 21 |
| seat_utilisation | 58 | 11 | 0.90 | 2.64 | predicts | 20 |
| support | 58 | 11 | 0.90 | 2.64 | predicts | 20 |
| nps | 58 | 11 | 0.92 | 2.64 | predicts | 21 |
| late_payment | 58 | 11 | 0.90 | 2.64 | predicts | 20 |
| champion | 0 | 0 |  |  | not tested |  |
| commitment_burn | 2 | 0 |  |  | not tested |  |
| support_by_tier | 47 | 0 |  |  | not tested |  |
| whole score | 58 | 11 | 0.92 | 2.64 | predicts |  |

Recommendation: Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them. usage alone (AUC 0.92) does as well as the whole score (AUC 0.92): the simpler rule is the better tool.

## Accounts

Every account with a signal, lowest score first. Snapshot is the latest signal date used: an old one usually means the account has already left (the at-risk list keeps only accounts with an open contract).

| Account | Score | Band | Coverage | Snapshot | Signals |
|---|---|---|---|---|---|
| Pinecrest | 17 | Red | 0.833 | 2026-11-30 | usage 11.5; seat_utilisation 20; support 30; nps 10; late_payment 10 |
| Wrenfield | 17.6 | Red | 0.833 | 2025-09-30 | usage 12.4; seat_utilisation 21.7; support 30; nps 10; late_payment 10 |
| Dunlin Freight | 17.7 | Red | 0.833 | 2026-07-31 | usage 14.7; seat_utilisation 19; support 30; nps 10; late_payment 10 |
| Ambergate | 18.4 | Red | 0.833 | 2026-03-31 | usage 10.9; seat_utilisation 26.7; support 30; nps 10; late_payment 10 |
| Corrigan Mills | 18.9 | Red | 0.833 | 2026-06-30 | usage 16.5; seat_utilisation 22; support 30; nps 10; late_payment 10 |
| Yarrowby | 20.3 | Red | 0.833 | 2025-10-31 | usage 20.7; seat_utilisation 22.5; support 30; nps 10; late_payment 10 |
| Vexmoor | 21.2 | Red | 0.833 | 2025-07-31 | usage 22.9; seat_utilisation 23.3; support 30; nps 10; late_payment 10 |
| Fernhollow | 21.8 | Red | 0.833 | 2026-08-31 | usage 27.6; seat_utilisation 20; support 30; nps 10; late_payment 10 |
| Blythe & Co | 22.4 | Red | 0.833 | 2026-05-31 | usage 21.4; seat_utilisation 30; support 30; nps 10; late_payment 10 |
| Zephyr Lane | 23.7 | Red | 0.833 | 2026-01-31 | usage 23; seat_utilisation 33.3; support 30; nps 10; late_payment 10 |
| Lakemont | 73 | Yellow | 1 | 2026-11-30 | usage 93.8; seat_utilisation 82; support 100; nps 60; late_payment 100; champion 0 |
| Cindermoor | 83.4 | Green | 0.833 | 2025-08-31 | usage 100; seat_utilisation 81.7; support 70; nps 60; late_payment 100 |
| Brookvale Data | 83.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 83.3; support 70; nps 60; late_payment 100 |
| Quayside | 85.1 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 88.3; support 70; nps 60; late_payment 100 |
| Torwick | 85.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 70; nps 60; late_payment 100 |
| Venworth | 85.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 70; nps 60; late_payment 100 |
| Tarnby Labs | 85.9 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 91.7; support 70; nps 60; late_payment 100 |
| Belfield | 86.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 95; support 70; nps 60; late_payment 100 |
| Westmere | 86.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 95; support 70; nps 60; late_payment 100 |
| Ashlowe Works | 87.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 97; support 70; nps 60; late_payment 100 |
| Marlow | 89 | Green | 1 | 2026-11-30 | usage 100; seat_utilisation 95; support 100; nps 100; late_payment 100; champion 40 |
| Tormere | 89.3 | Green | 0.833 | 2026-11-30 | usage 99; seat_utilisation 82.5; support 70; nps 100; late_payment 100 |
| Belley | 89.6 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 82.5; support 70; nps 100; late_payment 100 |
| Fenstone | 89.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 83.3; support 70; nps 100; late_payment 100 |
| Gilholm | 90.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 85; support 70; nps 100; late_payment 100 |
| Tidewell | 90.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 85; support 70; nps 100; late_payment 100 |
| Umberlane | 90.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 85; support 100; nps 60; late_payment 100 |
| Glenrock | 91.1 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 88.3; support 100; nps 60; late_payment 100 |
| Jarholm | 91.1 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 88.3; support 100; nps 60; late_payment 100 |
| Ashholm | 91.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 100; nps 60; late_payment 100 |
| Dellowmere Metering | 91.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 70; nps 100; late_payment 100 |
| Elmstead | 91.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 70; nps 100; late_payment 100 |
| Harborview | 91.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 70; nps 100; late_payment 100 |
| Merley | 91.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 70; nps 100; late_payment 100 |
| Ashgate | 91.8 | Green | 0.833 | 2026-11-30 | usage 98.9; seat_utilisation 92.5; support 70; nps 100; late_payment 100 |
| Drakeshaw | 91.8 | Green | 0.833 | 2026-02-28 | usage 100; seat_utilisation 91; support 100; nps 60; late_payment 100 |
| Juniper | 91.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 91; support 100; nps 60; late_payment 100 |
| Grisedale | 91.9 | Green | 0.833 | 2026-04-30 | usage 100; seat_utilisation 91.7; support 70; nps 100; late_payment 100 |
| Northgate | 91.9 | Green | 1 | 2026-11-30 | usage 100; seat_utilisation 85; support 100; nps 60; late_payment 100; champion 100 |
| Copperfield | 92.3 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 93.3; support 70; nps 100; late_payment 100 |
| Fenbrook | 92.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 95; support 70; nps 100; late_payment 100 |
| Rowan | 93.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 96.7; support 70; nps 100; late_payment 100 |
| Venholm | 93.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 96.7; support 100; nps 60; late_payment 100 |
| Kestrel | 93.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 98; support 100; nps 60; late_payment 100 |
| Fairhaven | 93.9 | Green | 0.833 | 2026-11-30 | usage 88; seat_utilisation 90; support 100; nps 100; late_payment 100 |
| Dunmore | 94.7 | Green | 1 | 2026-11-30 | usage 100; seat_utilisation 98.3; support 100; nps 60; late_payment 100; champion 100 |
| Dunmere | 96.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 85; support 100; nps 100; late_payment 100 |
| Kelbrook | 96.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 85; support 100; nps 100; late_payment 100 |
| Ostfield | 96.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 85; support 100; nps 100; late_payment 100 |
| Vantage Row | 96.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 87; support 100; nps 100; late_payment 100 |
| Brisklane | 97.2 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 89; support 100; nps 100; late_payment 100 |
| Ostbrook | 97.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 100; nps 100; late_payment 100 |
| Ralgate | 97.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 100; nps 100; late_payment 100 |
| Torworth | 97.5 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 90; support 100; nps 100; late_payment 100 |
| Oakridge | 97.9 | Green | 1 | 2026-11-30 | usage 100; seat_utilisation 90; support 100; nps 100; late_payment 100; champion 100 |
| Sundial GmbH | 97.9 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 91.7; support 100; nps 100; late_payment 100 |
| Ivydale | 98 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 92; support 100; nps 100; late_payment 100 |
| Ivofield | 98.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 95; support 100; nps 100; late_payment 100 |
| Eastcote | 99.8 | Green | 0.833 | 2026-11-30 | usage 100; seat_utilisation 99; support 100; nps 100; late_payment 100 |
| Alderbank | 100 | Green | 1 | 2026-11-30 | usage 100; seat_utilisation 100; support 100; nps 100; late_payment 100; champion 100 |
