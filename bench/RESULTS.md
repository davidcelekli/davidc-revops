# Test, eval and benchmark results

## Baseline refreeze (25 December 2026)

The baseline was frozen again on main at `0f69fe46`, after pull requests #43 to #50, which added the feedback themes
skill and more tests. The skills ran 17,340 jobs with no crashes, and Gradia graded all 203,666 cases with no errors.
The ratchet passes on all 100 worlds: 200,261 of the 200,365 gated checks pass, and the 104 failures are the same
ones listed in `bench/ratchet.json` since the last refreeze. Pull requests #51 to #53, merged after `0f69fe46`, change
no skill code.

## Baseline refreeze (24 December 2026)

The baseline was frozen again on main at `1dd14e74`, after pull requests #31 to #42. Gradia graded all 203,580 cases
with no errors. By the adapter's pass rule, 200,175 of the 200,279 gated checks pass. The 104 failures are in
marketing-performance (48, MQL acceptance), lead-lifecycle (38 pipeline per SDR, 15 average value by currency),
territories, doc-extract and renewals (1 each). They are listed in `bench/ratchet.json`, and CI fails when any other
check stops passing on the nine worlds it runs ([how the ratchet works](README.md#the-regression-ratchet-in-ci)).

**Gate before the merge.** Pull requests #31 to #39 and #42, stacked, were gated against the previous baseline before they were
merged. The gate reported "fail" for one reason only: the run took 21,493 seconds against a cap of 18,000 (skills
7,008 s, grading 14,485 s, on a machine running other heavy jobs). Every quality measure passed: 0 checks regressed,
2,165 known gaps now pass, 74,106 of 74,108 planted findings were found and decoys raised 0 false alarms
(0 of 41,191). The merge was approved with the runtime overrun noted. The cap stays at 18,000 seconds.

## Round 3 (17 December 2026): 100 companies, all 19 skills

Fifty more simulated companies joined the benchmark, and every skill is now tested on company data. The new companies cover 50 industries outside the first two rounds, from a 12-person firm to a group of 21,000, with 18 org shapes, 11 kinds of price list and 5 levels of RevOps maturity. All 100 companies together use 17 currencies.

| Measure | Round 2 | Round 3 |
|---|---|---|
| Simulated companies | 50 | 100 |
| Skills tested on them | 12 | 19 |
| Gated checks | 14,228 | 199,758 |
| Passed | 14,228 | 199,755 |
| Checks on the original 50 companies | 14,228 / 14,228 | 14,228 / 14,228 |
| Skill tests | 2,173 | 4,858 |
| Wiki metric pages tested from data | not counted | 80 of 80 |
| Wiki failure-mode pages tested from data | not counted | 61 of 66 |

The run covered commit `ab466d93` (17,304 jobs, no crashes). Against the frozen baseline of all 100 companies (`nogit-0fcf36849b05`, from the run before the fixes that followed judge pass 3), Gradia found **0 of 199,758 checks worse** on the same data and keys, and the gate passed. None of the 41,191 look-alikes was wrongly flagged. Scores: [scorecard.json](results/round3/scorecard.json).

### First look, blind score and final score

A benchmark that is fixed until it passes proves little by itself, so three scores are kept apart:

- **First look:** the skills as they were, on companies they had never seen.
- **Blind:** after fixes made from 25 of the new companies (the development half), on the 25 kept aside. Nobody looked at the kept-aside results before this run.
- **Final:** after fixing what the blind run found. The companies are no longer unseen, so read this as a regression score, not as proof of how the skills do on new data.

| On the 25 companies kept aside | First look | Blind | Final |
|---|---|---|---|
| Contracts | 94.23% | 98.62% (12,549 / 12,724) | 99.99% (12,723 / 12,724) |
| CPQ | not run | 98.27% (7,915 / 8,054) | 100% (8,054 / 8,054) |
| The other 17 skills | 99.06% | 99.62% (71,655 / 71,930) | 100% (71,930 / 71,930) |

Of the 139 CPQ misses, about 20 came from one signing bug in the skill: an agreement whose template has no price table could not be signed. The others were errors in the answer keys (see [Key changes](README.md#key-changes)).

### Misses that stay

| Company | Check | Why it stays |
|---|---|---|
| lexumbra | a special term in a statement of work (`FAM05-sow-T01`) | The order of the two payments is turned around ("60 per cent is invoiced on 1 November 2025; the preceding 40 per cent is invoiced on signature"). The skill neither reads it nor lists it for a person |
| tavolzi | how much a drop in gift cards sold raises churn risk | The skill gives 2.36 and the key 2.57. Tied accounts sit on the edge of the lowest third; the skill counts them in part, so that the order of the rows can't change the result |
| gridovar | a warning that a peer group is too small to compare | The group's CEO owns accounts with a blank segment. The skill counts them "to confirm", the key does not |

### Hard contract wording, reported but not gated

3,151 further checks use contract wording chosen to be unusual. 2,015 pass. They are reported and never gated, because the honest answer to some of them is "a person should read this".

A separate test used 100 new tricky sentences, run once:

| Method | Right | Wrong | Listed for a person | Silent |
|---|---|---|---|---|
| The skill's scripts on the original | 51 | 17 | 22 | 10 |
| The scripts on a plain-English rewrite | 62 | 18 | 13 | 7 |
| An AI model reading the original | 97 | 0 | 3 | 0 |

Rewriting first did not make wrong answers rarer, so the skill tells the agent to read the original sentence behind every value and to show both readings where they differ. One model and one set of 100 sentences: treat 97 as encouraging, not as a rate to rely on.

### LLM-as-judge review of the reports

| | Pass 1 | Pass 2 | Pass 3 | Pass 4 | Pass 5 |
|---|---|---|---|---|---|
| Reports | 72 (18 skills, 4 companies) | 95 (19 skills, 5 companies) | 46 (complete audits of 10 companies, the other 18 skills at 2) | 69 (the same 46, plus 5 more audits and the other 18 skills at a third company) | 88 (the same 69, plus all 19 skills at a company no judge had seen) |
| Criteria passed | 328 of 400 | 405 of 525 | 268 of 298 | 424 of 447 | 524 of 552 |
| Main figures match the data | 72 / 72 | 95 / 95 | 46 / 46 | 69 / 69 | 88 / 88 |

Each pass ran after the fixes from the one before. Judges from pass 2 on were told to recompute figures and read each report as its reader would, and passes 3, 4 and 5 each used fresh judges. Pass 5 graded commit `a23cda4e`, which fixed the 22 failures of pass 4. It failed 27 criteria and left one undecided.

The fair comparisons between pass 4 and pass 5:

| | Pass 4 | Pass 5 |
|---|---|---|
| Complete audit, the same 15 companies | 151 of 165 | 150 of 165 |
| The other 18 skills, the same 3 companies | 273 of 282 | 277 of 282 |
| All 19 skills at a company no judge had seen (otavelle) | not judged | 97 of 105 |

The complete audit did not improve overall. None of its pass-4 failures came back, but one fix brought a new mistake: a sentence that counts how many findings name more than one owner gave 9 of 10 where its own lists show 10 of 10. That one sentence failed 7 reports.

In pass 4 one judge by accident ran another judge's script and saw part of its reasoning. In pass 5 one judge cleared its own temporary files with a command that could also have removed other processes' temporary files of the same name; no verdict file was lost, and all 88 are kept.

**Most failures of pass 5 are fixed in commit `ab466d93` but have not been judged again.** The benchmark, the gate and every test suite were rerun on that commit (above). Fixed:

- **Complete audit, the owner count (7 reports).** The sentence now counts what its own lists show.
- **Complete audit, metrics called readable and not readable in one step (4).** MQL acceptance rate and forecast category conversion now wait for the definition they need, as lead stage conversion and forecast accuracy already did.
- **Complete audit, renewal records (3).** The fix now says contracts already signed need a one-time load.
- **Complete audit, other (2).** A note for the auditor no longer appears inside a question put to the company, and a product-led, usage-based firm gets advice on self-serve accounts.
- **Dashboards (2).** "Pushed to a later period" now says month or quarter, and the pipeline chart compares losses with everything added, not only new deals.
- **Data audit, lead lifecycle, marketing, onboarding, deal desk, ICP scoring, quota capacity (1 each).** Money no longer sits under count headings; a ratio at the edge of the band shows enough decimals to read the verdict; two tables with different date windows say so; the row count says one row per milestone; open deals' planned close dates are labelled as such; the win-rate label names every kind of loss it leaves out; and the report says the comp plan pays on less than it counts.

Still open:

- **Complete audit, priority (byrovand).** A sensitive-data incident that has already happened waits for days 31-60 behind an easier fix.
- **Complete audit, maturity (mainfrost).** CPQ level 3 may be too high for what the data shows.
- **CPQ, currency (otavelle).** Prices put the currency code after the amount ("253,000.00 DKK"). This is the skill's set format, kept on purpose.
- **Deal journeys (pixelorne).** One judge abstained on currency because the report shows no money.

The judges are AI agents, not practitioners. Verdicts and quotes are in [results/round3/judge](results/round3/judge).

### What the round changed in the skills

New abilities:

- **Renewals:** a customer health matrix fitted to the user's own churn history, one per customer segment where the history is long enough; product adoption depth; accounts contacted only at renewal.
- **CPQ:** any change to the legal wording, and any free text that promises something, waits for Legal. Approvals are tied to the exact wording. The note about example terms now goes to the seller and never to the customer.
- **Contracts:** tells replacing, amending, part-replacing and running side by side apart, and says which sentence shows it. A whole section swapped for new wording amends the order, unless that section lists what was sold or its prices.
- **Billing:** remaining performance obligations (RPO, cRPO) and price changes. **Marketing:** gross margin, lifetime value, LTV:CAC and the magic number. **Lead lifecycle:** conversion by stage. **Win-loss:** use of enablement content. **Dashboards:** a renewals view.

Corrections that change numbers:

- **Engaged contacts** means a contact who met or replied. The old count stays as `contacts_touched`.
- **Required pipeline coverage** uses only pipeline that was open at the start of the quarter and due in it.
- **Sales cycle** runs from the stage where sales accepted the deal, when the history shows it.
- **Dates** such as 03/04/2026 are read by one shared rule, and the report says when the order is a guess.
- **Fiscal quarters** carry the FY label of the year they end in.
- **Money** shows a currency only where the data or the settings state one.

Corrections to advice:

- **ICP scoring:** a backtest with a part that had too little data is now "inconclusive". It used to say "passed".
- **Data audit:** no longer tells you to retire a field that another fix asks reps to fill in.
- **Complete audit, after judge pass 3:** each fix is proved by a metric with an agreed definition, and advice fits firms that sell services or physical goods.
- **Complete audit:** starts with sizing each finding, names one role to answer for each fix, the group its metric is measured on and a check date, and shows where a high maturity level clashes with a high finding.
- **Territories:** a need for more than 1.5 times today's team is shown as a gap to check, not as a hiring plan.
- **Renewals:** when the back-test says the health score does not separate churners, the score alone no longer puts an account on the action list.

### Limits

- Every company is simulated, and the people who wrote the skills also wrote the generator. Real exports will be messier.
- The quota files hold next year's plan and the territory files this year's quotas, so the two skills show different targets for the same company.
- CPQ errs towards asking Legal. On four blind sets of 40 ordinary order forms each, it held 13, 6, 3 and 5 that a person would have let through; nothing was tuned after the last set. Of the 40 smuggled terms in each set, at least 39 waited for Legal and the other was listed for the seller.
- Gradia is used under permission as the grading harness. It did not review these results.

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

[The 50-case held-out live-retrieval evaluation](HELD-OUT-LIVE-RETRIEVAL.md) reports a separate paired test of recommendation quality across all six revenue stages. [A second paired test](skills-ab/README.md) ran the same design with Claude Sonnet 5.5 on the 100 demo companies (not held out): 493 of 600 checks with the skills against 351 of 600 without.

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
