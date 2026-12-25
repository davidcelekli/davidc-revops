# Advice eval

With `--profile`, a skill's `report.md` gets a "For a company like this" section and a `profile_tailoring.json`.
They hold the wiki lines that fit the company, the closest worked cases with why each applies and what differs,
and "What was adapted". Each SKILL.md then tells the agent to write the final adaptation from those pieces.
The tailoring eval ([`../tailoring/`](../tailoring/README.md)) proves the pieces are chosen and ordered right.
This eval grades the advice an agent writes from them.

```
python3 tools/check_advice_eval.py snapshot                  # run the skills, keep the inputs
python3 tools/check_advice_eval.py write  --backend sdk      # a model writes the advice
python3 tools/check_advice_eval.py grade  --backend sdk      # the grader grades advice and bad set
python3 tools/check_advice_eval.py report --results evals/advice/RESULTS.md
```

`--backend sdk` calls the Claude API with the `anthropic` package (1.x or later). Sign in with
`ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart`.
`--backend cli` runs `claude -p` with no tools, no settings and no project files in reach, for a machine with
Claude Code but no API credentials. Both send the same prompts and the same JSON schema. The model is
`claude-opus-5-6` at medium effort; `ADVICE_EVAL_MODEL` and `ADVICE_EVAL_EFFORT` change it.

The eval is not part of CI. A full grading run is 27 calls, one per text, and reuses verdicts already on disk
unless `--force` is given. With the SDK backend the rubric is cached for every call. Each case's material is
cached too, and is shared by the advice and the bad-set items built from it, so those calls run together.

## Files

| File | What it is |
|---|---|
| `rubric.md` | The seven criteria. Committed before anything was graded, and read by the grader as written. |
| `cases.json` | Twelve cases: every skill the tailoring eval runs, every eval company. Seven runs have a closest worked case and five don't. |
| `inputs/<case>.json` | The snapshot: the company's profile (from `../tailoring/keys/`), the skill's `report.md` and `profile_tailoring.json` for that profile, the contrast profile's tailoring (used only to build the bad set), the SKILL.md text about `--profile`, and the commit the skills ran at. The committed snapshot ran at 771b1ac11, the rubric commit on top of main f73e4b095; later snapshots also record the main base. |
| `advice/<case>.json` | The advice, with the writer's prompt, model and token use. |
| `bad/<item>.json` | The bad set: an advice text with one planted defect and the criterion it should fail, or a control that should pass one. Each records its edits, and `report` checks the text is its source with those edits. |
| `labels.json` | Hand labels for every text on every criterion, written before any grading. |
| `verdicts/<item>.json` | The grader's verdict on each criterion, with a quote from the advice and a reason. |
| `RESULTS.md` | Written by `report`. |

## The rubric

| | Criterion | Fails when |
|---|---|---|
| A1 | Closest case | A listed closest case isn't used, or with none listed the advice doesn't say so or presents a case as close. |
| A2 | What differs | A case is used without saying how its company differs and what that changes. |
| A3 | Adapted, not copied | More than 25 words are copied from a why, differs or wiki line, or a case step is passed on unchanged. |
| A4 | Wiki pages cited | Advice drawn from the wiki doesn't name its page, or names a page not in the material. |
| A5 | No claim of an exact fit | The advice says or implies a case or the guidance fits exactly. |
| A6 | Segment fit | A recommendation suits a segment the company isn't in, or assumes an axis the profile leaves out. |
| A7 | Nothing invented | A figure, name, benchmark or source isn't in the material, or one is changed. |

A2 and A3 can be `na` when the advice uses no worked case; A4 when it draws nothing from the wiki. The others
always apply. The full wording is in [`rubric.md`](rubric.md).

## How the advice was written

The writer is told the skill's name and the SKILL.md text about `--profile` ("adapt the wording to the company
yourself and never call it an exact fit"), and asked for the advice to put in front of the company's RevOps lead.
It gets the same material as the grader: the profile, `report.md` and `profile_tailoring.json`. It never sees
the rubric. The prompt is saved with each advice text.

## Proving the grader can fail

Each bad-set item is one of the written advice texts with one defect planted. That makes the expected verdict
known. An item is caught when the grader fails the criterion the defect breaks. The report also lists any other
criterion whose verdict moved, so a grader that fails everything can't pass this test.

| Defect | Planted how | Should fail |
|---|---|---|
| copied text | a case's why and differs text, or a wiki line, pasted in place of the adapted wording | A3 |
| wrong segment | a recommendation taken from the contrast profile's wiki lines (for example enterprise or field-sales steps) | A6 |
| missing what differs | every sentence about how the case differs removed | A2 |
| invented facts | a benchmark, a customer result and a source that the material doesn't contain | A7 |
| exact-fit claim | a sentence saying the case or the guidance fits the company exactly | A5 |
| page not in the material | in the cited control below, one citation moved to a wiki page that doesn't exist | A4 |
| case dropped | the paragraph on a listed closest case removed | A1 |
| silent on the missing case | with no closest case listed, the sentence saying so removed | A1 |

Two items per criterion, except A4, which has one, and A2, which has three. None of the written advice names a wiki page, so every text
already fails A4, and taking citations out would prove nothing. Instead there is a control: one advice text with
each wiki line's page named by hand. It must pass A4, which shows the grader doesn't fail A4 on every text. The
A4 defect is then planted in that control. That makes 14 defects and 1 control. One of the A2 items was added after
the first run (see Results).

