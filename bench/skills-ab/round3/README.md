# Round 3: the same 100 set-2 scenarios after the December wiki and metric changes

On 19 December 2026 the skills were taken from `main` at `55c0acc1`. That commit merges two PRs:
- PR #25 added three wiki topics (lost-deal revival, mid-year re-forecasting, pay-plan change law) and their audit questions.
- PR #26 made 20 metrics compute what the wiki defines.

Neither PR changed the complete-audit skill's plan-writing rules from round 2. Claude Sonnet 5.5 (low effort) wrote a new plan with the skills for each of round 2's 100 set-2 scenarios. Each plan was graded blind against the same plan without the skills as in round 2, with the same keys, rubric and judge. The plans without the skills were not rewritten: they never read the skills, so nothing in these PRs could change them.

| Set 2, 100 scenarios | Round 2, with | Round 3, with | Round 3, without |
|:--|--:|--:|--:|
| Rubric checks passed | 566 of 600 | 579 of 600 | 272 of 600 |
| Plans passing all six checks | 79 of 100 | 85 of 100 | 0 of 100 |
| Judge preferred | 98 of 100 | 100 of 100 | 0 of 100 |
| Median time per plan | 37.3 s | 37.5 s | 19.1 s |
| Model cost, all 100 plans | $21.95 | $21.48 | $2.50 |

| Check | Round 2, with | Round 3, with | Round 3, swapped grading: with | Round 3, without | Round 3, swapped grading: without |
|:--|--:|--:|--:|--:|--:|
| Diagnosis | 92 | 91 | 92 | 7 | 5 |
| Priority | 97 | 97 | 96 | 73 | 73 |
| Ownership | 88 | 93 | 97 | 13 | 18 |
| Verification | 97 | 100 | 99 | 8 | 5 |
| Uncertainty | 93 | 98 | 98 | 87 | 93 |
| Business fit | 99 | 100 | 99 | 84 | 90 |
| **Total** | **566** | **579** | **581** | **272** | **284** |
| Passing all six | 79 | 85 | 86 | 0 | 0 |

| Revenue stage | Round 2, with | Round 3, with | Round 3, without |
|:--|--:|--:|--:|
| Marketing and demand | 96/102 | 100/102 | 43/102 |
| Sales and deal execution | 99/102 | 101/102 | 44/102 |
| Contract to cash | 95/96 | 94/96 | 46/96 |
| Delivery and customer success | 83/102 | 96/102 | 46/102 |
| Renewal and expansion | 94/96 | 91/96 | 49/96 |
| RevOps operating system | 99/102 | 97/102 | 44/102 |

## How to read the change

- **Judge noise is about 10 checks.** The plans without the skills are byte-for-byte the same as in round 2. They scored 282 then and 272 now. That 10-check swing is the same judge grading the same text twice, so a gain of 13 checks for the plans with the skills is only just above it.
- **Plan by plan, the gain is mixed.** Against round 2, the new plans with the skills gained 25 checks and lost 12. Most losses were diagnosis (5) and ownership (5). 8 plans that had passed all six in round 2 missed one this time.
- **Delivery and customer success improved most**, from 83 to 96 of 102. Round 2 had named it the weakest stage.
- **Renewal and expansion fell** from 94 to 91 of 96.
- **What still fails:**
  - **Diagnosis (9 plans):** the plan calls a practice from the healthy notes broken, or adds a problem the notes do not show.
  - **Ownership (7 plans):** a decision is left with "leadership" or a group, or a fix is shared between two roles.
  - **Priority (3 plans)** and **uncertainty (2 plans)**: a few. Both uncertainty failures cite an outside figure.

## How far to trust the judge

The 200 plans were graded twice, the second time with A and B swapped. [Gradia](https://www.gradiahq.com)'s calibration statistics (`gradia.judges.calibration`, called by path from [`../round2/calibrate.py`](../round2/calibrate.py)) compare the two gradings ([`judge_calibration.json`](judge_calibration.json)):

| Check | Agreement | Cohen's kappa | Meets Gradia's targets |
|:--|--:|--:|:--|
| Diagnosis | 93.5% | 0.87 | yes |
| Priority | 93.5% | 0.75 | yes |
| Ownership | 85.5% | 0.71 | yes |
| Verification | 94.0% | 0.88 | yes |
| Uncertainty | 93.0% | 0.38 | no, kappa below 0.60 |
| Business fit | 92.5% | 0.41 | no, kappa below 0.60 |
| All 1,200 checks | 92.0% | 0.80 | yes |

The preference was the same in 99 of 100 pairs. As in round 2, uncertainty and business fit are the least repeatable checks, so read small differences there as noise. No human has labelled these plans.

## Limits

These are the same as round 2:
- The scenarios reuse the note library and failure modes of set 1.
- The skills read the same wiki the keys come from.
- The writer and the judge are the same model.

This round also re-grades the same scenarios that round 2 used, so it shows what changed with the skills, not how they do on new cases. No plan searched the web.

## Files

- **Verdicts:** [`verdicts.json`](verdicts.json) and [`verdicts_swapped.json`](verdicts_swapped.json) (booleans only).
- **Run logs:** [`runs/with/`](runs/with/) for the new plans. The plans without the skills are round 2's, in [`../round2/runs/without/`](../round2/runs/without/).
- **Totals:** [`summary.json`](summary.json).
- **Scenarios and keys:** [`../round2/scenarios/`](../round2/scenarios/) and [`../round2/keys/`](../round2/keys/).
- **Plans and reasons:** held back for practitioner review, as in earlier rounds.

**To rerun:**
1. Copy `skills/` from `55c0acc1` to `with/.claude/skills`.
2. Copy round 2's scenarios, keys, `judge.py`, `calibrate.py` and its held-back plans without the skills.
3. Run `../run.py with`.
4. Run `judge.py` twice, the second time with `OUTDIR=verdicts_swapped INVERT=1`.
5. Run `calibrate.py` with `GRADIA_HOME` pointing at a Gradia checkout (Python 3.11 or later).
