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

Not used: Snowflake's reported 2x conversion (a vendor case study), and HubSpot's ICP impact
figures (no stated method).

Check ideas prompted by B2B-revops-skills (MIT, Rutger Katz / Neon Triforce), revopsskills (MIT, Stan Rymkiewicz / DefaultHQ) and coreyhaines31/marketingskills; no thresholds adopted.

These
checks are the pack's own: the free-mail and competitor domain gate (the free-mail list is a
[pack default]), domain normalisation, and median sales cycle and won deal size per tier.
