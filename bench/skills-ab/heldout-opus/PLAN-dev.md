# Plan: improve profile fit on a development set, then check on the held-out set (written before any report)

This plan was committed before any report on the development set was written, and before any skill or wiki change
it leads to. It extends [`PLAN.md`](PLAN.md), [`PLAN-main.md`](PLAN-main.md) and [`PLAN-rewrite.md`](PLAN-rewrite.md).

## Why

In every grading so far, reports written with the skills met about as many profile expectations as reports
without them (175 to 183 against 178 to 182 of 200). The skills help on priority and ownership, but not yet on
fitting the advice to a company's own mechanics: how it bills, its currencies, channels, seasons, contract and
invoice sequence, regulation and team size. The aim is to change that, without tuning on the held-out 50.

## The development set

- **42 scenarios**, 7 per revenue stage, written by [`make_dev.py`](make_dev.py) from 42 of the 100 simulated
  companies in `bench/roster.json` (picked by a hash of the slug, not by hand). No real company is named.
- **Written blind to the held-out set.** The writer (Claude Opus 5.6, no tools) saw one roster entry and a stage,
  never the held-out scenarios or keys. Each scenario asks for a decision whose right answer turns on at least two
  of the company's own mechanics.
- **Keys:** a reviewer-only core reading per scenario, written with it, and 168 profile expectations (4 each),
  written afterwards from the scenario alone by [`profile_keys.py`](profile_keys.py), with the same prompt as the
  held-out keys.
- **Hashes (sha256):**
  - `scenario-inputs.json` `7969722364278d641af549e7ca8fbc22727788f7169c1a1dbe679304bdca8d53`
  - `scenario-keys.json` `b09add1d968628ab224b04ab2e4f096742a082583554a6246dc68624fc3d2caa`
  - `profile-keys.json` `a55d7e4f5c8e60fee52746b85fb2074422462bbaf0c8379a67abcae1436abebb`

  The set is held back like the held-out set, so later rounds can reuse it.
- **Same brief, model, effort, tools, prompt and judge** as the held-out arms.

## Steps

1. **Baseline.** The skills at main (`3189f435`; the skills have not changed since) and no skills, two writings
   each on the 42 scenarios. Main is graded against no skills, writing 1 against writing 1 and 2 against 2, twice
   each with A and B swapped.
2. **Diagnose.** Read which profile expectations the skills arm misses, and the judge's notes, to find patterns.
   This uses the development set only.
3. **Change the skills or wiki.** Every change must be grounded in what the wiki already holds: the operator
   interview (cited as `operator`), the cited public cases, and the cited research and practitioner sources. No new
   claim enters the wiki without a source page, and nothing is written to fit a specific development scenario.
4. **Measure on the development set.** The changed skills (arm `cand`), two writings, graded against main's two
   writings, writing for writing, twice each.
5. **Final check on the held-out 50,** once, if step 4 passes: `cand` and main, three writings each (main's
   27 December writing counts as its first), graded writing for writing, twice each.
6. **Shell arm.** On the held-out 50, the skills at main with a shell that may run only the wiki search script, and
   a sentence telling the writer to search the wiki first (arm `shell`), one writing, graded against main's first
   writing. This tests whether the new search helps written answers.

## Measures, decided now

- **Primary, development set (step 4):** profile expectations met by `cand` against main, mean over the two
  writings, out of 168.
- **Primary, held-out (step 5):** the same, mean over three writings, out of 200.
- **Secondary:** six-check passes, reports passing all six, reports meeting every profile expectation, and
  preference; for the shell arm, how many reports ran a search.
- **Noise.** Each step reports the range across writings and the verdicts that change between gradings.

## How it will be read

- **Step 4 passes** when `cand` beats main on profile by more than the larger of: the range of main's two writings
  against each other, and 4 expectations; and the six checks don't fall by more than 3.
- **Step 5:** a profile gain larger than both the range across the three writings and 6 expectations is read as a
  real gain. A gain inside those bounds is read as level. A drop larger than them is read as harm, and the change
  is not merged.
- **Shell arm:** read the same way against main's first writing, with the 6-point bound from the earlier rounds.

## What will not happen

- No change is made because of a held-out result before step 5 is published.
- The held-out set is run once for `cand`. If it fails, the change is not tuned on the held-out results.

## What will be published

This plan, the scripts, the skill and wiki changes, the per-check verdicts without reasons, and the totals. The
scenarios, keys, reports and judge reasons of both sets stay held back.
