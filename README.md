# RevOps skills

Agent skills for revenue operations work in B2B SaaS. Each one reads exports a company already
has (CSV or XLSX), runs transparent checks, and hands back a report with the reasons behind
every number and a short list of recommendations. They are read-only: nothing is written to a
CRM, quoting tool or billing system.

| Skill | Question it answers | Status |
|---|---|---|
| [`revops-icp-scoring`](skills/revops-icp-scoring/SKILL.md) | Who are our best customers, and which prospects look like them? | ready |
| [`revops-deal-desk`](skills/revops-deal-desk/SKILL.md) | Are deals priced and approved by the rules, where is margin leaking, does billing match bookings? | ready |
| [`revops-territories`](skills/revops-territories/SKILL.md) | Which segmentation fits, are territories balanced, what's the smallest fair set of moves? | ready |
| [`revops-pipeline-forecast`](skills/revops-pipeline-forecast/SKILL.md) | Is there enough real pipeline, which deals are at risk, and what will close? | ready |
| [`revops-data-audit`](skills/revops-data-audit/SKILL.md) | How trustworthy is the CRM, and what fixes come first? | ready |
| [`revops-dashboards`](skills/revops-dashboards/SKILL.md) | How do we show it: KPIs against target and the charts that explain them, as one readable page? | ready |

## See the output first

[`examples/`](examples/) holds each skill's full output on the sample data: the report, the CSVs
and the JSON summary. Start with [`examples/icp-scoring/report.md`](examples/icp-scoring/report.md)
or [`examples/deal-desk/report.md`](examples/deal-desk/report.md).

[`examples/dashboards/`](examples/dashboards/) holds one self-contained HTML dashboard per skill
plus a revenue overview (ARR bridge, bookings pace against commit, base and best case, retention,
a customer journey). Download one and open it in a browser; it needs no server or network.

## Try it in a minute

Every company, rep and number in `sample-data/` is made up.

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

python3 skills/revops-pipeline-forecast/scripts/pipeline_forecast.py \
  --opportunities sample-data/pipeline_opportunities.csv --targets sample-data/pipeline_targets.csv \
  --stage-history sample-data/pipeline_stage_history.csv \
  --forecast-calls sample-data/pipeline_forecast_calls.csv --as-of 2026-11-30 --out out/pipeline

python3 skills/revops-data-audit/scripts/data_audit.py \
  --opportunities sample-data/crm_opportunities.csv --accounts sample-data/crm_accounts.csv \
  --contacts sample-data/crm_contacts.csv --fields sample-data/crm_fields.csv \
  --users sample-data/crm_users.csv --stages sample-data/crm_stages.csv \
  --contact-roles sample-data/crm_contact_roles.csv --as-of 2026-11-30 --out out/data-audit
```

Then draw any of those outputs as a dashboard:

```bash
python3 skills/revops-dashboards/scripts/build_dashboard.py --from-skill out/pipeline --out out/pipeline-dash
```

Open `report.md` in each folder under `out/`, and `dashboard.html` in each dashboard folder. The scripts need Python 3.9+ and nothing
else; `openpyxl` is used only if you pass `.xlsx` files. Optional inputs not shown above (for
example `--close-date-history` and `--snapshots` for the forecast, `--previous` for the data
audit, `--config` for every skill) are listed in each SKILL.md.

## Using your own data

Each skill has a `templates/` folder with a header-only CSV per input file. Export from your CRM,
quoting tool or billing system, match the columns (common Salesforce and HubSpot names are
recognised), and run the same command. A missing optional file or column makes the related
check "not assessed"; it never becomes a finding.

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

## Tests

```bash
# regenerate the sample data (deterministic), then the example dashboards
for g in tools/make_*_data.py; do python3 "$g"; done
python3 tools/make_dashboard_examples.py
# run every skill's tests
for d in skills/*/scripts; do (cd "$d" && python3 -m unittest -q); done
```

## How the skills fit together

```
revops-data-audit         clean data first
revops-icp-scoring        fit score per account
revops-territories        balanced books, built on fit and potential
revops-pipeline-forecast  coverage, deal risk, forecast
revops-deal-desk          pricing discipline on the deals that close
revops-dashboards         any of the above, or your own exports, as one page
```

## Licence

MIT, © 2026 David M. Celekli, see [LICENSE](LICENSE). Not legal, tax or accounting advice.
`revops-dashboards` bundles d3 (ISC) and follows Redash's grid and export format (BSD-2-Clause);
both licences are in [`skills/revops-dashboards/third_party/`](skills/revops-dashboards/third_party/).
