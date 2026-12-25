# Plan for the held-out rerun with Claude Opus 5.6 (written before any report)

This file was committed before any report in this round was written. It fixes what is run, what is measured,
and how the result will be read.

## What is tested

The question is whether the RevOps skills and wiki make Claude Opus 5.6 write better decision reports on cases it
has not seen. The [December 15 held-out evaluation](../../HELD-OUT-LIVE-RETRIEVAL.md) asked the same question of
GPT-6.2 Sol.

- **Scenarios.** The same 50 synthetic scenarios as December 15, unchanged: `scenario-inputs.json`, sha256
  `bb6cb62b05c92ed7d880dc2da88692ec88248192a0c28a74b5ed3045419f548a`. They span the six revenue stages. They
  stay held back for practitioner review, as before.
- **Diagnosis key.** The same reviewer-only key: `scenario-keys.json`, sha256
  `847bf920732db934122d1f7d6c0788db28d01fbf05cccf296935d919637ebb02`.
- **New: profile-fit key.**
  - Each scenario has 2 to 4 expectations, 200 in all.
  - Each one is something a good report must do because of this company's particular characteristics: its size,
    what it sells, who buys, how it sells and bills, its channels and its regulation.
  - Claude Opus 5.6 wrote them from the scenario text alone, before any report existed.
  - sha256 of the frozen key: `bc20e14074710b3b8b10f06ab93d5d997c4d668532a2a2399a3ce91074502a81`.
- **Skills.** Taken from `main` at `0f69fe46`.

## Arms

- **Without:** Claude Opus 5.6 (`claude-opus-5-6`) at low effort, with web search only. It runs with no skills,
  no settings and no MCP servers.
- **With the skills:** the same model and effort, with the skills installed as Claude Code skills. The prompt adds
  one sentence telling it to read the skills and wiki pages that apply.
- **Public packs (if the owner approves):** the same setup, with another public RevOps skill pack installed in
  place of these skills.
- **Shared by all arms:** the same scenario text and brief as December 15.

## Grading

- **Judge.** Claude Opus 5.6 at medium effort grades each candidate report against the same scenario's report
  without skills.
- **Blinding.** The judge sees the reports as A and B. File paths and skill names are scrubbed from both.
- **Two passes.** Every pair is graded twice, once with A and B swapped.
- **Checks.**
  - The six December 15 checks: diagnosis, priority, ownership, verification, uncertainty and business fit.
  - Each profile expectation, separately.
  - One preference per pair.

## Measures, decided now

1. **Primary:** passes on the six checks, with the skills against without, averaged over the two passes. This is
   out of 300 per arm.
2. **Secondary, scored separately:**
   - profile expectations met, out of 200;
   - reports meeting every profile expectation;
   - reports passing all six checks;
   - preference.
3. **Noise.** For each arm, the number of check verdicts that change between the two passes is reported. A
   difference between arms smaller than that change is read as noise.
4. **N42.** This is the one scenario that overlaps a wiki case page added after December 15 (BlackLine's security
   reviews). It is included in the totals, and the totals are also reported without it.
5. **Cross-run comparison.** December 15 used a different model and judge. Its numbers are shown side by side but
   are not compared as one test.

## Pilot

- Eight scenarios run first, to check:
  - which model was loaded;
  - that the arm without skills loads no skills;
  - cost;
  - that the judge returns every field.
- The pilot's reports are kept and count in the full run. Only the judge's output format may change after the
  pilot; the checks and keys may not.

## What will not happen

No skill, wiki page or key is changed because of this round's results before they are published. This is a
measurement round, and changing anything would use up the set.

## What will be published

- this plan;
- the scripts;
- the per-check verdicts without the judge's written reasons;
- the totals;
- every hash.

The scenarios, keys, reports and judge reasons stay held back for practitioner review.
