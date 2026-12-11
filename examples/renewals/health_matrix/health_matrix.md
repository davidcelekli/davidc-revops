# Customer health matrix

As of 2026-12-01. Mode: fitted to your profile. Weights used: recommended.

## Profile

| Dimension | Value | How |
|---|---|---|
| pricing | usage | stated |
| motion | sales-led | stated |
| segment | mid-market | stated |
| product | api | stated |

Key integrations: salesforce. Success milestones: none listed.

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
| Usage trend (logins this 30 days vs the last) (`usage`) | Product use | 0 | not in score | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Seat utilisation (seats used / bought) (`seat_utilisation`) | Adoption depth | 0 | not in score | higher is healthier | built-in | no | [company](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/product-adoption-depth.md) |
| Support load (open tickets) (`support`) | Support | 0 | not in score | test the direction | built-in | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Willingness to recommend (NPS answer) (`nps`) | Sentiment | 0 | not in score | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md) |
| Payment behaviour (days late) (`late_payment`) | Commercial | 0 | not in score | test the direction | built-in | yes | [pack default](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/customer-health-score-spec.md) |
| Active API keys (`api_keys_active`) | Adoption depth | 56 | 56.0% | higher | trend | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/product-adoption-depth.md) |
| Consumption vs commitment (burn ratio, capped at 1) (`commitment_burn`) | Commercial | 44 | 44.0% | higher is healthier | built-in | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/commitment-burn-rate.md) |
| Integrations live (share of the key integrations when listed) (`integrations_live`) | Adoption depth | 0 | not in score | higher | share | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| Support load within the account's value tier (open tickets ranked in its third) (`support_by_tier`) | Support | 0 | not in score | lower | percentile within tier (annual value thirds) | yes | [operator](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/cases/operator-support-tiering-and-health-score.md) |
| webinars_attended (`webinars_attended`) | Business-specific | 0 | not in score | higher | percentile | your signal | your data (not in the wiki catalogue) |

Start weights are [pack default]: shapes to copy, not proven weights. The calibration below says which ones the history supports.

## Flags

