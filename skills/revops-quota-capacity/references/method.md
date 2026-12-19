# Method: formulas, defaults and sources

Source labels as in the wiki: [research], [survey], [practitioner], [vendor], [filing], [operator] (the
maintainer's anonymised interviews, via the wiki), [standard] (a statute, court ruling, directive or accounting
standard, read at its official source) and [pack default] (this pack's own choice, with no study behind its size). Where the wiki marks a claim `unsourced`, it is used here only as reasoning and is labelled so.
Publisher, title, date and URL for each source are in `sources.md`. Every threshold can be changed in the config.

## Config keys

| Key | Default | What it does | Label and source |
|---|---|---|---|
| `plan_start` | first of the month after `--as-of` | first day of the plan year; "last year" is the 12 months before it | input |
| `target` | null | bookings target for the plan year | input |
| `currency` | most common in roster and bookings | the plan currency; other currencies are left out | input |
| `quota_roles` | `["AE", "AM"]` | roles that carry a bookings quota | [pack default], the same as `revops-territories`; capacity by role: Kellogg [practitioner] |
| `quota_types` | `["new", "expansion"]` | booking types counted toward quota, attainment and productivity | [operator] credit table: new business and upsell pay in full |
| `ramp_months` | 6.2 | default linear ramp when none is measured | [survey] Bridge Group 2026, AE average |
| `ramp_months_by_role` | `{"SDR": 3.0, "BDR": 3.0}` | default ramp per role | [survey] Bridge Group 2025, SDR average |
| `expected_attainment` | null | only when no ramped rep's productivity can be measured: quota × this | input |
| `attrition_by_role` | `{}` | overrides the measured yearly rate for a role | input |
| `hire_lead_months` | 3 | months from approval to start for a planned hire | [practitioner] Kellogg, RevOps Impact: allow about three months to hire |
| `backfill_lead_months` | 3 | months from a departure to the backfill's start | [practitioner] same three months; Kellogg: backfill time |
| `planned_hires` | `[]` | approved hires: role, segment, approved date, count | input |
| `hire_role` | `"AE"` | the role the hiring line is sized for | input |
| `win_rate` | null | top-down opportunities needed = deals needed / win rate | input; never a fixed coverage multiple (wiki fixed-coverage-rule) |
| `avg_deal_size` | null (mean new deal last year) | top-down deals needed = target / this | input |
| `over_assignment_band` | `[0.0, 0.25]` | sum of quotas / target - 1 outside this is a finding | [pack default] edges. Below 0 quotas don't cover the target. 0.25 is the top of the 11-25% band 44% of companies sat in (Kellogg, one 2017 slide [practitioner]); about 20% typical (Kellogg [practitioner]); 15-20% [operator]; under 5% (Alexander Group [research]). The sources disagree; the report quotes all of them |
| `quota_ote_bands` | SMB `[2.5, 3.5]`, Mid-market `[4, 5]`, Enterprise `[4, 5]` | quota / OTE outside the segment's band is a finding | [practitioner] Lemkin: about 3x SMB, 4-5x mid-market and enterprise; ±0.5 around "about 3x" is a [pack default]. Context: [survey] Bridge Group 2026 median 4.6; [practitioner] Skok: 5x+ |
| `review_triggers` | `[0.30, 0.80]` | share of ramped reps at quota under 0.30 or over 0.80 is a finding | [practitioner] Cichelli: review under 30% on track or over 80% above quota |
| `ramp_min_reps` | 3 | reps needed in a tenure quarter to measure the curve there | [pack default] |
| `ramp_reached` | 0.9 | the curve share read as ramped | [pack default]; the wiki: the first quarter at about 100% (Kellogg [practitioner]) |
| `ramp_quarters` | 6 | tenure quarters measured | [pack default] |
| `min_reps_segment` | 3 | ramped reps a segment needs for its own productivity | [pack default] |
| `seasonality_weights` | `[0.5, 0.3, 0.2]` | weights of past years, latest first | [operator] latest year weighted most; the sizes are a [pack default] |
| `seasonality_tolerance_pts` | 5 | the plan's quarterly split vs weighted history, in points | [pack default] |
| `quota_quarter_split` | null | the plan's split, e.g. `[25, 25, 25, 25]` | input |
| `bunching_days` | 14 | "the last weeks" of each quarter | [pack default] |
| `bunching_ratio` | 2.0 | flag when the last-weeks share is this many times an even spread | [pack default]; the signal is Larkin [research] and Guidewire [filing] |
| `discount_gap_pts` | 5 | the finding adds "with deeper discounts" at this gap | [pack default]; Larkin [research] |
| `spiff_max_weeks` | 4 | a SPIFF longer than this is a finding | [vendor] Forma.ai: typically 2-4 weeks |
| `spiffs_per_year` | 3 | more SPIFFs than this is a review finding | [vendor] Forma.ai: about 2-3 a year |
| `spiff_budget_share` | 0.10 | SPIFF cost above this share of the commission budget is a finding | [vendor] Forma.ai: 5-10% |
| `clawback_days` | `[60, 120]` | a clawback window outside this is a review finding; none is a flag | [vendor] QuotaPath: most often 60-120 days; CaptivateIQ [vendor]: 6-12 months for subscriptions |
| `double_credit_max` | 0.10 | double credit allowed or measured above this is a finding | [practitioner] Alexander Group: 10% or less as a starting point |
| `accelerator_max` | 2.0 | a top accelerator above this multiple of the base rate is a finding | [pack default] edge. Battery [practitioner] gives 1.25/1.35/1.5x tiers; Larkin [research]: steep accelerators led to deal timing and discounting |
| `potential_band` | 0.15 | quota share / potential share outside ±this is a review finding | [practitioner] ±15%, the same band as `revops-territories` uses for territory potential |
| `early_stage_reps` | 5 | fewer quota reps in seat reads as early stage | [pack default] |
| `date_order` | `"auto"` | `dmy`, `mdy` or `auto`: how `03/04/2026` reads (see Day/month order) | input |
| `small_sample` | 10 | fewer reps marks a distribution or an attrition rate as a small sample | [pack default] |
| `plan_version` | null | the plan of record's name ("FY2027 plan of record v1, approved 2026-12-01"); a reforecast is named beside it | input; Kaemingk [practitioner]: give a revised plan a distinct name; Workday Adaptive Planning [vendor]: lock a version as the budget of record |
| `replan_pace_band` | 0.10 | T1 fires when bookings to date are below (1 - band) x planned-to-date; T4 fires when projected coverage is below 1 - band | [pack default], as in the wiki's reforecast trigger matrix |
| `replan_months` | 2 | T1 needs the pace below the band at this many complete month-ends running | [pack default]; the wiki's reforecast trigger matrix: consecutive month-ends, so one bad month doesn't trigger a re-plan |
| `replan_seat_grace_months` | 1 | T2 fires when a planned seat is still empty this long after its expected start | [pack default] |
| `replan_attrition_ratio` | 1.5 | T3: leavers since plan start at this multiple of the plan's allowance... | [pack default] |
| `replan_attrition_min_extra` | 2 | ...and at least this many more than it expected, so one leaver in a small team doesn't fire | [pack default] |
| `replan_high_coverage` | 0.85 | QC-PLAN-1 is high when T4 fires and projected coverage is under this, else medium | [pack default] |

Keys left out keep their defaults. `ramp_months_by_role`, `quota_ote_bands` and `attrition_by_role` merge with
the defaults. An unknown key or a value of the wrong kind stops the run with a JSON error naming it (exit 1).

## Reading the data

- **Columns:** one column per field, chosen once per file: the config's `columns` first, then built-in names.
- **Dates:** ISO, `YYYY-MM`, US, day-first and text dates. A timestamp
  keeps the calendar date written in it (`2026-12-31T23:30:00-08:00` is 2026-12-31): the export's local date
  decides the period, never a UTC conversion.
- **Day/month order:** one order per file. Only dates that read one way (`25/03/2026`, `03/25/2026`) vote; ISO dates,
  impossible ones (`45/13/2026`) and `03/04/2026` don't. Two thirds of the votes [pack default] decide, and the odd
  values are left unread and listed: 2 against 1 is decided, 3 against 2 and 1 against 1 are not. A file with no vote,
  or an undecided one, takes the order the run's other files agree on, and a note says so. When they disagree or none
  tells, it is read month first: the assumption, the number of dates it touches and the setting stand at the top of
  the data notes. In an undecided file a date with one reading keeps it. Only an undecided file that no other file
  settles, with more than 5% of its rows [pack default] on a date with two readings, is withheld: a file the run needs
  (roster) stops it with an error that names the setting, any other file is left out and what needs it says "not
  assessed" and why. `date_order` in the config (`dmy`: 03/04 is 3 April; `mdy`: 4 March; `auto`) always wins. A time
  after the date (`01/02/2026, 10:15 AM`) is fine.
- **Numbers:** `.` decimal point, optional `,` thousands, a currency sign or code, a trailing `k` or `m`,
  `(5,000)` as negative. A code or `€`/`£` in the cell names its currency. A bare `$` leaves it to the currency
  column.
- **Deal type:** renewal, then expansion (expansion, upsell, cross-sell, add-on, existing), then new: "New product for
  existing customer" is an expansion.
- **Not measured is not 0:** with no bookings that measure productivity, capacity, coverage and the gap are "not assessed".
- **Currency:** one plan currency. Bookings in another are left out and named with their total; reps whose quota
  is in another currency are named. A quota and OTE in different currencies give no ratio.
- **Country:** an optional roster column (`country`, `country_code`, `work_country`, `location_country`), ISO-3166
  alpha-2 (`UK` reads as GB). A US state is written `US-CA`, or as a separate `state` column beside country `US`.
  Anything else is kept as written and named in the plan-change check; it is never guessed.
- **Segments:** SMB/small, mid/MM, enterprise/ent/strategic/major map to a quota-to-OTE band. Ambiguous words
  ("Commercial", "Velocity", "Large") are not guessed: prep asks, and `quota_ote_bands` can name them.
- **Roles:** role words map to AE, AM, SDR, BDR, SE or CSM, as in `revops-territories`. A blank or unknown role
  is counted as quota-carrying and listed when the person has a quota, this year's or last year's.
  Without one there is nothing to count, so they are left out of capacity and quotas, and listed.
- **Booking types:** new (new business, new logo), expansion (upsell, cross-sell, add-on, existing business), renewal;
  HubSpot's stored values `newbusiness`, `existingbusiness` and `renewal` read the same way. Also auto_renewal
  (auto-renewal, evergreen), step_up (contracted step-up, escalator), self_serve (self-serve, PLG, online),
  consumption (usage, overage), commit. A blank type is new. Others are counted toward nothing and listed.
- **Duplicates:** a booking row identical in deal_id, rep, date, amount and type is counted once. A deal_id
  credited to two reps is kept for both and measured as double credit. A repeated roster rep keeps the first row.
- **Bad rows:** an end date before the start date drops the rep from every rep-level figure (listed). A booking
  for someone not on the roster is kept out of rep figures (listed). A negative booking is netted as a reversal.

## Formulas

**Windows.** Plan year P = [plan_start, plan_start + 12 months). Last year W = [plan_start - 12 months,
plan_start).

**Ramped by.** start + ramp months × 30.44 days (whole days), the same as `revops-territories`.

**Attainment** [wiki quota-attainment: Kellogg, Tunguz, Alexander Group]. Per rep: credited bookings of
`quota_types` in W / quota (`prior_quota` if given, else `quota`). Included only if the role carries a bookings
quota, ramped by ≤ start of W, and in seat to the end of W. Reported: count, share at 100%+, median, 25th and
75th percentile (linear interpolation), mean (for contrast), and the share of credited bookings from the top 20%
of reps (Ebsta and Pavilion: 14% of sellers produced 80% of revenue [vendor]).

**Steady-state productivity** [Kellogg; Tunguz: median, not mean]. The median credited bookings in W of the
reps in the attainment base, per role, and per role and segment where `min_reps_segment` such reps exist. With
no bookings at all it is not measured (never 0). Fallback: median quota of the role × `expected_attainment`.

**Ramp curve** [wiki rep-ramp-time; Kellogg].

- **Who counts for tenure quarter q:** every rep of the role who started on or after the data start and was in
  seat for that whole quarter, which ended before the plan start. The data start is the first of the month of
  the first booking.
- **share_q** = the median over them of (credited bookings in the quarter / the peer base for the same calendar
  months).
- **Peer base:** the median credited bookings, over those months, of reps in the same role who were ramped by
  the quarter's start and in seat to its end. Segment peers are used where `min_reps_segment` exist. With no
  such peers, or peers who booked nothing, it falls back to a quarter of the role-and-segment productivity.
- **Measured ramp** = 3 × the first q with share ≥ `ramp_reached`, if every quarter up to it has `ramp_min_reps`.
- **Capacity** uses the measured curve (the quarter's share, and 1 from the ramped quarter on), else the linear
  default: min(1, months / ramp months).

Reading each tenure quarter against peers over the same months is the pack's refinement [pack default], so a
seasonal quarter or another segment's steady state doesn't distort the curve.

The attainment base keeps the configured `ramp_months`, which avoids a loop: the curve's base depends on the
attainment base. When the measured ramp is 3+ months longer, a review finding (QC-RAMP-1) tells the user to set
`ramp_months` to it and rerun.

**Attrition** [wiki seller-attrition-rate; Bridge Group]. Leavers in W / mean headcount at W's 12 month starts,
per role; voluntary, involuntary and promotion counted apart (from `leave_type`).

**Capacity** [wiki capacity-coverage; Kellogg RREs]. For each quota-role seat in seat at any point in P, at each
month's mid-point m (the 15th):

```
contribution(m) = alive(m) × ramp_share(tenure at m) × productivity / 12
alive           = (1 - a)^(1/12) per month (a = the role's yearly attrition), 0 after a known end date
backfill        = each departure's probability × ramp_share from (departure month + backfill_lead_months)
gross           = the same with a = 0 and no backfill (known end dates kept)
RREs            = net capacity / productivity (counted from seats, so a productivity of 0 still shows the people)
```

The backfill's own attrition is not modelled (a small overstatement, said here). Planned hires start at approved
+ `hire_lead_months` and follow the same formula.

**Capacity coverage** = net capacity / target. Under 1 is a high finding.

**Hires** = ceil((target - net capacity) / capacity of one `hire_role` hire approved at plan start), using the
role's median productivity across segments.

**Utilisation** [Kellogg; Polychrome: bookings-to-capacity around 0.8 in mature teams, practitioner] = actual
credited bookings in W / capacity re-run over W on the actual roster (known starts and ends, no assumed
attrition).

**Top-down** [operator: plan from both ends; wiki fixed-coverage-rule]. Deals needed = target / average deal size
(config, else the mean new-business deal in W). Opportunities needed = deals needed / `win_rate`, or "not
assessed".

**Over-assignment** = sum of annual quotas of quota-role reps in seat at plan start / target - 1.
**Quota vs capacity** = sum of quotas / net capacity of the reps holding them - 1. Planned hires' capacity is left
out, since they carry no quota yet. Above the band's top edge is a high finding: quota wasn't set from capacity
(Kellogg: quota = productivity capacity + an explicit over-assignment).

**Ramp relief** [comp one-pager: quota relief for new hires]. A rep still ramping at plan start whose quota is at
or above the median quota of ramped peers in the same role and segment.

**Quota-to-OTE** [wiki quota-to-ote-ratio] = quota / OTE per quota-role rep in seat at plan start, against the
band for the segment. Reps still ramping at plan start are not compared. Segments with no band get no verdict;
the report gives the 4.6 survey median as context.

**Seasonality** [operator; Guidewire]. Credited bookings by fiscal quarter for each complete past fiscal year the
data covers (from the data start, the first of the first booking's month) (up to as many years as weights), shares per year, then the weighted mean, latest year first.
Compared with `quota_quarter_split` when given.

**End-of-quarter bunching** [Larkin; wiki comp-pays-wrong-behaviour]. Over W's four fiscal quarters: credited
bookings in each quarter's last `bunching_days` / all credited bookings, divided by those days' share of the
quarter's days. The average discount in those days against the rest is **list-value-weighted**, as the wiki metric
average-discount-by-band defines it: Σ(list value × discount) ÷ Σ list value, where list value = booked amount ÷
(1 − `discount_pct` ÷ 100), which equals 1 − Σ booked ÷ Σ list. The median of the per-booking discounts sits beside it
(summary `discount_tail_median`, `discount_rest_median`). Bookings of zero or less are left out, and so are 100% credits
(`discount_pct` of 99.5 or more, the deal desk's edge; counted in `discount_credits_left_out`). Until 2026-12-18 this was
the simple mean of per-booking discounts; on the sample that moved the last weeks from 18.6% to 18.5% and the rest of
the quarter from 9.8% to 10.0%. "With deeper discounts" is added at `discount_gap_pts`. Where this differs from the wiki:
only the week-of-quarter cut is made here (deal size, segment and approval-level bands are `revops-deal-desk`'s
`--discount-bands`), and the discount is on the booked amount, since a booking row carries no contract term, so a
ramped multi-year deal is read on the value booked rather than the whole contract.

**Credit-table audit** [operator credit table; eChai; WorldatWork; the comp one-pager]:

| Check | Flag when |
|---|---|
| credit:auto_renewal | a role's credit rate on automatic renewals is above 0. The evidence gives last year's auto-renewal bookings and the commission at `base_rate_pct` |
| credit:step_up | a credit rate on contracted step-ups is above 0 |
| credit:renewal_basis | renewals earn credit and `renewal_basis` is "full" or not stated. The evidence gives renewals and the increase on them (amount - prior_amount) |
| credit:self_serve | self-serve earns credit and `self_serve_rule` is empty |
| retention_measure | no role earns credit on renewal or expansion |
| accelerators | the top multiplier is above `accelerator_max` (review: accelerators with no `single_deal_cap`) |
| clawback | no `clawback_days` (review: outside `clawback_days` band) |
| quota_measure | usage lens and the role's `quota_measure` doesn't say committed or consumed |
| double_credit / double_credit_measured | `double_credit_pct` or the measured share above `double_credit_max` |
| mid_year_change | `effective_date` is not the plan start (a16z: never change a plan mid-year [practitioner]) |

**Plan change rules by country** (rows `law_<CODE>` in `comp_audit.csv`). Not legal advice: the check lists what the
law in each seller's country requires before a plan change takes effect and whether the comp plan's `change` block
shows it was done. It never rules on legality. It runs only with a country column and a comp plan, for quota-role
sellers in seat at plan start or after. Each row is `flag` (the files show a required step was not done) or
`review` (the files can't show it, or counsel must look); a step the files show done is listed as "recorded" in the
report's table and makes no row. The effective date is the plan's `effective_date`, else the plan start.

| Check | Row when | Source [standard] |
|---|---|---|
| law_DE | structure changed, works council yes (flag) or unknown/not stated (review), and no agreement on or before the effective date | BetrVG §87(1) Nr. 10, §87(2); §87(1) Nr. 6 for monitoring tools |
| law_DE | targets communicated (else announced) after the effective date, or no date (review) | BAG 17.12.2020, 8 AZR 149/20; BAG 19.02.2025, 10 AZR 57/24 |
| law_NL | structure changed, works council yes (flag) or unknown (review), no consent on or before the effective date | WOR art. 27(1)(c), (2)-(5); art. 2(1) |
| law_NL | structure changed and no written change clause, or not stated (review) | BW 7:613; HR 11.07.2008, ECLI:NL:HR:2008:BD1847 (the facts were a change of role: applying it to pay is an extension) |
| law_FR | structure changed, formula contractual (flag) or not stated (review), agreement share under 1 or not stated | Cass. soc. 28.01.1998, n° 95-40.275; Code du travail L2312-8 only as a question for counsel |
| law_FR | targets after the effective date, or no date (review) | Cass. soc. 02.03.2011, n° 08-44.977 |
| law_GB | structure changed (review) | ERA 1996 ss.1(4)(a), 4; Employment Rights Act 2025 s.28 (new s.104I; commencement not confirmed) |
| law_US-CA | signed and receipted rate at the effective date under 1 (flag); with no acknowledgements file, the typed `signed_share` under 1 (flag) or not stated (review) | Cal. Labor Code §2751 |
| law_US-NY | signed rate at the effective date under 1 (flag); with no acknowledgements file, the typed `signed_share` as for California | NY Labor Law §191(1)(c) |
| law_EU | any EU member state present and pay criteria not published (review) | Directive (EU) 2023/970 arts. 3(1)(a), 6, 7, 9, 34 |
| law_scope | countries the table doesn't cover (EU states other than DE, NL and FR included: the EU row covers only the directive), a US seller with no state, a blank country (review) | none: check local law |
| law_accounting | structure changed (review) | IFRS 15 paras 91-94, 99; ASC 340-40-25-1 to 25-4 |
| law_change_details | no change block while the plan changes mid-year, or the block doesn't say whether the structure changed (review) | not provided is not a pass |

**Signed plan acknowledgement rate** [wiki signed-plan-acknowledgement-rate] (`--acknowledgements`, summary
`plan_acknowledgement`, `acknowledgements.csv`, report section "Signed plan acknowledgements"). Written only when the
file is given; without it the outputs are as before, and the US rows show the comp plan's typed `signed_share` labelled
"as stated in the comp plan, not measured".
- Input: one row per signature, `rep, plan_version, signed_date`, optional `receipt_date`. The version in force is the
  comp plan's `plan_version`, else its `plan_name` (matched ignoring case and spacing); the run stops if the comp plan
  names neither, or has no `effective_date`.
- Rate = sellers with a signature on the version in force dated on or before the day ÷ quota-role sellers in seat that
  day (start on or before it, no end or an end on or after it). Measured at the effective date and again 30 days later
  (`ACK_RECHECK_DAYS`, the wiki's recheck), by country and US state, and overall. A check later than `--as-of` is "not
  due yet" (null), never 0%; a country with no seller on the plan that day has a null rate.
- A signature on another version, one with no date, or (California, when the file has a receipt column) one with no
  receipt doesn't count. Without a receipt column California counts signatures, says the receipts can't be shown, and
  a 100% rate is a review, not recorded. New York shows the seller's signature only: the employer's countersignature and
  the three-year retention are not in the file.
- Each seller in seat between the effective date and the run date gets a status in `acknowledgements.csv`: signed on
  time (by the effective date, or by the start date for a later joiner), signed late, signed another version only,
  signed with no date, signed with no receipt, not signed. `unsigned` lists every status that isn't a signature in
  time or late; `late` lists the late ones. Rows for people not on the roster are set aside and named in the notes.
- The law_US-CA and law_US-NY status follows the effective-date rate (the 30-day rate when nobody was on the plan that
  day); the typed share, when it differs, is named as not used. Other countries are reported without a threshold.

Left out on purpose, as the fact base marks them unconfirmed or open: whether BetrVG §87(1) Nr. 11 reaches the money
value of a quota-attainment plan (a question for counsel), the inference that the money value per commission point
is not co-determined, the UK common-law rule that a variation needs consent (no primary source opened), and other US
states. A row is `flag` or `review` (finding medium or review), never `ok`, so no row reads as a ruling that a change
is lawful.

**In-year reforecast triggers** (`replan.csv`, summary `replan`, finding QC-PLAN-1). Only when `--as-of` falls inside
the plan year (after `plan_start`, before its end); otherwise "not assessed" and a null `replan` block. A month is
complete when the as-of date is on or after its last day; bookings to date run to the end of the last complete month.
The plan sections of the report then read **the plan as built**: the roster as it stood at plan start (later starts set
aside, later end dates not yet known) plus the planned hires, so a filled planned seat is never counted twice.

| Trigger | Measured | Plan assumption | Fires when |
|---|---|---|---|
| T1_pace | credited quota-type bookings to date by quota-role reps | planned-to-date = target x the share of `quota_quarter_split` in the months elapsed, each quarter spread evenly over its months (an even split when none is given) | bookings are below (1 - `replan_pace_band`) x planned-to-date at each of the last `replan_months` complete month-ends. "Not assessed" with fewer months or no target |
| T2_seats | planned seats still empty `replan_seat_grace_months` after their expected start (approved + `hire_lead_months`) | seats expected in seat by the as-of date | any. Seats are filled earliest expected first by the earliest roster start of the same role (and segment, when given) on or after approval; each start fills one seat. The capacity the empty seats were meant to deliver this year is the plan's own per-hire capacity |
| T3_attrition | quota-role leavers with an end date after plan start, up to the as-of date | the plan's yearly attrition rate per role x average heads at the month starts so far x months elapsed / 12 | measured >= `replan_attrition_ratio` x expected and measured - expected >= `replan_attrition_min_extra`. Roster starts since plan start that fill no planned seat are listed as unplanned backfills |
| T4_projection | bookings to date + the capacity model over the months left, rebuilt from the roster as it stands (leavers gone, actual starts in, each overdue empty planned seat starting at as-of + `hire_lead_months`; a seat not yet due keeps its expected start) | the target | projected / target < 1 - `replan_pace_band` |

The report also shows bookings to date against the model's own net capacity to date (the plan as built, summed
through the last complete month); the pace trigger uses planned-to-date. A leaver's seat counts again only when a
replacement is on the roster or still planned; the model's attrition and backfill still apply to the seats left.
QC-PLAN-1 is high when T4 fires and projected coverage is under `replan_high_coverage`, else medium when any trigger
fires. `triggers_fired` is 0 when the triggers ran and none fired, null when they did not run. The response is a
reforecast issued as a new named version beside the plan of record, never an edit of it; quotas change only through
the plan's written relief rule (a16z [practitioner]: never change a plan mid-year).

**SPIFFs** [Forma.ai, vendor]. Weeks = (end - start + 1 day) / 7. Flag: no end date, ending before it starts, a
run of 52+ weeks, or more than `spiff_max_weeks`. Cost share = cost of SPIFFs running in the plan year /
`commission_budget`.

**Potential** [Alexander Group: quota from territory potential]. Per quota rep in seat at plan start with a
potential row: (quota / team quota) / (potential / team potential).

## Lenses

| Lens | Detected | Source |
|---|---|---|
| Early stage | fewer than `early_stage_reps` quota reps in seat, or under 4 quarters of bookings | Tunguz [practitioner]: objectives, logo counts, six-month adjustable quotas |
| Hybrid / product-led | any self-serve booking | eChai [practitioner] |
| Usage-based | any consumption or commit booking | a16z [practitioner]; Gill on MongoDB [practitioner]; MongoDB 10-K [filing] |
| Segment | roster segment mapped to SMB, Mid-market or Enterprise | Lemkin [practitioner] |

## Limits

- Productivity is last year's median. A team whose product, price or market changed needs `expected_attainment`
  or a judgement on top.
- The ramp curve needs hires who started after the bookings begin. With few hires it falls back to the survey
  default, and the report says which one it used.
- The model is an expected value. It gives no range, and it doesn't model the backfill's own attrition.
- Quota-to-OTE bands are one practitioner's rule. The survey median and another practitioner (5x+) disagree; the
  report shows all three.
- No source compares quotas on committed and consumed revenue. The usage lens asks the question; it doesn't
  answer it.
