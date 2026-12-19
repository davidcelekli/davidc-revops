# Round 4: new plan-writing rules on 98 fresh scenarios

Round 3's failures pointed to two causes.

1. **Plans skipped the rules.** 5 of 100 plans opened a specialist skill instead of complete-audit, so they never read its rules for writing a plan from interview notes. Those 5 plans held 12 of round 3's 40 failed checks across both gradings.
2. **Plans looked things up before sorting the notes.** They searched the question bank by the topic of every note, working ones included. A wiki entry that matched a working note's topic then became a problem the notes did not show.

**The rule changes** (commit `4da0a857`):
- **Routing.** Every other skill now sends "interview notes, or a 90-day plan for leadership" to complete-audit. The complete-audit description says it covers that case.
- **Sort first.** Plans sort every note into problem or working before reading anything. They search the question bank only for problem notes. A practice set up on purpose stays working, even when other companies do it differently.
- **One deciding role.** Every decision or approval names the one role that makes it, never "leadership". Groups such as "CSMs" are never owners. A fix to another team's process belongs to that team's head.
- **No wiki figures.** Wiki figures, simulations and generalisations ("practitioners typically", "usually") stay out of the plan.

## The test

**Set 3 is new.** For each company it uses a revenue stage that neither set 1 nor set 2 used, built only from notes neither set used ([`build_v3.py`](build_v3.py)).
- Two companies had no unused stage with a problem note, so n is 98.
- It has 237 problem notes and 247 working notes, against set 2's 243 and 265.
- It was frozen before any rule was edited ([`frozen.json`](frozen.json), sha256 `78edc046…`).

**Three arms.** Claude Sonnet 5.5 (low effort) wrote three plans per scenario:
- without the skills
- with main's rules (`55c0acc1`)
- with the new rules

Each with-skills plan was graded blind against the same plan without the skills, then graded again with A and B swapped.

| Set 3, 98 scenarios | New rules | Main's rules | Without the skills |
|:--|--:|--:|--:|
| Rubric checks passed, average of both gradings | **575 of 588** | 561.5 of 588 | 258 to 274 of 588 |
| Plans passing all six, average of both gradings | **86** | 75 | 0 |
| Judge preferred, in the first grading | 98 | 97 | 0 to 1 |
| Plans that skipped complete-audit | **0** | 7 | |
| Median time per plan | 33.2 s | 38.8 s | 19.8 s |
| Model cost, all 98 plans | $16.58 | $20.78 | $2.47 |

| Check (average of both gradings) | New rules | Main's rules | Change |
|:--|--:|--:|--:|
| Diagnosis | 91.5 | 88.0 | +3.5 |
| Priority | 98.0 | 95.5 | +2.5 |
| Ownership | 93.0 | 87.5 | +5.5 |
| Verification | 97.5 | 97.5 | 0 |
| Uncertainty | 97.0 | 96.0 | +1.0 |
| Business fit | 98.0 | 97.0 | +1.0 |

| Revenue stage (first grading) | New rules | Main's rules | Without |
|:--|--:|--:|--:|
| Marketing and demand | 101/102 | 97/102 | 48/102 |
| Sales and deal execution | 98/102 | 98/102 | 48/102 |
| Contract to cash | 92/96 | 89/96 | 47/96 |
| Delivery and customer success | 102/102 | 96/102 | 45/102 |
| Renewal and expansion | 82/84 | 81/84 | 35/84 |
| RevOps operating system | 102/102 | 98/102 | 51/102 |

Plan by plan in the first grading, the new rules gained 25 checks and lost 7. A split that lopsided happens by chance about 2 times in 1,000 (sign test).

## The bar written before the run, and why it was missed

[`SHIP_RULE.md`](SHIP_RULE.md) was written before any set-3 plan existed. It required the new rules to beat main's by more than a noise floor. The floor was the spread of the unchanged plans without the skills across all four gradings, and at least 10 checks.

That spread was 16 checks (274, 273, 263 and 258), and the gain was 13.5. **So the bar was missed.** The other conditions were met: more plans passed all six, no check dropped, and all skill tests pass.

The spread mostly measures something other than noise. The judge grades pairs, and the same plans without the skills scored about 12 checks lower when they sat next to the stronger new plans, mostly on ownership. Grading the same pairs again with the order swapped moved totals by only 1 to 5 checks.

The rules were merged on that reading, at the owner's call, with the miss stated here.

## How far to trust the judge

[Gradia](https://www.gradiahq.com)'s calibration statistics compare the two gradings of each arm. They are called by path from [`../round2/calibrate.py`](../round2/calibrate.py) and saved as [`judge_calibration_new_rules.json`](judge_calibration_new_rules.json) and [`judge_calibration_old_rules.json`](judge_calibration_old_rules.json).

| Check | New rules: agreement, kappa | Main's rules: agreement, kappa |
|:--|--:|--:|
| Diagnosis | 90.8%, 0.82 | 94.4%, 0.89 |
| Priority | 89.8%, 0.61 | 94.4%, 0.77 |
| Ownership | 90.3%, 0.81 | 81.1%, 0.62 (below target) |
| Verification | 93.4%, 0.87 | 96.4%, 0.93 |
| Uncertainty | 89.8%, 0.18 (below target) | 92.3%, 0.36 (below target) |
| Business fit | 91.3%, 0.40 (below target) | 88.3%, 0.35 (below target) |
| All checks | 90.9%, 0.78 | 91.2%, 0.79 |

The preferred plan was the same in both gradings for all 98 pairs, in both arms. Uncertainty and business fit stay the least repeatable checks, so read small differences there as noise.

## Limits

- The notes come from the same library as sets 1 and 2, though no note is reused.
- The skills read the same wiki the keys come from.
- The writer and the judge are the same model.
- No human has labelled these plans.
- No plan searched the web.

## Files

- **Set 3:** [`scenarios/`](scenarios/) and [`keys/`](keys/).
- **Verdicts (booleans only):**
  - New rules: [`verdicts_new_rules.json`](verdicts_new_rules.json) and [`verdicts_new_rules_swapped.json`](verdicts_new_rules_swapped.json).
  - Main's rules: [`verdicts_old_rules.json`](verdicts_old_rules.json) and [`verdicts_old_rules_swapped.json`](verdicts_old_rules_swapped.json).
- **Run logs:** [`runs/`](runs/).
- **Totals:** [`summary.json`](summary.json).
- **Plans and the judge's reasons:** held back for practitioner review, as in earlier rounds.
