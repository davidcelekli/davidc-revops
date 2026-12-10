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

Ideas borrowed (ideas only, no code copied):

| Project | Licence | Idea used here |
|---|---|---|
| retentioneering-tools (product-analytics skill: analysis recipes for transition matrices, loops, converted-vs-dropped paths and time to outcome; its gotchas and validation checklist) | Apache-2.0 | transition matrix with shares; loops found on the path with only consecutive repeats merged, so A -> B -> A survives; the exposure confound (longer paths have more of everything); target leakage (cut at the outcome); equal windows for both groups; n and Wilson intervals on small cells; association, not cause |
| agency-agents (sales-pipeline-analyst) | MIT | stakeholder breadth and progression velocity as deal-health signals; flag deals sitting in a stage too long. Its 1.5x stage multiple, $50K single-thread line and "2-3x" multi-threading figure are not used |

Not used as benchmarks: vendor claims about how much multi-threaded or high-activity deals win.
