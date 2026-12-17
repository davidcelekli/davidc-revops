# ICP and prospect scoring report

*Generated from your files.*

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
- Reasons not in the reason map, treated as unknown (weight 0.2 [pack default]): "Other" (8). To fix: give each one a group in your reason map, then score again.
- No currency stated (no currency column, currency sign or currency given for the run): amounts are shown with $.
- 140 won deals, at or above the 30 won deals [vendor: Clay] needed to trust the weights.

## Are the ICP's fields in the data?

Share of accounts (customers and prospects) with the field blank. A model can only use what is filled in.

| Field | All accounts | Customers | Prospects | Created last quarter |
|---|---|---|---|---|
| size | 0% (0 of 340) | 0% (0 of 140) | 0% (0 of 200) | not assessed |
| industry | 0% (0 of 340) | 0% (0 of 140) | 0% (0 of 200) | not assessed |
| website domain | 0% (0 of 340) | 0% (0 of 140) | 0% (0 of 200) | not assessed |
| domain measure | not assessed | not assessed | not assessed | not assessed |

Accounts created last quarter: not assessed (no account created date in the files). That is the check that shows whether new accounts come in complete.

Domain measure: none named: add the measure your ICP depends on (such as clients managed) as an extra attribute.

## The ICP: attributes that separate good from poor fits

