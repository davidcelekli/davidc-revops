# Addendum: the skills at a later main as one more arm (written before any report with it)

This addendum was committed before any report in the new arm was written. It extends [`PLAN.md`](PLAN.md) and
reuses everything that plan froze.

## Why

The first run installed the skills from `main` at `0f69fe46` (25 December 2026). Pull requests #51 to #79 have
merged since:

- four small script fixes;
- new instruction text in many `SKILL.md` files, including profile tailoring and a decision-memo guide;
- a new wiki search.

The bench ratchet on all 100 worlds found no regression in script output from them. This round asks whether they
changed the written reports, for better or worse: help, no change, or noise from longer instructions.

## The new arm

- **main:** the skills from `main` at `3189f435` (after #79), installed as Claude Code skills in the same way as
  the arm with skills. Same model (`claude-opus-5-6`), effort (low), tools, prompt (the same added sentence as the
  arm with skills), brief and isolation.
- **Unchanged:** the 50 scenarios, the diagnosis key and the profile key, with the hashes in `PLAN.md`. The 50
  reports without skills and the 50 with the skills at `0f69fe46` are reused as written on 25 December. None is
  rewritten.
- **Pilot.** None. The setup is the arm with skills with a different skills folder, and the first report is
  checked for the loaded model and skills before the rest run.

## Grading

As in `PLAN.md`: Claude Opus 5.6 at medium effort, blind, A and B scrubbed of paths and skill names, every pair
graded twice with A and B swapped, the six checks plus each profile expectation plus one preference.

- **Against without:** main against the same 50 reports without skills.
- **Head to head:** main against the 50 reports with the skills at `0f69fe46`.

## Measures, decided now

1. **Primary:** in the head-to-head, six-check passes of main against the skills at `0f69fe46`, averaged over both
   gradings, out of 300 each.
2. **Secondary:**
   - head to head: profile expectations met (out of 200), reports meeting every profile expectation, reports
     passing all six checks, preference;
   - against without: the same measures, shown beside the 25 December row for the skills at `0f69fe46` (298.5 of
     300 on the six checks, 181 of 200 on profile). The two rows come from different grading calls, so they are
     shown side by side, not tested as one comparison.
3. **Noise.** A difference smaller than the number of check verdicts that change between the two gradings is read
   as noise, as in `PLAN.md`.
4. **N42** is reported in and out of the totals, as before.

## How it will be read

- main higher than `0f69fe46` beyond the noise: the later changes helped the reports.
- Level within the noise: no measurable effect on the reports, for better or worse.
- main lower beyond the noise: the later changes made the reports worse, and the checks where it lost are named.

## Limits, stated now

- **No shell.** The writer has no shell tool in any arm, so it can't run `wiki_query.py search` or any skill script.
  This round does not measure the new wiki search. It reads skill and wiki files directly, as before.
- **Reused reports.** The two earlier arms were written on 25 December and the new arm now. If the model behind
  `claude-opus-5-6` changed in between, that would show up as a difference too.

## What will not happen

No skill, wiki page, key or judge prompt is changed because of this round's results before they are published.

## What will be published

This addendum, the one-line change to `run.py` that gives the new arm the same prompt as the arm with skills, the
per-check verdicts without the judge's reasons, and the totals. The scenarios, keys, reports and judge reasons
stay held back, as before.

## Correction (27 December 2026, after the results)

The "Why" section lists profile tailoring among the changes after `0f69fe46`. It was already in `0f69fe46`
(#38 to #44). The skill text changes after it are the shared decision-memo guide (#56), wiki search notes, and
small eval and script changes. Nothing else in this plan changes.
