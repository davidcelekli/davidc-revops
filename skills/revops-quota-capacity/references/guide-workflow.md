# Quota and capacity: scope and full workflow

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The five questions the skill answers, how it splits work with `revops-territories`, the full workflow with every metric definition read in step 3, and the lenses, moved verbatim from SKILL.md.

## What the skill answers

Answer five questions from a company's own roster, bookings and comp plan:

1. **Can the team hit the target?** Bottom-up capacity from measured productivity, ramp and attrition, next to the
   top-down target, with the gap turned into a hiring line.
2. **Are quotas set from capacity?** Over-assignment, quota against capacity, ramp relief, attainment of ramped
   reps over a whole period, quota-to-OTE by segment, and the quarterly split against seasonality.
3. **Does the comp plan pay for the right behaviour?** A credit-table audit (automatic renewals, step-ups, renewal
   basis, self-serve), accelerators, clawbacks, SPIFF length and cost, double credit, end-of-quarter bunching, and
   a draft one-pager per role.
4. **Does the plan of record need a reforecast?** Inside the plan year: the year so far against the plan's own
   phasing, hires, attrition rate and capacity model.
5. **Can this plan change be made as written?** For each country where sellers work, what the law requires before
   a comp-plan change takes effect, and whether the files show it was done. Not legal advice: it lists the steps,
   never rules on legality.

Every finding carries its metric, the definition used, the value, the threshold with its source, and the rows
behind it. A value the files can't support says "not assessed", never a guess.

The skill reads files only. It never changes a CRM, HRIS or comp tool, never sends a plan, and never contacts
anyone.

## Shared with revops-territories

`revops-territories` keeps a lighter capacity check beside its balance work. The two share some things:
- role mapping and `quota_roles` (AE and AM)
- the ramp date maths (start + ramp months × 30.44 days)
- the attainment base (ramped for the whole window)
- the hire and backfill lead times (3 months)

Their capacity totals differ on purpose. Territories uses quota × attainment × a linear ramp; this skill uses
measured productivity (median bookings of ramped reps), a ramp curve measured from cohorts, and measured attrition.
For the plan, the quotas and the pay, quote this skill. For which rep owns which accounts, use territories.

## Workflow

1. **Check the files.** Which inputs exist, and which sections will be "not assessed" (no bookings: no measured
   productivity, ramp or attainment; no comp plan: no credit audit; no target: no gap).
2. **Run:**
   ```bash
   python3 scripts/quota_capacity.py --roster roster.csv --bookings bookings.csv [--comp-plan comp_plan.json] \
     [--potential potential.csv] [--acknowledgements acknowledgements.csv] [--config config.json] \
     [--as-of YYYY-MM-DD] --out quota-report/
   ```
   On the skill's sample data (from the pack root):
   ```bash
   python3 skills/revops-quota-capacity/scripts/quota_capacity.py \
     --roster skills/revops-quota-capacity/sample-data/roster.csv \
     --bookings skills/revops-quota-capacity/sample-data/bookings.csv \
     --comp-plan skills/revops-quota-capacity/sample-data/comp_plan.json \
     --potential skills/revops-quota-capacity/sample-data/potential.csv \
     --config skills/revops-quota-capacity/sample-data/config.json --as-of 2026-12-31 \
     --out skills/revops-quota-capacity/examples
   ```
   The same command (and `--prep --roster ... --bookings ... --potential ... --out .../examples/prep`)
   regenerates `examples/`; a test fails when they are stale. The in-year scenario (as of 2027-06-30) regenerates
   `examples/in-year/`:
   ```bash
   python3 skills/revops-quota-capacity/scripts/quota_capacity.py \
     --roster skills/revops-quota-capacity/sample-data/in-year/roster.csv \
     --bookings skills/revops-quota-capacity/sample-data/in-year/bookings.csv \
     --comp-plan skills/revops-quota-capacity/sample-data/in-year/comp_plan.json \
     --config skills/revops-quota-capacity/sample-data/in-year/config.json \
     --acknowledgements skills/revops-quota-capacity/sample-data/in-year/acknowledgements.csv --as-of 2027-06-30 \
     --out skills/revops-quota-capacity/examples/in-year
   ``` `tools/make_quota_capacity_data.py` rebuilds the
   sample data.
