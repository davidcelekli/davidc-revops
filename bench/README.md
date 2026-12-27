# bench: a synthetic GTM benchmark for the revops skills

`bench/` tests every skill in this pack against simulated companies: 100 in all, 50 in the first two rounds and 50
more in cohort 3. The original 50 test the first twelve skills; cohort 3 tests the first 19. Skills added after cohort 3 are graded on open scenarios
(below), not yet in the simulated worlds. Each company is simulated
from `max(founding, 2022-01-01)` to the fixed as-of date 2026-11-30: org chart, reps who are hired, ramp and leave, accounts, contacts, deals with stage and close-date history, weekly pipeline snapshots, quotes,
contracts, invoices, an ARR bridge, health signals, contract documents, call notes, email threads and a
QBR draft. Known findings ("plants"), look-alikes that must stay quiet ("decoys"), hard cases and messy
data are written into each world on purpose. Each plant goes into an answer key when it is planted, so
expected values come from the world model and never from running a skill.

The pipeline is: **generate, export, audit, coverage, run skills, report, gate**. The gate fails when a
skill gets worse than the frozen baseline.

## The 26 original companies

The 24 tech companies added later are listed in [HELDOUT.md](HELDOUT.md); the 50 of cohort 3 have [their own section](#cohort-3-companies-51-to-100).

All names, people and domains are invented. Company domains are `<slug>.example`. CRM styles: `SF` and
`HS` follow the header and stage naming of the two most common CRM exports; `X` is custom naming.

| Company | What it sells | Archetype | Model | Motion | Era | Size (staff) | CRM | Currency | Founded | Events with traces |
|---|---|---|---|---|---|---|---|---|---|---|
| lumenquay | AI-native agent platform | plg_usage | usage | plg | ai_native | small (60) | HS | USD | 2023 | 2024 pricing change; 2026 product launch |
| vexarbor | AI-native legal copilot | hybrid_seat_usage | hybrid | hybrid | ai_native | small (140) | SF | USD | 2022 | 2025 layoff; 2025 pricing change |
| oddfathom | Developer tools | plg_freemium | subscription | plg | ai_native | micro (35) | HS | USD | 2021 | 2025 first AEs |
| thistlegrid | Cybersecurity | enterprise_saas | subscription | sales_led | scale_up | mid (900) | SF | USD, EUR, GBP | 2014 | 2024 acquisition; 2025 reorg |
| marrowstack | Mega-tech cloud division (2% sample) | mega_tech_sample | usage | hybrid | legacy | mega (40,000) | X | USD, EUR, JPY, GBP | 2004 | 2023 territory carve; 2026 product launch |
| ombrefield | Mega-tech productivity suite (sample) | mega_tech_sample | subscription | hybrid | legacy | mega (12,000) | SF | USD, JPY | 2009 | 2025 pricing change |
| harrowgate | Industrial machinery | legacy_hardware_service | hardware_service | sales_led | legacy | large (5,200) | X | EUR | 1961 | 2024 product launch |
| caskwell | Food distribution | legacy_transactional | transactional | sales_led | legacy | large (2,100) | X | USD | 1978 | 2025 ERP migration |
| brindlemoor | Commercial insurance carrier | broker_channel | subscription | sales_led | legacy | large (3,000) | SF | GBP | 1949 | 2023 channel reorg |
| pallisade | Commercial construction services | services_projects | services | sales_led | legacy | mid (650) | HS | AUD | 1992 | 2026 new segment |
| quenby | Managed IT services | services_retainer | services | sales_led | legacy | small (220) | HS | CAD | 2006 | 2024 acquisition |
| fernhollow | Marketing agency | services_projects | services | sales_led | scale_up | micro (28) | HS | USD | 2017 | 2025 lost client |
| stroudline | Vertical SaaS (dental) | smb_inside_sales | subscription | hybrid | scale_up | mid (310) | SF | USD | 2013 | 2024 add-on launch; 2024 billing push |
| tavishmere | Fintech payments API | usage_platform | usage | hybrid | scale_up | mid (480) | SF | USD, EUR | 2016 | 2025 minimum commits |
| kestrelane | Healthtech EHR integration | enterprise_saas | subscription | sales_led | scale_up | mid (260) | SF | USD | 2015 | 2026 new segment |
| glasswen | Climate and energy analytics | enterprise_saas | subscription | sales_led | scale_up | small (120) | HS | EUR | 2019 | 2025 layoff; 2025 pivot |
| dunmarrow | Telecom wholesale | legacy_usage_contracts | usage | sales_led | legacy | large (8,000) | X | GBP, EUR | 1987 | 2024 tariff restructure |
| ivorypike | Edtech | seasonal_edu | subscription | hybrid | scale_up | small (190) | HS | USD | 2012 | 2023 contract shift |
| sablecourt | HR and payroll | channel_saas | subscription | sales_led | scale_up | mid (700) | SF | USD, MXN | 2010 | 2025 partner overhaul |
| wrenhalt | Logistics marketplace | marketplace | transactional | plg | scale_up | mid (400) | X | EUR, PLN | 2018 | 2024 product launch |
| corbelite | Semiconductor equipment | legacy_hardware_service | hardware_service | sales_led | legacy | mid (1,500) | X | USD, JPY, KRW | 1983 | 2026 demand spike |
| nettlebank | Data infrastructure (open core) | usage_platform | usage | plg | scale_up | mid (330) | SF | USD | 2017 | 2025 licence change |
| plumeroot | Biotech lab software | enterprise_saas | subscription | sales_led | scale_up | micro (45) | HS | CHF | 2020 | 2026 stage rename |
| ashgrove | Robotics-as-a-service | hardware_usage_subscription | hybrid | sales_led | ai_native | small (90) | HS | USD | 2022 | 2025 contract shift |
| brushkettle | Prosumer design and whiteboard tool | plg_freemium | subscription | plg | scale_up | small (85) | HS | EUR | 2019 | 2025 product launch |
| slotmeadow | Scheduling and collaboration app | plg_freemium | subscription | plg | scale_up | mid (260) | SF | USD | 2016 | 2024 contract shift |

`bench/roster.json` is the source of this table: backstories, departments, org-chart layers, customer
profiles, messy-data kinds and the traces each event must leave. `bench/archetypes.json` holds the realism
bands per archetype (win rate, median cycle, median discount, gross churn, rep attainment spread, fiscal-Q4
share of bookings, ACV). `bench/fixtures/tiny/` is a hand-written three-account company (`tinmarsh`) for
fast tests.

## Cohort 3: companies 51 to 100

Fifty more companies, marked `"cohort": 3` in `roster.json`, take the benchmark beyond tech: farm inputs, hospital
devices, public tenders, schools, freight, energy, hotels, media, staffing, legal services, construction, pharma
services, marketplaces, API and AI vendors, data products and franchises. Each entry names the wiki segment pages it
stands for (`wiki_segments`) and the case and failure-mode pages whose situation it borrows (`wiki_cases`,
`wiki_failure_modes`); no name or figure comes from a real company. Entries with an `awkward` note are hard on
purpose: one rep, very long cycles, strong seasons, few closed deals, zero-decimal currencies, repeated acquisitions,
very large or very small deals.

Four more roster fields shape each world and can slice results: `org_shape` (18 shapes, with the chain of command, teams
and specialists in `org_chart`), `revops_maturity` (1 ad hoc to 5 optimised, with `maturity_notes`), `catalogue_kind`
(11 kinds of price list, items in `catalogue`) and `customer_base`. Maturity decides how complete the CRM is: loss
reasons, next steps, skipped stages, passed close dates, silent deals, unlogged approvals, duplicate accounts, missed
forecast calls, undefined fields and the number of messy kinds. [gen/cohort3.py](gen/cohort3.py) holds the rates;
records a plant or decoy uses keep their planted state. `top_customer_share` gives two companies a customer above 40% of
recurring revenue.

What the generator does only for this cohort: yen and won amounts carry no fractions, exchange rates keep six
significant digits, Danish and Indian customers are billed in their own currency, and a team may have one rep.
Seven archetypes are new. The ACV band is stated in dollar-sized units, so for a home currency in
`acv_unit_scale` (`archetypes.json`) the audit scales the band. `coverage.py` reports wiki segments, currencies,
fiscal-year starts and these fields in a separate breadth section. [gen/ext/README.md](gen/ext/README.md) describes this cohort's extra inputs.

To rebuild only this cohort, pass its slugs; `export_all.py` without `--world` rewrites every company's data:

```sh
slugs=$(python3 -c "import json; print(' '.join(c['slug'] for c in json.load(open('bench/roster.json'))['companies'] if c.get('cohort') == 3))")
python3 bench/gen/world.py $(for s in $(echo $slugs); do echo --only $s; done)
python3 bench/gen/export_all.py $(for s in $(echo $slugs); do echo --world bench/worlds/$s/world.json; done)
```

Cohort 3 rebuilds byte for byte. The original 50 do too, with two exceptions, both left as they were so that old and
new runs stay comparable: their world files name six skills by their old names, and their signed sample quotes were made
by the CPQ version of the day.

## How to run

Everything is Python 3.10 standard library (Node 22 built-ins render PDF and DOCX documents). Run from the
repository root. Every step is deterministic: the same command twice writes byte-identical files.

```sh
# 1. Generate the worlds: bench/worlds/<slug>/world.json
python3 bench/gen/world.py --all                 # or --only <slug>

# 2. Export each skill's inputs and the answer keys:
#    bench/data/<slug>/<skill>/..., bench/data/<slug>/manifest.json, bench/keys/<slug>.json
python3 bench/gen/export_all.py

# 3. Audit the data before any skill runs: bench/reports/audit/AUDIT.md + audit.json
python3 bench/audit_world.py                     # exit 1 on any hard failure
python3 bench/audit_world.py --slug lumenquay --skip-determinism   # quick look at one company

# 4. Check coverage: bench/reports/coverage/COVERAGE.md + coverage.json
python3 bench/coverage.py                        # exit 1 naming each short cell

# 5-7. Run the skills, grade with gradia, gate against the baseline
bench/gate.sh <run_id>                           # run_skills.py -> make_cases.py -> report.py -> gate.py
BENCH_FREEZE=1 bench/gate.sh <run_id>            # freeze this run as the baseline instead
```

The full run of 100 companies takes about three hours on an 8-core laptop, most of it grading. To freeze a run that
has already been graded, pass its report: `python3 bench/report.py --cases <cases> --slot baseline --from-report
bench/reports/<id>`.

Steps 5 to 7 one at a time: `python3 bench/run_skills.py --run-id <id>` writes
`bench/out/<id>/<slug>/<skill>/<run>/`; `python3 bench/make_cases.py --run-dir bench/out/<id>` shards the
key checks into gradia datasets; `python3 bench/report.py --cases bench/out/<id>/cases --slot candidate`
writes `bench/reports/<id>/REPORT.md` and `scorecard.json`; `python3 bench/gate.py --report
bench/reports/<id>` passes or fails the run. Don't run the skills or the gate on data whose audit failed.

### The regression ratchet in CI

Every pull request runs all skills on nine worlds (ashgrove, voltumi, tradozzle, shiftaloe, scaffoldine, byrovand,
mopsworth, spotvelde, synthellor), one CI job each. The jobs grade with `bench/adapter.py` alone, so they don't need
Gradia. Together the nine worlds cover all 1,042 skill and finding pairs; the last four were chosen as the fewest worlds
that cover the 18 pairs the first five miss. `bench/ratchet.json` records, for each of the 100 worlds, the number of gated checks
per skill and the ids of the checks that fail in the frozen baseline. `python3 bench/ratchet.py check --run-dir
bench/out/<id>` exits 1 when any of these happen:

- a check that passed in the baseline fails;
- a listed failure now passes but the list wasn't updated;
- a skill has fewer checks than recorded.

When a change fixes a listed failure, run `python3 bench/ratchet.py record --run-dir bench/out/<id>` and commit the
smaller file. The list only shrinks. The ratchet is a sample: the full gate above still decides a change.

To run the same check on all 100 worlds without a laptop, start the `ratchet all worlds` workflow
([ratchet-all.yml](../.github/workflows/ratchet-all.yml)) from the Actions tab. It runs one job per world in
`bench/ratchet.json` on GitHub's runners and fails if any world fails. It answers whether anything regressed; the
planted-finding recall, decoy and scorecard figures still need the full gate.

### Wiki search recall in CI

`bench/wiki_search_recall.py` asks `wiki_query.py search` each of the 106 practitioner questions in
`fixtures/wiki-practitioner-questions.json`, as written, and records where each page the answer needs lands in the
first 10 results. It calls no model service and gives the same result on every run. It measures the search an agent starts
from; `bench/wiki_questions.py` still scores an agent's own trace.

The search ranks pages with BM25F, standard library only. It scores a page's title, synonyms and metric ID, its tags,
its description and metric hint, the link text and glossary terms other pages use for it, its headings and its body
text, plus half the score of its best section. Words pass through a small stemmer
with a table of irregular verbs (won, sold, paid). An exact name or ID still ranks first, and the top five pages pass
a share of their score to pages they have a typed edge with, so a failure mode's metric can be found alongside it.
The ranking doesn't depend on `--limit`, so the first five results are the first five of ten.

Since the hybrid change, half of each page's final score comes from meaning rather than shared words. Each page's card
(title, type, description, tags) and each `## ` section, prefixed with the page title and heading, gets a vector from
a static word-vector table (`scripts/wiki_vectors.bin`, potion-base-4M by Minish Lab, MIT, rows rounded to bytes,
4.1 MB). A page's closeness is its best chunk's cosine with the question, scaled 0 to 1 across pages, and is added to
the BM25F score as a share of the top one. `scripts/wiki_embed.py` reads the table in pure Python: its tokeniser gives
the same word pieces as the model's own on every question and chunk, and its vectors have a cosine of at least
0.99997 with model2vec's. The meaning score only re-ranks a question that shares a word with the wiki, and search
falls back to BM25F alone if the table is missing.

The weight (0.5) and the model were chosen on the four tuning folds of the main set and on file size, from three
static tables (2M, 4M, 8M) and two others (potion-retrieval-32M, bge-small-en-v1.5); every combination at 0.5 beat
BM25F on every set. Rank fusion (the reciprocal-rank method, weighted 0.8 to meaning) scored below BM25F alone on
the main set. The hybrid baselines were recorded with `--allow-loss`: in the first 10, the main set gains 16 pages
and loses 6, the second held-out set gains 4 and loses 1, and the first held-out set gains 1.

After the meaning score, a page that one of the four best results links to in its text gains a little: 0.05 times
that result's score times the page's own score, both as shares of the top score. A linked page with no score of its
own gains nothing, so the boost only reorders pages the question already matches. The two settings (four results,
0.05) were chosen on the main set: the highest top-5 recall, then top 10, from one to five results and weights from
0.05 to 0.8. Held-out totals were printed beside each setting but did not decide it. Adding backlinks as well lost pages
on most sets, and a boost not scaled by the page's own score did worse on the main set. Two other ideas were tried and left out:
scoring case studies, roles and stages lower (the main set gained, both held-out sets lost pages in the first 10),
and moving the question's vector towards its top results (no gain on the main set). These baselines were recorded
with `--allow-loss`: in the first 10, the main set gains 15 pages (some through its corrected page lists) and loses
one (a forecast-conversion metric that moved from 10th to 11th), the second held-out set gains 3 and loses 1, and the
first held-out set gains 1.

Each page also has practitioner phrasings: questions it answers, written by a language model that read only that
page, with no question set or search code (`references/wiki/search-aids.json`, 2,792 questions over 349 pages). Each
phrasing gets a word vector, and a page's closeness becomes 0.75 times its best chunk's cosine plus 0.25 times its
best phrasing's. The share was chosen on the main set (highest top 5, then top 10, from 0.15 to 0.7); held-out totals
were printed beside each share but did not decide it. Indexed as a keyword field instead, the same phrasings gained
nothing on a question set written with no wiki access, so they were left out of BM25F. These baselines were recorded
with `--allow-loss`: in the first 10, the main set gains 3 pages and loses 3, the second held-out set gains 1 and
loses 1, and the first held-out set is unchanged; in the first 5, the main set gains 5 pages and each held-out set 2.
Regenerate a page's phrasings when the page changes.

Tuning stopped there: after the phrasings, five more approaches were measured, and none raised main-set top 5 by
3 points (beyond the one to three pages that move between runs) without lowering a held-out set or the 60 questions
written with no wiki access. Figures are top 5 / top 10 on the main set, against 69.0% / 80.7%.

| Approach | Best main-set result | Why it was left out |
| --- | --- | --- |
| Second batch of phrasings (2,816 more, situation-style, written blind) | 70.6% / 80.2% (mean of the 3 closest) | the first held-out set lost a page in the first 5; other ways of combining were flat |
| Expanding the question with words from the top results (RM3-style, 16 settings) | 68.4% / 80.7% | no setting beat the current search |
| Mixing each page's title vector into its section vectors, and a small card bonus | 70.1% / 80.7% | +1.1 points; the first held-out set lost a page in the first 10 |
| Re-ranking the top 20 with a small cross-encoder (ms-marco-MiniLM-L-6) | 68.4% / 79.7% | re-ranking alone fell to 52.4% / 71.7% |
| Re-ranking the top 20 with bge-reranker-base | 68.4% / 81.3% | re-ranking alone fell to 49.2% / 70.6%; about 20 s a search on a laptop CPU |

Both cross-encoders were trained on web search, where a short query shares words with its answer; the main set's
questions describe a situation and ask what to check, and the rerankers prefer pages that echo the situation over
the page that answers it. A learned weighting of the existing signals was not tried, because two approaches in a
row had missed the bar. Against the blind reviewer's page lists, the current search finds about two thirds of the
pages in the first 5, so the main set's 90% target would need search that reasons about what a question needs.

### Rewrites and choosing from 20

The step that worked sits with the agent, not inside the search. The agent rewrites the question into two or three
searches that name what it is about (the metric, process, failure mode or template), passes them as
`search "<question>" --also "<rewrite>" --limit 20`, and then reads the 20 result cards and picks the pages that carry
the answer. `--also` merges the lists: each is scaled by its top score and summed, with the question as written
counted twice. With no `--also` the ranking is unchanged, so the baselines above still gate it. The default `--limit`
stays 8; the skill instructions ask for 20.

Every model step was blind to the labels. The rewrites (in `fixtures/wiki-search-rewrites.json`) came from a model
that saw only the questions and the wiki's page titles; the picks came from separate agents, each working in its own
folder, that saw only each question and its 20 cards (title, type, trimmed description). Figures are top 5 / top 10:

| Step | Main set | First held-out set | Second held-out set | 60 questions written with no wiki access |
| --- | --- | --- | --- | --- |
| Plain search | 69.0% / 80.7% | 92.8% / 97.1% | 89.2% / 95.2% | 76.0% / 90.4% |
| Rewrites written without the title list | 77.0% / 87.2% | 95.7% / 100% | 92.8% / 98.8% | 82.2% / 93.2% |
| Rewrites with the title list (`report --rewrites`) | 77.5% / 89.3% | 95.7% / 97.1% | 96.4% / 100% | 85.6% / 93.8% |
| Plain search, agent picks 5 of 20 | 79.7% | 94.2% | 97.6% | not run |
| **Rewrites, then agent picks 5 of 20** | **84.5%** | **97.1%** | **100%** | **90.4%** |

Two caveats. First, the weight of two for the question as written was fixed before the combined run was scored; an
earlier run at weight three, a value picked after seeing the rewrite results, gave 85.0%, 98.6%, 100% and 92.5% for
the combined step, so the choice moves the result by about a point. Merging by rank (reciprocal rank fusion) instead
of by scaled score reached only about 72% on the main set. Second, the picks are model output and vary from run to
run; only the rewrite step is reproducible here (`python3 bench/wiki_search_recall.py report --rewrites`).

A second label check gave the same picture. A judge who saw no search results read the 75 pages on which the first
labels and the blind reviewer's disagreed, and marked 38 needed, 34 only useful and 3 not needed. Taking the needed
ones as labels adds 36 pages to the main set and drops 16. The fixture is not changed by this; on those labels the
plain search finds 71.0% in the first 5, rewrites 81.2% and rewrites then picks 89.4%.

Ten page lists in the main set were corrected after a blind review. A fresh agent, without the labels or any
search output, chose the pages each question needs; its disagreements were then checked against the page text.
Pages that don't cover the question were dropped or replaced (for example, a quote-exception metric listed for a
volume-bracket pricing question), and pages that state the answer were added (the marketing ROI page, which
contrasts attribution with holdout tests, for two marketing questions, and the page that separates account fit
from intent for a fit-versus-intent question). Three of the ten changes add a page to a list the reviewer found
defensible; case-study pages the reviewer suggested were not added. The main set now lists 187 pages. Against
the reviewer's own page lists, the search with the link boost found 67.0% in the first 5, so wrong labels explain only part of the
gap to the held-out sets.