- **note**: logins are not adoption: count actions tied to the use case where you have them
- **mismatch**: Seat utilisation (seats used / bought) is scored, but it does not fit this business (pricing usage); it is left out of the score
- **missing**: Products or modules in use fits this business (stated profile) but is not in your data: add it as a long-format signal (products_used)
- **predicts nothing**: usage predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: seat_utilisation predicts nothing on this history (AUC 0.63, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: support predicts nothing on this history (AUC 0.62, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: nps predicts nothing on this history (AUC 0.55, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: late_payment predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: integrations_live predicts nothing on this history (AUC 0.50, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: support_by_tier predicts nothing on this history (AUC 0.57, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it
- **predicts nothing**: webinars_attended predicts nothing on this history (AUC 0.40, inside the coin-toss band 0.3-0.7 for this sample): drop it or rework it

## 3. Bands and actions

| Band | Trigger | Action | Owner | Within (days) |
|---|---|---|---|---|
| Green | none | normal cadence; look for expansion | CSM |  |
| Yellow | entered yellow, or fell 10+ points in 30 days | extra check-in; review the success plan | CSM | 14 |
| Red | entered red | risk plan with the manager; executive sponsor call | CSM and CS manager | 7 |
| Any | renewal within 120 days and not green | add to the renewal risk review | renewal owner | weekly |
| Any (usage) | burn ratio 1.2+ or run-out before renewal | open the early-renewal talk with a bigger commitment | account owner | 14 |

## 4. Calibration

Each account's signals 120 days before its outcome (churn, or a month's contraction of 20% or more of the account's ARR), movements 2025-06 to 2026-09: 12 churns and 0 contractions. Left out: 0 unavoidable churns, 0 outcomes on accounts too new. AUC is the chance an account that churned or shrank scored below one that stayed (0.5 is a coin toss; about 0.7 or more is useful, a practitioner bar from simulated data). A signal predicts only when its AUC is outside the coin-toss band (0.5 plus or minus 1.96 no-signal standard errors for its sample). Lift is the event rate of the lowest-scoring third over the rate of all.

| Signal | Accounts | Events | AUC | Lift (lowest third) | Verdict | Recommended weight |
|---|---|---|---|---|---|---|
| usage | 40 | 12 | 0.50 | 2.38 | predicts nothing | 0 |
| seat_utilisation | 40 | 12 | 0.63 | 1.43 | predicts nothing | 0 |
| support | 40 | 12 | 0.62 | 1.19 | predicts nothing | 0 |
| nps | 40 | 12 | 0.55 | 1.43 | predicts nothing | 0 |
| late_payment | 40 | 12 | 0.50 | 2.38 | predicts nothing | 0 |
| api_keys_active | 40 | 12 | 1.00 | 2.86 | predicts | 56 |
| commitment_burn | 40 | 12 | 0.89 | 2.62 | predicts | 44 |
| integrations_live | 40 | 12 | 0.50 | 2.38 | predicts nothing | 0 |
| support_by_tier | 40 | 12 | 0.57 | 1.67 | predicts nothing | 0 |
| webinars_attended | 40 | 12 | 0.40 | 0.24 | predicts nothing | 0 |
| whole score | 40 | 12 | 0.98 | 2.86 | predicts |  |
| score in use (recommended weights, in-sample) | 40 | 12 | 1.00 | 2.86 | predicts |  |

Recommendation: Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only signals (champion) and signals with too small a sample of their own keep their start weight. These are in-sample: check them on a later period before trusting them. api_keys_active alone (AUC 1.00) does as well as the whole score (AUC 0.98): the simpler rule is the better tool.

## Accounts

Every account with a signal, lowest score first. Snapshot is the latest signal date used: an old one usually means the account has already left (the at-risk list keeps only accounts with an open contract).

| Account | Score | Band | Coverage | Snapshot | Signals |
|---|---|---|---|---|---|
| Halloway | 37.6 | Red | 1 | 2026-11-30 | api_keys_active 50; commitment_burn 21.8 |
| Catterick | 39 | Red | 1 | 2026-07-31 | api_keys_active 50; commitment_burn 25 |
| Rendle | 39 | Red | 1 | 2026-03-31 | api_keys_active 50; commitment_burn 25 |
| Wainfleet | 39 | Red | 1 | 2026-08-31 | api_keys_active 50; commitment_burn 25 |
| Marchetti | 41.6 | Red | 1 | 2026-11-30 | api_keys_active 57.1; commitment_burn 21.8 |
| Pellow | 44.6 | Red | 1 | 2026-11-30 | api_keys_active 62.5; commitment_burn 21.8 |
| Brantham | 48.4 | Red | 1 | 2026-06-30 | api_keys_active 66.7; commitment_burn 25 |
| Vosper | 48.4 | Red | 1 | 2026-07-31 | api_keys_active 66.7; commitment_burn 25 |
| Abbotsley | 67 | Yellow | 1 | 2026-05-31 | api_keys_active 100; commitment_burn 25 |
| Dalby | 67 | Yellow | 1 | 2026-08-31 | api_keys_active 100; commitment_burn 25 |
| Saltmarsh | 67 | Yellow | 1 | 2026-04-30 | api_keys_active 100; commitment_burn 25 |
| Tamsin Labs | 67 | Yellow | 1 | 2026-05-31 | api_keys_active 100; commitment_burn 25 |
| Ulverby | 67 | Yellow | 1 | 2026-06-30 | api_keys_active 100; commitment_burn 25 |
| Yelland | 67 | Yellow | 1 | 2026-03-31 | api_keys_active 100; commitment_burn 25 |
| Zennor | 67 | Yellow | 1 | 2026-04-30 | api_keys_active 100; commitment_burn 25 |
| Alnmouth | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Bewdley | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Cromer | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Eskdale | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Felsham | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Gisburn | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Hexby | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Ilsington | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Jevington | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Kirkham | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Langtoft | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Mawgan | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Nettleham | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Orleton | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Pentney | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Quarrel Digital | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Quidhampton | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Rillaton | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Stalham | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Tibberton | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Ugthorpe | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Vowchurch | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Wetwang | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Yarpole | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
| Zeals | 100 | Green | 1 | 2026-11-30 | api_keys_active 100; commitment_burn 100 |
