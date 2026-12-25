# Held-out rerun with Claude Opus 5.6

On 25 December 2026, Claude Opus 5.6 at low effort wrote two decision reports for each of the 50 held-out scenarios
from the [December 15 evaluation](../../HELD-OUT-LIVE-RETRIEVAL.md): one with the RevOps skills and wiki installed,
one without. A separate Opus 5.6 run graded each pair blind, twice, with A and B swapped the second time. The plan,
scripts and key hashes were committed in [`PLAN.md`](PLAN.md) before any report was written.

## Results

| 50 held-out scenarios, average of both gradings | With the skills | Without |
|:--|--:|--:|
| Passes on the six checks (primary measure) | **298.5 of 300** | 288 of 300 |
| Reports passing all six checks | **48.5** | 38 |
| Profile expectations met | 181 of 200 | 179.5 of 200 |
| Reports meeting every profile expectation | 32.5 | 34 |
| Judge preferred, first / second grading | **40 / 45** | 10 / 5 |
| Median time per report | 35.4 s | 13.0 s |
| Model cost, all 50 reports | $25.70 | $3.92 |

| Check, average of both gradings | With the skills | Without | Change |
|:--|--:|--:|--:|
| Diagnosis | 50 | 50 | 0 |
| Priority | 49 | 45.5 | +3.5 |
| Ownership | 49.5 | 42.5 | +7 |
| Verification | 50 | 50 | 0 |
| Uncertainty | 50 | 50 | 0 |
| Business fit | 50 | 50 | 0 |

| Revenue stage, six checks, first grading | With the skills | Without |
|:--|--:|--:|
| Marketing and demand | 47/48 | 46/48 |
| Sales and deal execution | 48/48 | 46/48 |
| Contract to cash | 54/54 | 51/54 |
| Delivery and customer success | 53/54 | 51/54 |
| Renewal and expansion | 48/48 | 48/48 |
| RevOps operating system | 48/48 | 45/48 |

### How to read it

- **The gain is clear of the noise.** Between the two gradings, 1 check verdict changed for the reports with the
  skills and 4 for the reports without. The gain is 10.5 checks, so by the plan's rule it is not noise.
- **The whole gain is ownership and priority.**
  - Without the skills, Opus 5.6 more often left a decision with a group, or a handoff with no owner.
  - It also more often put a side task before what blocks the decision.
  - On diagnosis, verification, uncertainty and business fit, both arms passed every scenario.
- **Profile fit didn't improve.** The new keyed check covers 200 expectations, each about what this company's
  size, buyers, billing or channel require. The two arms are level on it: 181 against 179.5. The skills make
  reports better run, but no better fitted to the company than Opus 5.6 manages alone. Profile tailoring is where
  the skills now add least.
- **Without N42.** N42 is the one scenario that overlaps a wiki case page added after December 15. Without it,
  the totals are 292.5 against 282 of 294, with 47.5 against 37 reports passing all six. The conclusion is the
  same.
- **What the reports used.**
  - Every report with the skills opened them.
  - 42 of 50 searched the web, against 23 of 50 without the skills.
  - The skills arm also loaded Claude Code's bundled skills (such as code-review), but no report opened one.

## Beside December 15 (a different model and judge)

| | Opus 5.6, with / without | GPT-6.2 Sol (Dec 15), with / without |
|:--|--:|--:|
| Six checks | 298.5 / 288 | 291 / 229 |
| All six | 48.5 / 38 | 42 / 3 |
| Preferred with the skills | 40–45 of 50 | 49 of 50 |

Opus 5.6 without the skills scores close to GPT-6.2 Sol with them. As the base model gets stronger, the skills'
measured gain on these six checks shrinks, from 62 checks to 10.5. What is left is ownership and priority. The
rows use different judges, so read the pattern, not the gap between rows.

## Method

As registered in [`PLAN.md`](PLAN.md).

- **Scenarios and diagnosis key.** The December 15 files, unchanged. Their sha256 hashes match that run's
  manifest.
- **Profile key.** Opus 5.6 wrote 2 to 4 expectations per scenario from the scenario text alone, before any report
  existed ([`profile_keys.py`](profile_keys.py)). sha256 `bc20e140…`.
- **Reports.** [`run.py`](run.py) produced them.
  - The arm without skills ran with no skills, settings or MCP servers loaded.
  - The arm with skills had `main` at `0f69fe46` installed as Claude Code skills, and one added sentence telling
    it to read them.
  - Both arms could search the web.
- **Grading.** [`judge.py`](judge.py) graded each pair blind.
  - File paths and skill names were scrubbed from both reports.
  - Which report is A was decided by a hash of the scenario ID, and swapped in the second grading.
  - The judge marked the six checks and each profile expectation pass or fail, and recorded one preference.
- **Tally.** [`tally.py`](tally.py) adds up both gradings into [`summary-with.json`](summary-with.json). Every
  verdict, without the judge's reasons, is in [`verdicts-with.json`](verdicts-with.json).

## Limits

- **One model in three roles.** Opus 5.6 wrote the reports, the profile key and the verdicts. No practitioner has
  rated these reports yet.
- **Ceiling.** Four of the six checks were passed by both arms in every scenario. This rubric can no longer
  separate them there.
- **Synthetic scenarios.** They are short, synthetic, and inspired by public cases. Several ask about a published
  case that the wiki also covers. That was already true on December 15, so it applies to both runs.
- **Held back.** The scenarios, keys, reports and judge reasons are held back for practitioner review, as before.

Public RevOps skill packs as a third arm are planned. They wait on the owner's choice of packs.