3. **Read the report critically before writing anything.** It opens with `## Findings` (high, medium, review).
   - **Periods.** The plan year starts at `plan_start`. "Last year" is the 12 months before it: attainment,
     productivity, attrition, bunching and the credit-table evidence all read that window. A timestamp keeps the
     date written in the export; it is never converted to UTC.
   - **Productivity** is the median credited bookings (quota types, default new and expansion) of quota-role reps
     ramped before the window opened and in seat to its end, by role, and by segment where at least 3 such reps
     exist. Never the sum of quotas.
   - **Ramp** is measured from hiring cohorts. For each tenure quarter: the median, over reps seen for that whole
     quarter, of their bookings divided by what ramped peers booked over the same calendar months. A heavy
     fourth quarter therefore doesn't read as faster ramp.
     - It counts as measured when every quarter up to the one reaching 90% has 3+ reps. Otherwise the default
       linear ramp is used (6.2 months for AEs, 3.0 for SDRs and BDRs).
     - Capacity uses the measured curve. The attainment base still uses `ramp_months`. When the measured ramp is
       3+ months longer, a review finding says so: set `ramp_months` to it and rerun.
     - Bookings are read as covering from the first of the month of the first booking.
   - **Attrition** is measured per role: leavers in the window / average headcount at the 12 month starts, split
     voluntary, involuntary and promotion. Under 10 average heads is marked small sample.
   - **Capacity** is computed month by month over the plan year, per seat: ramp share × productivity / 12 ×
     the chance the seller is still there at the yearly attrition rate. A departure (from the rate or a known end
     date) is backfilled `backfill_lead_months` later by a hire who ramps from zero. Planned hires start
     `hire_lead_months` after approval. Gross capacity drops attrition and backfill. RREs (ramped rep
     equivalents) = net capacity / productivity.
   - **Gap and hires:** target - net capacity; hires = gap / what one `hire_role` hire approved at plan start
     delivers this year, rounded up. The top-down side gives deals needed (target / average new deal) and, with
     a `win_rate`, opportunities needed. With no win rate it says "not assessed", never a fixed coverage multiple.
   - **Utilisation:** last year's actual credited bookings / capacity re-run on last year's actual roster.
   - **Attainment** counts only quota-role reps ramped before the window opened (start + ramp months ≤ window
     start) and in seat to its end. A rep hired 13 months before the plan is still ramping in the window and is
     left out. Everyone left out is listed with the reason. Without `prior_quota`, last year is measured against
     the roster quota, and the report says so.
   - **Quota-to-OTE** is not compared for a rep still ramping at plan start (a ramp quota is lower on purpose).
   - **Comp audit rows** are `flag`, `review` or `ok`; only `flag` and `review` become findings.
   - **Quarter-end discount** (in QC-PAY-1's evidence and the timing section) is the list-value-weighted mean,
     Σ(list value × discount) ÷ Σ list value with list value = amount ÷ (1 − discount), with the median beside it;
     100% credits and bookings of zero or less are left out. It is read on the booked amount, not the whole contract.
   - **Reforecast triggers** run only when `--as-of` is inside the plan year; before it they say "not assessed".
     The plan sections then read the plan as built (the roster at plan start plus planned hires), and four
     triggers compare the year so far with it: bookings pace against the plan's own quarterly split (planned-to-date)
     at consecutive month-ends, planned seats still empty after their expected start, leavers against the plan's
     attrition rate, and year-end coverage rebuilt from today's roster. The report also shows bookings against the
     model's own capacity to date; the pace trigger uses planned-to-date. Never a fixed coverage multiple.
   - **Plan change rules** (`law_<CODE>` rows) need a country column and a comp plan. Only `flag` and `review`
     rows exist; a step the files show done is "recorded" in the report's table. Read the source column: each row
     names the instrument and article or ruling. UK s.104I commencement is not confirmed; EU obligations bind through
     national law. Hand the table to employment counsel; never tell the user a change is lawful.
   - **Signed plan acknowledgements** (with `--acknowledgements`): sellers who signed the version in force on or
     before the day ÷ quota-role sellers in seat that day, at the effective date and 30 days later, by country and
     state. A signature on last year's plan, an undated one, or (California) one without a receipt doesn't count; a
     joiner is due by their start date. The US rows then use the measured effective-date rate; without the file they
     show the typed share labelled "as stated in the comp plan, not measured".
4. **Write the deliverables** from the report, the CSVs and `comp_one_pager.md`. Every blank (___) in the
   one-pager is something the files don't say: ask, don't fill.

## Lenses (detected from the data, or set in the config)

| Lens | How it is detected | What changes |
|---|---|---|
| Early stage | fewer than 5 quota reps in seat, or under 4 quarters of bookings | the report suggests objectives, logo counts or six-month adjustable quotas before annual ones, and reads medians and the ramp curve as small samples |
| Product-led or hybrid | self-serve bookings | the self-serve credit rule is required; quota should be sized to include what is credited |
| Usage-based pricing | consumption or commit bookings | each role's `quota_measure` must say committed or consumed revenue; the MongoDB case is cited |
| Seat or subscription | neither | quota on new and expansion ARR |
| Segment (SMB, mid-market, enterprise) | the roster's segment | quota-to-OTE bands: about 3x SMB, 4-5x mid-market and enterprise |
| Role (AE, AM, SDR, SE, CSM) | the roster's role | who carries a bookings quota; ramp by role; attrition by role |

## Rules

- Capacity comes from measured productivity, ramp and attrition, never from the sum of quotas.
- Attainment counts only reps ramped for the whole period. Report median and spread, not the mean alone.
- SDR and other non-bookings quotas are never added to bookings capacity or quota.
- Amounts are never summed across currencies. Other-currency rows are left out and named.
- A missing comp plan, target or win rate is "not provided" or "not assessed", never a pass.
- Label every threshold with its source (`references/method.md`). Where sources disagree (over-assignment under
  5% vs about 20%), the report shows the range and the pack default edge.
- Read-only: no records changed, no plans sent.
- Reforecast triggers compare the year with the plan's own assumptions. A reforecast is a new named version beside
  the plan of record, never an edit of it; quotas change only through the plan's written relief rule.
- Not legal advice: the plan change check lists the steps the law in each country requires and what the files
  show. It never rules on legality, and an inference in the sources is worded as a question for counsel.

## Anti-patterns

- Calling quota × heads "capacity".
- Planning on mean attainment: a few large reps hide a weak middle.
- Using a fixed 3x or 4x pipeline coverage as the top-down plan.
- Judging a ramping rep on a ramp quota against a full-quota OTE band.
- Telling the user their plan is fine because the comp section is empty.
- Changing quotas mid-year to fix a forecast: reforecast the number as a new version and use the relief rule.
- Overwriting the plan of record with a reforecast, so nobody can see how far the year moved.
- Telling the user a plan change is lawful because no row was flagged: a country outside the table, or a step the
  files can't show, is not a pass.

## Grounded in

- GTM planning, quotas and compensation: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/gtm-planning-quotas.md
- Capacity coverage: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/capacity-coverage.md
- Quota attainment: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/quota-attainment.md
- Quota-to-OTE ratio: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/quota-to-ote-ratio.md
- Compensation plan that pays for the wrong behaviour: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/comp-pays-wrong-behaviour.md
- Plan kept after its assumptions broke: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/plan-not-reforecast.md
- Reforecast trigger matrix: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/reforecast-trigger-matrix.md
- Comp plan change checklist: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/comp-plan-change-checklist.md
- Sales comp plan one-pager: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/sales-comp-plan-one-pager.md