| Question set | Search | Pages in the first 5 | Pages in the first 10 | Questions with every page in the first 10 | MRR |
| --- | --- | --- | --- | --- | --- |
| Main set, first labels (106 questions, 186 pages) | old (titles, tags, descriptions) | 41 (22.0%) | 57 (30.6%) | 15 | 0.200 |
| | BM25F | 101 (54.3%) | 127 (68.3%) | 55 | 0.510 |
| | hybrid | 110 (59.1%) | 137 (73.7%) | 62 | 0.565 |
| Main set, corrected labels (106 questions, 187 pages) | hybrid | 117 (62.6%) | 144 (77.0%) | 67 | 0.585 |
| | hybrid + links | 124 (66.3%) | 151 (80.7%) | 75 | 0.591 |
| | + phrasings | 129 (69.0%) | 151 (80.7%) | 75 | 0.617 |
| Held out (45 questions, 69 pages) | old | 43 (62.3%) | 50 (72.5%) | 29 | 0.635 |
| | BM25F | 60 (87.0%) | 65 (94.2%) | 41 | 0.809 |
| | hybrid | 60 (87.0%) | 66 (95.7%) | 42 | 0.820 |
| | hybrid + links | 62 (89.9%) | 67 (97.1%) | 43 | 0.863 |
| | + phrasings | 64 (92.8%) | 67 (97.1%) | 43 | 0.860 |
| Second held-out set (50 questions, 83 pages) | BM25F | 64 (77.1%) | 74 (89.2%) | 41 | 0.789 |
| | hybrid | 70 (84.3%) | 77 (92.8%) | 44 | 0.820 |
| | hybrid + links | 72 (86.7%) | 79 (95.2%) | 46 | 0.847 |
| | + phrasings | 74 (89.2%) | 79 (95.2%) | 46 | 0.852 |

