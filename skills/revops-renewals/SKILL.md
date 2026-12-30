---
name: revops-renewals
description: "Reads contracts (CSV/XLSX or revops-contract-extract output): renewal calendar, notice deadlines, auto-renew traps, uplift and escalator checks, commitment burn, a health matrix fitted to the business and calibrated on churn, at-risk accounts, GRR/NRR. Read-only. Use for renewal reviews."
---

# RevOps renewals

Answer six questions from a company's own contracts and history: renewals coming, notice deadlines close, uplift
owed or capped, commitment burn, accounts at risk (and whether the health score predicts churn), retention trend.
Read-only: it never sends a notice, changes a record or contacts anyone.

## Look it up in the wiki first

Do this before you analyse data, build your own method, define a metric, explain a problem or recommend a fix,
whether you run this skill's script or do the work yourself. From this skill's folder:

```bash
python3 scripts/wiki.py ask "<the question as the user put it>" --also "<rewrite>" --also "<rewrite>"
```

Give two or three rewrites that name what the question is about in the wiki's terms: the metric, the process or
area, the failure mode or the template. A question rarely uses the words of the page that answers it, and the
rewrites are what find that page. It searches the RevOps wiki on this computer (nothing is sent anywhere) and prints
what the best pages say: definition, formula, benchmarks, checks and fixes, and the section that best matches the
question, with sources, then further pages (each with its best-matching section) and the metrics that signal the top
failure mode and prove its fix. Then `python3 scripts/wiki.py read <page> --section <section>` prints that section of
any other page it lists that fits better, and `read <page>` the whole page. Do this for each separate question, and again for the main findings after
a run. Use the wiki's definitions and formulas, cite the pages you used, and put the company's own data ahead of
a general benchmark. If the wiki has nothing on it, say so.

## Evidence check

Start with the client's records and applicable RevOps references. Identify which missing fact could
change the recommendation. Use web research only for a material coverage gap, information that
must be current, or independent verification of a material claim a public source can adjudicate.
Use the client records to reconcile internal disagreements. Search with non-identifying terms,
cite the primary source when available, and separate public findings from client evidence.

## When to use / when not

