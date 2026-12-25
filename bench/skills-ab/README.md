# Do the skills help? A paired test on the 100 demo companies

**Latest: [held-out rerun with Opus 5.6](heldout-opus/README.md).** On the December 15 held-out scenarios, the skills raised Opus 5.6 from 288 to 298.5 of 300 checks, all of it on ownership and priority, and left profile fit level (181 vs 179.5 of 200). Three public RevOps skill packs, tested the same way, gained +5, +3.5 and −2 checks, none clear of the judge's noise; head to head, this repo's reports scored higher than all three. **Before that: [round 4](round4/README.md).** New plan-writing rules were tested on 98 fresh scenarios against main's rules and against no skills. With the new rules, plans passed 575 of 588 checks and 86 of 98 passed all six (averages of two blind gradings), against 561.5 and 75 with main's rules and 258 to 274 and 0 without the skills. The gain missed the noise bar written before the run (16 checks); the [round 4 README](round4/README.md) explains why that bar overstates noise.

Every round so far, newest first. Each row links to its method, rubric, data and verdicts.

| Round | Model | Scenarios | Checks passed, with / without | All six, with / without | Preferred with the skills |
|:--|:--|:--|--:|--:|--:|
| [Held-out 50, Opus 5.6](heldout-opus/README.md) | Claude Opus 5.6 | the December 15 held-out 50 | 298.5 / 288 of 300 | 48.5 / 38 | 40–45 of 50 |
| [Round 4, set 3, new rules](round4/README.md) | Claude Sonnet 5.5 | 98 new pairings | 575 / 258–274 of 588 | 86 / 0 | 98 of 98 |
| [Round 4, set 3, main's rules](round4/README.md) | Claude Sonnet 5.5 | the same 98 | 561.5 / 258–274 of 588 | 75 / 0 | 97 of 98 |
| [Round 3, set 2 again](round3/README.md) | Claude Sonnet 5.5 | round 2's 100 set-2 scenarios | 579 / 272 of 600 | 85 / 0 | 100 of 100 |
| [Round 2, set 2](round2/README.md) | Claude Sonnet 5.5 | 100 new pairings | 566 / 282 of 600 | 79 / 0 | 98 of 100 |
| [Round 2, set 1 rerun](round2/set1-rerun/) | Claude Sonnet 5.5 | the 100 below | 580 / 275 of 600 | 84 / 0 | 99 of 100 |
| [Round 1 after the fix](#retest-after-fixing-what-this-found) | Claude Sonnet 5.5 | the 100 below | 556 / 312 of 600 | 63 / 0 | 98 of 100 |
| [Round 1, kept-aside 50 after the fix](#retest-after-fixing-what-this-found) | Claude Sonnet 5.5 | 50 of the 100 | 275 / 153 of 300 | 30 / 0 | 49 of 50 |
| [First run](#first-run) | Claude Sonnet 5.5 | 100 demo companies | 493 / 351 of 600 | 37 / 4 | 91 of 100 |
| [Earlier evaluation](../HELD-OUT-LIVE-RETRIEVAL.md) | GPT-6.2 Sol | 50 new scenarios | 291 / 229 of 300 | 42 / 3 of 50 | 49 of 50 |

Other tests in this repo: every skill's unit tests (`tools/run_tests.sh`), the [wiki correctness evals](../../evals/wiki/RESULTS.md) with deliberately broken skills, and the [bench](../README.md) of 100 simulated companies with its own benchmarks. Scores across rows use different rubrics or scenarios where noted, so compare within a row.

## First run

On 17 December 2026, Claude Sonnet 5.5 (low effort) wrote two 90-day RevOps plans for each of the 100 simulated companies in `bench/`. It wrote one plan with the RevOps skills and wiki installed and one plan without them. A separate run of the same model graded each pair blind. The skills were taken from `main` at `46974329`.

| | With the skills | Without |
|:--|--:|--:|
| Rubric checks passed | 493 of 600 | 351 of 600 |
| Plans passing all six checks | 37 of 100 | 4 of 100 |
| Judge preferred | 91 of 100 | 9 of 100 |
| Median time per plan | 79.7 s | 52.0 s |
| Model cost, all 100 plans | $38.52 | $2.48 |

| Check | With the skills | Without |
|:--|--:|--:|
| Diagnosis | 69 | 17 |
| Priority | 83 | 79 |
| Ownership | 71 | 38 |
| Verification | 90 | 24 |
| Uncertainty | 81 | 93 |
| Business fit | 99 | 100 |

| Revenue stage | With the skills | Without |
|:--|--:|--:|
| Marketing and demand | 88/102 | 54/102 |
| Sales and deal execution | 82/102 | 51/102 |
| Contract to cash | 82/102 | 70/102 |
| Delivery and customer success | 82/102 | 71/102 |
| Renewal and expansion | 71/90 | 56/90 |
| RevOps operating system | 88/102 | 49/102 |

The skills mattered most on diagnosis, verification and ownership. Without them, 81 of 83 failed diagnoses called a practice broken although the notes showed it working, or added a problem the notes did not support. Plans without the skills more often gave a group or a shared owner. They also more often gave a check with no measure or no date. Without the skills the model was better at uncertainty (93 against 81). Plans with the skills more often stated outside figures as facts. Both arms almost always fitted the company's profile.

## Retest after fixing what this found

The judge's reasons pointed to five gaps in the skills' guidance for writing a plan from interview notes:
- plans doubted practices the notes showed working
- owners were left "to be confirmed" or shared
- outside figures were stated as facts
- cheap fixes were put first
- small items had no measure

Commit `615232ee` adds a rule for each to the complete-audit skill, the one every plan written with the skills opened. The companies were split 50/50 within each stage ([`retest/split.json`](retest/split.json)). The rules were written from the other half, and the model then wrote new plans with the skills for the 50 kept aside. Each new plan was graded blind against the same plan without the skills as before, with the same keys and judge.

| On the 50 companies kept aside | Before the fix | After |
|:--|--:|--:|
| Rubric checks passed (with the skills) | 252 of 300 | 275 of 300 |
| Plans passing all six checks | 23 of 50 | 30 of 50 |
| Judge preferred the plan with the skills | 45 of 50 | 49 of 50 |
| Diagnosis | 35 | 46 |
| Priority | 39 | 48 |
| Ownership | 37 | 44 |
| Verification | 47 | 48 |
| Uncertainty | 44 | 40 |
| Business fit | 50 | 49 |

How to read it:
- **Judge noise.** The plans without the skills were not rewritten, yet regrading them moved their score from 174 to 153 of 300. Differences of a few points on one check are noise.
- **Uncertainty did not improve.** Most remaining failures there cite a benchmark that the wiki itself sources, such as a named survey. The rule allows that when the source is given, but this judge counts any figure not in the notes as unsupported.
- **Before the split.** The five gaps were first spotted in a sample of reasons drawn from all 100 companies, before the split, so the kept-aside half is not fully unseen.

The model then wrote plans with the fixed skills for the other 50 companies too, which gives a full 100 after the fix. Half of these companies were used to write the rules, so the kept-aside table above is the fair test; this one shows where all 100 now stand. Each pair was graded blind against the same plan without the skills.

| All 100 companies, after the fix | With the skills | Without |
|:--|--:|--:|
| Rubric checks passed | 556 of 600 | 312 of 600 |
| Plans passing all six checks | 63 of 100 | 0 of 100 |
| Judge preferred | 98 of 100 | 2 of 100 |
| Diagnosis | 92 | 12 |
| Priority | 98 | 76 |
| Ownership | 88 | 27 |
| Verification | 98 | 16 |
| Uncertainty | 81 | 89 |
| Business fit | 99 | 92 |

The plans without the skills were not rewritten, yet this grading scored them 312 of 600, against 351 in the first run. Judge drift of that size applies to both arms, and it is one reason to rely on the kept-aside comparison. Uncertainty is still the check where the plans without the skills do better.

Verdicts and run logs: [`retest/`](retest/).

## Method

- **Scenarios.** Each company gets one revenue stage, balanced across the six stages (17 per stage, 15 for renewals). The stage is the one where its interviews hold the most notes. Each scenario gives the company's profile and 3 to 9 lines of interview notes. Each line is labelled by the part of the business it covers, not by a question-bank id. The notes come from the bench's audit plan for each company (`bench/gen/ext/service_catalog.py`). Some notes show a planted problem, and the rest describe a practice that works. That gives 274 planted problems and 282 healthy notes. [`build.py`](build.py) writes them, and [`frozen.json`](frozen.json) holds each scenario's and key's hash, fixed before any plan was written.
- **The two arms.** Both get the same brief, the same model and effort, and web search. The plan without the skills ran in an empty folder with no settings, memory, skills or MCP servers loaded. The plan with the skills had the 19 skills installed as Claude Code skills. Its brief added one sentence telling it to read the skills and wiki pages that apply before writing. In a pilot without that sentence it read nothing, so that sentence is part of what is tested. All 100 plans with the skills opened them, a median of 9 tool calls each. One also searched the home folder for the skills and found nothing. One plan with the skills searched the web, about non-appropriation clauses in public-sector contracts; no other plan did, and none reached this repo or the wiki online. Run logs: [`runs/`](runs/).
- **The brief names what is graded.** It asks for what is wrong, what to fix first, who owns each fix, how to tell it worked, and what is uncertain. That helps both arms.
- **Blind grading.** [`judge.py`](judge.py) gives a separate run of the model the brief, a reviewer-only key and both plans as A and B. Which plan is A is fixed per company by a hash. File paths and skill names are scrubbed from both plans first. The key lists the planted problems and the healthy notes. Its owners and proof metrics come from the wiki and are marked as one acceptable answer, so any role with the authority, and any working measure, passes. There are six yes/no checks: diagnosis, priority, ownership, verification, uncertainty and business fit. The judge also records one preference per pair. The verdict for every check, pair and preference is in [`verdicts.json`](verdicts.json), and [`tally.py`](tally.py) adds them up into [`summary.json`](summary.json).
- **Time.** Both arms ran at the same time, five plans each in parallel. Time includes waiting on the model service, so read it as relative.

## Limits

- **Not held out.** These are the bench's own companies. The skills were fixed against them through rounds of tests and judging, and the planted problems come from the same wiki the skills read. That favours the skills more than unseen cases would.
- **One model judging itself.** The judge is the same model as the writers, and no practitioner has rated these plans yet.
- **Not comparable to the earlier run.** The [earlier evaluation](../HELD-OUT-LIVE-RETRIEVAL.md) used GPT-6.2 Sol on 50 new scenarios, with a different rubric wording and different keys, so its numbers are not directly comparable with these.

Scenarios and keys: [`scenarios/`](scenarios/), [`keys/`](keys/). The 200 plans and the judge's written reasons are held back for practitioner review, as in the earlier run, because they quote outside companies and sources.

To rerun, put the merged `skills/` folder at `with/.claude/skills`, create an empty folder `empty/` next to the scripts, and run `build.py`, then `run.py with`, `run.py without`, `judge.py` and `tally.py`. Each script's first lines give its arguments.