The main set was used to tune the search. A separate agent wrote the 45 held-out questions in
`fixtures/wiki-search-holdout-questions.json` before the new search was written, without seeing any search code.
Their totals were printed while the search was built, but the questions and their misses were not read, and no change
was made because of them. They are easier for any search than the main set,
since they use more of the wiki's own words, so compare each set only with its own old figure. A fixed fifth of the main set
(the ids whose SHA-1 is 0 mod 5, 21 questions) was kept out of the miss lists used for tuning, though three of its
questions showed up in ratchet output: 35.9% in the first 5 and 51.3% in the first 10, against 25.6% and 35.9% before.
Across the five such folds, top-10 recall runs from 51% to 79%, so one fold of about 20 questions is noisy. The main set's questions describe a situation and ask what to
check, often with no words in common with the page that answers them, which is why its recall stays lower.

The second held-out set, `fixtures/wiki-search-holdout2-questions.json`, was written later by another fresh agent
that saw only a copy of the wiki pages, and a second agent checked its labels (one page list was corrected). It is
gated by `check --holdout2`.

The bench tests run `check` on all three sets (`check --holdout` and `check --holdout2` for the held-out ones) on
every pull request. It fails when
a page the baseline found is lost, or a baseline question is removed. Questions added later are reported, not gated.
After an intended change, `record` writes the new baseline, and it refuses to drop a found page unless `--allow-loss`
is given. The BM25F baseline was recorded with `--allow-loss`. It loses 10 pages the old search found: 8 matched on a
short description or tag that now ranks below longer pages sharing more words, and 2 came through the old rule that
kept the last slots for graph neighbours. It finds 80 pages the old search missed.

