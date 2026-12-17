# Customer health matrix

As of 2026-12-01. Mode: fitted to your profile. Weights used: start.

## Profile

| Dimension | Value | How |
|---|---|---|
| pricing | seat | stated |
| motion | sales-led | stated |
| segment |  | not stated |
| product | application | stated |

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
| Usage trend (logins this 30 days vs the last) (`usage`) | Product use | 30 | 21.4% | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Seat utilisation (seats used / bought) (`seat_utilisation`) | Adoption depth | 25 | 17.9% | higher is healthier | built-in | yes | [company](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/product-adoption-depth.md) |
| Support load (open tickets) (`support`) | Support | 20 | 14.3% | test the direction | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Willingness to recommend (NPS answer) (`nps`) | Sentiment | 15 | 10.7% | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Payment behaviour (days late) (`late_payment`) | Commercial | 10 | 7.1% | test the direction | built-in | yes | [pack default](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/customer-health-score-spec.md) |
| Champion or sponsor still there and active (`champion`) | Relationship | 20 | 14.3% | higher is healthier | built-in | yes | [practitioner](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Integrations live (share of the key integrations when listed) (`integrations_live`) | Adoption depth | 20 | 14.3% | higher | percentile | no | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Support load within the account's value tier (open tickets ranked in its third) (`support_by_tier`) | Support | 0 | not in score | lower | percentile within tier (annual value thirds) | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |

Start weights are [pack default]: shapes to copy, not proven weights. The calibration below says which ones the history supports.

## Flags

- **note**: logins are not adoption: count actions tied to the use case where you have them
- **mismatch**: Integrations live (share of the key integrations when listed) is scored, but it does not fit this business (product application); it is left out of the score unless you weight it yourself (you did)
- **predicts nothing**: usage predicts nothing on this history (AUC 0.62, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it
- **predicts nothing**: seat_utilisation predicts nothing on this history (AUC 0.55, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it
- **predicts nothing**: support predicts nothing on this history (AUC 0.53, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it
- **wrong direction**: nps points the wrong way (AUC 0.37, below the coin-toss band): accounts scoring better on it churned more; test the reverse direction before weighting it
- **predicts nothing**: late_payment predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it
- **predicts nothing**: support_by_tier predicts nothing on this history (AUC 0.42, inside the coin-toss band 0.37-0.63 for this sample): drop it or rework it

## 3. Bands and actions

| Band | Trigger | Action | Owner | Within (days) |
|---|---|---|---|---|
| Green | none | normal cadence; look for expansion | CSM |  |
| Yellow | entered yellow, or fell 10+ points in 30 days | extra check-in; review the success plan | CSM | 14 |
| Red | entered red | risk plan with the manager; executive sponsor call | CSM and CS manager | 7 |
| Any | renewal within 120 days and not green | add to the renewal risk review | renewal owner | weekly |

## 4. Calibration

Each account's signals 120 days before its outcome (churn, or a month's contraction of 20% or more of the account's ARR), movements 2025-06 to 2026-09: 29 churns and 0 contractions. Left out: 0 unavoidable churns, 0 outcomes on accounts too new. AUC is the chance an account that churned or shrank scored below one that stayed (0.5 is a coin toss; about 0.7 or more is useful, a practitioner bar from simulated data). A signal predicts only when its AUC is outside the coin-toss band (0.5 plus or minus 1.96 no-signal standard errors for its sample). Lift is the event rate of the lowest-scoring third over the rate of all.

| Signal | Accounts | Events | AUC | Lift (lowest third) | Verdict | Recommended weight |
|---|---|---|---|---|---|---|
| usage | 94 | 29 | 0.62 | 1.72 | predicts nothing | 0 |
| seat_utilisation | 94 | 29 | 0.55 | 1.01 | predicts nothing | 0 |
| support | 94 | 29 | 0.53 | 1.08 | predicts nothing | 0 |
| nps | 94 | 29 | 0.37 | 0.69 | points the wrong way | 0 |
| late_payment | 94 | 29 | 0.50 | 1 | predicts nothing | 0 |
| champion | 0 | 0 |  |  | not tested |  |
| integrations_live | 94 | 29 | 0.66 | 1.22 | predicts | 100 |
| support_by_tier | 94 | 29 | 0.42 | 1.01 | predicts nothing | 0 |
| whole score | 94 | 29 | 0.80 | 1.72 | predicts |  |

Recommendation: Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them.

## Accounts

Every account with a signal, lowest score first. Snapshot is the latest signal date used: an old one usually means the account has already left (the at-risk list keeps only accounts with an open contract).

| Account | Score | Band | Coverage | Snapshot | Signals |
|---|---|---|---|---|---|
| Bridge 04 | 57.3 | Red | 0.857 | 2026-11-30 | usage 56; seat_utilisation 92.3; support 30; nps 60; late_payment 100; integrations_live 19.5 |
| Corner 08 | 59.2 | Red | 0.857 | 2026-04-30 | usage 49; seat_utilisation 81.8; support 30; nps 100; late_payment 100; integrations_live 24.7 |
| Bridge 05 | 60.6 | Yellow | 0.857 | 2026-11-30 | usage 41; seat_utilisation 100; support 30; nps 60; late_payment 100; integrations_live 52.3 |
| Corner 02 | 60.7 | Yellow | 0.857 | 2026-04-30 | usage 33; seat_utilisation 100; support 70; nps 60; late_payment 100; integrations_live 24.7 |
| Corner 17 | 63.4 | Yellow | 0.857 | 2026-11-30 | usage 33; seat_utilisation 92.9; support 100; nps 60; late_payment 100; integrations_live 19.5 |
| Corner 03 | 64.1 | Yellow | 0.857 | 2026-05-31 | usage 40; seat_utilisation 83.3; support 70; nps 60; late_payment 100; integrations_live 55.6 |
| Corner 10 | 65.3 | Yellow | 0.857 | 2026-06-30 | usage 35; seat_utilisation 92.3; support 70; nps 60; late_payment 100; integrations_live 59.2 |
| Corner 14 | 66 | Yellow | 0.857 | 2026-04-30 | usage 34; seat_utilisation 100; support 100; nps 60; late_payment 100; integrations_live 24.7 |
| Corner 32 | 66.3 | Yellow | 0.857 | 2026-11-30 | usage 93; seat_utilisation 90.9; support 30; nps 60; late_payment 100; integrations_live 19.5 |
| Summit 18 | 66.7 | Yellow | 0.857 | 2026-11-30 | usage 88; seat_utilisation 99.1; support 30; nps 60; late_payment 100; integrations_live 19.5 |
| Bridge 03 | 67.8 | Yellow | 0.857 | 2026-05-31 | usage 49; seat_utilisation 91.7; support 100; nps 60; late_payment 100; integrations_live 23.5 |
| Corner 15 | 67.8 | Yellow | 0.857 | 2026-11-30 | usage 50; seat_utilisation 91.7; support 70; nps 60; late_payment 100; integrations_live 52.3 |
| Corner 04 | 67.9 | Yellow | 0.857 | 2026-06-30 | usage 41; seat_utilisation 100; support 70; nps 100; late_payment 100; integrations_live 25.7 |
| Summit 02 | 68 | Yellow | 0.857 | 2026-04-30 | usage 100; seat_utilisation 100; support 30; nps 60; late_payment 100; integrations_live 8 |
| Corner 05 | 68.2 | Yellow | 0.857 | 2026-07-31 | usage 59; seat_utilisation 92.9; support 70; nps 60; late_payment 100; integrations_live 39.6 |
| Bridge 08 | 68.8 | Yellow | 0.857 | 2026-11-30 | usage 83; seat_utilisation 90.9; support 30; nps 100; late_payment 100; integrations_live 19.5 |
| Corner 13 | 68.9 | Yellow | 0.857 | 2026-03-31 | usage 51; seat_utilisation 90; support 70; nps 60; late_payment 100; integrations_live 59.1 |
| Corner 06 | 71.3 | Yellow | 0.857 | 2026-08-31 | usage 56; seat_utilisation 100; support 100; nps 60; late_payment 100; integrations_live 23.5 |
| Summit 05 | 71.6 | Yellow | 0.857 | 2026-07-31 | usage 100; seat_utilisation 99; support 30; nps 100; late_payment 100; integrations_live 0.7 |
| Summit 04 | 71.7 | Yellow | 0.857 | 2026-06-30 | usage 100; seat_utilisation 99.5; support 30; nps 100; late_payment 100; integrations_live 0.7 |
| Summit 10 | 72.2 | Yellow | 0.857 | 2026-06-30 | usage 100; seat_utilisation 99; support 30; nps 100; late_payment 100; integrations_live 4.6 |
| Summit 26 | 72.4 | Yellow | 0.857 | 2026-11-30 | usage 88; seat_utilisation 100; support 30; nps 60; late_payment 100; integrations_live 52.3 |
| Bridge 01 | 72.6 | Yellow | 0.857 | 2026-03-31 | usage 46; seat_utilisation 90; support 100; nps 60; late_payment 100; integrations_live 59.1 |
| Corner 11 | 73.2 | Yellow | 0.857 | 2026-07-31 | usage 45; seat_utilisation 85.7; support 100; nps 100; late_payment 100; integrations_live 39.6 |
| Corner 23 | 73.4 | Yellow | 0.857 | 2026-11-30 | usage 82; seat_utilisation 85.7; support 30; nps 60; late_payment 100; integrations_live 85.2 |
| Corner 16 | 73.5 | Yellow | 0.857 | 2026-11-30 | usage 54; seat_utilisation 92.3; support 100; nps 100; late_payment 100; integrations_live 19.5 |
| Summit 12 | 73.6 | Yellow | 0.857 | 2026-08-31 | usage 100; seat_utilisation 100; support 70; nps 60; late_payment 100; integrations_live 1.5 |
| Civic 03 | 73.7 | Yellow | 0.857 | 2026-11-30 | usage 87; seat_utilisation 83.3; support 30; nps 100; late_payment 100; integrations_live 52.3 |
| Twofold | 73.8 | Yellow | 1 | 2026-11-30 | usage 88; seat_utilisation 80; support 70; nps 60; late_payment 100; champion 100; integrations_live 19.5 |
| Summit 07 | 73.9 | Yellow | 0.857 | 2026-03-31 | usage 100; seat_utilisation 99.5; support 70; nps 60; late_payment 100; integrations_live 3.8 |
| Summit 01 | 74 | Yellow | 0.857 | 2026-03-31 | usage 100; seat_utilisation 100; support 70; nps 60; late_payment 100; integrations_live 3.8 |
| Corner 31 | 74.3 | Yellow | 0.857 | 2026-11-30 | usage 91; seat_utilisation 100; support 70; nps 60; late_payment 100; integrations_live 19.5 |
| Bridge 07 | 75.9 | Yellow | 0.857 | 2026-11-30 | usage 94; seat_utilisation 80; support 70; nps 100; late_payment 100; integrations_live 19.5 |
| Corner 33 | 76.1 | Yellow | 0.857 | 2026-11-30 | usage 90; seat_utilisation 83.3; support 70; nps 60; late_payment 100; integrations_live 52.3 |
| Corner 42 | 76.1 | Yellow | 0.857 | 2026-11-30 | usage 92; seat_utilisation 86.7; support 30; nps 60; late_payment 100; integrations_live 85.2 |
| Corner 26 | 76.5 | Yellow | 0.857 | 2026-11-30 | usage 93; seat_utilisation 81.8; support 70; nps 60; late_payment 100; integrations_live 52.3 |
| Corner 28 | 77 | Yellow | 0.857 | 2026-11-30 | usage 86; seat_utilisation 92.3; support 70; nps 60; late_payment 100; integrations_live 52.3 |
| Summit 28 | 77.2 | Yellow | 0.857 | 2026-11-30 | usage 83; seat_utilisation 99.6; support 70; nps 100; late_payment 100; integrations_live 19.5 |
| Corner 34 | 77.8 | Yellow | 0.857 | 2026-11-30 | usage 96; seat_utilisation 92.3; support 30; nps 100; late_payment 100; integrations_live 52.3 |
| Summit 32 | 77.9 | Yellow | 0.857 | 2026-11-30 | usage 86; seat_utilisation 99.1; support 70; nps 100; late_payment 100; integrations_live 19.5 |
| Summit 13 | 78.1 | Yellow | 0.857 | 2026-11-30 | usage 99; seat_utilisation 99.1; support 70; nps 100; late_payment 100; integrations_live 1.6 |
| Corner 35 | 78.3 | Yellow | 0.857 | 2026-11-30 | usage 85; seat_utilisation 100; support 70; nps 60; late_payment 100; integrations_live 52.3 |
| Summit 15 | 78.5 | Yellow | 0.857 | 2026-11-30 | usage 100; seat_utilisation 99.5; support 70; nps 100; late_payment 100; integrations_live 1.6 |
| Summit 34 | 78.6 | Yellow | 0.857 | 2026-11-30 | usage 93; seat_utilisation 100; support 30; nps 100; late_payment 100; integrations_live 52.3 |
| Summit 09 | 78.7 | Yellow | 0.857 | 2026-05-31 | usage 97; seat_utilisation 100; support 100; nps 60; late_payment 100; integrations_live 6.8 |
| Corner 07 | 78.8 | Yellow | 0.857 | 2026-03-31 | usage 44; seat_utilisation 100; support 100; nps 60; late_payment 100; integrations_live 87.1 |
| Plain 02 | 79.1 | Yellow | 0.857 | 2026-11-30 | usage 85; seat_utilisation 81.8; support 100; nps 100; late_payment 100; integrations_live 19.5 |
| Corner 22 | 79.2 | Yellow | 0.857 | 2026-11-30 | usage 97; seat_utilisation 92.3; support 100; nps 60; late_payment 100; integrations_live 19.5 |
| Corner 30 | 79.8 | Yellow | 0.857 | 2026-11-30 | usage 93; seat_utilisation 100; support 100; nps 60; late_payment 100; integrations_live 19.5 |
| Corner 21 | 80.4 | Green | 0.857 | 2026-11-30 | usage 82; seat_utilisation 91.7; support 100; nps 100; late_payment 100; integrations_live 19.5 |
| Plain 01 | 80.4 | Green | 0.857 | 2026-11-30 | usage 90; seat_utilisation 80; support 100; nps 60; late_payment 100; integrations_live 52.3 |
| Bridge 06 | 80.5 | Green | 0.857 | 2026-11-30 | usage 52; seat_utilisation 100; support 70; nps 100; late_payment 100; integrations_live 85.2 |
| Summit 29 | 80.5 | Green | 0.857 | 2026-11-30 | usage 96; seat_utilisation 99.6; support 100; nps 60; late_payment 100; integrations_live 19.5 |
| Summit 16 | 80.7 | Green | 0.857 | 2026-11-30 | usage 97; seat_utilisation 99.5; support 100; nps 60; late_payment 100; integrations_live 19.5 |
| Corner 01 | 81 | Green | 0.857 | 2026-03-31 | usage 41; seat_utilisation 90; support 100; nps 100; late_payment 100; integrations_live 87.1 |
| Summit 21 | 81.4 | Green | 0.857 | 2026-11-30 | usage 98; seat_utilisation 99.1; support 70; nps 60; late_payment 100; integrations_live 52.3 |
| Summit 33 | 81.4 | Green | 0.857 | 2026-11-30 | usage 100; seat_utilisation 99.1; support 100; nps 60; late_payment 100; integrations_live 19.5 |
| Civic 02 | 81.5 | Green | 0.857 | 2026-11-30 | usage 93; seat_utilisation 81.8; support 100; nps 60; late_payment 100; integrations_live 52.3 |
| Corner 12 | 81.9 | Green | 0.857 | 2026-08-31 | usage 39; seat_utilisation 100; support 100; nps 100; late_payment 100; integrations_live 83.1 |
| Summit 27 | 81.9 | Green | 0.857 | 2026-11-30 | usage 85; seat_utilisation 99.1; support 30; nps 100; late_payment 100; integrations_live 85.2 |
| Corner 36 | 82.2 | Green | 0.857 | 2026-11-30 | usage 86; seat_utilisation 93.3; support 70; nps 100; late_payment 100; integrations_live 52.3 |
| Corner 09 | 82.4 | Green | 0.857 | 2026-05-31 | usage 45; seat_utilisation 91.7; support 100; nps 100; late_payment 100; integrations_live 87 |
| Summit 14 | 82.5 | Green | 0.857 | 2026-11-30 | usage 96; seat_utilisation 99.5; support 100; nps 100; late_payment 100; integrations_live 1.6 |
| Corner 20 | 83 | Green | 0.857 | 2026-11-30 | usage 82; seat_utilisation 100; support 70; nps 60; late_payment 100; integrations_live 85.2 |
| Corner 41 | 83.1 | Green | 0.857 | 2026-11-30 | usage 89; seat_utilisation 100; support 30; nps 100; late_payment 100; integrations_live 85.2 |
| Summit 11 | 83.3 | Green | 0.857 | 2026-07-31 | usage 100; seat_utilisation 99.5; support 100; nps 100; late_payment 100; integrations_live 0.7 |
| Summit 03 | 83.5 | Green | 0.857 | 2026-05-31 | usage 96; seat_utilisation 100; support 100; nps 100; late_payment 100; integrations_live 6.8 |
| Summit 19 | 83.5 | Green | 0.857 | 2026-11-30 | usage 88; seat_utilisation 99.5; support 100; nps 100; late_payment 100; integrations_live 19.5 |
| Summit 06 | 83.6 | Green | 0.857 | 2026-08-31 | usage 100; seat_utilisation 100; support 100; nps 100; late_payment 100; integrations_live 1.5 |
| Corner 40 | 83.7 | Green | 0.857 | 2026-11-30 | usage 93; seat_utilisation 92.3; support 70; nps 100; late_payment 100; integrations_live 52.3 |
| Summit 08 | 83.7 | Green | 0.857 | 2026-04-30 | usage 96; seat_utilisation 100; support 100; nps 100; late_payment 100; integrations_live 8 |
| Bridge 02 | 83.9 | Green | 0.857 | 2026-04-30 | usage 56; seat_utilisation 90.9; support 100; nps 100; late_payment 100; integrations_live 81 |
| Corner 19 | 84.2 | Green | 0.857 | 2026-11-30 | usage 95; seat_utilisation 90; support 70; nps 60; late_payment 100; integrations_live 85.2 |
| Summit 24 | 84.6 | Green | 0.857 | 2026-11-30 | usage 90; seat_utilisation 100; support 100; nps 60; late_payment 100; integrations_live 52.3 |
| Corner 43 | 84.9 | Green | 0.857 | 2026-11-30 | usage 96; seat_utilisation 100; support 30; nps 100; late_payment 100; integrations_live 85.2 |
| Summit 36 | 85.2 | Green | 0.857 | 2026-11-30 | usage 93; seat_utilisation 99.6; support 70; nps 100; late_payment 100; integrations_live 52.3 |
| Summit 30 | 86 | Green | 0.857 | 2026-11-30 | usage 94; seat_utilisation 100; support 70; nps 60; late_payment 100; integrations_live 85.2 |
| Summit 22 | 86.1 | Green | 0.857 | 2026-11-30 | usage 96; seat_utilisation 100; support 100; nps 60; late_payment 100; integrations_live 52.3 |
| Summit 35 | 86.5 | Green | 0.857 | 2026-11-30 | usage 100; seat_utilisation 99.6; support 100; nps 100; late_payment 100; integrations_live 19.5 |
| Summit 20 | 87.3 | Green | 0.857 | 2026-11-30 | usage 100; seat_utilisation 99.1; support 70; nps 60; late_payment 100; integrations_live 85.2 |
| Summit 17 | 89 | Green | 0.857 | 2026-11-30 | usage 86; seat_utilisation 100; support 70; nps 100; late_payment 100; integrations_live 85.2 |
| Summit 23 | 89.1 | Green | 0.857 | 2026-11-30 | usage 89; seat_utilisation 99.1; support 100; nps 100; late_payment 100; integrations_live 52.3 |
| Corner 44 | 89.2 | Green | 0.857 | 2026-11-30 | usage 82; seat_utilisation 81.8; support 100; nps 100; late_payment 100; integrations_live 85.2 |
| Corner 24 | 89.5 | Green | 0.857 | 2026-11-30 | usage 88; seat_utilisation 100; support 70; nps 100; late_payment 100; integrations_live 85.2 |
| Civic 01 | 89.7 | Green | 0.857 | 2026-11-30 | usage 97; seat_utilisation 90; support 70; nps 100; late_payment 100; integrations_live 85.2 |
| Corner 25 | 89.7 | Green | 0.857 | 2026-11-30 | usage 99; seat_utilisation 90; support 100; nps 100; late_payment 100; integrations_live 52.3 |
| Corner 27 | 89.8 | Green | 0.857 | 2026-11-30 | usage 98; seat_utilisation 91.7; support 100; nps 100; late_payment 100; integrations_live 52.3 |
| Corner 38 | 89.9 | Green | 0.857 | 2026-11-30 | usage 99; seat_utilisation 90.9; support 100; nps 100; late_payment 100; integrations_live 52.3 |
| Corner 29 | 90.3 | Green | 0.857 | 2026-11-30 | usage 97; seat_utilisation 92.9; support 100; nps 60; late_payment 100; integrations_live 85.2 |
| Corner 39 | 90.5 | Green | 0.857 | 2026-11-30 | usage 92; seat_utilisation 100; support 100; nps 60; late_payment 100; integrations_live 85.2 |
| Corner 18 | 92.5 | Green | 0.857 | 2026-11-30 | usage 100; seat_utilisation 100; support 70; nps 100; late_payment 100; integrations_live 85.2 |
| Corner 37 | 92.6 | Green | 0.857 | 2026-11-30 | usage 97; seat_utilisation 80; support 100; nps 100; late_payment 100; integrations_live 85.2 |
| Summit 31 | 93.4 | Green | 0.857 | 2026-11-30 | usage 84; seat_utilisation 99.6; support 100; nps 100; late_payment 100; integrations_live 85.2 |
| Summit 25 | 97.1 | Green | 0.857 | 2026-11-30 | usage 99; seat_utilisation 99.1; support 100; nps 100; late_payment 100; integrations_live 85.2 |

## Segments

Everything above is the company-wide matrix, over all accounts. Each segment has its own weights, percentiles and bands, so a score of 70 in one does not mean the same risk as 70 in another. Compare bands across segments, not scores: the at-risk list is ranked by band, then annual value.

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

### Every account and the matrix it uses

| Account | Segment label | Matrix used | Why company-wide | Score | Band | Company-wide score |
|---|---|---|---|---|---|---|
| Bridge 01 | Partner | partner |  | 59.1 | Red | 72.6 |
| Bridge 02 | Partner | partner |  | 81 | Green | 83.9 |
| Bridge 03 | Partner | partner |  | 23.5 | Red | 67.8 |
| Bridge 04 | Partner | partner |  | 19.5 | Red | 57.3 |
| Bridge 05 | Partner | partner |  | 52.3 | Red | 60.6 |
| Bridge 06 | Partner | partner |  | 85.2 | Green | 80.5 |
| Bridge 07 | Partner | partner |  | 19.5 | Red | 75.9 |
| Bridge 08 | Partner | partner |  | 19.5 | Red | 68.8 |
| Civic 01 | Public sector | company-wide | segment not in the profile | 89.7 | Green | 89.7 |
| Civic 02 | Public sector | company-wide | segment not in the profile | 81.5 | Green | 81.5 |
| Civic 03 | Public sector | company-wide | segment not in the profile | 73.7 | Yellow | 73.7 |
| Corner 01 | SMB | small business |  | 41 | Red | 81 |
| Corner 02 | SMB | small business |  | 33 | Red | 60.7 |
| Corner 03 | SMB | small business |  | 40 | Red | 64.1 |
| Corner 04 | SMB | small business |  | 41 | Red | 67.9 |
| Corner 05 | SMB | small business |  | 59 | Red | 68.2 |
| Corner 06 | SMB | small business |  | 56 | Red | 71.3 |
| Corner 07 | SMB | small business |  | 44 | Red | 78.8 |
| Corner 08 | SMB | small business |  | 49 | Red | 59.2 |
| Corner 09 | SMB | small business |  | 45 | Red | 82.4 |
| Corner 10 | SMB | small business |  | 35 | Red | 65.3 |
| Corner 11 | SMB | small business |  | 45 | Red | 73.2 |
| Corner 12 | SMB | small business |  | 39 | Red | 81.9 |
| Corner 13 | SMB | small business |  | 51 | Red | 68.9 |
| Corner 14 | SMB | small business |  | 34 | Red | 66 |
| Corner 15 | SMB | small business |  | 50 | Red | 67.8 |
| Corner 16 | SMB | small business |  | 54 | Red | 73.5 |
| Corner 17 | SMB | small business |  | 33 | Red | 63.4 |
| Corner 18 | SMB | small business |  | 100 | Green | 92.5 |
| Corner 19 | SMB | small business |  | 95 | Green | 84.2 |
| Corner 20 | SMB | small business |  | 82 | Yellow | 83 |
| Corner 21 | SMB | small business |  | 82 | Yellow | 80.4 |
| Corner 22 | SMB | small business |  | 97 | Green | 79.2 |
| Corner 23 | SMB | small business |  | 82 | Yellow | 73.4 |
| Corner 24 | SMB | small business |  | 88 | Green | 89.5 |
| Corner 25 | SMB | small business |  | 99 | Green | 89.7 |
| Corner 26 | SMB | small business |  | 93 | Green | 76.5 |
| Corner 27 | SMB | small business |  | 98 | Green | 89.8 |
| Corner 28 | SMB | small business |  | 86 | Green | 77 |
| Corner 29 | SMB | small business |  | 97 | Green | 90.3 |
| Corner 30 | SMB | small business |  | 93 | Green | 79.8 |
| Corner 31 | SMB | small business |  | 91 | Green | 74.3 |
| Corner 32 | SMB | small business |  | 93 | Green | 66.3 |
| Corner 33 | SMB | small business |  | 90 | Green | 76.1 |
| Corner 34 | SMB | small business |  | 96 | Green | 77.8 |
| Corner 35 | SMB | small business |  | 85 | Green | 78.3 |
| Corner 36 | SMB | small business |  | 86 | Green | 82.2 |
| Corner 37 | SMB | small business |  | 97 | Green | 92.6 |
| Corner 38 | SMB | small business |  | 99 | Green | 89.9 |
| Corner 39 | SMB | small business |  | 92 | Green | 90.5 |
| Corner 40 | SMB | small business |  | 93 | Green | 83.7 |
| Corner 41 | SMB | small business |  | 89 | Green | 83.1 |
| Corner 42 | SMB | small business |  | 92 | Green | 76.1 |
| Corner 43 | SMB | small business |  | 96 | Green | 84.9 |
| Corner 44 | SMB | small business |  | 82 | Yellow | 89.2 |
| Plain 01 |  | company-wide | no segment | 80.4 | Green | 80.4 |
| Plain 02 |  | company-wide | no segment | 79.1 | Yellow | 79.1 |
| Summit 01 | Enterprise | enterprise |  | 10 | Red | 74 |
| Summit 02 | Enterprise | enterprise |  | 21.2 | Red | 68 |
| Summit 03 | Enterprise | enterprise |  | 17.7 | Red | 83.5 |
| Summit 04 | Enterprise | enterprise |  | 1.7 | Red | 71.7 |
| Summit 05 | Enterprise | enterprise |  | 1.9 | Red | 71.6 |
| Summit 06 | Enterprise | enterprise |  | 4 | Red | 83.6 |
| Summit 07 | Enterprise | enterprise |  | 10 | Red | 73.9 |
| Summit 08 | Enterprise | enterprise |  | 21.2 | Red | 83.7 |
| Summit 09 | Enterprise | enterprise |  | 17.7 | Red | 78.7 |
| Summit 10 | Enterprise | enterprise |  | 12.1 | Red | 72.2 |
| Summit 11 | Enterprise | enterprise |  | 1.9 | Red | 83.3 |
| Summit 12 | Enterprise | enterprise |  | 4 | Red | 73.6 |
| Summit 13 | Enterprise | enterprise |  | 4.3 | Red | 78.1 |
| Summit 14 | Enterprise | enterprise |  | 4.3 | Red | 82.5 |
| Summit 15 | Enterprise | enterprise |  | 4.3 | Red | 78.5 |
| Summit 16 | Enterprise | enterprise |  | 28.3 | Red | 80.7 |
| Summit 17 | Enterprise | enterprise |  | 89.1 | Green | 89 |
| Summit 18 | Enterprise | enterprise |  | 28.3 | Red | 66.7 |
| Summit 19 | Enterprise | enterprise |  | 28.3 | Red | 83.5 |
| Summit 20 | Enterprise | enterprise |  | 89.1 | Green | 87.3 |
| Summit 21 | Enterprise | enterprise |  | 60.9 | Yellow | 81.4 |
| Summit 22 | Enterprise | enterprise |  | 60.9 | Yellow | 86.1 |
| Summit 23 | Enterprise | enterprise |  | 60.9 | Yellow | 89.1 |
| Summit 24 | Enterprise | enterprise |  | 60.9 | Yellow | 84.6 |
| Summit 25 | Enterprise | enterprise |  | 89.1 | Green | 97.1 |
| Summit 26 | Enterprise | enterprise |  | 60.9 | Yellow | 72.4 |
| Summit 27 | Enterprise | enterprise |  | 89.1 | Green | 81.9 |
| Summit 28 | Enterprise | enterprise |  | 28.3 | Red | 77.2 |
| Summit 29 | Enterprise | enterprise |  | 28.3 | Red | 80.5 |
| Summit 30 | Enterprise | enterprise |  | 89.1 | Green | 86 |
| Summit 31 | Enterprise | enterprise |  | 89.1 | Green | 93.4 |
| Summit 32 | Enterprise | enterprise |  | 28.3 | Red | 77.9 |
| Summit 33 | Enterprise | enterprise |  | 28.3 | Red | 81.4 |
| Summit 34 | Enterprise | enterprise |  | 60.9 | Yellow | 78.6 |
| Summit 35 | Enterprise | enterprise |  | 28.3 | Red | 86.5 |
| Summit 36 | Enterprise | enterprise |  | 60.9 | Yellow | 85.2 |
| Twofold | Enterprise; SMB | company-wide | conflicting segments | 73.8 | Yellow | 73.8 |

## Segment: small business

As of 2026-12-01. Mode: fitted to this segment. Weights used: recommended.

### Profile

| Dimension | Value | How |
|---|---|---|
| pricing | seat | stated |
| motion | plg | stated |
| segment | smb | stated |
| product | application | stated |

### 1. Definition

| Item | Value |
|---|---|
| Unit scored | account |
| Scale | 0-100 |
| Bands | Green 85-100, Yellow 65-85, Red 0-65 |
| Refresh | each run; keep monthly snapshots so the score can be tested |
| Not scored | accounts paying for fewer than 4 months (left out of the calibration) |
| Band needs | 50% of the weight present |
| Outcome it predicts | churn, or a month's contraction of 20% or more of the account's ARR, read 120 days ahead |
| Owner of definition | CS operations |
| Owner of actions | the account's CSM |

### 2. Inputs and weights

| Signal | Group | Weight | Share | Direction | Scale | Fits profile | Source |
|---|---|---|---|---|---|---|---|
| Usage trend (logins this 30 days vs the last) (`usage`) | Product use | 100 | 83.3% | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Seat utilisation (seats used / bought) (`seat_utilisation`) | Adoption depth | 0 | not in score | higher is healthier | built-in | yes | [company](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/product-adoption-depth.md) |
| Support load (open tickets) (`support`) | Support | 0 | not in score | test the direction | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Willingness to recommend (NPS answer) (`nps`) | Sentiment | 0 | not in score | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Payment behaviour (days late) (`late_payment`) | Commercial | 0 | not in score | test the direction | built-in | yes | [pack default](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/customer-health-score-spec.md) |
| Champion or sponsor still there and active (`champion`) | Relationship | 20 | 16.7% | higher is healthier | built-in | yes | [practitioner](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Integrations live (share of the key integrations when listed) (`integrations_live`) | Adoption depth | 0 | not in score | higher | percentile | no | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Support load within the account's value tier (open tickets ranked in its third) (`support_by_tier`) | Support | 0 | not in score | lower | percentile within tier (annual value thirds) | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |

Start weights are [pack default]: shapes to copy, not proven weights. The calibration below says which ones the history supports.

### Flags

- **note**: logins are not adoption: count actions tied to the use case where you have them
- **mismatch**: Integrations live (share of the key integrations when listed) is scored, but it does not fit this business (product application); it is left out of the score
- **missing**: Active users trend fits this business (stated profile) but is not in your data: add it as a long-format signal (active_users_trend)
- **missing**: Expansion-ready usage (share of the plan limit used) fits this business (stated profile) but is not in your data: add it as a long-format signal (plan_limit_used)
- **predicts nothing**: seat_utilisation predicts nothing on this history (AUC 0.56, inside the coin-toss band 0.31-0.69 for this sample): drop it or rework it
- **predicts nothing**: support predicts nothing on this history (AUC 0.54, inside the coin-toss band 0.31-0.69 for this sample): drop it or rework it
- **predicts nothing**: nps predicts nothing on this history (AUC 0.48, inside the coin-toss band 0.31-0.69 for this sample): drop it or rework it
- **predicts nothing**: late_payment predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.31-0.69 for this sample): drop it or rework it
- **predicts nothing**: integrations_live predicts nothing on this history (AUC 0.39, inside the coin-toss band 0.31-0.69 for this sample): drop it or rework it
- **predicts nothing**: support_by_tier predicts nothing on this history (AUC 0.39, inside the coin-toss band 0.31-0.69 for this sample): drop it or rework it

### 3. Bands and actions

| Band | Trigger | Action | Owner | Within (days) |
|---|---|---|---|---|
| Green | none | normal cadence; look for expansion | CSM |  |
| Yellow | entered yellow, or fell 10+ points in 30 days | extra check-in; review the success plan | CSM | 14 |
| Red | entered red | risk plan with the manager; executive sponsor call | CSM and CS manager | 7 |
| Any | renewal within 120 days and not green | add to the renewal risk review | renewal owner | weekly |
| Red (SMB) | entered red | automated email and in-product contact; a person from the pooled team joins on the risk trigger | pooled CS | 7 |
| Any (PLG) | expansion-ready usage high and no owner | route the account to a person (product signals decide when a human joins) | sales assist | 7 |

### 4. Calibration

Each account's signals 120 days before its outcome (churn, or a month's contraction of 20% or more of the account's ARR), movements 2025-06 to 2026-09: 14 churns and 0 contractions. Left out: 0 unavoidable churns, 0 outcomes on accounts too new. AUC is the chance an account that churned or shrank scored below one that stayed (0.5 is a coin toss; about 0.7 or more is useful, a practitioner bar from simulated data). A signal predicts only when its AUC is outside the coin-toss band (0.5 plus or minus 1.96 no-signal standard errors for its sample). Lift is the event rate of the lowest-scoring third over the rate of all.

| Signal | Accounts | Events | AUC | Lift (lowest third) | Verdict | Recommended weight |
|---|---|---|---|---|---|---|
| usage | 44 | 14 | 1.00 | 2.93 | predicts | 100 |
| seat_utilisation | 44 | 14 | 0.56 | 1.05 | predicts nothing | 0 |
| support | 44 | 14 | 0.54 | 1.12 | predicts nothing | 0 |
| nps | 44 | 14 | 0.48 | 0.96 | predicts nothing | 0 |
| late_payment | 44 | 14 | 0.50 | 1 | predicts nothing | 0 |
| champion | 0 | 0 |  |  | not tested |  |
| integrations_live | 44 | 14 | 0.39 | 0.63 | predicts nothing | 0 |
| support_by_tier | 44 | 14 | 0.39 | 1.26 | predicts nothing | 0 |
| whole score | 44 | 14 | 0.88 | 2.3 | predicts |  |
| score in use (recommended weights, in-sample) | 44 | 14 | 1.00 | 2.93 | predicts |  |

Recommendation: Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them. usage alone (AUC 1.00) does as well as the whole score (AUC 0.88): the simpler rule is the better tool.

### Accounts

Every account with a signal, lowest score first. Snapshot is the latest signal date used: an old one usually means the account has already left (the at-risk list keeps only accounts with an open contract).

| Account | Score | Band | Coverage | Snapshot | Signals |
|---|---|---|---|---|---|
| Corner 02 | 33 | Red | 0.833 | 2026-04-30 | usage 33 |
| Corner 17 | 33 | Red | 0.833 | 2026-11-30 | usage 33 |
| Corner 14 | 34 | Red | 0.833 | 2026-04-30 | usage 34 |
| Corner 10 | 35 | Red | 0.833 | 2026-06-30 | usage 35 |
| Corner 12 | 39 | Red | 0.833 | 2026-08-31 | usage 39 |
| Corner 03 | 40 | Red | 0.833 | 2026-05-31 | usage 40 |
| Corner 01 | 41 | Red | 0.833 | 2026-03-31 | usage 41 |
| Corner 04 | 41 | Red | 0.833 | 2026-06-30 | usage 41 |
| Corner 07 | 44 | Red | 0.833 | 2026-03-31 | usage 44 |
| Corner 09 | 45 | Red | 0.833 | 2026-05-31 | usage 45 |
| Corner 11 | 45 | Red | 0.833 | 2026-07-31 | usage 45 |
| Corner 08 | 49 | Red | 0.833 | 2026-04-30 | usage 49 |
| Corner 15 | 50 | Red | 0.833 | 2026-11-30 | usage 50 |
| Corner 13 | 51 | Red | 0.833 | 2026-03-31 | usage 51 |
| Corner 16 | 54 | Red | 0.833 | 2026-11-30 | usage 54 |
| Corner 06 | 56 | Red | 0.833 | 2026-08-31 | usage 56 |
| Corner 05 | 59 | Red | 0.833 | 2026-07-31 | usage 59 |
| Corner 20 | 82 | Yellow | 0.833 | 2026-11-30 | usage 82 |
| Corner 21 | 82 | Yellow | 0.833 | 2026-11-30 | usage 82 |
| Corner 23 | 82 | Yellow | 0.833 | 2026-11-30 | usage 82 |
| Corner 44 | 82 | Yellow | 0.833 | 2026-11-30 | usage 82 |
| Corner 35 | 85 | Green | 0.833 | 2026-11-30 | usage 85 |
| Corner 28 | 86 | Green | 0.833 | 2026-11-30 | usage 86 |
| Corner 36 | 86 | Green | 0.833 | 2026-11-30 | usage 86 |
| Corner 24 | 88 | Green | 0.833 | 2026-11-30 | usage 88 |
| Corner 41 | 89 | Green | 0.833 | 2026-11-30 | usage 89 |
| Corner 33 | 90 | Green | 0.833 | 2026-11-30 | usage 90 |
| Corner 31 | 91 | Green | 0.833 | 2026-11-30 | usage 91 |
| Corner 39 | 92 | Green | 0.833 | 2026-11-30 | usage 92 |
| Corner 42 | 92 | Green | 0.833 | 2026-11-30 | usage 92 |
| Corner 26 | 93 | Green | 0.833 | 2026-11-30 | usage 93 |
| Corner 30 | 93 | Green | 0.833 | 2026-11-30 | usage 93 |
| Corner 32 | 93 | Green | 0.833 | 2026-11-30 | usage 93 |
| Corner 40 | 93 | Green | 0.833 | 2026-11-30 | usage 93 |
| Corner 19 | 95 | Green | 0.833 | 2026-11-30 | usage 95 |
| Corner 34 | 96 | Green | 0.833 | 2026-11-30 | usage 96 |
| Corner 43 | 96 | Green | 0.833 | 2026-11-30 | usage 96 |
| Corner 22 | 97 | Green | 0.833 | 2026-11-30 | usage 97 |
| Corner 29 | 97 | Green | 0.833 | 2026-11-30 | usage 97 |
| Corner 37 | 97 | Green | 0.833 | 2026-11-30 | usage 97 |
| Corner 27 | 98 | Green | 0.833 | 2026-11-30 | usage 98 |
| Corner 25 | 99 | Green | 0.833 | 2026-11-30 | usage 99 |
| Corner 38 | 99 | Green | 0.833 | 2026-11-30 | usage 99 |
| Corner 18 | 100 | Green | 0.833 | 2026-11-30 | usage 100 |

## Segment: enterprise

As of 2026-12-01. Mode: fitted to this segment. Weights used: recommended.

### Profile

| Dimension | Value | How |
|---|---|---|
| pricing | seat | stated |
| motion | sales-led | stated |
| segment | enterprise | stated |
| product | application | stated |

### 1. Definition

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

### 2. Inputs and weights

| Signal | Group | Weight | Share | Direction | Scale | Fits profile | Source |
|---|---|---|---|---|---|---|---|
| Usage trend (logins this 30 days vs the last) (`usage`) | Product use | 0 | not in score | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Seat utilisation (seats used / bought) (`seat_utilisation`) | Adoption depth | 0 | not in score | higher is healthier | built-in | yes | [company](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/product-adoption-depth.md) |
| Support load (open tickets) (`support`) | Support | 0 | not in score | test the direction | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Willingness to recommend (NPS answer) (`nps`) | Sentiment | 0 | not in score | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Payment behaviour (days late) (`late_payment`) | Commercial | 0 | not in score | test the direction | built-in | yes | [pack default](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/customer-health-score-spec.md) |
| Champion or sponsor still there and active (`champion`) | Relationship | 20 | 16.7% | higher is healthier | built-in | yes | [practitioner](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Integrations live (share of the key integrations when listed) (`integrations_live`) | Adoption depth | 100 | 83.3% | higher | percentile | no | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Support load within the account's value tier (open tickets ranked in its third) (`support_by_tier`) | Support | 0 | not in score | lower | percentile within tier (annual value thirds) | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |

Start weights are [pack default]: shapes to copy, not proven weights. The calibration below says which ones the history supports.

### Flags

- **note**: logins are not adoption: count actions tied to the use case where you have them
- **mismatch**: Integrations live (share of the key integrations when listed) is scored, but it does not fit this business (product application); it is left out of the score unless you weight it yourself (you did)
- **wrong direction**: usage points the wrong way (AUC 0.07, below the coin-toss band): accounts scoring better on it churned more; test the reverse direction before weighting it
- **predicts nothing**: seat_utilisation predicts nothing on this history (AUC 0.62, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: support predicts nothing on this history (AUC 0.54, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **wrong direction**: nps points the wrong way (AUC 0.27, below the coin-toss band): accounts scoring better on it churned more; test the reverse direction before weighting it
- **predicts nothing**: late_payment predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: support_by_tier predicts nothing on this history (AUC 0.53, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **note**: few renewals a year: keep the score simple and review each churned account against its score history

### 3. Bands and actions

| Band | Trigger | Action | Owner | Within (days) |
|---|---|---|---|---|
| Green | none | normal cadence; look for expansion | CSM |  |
| Yellow | entered yellow, or fell 10+ points in 30 days | extra check-in; review the success plan | CSM | 14 |
| Red | entered red | risk plan with the manager; executive sponsor call | CSM and CS manager | 7 |
| Any | renewal within 120 days and not green | add to the renewal risk review | renewal owner | weekly |
| Red (enterprise) | entered red, or the champion left | executive sponsor call and a check of every relationship held in the account | CSM and CS manager | 7 |

### 4. Calibration

Each account's signals 120 days before its outcome (churn, or a month's contraction of 20% or more of the account's ARR), movements 2025-06 to 2026-09: 12 churns and 0 contractions. Left out: 0 unavoidable churns, 0 outcomes on accounts too new. AUC is the chance an account that churned or shrank scored below one that stayed (0.5 is a coin toss; about 0.7 or more is useful, a practitioner bar from simulated data). A signal predicts only when its AUC is outside the coin-toss band (0.5 plus or minus 1.96 no-signal standard errors for its sample). Lift is the event rate of the lowest-scoring third over the rate of all.

| Signal | Accounts | Events | AUC | Lift (lowest third) | Verdict | Recommended weight |
|---|---|---|---|---|---|---|
| usage | 36 | 12 | 0.07 | 0 | points the wrong way | 0 |
| seat_utilisation | 36 | 12 | 0.62 | 1 | predicts nothing | 0 |
| support | 36 | 12 | 0.54 | 1.04 | predicts nothing | 0 |
| nps | 36 | 12 | 0.27 | 0.45 | points the wrong way | 0 |
| late_payment | 36 | 12 | 0.50 | 1 | predicts nothing | 0 |
| champion | 0 | 0 |  |  | not tested |  |
| integrations_live | 36 | 12 | 1.00 | 3 | predicts | 100 |
| support_by_tier | 36 | 12 | 0.53 | 1.25 | predicts nothing | 0 |
| whole score | 36 | 12 | 0.76 | 1.5 | predicts |  |
| score in use (recommended weights, in-sample) | 36 | 12 | 1.00 | 3 | predicts |  |

Recommendation: Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them. integrations_live alone (AUC 1.00) does as well as the whole score (AUC 0.76): the simpler rule is the better tool.

### Accounts

Every account with a signal, lowest score first. Snapshot is the latest signal date used: an old one usually means the account has already left (the at-risk list keeps only accounts with an open contract).

| Account | Score | Band | Coverage | Snapshot | Signals |
|---|---|---|---|---|---|
| Summit 04 | 1.7 | Red | 0.833 | 2026-06-30 | integrations_live 1.7 |
| Summit 05 | 1.9 | Red | 0.833 | 2026-07-31 | integrations_live 1.9 |
| Summit 11 | 1.9 | Red | 0.833 | 2026-07-31 | integrations_live 1.9 |
| Summit 06 | 4 | Red | 0.833 | 2026-08-31 | integrations_live 4 |
| Summit 12 | 4 | Red | 0.833 | 2026-08-31 | integrations_live 4 |
| Summit 13 | 4.3 | Red | 0.833 | 2026-11-30 | integrations_live 4.3 |
| Summit 14 | 4.3 | Red | 0.833 | 2026-11-30 | integrations_live 4.3 |
| Summit 15 | 4.3 | Red | 0.833 | 2026-11-30 | integrations_live 4.3 |
| Summit 01 | 10 | Red | 0.833 | 2026-03-31 | integrations_live 10 |
| Summit 07 | 10 | Red | 0.833 | 2026-03-31 | integrations_live 10 |
| Summit 10 | 12.1 | Red | 0.833 | 2026-06-30 | integrations_live 12.1 |
| Summit 03 | 17.7 | Red | 0.833 | 2026-05-31 | integrations_live 17.7 |
| Summit 09 | 17.7 | Red | 0.833 | 2026-05-31 | integrations_live 17.7 |
| Summit 02 | 21.2 | Red | 0.833 | 2026-04-30 | integrations_live 21.2 |
| Summit 08 | 21.2 | Red | 0.833 | 2026-04-30 | integrations_live 21.2 |
| Summit 16 | 28.3 | Red | 0.833 | 2026-11-30 | integrations_live 28.3 |
| Summit 18 | 28.3 | Red | 0.833 | 2026-11-30 | integrations_live 28.3 |
| Summit 19 | 28.3 | Red | 0.833 | 2026-11-30 | integrations_live 28.3 |
| Summit 28 | 28.3 | Red | 0.833 | 2026-11-30 | integrations_live 28.3 |
| Summit 29 | 28.3 | Red | 0.833 | 2026-11-30 | integrations_live 28.3 |
| Summit 32 | 28.3 | Red | 0.833 | 2026-11-30 | integrations_live 28.3 |
| Summit 33 | 28.3 | Red | 0.833 | 2026-11-30 | integrations_live 28.3 |
| Summit 35 | 28.3 | Red | 0.833 | 2026-11-30 | integrations_live 28.3 |
| Summit 21 | 60.9 | Yellow | 0.833 | 2026-11-30 | integrations_live 60.9 |
| Summit 22 | 60.9 | Yellow | 0.833 | 2026-11-30 | integrations_live 60.9 |
| Summit 23 | 60.9 | Yellow | 0.833 | 2026-11-30 | integrations_live 60.9 |
| Summit 24 | 60.9 | Yellow | 0.833 | 2026-11-30 | integrations_live 60.9 |
| Summit 26 | 60.9 | Yellow | 0.833 | 2026-11-30 | integrations_live 60.9 |
| Summit 34 | 60.9 | Yellow | 0.833 | 2026-11-30 | integrations_live 60.9 |
| Summit 36 | 60.9 | Yellow | 0.833 | 2026-11-30 | integrations_live 60.9 |
| Summit 17 | 89.1 | Green | 0.833 | 2026-11-30 | integrations_live 89.1 |
| Summit 20 | 89.1 | Green | 0.833 | 2026-11-30 | integrations_live 89.1 |
| Summit 25 | 89.1 | Green | 0.833 | 2026-11-30 | integrations_live 89.1 |
| Summit 27 | 89.1 | Green | 0.833 | 2026-11-30 | integrations_live 89.1 |
| Summit 30 | 89.1 | Green | 0.833 | 2026-11-30 | integrations_live 89.1 |
| Summit 31 | 89.1 | Green | 0.833 | 2026-11-30 | integrations_live 89.1 |

## Segment: partner

As of 2026-12-01. Mode: fitted to this segment. Weights used: recommended, company-wide.

### Profile

| Dimension | Value | How |
|---|---|---|
| pricing | seat | stated |
| motion | sales-led | stated |
| segment |  | not stated |
| product | application | stated |

### 1. Definition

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

### 2. Inputs and weights

| Signal | Group | Weight | Share | Direction | Scale | Fits profile | Source |
|---|---|---|---|---|---|---|---|
| Usage trend (logins this 30 days vs the last) (`usage`) | Product use | 0 | not in score | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Seat utilisation (seats used / bought) (`seat_utilisation`) | Adoption depth | 0 | not in score | higher is healthier | built-in | yes | [company](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/product-adoption-depth.md) |
| Support load (open tickets) (`support`) | Support | 0 | not in score | test the direction | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Willingness to recommend (NPS answer) (`nps`) | Sentiment | 0 | not in score | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Payment behaviour (days late) (`late_payment`) | Commercial | 0 | not in score | test the direction | built-in | yes | [pack default](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/customer-health-score-spec.md) |
| Champion or sponsor still there and active (`champion`) | Relationship | 20 | 16.7% | higher is healthier | built-in | yes | [practitioner](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Integrations live (share of the key integrations when listed) (`integrations_live`) | Adoption depth | 100 | 83.3% | higher | percentile, ranked company-wide (few accounts in this segment) | no | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Support load within the account's value tier (open tickets ranked in its third) (`support_by_tier`) | Support | 0 | not in score | lower | percentile, ranked company-wide (few accounts in this segment) | yes | [operator](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |

Start weights are [pack default]: shapes to copy, not proven weights. The calibration below says which ones the history supports.

### Flags

- **note**: Integrations live (share of the key integrations when listed), Support load within the account's value tier (open tickets ranked in its third): fewer than 10 accounts in this segment, so the percentile is the account's place in the whole company, not in the segment (segment rank min accounts)
- **note**: logins are not adoption: count actions tied to the use case where you have them
- **mismatch**: Integrations live (share of the key integrations when listed) is scored, but it does not fit this business (product application); it is left out of the score unless you weight it yourself (you did)
- **note**: few renewals a year: keep the score simple and review each churned account against its score history

### 3. Bands and actions

| Band | Trigger | Action | Owner | Within (days) |
|---|---|---|---|---|
| Green | none | normal cadence; look for expansion | CSM |  |
| Yellow | entered yellow, or fell 10+ points in 30 days | extra check-in; review the success plan | CSM | 14 |
| Red | entered red | risk plan with the manager; executive sponsor call | CSM and CS manager | 7 |
| Any | renewal within 120 days and not green | add to the renewal risk review | renewal owner | weekly |

### 4. Calibration

Each account's signals 120 days before its outcome (churn, or a month's contraction of 20% or more of the account's ARR), movements 2025-06 to 2026-09: 3 churns and 0 contractions. Left out: 0 unavoidable churns, 0 outcomes on accounts too new. AUC is the chance an account that churned or shrank scored below one that stayed (0.5 is a coin toss; about 0.7 or more is useful, a practitioner bar from simulated data). A signal predicts only when its AUC is outside the coin-toss band (0.5 plus or minus 1.96 no-signal standard errors for its sample). Lift is the event rate of the lowest-scoring third over the rate of all.

| Signal | Accounts | Events | AUC | Lift (lowest third) | Verdict | Recommended weight |
|---|---|---|---|---|---|---|
| usage | 8 | 3 | 1.00 | 2.67 | small sample |  |
| seat_utilisation | 8 | 3 | 0.73 | 1.78 | small sample |  |
| support | 8 | 3 | 0.40 | 0.76 | small sample |  |
| nps | 8 | 3 | 0.27 | 0.53 | small sample |  |
| late_payment | 8 | 3 | 0.50 | 1 | small sample |  |
| champion | 0 | 0 |  |  | not tested |  |
| integrations_live | 8 | 3 | 0.47 | 0.89 | small sample |  |
| support_by_tier | 8 | 3 | 0.20 | 0.89 | small sample |  |
| whole score | 8 | 3 | 0.93 | 1.78 | small sample |  |

Recommendation: History too small to re-weight (fewer than 10 churns or contractions, or fewer than 30 accounts, at the 120-day lead): review each churned account against its score history.

This segment's own history is too small to calibrate, so no weights are recommended for it. Company-wide, all segments together, the score has AUC 0.80 (predicts); that is not evidence about this segment; the company-wide recommended weights are in use.

### Accounts

Every account with a signal, lowest score first. Snapshot is the latest signal date used: an old one usually means the account has already left (the at-risk list keeps only accounts with an open contract).

| Account | Score | Band | Coverage | Snapshot | Signals |
|---|---|---|---|---|---|
| Bridge 04 | 19.5 | Red | 0.833 | 2026-11-30 | integrations_live 19.5 |
| Bridge 07 | 19.5 | Red | 0.833 | 2026-11-30 | integrations_live 19.5 |
| Bridge 08 | 19.5 | Red | 0.833 | 2026-11-30 | integrations_live 19.5 |
| Bridge 03 | 23.5 | Red | 0.833 | 2026-05-31 | integrations_live 23.5 |
| Bridge 05 | 52.3 | Red | 0.833 | 2026-11-30 | integrations_live 52.3 |
| Bridge 01 | 59.1 | Red | 0.833 | 2026-03-31 | integrations_live 59.1 |
| Bridge 02 | 81 | Green | 0.833 | 2026-04-30 | integrations_live 81 |
| Bridge 06 | 85.2 | Green | 0.833 | 2026-11-30 | integrations_live 85.2 |