Kept: IV of at least 0.1 [convention], in at least 40% of records [pack default], 3-5 attributes [practitioner: Lenny's survey].

| Attribute | Strength (IV) | Best values | Worst values |
|---|---|---|---|
| employees | 2.90 | 200-999 (3.6x) | 50-199 (30.2x), 1-49 (28.3x) |
| GTM share of headcount | 2.70 | over 20% (6.4x), 10-20% (1.5x) | under 10% (51.0x) |
| funding stage | 1.63 | Series C+ (3.0x), Public (1.7x) | Series A (19.1x), Seed (7.3x) |
| uses Stripe | 1.48 | yes (5.1x) | no (2.8x) |
| company type | 1.45 | AI-native (2.7x), Digital-native (1.6x) | Legacy-industrial (27.7x), Traditional (3.4x) |

Very strong separators (IV above 0.5 [convention]): employees, GTM share of headcount, funding stage, uses Stripe, company type. Before trusting them, check the field was known before the sale and isn't filled in afterwards (for example a field set during onboarding). If one is filled in after the sale, leave it out of the model and score again.

Ratios read as "N times more common among good-fit (or poor-fit) accounts".
Lost and churned records are weighted by reason group [pack default]: not fit 1.0, partial fit 0.5, unknown 0.2, situational 0.0. Losses to a competitor or on timing carry no fit penalty, and a loss to a competitor adds +0.3 [pack default] as a mild good-fit signal.

## Prospects by tier

Cutoffs: Tier 1 at 70 [pack default], Tier 2 at 50 [pack default]. A score of 50 means no evidence either way. Prospects with data confidence under 0.5 [pack default] are "Enrich first" and are not tiered.

- Tier 1: 31
- Tier 2: 26
- Tier 3: 91
- Enrich first: 46
- Check record (free-mail domain: 6): the domain is on the free-mail list [pack default], so the record can't be matched to a company. Not tiered, routed or enriched.
- Excluded: 0 (Competitor: excluded: 0, no competitor domains listed; the rest by your exclusion rules). Domains are compared without scheme, www., path or case.
- Tier 1-2 share of tiered prospects: 39% (expected 15-35% [vendor: MadKudu] for a useful list).
- Suggested cutoffs: Tier 1 >= 76.2, Tier 2 >= 65.4 (aimed at Tier 1 near 12% and Tier 1-2 near 30% [pack default]).

## Routing (first rule that matches wins)

Rules run in this order, after the lead and account routing spec in the RevOps wiki: R01 open opportunity goes to its owner; R02/R03 existing customer (CSM for the same team, account executive for a new team or product); R04 an owned account goes to its owner; R06 low fit (Tier 3) goes to nurture or self-serve, never to a person, however engaged; R07/R08 fit and unowned goes to sales by engagement. Only unowned accounts get SDR outbound. Third-party intent only breaks ties between equal fit scores in the work order (no intent column in this file).

| Rule | Prospects |
|---|---|
| R06 low fit | 91 |
| R07 fit, engaged | 13 |
| R08 fit, unowned | 44 |
| enrich first | 46 |
| matching: free-mail domain | 6 |

## Backtest (5-fold: attributes were chosen and weighted inside each fold, so each record is scored by a model that never saw it)

| Tier | Records | Win rate (all) | Win rate (excl. situational losses) | Retention | Lost or churned as not a fit |
|---|---|---|---|---|---|
| Tier 1 | 84 | 52% | 100% | 98% | 1% |
| Tier 2 | 28 | 61% | 94% | 94% | 0% |
| Tier 3 | 138 | 57% | 57% | 65% | 24% |

The last column counts only accounts whose reason says they were not a fit. 32 more left or were lost over a partial fit: they count against a value in the scoring, at a lower weight, but not in this column.

Tests [pack default]: Tier 1 and Tier 3 each need at least 20 records; retention must be at least 10 points higher in Tier 1 than in Tier 3, and beat the same model fitted on 5 shuffled copies of the outcomes; fit failures must fall by at least 5 points.

- Retention, Tier 1 minus Tier 3: +33 points; on shuffled outcomes: -9, +7 points (3 of 5 shuffled copies left too few customers in a tier to compare). Rises by the margin and beats shuffled outcomes: yes.
- Fit failures fall from Tier 3 to Tier 1 by the margin: yes (+23 points).
- Best customers landing in Tier 1-2: 96% (flag under 60% [pack default], after MadKudu's recall scale [vendor]). All won deals: 44%.
- Win rate, leaving out situational losses (competitor, timing), Tier 1 minus Tier 3: +43 points, at least the 10-point margin [pack default].
- Raw win rate is shown for completeness. Deals lost to a competitor or on timing are often good fits, so raw win rate is a weak test of fit. Here it does not rise from Tier 3 to Tier 1, which is expected when many good-fit deals are lost to competitors.
- Median sales cycle of won deals by tier: Tier 1 41.5 days, Tier 2 56 days, Tier 3 93 days. Descriptive only, not part of the pass test.
- Median won deal size by tier: Tier 1 $54,000, Tier 2 $46,800, Tier 3 $15,600. Descriptive only, not part of the pass test.

95% Wilson intervals (n, interval; under 30 records is a small sample [pack default]):

| Tier | Win rate | Retention | Lost or churned as not a fit |
|---|---|---|---|
| Tier 1 | 52% (n=84, 42%-63%) | 98% (n=44, 88%-100%) | 1% (n=84, 0%-6%) |
| Tier 2 | 61% (n=28, 42%-76%) small sample | 94% (n=17, 73%-99%) small sample | 0% (n=28, 0%-12%) small sample |
| Tier 3 | 57% (n=138, 49%-65%) | 65% (n=79, 54%-74%) | 24% (n=138, 18%-32%) |

- **Backtest: passed.**
- Check for look-ahead: firmographics should be as they were when each deal was signed. Today's values (e.g. headcount after years of growth) make the backtest look better than the model is.

## Out-of-time check (is the model going stale?)

The model is refitted without the wins of the last 90 days [pack default: a quarter] and scores them as if they were new prospects. If recent wins land in Tier 1-2 much less often than earlier wins did, the buyers are changing and the model needs recalibrating [operator practice, via the RevOps wiki's stale-scoring-model page].

- Recent wins in Tier 1-2: 38% of 13 (wins after 2025-06-15 minus 90 days). Earlier wins, cross-validated: 46%. Flag when recent is more than 15 points lower [pack default].
- Holds: recent wins land in the top tiers about as often as earlier wins.
- Model tested on data to 2025-06-15; retest by 2025-09-13 [operator practice: quarterly].

## Enrichment plan

| Datapoint | Prospects that have it | Priority | Where to get it |
|---|---|---|---|
| GTM share of headcount | 39% | 1.644 | job posts and professional-network headcount by department |
| uses Stripe | 38% | 0.921 | website source code, job posts, technographic data providers |
| company type | 51% | 0.717 | the company's own website and job posts, marked as inferred |
| funding stage | 75% | 0.404 | public funding announcements, startup databases |
| employees | 100% | 0.000 | company pages, professional-network headcount, firmographic data providers |

46 of 200 prospects have data confidence under 0.5 [pack default] and are marked "Enrich first". Coverage and priority leave out excluded and "Check record" prospects.

Datapoints that would sharpen the next run:
- headcount growth (6-12 months): professional-network headcount history, job posts
- open GTM or finance roles: public job posts
- product usage, trial signups, web visits: your own product analytics and CRM
- intent topics: intent-data providers

## Lost reasons that set a segment apart

For each competitor, industry and employee band: a reason's share of the segment's lost deals minus its share of all other lost deals. A reason needs 2+ deals and 5% of the segment's losses [pack default]. A segment with under 30 lost deals is a small sample [pack default]: read its difference as a lead to check, not a finding. Full table: `lost_reasons.csv`.

| Segment | Reason | In the segment | Elsewhere | Difference |
|---|---|---|---|---|
| size_band = 5,000+ | Price | 2 of 2 (100%, small sample) | 7 of 108 (6.5%) | +93.5 points |
| size_band = 1-49 | No real need | 7 of 12 (58.3%, small sample) | 0 of 98 (0%) | +58.3 points |
| size_band = 1-49 | Wrong buyer | 4 of 12 (33.3%, small sample) | 2 of 98 (2%) | +31.3 points |
| industry = SaaS | Champion left | 6 of 17 (35.3%, small sample) | 7 of 93 (7.5%) | +27.8 points |
| industry = Logistics | Wrong buyer | 2 of 7 (28.6%, small sample) | 4 of 103 (3.9%) | +24.7 points |
| industry = Manufacturing | Price | 3 of 10 (30%, small sample) | 6 of 100 (6%) | +24 points |
| size_band = 1,000-4,999 | Price | 3 of 10 (30%, small sample) | 6 of 100 (6%) | +24 points |
| industry = Manufacturing | Security review | 3 of 10 (30%, small sample) | 8 of 100 (8%) | +22 points |
| size_band = 50-199 | Other | 5 of 21 (23.8%, small sample) | 3 of 89 (3.4%) | +20.4 points |
| size_band = 200-999 | Champion left | 13 of 65 (20%) | 0 of 45 (0%) | +20 points |

## Recommendation candidates

- **this week:** Work the 17 Tier 1 prospects first (at the suggested Tier 1 cutoff of 76.2; 31 at the current 70). Why: they score highest overall; the strongest signs of a good fit are employees = 200-999, GTM share of headcount = over 20%, funding stage = Series C+ (not every Tier 1 prospect has all 3). Measure: meetings and pipeline from Tier 1 vs other tiers over the next 60 days. Owner: sales leader. Effort: S.
- **this quarter:** Qualify harder (or stop prospecting) where: employees = 50-199; GTM share of headcount = under 10%; funding stage = Series A **(decision for you)**. Why: these values are far more common among your poorer accounts than your best customers (counted as poorer: 34 not a fit (weight 1), 32 a partial fit (weight 0.5), 21 with no usable reason (weight 0.2), 66 active but not among the best (weight 0.3)) (WoE below -0.7 [pack default]). Measure: share of new pipeline in these groups; their churn rate. Owner: RevOps. Effort: S.
- **this quarter:** Enrich prospects with GTM share of headcount. Why: it carries a lot of the score but only 39% of prospects have it. Measure: share of prospects scored with data confidence of 0.5 or more. Owner: RevOps. Effort: M.
- **this week:** Set tier cutoffs to Tier 1 >= 76.2 and Tier 2 >= 65.4 **(decision for you)**. Why: with the current cutoffs 39% of scored prospects are Tier 1-2; a useful list is about 15-35% [vendor: MadKudu]. Measure: Tier 1-2 share and Tier 1 meeting rate. Owner: RevOps. Effort: S.