### Outlier companies: a separate, ungraded run

`bench/outliers/` holds 25 more invented companies chosen for awkward shapes: five deals, one rep, nothing won,
nothing lost, 6,000 deals in six currencies, and exports in the Salesforce, HubSpot, Dynamics and Close layouts.
It writes their files and runs nine skill commands on each:

```sh
python3 bench/outliers/run_outliers.py --work /tmp/revops-outliers                   # all 25, a few minutes
python3 bench/outliers/run_outliers.py --work /tmp/revops-outliers --slugs drywell   # one company
```

It fails on a crash, on NaN or Infinity in a JSON file, and where the forecast, win-loss or stage-conversion skill
counts deals, or adds up the quarter's open pipeline, differently from the file. It does not grade findings and is
not part of the results in `RESULTS.md`. Some `quirks` in its `roster.json`, such as
`hipaa_baa_gate`, only describe the company; the generator acts on the ones about size, dates, columns and encoding. `bench/tests/test_c_outliers.py` runs eight of the companies on every change.

### Open scenarios for the newer skills

Generate the small public cohort in a fresh directory. Each scenario changes a documented business fact
and fixes the snapshot date. The generator validates the keys and writes them separately from the inputs.

```sh
scratch=$(mktemp -d)
python3 -m bench.gen.open_cases --out "$scratch/fixtures"
python3 bench/run_skills.py --run-id open --data "$scratch/fixtures/data" --keys "$scratch/fixtures/keys" \
  --out "$scratch/runs" --skills lead-lifecycle,quota-capacity,billing-collections,onboarding-support,marketing-performance,win-loss,complete-audit,deal-inspection,partner-deals,outbound-compliance,account-plays,feedback-themes
python3 bench/make_cases.py --run-dir "$scratch/runs/open"
python3 bench/report.py --cases "$scratch/runs/open/cases" --slot candidate \
  --baselines "$scratch/baselines" --out "$scratch/report"
```

