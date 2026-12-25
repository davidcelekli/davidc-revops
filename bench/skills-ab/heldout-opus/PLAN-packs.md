# Addendum: three public RevOps skill packs as more arms (written before any pack report)

This addendum was committed before any report with a public pack was written. It extends [`PLAN.md`](PLAN.md).

## The packs

- **Choice.** Three public skill packs for revenue operations, picked from a GitHub search before any of them was
  read:
  - all MIT-licensed;
  - the three whose stated scope is closest to RevOps planning;
  - 45, 32 and 211 skills.
- **Pinning.** Each is pinned to one commit. A private manifest lists the repositories and commits, sha256
  `259a1aa7efa7ec169b8fcb0bc3be4569e8dc7b753ea028b05e3212e6c8ed500e`.
- **Anonymous.** They are published as Pack A, Pack B and Pack C. The scores measure fit to this test, not the
  packs' quality in general.
- **Installed as published.** Every skill folder goes in unchanged. Their scripts can't run, because the writer has
  no shell tool, the same as for this repo's skills.

## Arms and grading

- **Setup.** Same model, effort, scenarios, brief, tools and isolation as the arm with this repo's skills.
- **Prompt.** The added sentence is neutral: "You have revenue-operations skills installed (.claude/skills). Before
  you write, read the skills that apply, and use them."
- **Against the baseline.** Each pack is graded blind against the same reports without skills, twice with A and B
  swapped, exactly as in `PLAN.md`.
- **Head to head.** This repo's skills are graded blind against each pack, twice with A and B swapped.

## Measures, decided now

1. **Primary:** each pack's six-check passes against the baseline, shown beside this repo's skills (298.5 of 300).
2. **Secondary:**
   - profile expectations met;
   - reports passing all six checks;
   - preference, both against the baseline and head to head;
   - how many reports opened their pack.
3. **Noise.** The same rule as `PLAN.md`: a difference smaller than the number of verdicts that change between the
   two gradings is noise.

Only the totals, the per-check verdicts and these hashes are published. The packs' text and the reports are not.
