# Sources behind the defaults

Read on 2026-12-05. Labels as in `method.md`. Vendor material supports the practice described, not
the size of any number.

| Topic | What it supports | Source |
|---|---|---|
| Coverage is not 1 / win rate | narrow vs broad win rate; week-3 pipeline conversion (the pack reads week 3 as days 14-20); 34% → about 2.9x [practitioner] | Dave Kellogg: https://www.kellblog.com/target-pipeline-coverage-is-not-the-inverse-of-win-rate/ |
| To-go coverage | remaining pipeline / amount still to sell; scrub weeks 2, 5, 8; snapshots weeks 3, 6, 9 [practitioner] | Kellogg: https://www.kellblog.com/using-to-go-coverage-to-better-understand-pipeline-and-improve-forecasting/ |
| Triangulation | roll-up, stage-weighted, category-weighted and conversion forecasts side by side [practitioner] | Kellogg: https://www.kellblog.com/use-triangulation-forecasts-for-better-conversations-about-the-forecast/ |
| Coverage rule of thumb | coverage ≈ 1 / win rate; 3x ↔ 33% [vendor] | Salesforce: https://www.salesforce.com/blog/pipeline-coverage/ · Outreach: https://outreach.io/resources/blog/sales-pipeline-coverage-ratio |
| Higher coverage view | at least 5x of the bookings target [practitioner] | Tomasz Tunguz: https://www.tomtunguz.com/sales-implementation-guide/index.md |
| Two-proportion test | pooled z-test for a difference between two win rates, with n shown [research] | NIST/SEMATECH e-Handbook of Statistical Methods, section 7.3.3: https://www.itl.nist.gov/div898/handbook/prc/section3/prc33.htm |
| Decision-maker on commit deals | the economic buyer has the authority to buy; don't commit a deal without them [practitioner] | MEDDICC: https://meddicc.com/meddpicc-sales-methodology-and-process |
| Velocity | (opportunities x average value x win rate) / cycle days [vendor] | Salesforce: https://www.salesforce.com/blog/sales-velocity/ |
| Velocity by segment | split by segment, measure over at least a quarter [vendor] | HubSpot: https://blog.hubspot.com/sales/sales-velocity |
| Net new pipeline | created minus removed as a leading indicator [practitioner] | a16z: https://a16z.com/11-key-gtm-metrics-for-b2b-startups/ |
| Stale deals | the practice of flagging deals at a multiple of normal time in stage [vendor page]; the 1.5x and 2x multiples are [pack default], as no named practitioner or study was found | Outreach: https://www.outreach.ai/resources/blog/sales-pipeline-ageing |
| Slippage | pushes win less, more so out of the month or quarter (13,439 opportunities) [vendor]; threshold now 30 days, see below | Gong: https://www.gong.io/blog/your-crm-close-date-isnt-giving-you-the-full-picture-heres-what-youre-missing |
| Waterfall | start, new, won, increased, moved in, moved out, decreased, lost [vendor] | Salesforce Trailhead: https://trailhead.salesforce.com/content/learn/modules/sell-smarter-with-pipeline-inspection/understand-pipeline-health-with-metrics-and-charts |
| Same-period deals | created and closed in one period need explicit handling [vendor] | Fullcast: https://support.fullcast.com/performance/docs/pipeline-change |
| Forecast categories | Pipeline, Best Case, Commit, Closed, Omitted; cumulative roll-ups [company docs] | Salesforce Trailhead: https://trailhead.salesforce.com/content/learn/modules/sales-forecasting/configure-sales-forecasting-in-salesforce |
| Commit at 90% | commit should close about 90%; five commit questions [vendor] | Salesloft (Clari): https://www.salesloft.com/resources/blog/defining-sales-forecast-categories-to-drive-reliable-revenue |
| Commit at 90%+ | [practitioner] | SaaStr: https://www.saastr.com/dear-saastr-what-are-the-different-types-of-commits-each-sales-rep-should-make |
| Forecast and review | forecast = won + committed + upside x historical close rate; no next step → closed-lost [practitioner] | Point Nine: https://writing.pointnine.com/p/sales-forecasts-and-pipeline-reviews |
| Probabilities | calculated by sales ops across many deals, not rep guesses [research firm] | Forrester: https://www.forrester.com/blogs/stop-asking-salespeople-to-estimate-probabilities-in-their-forecast-process/ |
| CRM defaults | stage probability defaults to 100% until changed [company docs] | Pipedrive: https://support.pipedrive.com/en/article/probability-in-pipedrive.md |
| Recalibrate | build probabilities from 12+ months of own conversion, recalibrate quarterly [practitioner] | https://hackernoon.com/your-crm-stage-probabilities-were-made-up-calibrate-them-in-an-afternoon |
| Accuracy and bias | 1 - abs error / actual; bias per rep; WAPE [practitioner] | Umbrex: https://umbrex.com/resources/company-analysis/sales/forecast-accuracy/ · https://hackernoon.com/measuring-sales-forecast-bias-with-tracking-signals-and-sql |
| Accuracy goal | over half miss monthly forecast by more than 10% (Forrester Consulting survey) [vendor-cited] | Salesloft: https://www.salesloft.com/resources/blog/defining-sales-forecast-categories-to-drive-reliable-revenue |
| Stage criteria | clear, objective entry and exit criteria [practitioner] | Winning by Design: https://winningbydesign.com/design/gtm-process-design |
| Buyer-verified stages | forecasts driven by verifiable buyer outcomes (2018 report, abstract) [research firm] | Forrester: https://www.forrester.com/report/enabling-better-pipelineforecasting-accuracy/RES174031 |
| Buyer-verified exits | exit on a verifiable buyer commitment, not "proposal sent" [practitioner] | https://www.supered.io/blog/sales-process-template/ · https://resources.rework.com/libraries/pipeline-management/pipeline-stages-design |
| Stage count | 5-7 stages; beyond about 8 reps can't tell them apart (guide-level) [practitioner] | https://digitalapplied.com/blog/sales-pipeline-stage-definitions-2026-crm-framework |
| Weekly rhythm | CEO and COO review week-over-week forecast changes [company] | Salesforce: https://www.salesforce.com/blog/salesforce-forecasting/ |
| Weekly rhythm | Monday deep dive; managers focus on warnings and the roll-up vs call gap [company] | Gong: https://www.gong.io/blog/accurate-sales-forecasting-gong-at-gong · https://help.gong.io/docs/start-using-gong-forecast |
| Commit cross-check | commit deals need two-way activity and a booked next meeting [vendor] | Gong: https://help.gong.io/v1/docs/recipe-cross-check-your-teams-forecast |
| Wilson interval | score interval for a proportion, sound at small n and near 0% or 100% [research] | Wilson, E. B. (1927), JASA 22(158): 209-212 · NIST/SEMATECH e-Handbook 7.2.4.1: https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm |
| Kaplan-Meier | product-limit estimate with right-censored (still open) cases [research] | Kaplan, E. L. and Meier, P. (1958), JASA 53(282): 457-481 |
| CSV injection | neutralise cells starting with = + - @ tab or CR with a leading quote [practitioner] | OWASP: https://owasp.org/www-community/attacks/CSV_Injection |
| Public stage example | stages, exit criteria, MEDDPPICC [company handbook] | GitLab: https://handbook.gitlab.com/handbook/sales/commercial/comm-sales-opp-stages/ |

