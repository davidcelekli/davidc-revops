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

## Against three public RevOps skill packs

[`PLAN-packs.md`](PLAN-packs.md) was committed before any report with a pack was written. It adds three public,
MIT-licensed RevOps skill packs as more arms (45, 32 and 211 skills), published here only as Packs A, B and C.

- **Setup.** Each pack was installed unchanged, and its reports were written with the same model, brief and tools
  as above.
- **Against the baseline.** Each was graded blind against the same reports without skills, twice.
- **Head to head.** This repo's skills were graded blind against each pack, twice.
- **Use.** Every report in every arm opened its skills.

| Against the reports without skills, average of both gradings | This repo | Pack A | Pack B | Pack C |
|:--|--:|--:|--:|--:|
| Six-check passes, with the skills | **298.5** | 296.5 | 293.0 | 291.5 |
| The same reports without skills, in that pairing | 288.0 | 291.5 | 289.5 | 293.5 |
| Gain over the baseline | **+10.5** | +5.0 | +3.5 | −2.0 |
| Most verdicts changed between gradings, one side | 4 | 5 | 5 | 3 |
| Reports passing all six | **48.5** | 46.5 | 43.0 | 41.5 |
| Profile expectations met, of 200 | **181.0** | 176.0 | 180.5 | 179.5 |
| Preferred over the baseline, of 50 (both gradings) | **40 / 45** | 31 / 30 | 36 / 36 | 30 / 31 |
| Model cost, 50 reports | $25.70 | $21.61 | $15.78 | $16.63 |

| Head to head, average of both gradings | This repo | The pack | Most verdicts changed | Preferred this repo, of 50 |
|:--|--:|--:|--:|--:|
| Against Pack A, six checks | **297.5** | 289.5 | 5 | 41 / 40 |
| Against Pack B, six checks | **296.0** | 292.0 | 4 | 37 / 36 |
| Against Pack C, six checks | **296.0** | 287.0 | 4 | 40 / 42 |

How to read it, by the noise rule in the plan:

- **Only this repo's gain over the baseline clears the noise.** A difference counts only when it is larger than
  the most verdicts that changed between the two gradings on one side.
  - This repo's skills gain 10.5 checks, against at most 4 verdicts changed.
  - Pack A gains 5 against 5, Pack B 3.5 against 5, and Pack C loses 2 against 3. None of those clears the noise.
- **Head to head.** This repo's skills score higher than every pack.
  - Against Packs A and C, the margins of 8 and 9 checks clear the noise.
  - Against Pack B, the margin of 4 equals the noise, so on the six checks it is a tie. Even so, the judge
    preferred this repo's reports in 36 to 37 of 50 pairs.
- **The baseline moves with its pairing.** The same 50 reports without skills scored 288 to 293.5 depending on
  which arm they were graded next to. Round 4 saw the same effect: a pairwise judge marks a report down beside a
  stronger one. Compare each pack with the baseline it was graded beside, as the gain row does.
- **Profile fit is level across all four arms** (176 to 183 of 200). No pack makes Opus 5.6's reports better fitted
  to the company.

Files:
- [`summary-pack-A.json`](summary-pack-A.json) through `summary-pack-C.json`;
- [`summary-with-vs-pack-A.json`](summary-with-vs-pack-A.json) through `-C`. In these, `with` is this repo and
  `without` is the pack;
- the matching `verdicts-*.json` files.

The packs' names, their text and the reports are not published.

## The skills at a later main (27 December 2026)

[`PLAN-main.md`](PLAN-main.md) was committed and pushed before any report in this round was written. It adds one
arm: the skills from `main` at `3189f435`, after pull requests #51 to #79. The other two arms are the 25 December
reports, reused unchanged. The new reports used the same model, effort, prompt, tools and isolation as the arm with
skills. Every report loaded `claude-opus-5-6` and all 24 skills, and every one opened the skills.

### Head to head: main at `3189f435` against the skills at `0f69fe46`

