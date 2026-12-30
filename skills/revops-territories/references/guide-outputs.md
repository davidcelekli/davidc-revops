# Territories: outputs

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every output file with its columns, the capacity check and the recommendation format, moved verbatim from SKILL.md.

## Outputs

Hand back the `territories-report/` folder and a summary in chat:

1. **Segment options** (`segment_options.csv`): per dimension and scope, coverage, staffing, and
   whether win rate, deal size, cycle and retention separate. Separating means clearing an effect
   floor and a false-discovery correction across every cut tested, against company-level label
   shuffles. Also the recommended primary, secondary and named tier, each with its specialisation
   gain and coverage cost. When nothing separates, the report says "size bands as a convention;
   no dimension separates outcomes". `win_rate_by_group` and `retention_by_group` give each group's
   rate with its n and 95% interval ("small sample" under 30 deals); quote them with any rate you
   report, so a 68% on 20 deals isn't read like one on 200. `metrics_separating` is 0 both when a
   cut was tested and nothing separated and when it couldn't be tested, so read the last column,
   `separation`: "tested, none separate (k of 4 measures tested)", "not tested (reason)" or "n of k
   measures separate" (JSON: `separation_status`, `measures_tested`, `separation_note`). The
   applied segmentation on all accounts is in `segments.separation.applied`; tested with nothing
   separating is evidence its segments don't predict deals, not tested is no evidence.
2. **Balance scorecard** (`balance_scorecard.csv`): per rep, the territory name, peer group,
   companies, tier-weighted count, potential, pipeline, pipeline ÷ quota, pipeline coverage (pipeline ÷
   remaining ramp-adjusted target, `low`/`ok` against the multiple the team's own win rate needs: the count rate, or the value rate
   only when lost deals carry real amounts, whichever is lower; or `not assessed` without 20 closed
   deals in the last year), ramp, trailing 12-month
   bookings and attainment, customers (ARR above 0), the largest company's share of the book
   (above 40% flags a concentrated book), % vs the peer mean and the ±15% band. Per group: CV,
   max/min and the verdict.
3. **Move list** (`moves.csv`): account, from, to, reason, potential, handover note. Roll-ups and
   holds are listed too, plus `review` rows: off-segment companies with a suggested rep (spread over the
   group; a house owner's or non-seller's companies wait for the decision on that owner), and
   companies missing the segment value.
4. **Before/after** (`before_after.csv`): each rep's book before and after.
5. **Capacity check**: capacity vs target for quota-carrying roles, the gap, quota assigned vs
   target, and hires by the quarter the role opens (each starts `hire_lead_months` later) including
   backfills for the attrition rate the user gives ("no attrition assumed" at 0, with what one
   departure would cost). Attainment counts only reps ramped for the whole trailing year. Quota-to-OTE
   is checked per rep against an SMB band (about 3x) or a mid-market/enterprise band (4-5x). Also the
   idle owned account rate (with `last_activity_date`) and a "territories may be premature" note for
   five or fewer quota reps. Ask for their trailing rep attrition; never supply a rate. Bridge Group reference numbers
   are shown as reference only. When quotas cover under 0.8x of the target the report leads with
   "set or raise quotas before hiring" and shows hire counts only as conditional on quotas staying
   as they are; counts above 3x the current team are marked "not a plan". Hires that would take the
   team past 1.5x today's are shown as the size of the gap: first check target, quotas and ramp. Lead
   with the quota point or that check, not the hire count.
6. **Rules of engagement draft.**
7. **Recommendations**: at most 3 "this week", the rest "this quarter". Each has what, why (the
   finding), expected effect as a direction or range (never an invented number), owner, effort
   (S/M/L) and the measure that shows it worked. Mark segmentation, moves, hires and leaver
   options as decisions for the user.