## Added from the RevOps wiki (2026-12-11)

Each row names the source behind a changed default or definition and the wiki page that reads it. The skill
copies the rule; it never reads the wiki at run time.

| Topic | What it supports | Source | Wiki page |
|---|---|---|---|
| Exclusions, not losses | Unqualified and Duplicate are closed outcomes that are not losses; Unqualified only before acceptance [company] | GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01: https://handbook.gitlab.com/handbook/sales/field-operations/gtm-resources/ | [opportunity stage definitions](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/opportunity-stage-definitions.md), [win rate without a definition](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/undefined-win-rate.md) |
| Accuracy on the early call | judge accuracy on the week-3 forecast; the last call flatters it [practitioner] | Kellogg and Lavner, "Founder's guide to B2B sales", Balderton Capital, 2023: https://relayto.com/relayto/balderton-the-founders-guide-to-b2b-sales-laer5djjmwt3u/bB3MXCHA28 | [forecast accuracy](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/forecast-accuracy.md) |
| Commit from a fixed snapshot | slip rate = commit at a fixed point not closed won by period end [vendor] | Salesloft, "What is deal slippage", 2020-01-09: https://www.salesloft.com/resources/blog/deal-slippage | [commit slip rate](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/commit-slip-rate.md) |
| Week-3 snapshot | snapshot on a fixed day and store it; late views hide slips and pull-ins [practitioner] | Kellogg, "Using triangulation forecasts ...", Kellblog, 2021-04-29: https://www.kellblog.com/use-triangulation-forecasts-for-better-conversations-about-the-forecast/ · Kellogg, "Using pipeline conversion rates as triangulation forecasts", 2017-11-14: https://www.kellblog.com/using-pipeline-conversion-rates-as-triangulation-forecasts/ | [commit slip rate](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/commit-slip-rate.md) |
| Push threshold | win rates fall once close dates move 30+ days, and further into the next month or quarter (13,439 opportunities) [vendor]. The pack read the same chart as 21 days before; this follows the wiki's reading | Gong Labs, "Your CRM close date isn't giving you the full picture", 2021-06-24: https://www.gong.io/resources/labs/your-crm-close-date-isnt-giving-you-the-full-picture-heres-what-youre-missing/ | [close-date push rate](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/close-date-push-rate.md) |
| Repeated pushes | close date moved more than three times: win rates 77% lower (4.2 million opportunities) [vendor; direction, not size] | Ebsta and Pavilion, "B2B sales benchmarks 2024", 2024-02: https://www.ebsta.com/wp-content/uploads/2024/02/B2B-Sales-Benchmarks-2024_.pdf | [close-date push rate](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/close-date-push-rate.md) |
| Commit pushed twice | a date pushed twice is a warning; no deal pushed more than twice without a manager review; lower the category [vendor] | Revspire, "Pipeline hygiene: rules, weekly checklist and metrics", updated 2026-10-27: https://www.revspire.io/resources/blogs/the-complete-2026-guide-to-pipeline-hygiene-for-revenue-leaders | [stale pipeline](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-pipeline.md) |
| Stale after 30 days | no recent activity on any deal; 14-30 days [operator interviews, generalised] | operator interviews, 2026-12-10 and 2026-12-11 (no public source) | [stale pipeline](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-pipeline.md) |
| Deal type apart | new business, expansion and renewal win at very different rates (19% vs 45% in one dataset) [vendor; direction, not size] | Ebsta and Pavilion, "2025 GTM benchmarks", 2025: https://benchmarks.ebsta.com/hubfs/V3%202025%20Benchmark%20Report/gtm_benchmarks_digital_report.pdf | [pipeline management](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/connective/pipeline-management.md), [win rate without a definition](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/undefined-win-rate.md) |
| Usage: committed only | pipeline coverage only for new committed business; consumption forecast as ranges [practitioner] | Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31: https://revengine.substack.com/p/forecasting-in-a-usage-based-world | [usage revenue forecast like bookings](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/usage-forecast-as-bookings.md) |