| 50 held-out scenarios, average of both gradings | main `3189f435` | skills `0f69fe46` |
|:--|--:|--:|
| Passes on the six checks (primary measure) | **299 of 300** | 292.5 of 300 |
| Reports passing all six checks | **49** | 43 |
| Profile expectations met | 177 of 200 | **182 of 200** |
| Reports meeting every profile expectation | 31.5 | **34** |
| Judge preferred, first / second grading | 23 / 20 | 27 / 30 |

- **Six checks: level, not better.** By the plan's rule the gap of 6.5 is beyond the noise: 0 check verdicts
  changed between the two gradings for main and 1 for `0f69fe46`. That rule misses a larger source of noise,
  though. The same `0f69fe46` reports scored 298.5, 297.5, 296 and 296 in the four 25 December gradings, and 292.5
  here; their priority score moved from 47–49 to 44. Identical reports move by up to about 6 between grading calls,
  as much as this gap. Against the common reports without skills, main scores 299.5 and `0f69fe46` 298.5: level,
  at the ceiling.
- **Profile fit: a consistent drop, not yet confirmed.** Main met 5 fewer expectations; 2 profile verdicts
  changed between gradings on each side. Main scored 176 and 177 in its two pairings, and `0f69fe46` 181 to 183 in
  all five of its gradings, so the drop holds across grading calls. It rests on one report per scenario, though,
  and 9 losses against 5 gains could be chance.
  - Main lost 9 expectations in both gradings and gained 5 (3 in both, 2 in one).
  - The 9 it lost are about a company's own business mechanics, such as how a billing, currency, channel or
    seasonal detail changes the answer, rather than the general structure of the report.
  - In several, the judge's note says the main report named the right distinction but left its rule to a later
    step, or folded it into one blended figure.
- **Preference: close to even,** 23 and 20 of 50 for main.
- **Without N42:** 293 against 286.5 on the six checks, 174 against 179 of 196 on profile. Same reading.

### Against the reports without skills

| Average of both gradings | main `3189f435` (27 Dec) | skills `0f69fe46` (25 Dec) |
|:--|--:|--:|
| Six checks, with skills / without | 299.5 / 285.5 | 298.5 / 288 |
| Reports passing all six, with / without | 49.5 / 35.5 | 48.5 / 38 |
| Profile expectations, with / without | 176 / 181 | 181 / 179.5 |
| Judge preferred with the skills, first / second grading | 43 / 39 | 40 / 45 |

The rows come from different grading calls, so read them side by side, not as one test. Main keeps the gain on the
six checks. On profile it falls 5 below the reports without skills, where the skills at `0f69fe46` were level.

### How to read it

- The changes since 25 December left the six checks level and may have lowered profile fit. The profile drop
  holds across grading calls but is not confirmed.
- **Superseded by the follow-up below:** written again on the same day, the `0f69fe46` skills score level with
  main, so the drop was writing variance or drift, not the skill changes.