| Scenario | Comparison |
|---|---|
| Marketplace seller lead | Saturday auto-acknowledgment versus a human reply Monday inside business hours |
| One-rep industrial distributor | 60% and 100% capacity, with the same auto-renewal excluded from both |
| Metered token API | Same usage in two months, one past the billing deadline and one still within it, with a zero prepaid commitment and distinct rates |
| Hospital device support | Same automated acknowledgment, with a human response on either side of an eight-hour SLA |
| Partner-led education sale | Attribution corrected on creation day versus reassigned ten days later, with localized CRM timestamps |
| Regional public procurement | Price versus budget at Discovery, alongside uncertainty for five closed deals |
| Implementation services audit | Early concessions versus sharing a rate card, plus a five-finding ranking, action owner and proof metric |
| Commit deals and wins (deal inspection) | A commit deal whose signer is confirmed in the buyer's own words versus one resting on the rep's note; a win on a verbal yes versus a countersigned order form; a reading whose quote isn't in the evidence |
| Partner channel (partner deals) | Credit and discount on a registration that expired before close; a second partner registering the same account later versus the first; partner-sourced credit with no registration versus credit fully backed |
| Outbound send (outbound compliance) | Canadian implied consent from an inquiry outside six months versus inside; a UK sole trader on a bought list versus a UK corporate address; an address on the suppression list |
| Account book (account plays) | A red-health account with low seat use takes protect, not expand; a hand-raise and usage over the threshold start expand plays; intent alone and a renewal hold start none |
| Customer feedback (feedback themes) | Four accounts asking once each outrank one account asking six times, and the one loud account is flagged; a request already on a higher plan and one already shipped versus a real gap; a product-fit loss that names the theme versus a price loss |