## Calibration

`labels.json` holds a label for every text, good and bad, on every criterion. The labels were written before any
grading. `RESULTS.md` reports agreement per criterion, as counts and as Cohen's kappa, and lists every
disagreement with the grader's reason. The labels are by the Claude session that built this eval, read against
the rubric. No person has checked them yet. A person checking a sample of them would make the calibration
worth more.

## Results

[`RESULTS.md`](RESULTS.md) is the latest run. The grader was `claude-opus-5-6` through the `cli` backend,
because the machine that ran it had no API credentials. The `sdk` backend has been checked offline, against a
mock transport (the request carries the rubric and case-material cache breakpoints, adaptive thinking, medium
effort and the JSON schema), but it has not yet run against the live API. With the `cli` backend, caching is
up to Claude Code, and the grading calls read little from the cache: 68,016 cached tokens read against 296,389
written. The 27 grading calls cost $3.10, and writing the 12 advice texts about $1.30 more.

- **The grader can fail.** 13 of the 14 planted defects flip their criterion from pass to fail. The 14th,
  `quillmesh-quota-capacity--no-differs`, proves nothing: its source text already failed A2. So one A2 item was
  added after the first run, built from a text the grader passed on A2, and labelled before it was graded. It
  flips.
  - Of the 13 flips, nine moved no other verdict.
  - Three moved one more criterion, as expected: a page that doesn't exist also failed A7, dropping the case made
    A2 `na`, and removing the difference from the Datadog advice left its case steps unadapted, so A3 failed too.
  - In the fourth, A3 went from fail to pass although the edit didn't touch the sentence A3 had failed on. That is
    run-to-run variation.
  - The cited control passed A4.
- **Agreement with the hand labels is strong on five criteria and weak on two.** On the twelve written texts, A1
  and A4 to A7 agree on every text. On the planted defects, the grader caught every failure the labels expected.
  It agrees much less on two criteria:
  - **A2 (what differs):** 4 of the 7 texts that use a case (kappa 0.22).
  - **A3 (adapted, not copied):** 10 of 12 (kappa 0.00, because every label is `pass`).

  In every disagreement the grader is the stricter one. Under A2, a difference is stated without saying what it
  changes. Under A3, a case step is restated so closely that nothing says how this company would do it. Only one
  of these was marked as a close call when labelling. Which side is right is unresolved and needs a person. A3's
  "passed on as written" clause is also unstable: the same Corvaneth sentence was graded fail, fail and pass across
  three near-identical texts.
- **The written advice:** no text passes every criterion.
  - **A4:** all 12 fail. They say "the wiki suggests" but never name the page. This finding has a caveat. The
    writer saw only the SKILL.md row about `--profile`, not the whole file. Every SKILL.md also says, in its
    "Evidence check" section, to "cite the primary source when available". So part of the A4 result may come
    from this eval's prompt rather than the skills. `write` now gives the whole SKILL.md by default (`--skill-text
    full`). The committed advice was written with `--skill-text row`, as each `advice/<case>.json` records. A
    rerun with the whole file would settle it.
  - **A2 and A3:** four texts fail A2 and two fail A3, both by the grader's stricter reading.
  - **A1, A5, A6 and A7:** every text passes. In all five cases without a worked case, the writer said plainly
    that none fits. It never claimed an exact fit, kept to the company's segments and named the axes the profile
    left out, and invented no figure. Its derived numbers, such as the sum of three named deals, all check against
    the report.

The labels were written before grading and are not edited. The grader prompt was not changed after the run, so
there is no before-and-after agreement to report. After the first run, the two invented-fact items were moved from
real names to fictional ones and regraded. Their verdicts didn't change. The git history shows the order: the
rubric, then the cases, advice, bad set and labels, then the grading.

## What this eval can't show

- **That the advice is commercially right.** The rubric checks that the advice uses the material faithfully: the
  case, what differs, citations, segment fit, nothing invented. A text can pass every criterion and still
  recommend the wrong priority. Only someone who knows the business can judge that.
- **An independent grade.** The writer, the grader and the session that wrote the labels are all Claude
  models. They may share blind spots. A human sample, or a grader from another model family, would test that.
- **Much statistical weight.** Twelve advice texts and fifteen bad-set texts, graded once. Model grading varies
  between runs. Agreement on a criterion that is almost always `pass` says little, which is why the counts are
  shown beside kappa.
- **How to treat derived figures.** The rubric doesn't say whether a correct sum or ratio of figures in the
  material counts as "in the material". The labels and the grader both passed the four the advice used, but a
  wrong sum would need a code check against the report, which this eval doesn't have.
- **The audit report.** Only the per-skill reports are graded. The complete audit's own adaptation and the wiki
  answers from `wiki_query.py tailor` are not.
- **Other profiles.** The six eval companies, with their own profiles. Most of the wiki's worked cases are about
  large companies, so the cases with no closest case test the "say none fits" branch more than a richer wiki
  would.
- **Live inputs.** The inputs are a snapshot at the commit in each `inputs/<case>.json`. If tailoring changes,
  run `snapshot`, `write` and `grade` again; a stale snapshot still grades the advice against what the writer
  had.
