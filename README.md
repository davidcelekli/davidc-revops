# RevOps skills

Agent skills, a sourced RevOps wiki, and an end-to-end audit for diagnosing GTM problems and recommending
measurable fixes. Use a specialist skill to answer one operating question, or run the complete audit to trace
problems across marketing, sales, contract to cash, delivery, and renewal. The wiki includes patterns for
subscription, usage-based, services, partner, marketplace, and transactional businesses.

Skills use exports you already have and show the evidence behind their recommendations. The audit also uses
interviews to resolve evidence gaps. Call notes can apply explicitly approved changes to Salesforce, HubSpot,
or a CSV import file with `--execute` after writing a rollback file. The other skills are read-only.

[Read the RevOps wiki](https://davidcelekli.com/wiki/) · [Run the complete audit](skills/revops-complete-audit/SKILL.md) ·
[Do the skills help?](bench/skills-ab/README.md) · [Compared with other packs](https://davidcelekli.com/benchmark)

| Skill | Question it answers | Status |
|---|---|---|
| [`revops-icp-scoring`](skills/revops-icp-scoring/SKILL.md) | Who are our best customers, and which prospects look like them? | ready |
| [`revops-deal-desk`](skills/revops-deal-desk/SKILL.md) | Are deals priced and approved by the rules, where is margin leaking, does billing match bookings? | ready |
| [`revops-partner-deals`](skills/revops-partner-deals/SKILL.md) | Is every partner-credited deal and partner discount backed by an approved, active registration, which registrations conflict, and do marketplace offers and bookings reconcile? | ready |
| [`revops-territories`](skills/revops-territories/SKILL.md) | Which segmentation fits, are territories balanced, what's the smallest fair set of moves? | ready |
| [`revops-pipeline-health-forecast`](skills/revops-pipeline-health-forecast/SKILL.md) | Is there enough real pipeline, which deals are at risk, and what will close? | ready |
| [`revops-deal-inspection`](skills/revops-deal-inspection/SKILL.md) | Does each open deal's written evidence, in the buyer's own words, support its stage and forecast category, and how did commit move since the last call? | ready |
| [`revops-crm-data-audit`](skills/revops-crm-data-audit/SKILL.md) | How trustworthy is the CRM, and what fixes come first? | ready |
| [`revops-dashboards`](skills/revops-dashboards/SKILL.md) | How do we show it: KPIs against target and the charts that explain them, as one readable page? | ready |
| [`revops-cpq`](skills/revops-cpq/SKILL.md) | What does this quote cost, does any discount need approval, and can we produce and sign the order form? | ready |
| [`revops-contract-extract`](skills/revops-contract-extract/SKILL.md) | What does the signed paper actually say: prices, term, renewal, notice and payment terms, with page citations? | ready |
| [`revops-call-notes-to-crm`](skills/revops-call-notes-to-crm/SKILL.md) | What did the call change: which CRM fields are missing or out of date, each with the sentence it came from? | ready |
| [`revops-account-plays`](skills/revops-account-plays/SKILL.md) | Which play should each account in a book get this week (protect, expand or new-logo), why, with whom, and what blocks it? | ready |
| [`revops-renewals`](skills/revops-renewals/SKILL.md) | Which renewals and notice deadlines are coming, where is uplift owed or capped, which accounts are at risk, how is retention trending? | ready |
| [`revops-feedback-themes`](skills/revops-feedback-themes/SKILL.md) | Which customer requests have the most accounts and ARR behind them, which are already on a higher plan or already shipped, and which tie to lost deals and renewals due soon? | ready |
| [`revops-stage-conversion`](skills/revops-stage-conversion/SKILL.md) | How do deals really move: where they stall or die, conversion by deal type, and how contacts, touchpoints and gaps between them relate to winning? | ready |
| [`revops-board-deck-check`](skills/revops-board-deck-check/SKILL.md) | Is every number in this QBR or board deck true, and can we build one where every number traces to the data? | ready |
| [`revops-outbound-compliance`](skills/revops-outbound-compliance/SKILL.md) | Before an outbound send: does each contact have a consent basis their country accepts, are opt-outs honoured in time, do templates and sending domains meet the rules, and does it avoid accounts someone else owns? Not legal advice. | ready |
| [`revops-lead-lifecycle`](skills/revops-lead-lifecycle/SKILL.md) | How fast are leads answered in business hours, which are unassigned or misrouted, and do MQLs get accepted and handed off? | ready |
| [`revops-quota-capacity`](skills/revops-quota-capacity/SKILL.md) | Can the team we have (and plan to hire) deliver the target, are quotas fair, and does the comp plan pay for the right things? Mid-year: has an assumption broken enough to re-forecast, and did a plan change follow each country's rules? | ready |
| [`revops-billing-collections`](skills/revops-billing-collections/SKILL.md) | Is everything we sold invoiced and collected: AR ageing, DSO, unchased overdue invoices, unbilled usage, billed vs scheduled? | ready |
| [`revops-onboarding-support`](skills/revops-onboarding-support/SKILL.md) | Was every won deal provisioned and onboarded to first value, are handoffs complete, and are support response targets met? | ready |
| [`revops-marketing-performance`](skills/revops-marketing-performance/SKILL.md) | Which channels bring pipeline that wins, how much is sourced vs influenced, and what is CAC payback by segment? | ready |
| [`revops-win-loss`](skills/revops-win-loss/SKILL.md) | Why do we win and lose: are loss reasons usable, how do we do against each competitor, where and why do deals die, are battlecards current, and which lost deals are due a second look? | ready |
| [`revops-complete-audit`](skills/revops-complete-audit/SKILL.md) | How healthy is the whole revenue engine against the wiki, from first touch to renewal, using the skills above as evidence? | ready |

Former names, renamed on 11 December 2026: `revops-pipeline-forecast` is now `revops-pipeline-health-forecast`,
`revops-data-audit` is `revops-crm-data-audit`, `revops-call-notes` is `revops-call-notes-to-crm`,
`revops-deal-journeys` is `revops-stage-conversion`, `revops-doc-extract` is `revops-contract-extract` and
`revops-claim-check` is `revops-board-deck-check`. Each was renamed, not merged: the skill behind the old name is
the same.

Each `SKILL.md` holds the trigger, workflow, rules and outputs. Full input lists, step detail, lenses and worked
examples are in the skill's `references/guide-*.md` files, which the body names and loads only when needed.

Across the pack:

- **Every rate has its sample size.** Win rates, conversion and retention come with n and a 95% Wilson interval,
  and say "small sample" under 30.
- **Spreadsheet-safe CSVs.** Review CSVs never let a cell run as a formula when opened in a spreadsheet. Files a
  skill reads back (approved changes, rollback files) keep values exactly and the report flags risky ones instead.
- **Writes you can trust.** Call notes holds back changes to won or lost records and checks each write by reading
  the record back. A timed-out write counts as "unknown", never as done or failed, and is not retried.
- **Ambiguous amounts are not guessed.** ICP scoring and the pipeline forecast read money one way: `.` is the
  decimal point. A value that could mean two numbers (`1.234,50`, `1,20`, or `€1.200` / `GBP 1.200`, where the
  currency mark suggests `.` groups thousands) is counted as unread, per file and column, instead of being read a
  thousand times too small. A bare `1.200` has nothing to say otherwise and reads as 1.2. Deal desk goes further
  for its amount columns: it takes each column's convention from values that read only one way, reads each value
  by it, and leaves out and names any that still read either way. `(1,200)`, a Unicode minus, ISO currency codes
  and `1.2E+06` are read; `Net 30` or `Jan 2026` are not amounts.
- **Hidden text is caught.** Lines that address an AI are flagged even when zero-width or other invisible
  characters split the words.

## The RevOps wiki

[**Read it on the web**](https://davidcelekli.com/wiki/) · [Overview](https://davidcelekli.com/wiki/overview) ·
[Glossary](https://davidcelekli.com/wiki/glossary) · [Search](https://davidcelekli.com/wiki/?q=forecast) ·
[Markdown source](skills/revops-complete-audit/references/wiki/overview.md)

How a B2B revenue engine runs and how it breaks, from first touch to renewal. It is written from hands-on
operating work, from Series B start-ups to public companies, and every claim has a footnote to a source note
with its publisher, date and evidence label. The web version is the easiest way to read it, with search,
related pages and numbered sources. The same Markdown, in
[`skills/revops-complete-audit/references/wiki/`](skills/revops-complete-audit/references/wiki/), is what
agents load.

| Stage | What it covers |
|---|---|
| [Marketing and demand](https://davidcelekli.com/wiki/stages/marketing-demand) | Who the company sells to, and how demand is created, scored, routed and turned into opportunities sales accepts |
| [Sales and deal execution](https://davidcelekli.com/wiki/stages/sales-deal-execution) | Running opportunities to signature: quoting, the deal desk, procurement and security review, pipeline rules and forecasting |
| [Contract to cash](https://davidcelekli.com/wiki/stages/contract-to-cash) | The closed-won handoff, billing and collections, and how signed deals become recognised revenue |
| [Delivery and customer success](https://davidcelekli.com/wiki/stages/delivery-customer-success) | Onboarding and implementation, customer success and support, from kickoff to the run-up to renewal |
| [Renewal and expansion](https://davidcelekli.com/wiki/stages/renewal-expansion) | Renewal ownership and timing, churn classification, usage renewals and retention metrics |
| [The RevOps operating system](https://davidcelekli.com/wiki/stages/revops-operating-system) | Planning and quotas, data model, systems, handoffs, reporting, cadences, enablement and RevOps team design |

Beneath the stages are 113 metrics, 73 failure modes, 13 areas, 12 connective topics, 14 roles, 26 templates,
26 segments and 60 cases, with 719 source notes. Pages are linked by typed relations, so an agent can
walk from a symptom to its cause, its fix, the metric that proves the fix and the role that owns it.

**Every metric has one machine-readable definition.** Each metric page's header carries:
- a stable ID
- its other names (NRR, net dollar retention)
- a one-line note for agents on the rule most often got wrong
- a spec in a closed vocabulary: window, cohort, what is counted, exclusions, required splits

The build gathers these into [`metrics.json`](skills/revops-complete-audit/references/wiki/metrics.json), next
to the skill that computes each metric. The skills' behaviour tests read it, so if a skill's code and the wiki
stop agreeing on a definition, CI fails. Rule tests in the renewals, deal-desk and stage-conversion skills run
the metric code on hundreds of random inputs and check rules that must always hold: GRR never above NRR, accounts
that joined inside the window never move NRR, an open request not yet due never changes the SLA rate, a
value-weighted discount always sits between the smallest and largest deal discount. Each failure prints a seed
that reproduces it. Agents can query the wiki instead of reading whole files with
[`wiki_query.py`](skills/revops-complete-audit/scripts/wiki_query.py), which searches page text and meaning as well as names and follows
typed links. The lint also checks that every file and section the routing page names exists.

**How the skills use it.** Every skill looks a question up in the wiki before it analyses data, defines a metric,
explains a problem or recommends a fix. `python3 scripts/wiki.py ask "<question>"` in any skill's folder searches the wiki and prints what the
best pages say, with sources; `read <page>` prints any page. It reads local files only: the full wiki when
`revops-complete-audit` is installed too, otherwise the pages bundled with that skill. Each SKILL.md also has a
"Grounded in" list that links the wiki pages it follows, and [`revops-complete-audit`](skills/revops-complete-audit/SKILL.md) is the end-to-end audit: it checks a
whole revenue engine against the wiki, runs the skills in this pack on the exports you have, uses their findings
as evidence, and asks in interview only what the data can't settle. For a single question it routes to the right
wiki page and skill. It uses public research when there is a coverage gap, the answer depends on current
information, or an important claim needs independent verification. A decision-ready recommendation names who
owns each blocking handoff, who reviews the result, and who can proceed or hold.
[`evals/wiki/`](evals/wiki/README.md) tests skill output against the wiki's definitions.

## See the output first

[`examples/`](examples/) holds each skill's full output on the sample data: the report, the CSVs
and the JSON summary. Start with [`examples/icp-scoring/report.md`](examples/icp-scoring/report.md)
or [`examples/deal-desk/report.md`](examples/deal-desk/report.md).

[`examples/dashboards/`](examples/dashboards/) holds one self-contained HTML dashboard per skill
plus a revenue overview (ARR bridge, bookings pace against commit, base and best case, retention,
a customer journey). Download one and open it in a browser; it needs no server or network.

[`examples/cpq/`](examples/cpq/) holds priced quotes with their order forms (Markdown, HTML, PDF), a signed copy
with its certificate page and audit chain, the catalogue check, a quote priced from an agreed total, a template
edited and previewed, and a catalogue edit.
[`examples/doc-extract/`](examples/doc-extract/) holds what the extractor reads from sample order forms and an MSA
excerpt: the fields with page citations, the section tree and the clean reading text.
[`examples/call-notes/`](examples/call-notes/) holds the CRM updates recommended from six sample calls, each with
its quote, the prep that learned the CRM's own field and stage names, and one approved update applied to a CSV
export with its rollback file.
[`examples/call-notes/email/`](examples/call-notes/email/) holds the same run on email threads (`.eml`): quoted
replies stripped, records matched by domain, attachments saved for doc-extract.
[`examples/renewals/`](examples/renewals/) holds a renewal calendar with notice deadlines, auto-renew traps, uplift
checks, at-risk accounts and retention by cohort.
[`examples/deal-journeys/`](examples/deal-journeys/) holds stage transitions, conversion by deal type and the
engagement of every deal compared with its outcome on an equal early window.
[`examples/claim-check/`](examples/claim-check/) holds a QBR draft checked claim by claim, and a QBR, board pack and
board deck (HTML and PowerPoint) built from the other skills' examples, every number traced to its file.

The five newer skills (lead lifecycle, quota and capacity, billing and collections, onboarding and support,
marketing performance) keep their sample inputs and example output inside their own folder rather than in the
top-level `sample-data/` and `examples/`: `examples/data/` and the output beside it (quota and capacity uses
`sample-data/` and `examples/` inside its folder). Each SKILL.md's "Examples" section says where.

## Try it in a minute

Every company, rep and number in `sample-data/` is simulated.

```bash
python3 skills/revops-icp-scoring/scripts/icp_score.py \
  --customers sample-data/customers.csv --prospects sample-data/prospects.csv \
  --lost sample-data/lost_deals.csv --out out/icp

python3 skills/revops-deal-desk/scripts/deal_check.py \
  --deals sample-data/deals.csv --price-book sample-data/price_book.csv \
  --invoices sample-data/invoices.csv --as-of 2026-11-30 --out out/deal-desk

python3 skills/revops-territories/scripts/territories.py \
  --accounts sample-data/territory_accounts.csv --reps sample-data/territory_reps.csv \
  --history sample-data/territory_history.csv --target 30000000 --as-of 2026-12-01 --out out/territories

python3 skills/revops-pipeline-health-forecast/scripts/pipeline_forecast.py \
  --opportunities sample-data/pipeline_opportunities.csv --targets sample-data/pipeline_targets.csv \
  --stage-history sample-data/pipeline_stage_history.csv \
  --forecast-calls sample-data/pipeline_forecast_calls.csv --as-of 2026-11-30 --out out/pipeline

python3 skills/revops-pipeline-health-forecast/scripts/backtest.py \
  --opportunities sample-data/pipeline_opportunities.csv --targets sample-data/pipeline_targets.csv \
  --stage-history sample-data/pipeline_stage_history.csv --snapshots sample-data/pipeline_snapshots.csv \
  --close-date-history sample-data/pipeline_close_date_history.csv \
  --forecast-calls sample-data/pipeline_forecast_calls.csv --as-of 2026-11-30 --out out/pipeline-backtest

python3 skills/revops-crm-data-audit/scripts/data_audit.py \
  --opportunities sample-data/crm_opportunities.csv --accounts sample-data/crm_accounts.csv \
  --contacts sample-data/crm_contacts.csv --fields sample-data/crm_fields.csv \
  --users sample-data/crm_users.csv --stages sample-data/crm_stages.csv \
  --contact-roles sample-data/crm_contact_roles.csv --as-of 2026-11-30 --out out/data-audit
```

Lead routing, capacity and comp, invoice-to-cash, onboarding and support, and marketing, each on its own
sample data:

```bash
D=skills/revops-lead-lifecycle/examples/data
python3 skills/revops-lead-lifecycle/scripts/lead_lifecycle.py --leads $D/leads.csv --owners $D/owners.csv \
  --accounts $D/accounts.csv --meetings $D/meetings.csv --owner-history $D/owner_history.csv \
  --routing-rules $D/routing_rules.json --config $D/config.json --as-of 2026-12-01 --out out/lead-lifecycle

S=skills/revops-quota-capacity/sample-data
python3 skills/revops-quota-capacity/scripts/quota_capacity.py --roster $S/roster.csv --bookings $S/bookings.csv \
  --comp-plan $S/comp_plan.json --potential $S/potential.csv --config $S/config.json --as-of 2026-12-31 \
  --out out/quota-capacity

D=skills/revops-billing-collections/examples/data
python3 skills/revops-billing-collections/scripts/billing_collections.py --invoices $D/invoices.csv \
  --payments $D/payments.csv --contracts $D/contracts.csv --usage $D/usage.csv --deals $D/deals.csv \
  --chases $D/chases.csv --finance $D/finance.csv --as-of 2026-12-01 --out out/billing-collections

D=skills/revops-onboarding-support/examples/data
python3 skills/revops-onboarding-support/scripts/onboarding_support.py --deals $D/deals.csv \
  --provisioning $D/provisioning.csv --onboarding $D/onboarding.csv --handoff $D/handoff.csv \
  --tickets $D/tickets.csv --accounts $D/accounts.csv --config $D/config.json --as-of 2026-12-01 \
  --out out/onboarding-support

D=skills/revops-marketing-performance/examples/data
python3 skills/revops-marketing-performance/scripts/marketing_performance.py --opportunities $D/opportunities.csv \
  --history $D/source_history.csv --touches $D/touches.csv --spend $D/spend.csv --revenue $D/revenue.csv \
  --leads $D/leads.csv --signups $D/signups.csv --config $D/config.json --as-of 2026-12-01 \
  --out out/marketing-performance
```

These are the example commands from each SKILL.md, run from the repo root and writing to `out/` so the committed
examples stay as they are.

Then draw any of those outputs as a dashboard:

```bash
python3 skills/revops-dashboards/scripts/build_dashboard.py --from-skill out/pipeline --out out/pipeline-dash
```

Price a quote, make its order form, and read a contract back (TypeScript, Node 22.18+ or 24.2+, no npm install):

```bash
node skills/revops-cpq/scripts/price.ts --catalogue skills/revops-cpq/examples-input/products.csv \
  --rules skills/revops-cpq/examples-input/price_rules.csv \
  --quote skills/revops-cpq/examples-input/quote_annual.json --out out/cpq/quote
node skills/revops-cpq/scripts/document.ts --quote out/cpq/quote/priced_quote.json --out out/cpq/document

node skills/revops-contract-extract/scripts/parse.ts --in out/cpq/document/document.pdf --out out/extract
```

Work out a price, or the discount that reaches a total, and make your own order form:

```bash
node skills/revops-cpq/scripts/calc.ts --unit-price 360 --quantity 150 --discount 12
node skills/revops-cpq/scripts/calc.ts --unit-price 360 --quantity 150 --total 40000

node skills/revops-cpq/scripts/template.ts new --from order_form --slug my_order_form --name "My order form" \
  --out out/cpq/my_order_form.json
node skills/revops-cpq/scripts/template.ts edit --template out/cpq/my_order_form.json \
  --changes skills/revops-cpq/examples-input/template_changes.json --out out/cpq/my_order_form.json --force
node skills/revops-cpq/scripts/template.ts preview --template out/cpq/my_order_form.json --out out/cpq/preview

node skills/revops-cpq/scripts/catalogue_edit.ts --catalogue skills/revops-cpq/examples-input/products.csv \
  --rules skills/revops-cpq/examples-input/price_rules.csv \
  --changes skills/revops-cpq/examples-input/catalogue_changes.json --out out/cpq/catalogue
```

Recommend CRM updates from call notes and transcripts (`--prep` first learns your field and stage names):

```bash
python3 skills/revops-call-notes-to-crm/scripts/call_notes.py --prep --crm csv \
  --records sample-data/call_notes_records.csv --fields sample-data/call_notes_fields.csv --out out/call-notes-prep
python3 skills/revops-call-notes-to-crm/scripts/call_notes.py --calls sample-data/call_notes --crm csv \
  --records sample-data/call_notes_records.csv --config out/call-notes-prep/config.proposed.json \
  --proposals sample-data/call_notes_proposals.json --out out/call-notes
```

Open `report.md` in each folder under `out/`, and `dashboard.html` in each dashboard folder. The Python scripts need Python 3.9+ and nothing
else; `openpyxl` is used only if you pass `.xlsx` files. Optional inputs not shown above (for
example `--close-date-history` and `--snapshots` for the forecast, `--previous` for the data
audit, `--config` for every skill) are listed in each SKILL.md.

## Using your own data

Each skill has a `templates/` folder with a header-only CSV per input file. Export from your CRM,
quoting tool or billing system, match the columns (common Salesforce and HubSpot names are
recognised, and Close's in the four skills that read an opportunity export: forecast, win-loss, stage
conversion and data audit), and run the same command. A missing optional file or column makes the related
check "not assessed"; it never becomes a finding.

Most column names work as exported: the Python skills share a list of everyday synonyms ("Deal
Ref", "Closed On", "Deal Size"), and `skills/revops-complete-audit/scripts/intake.py` writes a
`.revops/profile.json` mapping for the rest, asking only about columns it cannot place. The same
folder holds `predict.py`, which learns from past records and predicts open ones, and says when it
cannot beat a simple average. The audit skill's SKILL.md has the commands.

## Use with an agent

Copy a skill folder into your agent's skills directory. For Claude Code that's `~/.claude/skills/`
for every project, or `.claude/skills/` inside one project. Then ask in plain words, e.g.
"score these prospects against our customers" or "check our discounting and billing". The
SKILL.md tells the agent what to ask for, when to run the script, what to check before trusting
the output, and how to write the recommendations.

## How the numbers are sourced

Every default threshold is labelled with where it came from:
- [research]: peer-reviewed work;
- [practitioner]: a named operator or analyst;
- [company]: a company's own docs, handbook or filings;
- [vendor]: vendor material, used as a starting point, never as a benchmark;
- [pack default]: no source sets a number, so the pack picks one and says so.

Each skill's `references/sources.md` lists the links. Every threshold can be changed in a config
file. Some check ideas were prompted by other open RevOps skill collections, credited in each
`sources.md`; none of their thresholds were adopted.

## Your names

Every team names things its own way: Startups or SMB, Named Accounts or Tier 1, "Will close" or
Commit, "Opp Stage" or Stage. Fourteen skills (ICP scoring, territories, pipeline forecast, deal desk, data
audit, call notes, renewals, deal journeys, claim check, lead lifecycle, quota and capacity, billing and
collections, onboarding and support, and marketing performance) take `--prep` before a first run. Prep reads your exports, changes nothing, and writes a
proposed config in your words: which header holds which field, what each stage or forecast category
means, and the names for tiers and segments. The agent asks you about every guess before the run. The
reports, the CSVs and the dashboards then use your names, and the numbers stay exactly the same: the nine older
skills' tests run the sample data under other names and compare. Of the five newer skills, quota and capacity,
billing and collections, onboarding and support, and marketing performance test that `names` changes only the
report. Call notes uses your field and stage
names to read and write the CRM; `names` changes only the words in its report.

| Config key | Skills | Example |
|---|---|---|
| `columns` | all fourteen | `{"Opp Stage": "stage"}` |
| `names` | ICP scoring, territories, pipeline forecast, call notes, renewals, deal journeys, claim check, and the five newer skills | `{"Tier 1": "Named Accounts"}`, `{"Commit": "Will close"}`, `{"Economic buyer": "Signer"}` |
| `stage_values` | deal desk, data audit, call notes, deal journeys | `{"Booked": "won", "Dead": "lost"}` |
| `size_labels`, `segment_codes` | territories | `["Small Business", "Mid-Market", "Named Accounts"]` |
| `forecast_categories` | pipeline forecast, call notes | `{"Will close": "commit"}` |

Each SKILL.md has the details under "Your names: the prep run".

## Tests

```bash
# regenerate the sample data (deterministic), then the example dashboards
for g in tools/make_*_data.py; do python3 "$g"; done
python3 tools/make_dashboard_examples.py
# run every skill's tests (unittest for Python skills, node --test for TypeScript)
# and check that the helpers shared by copy are still identical copies
tools/run_tests.sh
python3 tools/check_eval_data.py                                # the six-company test set in evals/
python3 evals/wiki/check_wiki_evals.py --repo . --mutants --work out/wiki-evals   # the wiki eval set
```

Last updated 17 December 2026 (Python 3, Node 24):

| Suite | Tests | Result |
|---|---|---|
| revops-account-plays | 84 | pass |
| revops-billing-collections | 154 | pass |
| revops-board-deck-check | 176 | pass |
| revops-call-notes-to-crm | 249 | pass |
| revops-complete-audit | 140 | pass |
| revops-contract-extract (Node) | 771 | pass |
| revops-cpq (Node) | 334 | pass |
| revops-crm-data-audit | 333 | pass |
| revops-dashboards | 461 | pass |
| revops-deal-desk | 374 | pass |
| revops-deal-inspection | 74 | pass |
| revops-icp-scoring | 185 | pass |
| revops-lead-lifecycle | 154 | pass |
| revops-marketing-performance | 148 | pass |
| revops-onboarding-support | 135 | pass |
| revops-outbound-compliance | 95 | pass |
| revops-partner-deals | 90 | pass |
| revops-pipeline-health-forecast | 318 | pass |
| revops-quota-capacity | 201 | pass |
| revops-renewals | 310 | pass |
| revops-stage-conversion | 211 | pass |
| revops-territories | 242 | pass |
| revops-win-loss | 165 | pass |
| **all skills** | **5,056** | **pass** |
| `tools/check_eval_data.py` (six companies) | 737 findings | 737 pass |
| `tools/check_consistency.py` (same metric across skills, six companies and sample data) | 7 datasets | 0 errors; warnings are stated definition differences |
| `tools/test_invariance.py`, `tools/test_adversarial.py` (shuffled, reordered, shifted, scaled and hostile input across the skills) | 14 | pass |
| `bench/tests` | 507 | 507 pass |
| `evals/wiki/` (wiki eval set) | 95 cases, 26 mutants | 94 pass (63/64 original, 27/27 new-skill, 4/4 round 3), 1 known failure (`DA-04`); 26 of 26 mutants caught |

CI runs the same script on every push and pull request, on the oldest supported
Python and Node (3.9, 22.18) and on current ones (3.13, 24).
If a shared helper such as `revops_labels.py` is edited in one skill,
`python3 tools/check_shared_copies.py --sync` copies the majority version over
the others; when there is no majority it refuses and names the copies.

## Benchmark

### Against other skill packs

These skills were compared with three public RevOps skill packs, kept anonymous, and with no skills, using Claude
Opus 5.6. [Results, method and limits](https://davidcelekli.com/benchmark).

| Checks gained over no skills, of 300 | These skills | Pack A | Pack B | Pack C |
|:--|--:|--:|--:|--:|
| Written advice, 50 scenarios | **+10.5** | +5 | +3.5 | −2 |
| 95% range | +5 to +16.5 | −0.5 to +10.5 | −1.5 to +8.5 | −8 to +4 |

- **Written advice:** only these skills had a clear gain. Head to head they led Packs A and C, with no clear
  difference from Pack B.
- **Hands-on work:** no measurable difference. Over six longer jobs the average score, out of 1, was 0.707 with these
  skills, 0.694 with Pack A and 0.702 with no skills. Packs B and C weren't tested.
- **Main limit:** these skills had been tuned on the same six checks the written test uses, on other scenarios, and
  the same person built the skills and the tests.

### Every evaluation so far

The [blind paired retrieval evaluation](bench/HELD-OUT-LIVE-RETRIEVAL.md) compared 100 reports on 50 new
synthetic scenarios. GPT-6.2 Sol with live skill and wiki retrieval passed 291 of 300 rubric checks.
The baseline passed 229 of 300. A separate blinded model judged the reports, and practitioner ratings are pending.
[Paired tests on the 100 demo companies](bench/skills-ab/README.md) used Claude Sonnet 5.5, with every round,
rubric, scenario set and verdict published. The first run passed 493 of 600 checks with the skills, against 351
without. After two rounds of fixes to the audit skill's plan-writing rules, a [second set of 100 scenarios](bench/skills-ab/round2/README.md)
gave 566 of 600 checks with the skills against 282 without, 79 of 100 plans passing all six checks against none, and the
judge preferred the plan with the skills in 98 of 100 pairs. A [third round](bench/skills-ab/round3/README.md) on the same
scenarios, after the December wiki and metric changes, gave 579 of 600 against 272, 85 of 100 passing all six, and the judge
preferred the plan with the skills in all 100 pairs. [Round 4](bench/skills-ab/round4/README.md) tested tighter plan-writing
rules on 98 fresh scenarios: 575 of 588 checks and 86 plans passing all six, against 561.5 and 75 with the earlier rules
and none without the skills. A median plan with the skills took 33 seconds, against 20 without.
The scenarios reuse the same library of notes and the judge is the same model as the writer, so practitioner ratings are still pending.
Dataset checks and judge repeatability use [Gradia](https://www.gradiahq.com)'s evaluation harness.

`bench/` tests the first 19 skills against 100 simulated companies of different sizes, industries, eras and sales
motions (product-led, sales-led and hybrid; subscription, usage, services, hardware and transactional; AI-native
start-ups through legacy firms), from 12 people to large groups, in 17 currencies. Each company's CRM, GTM, billing,
call and document history is simulated from 2022 to the as-of date, with known findings, look-alike decoys and messy
exports planted on purpose. Each plant's expected answer is computed from the world model when it is planted. The 50
companies added in December 2026 also bring long contracts with standard and unusual terms: ramps, discounts, caps,
billing schedules, and papers that replace, amend or run beside earlier ones.

| 17 December 2026 | Result |
|---|---|
| Gated checks passed | 199,755 of 199,758, with no crashes |
| The original 50 companies | 14,228 of 14,228, as before |
| Blind score on 25 new companies kept aside until the fixes were made | contracts 98.62%, CPQ 98.27%, the other 17 skills 99.62% |
| First look at the same 25, before any fix | contracts 94.23%, the other 17 skills 99.06% |
| Wiki metric pages tested from data | 80 of 80 |

The last score is after fixes, so read it as a regression check; the blind score says more about new data. The three
misses, the results on deliberately hard contract wording, the AI judges' findings and the limits are in
[benchmark results](bench/RESULTS.md). How it works is in the [benchmark guide](bench/README.md).
The separate [open scenario suite](bench/README.md#open-scenarios-for-seven-more-skills) exercises seven of the skills
with reformatted exports and runs in CI.

For a check you can run with no other tools, [`evals/`](evals/README.md) has the pack's first test set:
six simulated companies with answer keys. `python3 tools/make_eval_data.py` regenerates them and
`python3 tools/check_eval_data.py` runs the skills against the keys (737 findings pass).
[`evals/wiki/`](evals/wiki/README.md) is a second, held-out set of 95 small
cases that checks each skill's output against the RevOps wiki's sourced definitions (see [The RevOps wiki](#the-revops-wiki)
above).

```bash
python3 bench/gen/world.py --all       # generate the 100 worlds (deterministic)
python3 bench/gen/export_all.py        # each skill's inputs and the answer keys
python3 bench/audit_world.py           # check the data before any skill runs
python3 bench/coverage.py              # every finding type across every slice
sh bench/gate.sh <run_id>              # run, grade with gradia, compare with the frozen baseline
```

Grading is done by [Gradia](https://www.gradiahq.com), an independent AI research lab's evaluation harness, called by path: set
`GRADIA_HOME` to its folder (by default a `gradia-main` folder next to this repo). See [CREDITS.md](CREDITS.md).

## How the skills fit together

```
revops-crm-data-audit             clean data first
revops-icp-scoring            fit score per account
revops-outbound-compliance    check consent, opt-outs, templates and ownership before an outbound send
revops-lead-lifecycle         route each lead to the right owner fast, and hand it off cleanly
revops-territories            balanced books, built on fit and potential
revops-account-plays          the next play for each account in a book, with its reasons and limits
revops-quota-capacity         enough ramped reps for the target, fair quotas, a comp plan that pays for the right things
revops-marketing-performance  which channels bring pipeline that wins, and what it costs to get it back
revops-pipeline-health-forecast      coverage, deal risk, forecast
revops-deal-inspection        whether each commit deal's evidence, in the buyer's words, earns its category
revops-deal-desk              pricing discipline on the deals that close
revops-partner-deals          partner registrations and credit that follow the programme's rules
revops-billing-collections    invoice what was sold, collect it, and bill the usage
revops-onboarding-support     provision, onboard to first value, and meet support targets
revops-feedback-themes        which customer requests matter, counted by account and ARR, not by mentions
revops-dashboards             any of the above, or your own exports, as one page
revops-cpq                    price the quote, edit templates and the catalogue, make the order form, record the signatures
revops-contract-extract            read the signed paper back, with citations, to check the CRM
revops-call-notes-to-crm             keep the CRM current from what was said on each call, with quotes
```

## Licence

MIT, © 2026 David M. Celekli, see [LICENSE](LICENSE). Not legal, tax or accounting advice.
`revops-dashboards` bundles d3 (ISC) and follows Redash's grid and export format (BSD-2-Clause);
both licences are in [`skills/revops-dashboards/third_party/`](skills/revops-dashboards/third_party/).
`revops-contract-extract` bundles pdf.js (Apache-2.0). Every bundled project, and the projects whose ideas shaped the
pack, are listed in [CREDITS.md](CREDITS.md).
