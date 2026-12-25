# Skill robustness checks

These checks cover more than whether a skill gives the right answer on clean data. They also check that it gives
the same answer every time, survives the messy exports real CRMs produce, stays fast as the data grows, and has unit
tests that notice when its code is wrong.

| Check | Tool | Runs on pull requests | Runs weekly |
|---|---|---|---|
| Determinism | `tools/skill_robustness.py determinism` | ashgrove, synthellor | all nine CI worlds |
| Messy CSV fuzzing | `tools/skill_robustness.py fuzz` | ashgrove, synthellor, two fixed seeds | all nine worlds, five new seeds |
| Speed and memory | `tools/skill_robustness.py perf` | no | ashgrove at 1x, 10x and 100x |
| Mutation testing | `tools/mutation_test.py` | no | every Python skill, 25 mutants each |

The workflow is `.github/workflows/robustness.yml`. All the tools use the bench harness (`bench/run_skills.py`), so
they run the same commands, inputs and phases as the bench ratchet. A skill added there is covered here too. The
tools use only the standard library.

## What each check does

- **Determinism.** Runs every skill on a world twice, changing four things between the runs: `PYTHONHASHSEED` (1
  and 2), the time zone (UTC and Pacific/Auckland), the output folder and the working folder. Every output file must
  be byte-identical once the run's own folder names are replaced. Elapsed-time fields that a skill prints about
  itself, such as contract-extract's `"ms"`, are ignored.
- **Fuzzing.**
  - Rewrites a share of a world's CSV files the way real exports arrive:
    - byte-order marks, Windows-1252, UTF-16 and CRLF line endings;
    - Excel day-number dates, US and European dates, and ISO timestamps;
    - `$1,200.50`, `1.200,50 €` and `(1,200.00)` amounts;
    - `NULL`, `#N/A` and blank cells;
    - padded or upper-cased headers and cells, duplicate headers, `Unnamed` columns and ragged rows;
    - duplicate rows, embedded newlines and quotes, non-Latin text and blank lines.
  - The rewrites are chosen by seed, and the report names the seed, so a failure can be replayed.
  - A skill may refuse a file, but it must say why. A traceback through a skill's code, a timeout, or `NaN` or
    `Infinity` in a JSON output fails the check.
  - A bench helper step that fails because an earlier skill rightly refused its input is reported separately. It
    doesn't count as a skill crash.
- **Speed and memory.**
  - Scales a world up by repeating every CSV row k times. Each copy gets its own IDs, emails, domains and names, so
    joins still match and the result reads like a company k times the size.
  - Each skill then runs on its own at every size, measuring wall time and the peak memory of that process alone.
  - The check fails when run time grows faster than rows^1.5 between the two largest sizes, or when a run times
    out. A fixed wall-clock limit would flake on shared CI machines.
- **Mutation testing.**
  - Makes one deliberate mistake at a time in a skill's own scripts: a comparison flipped or loosened, `+` swapped
    for `-`, `and` swapped for `or`, a condition negated, a number moved by one, or `True` and `False` swapped.
  - Then runs only that skill's unit tests. A mistake that every test still passes is a survivor: code the tests
    don't pin down.
  - All of this happens in a temporary copy of the repository. Shared helper files and the two TypeScript skills
    are left out.
  - Some survivors are equivalent mutants, which change nothing a user could see. So the kill rate is reported, not
    gated.

## First results (2026-12-24)

### Bugs the checks found, now fixed

Each fix has a regression test in the skill's own `test_robustness_fixes.py` or `test_mutation_gaps.py`. The test
fails on the code before the fix.

