# Sources behind the defaults

Read on 2026-12-05. Labels as in `method.md`. Vendor figures are starting points only.

| Topic | What it supports | Source |
|---|---|---|
| Best customers = lasting value | ICP by lifetime value, not close rate or CAC [practitioner] | Mark Roberge on Gainsight's podcast: https://www.gainsight.com/episode/why-your-ideal-customer-profile-is-broken-and-how-ai-can-fix-it/ |
| Best customers = lasting value | High fit = stay and come back; win rate can hide churn [research firm] | Forrester: https://www.forrester.com/blogs/start-with-customer-insights-to-determine-your-highest-fit-opportunities/ |
| ICP framework | LTV, speed to purchase and retention together; nine attribute groups; separate real misfit from GTM causes in losses [practitioner] | a16z: https://a16z.com/framework-define-refine-icp/ |
| Non-ICP cost | Non-ICP customers raise churn and support cost [practitioner] | Tomasz Tunguz: https://tomtunguz.com/icp-and-disqualification/ |
| Few attributes | Most founders settle on about three [practitioner] | Lenny's Newsletter: https://www.lennysnewsletter.com/p/how-to-identify-your-ideal-customer |
| Fit vs engagement | Separate axes and quadrants; backtest on 30-50 wins plus losses; quarterly recalibration [vendor] | Clay: https://www.clay.com/guides/how-to-build-a-lead-scoring-model |
| Look-alikes, value band | 25 nearest closed-won customers, 90th-percentile ARR; fit 0-100 in the CRM [company]. The pack's 25th-75th percentile of the 5 nearest is its own [pack default], inspired by this | Clay: https://www.clay.com/blog/how-clay-identifies-tier-1-accounts |
| GTM share signal, book sizes | Best customers have 10%+ of headcount in GTM; books of 60/50/45 [company] | Growth Unhinged on Clay: https://www.growthunhinged.com/p/inside-clay-s-gtm-machine |
| Separate models | ICP fit, revenue range and engagement as three models [company] | Brex engineering: https://medium.com/brexeng/prioritizing-sales-outreach-with-account-scoring-fd98c1c4ad6b |
| Routing rules | Public routing by MRR, headcount, users and tenure [company] | PostHog handbook: https://posthog.com/handbook/growth/sales/lead-scoring |
| Fit and engagement labels, decay | A-C fit, 1-3 engagement; decay rules [company docs] | HubSpot: https://knowledge.hubspot.com/scoring/build-lead-scores |
| Validation by tier | Conversion should step up by tier, no look-ahead [practitioner] | Pedowitz: https://www.pedowitzgroup.com/how-do-you-validate-scoring-models |
| Data needed for predictive scoring | 1,000 leads and 120 conversions per segment [company docs] | Salesforce: https://help.salesforce.com/s/articleView?id=einstein_sales_data_requirements.htm |
| Data needed for win/loss | 100 closed deals [company docs] | Gong: https://help.gong.io/docs/review-win-loss-analytics |
| Healthy tier share | 15-35% of leads rated good; recall scale [vendor] | MadKudu (HG Insights): https://help.hginsights.com/docs/recall-and-precision-how-is-the-performance-of-a-prediction-model-measured.md |
| Weights and signal count | Weights 1x-20x, up to 30 signals, avoid over-weighting one [vendor] | Keyplay: https://docs.keyplay.io/en/articles/8712837-build-your-icp-scoring-model |
| Timing bands | Fit as a filter, timing as priority bands [vendor] | Common Room: https://www.commonroom.io/blog/account-prioritization/ |
| Weight of evidence, IV | Credit-scorecard technique and IV reading bands [convention] | Standard credit-scoring practice (e.g. N. Siddiqi, *Credit Risk Scorecards*, Wiley) |
| Intervals on rates | 95% Wilson score interval [convention] | E. B. Wilson (1927), "Probable inference, the law of succession, and statistical inference", *JASA* 22(158) |
| Rank agreement | Spearman's rank correlation [convention] | Standard statistics (C. Spearman, 1904) |
| Lost-reason differential | A theme's share in one group minus its pooled share in the others; at least 2 items and 5% share. Idea only, no code copied | seed-scout, in Jake Schincariol's seed skills (MIT licence) |
| Existing customers, expected value | Match prospects to customers on domains and aliases; rank by headroom x win chance from your own history. Mechanism only | an internal account-ranking method; no names, labels or numbers taken |
| Shrinking small-sample rates | Pull a rate toward the overall rate by m pseudo-deals; m = 10 is the pack's own [pack default] | Standard empirical-Bayes / additive smoothing [convention] |
| CSV formula safety | Prefix cells starting = + - @ tab CR with ' | OWASP, "CSV Injection": https://owasp.org/www-community/attacks/CSV_Injection |