Ideas borrowed (ideas only, no code copied; thresholds are [pack default] unless a row above sources them):

| Project | Licence | Idea used here |
|---|---|---|
| retentioneering-tools (product-analytics skill: analysis recipes R2, R4, R7, R9 and its validation checklist) | Apache-2.0 | won vs lost path diff over an equal early window with outcome stages cut (leakage guard); n and Wilson intervals on small cells; counting censored (still open) cases in time to outcome; validate a simulation against outcomes before trusting it |
| seed-skill (seed-scout) | MIT | differential share: share in this group minus the pooled share elsewhere, shown as "N of M" |
| agency-agents (sales-pipeline-analyst) | MIT | Monte Carlo forecast range from per-deal win probabilities |
| ECC (inventory-demand-planning) | MIT | tracking signal = cumulative error / MAD with a ±4 band |

Check ideas prompted by B2B-revops-skills (MIT, Rutger Katz / Neon Triforce), revopsskills (MIT, Stan Rymkiewicz / DefaultHQ) and coreyhaines31/marketingskills; no thresholds adopted.

Not used as benchmarks: Clari's "98% by week 2" and 96-98% accuracy claims, Gong's "80% less
likely without a decision-maker", and the Pavilion and Ebsta coverage and win-rate medians. The
Ebsta figures above back a direction only (types differ; repeated pushes win less), never a threshold.