| Situation | Use |
|---|---|
| "What renews next quarter?", "which notice deadlines are close?", "did we miss an auto-renew window?" | this skill |
| "Is the renewal quote within the contract's price cap?" | this skill |
| "Which renewing accounts are at risk?", "does our health score predict churn?", "what are our GRR and NRR?" | this skill |
| "Which usage customers will run out of commitment before renewal?" | this skill, with `--usage` |
| "Which signals should our health score use, and which of them actually predict churn?" | this skill, with `--profile` (and `--signals-long` for your own signals) |
| "Are renewal opportunities created in time?", "who owns expansion?" | this skill, with `--opportunities` |
| Which accounts to expand or protect this week, with a named contact and a weekly cap per rep | `revops-account-plays` |
| Reading the contract itself (term, notice, cap with page citations) | `revops-contract-extract` first, then this skill on its output |
| A dashboard of the ARR bridge or retention | `revops-dashboards` (its one-period window, `"window": "period"`, matches retention.csv's bridge_* columns; its default is trailing 12 months) |
| Writing the renewal email or running the save play | not this skill (see `customer-success`) |
| Interview notes rather than data, or a 90-day plan for leadership | `revops-complete-audit` (follow its rules for writing a plan from interview notes) |

## Inputs

- `--contracts` (CSV/XLSX; required, or `--doc-extract` output): dates, term, auto_renew, notice, value, cap.
- `--arr-movements`: retention and the back-test. `--signals`, `--contacts`: the health score.
- `--usage`: commitment burn. `--signals-long`, `--profile`: a fitted health matrix (one per segment if set).
- `--opportunities`, `--adoption`, `--activity`: renewal opportunities, expansion owners, adoption, meetings.
- `--config`: windows, weights, thresholds, `date_order`. Templates for every file: `templates/`.

Full column lists, formats and the prep run: `references/guide-inputs.md`.

## Workflow

1. **Check the files.** Tell the user which sections will be "not assessed" and what would unlock them (no movements: no retention; no signals: no health score).
2. **Prep** before the first run on a new export (analyses nothing, proposes a config):
   ```bash
   python3 scripts/renewals.py --prep --contracts contracts.csv --contacts contacts.csv --out prep/
   ```
   Ask the user about every "To confirm" line in one message, apply the answers, run with `--config`.
3. **Run:**
   ```bash
   python3 scripts/renewals.py --contracts contracts.csv [--doc-extract doc-extract-out/] \
     [--arr-movements arr_movements.csv] [--signals health_signals.csv] [--contacts contacts.csv] \
     [--usage usage.csv] [--signals-long signals_long.csv] [--profile profile.json] \
     [--opportunities opportunities.csv] [--adoption adoption.csv] [--activity activity.csv] [--as-of YYYY-MM-DD] [--config config.json] --out renewals-report/
   ```
4. **Read the report critically before writing anything.** It opens with missed notice windows, notices due soon,
   accounts at risk, the open renewal calendar. Say whether a value is "not found" (read, empty) or "not assessed"
   (unreadable). Confirm flagged document values on the page. For conflicts, ask which paper governs.
5. **Write the deliverables** from the report and the CSVs.

How each section is computed, and the sample-data commands: `references/guide-workflow.md`.

## Checks from operating examples

Carry the customer’s onboarding success measures into business reviews and renewal decisions. Separate observed usage, missing health inputs and interventions. Validate score behavior on matured renewal cohorts and record who acts on commercial and technical risks before the governing deadlines.

Use the Brier score only for numeric probabilities on mature outcomes, then compare to a base-rate forecast and report calibration by band and coverage. Measure effects of intervention separately. Distinguish payment recovery, resumed pauses and reactivation of fully canceled customers.

## Answering a decision question

When asked for a decision or a memo rather than a run, follow [the decision memo guide](references/decision-memo.md): the decision first, at most three actions ranked by harm and dependency with the first clearing what blocks the decision, one owner, deliverable and due date for each, and one outcome check after the decision (eligible population, baseline, review date).

## Outputs

`renewals-report/`: `report.md`, `renewal_calendar.csv`, `at_risk.csv` (`tier`: action or watch), `uplift.csv`,
`usage_burn.csv`, `retention.csv`, `renewals_summary.json`, `health_matrix.md` / `.json`, and per optional input
`renewal_opportunities.csv`, `expansion_ownership.csv`, `adoption_depth.csv`, `contact_gaps.csv`, `churn_reasons.csv`.

Summarise in chat: the missed notice windows first, then notices due soon and the other traps, uplift over cap, below
escalator or not applied, usage commitments that need an early renewal or are burning slowly, at-risk accounts renewing
soonest with the back-test verdict, the retention trend, then conflicts the user must settle.

Every file and summary key, and the lenses: `references/guide-outputs.md`.

## Rules

- A missing input is "not found" or "not assessed", never a guess. With no notice basis, the
  calendar-day date is labelled the latest possible and the business-day reading is checked too. Never compute a deadline from
  business days.
- Never resolve a conflict between contract values; list it.
- ARR is never summed across currencies.
- Label every threshold with its source (`references/method.md`). The health weights are a starting
  point, not a proven model. Report the back-test verdict as it comes out; only "separates" supports acting on the
  bands, and even then the score is an ordering, not a churn probability.
- Keep contract data inside the report folder; no uploads without the user's go-ahead.
- Read-only: no notices sent, no records changed.

## Anti-patterns

- Telling the user "you can still cancel" for a missed window without reading the contract's
  notice clause.
- Counting business days with a calendar-day formula.
- Calling an account healthy because the score is green while its champion just left.
- Reading an escalator ("fees will increase by 7%") as a cap: a 3% quote is then short, not "within cap".
- Testing today's score against past churn, or a score taken the month before churn: use the fixed lead.
- Quoting NRR without saying the period and how starting ARR was established.

## Grounded in

- Renewals and expansion (timeline, usage renewals): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/renewals-expansion.md
- Customer success (health inputs by business model, calibration): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-success.md
- Customer health score spec (inputs, bands and actions, lift table, AUC): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/customer-health-score-spec.md
- Health score churn lift (the back-test method): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/health-score-churn-lift.md
- Net revenue retention: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/net-revenue-retention.md
- Gross revenue retention: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/gross-revenue-retention.md
- Commitment burn rate: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/commitment-burn-rate.md
- Renewal opportunity lead time: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/renewal-opportunity-lead-time.md

## References

- `references/guide-inputs.md`: columns, templates, prep run, config keys. Load before mapping columns.
- `references/guide-workflow.md`: every step's detail. Load before reading a report section or explaining a value.
- `references/guide-outputs.md`: every output file and key, and the lenses. Load when reading the CSVs or JSON.
- `references/method.md`: every rule, default and limit, and the config keys.
- `references/sources.md`: the sources behind each rule and the repos the ideas came from.
  Load method.md when a threshold or default needs its source, sources.md when asked where a rule comes from.
