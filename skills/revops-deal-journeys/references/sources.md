# Sources

Read on 2026-12-10. Labels as in `method.md`. Thresholds are [pack default] unless a row sources them.

| Topic | What it supports | Source |
|---|---|---|
| Stage conversion definition | reached = entered the stage or any later one; conversion = reached(next) / reached [company] | this pack: `revops-pipeline-forecast/references/method.md` (replicated, not imported) |
| Wilson interval | score interval for a proportion, sound at small n and near 0% or 100% [research] | Wilson, E. B. (1927), JASA 22(158): 209-212 · NIST/SEMATECH e-Handbook 7.2.4.1: https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm |
| Two-proportion test | pooled z-test for a difference between two rates [research] | NIST/SEMATECH e-Handbook 7.3.3: https://www.itl.nist.gov/div898/handbook/prc/section3/prc33.htm |
| Bonferroni correction | alpha / number of tests for a family of comparisons [convention] | Dunn, O. J. (1961), "Multiple comparisons among means", JASA 56(293): 52-64 |
| Landmark analysis | compare groups on what happened by a fixed time, among those still at risk then, to avoid guarantee-time (exposure) bias [research] | Anderson, Cain and Gelber (1983), "Analysis of survival by tumor response", J Clin Oncol 1(11): 710-719 |
| CSV injection | neutralise cells starting with = + - @ tab or CR [practitioner] | OWASP: https://owasp.org/www-community/attacks/CSV_Injection |

## Added from the RevOps wiki (2026-12-11)

The skill copies each rule; it never reads the wiki at run time.

| Topic | What it supports | Source | Wiki page |
|---|---|---|---|
| Exclusions, not losses | Unqualified and Duplicate are closed outcomes that are not losses; Unqualified only before acceptance [company] | GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01: https://handbook.gitlab.com/handbook/sales/field-operations/gtm-resources/ | [opportunity stage definitions](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/opportunity-stage-definitions.md) |
| Engagement within deal types | new business about 8 stakeholders, expansion about 5; decision-makers engaged in the first two stages, about 55% higher win rates (655,000 opportunities; correlational) [vendor; direction only] | Ebsta and Pavilion, "2025 GTM benchmarks", 2025: https://benchmarks.ebsta.com/hubfs/V3%202025%20Benchmark%20Report/gtm_benchmarks_digital_report.pdf | [stakeholders per opportunity](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/stakeholders-per-opportunity.md), [single-threaded deals](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/single-threaded-deals.md) |
| Mantel-Haenszel test | association in 2x2 tables pooled across strata, controlling for the stratum [research] | Mantel, N. and Haenszel, W. (1959), "Statistical aspects of the analysis of data from retrospective studies of disease", J Natl Cancer Inst 22(4): 719-748 | - |
| Economic buyer before late stages | know who signs and engage them before the late stages [practitioner] | MEDDICC: https://meddicc.com/meddpicc-sales-methodology-and-process | [single-threaded deals](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/single-threaded-deals.md) |
| Cycle length won vs lost, by type | from acceptance to close, won and lost apart, split by type [company; vendor] | GitLab Handbook (as above) · Ebsta and Pavilion 2025 (as above) | [sales cycle length](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/sales-cycle-length.md) |
| Stall at the won P75 | past the 75th percentile for won deals, or 1.5x the stage average with no recent activity [vendor] | Revspire, "Pipeline hygiene", updated 2026-10-27: https://www.revspire.io/resources/blogs/the-complete-2026-guide-to-pipeline-hygiene-for-revenue-leaders · Stelzer, "How to measure sales pipeline health", Weflow, 2026-10-26: https://www.weflow.ai/blog/sales-pipeline-health | [stale pipeline](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-pipeline.md) |

Ideas borrowed (ideas only, no code copied):

| Project | Licence | Idea used here |
|---|---|---|
| retentioneering-tools (product-analytics skill: analysis recipes for transition matrices, loops, converted-vs-dropped paths and time to outcome; its gotchas and validation checklist) | Apache-2.0 | transition matrix with shares; loops found on the path with only consecutive repeats merged, so A -> B -> A survives; the exposure confound (longer paths have more of everything); target leakage (cut at the outcome); equal windows for both groups; n and Wilson intervals on small cells; association, not cause |
| agency-agents (sales-pipeline-analyst) | MIT | stakeholder breadth and progression velocity as deal-health signals; flag deals sitting in a stage too long. Its 1.5x stage multiple, $50K single-thread line and "2-3x" multi-threading figure are not used |

Not used as benchmarks: vendor claims about how much multi-threaded or high-activity deals win. The Ebsta
figures above back a direction (types differ; decision-makers early go with winning), never a threshold.