The audit scenarios supply interview judgments and maturity levels. They verify routing to cited findings,
ranking, scoring coverage and action packaging. [Recommendation review](AUDIT-EVAL.md) describes an independent
evaluation starting from raw evidence. Keep the public scenarios reproducible and keep future held-out cases separate.

The CI smoke runs these same keys on ordinary exports and exports with reversed rows and columns, a BOM,
CRLF and quoted fields. It uses the repository's adapter on both runs. The optional Gradia command above scores
the supplied outputs. The large regrade compares the separate frozen cohort with its own baseline.

Use the output contract when choosing a check. In billing's sparse usage report, verify an exact reconciliation
with the `Billed` verdict and matching billable and invoiced values. The summary carries the numeric zero
shortfall. Use the row-level shortfall field to grade an exception and retain evidence that the row was assessed.

### What the audit checks

`audit_world.py` fails hard on any of these:

- **Consistency:** the world validates against `schema/world.v1.json` and its foreign keys resolve.
  Dates are ordered (created, then each stage, then close; ordered stage history; unbroken close-date
  and field-change chains). Stored snapshots equal the world replayed to each snapshot date. Recurring
  invoices, net of credit notes, match the contract rate month by month, allowing for amendments, uplift
  and free months. The ARR bridge foots month to month and equals the active contracts at each month end.
  Line items follow the price book. cpq total plants equal price-book arithmetic. Every document's ground
  truth equals its own blocks and its contract, and the exported `ground_truth/<id>.json` equals the world.