| Check | Skill | What happened | Fix |
|---|---|---|---|
| Determinism | pipeline-forecast | The waterfall's starting amount was 11177910.06 in one run and 11177910.059999999 in another. The float sum followed set order, which changes with the hash seed. | Deals are added in a fixed order. |
| Fuzzing | deal-desk, icp-scoring, marketing-performance, crm-data-audit | A CSV saved as UTF-16 crashed with `_csv.Error: line contains NUL`. The other 19 skills already refused it with a message. | These four now refuse it with a message too, and say to save the file as CSV UTF-8. |
| Fuzzing | icp-scoring | A reason map whose header read `Pattern ` or `PATTERN` crashed with `KeyError`, and so did one saved as Windows-1252. A row with a blank or unknown group crashed later with `KeyError: ''`. | Headers and groups are read in any case or spacing (`Partial Fit` reads as `partial_fit`), and Windows-1252 is accepted. A map without the two columns, or with a group other than not_fit, partial_fit, situational or unknown, is refused with a message. All 18 reason maps in the bench worlds were already valid. |
| Fuzzing | marketing-performance | A channel whose won deals all had unreadable amounts crashed with `statistics.StatisticsError`. | That channel has no average won value. |
| Speed | icp-scoring | Every prospect was compared with every customer and lost deal, up to four times each. 10x took 41 s, and 100x (760,000 input rows) timed out after 15 minutes. | Records are grouped by their values for the chosen attributes, so a prospect is compared once per group. 10x now takes 9 s and 100x 79 s, with byte-identical output. A seeded property test checks the grouped search against the pairwise one. |
| Speed | renewals | Finding a contract's renewal scanned every contract in the file. | It scans only the same account's contracts. Output is byte-identical; 10x went from 11.3 s to 7.0 s. |
| Mutation | outbound-compliance | Citing Canada's CASL for every country's "consent can't be shown" finding passed every test. So did accepting a rules file with no numeric threshold. | Two tests now catch both. |
| Mutation | renewals | Filing a renewal due today as "Past renewal" passed every test. | A boundary test. |

### Determinism

All nine CI worlds produce byte-identical output under the changes above. That covers about 2,900 output files
from 306 to 316 runs per world.

### Fuzzing

Seeds 100 to 103 ran on all nine CI worlds: 36 rounds, about 370 rewritten files and 310 skill runs per round on the
larger worlds. Every skill crash they found is in the table above. After the fixes, a round that crashes a skill
fails the check. Bench helper steps that fail because an earlier skill rightly refused its input are listed
separately and don't count.

### Speed and memory (ashgrove, 1x / 10x / 100x)

The slowest skills at 100x (about 800,000 input rows across all files):

| Run | 1x | 10x | 100x | Peak memory at 100x | Growth exponent |
|---|---:|---:|---:|---:|---:|
| pipeline-forecast | 3.7 s | 29.3 s | 365 s | 337 MB | 1.10 |
| renewals (before the fix) | 2.6 s | 18.0 s | 417 s | 370 MB | 1.37 |
| stage-conversion | 2.5 s | 32.4 s | 221 s | 314 MB | 0.83 |
| crm-data-audit | 1.7 s | 18.6 s | 156 s | 455 MB | 0.92 |
| deal-desk | 1.5 s | 13.6 s | 97 s | 166 MB | 0.85 |
| icp-scoring (after the fix) | 1.5 s | 9.0 s | 79 s | | |

These times come from a heavily loaded machine. Read the ratios, not the absolute seconds. Skills that don't read
the scaled tables (cpq, contract-extract, the dashboards over small summaries) stay flat.

### Mutation testing (15 mutants per skill, seed 1)

| Skill | Mutants | Caught |
|---|---:|---:|
| account-plays | 15 | 87% |
| lead-lifecycle | 15 | 80% |
| outbound-compliance | 15 | 67% (before the two new tests) |
| renewals | 15 | 60% (before the new test) |
| win-loss | 12 | 67% |

The weekly workflow scores every Python skill. Survivors still open:
- renewals: the consumption-trend percentage for pay-as-you-go contracts, and the 1% uplift-cap edge;
- lead-lifecycle: the four-decimal shown ratio at a limit.

## Running them

```bash
python3 tools/skill_robustness.py determinism --world ashgrove
python3 tools/skill_robustness.py fuzz --world voltumi --seed 100 --rounds 4
python3 tools/skill_robustness.py perf --world ashgrove --scales 1,10,100
python3 tools/mutation_test.py --skills revops-win-loss --mutants 25
```

To replay a failed fuzz run, pass the seed from its report with `--seed N --rounds 1`.
