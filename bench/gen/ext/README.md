# Cohort 3 extension layer

Companies 51 to 100 (`"cohort": 3` in `roster.json`) get everything the first 50 have, plus the data here. The first
50 stay byte-identical: nothing in this folder runs for them. Design rules, binding on every module:

1. **One module per area**: `contracts.py`, `cpq.py`, `revenue_ops.py`, `service_ops.py`, `downstream.py`. Each exposes
   `build(world: dict, data_dir: Path) -> dict` returning `{"jobs": [...], "checks": [...]}` and writes its inputs
   under `data_dir/<skill>/` (`data_dir` = `bench/data/<slug>/`). Inputs for a skill's ordinary single run use that
   skill's file names from `INPUTS` in `bench/run_skills.py`, need no job, and are graded as run `main`.
2. **Never import, run or copy a skill to get an expected value.** Expected values come from the module's own model and
   arithmetic (an independent oracle). Read a skill's SKILL.md/method for input formats, output file and column names,
   and documented definitions only. Where the wiki (`skills/revops-complete-audit/references/wiki/`) defines a
   metric or failure mode, the wiki definition is the truth; cite the page in the module (`wiki="failure-modes/x.md"`).
   If skill and wiki disagree, key the wiki and write the disagreement down. Never bend a key to match output.
3. **Deterministic.** Randomness only from `common.stream(seed, "<slug>/<module>/<purpose>")`; no clock. As-of is the
   world's (2026-11-30). Same command twice, same bytes. Python 3.10 standard library; Node built-ins for rendering.
4. **Plants, decoys, hard cases.** Every finding type has positives and look-alikes that must stay quiet, spread over
   companies by the world's model, motion, era, size, currency and CRM style, with real business stories, not one
   template repeated. Every `hit: false` check has a `requires` locator so that a missing file can't pass it.
   Aim for at least 8 plants over 6 companies per finding type, and one decoy per two plants.
5. **Privacy.** Invented names, `*.example` domains, nothing copied from a real contract. The audit's blocklist applies.
6. **Size.** At most about 2.5 MB of inputs per company per module, usually far less.

## Jobs (runs beyond `main`)

A job is data, not code. `run_skills.py` turns it into a run folder `<out>/<run_id>/<slug>/<skill>/<run>/`.

```json
{"skill": "doc-extract", "run": "x-FAM01-order", "phase": 4,
 "steps": [{"name": "parse", "argv": ["node", "{skills}/revops-contract-extract/scripts/parse.ts", "--in",
            "{data}/doc-extract-x/FAM01/order.pdf", "--out", "{run}"], "stdout": "parse.json", "ok": [0]}]}
```

Placeholders: `{skills}` the skills folder, `{data}` the company's data folder, `{run}` this run's folder, `{out}` the
company's output folder for this run id (to read an earlier phase's output), `{as_of}`. `stdout` saves the step's
output as a file in the run folder. `ok` lists the accepted exit codes; a step outside it makes the run fail, and
later steps don't run. Phases: 1 to 3 are the standard runs; 4, 5, 6 run after them in order. Use 4 unless a job reads
another job's output. Run names start with `x-` and match `[A-Za-z0-9_.-]+`.

## Checks

Same shape as `bench/schema/key.v1.json` without `tags` (added centrally) and with `id` lacking the slug prefix (added
centrally): `{"id","skill","run","class","finding_type","plant_id":null,"output_file","locate","expect","requires"?,
"hard"?,"note"?}`. `class` is recall, decoy, messy, numeric or robust. Read `bench/adapter.py` for what each `locate`
kind can do (csv_row, json_value, json_find, text_contains, exit_code...). Put `wiki` in `note`.
Where the skill documents a limit (contract extract reads plain wording better than unusual wording), grade what it
promises: no wrong value, and the miss surfaced in the lists it says to read. Track unpromised reading with finding
types ending in `_stretch`; those are reported apart and never gate.
