# Plan for the slimmed skills (written before any report in this round)

This file was committed before any report in this round was written.

## What is tested

Whether slimming every `SKILL.md` (and merging any skills that really overlap) keeps the written reports as good as
the skills at `main`, and how much it lowers context and cost. Reference material moves to `references/` files that
the slimmed body names; no rule is dropped.

## Arms

- **candbase:** the skills at `main` at `23ee42f7`, installed as Claude Code skills.
- **candslim:** the skills on the slimming branch, installed the same way.
- Both arms use the same model (`claude-opus-5-6`), effort (low), prompt, tools and isolation as the 27 December
  `main` arm, and are written on the same day at the same parallelism. Both are new writings; no earlier report is
  reused.
- The reports without skills are the 25 December `without` reports, reused unchanged.

## Grading

[`judge.py`](judge.py), twice per pair (A and B swapped the second time):
1. **Primary:** candslim graded against candbase.
2. candslim and candbase each graded against the reports without skills.

## Measures, decided now

1. **Primary, quality:** passes on the six checks (of 300) and profile expectations met (of 200), candslim against
   candbase, averaged over both gradings.
2. **Cost and context:** model cost for 50 reports per arm; input tokens per report; words in each `SKILL.md`.
3. **Reading.** The same skills written twice have differed by about 6 on both measures, and grading calls alone
   by up to about 6 on the six checks. The slimmed skills count as **no worse** if they are no more than 6 below
   candbase on the six checks and on profile. A drop larger than 6 on either counts as worse, and the change is not
   merged as it stands.

## What will not happen

No skill, wiki page, key or judge prompt is changed because of this round's results before they are published.
