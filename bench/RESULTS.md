# Test, eval and benchmark results

## 11 December 2026 regrade

The 50-company candidate passed **14,228 of 14,228** checks across the twelve original skills, with no job crashes or false positives on 2,309 decoys, in 44 minutes. The recorded candidate was `1ea583fe08033c89897982a1e1c23fb211cdb033+dirty-1b7d99541657`. The subsequent billing, marketing and lead lifecycle fixes apply to skills outside this cohort.

The release gate rejected the comparison with the historical baseline. Current data and key fingerprints differ after the two [documented key corrections](README.md#key-changes), and one capacity-gap case was removed. Gradia reported zero regressions across 14,228 paired IDs. The frozen baseline remains the recorded historical comparison.

The seven newer skills passed 27 public checks, including audit ranking and format invariance. An independently authored cohort of 26 outlier companies improved from 72/88 to 84/88 after billing and marketing fixes. The four remaining checks expected literal CSV zeroes on reconciled billing rows. Those rows had matching billable and invoiced amounts, a `Billed` verdict, blank row-level shortfalls and a zero shortfall in the summary. The original evaluation is recorded at 84/88.

At the day-14 forecast checkpoint, the nominal 80% interval contained 9 of 16 outcomes across four synthetic companies. All seven misses were above the upper bound. The renewal backtests across the 50-company cohort contained 459 scored churn events and 1,008 unscored churn events. These results describe interval coverage and outcome availability in the synthetic data.

The lead lifecycle scale probe passed four checks on 100,000 rows in 175 seconds after removing a repeated source-row scan. A two-million-row attempt with the fix timed out at 15 minutes.

## Historical results

The following tables describe the first twelve skills at commit `584846b`, before the wiki-grounded fixes. Six skills were renamed on 11 December 2026. The historical rounds are:

- **Round 2 (10 December 2026):** 50 simulated companies, LLM-as-judge review of the written reports, and dataset diagnostics. This page.
- **Round 1 (10 December 2026, as published):** 26 simulated companies, 6,909 checks. See [RESULTS-round1.md](RESULTS-round1.md).

Data generation is ours (`bench/gen`). [Gradia](https://www.gradiahq.com) only grades: the bench calls its evaluation harness by path (`agent_eval`, `evaluation_checks`, `evaluation_dataset_quality`, the semantic-judge contract and its calibration statistics), and no Gradia code is copied. See [CREDITS.md](../CREDITS.md).

[The 50-case held-out live-retrieval evaluation](HELD-OUT-LIVE-RETRIEVAL.md) reports a separate paired test of recommendation quality across all six revenue stages.

## Round 1 and Round 2 side by side

| Measure | Round 1 | Round 2 | Added |
|---|---|---|---|
| Simulated companies | 26 | 50 | +24 |
| Skill unit tests | 1,981 | **2,173** | +192 |
| Bench unit tests (generator, keys, grading, gate, judge) | 258 | 266 | +8 |
| Benchmark checks | 6,909 | **14,229** | +7,320 |
| of which on the original 26 companies | 6,909 | 7,375 | +466 (new check types) |
| of which on the 24 new companies | - | 6,854 | +6,854 |
| Pass rate | 100% | **100%** (14,229 / 14,229) | |
| Recall on planted findings | 100% (2,988) | 100% (6,264 / 6,264) | |
| False positives on look-alike decoys | 0% (0 / 1,170) | 0% (0 / 2,309) | |
| Coverage matrix | 0 short cells of 1,276 | 0 short cells of 1,568 | |
| Data audit hard failures | 0 | 0 (190 benign warnings) | |
| gradia dataset quality | not run | 113 shards, 0 blockers, 0 warnings | |
| LLM-judge failures on 72 reports | not run | 108 on the first pass, 31 on the second | |
| Gate against the frozen baseline | pass | pass: 0 regressed of 14,229 paired | |

## Round 2: what changed

Round 1 left seven gaps open. Each was fixed and given a scripted check:

- **Korean won:** amounts now carry the won sign.
- **Territories test case:** the in-band decoy is placed against every active peer in the segment.
- **Forecast shortfall:** a call below what is already won is flagged, both for the team (`call_below_won`) and per rep (`reps_call_below_won`).
- **Deal journeys:** a timeline for each deal and for each account (`timeline_deals.csv`). Every cycle length is one deal's own span.
- **Quota setting and coverage at drosswick:** quotas are spread by stratified draws. The report now gives open and won-plus-open coverage.
- **Renewal notice deadlines:** missed notice windows come first in the report, then notices due soon.
- **Canadian dollars and other non-USD runs:** a bare `$` is checked as absent from the forecast, territories and renewals reports in all 10 single-currency non-USD companies.

New check types on all 50 companies:
- currency sign;
- team and per-rep call below won;
- per-deal cycle;
- missed notice windows on the first screen;
- territory decoys whose peers include a ramping hire.

## Round 2 benchmark by skill (final run `f50c`)

A check is one graded question about one company's output. The columns are:
- **Recall:** planted findings reported.
- **Decoy FP:** look-alikes wrongly flagged.
- **Messy:** findings still found in malformed exports.
- **Numeric:** figures within tolerance of the key.
- **Robust:** valid, stable output on hard or empty inputs.

| Skill | Checks | Recall | Decoy FP | Messy | Numeric | Robust |
|---|---|---|---|---|---|---|
| call-notes | 890 | 100% (400/400) | 0% (0/250) | 100% | n/a | n/a |
| claim-check | 1,934 | 100% (678/678) | 0% (0/480) | 100% | 100% | 100% |
| cpq | 600 | 100% (350/350) | 0% (0/200) | n/a | 100% | n/a |
| dashboards | 438 | 100% (138/138) | n/a | n/a | n/a | 100% |
| data-audit | 524 | 100% (237/237) | 0% (0/148) | 100% | n/a | n/a |
| deal-desk | 661 | 100% (297/297) | 0% (0/198) | 100% | n/a | n/a |
| deal-journeys | 4,036 | 100% (833/833) | 0% (0/205) | 100% | 100% | n/a |
| doc-extract | 2,530 | 100% (1,957/1,957) | 0% (0/200) | 100% | 100% | 100% |
| icp-scoring | 294 | 100% (146/146) | 0% (0/100) | 100% | n/a | n/a |
| pipeline-forecast | 1,262 | 100% (735/735) | 0% (0/244) | 100% | 100% | n/a |
| renewals | 599 | 100% (301/301) | 0% (0/147) | 100% | n/a | n/a |
| territories | 461 | 100% (192/192) | 0% (0/137) | 100% | n/a | n/a |
| **Overall** | **14,229** | **100% (6,264/6,264)** | **0% (0/2,309)** | 100% | 100% | 100% |

There were three runs:

1. **`f50a`:** first pass on 50 companies, 99.87% (14,259 / 14,278). All 19 failures were a key bug: a first-screen check was applied to auto-renew-off decoys that correctly sit under missed windows. The key was fixed, which removed 49 checks.
2. **`f50b`:** after the judge-driven fixes, 14,229 / 14,229. This run was frozen as the baseline.
3. **`f50c`:** the final code, graded against the `f50b` baseline. 14,229 / 14,229, 0 regressed, 0 unpaired.

The final run took 2,169 s: 755 s running skills and 1,414 s grading with gradia.

## Round 2 unit tests by skill

| Skill | Runner | Round 1 | Round 2 |
|---|---|---|---|
| revops-call-notes-to-crm | unittest | 192 | 202 |
| revops-board-deck-check | unittest | 116 | 120 |
| revops-cpq | node --test | 161 | 161 |
| revops-dashboards | unittest | 304 | 347 |
| revops-crm-data-audit | unittest | 201 | 212 |
| revops-deal-desk | unittest | 168 | 173 |
| revops-stage-conversion | unittest | 92 | 117 |
| revops-contract-extract | node --test | 271 | 271 |
| revops-icp-scoring | unittest | 88 | 105 |
| revops-pipeline-health-forecast | unittest | 150 | 172 |
| revops-renewals | unittest | 118 | 150 |
| revops-territories | unittest | 120 | 143 |
| **Total** | | **1,981** | **2,173** |

All pass; the raw output is in [results/round2/unit_tests.txt](results/round2/unit_tests.txt).

## LLM-as-judge review of the written reports

The scripted checks grade fields. The judges grade what fields can't: whether a report is honest, consistent, labelled correctly and written for its reader.

- **Contract:** gradia's semantic-judge contract (`bench/judge.py`). Each judge sees only the evidence files and returns pass, fail or abstain per criterion. Every pass or fail must quote the evidence verbatim, or it counts as an abstention.
- **Criteria:**
  - five general ones: figures, currency, labels, no leaks, consistency;
  - one specific to each of four skills: call vs won, urgent renewals first, proportionate hiring, one deal per cycle.
- **Sample:** 6 companies × 12 skills = 72 reports, judged before and after the fixes.
- **Judges:** Claude subagents. The repo has no model key.

| Criterion | First pass (`f50a`) fails | Second pass (`f50b`) fails |
|---|---|---|
| figures | 1 | 0 |
| currency | 20 | 3 |
| labels | 8 | 7 |
| no_leaks | 50 | 14 |
| consistent | 26 | 6 |
| one_deal_per_cycle | 2 | 0 |
| call_vs_won | 0 | 0 |
| urgent_first | 0 | 0 |
| hiring_proportionate | 1 | 1 |
| **Total** | **108** | **31** |

Every finding was checked against the outputs before it was fixed. Most were confirmed, for example:
- notes addressed to an agent in a reader's report;
- money with no currency;
- a dashboard headline naming the wrong top loss reason;
- counts that disagreed with their own tables;
- a cycle length spanning two deals.

Some were rejected with evidence: renewals movements "summed across currencies" are already converted to the home currency. Most of the 31 second-pass findings were fixed after that pass, each with a test: the mislabelled ICP win-rate column, the remaining reader-facing pointers to skill files and flags, double rounding, and forecast range labels. Accepted as intended:
- CPQ draft terms that tell the user to replace them;
- signature anchors;
- a USD benchmark noted in a CAD territories report.

Each skill now has a test that fails if its report names a config key, a command-line flag or a skill-internal file.

**Judge check against known answers:** 18 blind reports with labels, before and after a fix. The judges agreed on 23 of 25 scored pairs: 92%, with a Wilson 95% interval of 75–98%. Both disagreements were lenient, and there was 1 abstention. The labels were written by the bench author, not by independent humans, so this is a sanity check, not a calibration.

Evidence: [results/round2/judge/](results/round2/judge/) holds each pass's verdicts and summary, and the known-answer labels and verdicts.

## Can Round 2 be trusted?

- **Data audit:** 0 hard failures across all 50 companies.
- **Coverage:** every finding type appears across companies, motions and eras, with 0 short cells of 1,568.
- **gradia dataset quality** ([results/round2/dataset_quality.json](results/round2/dataset_quality.json)): every reference passes its own checks and inputs are distinct. 113 shards, 14,229 cases, 0 blockers. It is mechanical, so it doesn't prove the keys are right; the audit and the negative control in Round 1 cover that.
- **Frozen baseline:** the gate refuses runs whose data or key fingerprints differ, so a score can't move because the test moved.
- **Runtime cap:** raised from 60 to 90 minutes, because grading time grows with case count (14,229 cases).

## Known limits

- The benchmark again has no headroom: it is a regression guard. New planted findings add difficulty.
- The judges sampled 6 of 50 companies. The judge findings that could be scripted became scripted checks or unit tests; the rest are not gated.
- Judgment-heavy outputs, such as ICP tiers beyond planted cases, territory moves and forecast methods, are graded only through their planted findings.

## Reproduce

```bash
python3 bench/gen/world.py --all       # generate the 50 worlds (deterministic)
python3 bench/gen/export_all.py        # each skill's inputs and the answer keys
python3 bench/audit_world.py           # check the data before any skill runs
python3 bench/coverage.py              # every finding type across every slice
sh bench/gate.sh <run_id>              # run, grade with gradia, compare with the frozen baseline
```

To run every skill's unit tests:

```bash
for d in skills/*/; do
  if [ -f "$d/package.json" ]; then (cd "$d" && node --test "scripts/**/*.test.ts")
  else (cd "$d/scripts" && python3 -m unittest -q); fi
done
python3 -m unittest discover -s bench/tests -q
```

Grading calls gradia by path. Set `GRADIA_HOME` to its folder; by default the bench looks for a `gradia-main` folder next to this repo.
