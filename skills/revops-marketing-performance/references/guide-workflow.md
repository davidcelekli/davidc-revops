# Marketing performance guide: workflow and method

What the skill does and does not do, the full workflow with how to read every section of the report, and the formulas in short, moved from SKILL.md. Paths in backticks are relative to the skill folder.

## About this skill

Answer two questions from a company's own exports: is marketing judged on pipeline quality rather than lead
volume, and is pipeline credit recorded once? Every finding carries its metric definition, the threshold with its
source, and the rows behind it. A value the files can't support says "not assessed" and why, never a guess.

Attribution is reported as what it is. Sourced-by (who created the demand) is read as it stood at creation;
influence (touches) is a separate, overlapping figure; first-touch, last-touch and linear credit are shown side by
side and never presented as the fact of who sourced a deal.

The skill reads files only. It never changes a CRM, marketing automation or ad account, never re-tags a record and
never contacts anyone. It doesn't settle a credit dispute: it shows the change, when and by whom, for a person to
decide.

## Workflow

1. **Check the files.** Tell the user which sections will be "not assessed" and what unlocks them (no touches:
   no influence or models; no spend: no CAC; no gross margin: no payback; no history or original column: no
   credit-change check).
2. **Run:**
   ```bash
   python3 scripts/marketing_performance.py --opportunities opportunities.csv [--history source_history.csv] \
     [--touches touches.csv] [--spend spend.csv] [--revenue revenue.csv] \
     [--customer-revenue customer_revenue.csv] [--leads leads.csv] \
     [--signups signups.csv] [--as-of YYYY-MM-DD] [--config config.json] --out marketing-report/
   ```
   On the sample data (from this skill's folder):
   ```bash
   D=examples/data; python3 scripts/marketing_performance.py --opportunities $D/opportunities.csv \
     --history $D/source_history.csv --touches $D/touches.csv --spend $D/spend.csv --revenue $D/revenue.csv \
     --leads $D/leads.csv --signups $D/signups.csv --config $D/config.json --as-of 2026-12-01 --out examples/report
   ```
   The same command (and `--prep` without `--config` and `--as-of`, `--out examples/prep`) regenerates the
   examples; a test fails when they are stale. `tools/make_marketing_performance_data.py` (at the pack root)
   rebuilds the sample data. A small book with COGS and customer revenue is in `examples/unit_economics/data/`
   (opportunities, spend, revenue, customer_revenue; `--as-of 2026-12-01`); its `unit_economics.csv` is kept beside it.
3. **Read the report critically before writing anything.** It opens with `## Findings` (high first), then
   `## Attribution rules used`, which states every rule the numbers rest on: quote it with the numbers.
   - **Sourced share** is by sourced-by value at creation, on opportunities created in the period (the twelve
     complete months before the as-of month), renewals left out, value and count both. Blanks ("not recorded") and
     channel or import values ("not mapped") are rows of their own, so the table adds up to 100%.
   - **Influenced** overlaps with every source and is never added to sourced. When the three models disagree on
     the top channel, the report says so: never quote one model's channel ranking as fact.
   - **Credit changes**: "changed after creation" on a closed-won deal is high severity. "Set at creation" (within
     a day [pack default]) and case or spacing differences are not flagged. A channel change is not a credit change.
   - **Channels** are ranked on win rate x average won value / median won cycle, new business only. Lead count is
     shown beside the rank, not used. Channels with fewer than 10 closed deals [pack default] are listed, not ranked,
     whatever their win rate. Channels with enough closed deals and no win rank last, with index 0.
   - **MQL acceptance** counts decided MQLs only, by MQL month; undecided ones are "no decision". The 30% rejection
     trigger comes from a template whose author calls it a placeholder: say so.
   - **Payback** is on gross profit, S&M lagged one quarter, by segment only when spend carries a segment
     (never allocated). Programme CAC by channel is not fully loaded: compare channels with each other only.
   - **Lifetime value** is measured gross profit at 12 and 24 months per cohort. The lifespan version is a projection:
     quote its assumed lifespan with it. The magic number needs sales and marketing spend together.
     Above 10 [pack default] it is marked "check the inputs": ask whether revenue and spend use the same unit
     and currency and cover the same company before quoting it or CAC payback.
   - **Spend ratio** is shown with each benchmark's population and base (ARR vs revenue); it is not a verdict.
4. **Write the deliverables** from the report and the CSVs, with the rule beside every number.

## Method

The formulas, in short (every rule, default and source is in `references/method.md`):

- Sourced pipeline share = value (and count) of opportunities created in the period with that sourced-by value at
  creation / all opportunities created in the period, renewals out.
- Influenced = at least one touch from 180 days before creation [pack default] to close; reported beside sourced.
- Channel index = win rate x average won value / median won cycle days, relative to all channels.
- MQL acceptance = accepted / (accepted + rejected), by MQL month; 70% or more (operator; vendor template 70-90%).
- Spend ratio = trailing-twelve-month marketing (and S&M) spend / revenue for those months, or ARR.
- CAC payback (new-customer ARR, months) = S&M lagged one quarter / (new-customer ARR x gross margin) x 12; targets
  12 / 18 / 24 months for SMB / mid-market / enterprise (Bessemer). Not the dashboards' CAC payback (net new ARR):
  the wiki's cac-payback-period page lists both, so the label names the revenue term.
- Free-to-paid = sign-ups paying within six months, mature cohorts; PQA to opportunity within 30 days
  [pack default], with the share contacted beside it.

