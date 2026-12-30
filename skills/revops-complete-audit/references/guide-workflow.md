# Guide: workflow and sibling skills

The original scope intro, how the audit runs the sibling skills, the full workflow steps and the full reference list, moved verbatim from SKILL.md. Paths in backticks are relative to the skill folder (`skills/revops-complete-audit/`), as in SKILL.md; markdown links are relative to this file.

## Scope of the audit

Answer four questions about a whole revenue engine: how mature is each part of the funnel, what is
broken, what to fix first, and how the company will know the fix worked. The audit covers the six
stages of the wiki: marketing and demand, sales and deal execution, contract to cash, delivery and
customer success, renewal and expansion, and the RevOps operating system and team design.

The scripted audit draws its questions, failure modes, fixes, metrics, owners, templates and cases
from the sourced RevOps wiki (`references/wiki/`) and cites those pages. The interactive agent can
supplement a recommendation with public research when the evidence check warrants it. The audit reads
files and interview answers and leaves CRM and other operational systems read-only.

## How this skill uses the others

`references/skill-registry.json` holds, for each of the 18 sibling skills: the questions it answers,
the input files it needs (required and optional, by the names its own SKILL.md uses), the command
to run it relative to a skills root, its output files, and a crosswalk from each finding type it
writes to wiki failure modes, metrics and the audit question IDs the finding answers. Wiki failure
modes no skill can show from data are listed there as `interview_only`, with the reason.

**End-to-end audit: run what the data supports, interview the rest.**

1. Put the company's exports in one data folder. When two skills want a file of the same name with
   different columns (`deals.csv`, `accounts.csv`, `contracts.csv`, `usage.csv`), put each in
   `<data>/<skill-name>/`; that folder is read first. Config files are read only from there.
2. Plan: `run_audit.py --profile profile.json --plan --skills-root <skills> --data <data> --out audit/`.
   `plan.md` gains "Skills to run": each skill, whether it runs, the files found, and why not
   (skill not installed, required file missing, runtime missing, or a skill that needs a person
   first, such as the board-deck check or call notes). Ask the user for the missing files that
   unlock the most questions.
3. Run: `run_audit.py --profile profile.json --run-skills --skills-root <skills> --data <data>
   --out audit/ --as-of YYYY-MM-DD [--answers answers.json]`. Each skill writes only into
   `audit/skill-runs/<skill>/` (read-only on the data, list arguments, no shell, a timeout per
   skill, `--skill-timeout`). Add `--plan` to the same command to get the interview plan with the
   questions the data settled moved to "Answered from data".
   Skills you ran yourself: `--evidence <folder>` reads `<folder>/<skill-name>/` instead.
4. A question is answered from data when a mapped check found something (its failure modes are
   marked heard, with the skill, output file and row), or when every failure mode it listens for
   was checked and the output shows the check ran. "No rows" alone is not "healthy": it stays in
   the interview. Your answers in `answers.json` win over the data; the report warns when the data
   shows a failure your answer didn't mark. Maturity is never scored from data.
5. The report cites the wiki page for every finding and adds "In your data" lines (analysis, file,
   rows, check) plus a table of what each analysis found and answered. One that wasn't supplied is
   listed there and its questions fall back to the interview. `report.md` calls the skills by plain
   names ("ICP scoring"); `report.json` and `plan.md` keep the skill names.

**Single questions: route to the decision.** Read the matching wiki summary, select the sibling
skill whose registry questions match, and run it on the evidence available. Use the result and
relevant wiki pages in the recommendation. Apply the public research trigger below when a gap
could change the decision.

## Workflow

1. **Profile the company.** Ask for the seven axes in one message; record unknown axes as unknown,
   not guessed. Ask too when the fiscal year starts and which unit revenue is counted in: the plan uses
   both, and says so when the profile gives neither. Write `profile.json`.
2. **Load the wiki top down** (layer rules in `references/wiki/CONTEXT.md`): `overview.md` (layer
   0), then the `stages/*.md` pages in scope (layer 1), then the `## Summary` of an area or topic
   only when you need it (layer 2). Open the rest of a page, failure modes, metrics and sources
   (layer 3) only to answer a specific question. Stop loading as soon as the question is answered.
3. **Plan the questions:**
   ```bash
   python3 scripts/run_audit.py --profile profile.json --plan --out audit/ [--stages 1,2,6]
   ```
   `audit/plan.md` lists the questions for this profile by stage and page, each with its Listen for
   failure modes and Follow-up, plus the skipped questions and why. Notes mark conditional skips
   ("skip if SDR-Q07 found no SDR team") and questions kept because an axis is unknown. A full plan
   is long (about 285 of the 305 questions on a typical profile); agree the stages in scope with the user and
   batch the interview by stage.
4. **Interview or read evidence.** Prefer evidence to opinion: a CRM export answers "how many open
   deals have a past close date" better than a recollection. Use the sibling skills for the data
   checks (see the routing table). Mark a failure mode as heard only when the answer or the evidence
   shows it; when unsure, write the doubt in `evidence` and leave it out of `heard`. Re-run `--plan`
   with `--answers` to drop questions whose skip conditions are now met.
5. **Score.** For each area in scope, read its `## Maturity rubric` and pick the highest level whose
   observable statement is true for the company; record the evidence. Never infer a level from the
   number of findings.
6. **Report:**
   ```bash
   python3 scripts/run_audit.py --profile profile.json --answers answers.json --out audit/ --as-of YYYY-MM-DD
   ```
   Read `audit/report.md` critically before you hand it over (below), then write the summary.

Before step 3 on a wiki that has changed, run `python3 scripts/build_audit_kit.py --check`; if it
says out of date, run `python3 scripts/build_audit_kit.py` to regenerate the kit.

## References

- `references/wiki/`: the knowledge wiki: `overview.md`, `stages/`, `areas/`,
  `connective/`, `failure-modes/`, `metrics/`, `roles/`, `templates/`, `cases/`, `segments/`,
  `sources/`. Rules in `SCHEMA.md`, routing in `CONTEXT.md`.
- `references/audit-kit.json`: generated question bank, failure modes and rubrics. Don't edit.
- `references/question-bank.md`: the same, readable.
- `references/sources.md`: where the wiki's method comes from.
- `scripts/build_audit_kit.py`: regenerates the kit; `--check` fails when it is stale.
- `references/skill-registry.json`: the 18 sibling skills, their inputs, commands, outputs and
  the crosswalk from their findings to wiki failure modes, metrics and question IDs; plus the
  failure modes only an interview can settle.
- `scripts/run_audit.py`: `--plan` and the report; `--evidence`, `--run-skills`, `--skills-root`
  (or `$REVOPS_SKILLS_ROOT`) and `--data` for the sibling skills.
- `scripts/audit_rules.py`: per failure mode, the first proof, the questions about the same practice, the
  rubric sentences it can clash with, and the fix in words for services and goods firms [pack default].
- `scripts/skill_evidence.py`: plans, runs and reads the sibling skills.
- `scripts/wiki_graph.py`: wiki lint and build.
- Tests: `python3 -m pytest -q scripts` or `python3 -m unittest discover -s scripts`. Set
  `REVOPS_SKILLS_ROOT` to the skills folder to also check that every registry skill and check ID
  exists and to run the end-to-end test on real skills.