- **Exports and keys:** every row of an export traces to a world entity. Files the export manifest
  declares are checked on their trace column. The key validates, its `world_fingerprint` equals the
  world's sha256, every plant it grades exists, and every record id it names appears in the exports.
- **Event traces:** every roster event is in the world with its traces, and every record a trace names
  exists and is dated in the event's window. These kinds have their own detector: pricing change and
  tariff restructure (a list-price step on the date), layoff (departures, with each traced record still
  owned by a leaver or reassigned within 30 days), acquisition (acquired accounts plus near-duplicates),
  reorg, territory carve, channel reorg and partner overhaul (new territories or owner changes), product
  launch, add-on launch and minimum commits when the event names a SKU (never sold before the date),
  stage rename (stage valid-from/to), lost client (a churn), licence change (churn spike), demand spike
  (creation spike) and first AEs (no earlier AE hires). ERP migration, new segment, pivot, billing push
  and contract shift only get the generic record-and-date check.
- **Realism:** each band in `archetypes.json` fails outside the band and warns within 10% of an edge.
  Below a minimum sample (for example fewer than 30 closed deals) it warns instead of judging.
- **Privacy:** see below.
- **Determinism:** `python3 bench/gen/world.py --only <slug> --out <tmp>` runs twice. Both outputs must
  be byte-identical and equal to the committed world. `--gen-cmd` changes the command;
  `--skip-determinism` skips this check.

A break that shares a record with a registered plant of the matching kind is reported as `planted`, not
failed. The rules are in `EXEMPT` at the top of the script; one example is a duplicate invoice planted for
deal-desk.

## When coverage is short

`coverage.py` reads the keys and counts plants per skill and finding type. It checks the minimums from
the design: 8 plants across 6 companies, 3 per motion and per era, one decoy per two plants, 2 decoys per
company per skill, 3 per messy kind, 6 hard cases per skill, the doc-format, call-notes input,
cpq-status and claim-verdict minimums, and a dashboard per company per source skill. Each short cell is
printed with up to three companies that could host the missing plant: they match the slice, are allowed
by the host rules, and carry the fewest plants of that kind so far.

To fix a short cell:

1. Plant plans live in `bench/plants/<slug>.json`. `bench/gen/plan_plants.py` writes them (one entry per
   finding type per company, plus company-specific hard cases). Add or change the entry for a suggested
   company in `plan_for()` there and rerun `python3 bench/gen/plan_plants.py`. The planters in
   `bench/gen/plants.py` carry out each entry. If no company fits, add one to `bench/roster.json`.
2. Regenerate that company (`python3 bench/gen/world.py --only <slug>`), re-export it
   (`python3 bench/gen/export_all.py`), then run the audit and coverage again. A planter that cannot fit a
   company's data writes a skip to `bench/worlds/<slug>/generation_log.json` instead of planting a weak
   case. Look there when a planned entry does not show up in the key.
3. Never hand-edit `bench/worlds/`, `bench/data/` or `bench/keys/`; they are regenerated outputs.

Some cells cannot exist for an archetype. cp1252 exports, for example, are planted only at the four
companies whose roster messy kinds include cp1252, so a hybrid or ai_native cp1252 cell is impossible.
Those go in `bench/coverage_exemptions.json` with a reason. `cells` entries lower a minimum; `hosts`
entries keep unsuitable companies out of the suggestions. Coverage lists any exemption that matches no
cell, so stale entries get noticed.

## Key changes

Changes to what a key expects, with the reason. Each is made in `bench/gen`, never by hand in `bench/keys`.

- **2026-12-24, feedback themes in the audit interviews.** The two failure modes added with the feedback
  themes skill (feature requests ranked by mentions; gated or shipped features logged as gaps) are planted
  as late modes in `bench/gen/ext/service_catalog.py`, heard at SUP-Q11: eight cohort-3 companies show one
  and four give the look-alike. No other company's plan changes. In the eight, the extra finding moves the
  later ranks down by one, and where it ties another finding or makes a fourth quick fix, the rank or
  30-day-window check that is no longer certain is dropped (gridovar 3, mainfrost 2, otavelle 1, podrelle 3).
  All other checks are unchanged.

- **2026-12-11, open win/loss stage-fit locator.** The public fixture encodes the Price-before-Proposal
  and Budget-in-Discovery rule from the win/loss method and the wiki's sales-stage truth criteria.
  The locator uses the CSV enum `does not fit` for that mismatch. The expected outcome is unchanged.

