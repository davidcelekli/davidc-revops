# Guide: inputs and intake

The full input tables, profile axes, answers format and the shared intake, column-name and prediction scripts, moved verbatim from SKILL.md. Paths in backticks are relative to the skill folder (`skills/revops-complete-audit/`), as in SKILL.md; markdown links are relative to this file.

## Inputs

| Input | Needed? | Notes |
|---|---|---|
| Company profile (JSON) | Required | Segments on seven axes (below), the company's name, optional `skip_questions` (`{"SAL-Q13": "reason"}`), `fiscal_year_start_month` (1-12) and `revenue_unit` (such as `"ARR"`). |
| Answers (JSON) | Required for the report | Question ID → answer text, the failure modes heard, and optional evidence; optional maturity level per area. |
| Evidence files | Recommended | CRM exports, stage settings, price book, contracts, invoices, ticket exports, org charts. Read them to answer questions; don't guess. |
| `--data` and `--skills-root` | Optional | A folder of exports and the folder holding the sibling skills, to run them (`--run-skills`); or `--evidence` with their output folders. See "How this skill uses the others". |
| `--as-of` date | Optional | Printed in the report. The scripts never read the clock. |
| `--stages 1,2` | Optional | Audit only these stages (1 marketing … 6 operating system). The report excludes answers and maturity scores belonging to other stages. |

Profile axes and values (slugs of `references/wiki/segments/*.md`). Any axis can take a list. A
company running more than one motion (self-serve plus sales-assisted) lists each motion and
`hybrid-motion` too, so hybrid-only questions are asked:

| Axis (aliases) | Values |
|---|---|
| `size` (`stage`, `company_size`) | `early-stage`, `smb`, `mid-market`, `enterprise` |
| `motion` (`sales_motion`) | `plg`, `inside-sales`, `field-sales`, `hybrid-motion`, `partner-channel` |
| `model` (`pricing_model`, `business_model`) | `seat-subscription`, `usage-based`, `hybrid-pricing`, `transactional`, `services-heavy`, `marketplace` |
| `offering` | `software-platform`, `api-product`, `data-product`, `physical-product`, `professional-services` |
| `complexity` (`deal_complexity`) | `simple-deal`, `complex-deal` |
| `data-sensitivity` (`data_sensitivity`) | `low-data-sensitivity`, `sensitive-data` |
| `market-focus` (`market_focus`) | `horizontal-saas`, `vertical-saas` |

For a company outside SaaS, leave `market-focus` unset. Record the industry, buyer calendar,
commercial event and revenue unit in the interview notes. A marketplace needs buyer and seller
cohorts, a distributor needs sell-in and sell-through, and a services team needs staffed delivery
capacity alongside bookings. For each distinct motion, agree what counts as a qualified event,
which system records it, and which owner controls it before comparing rates. Use the matching
segment page from `references/wiki/CONTEXT.md` to choose the measures.

Answers format:

```json
{
  "answers": {
    "SAL-Q03": {"answer": "Discount comes up on the first call; managers approve in chat.",
                "heard": ["early-discounting", "unclear-discount-authority"],
                "evidence": "opportunity export, discount field by stage"},
    "ICP-Q03": {"answer": "No territories yet.", "skip_condition_met": true},
    "LLC-Q01": "Written lead stages, signed by sales and marketing."
  },
  "maturity": {"sales": {"level": 1, "evidence": "stages moved on activity"}, "deal-desk": 2}
}
```

- `heard` may only name failure modes in that question's **Listen for** line (slugs as in the plan).
- `skip_condition_met: true` means this answer meets the "Skip if: XXX-Qnn found …" condition that
  other questions place on it; those questions then drop out of the plan.
- `maturity` keys are area slugs, codes (`SAL`) or titles; levels 0–4. Only the 13 funnel areas
  have a rubric. Connective topics are judged by findings, never scored.

Invalid input (unknown question, a heard failure that isn't in Listen for, a level outside 0–4, a
segment on the wrong axis, a typo'd key) prints every error as JSON and exits 2 without writing.

## Intake, column names and predictions

Three shared pieces let the skills read a company's own files without renaming columns first.

**Column names.** Every Python skill script that reads CSVs loads `scripts/revops_columns.py`, a
shared copy. It adds everyday synonyms to each script's own header list ("Deal Ref" for the deal id,
"Closed On" for the close date, "Deal Size" for the amount) and, when one exists, the company's
mapping from `.revops/profile.json` in the working folder or the file `REVOPS_PROFILE` names. A
synonym only fills a field the script already reads, and never a name the script uses for something
else. A script's own `--prep` config `columns` still wins for that script.

**Intake.** `scripts/intake.py` describes the files once and asks only for what it cannot infer:

```bash
python3 scripts/intake.py describe --data deals.csv --data open.csv --goal "forecast this quarter"
python3 scripts/intake.py describe --data jobs.csv --set outcome="Booked Hours" --set role=projects
python3 scripts/intake.py route --goal "which renewals will churn?"
```

`describe` guesses each file's role (opportunities, leads, accounts, invoices, projects …), its
id, dates, outcome column, period, date format and currency, writes `.revops/profile.json` (the
schema is `references/company-profile.schema.json`; the audit reads the same file and ignores the
intake keys) and prints JSON: the skill to run, the wiki search terms for that skill's
`scripts/wiki.py`, and the `predict.py` command for the question. It exits 3, listing the missing
fields, when it cannot guess one; answer with `--set name=value` or `--set file.csv:name=value`.
Confirm each guess with the user before relying on it.

**Predictions.** `scripts/predict.py` learns from past records with a known outcome and predicts
the open ones, with the drivers and a range for each:

```bash
python3 scripts/predict.py --history deals.csv --open-values "Open" --id "Deal Ref" \
  --outcome Result --positive Won --period Quarter --baseline-by Stage --weight "Deal Size" --out out/
```

It holds back the latest periods, fits on the earlier ones, and compares with a simple average
(and with the group average or "no correction" when given). It uses the model only when it wins
most held-back periods by at least 2%; otherwise it says plainly that it did not beat the simple
average and predicts that average. Columns filled in after the outcome (close date, loss reason,
final amount) are left out. Report the verdict line and the backtest table with any prediction;
a range from one company's history is not a forecast commitment.