## Wiki-backed defaults (added 2026-12-11)

These come from the RevOps wiki. The skill copies each rule here; it never reads the wiki at run time.
Claims the wiki labels as operator practice come from an anonymised operator interview (2026-12-10),
generalised; they are practice, not measured benchmarks.

| Topic | What it supports | Source | Wiki page |
|---|---|---|---|
| Intent is a tiebreaker | Fit, intent and lead score are separate layers; third-party intent breaks ties but never triggers outreach alone; recalibrate every quarter [operator] | Operator interview, anonymised (2026-12-10) | [lead lifecycle](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/connective/lead-lifecycle.md) |
| Routing order, R01-R09 | Open opportunity, then customer (CSM same team, AE new team or product), then owned account, then low fit to nurture or self-serve with no person, then fit by segment [operator] | Operator interview, anonymised (2026-12-10) | [lead and account routing spec](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/lead-account-routing-spec.md) |
| First match wins | Assignment rule entries are checked in order and the first match assigns the record [vendor] | Salesforce Help, "Set up assignment rules", undated, read 2026-12-10: https://help.salesforce.com/s/articleView?language=en_US&id=service.creating_assignment_rules.htm&type=5 | [lead and account routing spec](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/lead-account-routing-spec.md) |
| Owned accounts skip the pool | Routing tools can skip records already owned by an active member [vendor] | LeanData, "Reassigning records owned by inactive users", undated, read 2026-12-10: https://leandata.com/resources/reassigning-inactive-owned-records | [owned-account leads misrouted](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/owned-account-leads-misrouted.md) |
| BDRs work only unowned accounts; domain measure | BDRs prospect only accounts no AE owns; a domain measure (clients managed) can beat headcount [operator]; vertical companies segment on customer type and volume [filing] | Operator interview (2026-12-10); Toast, Form 10-K for 2025, filed 2026-02-18: https://www.sec.gov/Archives/edgar/data/1650164/000165016426000057/tost-20251231.htm | [ICP, segmentation and territories](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/connective/icp-segmentation-territories.md) |
| Stale model check | Compare score bands with recent quarters' wins; record the date of the last test; retest quarterly [operator]. Product-led companies score fit, value and intent [vendor] | Operator interview (2026-12-10); ProductLed, "How to define PQLs", 2021-09-02: https://productled.com/blog/how-to-define-pqls | [stale scoring model](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-scoring-model.md) |
| PQA route and threshold | A PQA groups an account's connected users; thresholds such as 50% or 80% of users need testing; PQA signals from customers go to success [vendor] | Pocus, "Definitive PQL guide, part 3", 2021-11-04: https://www.pocus.com/post/pql-guide-part-3-advanced-product-qualified-lead-scoring-concepts ; Pocus, "Product-led sales AMA with Kyle Poyar", 2023-02-20: https://www.pocus.com/blog/product-led-sales-pls-ama-kyle-poyar-openview-pls-benchmarks | [PQA to opportunity rate](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/pqa-to-opportunity-rate.md) |
| Early-stage beachhead | One written beachhead ICP with A/B/C tiers and a lead pool or round robin, no predictive model until there are enough wins [operator] | Operator interview (2026-12-10) | [early-stage](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/segments/early-stage.md) |
| Engagement cut points 67 / 34 | Shared with `revops-territories` so the two skills agree [pack default]; no published source | none | - |

Not used: Snowflake's reported 2x conversion (a vendor case study), and HubSpot's ICP impact
figures (no stated method).

Check ideas prompted by B2B-revops-skills (MIT, Rutger Katz / Neon Triforce), revopsskills (MIT, Stan Rymkiewicz / DefaultHQ) and coreyhaines31/marketingskills; no thresholds adopted.

These
checks are the pack's own: the free-mail and competitor domain gate (the free-mail list is a
[pack default]), domain normalisation, and median sales cycle and won deal size per tier.
