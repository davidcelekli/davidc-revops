# ICP and prospect scoring report

*Generated from your files. Website and pricing-page comparison: see the section the agent adds below.*

## Data check

| File | Rows | Duplicate IDs | Duplicate domains | Expected columns missing |
|---|---|---|---|---|
| customers | 140 | 0 | 0 | none |
| prospects | 200 | 0 | 0 | none |
| lost | 110 | 0 | 0 | none |

## Data used

- Customers: 110 active, 30 churned. Lost deals: 110.
- Best customers: top 44 active customers (40% [pack default]) by **NRR**, ties broken by ARR, then shorter sales cycle.
- Lost and churn reasons by group: churn:not_fit 17, churn:partial_fit 8, churn:situational 3, churn:unknown 2, lost:not_fit 17, lost:partial_fit 24, lost:situational 50, lost:unknown 19.
- Reasons not in the reason map, treated as unknown (weight 0.2 [pack default]): "Other" (8). To fix: add a row for each to `reason-map.csv` with its group and re-run.
- 140 won deals, at or above the 30 won deals [vendor: Clay] needed to trust the weights.

## The ICP: attributes that separate good from poor fits

Kept: IV of at least 0.1 [convention], in at least 40% of records [pack default], 3-5 attributes [practitioner: Lenny's survey].

| Attribute | Strength (IV) | Best values | Worst values |
|---|---|---|---|
| employees | 2.90 | 200-999 (3.6x) | 50-199 (30.2x), 1-49 (28.3x) |
| GTM share of headcount | 2.70 | over 20% (6.4x), 10-20% (1.5x) | under 10% (51.0x) |
| funding stage | 1.63 | Series C+ (3.0x), Public (1.7x) | Series A (19.1x), Seed (7.3x) |
| uses Stripe | 1.48 | yes (5.1x) | no (2.8x) |
| company type | 1.45 | AI-native (2.7x), Digital-native (1.6x) | Legacy-industrial (27.7x), Traditional (3.4x) |

Very strong separators (IV above 0.5 [convention]): employees, GTM share of headcount, funding stage, uses Stripe, company type. Before trusting them, check the field was known before the sale and isn't filled in afterwards (for example a field set during onboarding). To drop one, add it to `drop_attributes` in the config and re-run.

Ratios read as "N times more common among good-fit (or poor-fit) accounts".
Lost and churned records are weighted by reason group [pack default]: not fit 1.0, partial fit 0.5, unknown 0.2, situational 0.0. Losses to a competitor or on timing carry no fit penalty, and a loss to a competitor adds +0.3 [pack default] as a mild good-fit signal.

## Prospects by tier

Cutoffs: Tier 1 at 70 [pack default], Tier 2 at 50 [pack default]. A score of 50 means no evidence either way. Prospects with data confidence under 0.5 [pack default] are "Enrich first" and are not tiered.

- Tier 1: 31
- Tier 2: 26
- Tier 3: 91
- Enrich first: 46
- Check record (free-mail domain: 6): the domain is on the free-mail list [pack default], so the record can't be matched to a company. Not tiered, routed or enriched.
- Excluded: 0 (Competitor: excluded: 0, no `competitor_domains` set; the rest by your `exclude` rules). Domains are compared without scheme, www., path or case.
- Tier 1-2 share of tiered prospects: 39% (expected 15-35% [vendor: MadKudu] for a useful list).
- Suggested cutoffs: Tier 1 >= 76.2, Tier 2 >= 65.4 (aimed at Tier 1 near 12% and Tier 1-2 near 30% [pack default]).

## Backtest (5-fold: attributes were chosen and weighted inside each fold, so each record is scored by a model that never saw it)

| Tier | Records | Win rate (all) | Win rate (fit losses only) | Retention | Lost or churned for fit |
|---|---|---|---|---|---|
| Tier 1 | 90 | 52% | 100% | 98% | 1% |
| Tier 2 | 24 | 75% | 95% | 89% | 8% |
| Tier 3 | 136 | 55% | 56% | 64% | 23% |

Tests [pack default]: Tier 1 and Tier 3 each need at least 20 records; retention must be at least 10 points higher in Tier 1 than in Tier 3, and beat the same model fitted on 5 shuffled copies of the outcomes; fit failures must fall by at least 5 points.

- Retention, Tier 1 minus Tier 3: +34 points; on shuffled outcomes: -, -23, -, -, - points. Retention rises with each tier: yes.
- Fit failures fall with each tier: yes (+22 points).
- Best customers landing in Tier 1-2: 100% (flag under 60% [pack default], after MadKudu's recall scale [vendor]). All won deals: 46%.
- Win rate, counting only fit-related losses, rises with each tier: yes.
- Raw win rate is shown for completeness. Deals lost to a competitor or on timing are often good fits, so raw win rate is a weak test of fit. Here it does not rise by tier, which is expected when many good-fit deals are lost to competitors.
- Median sales cycle of won deals by tier: Tier 1 43 days, Tier 2 45.5 days, Tier 3 93 days. Descriptive only, not part of the pass test.
- Median won deal size by tier: Tier 1 54,000, Tier 2 45,000, Tier 3 14,400. Descriptive only, not part of the pass test.
- **Backtest: passed.**
- Check for look-ahead: firmographics should be as they were when each deal was signed. If your export has today's values (e.g. headcount after years of growth), say so in the report.

## Enrichment plan

| Datapoint | Prospects that have it | Priority | Where to get it |
|---|---|---|---|
| GTM share of headcount | 39% | 1.644 | job posts and professional-network headcount by department |
| uses Stripe | 38% | 0.921 | website source code, job posts, technographic data providers |
| company type | 51% | 0.717 | the company's own website and job posts, read by the skill (labelled inferred) |
| funding stage | 75% | 0.404 | public funding announcements, startup databases |
| employees | 100% | 0.000 | company pages, professional-network headcount, firmographic data providers |

46 of 200 prospects have data confidence under 0.5 [pack default] and are marked "Enrich first". Coverage and priority leave out excluded and "Check record" prospects.

Datapoints that would sharpen the next run:
- headcount growth (6-12 months): professional-network headcount history, job posts
- open GTM or finance roles: public job posts
- product usage, trial signups, web visits: your own product analytics and CRM
- intent topics: intent-data providers

## Recommendation candidates

The agent turns these into the final recommendations (see SKILL.md).

- **this week:** Work the 17 Tier 1 prospects first (at the suggested Tier 1 cutoff of 76.2). Why: they match your best customers on employees = 200-999, GTM share of headcount = over 20%, funding stage = Series C+. Measure: meetings and pipeline from Tier 1 vs other tiers over the next 60 days. Owner: sales leader. Effort: S.
- **this quarter:** Qualify harder (or stop prospecting) where: employees = 50-199; GTM share of headcount = under 10%; funding stage = Series A **(decision for you)**. Why: these values are far more common among accounts lost or churned for fit reasons (WoE below -0.7 [pack default]). Measure: share of new pipeline in these groups; their churn rate. Owner: RevOps. Effort: S.
- **this quarter:** Enrich prospects with GTM share of headcount. Why: it carries a lot of the score but only 39% of prospects have it. Measure: share of prospects scored with data confidence of 0.5 or more. Owner: RevOps. Effort: M.
- **this week:** Set tier cutoffs to Tier 1 >= 76.2 and Tier 2 >= 65.4 **(decision for you)**. Why: with the current cutoffs 39% of scored prospects are Tier 1-2; a useful list is about 15-35% [vendor: MadKudu]. Measure: Tier 1-2 share and Tier 1 meeting rate. Owner: RevOps. Effort: S.
