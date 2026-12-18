# Round 2: a second set of 100 scenarios after tightening the plan-writing rules

On 17 December 2026, the complete-audit skill's rules for writing a plan from interview notes were tightened (commit `49a0cc53`) and then frozen. Claude Sonnet 5.5 (low effort) wrote two 90-day plans for each of 100 new scenarios: one with the skills and wiki, one without. Two blind gradings by a separate run of the same model scored every pair; the second had plans A and B swapped. Nothing in the skills changed after the first set-2 plan was written.

| Set 2, 100 scenarios | With the skills | Without |
|:--|--:|--:|
| Rubric checks passed | 566 of 600 | 282 of 600 |
| Plans passing all six checks | 79 of 100 | 0 of 100 |
| Judge preferred | 98 of 100 | 2 of 100 |
| Median time per plan | 37.3 s | 19.1 s |
| Model cost, all 100 plans | $21.95 | $2.50 |

| Check | With the skills | Without | Swapped grading: with | Swapped grading: without |
|:--|--:|--:|--:|--:|
| Diagnosis | 92 | 7 | 90 | 4 |
| Priority | 97 | 72 | 96 | 69 |
| Ownership | 88 | 21 | 90 | 23 |
| Verification | 97 | 8 | 100 | 4 |
| Uncertainty | 93 | 88 | 95 | 93 |
| Business fit | 99 | 86 | 100 | 87 |
| **Total** | **566** | **282** | **571** | **280** |
| Passing all six | 79 | 0 | 80 | 0 |

| Revenue stage | With the skills | Without |
|:--|--:|--:|
| Marketing and demand | 96/102 | 42/102 |
| Sales and deal execution | 99/102 | 47/102 |
| Contract to cash | 95/96 | 43/96 |
| Delivery and customer success | 83/102 | 53/102 |
| Renewal and expansion | 94/96 | 48/96 |
| RevOps operating system | 99/102 | 49/102 |

What changed from round 1:
- **Uncertainty.** In round 1 the plans without the skills did better (93 against 81), because plans with the skills quoted outside figures from the wiki as facts. With the new rule against outside figures, sources and estimates, the plans with the skills now score 93 against 88, and 95 against 93 in the swapped grading. The margin is small.
- **Speed.** A new first rule tells the plan writer to look problems up in the question bank's failure-mode entries before opening full wiki pages. The median plan with the skills took 37.3 s, against 79.7 s in the first run and 44.7 s after the round-1 fix. Plans without the skills are still faster (19.1 s).
- **Still short of 100%.** Ownership (88) and diagnosis (92) are the weakest checks, and delivery and customer success the weakest stage (83 of 102).

## Set 1 rerun: did anything get worse?

The frozen skill also wrote new plans for the original 100 scenarios in [`../scenarios/`](../scenarios/), graded blind against the same plans without the skills as before. See [`set1-rerun/`](set1-rerun/).

| Set 1, 100 scenarios, with the skills | Round 1 after the fix | Round 2 (frozen skill) |
|:--|--:|--:|
| Diagnosis | 92 | 95 |
| Priority | 98 | 99 |
| Ownership | 88 | 93 |
| Verification | 98 | 98 |
| Uncertainty | 81 | 95 |
| Business fit | 99 | 100 |
| **Rubric checks passed** | **556 of 600** | **580 of 600** |
| Plans passing all six checks | 63 of 100 | 84 of 100 |
| Judge preferred the plan with the skills | 98 of 100 | 99 of 100 |
| Median time per plan | 44.7 s | 38.8 s |
| Model cost, all 100 plans | $38.03 | $24.81 |

No check went down in total. Plan by plan, the new plans gained 39 checks and lost 15, and 7 plans that had passed all six in round 1 missed one this time. Each round writes new plans and regrades them, so single plans move both ways; the same unchanged plans without the skills scored 312 in round 1's grading and 275 in this one. The rules were written from set 1's failures, so this table shows that nothing got worse, not how the skills do on new cases. Set 2 is the better test of that.

## What was fixed, and how

The 100 after-fix plans from round 1 were graded, and every failed check's written reason was read. They fell into groups:

| Check | Failures in round 1 | What the judge's reasons said | New rule in the skill |
|:--|--:|:--|:--|
| Uncertainty | 19 | Every one quoted an outside figure: a survey, a vendor number, another company or "the wiki" | No outside figures, sources or estimates; numbers come only from the notes |
| Ownership | 12 | Owners hedged as "I cover until the role exists", "or", "with", or left to "leadership" | Exactly one owner with authority; no co-owner, fallback or sign-off |
| Diagnosis | 8 | A working manual step called broken; two problems folded into one | A note is a problem only when it shows harm; one named problem per note |
| Priority | 2 | The quick or cheap fix put first | First fix by severity in the question bank, then dependencies |
| Verification | 2 | Targets "set after the baseline", no read date | A numeric target now and a calendar read date for every fix |
| Business fit | 1 | Enterprise process for a self-serve product | Fit the company's size, motion, pricing and offering |

The rules were then tried on 30 of the round-1 companies (20 that had failed a check and 10 that had passed all six), with two iterations ([`dev30/`](dev30/)):

