# A neutral benchmark for RevOps skill packs: plan

Written 29 December 2026. **Phase 1, design only.** No paid model call has been made for this benchmark. Nothing
here runs until the owner approves the packs, the cost and the steps in [Approval](#12-what-the-owner-approves).

It replaces the comparison in [`../skills-ab/heldout-opus/`](../skills-ab/heldout-opus/README.md). That page states
its own weakness: the written test grades six checks that this repo's skills were tuned on, and the owner wrote the
scenarios. On those checks this repo's skills gained +10.5 of 300 and three public packs +5, +3.5 and −2. On six
code-scored tasks no arm differed measurably. This plan asks the same question again, on tasks and a rubric that
nobody tuned on.

**Question.** On revenue-operations work that none of the arms was built around, does a skill pack make Claude
give better answers than Claude with no pack? And how do this repo's skills compare with the most popular public
packs?

## 1. What is borrowed, and from where

Structure only. No task, data or rubric wording is taken from any other benchmark.

- **Task folders with an oracle.** Following the task layout of Snorkel AI's
  [RevenueBench](https://github.com/snorkel-ai/RevBench) and
  [Senior SWE-Bench](https://github.com/snorkel-ai/senior-swe-bench-v2026.06), which run on
  [Harbor](https://github.com/laude-institute/harbor), every task is one folder with these parts:
  - an instruction;
  - an environment;
  - a reference solution;
  - coded checks and a weighted rubric.

  A task enters the set only if its reference solution scores near full marks and a trap answer scores low.
- **Critical criteria.** Some criteria are marked critical. Failing one sets the answer's score to zero. They cover
  errors that would do real harm, such as a wrong figure sent to a board or a contract term misstated to a customer.
- **Criteria that say what not to require.** Each criterion credits any valid route to the right outcome and names
  what it must not insist on, such as a particular framework or format.
- **A versioned set.** Every task has a sha256 digest in a manifest, the set carries a version and a canary string,
  and each arm gets k attempts per task.
- **Error bars treated as part of the result.** Following
  [Miller, "Adding Error Bars to Evals" (2024)](https://arxiv.org/abs/2411.00640):
  - paired differences, with the task as the unit;
  - repeated attempts averaged within a task before testing;
  - the detectable effect stated in advance.
- **Judge bias controls.** These come from the LLM-as-judge literature
  ([Zheng et al. 2023](https://arxiv.org/abs/2306.05685)):
  - judges from vendors other than the writer's;
  - each answer graded alone, never beside another answer;
  - scrubbed identifiers;
  - agreement reported.

  The old comparison graded pairs, and its baseline reports scored anywhere from 288 to 293.5 depending on which
  arm they were paired with. Grading each answer alone removes that effect.

## 2. Firewalls: who may see what

The weakness being fixed is authorship, so this section comes first.

| Role | Done by | May see | Must not see |
|:--|:--|:--|:--|
| Source collector | Fresh API context, no tools beyond fetching the listed public pages | The sampling rule, public pages | This repo, any pack, the old rubric, the wiki |
| Task writer | Fresh API context (Google Gemini) | One collected source at a time, the task template | This repo, any pack, the old rubric, other tasks' answers |
| Rubric author | Fresh API context (OpenAI GPT), a different vendor from the task writer | The task, its source | This repo, any pack, the old rubric, any arm's output |
| Generator author (code tasks) | A coding agent in a clean container: empty config, no skills, no memory, network only to package registries | The generator spec in this plan | This repo, any pack, the wiki, the earlier bench worlds |
| Arms (answer writers) | Claude Code, one container per run | The task | Sources, rubric, reference answers, other arms |
| Judges | OpenAI GPT and Google Gemini, fresh context per answer | Task, rubric, reference facts, one scrubbed answer | Which arm wrote it, other answers |
| Operator | The owner, running scripts | Everything, after the freeze | Nothing is changed after the freeze |

- **Not this session.** The session that wrote this plan has read the old six checks, past results and the packs'
  repository pages. It writes no task, criterion, reference answer or generator code.
- **Prompts are published.** Every author and judge prompt is committed before it is used. The calls run through a
  script with no access to the repo, the skills or any memory store. Their logs are kept.
- **Outside taxonomy.** Topics come from duties listed in public RevOps job postings (section 4.1), not from the six
  revenue stages this repo's wiki is built around.
- **Skills pinned before tasks exist.** This repo's skills are pinned to a commit dated before the first task is
  written. Each public pack is pinned to its commit on the selection date. No arm can change after it has seen a
  task.

## 3. Packs: a fixed public rule

[`select_packs.py`](select_packs.py) applies the rule from GitHub's API alone and never opens a skill's body. It
writes a dated snapshot of every candidate, every field the rule uses and the verdict.

1. **Candidates.** Two sources, both fixed in the script:
   - the top 30 results by stars for each of ten fixed GitHub repository searches;
   - Anthropic's two official plugin directories.
2. **Eligible if all hold:**
   - an open licence, with its SPDX id in the script's list;
   - at least 5 `SKILL.md` files in what gets installed;
   - not archived, and pushed within 365 days of the selection date;
   - the description names no required service (MCP, API, pay-per-result). Every arm runs with no network, so a pack
     that only wraps a vendor's service can't be tested fairly;
   - **scope:** a keyword test on the description plus README, in one of three versions (section 3.1). The owner
     picks one when approving this plan. The test doesn't apply to the official directories, where the plugin's
     name decides;
   - not this repo, which is its own arm.
3. **Installed part.** From an official directory, only a top-level plugin named sales, revops or revenue is
   installed, and the rest is ignored. Any other repo is installed whole and unchanged.
4. **Chosen:** the 5 eligible packs with the most stars on the selection date. The next 2 are reserves. A reserve
   replaces a pack only if that pack fails to install, and the replacement is written here before any run.
5. **Anonymous in results.**
   - Results label the packs P, Q, R, S and T, assigned by a shuffle with a secret seed. Only the sha256 of the
     seed and mapping is published.
   - The named list is the snapshot. Anyone can rebuild it from the rule, but not which label is which.
   - Star counts change, so a later rerun uses the snapshot's commits, not a new search.

### 3.1 Selection on 29 December 2026

- **The searches.** The ten searches and the two directories found 228 candidate repositories. The raw API data is
  kept in a dated snapshot, which stays with the owner until the run is published (section 8).
- **Three versions of the scope test, all computed on that one snapshot.** No task existed and no pack had run.

  | Version | Passes the scope test if the description plus README… | Eligible repos |
  |:--|:--|--:|
  | 1 | names RevOps once, or names sales, pipeline, forecast, quota, renewal, churn or revenue 5 times | 74 |
  | 2 | names RevOps at least once | 32 |
  | 3 | names RevOps at least 3 times | 15 |

  - Version 1 was written first. Its top 5 include two general skill collections (one with 200+ skills for every
    business role) and a marketing pack, in which revenue work is a small part. Versions 2 and 3 were written after
    that output was seen.
  - The plan's author had also seen this repo's earlier comparison scores, and some packs eligible under each
    version were in that comparison.
  - The owner picks the version. The final report shows all three top-fives, so readers can judge the choice.
- **Hashes.**
  - Snapshot from the script, version 1 verdicts: `6b5da017f81de40a917986221d611dd318253547f7f262b5cfe29451b0c3ffd4`.
  - Version 3 verdicts, recomputed from that same file by hand rather than by a second search:
    `e0836efbf18fe5e471822e5d487da77b3f44e3297e1cbaf3eb8ca9a2698a81fe`.
  - A second run of the script with version 3, later the same day, gave the same seven packs and reserves at the
    same commits: `8e3f0171e3d3213e53a9f441b8a433b40fdf14e0134527a80b71f4a1fce99119`.
  - The approved version's snapshot is hashed into the manifest at the freeze.
- **A gap the searches leave.** One open-licence skill pack with tens of thousands of stars names RevOps 7 times in
  its README, and it would pass versions 2 and 3. None of the ten searches returns it, because its name and
  description are about marketing. Adding a search now would be a change made after seeing output. The owner
  decides whether to add one, and any added search is logged here with its effect.

## 4. Tasks nobody tuned on

There are three tracks. Every task is a folder `tasks/<track>/<id>/` that holds:
- `instruction.md`;
- `sources.json`, with the URL, retrieval date and a note of what was paraphrased;
- `rubric.json` or `checks.json`;
- `reference.md`;
- `trap.md`;
- `README.md`, which says what the task tests and the traps built into it.

### 4.1 Track Q: practitioner questions (written answers)

- **Sources, with fixed sampling.** Each pool is sampled with a published seed:
  - public question posts from the last 24 months in public RevOps and sales-operations forums (the subreddits
    r/revops and r/salesops, and the HubSpot and Salesforce Trailblazer community boards for sales and RevOps
    operations);
  - duties listed in public job postings titled RevOps, Revenue Operations or Sales Operations.
- **Duty taxonomy.** The collector clusters the job-posting duties into 8 to 12 duty groups, such as forecasting,
  territory and quota, deal desk and CRM data. Tasks are stratified across them.
- **Paraphrase, not copy.** Each question is rewritten with names, companies and numbers changed. The task writer
  then adds only the facts the question needs to be answerable. The source link and date are kept in
  `sources.json`. No post is reproduced.
- **What a task asks for.** A decision, a number or a plan that a RevOps lead would act on, with any assumptions
  stated.

### 4.2 Track S: public case studies (written answers)

- **Sources.** Public company filings and disclosures (annual reports and IPO filings: changes to how a metric is
  defined, revenue recognition, sales capacity, churn) and companies' own published post-mortems. Each case gives
  facts with an objective consequence, which the rubric can check as a number or a decision.
- **Contamination screen, by script.** [`screen.py`](#9-files) lists each task's company names, source domains and
  distinctive figures, and searches every arm's installed text for them, this repo's wiki included.
  - A task with a hit is dropped before the freeze.
  - The script prints only counts per task, so the screen itself leaks nothing.
  - The old comparison had one such overlap (its N42).
- **Shared knowledge stays.** Public filings may be in the model's training data. That is the same for every arm
  and does not bias the comparison.

### 4.3 Track C: code-graded tasks on new synthetic data (hands-on)

- **New generator.** The generator author writes a generator for small B2B companies. It has never been seen by a
  pack, by this repo, or by the earlier bench worlds. Each company has:
  - a CRM export (accounts, contacts, opportunities, stage history);
  - billing (subscriptions, invoices, credit notes, currencies);
  - product usage;
  - three or four policy documents in prose, such as a commission plan, discount approvals or a renewal policy.

  Traps are planted in the data: duplicate accounts, mid-period plan changes, partial credit notes, currency
  dates, time zones and a policy exception.
- **Objective answers.**
  - Each task asks for named fields in `output/answer.json` and one short memo.
  - Coded checks compare the fields with the oracle's values, within stated tolerances.
  - Critical checks cover harm, such as an input file changed, or a memo figure that contradicts the answer file
    file.
  - The memo is graded with the written-track rubric method, at a fixed weight of at most 20%.
- **Harbor tasks.** Each task runs in a container with no network, as a Harbor task folder.
- **Hardness from a naive solution, not from the baseline.** A task enters only if:
  - the oracle scores at least 0.95;
  - an empty answer scores 0;
  - a naive scripted solution that ignores the planted traps scores at most 0.6.

  The old plan picked tasks on which the no-skills arm scored low. Selecting on one arm's score biases the result
  toward every other arm, by regression to the mean. This plan never selects on any arm's score.
- **Seeds.** The generator code is published at the freeze. The seed for the frozen companies is committed as a
  sha256 hash and revealed after the run.

### 4.4 Size

| Track | Tasks after validation | Attempts per arm (k) | Why |
|:--|--:|--:|:--|
| Q, practitioner questions | 60 | 2 | Power, section 7.4 |
| S, case studies | 40 | 2 | Power, section 7.4 |
| C, code-graded | 24 | 2 | Cost; reported as its own result |

Writers produce about 30% more tasks than needed. Validation (section 5.3) drops some. If more pass than needed,
the set is cut by a seeded random draw within each duty group, never by looking at any arm's output.

## 5. Rubric: written first, frozen, hashed

### 5.1 Form

For each written task, the rubric author writes:
- **reference facts:** the numbers and facts a correct answer must get right, each tied to the task text;
- **4 to 10 criteria,** each with:
  - a weight from 1 to 3;
  - a pass condition;
  - a fail-if line;
  - a "do not require" line;
  - and a critical flag where an error would do real harm;
- **mostly outcome checks:** a correct number, a correct decision, a stated assumption, a named risk with its
  consequence. At least 70% of the weight goes to outcome criteria. At most 1 criterion per task, and at most 15%
  of the weight, may judge clarity or structure. None may reward length, headings or a named framework.
- **a reference answer** that passes every criterion;
- **a trap answer:** fluent and well structured, but wrong on at least one critical point.

### 5.2 Score

An answer's score is its weighted share of criteria passed. It is 0 if any critical criterion fails. Track C uses
coded checks in the same way, plus the memo at its fixed weight.

### 5.3 Validation before the freeze

The task and the rubric are checked; no arm runs. Both judges grade three answers per task:
- the reference, which must score at least 0.9 with both judges;
- the trap, which must score at most 0.5 with both, and fail a critical criterion;
- an empty "I need more information" answer, which must score at most 0.2.

Judges must agree on at least 80% of criterion verdicts across these answers. A task that fails goes back to the
rubric author once, with the judges' reasons. If it fails again, it is dropped. Every drop is logged with its
reason.

### 5.4 Freeze

1. [`freeze.py`](#9-files) writes `manifest.json`:
   - every task folder's sha256;
   - the judge prompts and model ids;
   - the generator code hash and the seed hash;
   - the snapshot hash;
   - every arm's pinned commit and content hash;
   - and one sha256 over the whole manifest.
2. The manifest and this plan's final state are committed and **pushed to the public repo before the first paid
   arm run**. The public commit time is the timestamp of the pre-registration.
3. After the freeze nothing in `tasks/`, the judge prompts or the analysis may change. A fault found later is
   reported. The faulty task is scored as it stands, and the result is also shown without it.

## 6. Grading

- **Two judge vendors.** OpenAI GPT-5.5 and Google Gemini 3.1 Pro, at fixed settings. Model ids and prices are
  re-checked and written into the manifest at the freeze. The answer writer is Claude, so neither primary judge
  shares its vendor.
- **One answer at a time.** The judge sees the task, the rubric with its reference facts, and one answer. It never
  sees a second answer, the reference answer or the arm.
- **Scrubbing.** [`scrub.py`](#9-files) removes file paths, skill and pack names, and phrases from any arm's skill
  titles before grading. Scrubbing is checked by a script that searches the scrubbed text for every arm's names.
- **Verdicts.** Each criterion gets pass or fail with a one-line reason, as JSON. A malformed reply is retried at
  most twice and logged.
- **Combining judges.** A criterion counts 1 if both judges pass it, 0.5 if they split and 0 if both fail it. A
  critical criterion zeroes the answer only if both judges fail it. If they split on a critical criterion, the
  answer is capped at 0.5.
- **Agreement, reported:**
  - Cohen's kappa;
  - Gwet's AC1, which stays stable when nearly everything passes;
  - percent agreement per track and per arm;
  - and the result computed with each judge alone.

  If kappa on the run's answers is below 0.4 for a written track, that track's result is reported as "judges
  disagree: no conclusion".
- **Third judge, reported only.** Claude Opus grades the same answers as a sensitivity check. It never enters the
  primary score, because it shares the writer's vendor.
- **Optional practitioner spot-check.**
  - One or two working RevOps practitioners grade a seeded stratified sample of 60 written answers, blind to the
    arm, with the same frozen rubric.
  - Their agreement with the two-judge score is reported per criterion type.
  - It checks the judges. It does not change scores.
  - Practitioners are recruited through public communities, paid, and named only with their consent.

## 7. Pre-registration

### 7.1 Arms

The arms are: no skills; this repo's skills (pinned); Packs 1 to 5 (pinned). That makes 7 arms.

### 7.2 Equal conditions

- **Same for every arm:**
  - Claude Code version, model (`claude-opus-5-6`) and effort (low on tracks Q and S, as in the old written test;
    medium on track C, as in the old hands-on test);
  - container image;
  - tools: Read, Glob, Grep and Write on tracks Q and S, plus Bash on track C;
  - no web search and no network;
  - no MCP servers, settings, memory or CLAUDE.md.
- **Same limits.** Every arm has the same turn limit, the same timeout and the same output folder. The limits are
  set from the pilot (section 7.6) and written into the manifest.
- **One sentence of the same length.**
  - Arms with skills get: "Skills for this kind of work are installed. Before you start, read the ones that apply,
    and use them."
  - The arm without skills gets a sentence of the same length with no skills in it: "Before you start, work out
    what applies to this question, and use it in your answer."
- **Installed the same way.** Skills go under `.claude/skills/` with folder names that don't show the arm.
- **Order.** Runs are interleaved by a seeded shuffle of (attempt, task, arm), with at most two at a time, so drift
  over the run hits every arm alike.
- **Recorded per run:**
  - cost in dollars and tokens;
  - wall-clock time;
  - turns;
  - whether a skill file was opened;
  - and the model id the transcript reports.

### 7.3 Measures

- **Primary (one test):** this repo's skills minus no skills, on tracks Q and S together (100 tasks).
  - Score: the mean over tasks of the per-task difference in score, with each arm's score averaged over its k
    attempts first.
  - Test: a two-sided paired sign-flip test over tasks (10,000 flips, published seed), α = 0.05, with a 95%
    bootstrap interval over tasks.
- **Co-primary, reported alone:** the same contrast on track C (24 tasks), with the same test. It is not pooled with
  the written tracks.
- **Secondary family:** on each of the two results (written and track C):
  - each pack minus no skills;
  - this repo minus each pack.

  That is 10 contrasts per result and 20 in all, with Holm correction over the 20.
- **Reported, not tested:**
  - results by track, duty group and difficulty;
  - pass rate on critical criteria;
  - share of perfect answers;
  - cost and time per answer;
  - cost per point gained over no skills;
  - share of runs that opened a skill;
  - the result with each judge alone, and with the Claude judge.

### 7.4 Sample size from a power calculation

The unit is the task. For a two-sided paired test at 80% power, the minimum detectable difference is
(z₁₋α/₂ + z₀.₈) × σ_d / √n, where σ_d is the standard deviation over tasks of the per-task difference between two
arms.

- **σ_d.** In the old written test, σ_d was about 0.07 on a 0 to 1 score (0.052 to 0.071 across three pairings).
  That rubric was at its ceiling, so 0.07 is a floor. The new outcome rubric should spread scores more, so the plan
  is sized for σ_d = 0.15 and also shows 0.10 and 0.20.

| n tasks | σ_d = 0.10 | σ_d = 0.15 | σ_d = 0.20 | Holm worst case, σ_d = 0.15 |
|--:|--:|--:|--:|--:|
| 100 (Q + S, primary) | 0.028 | **0.042** | 0.056 | 0.058 |
| 24 (C) | 0.057 | **0.086** | 0.114 | 0.118 |

- **Reading it.**
  - At 100 tasks the primary test detects a gain of about 4 points of score, out of 100.
  - Contrasts in the secondary family detect about 6 points after Holm correction over 20.
  - Track C detects only about 9 points. Smaller effects there are reported as "not shown", not as "no effect".
- **The pilot can only raise n.** If the pilot's σ_d is above 0.15, n rises to keep the primary detectable
  difference at 0.042, within the approved cap. If the cap doesn't allow it, the lower power is written here before
  the main run. n is never lowered.

### 7.5 What counts as a clear win

- **"Better":** Arm X is better than arm Y only if all of these hold:
  1. the Holm-adjusted p-value is below 0.05 (the unadjusted one for the single primary test);
  2. the 95% interval excludes 0;
  3. the gain is at least 0.03 (3 points), the smallest gain worth paying for;
  4. the gain has the same sign with each judge alone.
- **"Level":** the 90% interval lies within ±0.03, an equivalence test.
- **"No difference shown":** anything else.
- **Claims.** No claim is made beyond the arms, tasks and model tested. "Best in the industry" or anything like it
  is never claimed.

### 7.6 Pilot

- **What it is.** 10 tasks drawn by seed from the validated set: 4 from Q, 3 from S, 3 from C. All 7 arms run once.
- **What it checks:**
  - that the runner works;
  - the turn limits and timeouts;
  - which model was loaded;
  - that the arm without skills loads none;
  - cost per answer;
  - that judges return every field;
  - and σ_d (section 7.4).
- **What may change after it:** only limits, timeouts and the judges' output format. Tasks, rubrics and judge
  instructions may not change.
- **What happens to its runs.** They are kept and reported, and they never enter the main result. Those 10 tasks
  stay in the main set, and their main runs are fresh.

### 7.7 Exclusions, decided now

- **Infrastructure failure** (the container fails, or the API errors before the agent starts): rerun once. If it
  fails again, the task is dropped from that contrast for both arms, and reported.
- **A refusal, a timeout, or a missing or invalid answer file:** scored 0. That is the arm's result.
- **Nothing else** is excluded. All runs of all arms are published.

## 8. Published for anyone to rerun

- **Published at the freeze, before any arm runs:**
  - this plan;
  - the snapshot hash;
  - the tasks, with sources, rubrics, references and traps;
  - the generator code;
  - every script and prompt;
  - and the manifest.
- **Published after the run:**
  - every arm's raw outputs and transcripts, scrubbed only of local paths;
  - the judges' verdicts with reasons;
  - cost logs;
  - the generator seed;
  - the analysis output;
  - and the named pack snapshot.

  The pack-to-number mapping is withheld, as now (sha256 published), so that results stay anonymous. A determined
  reader can rebuild it from the rule. The limits section says so.
- **Canary.** Every task file carries this benchmark's canary GUID, set at the freeze, under a "do not train on
  this" notice.
- **Third-party rerun.** [`RERUN.md`](#9-files) gives the steps:
  1. install Harbor;
  2. supply Anthropic, OpenAI and Google API keys;
  3. check out the frozen commit;
  4. install each arm from the snapshot's commits;
  5. run `run.py --all`, then `analyse.py`.

  A partial rerun (a seeded 20-task subset, 3 arms) costs about a tenth of the full run. Its results can be set
  beside ours with the same analysis script.
- **Still not independent.** The owner runs it, pays for it and chose to publish it. A rerun by someone else is the
  only full check, and the plan invites one.

## 9. Files

| File | What it does | Written by |
|:--|:--|:--|
| `PLAN.md` | This plan | Phase 1 |
| `select_packs.py` | Applies the pack rule, writes the snapshot | Phase 1 |
| `collect.py`, `prompts/collect.md` | Samples public sources by seed | Phase 2, before tasks |
| `prompts/task_writer.md`, `prompts/rubric_author.md` | Author prompts, published before use | Phase 2 |
| `generator/` | Track C generator | Clean-room agent, phase 2 |
| `screen.py` | Contamination screen over every arm's text | Phase 2 |
| `validate.py` | Reference, trap and empty-answer checks | Phase 2 |
| `freeze.py`, `manifest.json` | Digests and the freeze hash | Phase 2 |
| `run.py`, `scrub.py`, `judge.py`, `prompts/judge.md` | Arms, scrubbing, grading | Phase 2 |
| `analyse.py` | Section 7 measures exactly | Phase 2, frozen at the freeze |
| `RERUN.md` | Steps for a third party | Phase 2 |

## 10. Cost

Estimated from this repo's own measured runs, not from list prices alone:
- a written answer with Opus 5.6 at low effort cost $0.078 without skills, $0.51 with this repo's skills and $0.32
  to $0.43 with a pack (25 December, 50 reports each);
- a hands-on Harbor run with Opus 5.6 at medium effort cost about $1.48.

New written tasks carry more facts, so a factor of 1.25 is added.

Judge prices (29 December list prices; GPT-5.5 is $5 in and $30 out per million tokens, Gemini 3.1 Pro $2 and $12):
about $0.10 and $0.05 per graded answer.

### 10.1 Full run

| Step | Count | Estimate |
|:--|:--|--:|
| Collecting, task writing, rubric authoring, generator | about 160 tasks drafted | $70 |
| Validation: 3 answers × 2 judges per drafted task | about 960 gradings | $75 |
| Pilot: 10 tasks × 7 arms, graded | 70 runs | $63 |
| Written arms: 100 tasks × 7 arms × 2 attempts | 1,400 answers, about $3.05 per task per attempt across arms | $610 |
| Written grading: 2 judges | 1,400 answers × $0.15 | $210 |
| Claude sensitivity judge | 1,400 answers | $85 |
| Track C arms: 24 tasks × 7 arms × 2 attempts | 336 runs × $1.48 | $500 |
| Track C memo grading | 336 memos × $0.15 | $50 |
| **Total** | | **about $1,665** |
| Cap asked for, with 10% margin | | **$1,800** |

The optional practitioner spot-check is a fee, not model cost: about 60 answers at 10 minutes each is about 10
hours of a practitioner's time.

### 10.2 Screening variant (cheaper, exploratory)

All 7 arms, one attempt each, on a seeded third of the validated tasks: 34 written tasks and 8 track C tasks. Both
judges, no Claude judge. Authoring and validation are done for the full set anyway, so a later full run can reuse
them.

| Step | Estimate |
|:--|--:|
| Authoring and validation, full set | $145 |
| Pilot | $63 |
| Written arms: 34 tasks × 7 arms | $105 |
| Written grading | $36 |
| Track C: 8 tasks × 7 arms | $83 |
| **Total** | **about $432**, cap $480 |

- **What it shows.** Detectable gain on the written tracks is about 7 points (n = 34, σ_d = 0.15, one attempt).
  Track C is too small for any claim.
- **What it's for.** It can say "no difference shown" or "worth the full run". It can't support "better", and its
  results are labelled exploratory.
- **Reuse.** If the full run follows, the screening answers count as attempt 1 for their tasks. Nothing is paid for
  twice. The tasks were already frozen, so nothing was tuned on them.

## 11. Limits

- **Not independent.** The owner runs it and owns one arm. The firewalls (section 2) and the public freeze
  (section 5.4) reduce this but don't remove it. A third-party rerun is the only full answer.
- **Anthropic writer, other judges.** Every answer comes from one Claude model. The packs are Claude Code skills, so
  this is fair to them, but the result may not carry over to other models. The judges are LLMs. Their agreement and
  the optional practitioner check are reported, not assumed.
- **The pack rule is one rule.** Stars measure attention, not quality. Install counts are not published in one
  comparable place, so they are not used. The ten searches miss at least one popular pack (section 3.1). The scope
  test is a keyword count, and it can include an outbound-sales pack or miss a RevOps pack with a terse README. The snapshot shows every verdict, so anyone can apply a different
  rule.
- **No network.** Packs built around live tools are excluded or run without their tools. The result measures what
  a pack's text does, not its integrations.
- **Paraphrased questions.** The paraphrase keeps the problem but can lose context the original poster had.
- **Public cases may be known to the model.** That is the same for every arm.
- **Track C is small.** It can show only large effects.

## 12. What the owner approves

Nothing below runs without a yes in this session's own window.

1. **The pack rule and list** (section 3.1):
   - which version of the scope test to use (section 3.1);
   - whether to add a search for the gap that section 3.1 names;
   - and whether the named snapshot may be pushed to this public repo now, or only after the run, with the mapping
     still withheld.
2. **API keys.** OpenAI and Google API keys for the judges, which this machine does not have yet.
3. **Budget.** Either the screening variant (cap $480) or the full run (cap $1,800).
4. **Pushing.** Pushing this branch, and later the frozen commit, before the first paid arm run.
5. **Practitioners.** Whether to recruit them for the spot-check.

### 12.1 Decisions so far

- **29 December 2026, the owner in the planning session:** "Version 3, screening".
  - The scope test is version 3 (RevOps named at least 3 times).
  - The packs are the five in the private snapshot (sha256
    `e0836efbf18fe5e471822e5d487da77b3f44e3297e1cbaf3eb8ca9a2698a81fe`), with its two reserves.
  - The budget is the screening variant, capped at $480 for every step through to its analysis. A full run needs a
    new approval.
- **Still open:**
  - the judge keys;
  - pushing;
  - whether the named snapshot is public before the run;
  - practitioners;
  - whether to add a search for the gap that section 3.1 names. No search is added unless the owner asks before the
    freeze.

Phase 2 then runs in this order, with a stop after each step:
1. collect sources;
2. write tasks;
3. author rubrics;
4. build the generator;
5. screen;
6. validate;
7. freeze and push;
8. pilot;
9. run the main arms;
10. grade;
11. analyse;
12. publish.
