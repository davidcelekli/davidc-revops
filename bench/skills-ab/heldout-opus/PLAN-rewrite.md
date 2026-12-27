# Addendum: the skills at `0f69fe46` written again (written before any report with it)

This addendum was committed before any report in the new arm was written. It extends [`PLAN.md`](PLAN.md) and
[`PLAN-main.md`](PLAN-main.md).

## Why

In the round planned in `PLAN-main.md`, the skills at main `3189f435` met 177 of 200 profile expectations, and the
25 December reports with the skills at `0f69fe46` met 182. Those reports were written two days apart, with one
report per scenario. The drop could come from the skill changes, from a change in the model behind the same name,
or from ordinary variation between two writings of the same report. This round writes the `0f69fe46` arm again,
now, to tell these apart.

## The new arm

- **rewrite:** the skills from `main` at `0f69fe46`, the same folder the 25 December arm used, installed the same
  way. Same model, effort, tools, prompt, brief and isolation as the arms with skills.
- **Unchanged:** scenarios, keys, judge, and every earlier report.

## Grading

As in `PLAN.md`: blind, scrubbed, every pair graded twice with A and B swapped.

- **Primary pair:** main `3189f435` against rewrite. Both were written within the same day.
- **Variance pair:** rewrite against the 25 December `0f69fe46` reports. The skills are identical, so any gap here
  is model drift plus writing variance.

## Measures, decided now

1. **Primary:** profile expectations met, main against rewrite, averaged over both gradings, out of 200.
2. **Secondary:** six-check passes, reports passing all six, reports meeting every profile expectation and
   preference, in both pairs; N42 in and out.
3. **Variance:** the profile gap in the variance pair, and the profile verdicts that change between gradings.

## How it will be read

- **Real drop:** main is below rewrite by more than the variance pair's gap and more than the verdicts that
  change between gradings. Then the skill changes since `0f69fe46` cost profile fit.
- **No drop:** main is level with rewrite within those bounds. Then the 25 December gap was drift or variance.
- **Unclear:** anything between. It is reported as unclear.

## What will not happen

No skill, wiki page, key or judge prompt is changed because of this round's results before they are published.

## What will be published

This addendum, the one-line change to `run.py`, the verdicts without reasons, and the totals. The scenarios, keys,
reports and reasons stay held back.