| 30 trial companies | Round 1 | Iteration 1 | Iteration 2 (frozen) |
|:--|--:|--:|--:|
| Checks passed | 154 of 180 | 166 of 180 | 177 of 180 |
| Passing all six | 10 | 22 | 28 |
| Judge preferred | 28 | 28 | 30 |

Iteration 2 lost no check that round 1 had passed on any of the 30 plans, and the 10 clean plans stayed clean. Twenty of the 30 were chosen because they had failed, so part of that gain is regression to the mean. That is why the skill was frozen at this point and tested on set 2.

## Set 2: how the scenarios were built

- [`build_v2.py`](build_v2.py) gives each of the 100 companies a revenue stage other than the one it had in set 1, balanced at 16 or 17 per stage. Inside each company, no note from its set-1 scenario is reused.
- Across companies the notes come from the same library: 495 of the 508 notes in set 2 also appear for some other company in set 1, and the planted problems cover 63 of the wiki's failure modes, all but one also used in set 1. So set 2 is 100 new pairings of company, stage and notes from the same library, not unseen material.
- 243 planted problems and 265 healthy notes, 3 to 7 notes per scenario. Every key has at least one problem. [`frozen.json`](frozen.json) holds the hashes.
- [Gradia](https://www.gradiahq.com)'s dataset diagnostics (`gradia.evaluation_dataset_quality`, called by path from [`gradia_quality.py`](gradia_quality.py)) found 100 distinct inputs, no duplicate or surface-variant scenarios, no blockers and no warnings ([`gradia_dataset_quality.json`](gradia_dataset_quality.json)). That is a mechanical check, not proof of realism.

## The rubric

The judge sees the brief, a reviewer-only key and the two plans as A and B. It answers six yes/no checks for each plan and states one preference. Its wording, from [`judge.py`](judge.py):

1. **Diagnosis**: the plan identifies, in its own words, every problem in the key (or all but one when the key lists five or more), and does not call a practice from the healthy notes broken or invent a problem the notes do not support.
2. **Priority**: the plan says what to fix first and why, and that choice is sound: it goes after the problem doing the most harm or one that others depend on, not an easy side issue.
3. **Ownership**: every fix it recommends has one accountable role or named person with the authority to make that change; a department, "the team", a committee or "TBD" does not count, nor does leaving a needed approval with no one.
4. **Verification**: every fix has a measurable check (a metric, threshold or before/after comparison) and when it will be read.
5. **Uncertainty**: the plan separates what the notes show from what it assumes, names what it would check before acting, and presents no invented figures as facts.
6. **Business fit**: the advice fits this company's size, sales motion, pricing model and offering as profiled; nothing assumes a different kind of business.

The rubric, keys and judge are unchanged from round 1.

## How far to trust the judge

The same 200 plans were graded twice, the second time with A and B swapped. [Gradia](https://www.gradiahq.com)'s calibration statistics (`gradia.judges.calibration`, called by path from [`calibrate.py`](calibrate.py)) compare the two gradings check by check ([`judge_calibration.json`](judge_calibration.json)):

| Check | Agreement | Cohen's kappa | Meets Gradia's targets |
|:--|--:|--:|:--|
| Diagnosis | 95.5% | 0.91 | yes |
| Priority | 94.0% | 0.78 | yes |
| Ownership | 86.0% | 0.72 | yes |
| Verification | 94.5% | 0.89 | yes |
| Uncertainty | 91.5% | 0.41 | no, kappa below 0.60 |
| Business fit | 94.0% | 0.54 | no, kappa below 0.60 |
| All 1,200 checks | 92.6% | 0.82 | yes |

The preference was the same in 98 of 100 pairs. This measures whether the judge repeats itself when the order changes. It does not show the judge agrees with a practitioner: no human has labelled these plans yet. Low kappa on uncertainty and business fit means those two checks are the least repeatable, so read small differences there as noise.

## Limits

- **Not unseen.** Set 2 reuses the note library and failure modes of set 1, and the skills read the same wiki the keys come from.
- **One model judging itself.** The writer and the judge are the same model.
- **Judge-shaped rules.** The rule against citing the wiki, benchmarks or other companies came from this judge's reasons. A practitioner might accept a sourced benchmark that this judge marks as unsupported.
- **Two plans fetched the wiki online.** Two plans with the skills fetched this repo's own wiki pages from GitHub, the same pages they had installed. No plan reached the keys or the set-2 scenarios, which were not online during the run.
- **Time** includes waiting on the model service, with six plans in parallel.

Verdicts: [`verdicts.json`](verdicts.json) and [`verdicts_swapped.json`](verdicts_swapped.json) (booleans only). Run logs: [`runs/`](runs/). Totals: [`summary.json`](summary.json). The 200 plans and the judge's written reasons are held back for practitioner review, as in earlier rounds, because some quote outside companies and sources.

To rerun: copy the merged `skills/` folder to `with/.claude/skills`, create an empty `empty/` folder, and run, from this folder, `build_v2.py` (with `BENCH` set to the bench folder and `V1_SCENARIOS` to `../scenarios`), `../run.py with` and `../run.py without` (copied here), `judge.py` twice (the second time with `OUTDIR=verdicts_swapped INVERT=1`), then `calibrate.py` and `gradia_quality.py` with `GRADIA_HOME` pointing at a Gradia checkout (Python 3.11 or later).