- **2026-12-11, territories `capacity_gap`.** The planter (`tr_capacity_gap` in `bench/gen/plants.py`) measured
  steady-state attainment over every active rep with more than 400 days' tenure. That let in reps who were
  still ramping during the trailing 12 months. The wiki says to "include only sellers fully ramped and in seat
  for the whole period" (`metrics/quota-attainment.md`, after Kellogg's ramped rep equivalents), so the base
  is now reps hired at least 365 + 189 days (one year plus the 6.2-month ramp) before as-of. When no rep
  qualifies, the planter skips: `metrics/capacity-coverage.md` builds capacity on ramped sellers' median
  attainment and gives no fallback. Before the change, a company with none fell back to 100% attainment.
  Regenerated: caskwell, cindermoss, drosswick, fernhollow, lindqvarr, nettlebank, ombrefield, orrinvale,
  ostravane, pallisade, stroudline, tarnwick, tavishmere, vantorel, vexarbor. Only the next-fiscal-year
  target row and the plant changed in their worlds. orrinvale no longer has a `capacity_gap` plant, because
  no rep was ramped for the whole year. Coverage still has no short cell. The `world_fingerprint` changed in
  each of the 15 keys.

- **2026-12-11, data-audit `stale_deal` decoy.** The decoy planter (`da_stale_decoy` in `bench/gen/plants.py`)
  checked only that the deal was young in its stage, so it could pick a deal open for 380 days. The wiki calls
  a deal aged when it is "older than twice the usual sales cycle" (`failure-modes/stale-pipeline.md`, after
  Salesloft; `templates/validation-rule-catalogue.md` OPP-R02 uses the median cycle), and data-audit now
  flags whole-deal age at 2x the median won cycle (`won_cycle_multiple`). `_da_not_aged` therefore also needs
  the decoy's age, after any backdating, under 0.8 x 2 x the median won cycle. Where that cap is 66 days or
  less, the 60-day floor drops to half the cap. Regenerated: glasswen, lindqvarr, lumenquay, marrowstack,
  ombrefield, pellmora, plumeroot, vantorel, wrenhalt. In 8 of them `DA-stale_deal-02` grades a different
  deal; pellmora keeps its deal, no longer backdated. Later plants then took different deals for deal-journeys
  `long_silence` (and wrenhalt `stage_stall-01`) in seven of them. No planter skipped, audit has no hard
  failure, and coverage has no short cell. The `world_fingerprint` changed in each of the 9 keys.

- **2026-12-16, cohort 3 (round 3).** Corrections made to the new companies' keys while the round ran. Each was an error
  in the key, found by checking a miss against the wiki, the document or the arithmetic:
  - *CPQ legal approval.* Quotes whose use case promises something ("guaranteed", "risk-free") and quotes with customer
    wording need a Legal approval. 264 CPQ misses in the blind run came from keys without that step. 33 checks on it were added.
  - *CPQ rounding.* A discount is measured before the price is rounded to the cent: 23.88% became 23.89% and 22.35%
    became 22.36%.
  - *CPQ zero price.* A metered price of 0.00 in yen and won companies is now a real price in the home currency.
  - *CPQ wording checks* read the warnings list instead of the whole file, which also repeats the original text.
  - *Missing analyses.* The complete audit may call a skill by its plain name ("stage conversion", "deal journeys").
  - *Contacts touched.* A contact who only received email is "touched", not "engaged" (wiki: engaged contacts per
    opportunity). Five checks at each of the original 50 read the new column; their expected values are unchanged.

## What is Gradia and what is ours

- **[Gradia](https://www.gradiahq.com)** is an independent AI research lab working on evaluator reliability and reproducible
  evidence. Its evaluation harness grades this benchmark, checked out as `gradia-main` next to this repository
  (`report.py --gradia DIR` or `GRADIA_HOME` points elsewhere).
  Gradia is proprietary and used with permission, so nothing is copied from it and nothing is written inside it. The bench calls
  two of its files by path: `gradia/agent_eval.py` (it runs each case through `bench/adapter.py:grade`)
  and `gradia/evaluation_checks.py` (it scores candidate against baseline). It is used only in steps 5
  to 7.
- **Ours** (MIT, like the rest of the pack) is everything under `bench/`: the schema, roster, archetypes,
  generator, exporters, keys, audit, coverage, harness, adapter, report and gate.

## Privacy

- Every company, person, product and customer is invented. Names are built from syllables, and the
  audit checks them against a blocklist of real brand names.
- Every domain is `*.example`. The only exception is contact and prospect addresses on generic free-mail
  providers (`gmail.com`, `outlook.com`, `yahoo.com`), which the ICP and data-audit free-mail checks need.
  Their local part must be built from that contact's own fictional name.
- The audit fails on any other real-looking domain or e-mail address, on secret-like strings (API keys,
  tokens, private keys, high-entropy blobs) and on a short list of forbidden internal project names (kept
  ROT13-encoded in the script so the names never appear in the repository).
- Nothing in the bench calls the network.