- **What changed in the text.** Profile tailoring (#38 to #44) was already in `0f69fe46`. Since then, the skill
  text the writer reads gained a shared decision-memo guide in every skill (#56), plus wiki search notes and small
  eval and script changes. This round does not say which change, if any, caused the drop.
- **Model drift and writing variance are not ruled out.** The `0f69fe46` reports were written on 25 December and
  main's on 27 December, one report per scenario each. Rewriting the `0f69fe46` arm now would separate a real
  change from drift and variance.
- **The wiki search is not measured.** The writer has no shell, so it never ran `wiki_query.py search`.
- As the plan requires, no skill, wiki page, key or judge prompt was changed because of these results.

### Cost

$23.10 for the 50 new reports, and $10.29 for the four gradings.

### Follow-up: the `0f69fe46` arm written again (27 December 2026)

[`PLAN-rewrite.md`](PLAN-rewrite.md) was committed and pushed before any report in this round was written. It
writes the `0f69fe46` arm again, on the same day as main, with the same skills folder, to separate the skill
changes from model drift and writing variance.

| Average of both gradings | Primary pair: main / rewrite | Variance pair: rewrite / 25 Dec `0f69fe46` |
|:--|--:|--:|
| Profile expectations met, of 200 (primary) | 177.5 / 178.5 | 175 / 181 |
| Profile verdicts changed between gradings | 5 / 3 | 4 / 2 |
| Six checks, of 300 | 299 / 295 | 295.5 / 297 |
| Reports passing all six | 49 / 45 | 45.5 / 47 |
| Reports meeting every profile expectation | 31.5 / 33 | 31.5 / 32.5 |
| Preferred, first / second grading | 30 / 28 for main | 17 / 18 for rewrite |
| Without N42, profile of 196 | 174.5 / 175.5 | 172 / 178 |

- **No drop.** On the same day, main and the `0f69fe46` skills are level on profile fit: 177.5 against 178.5. The
  gap of 1 is smaller than the verdicts that change between gradings (5 and 3) and much smaller than the variance
  pair's gap.
- **The earlier gap was variance.** The same `0f69fe46` skills, written twice, differ by 6 expectations: 175 now
  against 181 on 25 December. That is larger than the 5 between main and the 25 December reports. One writing per
  scenario can't separate changes of that size.
- **Six checks.** Main is 4 ahead of the rewrite, mostly priority (49 against 45), and the judge preferred main in
  30 and 28 of 50. Grading calls alone moved identical reports by up to about 6 in the first round, so this too is
  read as level.
- **Reading, by the rule in `PLAN-rewrite.md`:** no drop. The skill changes from #51 to #79 neither helped nor
  harmed the written reports by a margin this test can detect.
- **What would detect smaller effects:** several writings per scenario. One writing each leaves a spread of about 6
  profile expectations and 6 checks.

Cost: $24.42 for the 50 rewritten reports and $10.28 for the four gradings. Files:
[`summary-main-vs-rewrite.json`](summary-main-vs-rewrite.json), [`verdicts-main-vs-rewrite.json`](verdicts-main-vs-rewrite.json),
[`summary-rewrite-vs-with.json`](summary-rewrite-vs-with.json) and [`verdicts-rewrite-vs-with.json`](verdicts-rewrite-vs-with.json).

Files: [`summary-main-vs-with.json`](summary-main-vs-with.json), [`verdicts-main-vs-with.json`](verdicts-main-vs-with.json),
[`summary-main.json`](summary-main.json) and [`verdicts-main.json`](verdicts-main.json), without the judge's reasons.

## Profile fit: a development set, one change, and a held-out check (27 December 2026)

[`PLAN-dev.md`](PLAN-dev.md) was committed before any report on the development set and before the change it led
to. The aim: make the skills improve profile fit, which they had not, without tuning on the held-out 50.

**Not fully blind.** In the earlier round, the maintainer's agent read the held-out profile expectations of 11
scenarios (N06, N10, N16, N17, N21, N25, N28, N29, N36, N45 and N46) and the judge's notes on three, while looking
into a gap. Some points of the change touch the same themes (rate dates, blended figures, channels, invoice order,
like periods). The held-out results below are therefore given both with and without those 11.

### Development set

42 scenarios from 42 simulated bench companies, 7 per revenue stage, written blind to the held-out set
([`make_dev.py`](make_dev.py)), with 168 profile expectations written afterwards from each scenario alone.

| 42 scenarios, mean of two writings | Skills at main | No skills |
|:--|--:|--:|
| Six checks, of 252 | 251 | 245.5 |
| Profile expectations, of 168 | 153 | 154.5 |

The held-out pattern repeated: better run, no better fitted. In the missed expectations, the report with skills
usually named the company's mechanic but did not work it through:
- it listed it as unknown with a later recheck;
- it blended parts (gross and net, fixed and usage) into one figure;
- or it gave the work to departments the company does not have.

### The change

One new step in the shared decision memo guide every skill links to (`references/decision-memo.md`), "Fit this
company's mechanics". It asks the writer to work through, before ranking actions:
- booked, billed or earned;
- parts, not blends;
- currency;
- who sits in between;
- the team's capacity;
- the contract and invoice order;
- how new the line is;
- seasons.

Each point links to the wiki page whose sourced material it rests on:
- the bookings, billings and revenue metric;
- the Snowflake, YourSurprise, Honeycomb and Street cases;
- the operator's renewal practice;
- the small-company and early-stage segment pages;
- the plan-not-reforecast failure mode.

The uncertainty step now also asks how each open input would move the decision. No wiki page changed. After the
runs, each point was trimmed to what its page supports and the links were changed to the repo's `[wiki: slug]`
form; that wording change was not measured again.

### Results

| | Development set, mean of 2 writings | Held-out 50, mean of 3 writings |
|:--|--:|--:|
| Profile, changed skills | 156.5 of 168 | 183.3 of 200 |
| Profile, skills at main | 151.5 of 168 | 179.0 of 200 |
| Profile gap per writing | +7.5, +2.5 | +11, −1.5, +3.5 |
| Six checks, changed / main | 250.5 / 250.5 | 295.8 / 297.7 |
| Reports meeting every profile expectation, changed / main | 30.5 / 27.75 | 35.2 / 33.0 |
| Preferred the changed skills (of 42 / of 50) | 26.75 | 26.8 |

- **Development set: passes.** The gain of 5 clears the plan's bar of 4, and the six checks did not fall.
- **Held-out, all 50: level by the plan's rule.** The profile gain of 4.3 is below the 6-expectation bound, and the
  writings spread from +11 to −1.5. The six checks are lower in all three writings (−3, −2, −0.5; mean −1.8), mostly
  on priority (47.2 against 48.5), where the skills add most. Both are inside the bounds.
- **Held-out, without the 11 scenarios the agent had seen (39 scenarios, 156 expectations):** profile 144.5
  against 142.7 (gaps +4.5, −2.5, +3.5); six checks 231.0 against 233.2. Flat. Most of the held-out gain came from
  the 11 seen scenarios.
- **Reading:** the change helped on the development set, where it was designed, and is not shown to help on unseen
  held-out cases. It does not show harm either.
- The held-out set has now been used once for this change and will not be used to tune it.

### The shell arm: does the new wiki search help written answers?

The skills at main with a shell that may run only `wiki_query.py search`, and one sentence telling the writer to
search first. Every one of the 50 reports searched, 2.4 times on average.

| Held-out 50, one writing, graded against main's first writing | Shell arm | Skills at main |
|:--|--:|--:|
| Six checks, of 300 | 298 | 296.5 |
| Profile expectations, of 200 | 178.5 | 175 |
| Preferred, first / second grading | 29 / 24 | 21 / 26 |

Inside the 6-point bound on both measures: level. Without the 11 seen scenarios: 140.5 against 141.5 on profile,
233 against 232.5 on the six checks. The writer already reads skill and wiki files directly, so
running the search adds little to these answers. Median time per report rose from 35 to 51 seconds.

### Cost

| Step | Cost |
|:--|--:|
| Development set and keys | $2.63 |
| Development baseline | $64.58 |
| Development check of the change | $58.79 |
| Shell arm | $30.59 |
| Held-out check | $139.41 |
| **Total** | **$296.00** |

Files: `summary-dev-*.json`, `summary-shell-vs-main.json`, `summary-cand*-vs-main*.json` and `summary-final.json`,
with the matching verdict files, without the judge's reasons. The development scenarios and keys stay held back
with the held-out set.

## Slimmed skills (30 December 2026)

[`PLAN-slim.md`](PLAN-slim.md) was committed and pushed before any report in this round was written. Every
`SKILL.md` was cut to its trigger (routing table), workflow with exact commands, rules, decision and verification
sections and outputs; inputs, step detail, lenses, examples and grounding moved, line for line, to
`references/guide-*.md` files that the body names and loads only when needed. No skill was merged: the four
"overlapping" pairs a review named were old and new folder names of the same skill (renamed on 11 December).

Two new arms, written the same day, same model (`claude-opus-5-6`, low effort), prompt, tools, isolation and
parallelism (5): **candbase**, the skills at `main` `23ee42f7`, and **candslim**, the slimmed skills. The reports
without skills are the 25 December ones.

| 50 held-out scenarios, average of both gradings | Slimmed | Skills at main |
|:--|--:|--:|
| Words in `SKILL.md`, all 24 skills | **37,539** | 83,280 |
| Words per `SKILL.md`, mean (range) | **1,564** (1,407–2,356) | 3,470 (2,080–6,029) |
| Model cost, 50 reports | **$21.21** | $25.54 |
| Input tokens per report, median | **114,122** | 131,684 |
| Median time per report | 34.9 s | 34.7 s |
| Head to head: six checks, of 300 (primary) | 298 | 297.5 |
| Head to head: profile expectations, of 200 (primary) | 179.5 | 183 |
| Head to head: reports passing all six | 48 | 47.5 |
| Head to head: judge preferred, first / second grading | 22 / 23 | 28 / 27 |
| Against the reports without skills: six checks, with / without | 297 / 279.5 | 299 / 282 |
| Against the reports without skills: profile, with / without | 179 / 179.5 | 181.5 / 179.5 |

- **Not worse, by the plan's rule.** Both primary gaps (+0.5 on the six checks, −3.5 on profile) are inside the
  6-point bound fixed in the plan. That bound is the spread seen between two writings of identical skills; the
  check verdicts that changed between the two gradings were 2 and 3 (six checks) and 1 and 2 (profile).
- **Cheaper.** 17% lower model cost and 13% fewer input tokens per report. The skill text is a part of the cost;
  wiki pages, web fetches and the model's own turns are the rest, so halving the skill text does not halve cost.
- **The gain over no skills holds:** +17.5 checks for the slimmed skills, +17 for main, in their own pairings.
- Every slimmed report used the skills: 47 opened them with the Skill tool and 3 read the SKILL.md files directly.

Cost of this round: $46.75 for the 100 reports and $16.06 for the six gradings. Files:
[`summary-candslim-vs-candbase.json`](summary-candslim-vs-candbase.json),
[`summary-candslim.json`](summary-candslim.json), [`summary-candbase.json`](summary-candbase.json) and the matching
`verdicts-*.json`, without the judge's reasons.

### Hands-on tasks

The same two skill versions on the six private hands-on tasks of the 27 December skills test: two long companies
of one year, two medium results tasks, a forecast case and a handover case, all code-scored from 0 to 1. Opus 5.6
at medium effort, the same runner, task copies (hashes checked), Claude Code version and skills sentence as that
test, two repeats, 24 runs. The plan, with the bar "the slimmed skills average no more than 0.05 below main", was
written before the first run. The tasks hold answer keys, so they, the plan and the transcripts stay private.

| Six hands-on tasks, mean score | No skills (27 Dec) | Older skills (27 Dec) | Skills at main | Slimmed |
|:--|--:|--:|--:|--:|
| Long company, one year (a) | 0.61 | 0.48 | 0.62 | 0.53 |
| Long company, one year (b) | 0.52 | 0.61 | 0.63 | 0.65 |
| Results, medium (a) | 0.70 | 0.69 | 0.59 | 0.79 |
| Results, medium (b) | 0.69 | 0.69 | 0.65 | 0.62 |
| Forecast case | 0.90 | 0.96 | 0.82 | 0.90 |
| Handover case | 0.82 | 0.82 | 0.77 | 0.81 |
| **Mean over tasks** | 0.702 | 0.707 | 0.681 | **0.717** |
| Cost per run | $2.59 | $2.40 | $2.60 | $2.43 |

- **Not worse, by the plan's rule:** slimmed minus main is +0.036 (95% interval −0.033 to +0.111, sign-flip
  p 0.47), above the −0.05 bar. By task: −0.09, +0.03, +0.20, −0.04, +0.08, +0.04.
- **No measurable difference from no skills,** as on 27 December: slimmed +0.015 (−0.046 to +0.079), main −0.021
  (−0.070 to +0.037). Two repeats differ by about 0.06, so six tasks can't show a gain this small.
- Skills were opened in 11 of 12 slimmed runs and 12 of 12 main runs; no run broke. Cost: $60.35 for the 24 runs.
