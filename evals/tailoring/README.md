# Tailoring eval

This eval checks that `--profile` tailoring picks wiki guidance and worked cases that fit the company. It covers
the skills' "For a company like this" section and the wiki answers from `wiki_query.py tailor`.

The other evals in `evals/` run every skill without a profile. They show the skills find what was planted.
They don't show that a company's profile changes the output in the right way. This eval does that part.

```
python3 tools/check_tailoring_eval.py --results evals/tailoring/RESULTS.md
python3 tools/check_tailoring_eval.py --mutants   # planted bugs must be caught
```

The skill outputs go to `out/tailoring/`, which git ignores. The full eval is not part of CI, because the skills
job already uses most of its time limit.

## Keeping the results current

The checker finds its skills in the eval commands, so a pull request that adds a skill with `--profile` to
`evals/*/answer_key.json` makes `RESULTS.md` out of date. CI catches this without running any skill:

```
python3 tools/check_tailoring_eval.py --check-coverage
```

It fails when `RESULTS.md` lacks a company and skill pair that the eval commands now give, or still shows one they
dropped, and it prints the command to rerun. Rerun the eval in that pull request and commit the new `RESULTS.md`.
The counts live only in `RESULTS.md`, which the checker writes, so nothing else needs editing by hand.

## The keys

`keys/<company>.json` holds three profiles for each of the six eval companies.

- **Profile:** the company's own profile. It was written by hand from the company table in `evals/README.md`. An
  axis that the table doesn't settle is left out, such as Quillmesh's data sensitivity or Tallowfin's pricing
  model. Leaving one out also tests that the report names the gap.
- **Contrast profile:** a profile on the other side of the company's main axes: size, motion, pricing model and
  deal complexity.
- **Null profile:** every segment is null, which the audit accepts.

The keys were committed before any skill ran with them, and they are not edited to match the output.

## What is checked

Each skill in a company's eval commands that takes `--profile` runs four times: with no profile, with the
company's profile, with the contrast profile and with the null profile. `RESULTS.md` lists the skills each company covers, plus the
wiki answers. The checker finds them from the eval commands, so a skill added there is checked too. The rules are stated in the checker. None of them calls the tailoring code's own ranking.

| Check | Rule |
|---|---|
| T1 | Without a profile, there is no section and no `profile_tailoring.json`. |
| T2 | With the null profile, every output file is identical to the run without one. |
| T3 | The section sits under the report's title and names every segment the profile gives. |
| T4 | Outside the section, `report.md` and every other output are byte for byte the same as the untailored run. Tailoring never changes a finding. |
| T5 | Every wiki line shown names one of the profile's segments, comes from the skill's wiki guidance, and is printed in the report. |
| T6 | When the guidance has any line for the profile's segments, some lines are shown. |
| T7 | Lines for failure modes the run found come first. When the wiki has a fitting line for a found failure mode, the first line is one of those. |
| T8 | Each case called closest shares an axis with the profile. No case left in the pool is at least as close on every axis and closer on one. This rule ignores the axis weights, so it holds whatever the weights are. |
| T9 | Every axis the profile leaves out is named in "What was adapted". |
| W5, W8 | The same as T5 and T8, for `wiki_query.py tailor` on all 75 failure-mode pages, with each company's profile and contrast profile. |

T3 to T9 also run on the contrast profile; their names carry a `c` suffix. A skill whose two tailored runs show
the same lines and cases is reported as NOT DISCRIMINATING, which is neither a pass nor a fail.

## Mutants

`--mutants` copies `skills/`, `tools/` and `evals/` to a temporary folder. It plants one bug in every copy of the
helper, then runs the eval on two companies and two skills, and checks that the named check fails.

| Mutant | Planted bug | Caught by |
|---|---|---|
| ignores-profile | tailoring sees no segments | T6 |
| every-segment | tailoring sees every segment | T5 |
| farthest-case | the farthest cases are called closest | T8 |
| found-last | lines for failure modes not found come first | T7 |
| drops-findings | the report body after the section is dropped | T4 |
| null-tailors | a null profile still writes a section | T2 |
| wiki-every-segment | wiki answers show lines for every size | W5 |

The first run missed found-last. Only four lines are shown, so when all four came from failure modes the run had
not found, the order check had nothing to compare. T7 now also requires a found failure mode's line to come
first whenever the wiki has one that fits. With that change all seven mutants are caught.

## Results

[`RESULTS.md`](RESULTS.md) is the latest run. Its first lines give the counts: checks passed and failed, and how
many skill runs failed to tell the two profiles apart.

There is one coverage gap. This eval reports it but doesn't count it as a failure. In most runs with the
company's own profile, no worked case is called closest; `RESULTS.md` gives the current count under "Worked cases
called closest". In most of those runs the best case in the pool shares no axis with the company at all, because
most case pages state no size, pricing model or motion for the company in the case (in December 2026, 20 of 60 stated none). A looser
matching rule would not help. The gap closes with sourced facts: profile values from the cases' own sources, or
worked cases about mid-market, small and early-stage companies.

## What this eval does not cover

- **The written advice.** The helper picks and orders the wiki's text, and the agent writes the final
  adaptation (see each skill's SKILL.md). This eval proves the pieces fit the profile. It does not prove the
  advice written from them is good.
- **Skills without eval commands.** A skill that takes `--profile` but has no command in the eval answer keys
  is not run here, nor are revops-cpq's `catalogue_check.ts` and the audit's own case ranking in `run_audit.py`.
  Their unit tests cover them.
