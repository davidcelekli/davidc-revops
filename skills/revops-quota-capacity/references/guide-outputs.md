# Quota and capacity: outputs and examples

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every output file with its contents, the chat summary order, and what the worked examples show (planted findings and decoys), moved verbatim from SKILL.md.

## Outputs

`quota-report/`:
- `report.md`: findings, top-down vs bottom-up, capacity by role, ramp and attrition, attainment, quota-to-OTE,
  seasonality and timing, comp audit and SPIFFs, quota vs potential, plan change rules by country, signed plan
  acknowledgements (only with `--acknowledgements`), lenses, data notes
- `capacity.csv`
- `ramp_curve.csv`
- `attrition.csv`
- `attainment.csv` (every rep, `included` and `reason`)
- `quota_ote.csv`
- `seasonality.csv`
- `comp_audit.csv` (the plan change rules as `law_<CODE>` rows)
- `acknowledgements.csv` (only with `--acknowledgements`: one row per seller on the plan, due date, signed and
  receipt dates, status)
- `replan.csv` (trigger, measured, plan_assumption, threshold, fired, detail; header only before the plan year)
- `comp_one_pager.md`
- `quota_capacity_summary.json` (`findings`, each with id, severity, metric, definition, value, threshold,
  source and evidence; `replan` with `triggers_fired`, null before the plan year; `plan_change_law`; `bunching` with
  the list-value-weighted `discount_tail` and `discount_rest`, their medians and `discount_definition`;
  `plan_acknowledgement` only with `--acknowledgements`: rates `by_country` and `overall` at the effective date and
  30 days later, `unsigned`, `late`)

CSV text cells starting with `=`, `+`, `-` or `@` (or their full-width forms), a tab or a carriage return get a
leading `'`.

Summarise in chat in this order:
1. Capacity coverage and the hiring line.
2. Quotas against capacity and the target.
3. Ramped-rep attainment, with its median and spread.
4. Comp-plan flags.
5. In the plan year: which reforecast triggers fired, with measured value against the plan's assumption.
6. Plan change rules: each flag and review by country with its source, as steps for counsel, not a ruling.
7. Anything the user must decide or supply.

## Examples

`examples/` is a full run on the invented sample data in `sample-data/` (built by
`tools/make_quota_capacity_data.py`; every person and company is simulated). It shows:
- capacity at about 94% of a $15M target, with an AE hiring line
- quotas 35% above what the reps holding them can deliver, though only 23% over the target (inside the band)
- 11% of ramped reps at quota (median 74%)
- two Enterprise AEs at 3x quota-to-OTE
- an AE plan that pays full rate on automatic renewals and on full renewals, with a 2.5x accelerator
- a 10-week SPIFF and one with no end date
- an even quarterly split against a Q4-heavy history

The AM plan, the SMB reps at 3x, a hire on a ramp quota and a four-week SPIFF are decoys: they are not flagged.
`examples/prep/` is the prep run on the same files. Run before the plan year, its reforecast and plan change sections
say "not assessed".

`examples/in-year/` is an international team six months into its plan (as of 2027-06-30), run with its
acknowledgements file. It shows:
- bookings at 84% and 80% of planned-to-date at the ends of May and June, one planned Enterprise seat empty since
  April, four leavers against about one the plan allowed, and year-end coverage projected at 79%: QC-PLAN-1, high
- a works council in Germany with no agreement date and a contractual formula in France with 70% agreement (flags),
  California measured at 1 of 2 signed and receipted (50%, against the typed 80%; flag), targets sent after the plan
  took effect (DE and FR reviews), the UK notice, EU pay criteria not published, accounting, and a JP seller the table
  doesn't cover (reviews)
- signed plan acknowledgements: 69% at the effective date and 75% 30 days later; not signed: Ethan Brooks (last
  year's plan only), Jonas Albrecht (no row), Kenji Mori (no date); signed late: Anke Vogel, Harry Clarke and the
  joiner Lucas Moreau

Decoys: a one-month dip in February (rerun as of 2027-03-31: no pace trigger), the planned seat filled in March,
recorded consent and a change clause in the Netherlands, 100% signed in New York (one signature on the effective date,
one with the version in another case), a joiner who signs on her start date, a 2026 leaver with no row, and a row for
someone not on the roster. Without `--acknowledgements` the California row reads the typed 80% "as stated".
