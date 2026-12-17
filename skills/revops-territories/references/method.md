# Method: how `territories.py` segments, balances and moves

Source labels: [research], [practitioner], [company], [vendor], [pack default] (definitions in
`../../revops-icp-scoring/references/method.md`). [research firm] is a survey firm, between
[research] and [practitioner]; [consultancy] likewise. [convention] is a standard statistical
technique. "(excerpt)" means only a search excerpt was read. Every key below can be changed in
`--config` (a JSON object).

**Percentages:** for every percentage key (`band_pct`, `disruption_accounts_pct`,
`disruption_potential_pct`, `winrate_gap`, `retention_gap`, `fdr_q`, `expected_attainment`,
`min_coverage`, `staff_share`, `named_share`, `named_flag_share`, `tier_shares`,
`rep_attrition_pct`, `concentration_share`, `quota_cover_min`), a value of 1 or
more is a percentage and a value under 1 is a fraction.
So 15 and 0.15 both mean 15%, 105 means 105%, and **1 means 1%** (write 100% as 100). The report
prints how it read `expected_attainment`.

## 1. Data checks and clean-up

- **Row order:** rows are sorted after reading, so the order of a file never changes a result.
- **Encoding:** UTF-8 first, then Windows-1252. A file that is neither stops with a JSON error.
- **Duplicates:** the same account ID twice, or the same domain under a new ID.
  - The survivor is the row with an owner, then the most filled-in row, then the lowest ID.
    Blanks are filled from the repeat.
  - Duplicate rows with different owners are flagged in the report as a conflict to confirm.
  - Open pipeline, ARR or a lock on the dropped row carries over.
  - The dropped ID points to the kept one, so history and `--locks` still match.
  - Rows with a parent ID are never merged by domain, because subsidiaries often share the
    parent's domain.
- **Roll-up:** every account maps to its top parent through the parent ID chain. Parent IDs not in
  the file and parent loops are counted, not guessed; accounts in a loop are left unrolled (each
  stays its own company) and listed. A company (parent plus subsidiaries) has one
  owner: the parent's rep, or the rep holding most of its potential if the parent has none.
  Subsidiaries go to the parent's rep: Clay [company].
- **Parsing:** numbers accept `$` (and the prefixed dollars A$, AU$, C$, CA$, US$, NZ$, HK$, S$,
  SG$, MX$, R$; other letters before `$`, such as `ZZ$5`, are unreadable), commas, `K`/`M`/`B` (`$2.5B`) and bands (`51-200` becomes
  125.5, the midpoint). Dates accept ISO, slash dates and text such as `Mar 10, 2026`.
  - Day/month order is decided once per file, before any row is read (`scripts/date_order.py`, the same rule in
    every skill). `date_order` in the config (`dmy`, `mdy`) always wins. Otherwise each date that is real one way only
    (25/03, 03/25) votes, and at least two thirds of the votes decide; an impossible date (31/02) and an ISO date don't
    vote, and each date that isn't real in the chosen order is listed and left blank.
  - Under two thirds the file is undecided (a date with one possible reading is read that way). It, and a file with no
    vote, follow the order the other files (accounts, reps, history) agree on. When none tells, or they disagree, the file
    is read month-first. The data notes name the files followed or the assumption first, with the number of dates it
    affects and the config key.
  - Only when an undecided file is settled by no other file and more than 5% of its rows have a two-way date [pack
    default] are none of its dates used, and what rests on them (ramp and capacity, attainment and win rate, idle
    accounts) is "not assessed". `data.date_check` has the votes.
  - An order set in the config is followed, not judged, but when it makes more than 5% of a
    column's dates impossible, what rests on that column is not assessed. The note gives the number of dates and
    says that the columns may be written in different orders ("auto" reads each its own way). At 5% or under the figures
    stand and the dates are listed. `date_order` takes one value for all columns, not one per column.
  - Anything unreadable is counted per field and left blank.
- **Countries and ZIPs:** country names are normalised (`USA`, `United States` → `US`). Numeric US
  ZIPs are left-padded to 5 digits (`2134` → `02134`), which spreadsheets often strip.
- **Locks:** a `locked` column or a `--locks` file. The file needs an ID column (`account_id`,
  `account`, `id` and similar); without one the run stops with a JSON error. Any non-blank lock
  value locks the account except an explicit `no`, `false` or `0`. Lock IDs that match no account
  are listed, and the report counts the locks applied.
- **Rep status:** `active` values such as resigned, on leave, terminated, inactive and leaving mark
  a rep as not active.
- **Outcomes:** `won`, `Closed Won`, `closed-won` and the like become won; `lost` variants become
  lost; `churned`, `cancelled` and `not renewed` become churned. Anything else is open and counted
  in the report.
- **Scales:** a fit or engagement score where every value is 1 or less is read as 0-1 and
  multiplied by 100; the report says so.
- **Engagement (the pack's shared scale, also used by the ICP skill):** a 0-100 score is high from 67,
  medium from 34, low below; the words high, hot, active and yes are high, medium and warm are medium,
  low, cold and no are low; blank is unknown. The cut points are a [pack convention] with no published
  source. A column named `intent` is **not** read as engagement: third-party intent is a different signal. Percentages in the config follow the rule at the top.
- **Missing inputs:** a check whose input is missing is "not assessed" and listed in the report.
  Without history there is no outcome test; without a roster there is no ramp, quota or capacity.
  Without a pipeline column there are no open-pipeline locks. History without an outcome, amount,
  cycle or rep column marks the checks that need it. A rep with no start date is counted as fully
  ramped and listed in the report.

## 2. Potential per account

| Case | Potential | Label in the data |
|---|---|---|
| A `potential` column value | used as given | supplied |
| No potential, headcount (or revenue) known | min(headcount, 10,000) × fit score / 100 (if a fit score exists), scaled by the median ratio of supplied potential to this proxy | proxy |
| Nothing usable | 0, counted | not assessed |

Headcount stands in for seats because seats drive SaaS revenue: Tunguz [practitioner]. The
10,000 cap stops a few giants dominating: [pack default]. Revenue is converted to headcount with
the file's median revenue per employee. If no row has supplied potential, potential is an index,
not money, and the report says so.

**Tiers for tier-weighted counts:** top 20% of companies by potential are tier A (weight 3), the
next 30% tier B (weight 2), the rest tier C (weight 1): [pack default].

## 3. Segment explorer

| Dimension | Levels | Source |
|---|---|---|
| `size_band` | Startups under 100 employees, Mid-market 100-999, Enterprise 1,000+ (parent headcount) | a common convention, not a standard: ZoomInfo says there is no universal rule [vendor, excerpt]; Clay segments on parent headcount [company] |
| `size_class` | Enterprise: 1,000+ employees or revenue of $250M+; Startup: under 50 employees or funding stage pre-seed, angel, seed or Series A; else Commercial | [pack default] |
| `region`, `country`, `state`, `zip3`, `metro`, `time_zone` | each tested as its own flat dimension, so a row never mixes levels; `metro` and `time_zone` only when the file has the column, else "not assessed (no column)" | Salesforce lists geography among five territory types [vendor]; finer geography as the company scales: Mostly Metrics [practitioner] |
| `industry`, `sub_industry`, `naics` | NAICS starts at 6 digits and rolls up to 4, 3, then 2 until a group carries a book | Salesforce [vendor]; Alexander Group lists industry as a design input [consultancy] |
| `use_case`, `company_type` | as in the file, or inferred from the website by the agent and labelled `inferred` | Alexander Group's inputs include seller expertise [consultancy]; the levels are a [pack default] |
| `named_tier` | Named = the top 5% of companies by potential; Territory = the rest. Only assessed with at least 20 companies (`named_min_companies`) | Clay carves out its largest accounts separately [company]; 5% and 20 are [pack default] |

**One full book** in a scope = the scope's potential ÷ the active reps in it (for a group of the
applied segmentation, the reps whose roster segment matches). Groups below one book roll up their
hierarchy; flat dimensions merge small groups into "Other" (a generalist book).

**Can it be staffed?** Yes if at least two groups (Other included, missing excluded) each carry a
full book and together hold 70%+ of the scope's potential [pack default].

**Is the data there?** Coverage = share of companies with a value. A primary dimension needs 80%+
coverage [pack default].

**Does it separate outcomes?** (history only) Per group, on the groups before small ones merge:

| Measure | Records | Minimum per group | Effect floor |
|---|---|---|---|
| Win rate | won and lost deals | 20 deals | 10 points between the best and worst group |
| Deal size | median won amount | 10 won deals | best ÷ worst ≥ 1.5 |
| Cycle | median days to close, won deals | 10 won deals | longest ÷ shortest ≥ 1.5 |
| Retention | won companies that later churned | 20 companies | 10 points |

All [pack default]. A measure "separates" only if the effect clears the floor **and** it survives
a false-discovery correction across every test run:

1. **Unit of shuffling: the company.** Group labels are shuffled across companies, so all of a
   company's deals move together. For dimensions outside the size family the shuffle stays
   **within size bands**, so a group that only looks different because it holds bigger companies
   doesn't count. Permutation tests are a standard technique [convention].
2. **Statistic:** Σ n × (group rate − overall rate)² for rates; the max ÷ min median ratio for
   sizes and cycles.
3. **Adaptive shuffles:** each test gets `permutations` = 200 shuffles first and stops early once
   `stop_hits` = 10 shuffles reach the observed value (the p-value is then too large to matter).
   Tests that could still pass are re-run with ⌈m ÷ q⌉ + 1 shuffles (m = number of tests), capped
   at `permutation_cap` = 20,000. Each test has its own seed (from `seed` = 1 and the test's name),
   so results don't depend on test order. All [pack default].
4. **Benjamini-Hochberg** false-discovery correction at `fdr_q` = 0.05 over every test assessed:
   all dimensions, all scopes and all four measures [convention for the method; q is a pack
   default]. A test under its effect floor is counted in the family with p = 1.
5. **n and 95% interval per group** for the two rates (win rate; the share of won companies that
   churned, shown as "churned"): a Wilson score interval [convention], in the JSON as `interval_95`
   next to `by_group` and `n`, in `segment_options.csv` as `win_rate_by_group` and
   `retention_by_group`, and in the report's secondary line. A group under `small_sample` = 30
   deals [pack default] is marked "small sample". The interval treats deals as independent; deals of
   one company aren't quite, so read it as a little too narrow. The verdict still comes from the
   permutation test and Benjamini-Hochberg, not from the intervals.

**Recommendation:**
- Primary: the dimension with 80%+ coverage that can be staffed and separates the most measures
  (ties: lowest p, then the order in the table).
- If no dimension separates (or there is no history), the report says "size bands as a
  convention; no dimension separates outcomes", and `primary_basis` in the JSON is `convention`.
- Tested vs not tested: every option carries `separation_status` (`separates`,
  `tested_none_separate` or `not_tested`), `measures_tested` (null when not tested) and
  `separation_note` (why a cut or measure wasn't tested: no history, no column, fewer than 2 groups
  big enough). `segment_options.csv` ends with the same as one `separation` cell, and the report
  lists "Tested, none separate" and "Not tested" cuts separately. `segments.separation.applied` holds
  the applied segmentation on all accounts: `tested_none_separate` there is the data's answer to
  "do our segments predict the deal?" (wiki failure mode segments-dont-predict-deals).
- Secondary: every other dimension is re-tested inside each group of the applied segmentation. The
  candidate must separate **win rate** there, have 80%+ coverage and be staffable; the lowest
  win-rate p wins (e.g. industry within Enterprise).
- Each recommended dimension gets a **specialisation gain vs coverage cost** line: the gain is the
  effect size of each measure that separates; the cost is the extra peer groups it creates and,
  for non-geographic dimensions, how many regions each group spans.
- A named tier is suggested when the top 5% of companies hold 25%+ of potential [pack default],
  and only with at least 20 companies.

The user confirms the segmentation before any move is acted on. `--segment-by primary[,secondary]`
applies it:
- The primary sets the peer groups.
- The secondary splits them into combined peer groups (`Enterprise / Fintech`) wherever 2 or more
  active reps share the combination; a rep whose combination has fewer than 2 reps stays in the
  primary group [pack default]. The report lists the combined groups.
- A dimension named explicitly with coverage under 80% is refused with a JSON error naming the
  coverage. Without `--segment-by`, low size-band coverage falls back to the roster segments, or to
  one peer group, and the report says so.
- Companies with no value for the primary are kept out of balancing and listed in `moves.csv`
  (`action = review`, type `missing segment value`) for a separate assignment step.

## 4. Balance

Peer group of a rep = their roster segment if it matches a group of the applied dimension, else the
group holding most of their potential. Reps marked inactive are left out (their books go to the
rules of engagement).

| Test | Default | Source |
|---|---|---|
| Main metric (`balance_on`) | potential (or `tier_weighted`, `pipeline`) | balance potential so performance can be judged fairly: Zoltners and Lorimer [research]; similar TAM per territory: Mostly Metrics [practitioner] |
| Each rep vs the peer-group mean | within ±15% | **adapted** from Zoltners and Lorimer's ±15% band, which was for *workload*, not potential [research, 2000, mostly field sales] |
| Coefficient of variation | ≤ 0.25 fine, 0.25-0.30 watch, ≥ 0.30 rebalance | Umbrex [practitioner, weak: no data cited], **adapted from workload per capacity** to potential |
| Group verdict | "rebalance" if any rep is outside the band, CV ≥ 0.30 or max/min above 1.5; "watch" if CV is 0.25-0.30; else "fine" | [pack default] combining the three tests |
| Largest ÷ smallest book | ≤ 1.5 | [pack default]; no source gives a number |
| Peer group size | under 10 reps → "indicative only" | Umbrex [practitioner] |
| Pipeline coverage | open pipeline ÷ the rep's remaining ramp-adjusted target, against the multiple the team's own win rate needs (section 6b); "not assessed" without enough history | Kellogg [practitioner]; the wiki's pipeline-coverage metric and fixed-coverage-rule failure mode. Replaces a fixed 3-5x of annual quota. |
| One rep, one segment | companies outside the rep's primary group are counted and listed in `moves.csv` as `review` rows with a suggested rep (the least-loaded rep of the right group) | Mostly Metrics [practitioner] |
| Trailing bookings | trailing 12-month won amount and attainment per rep, shown in the scorecard | [pack default] |
| Customers per book | companies in the book with ARR above 0, shown per rep, not tested | [pack default] |
| Largest company's share | the biggest company's share of the rep's potential; above 40% (`concentration_share`) the book is flagged as concentrated, with a candidate to consider a named-account owner or a co-owner | [pack default]; no source gives a number |
| Ramp-adjusted share | the rep's share of group potential if shares followed ramp; shown per rep, and a ramping rep at or above it receives no balance move (section 5) | [pack default] |
| Ramp-adjusted capacity | quota × ramp factor today, shown per rep | QuotaPath, Lative [vendor] |
| Account load | companies per rep shown next to published ranges, not tested: Clay 60 / 50 / 45 [company]; Umbrex SMB 150-300, mid-market 50-150, enterprise 15-40 [practitioner, no source cited] | |

Without activity or call-time data the skill can't measure workload as Zoltners and Lorimer did.
Every report says so.

**House or catch-all owners** [pack default]. A CEO, founder or "house" user often owns whatever no
rep was given. Balanced like a rep, that book sets the peer mean and drains into moves. An active
owner is flagged as a likely house or catch-all owner (`house_account = likely` in the scorecard, and
in the report and `balance.house_owners`) when all of these hold:
- no quota and no roster segment (an owner missing from the roster has neither);
- the largest book in their peer group, by companies or by the balance metric;
- at least one other rep in the group has a quota or a segment, so a run with no roster, or a roster
  with neither column, flags nobody.

With `exclude_house_owners` true (the default), flagged owners are left out of the peer-group mean,
CV, verdict, fair share, the off-segment suggested rep and balance moves (as donor and recipient).
Their own `potential_vs_peer_mean` and `in_band` are read against the other reps' mean, so a
catch-all book shows how far it sits from a real rep's book. Roll-ups and off-segment `review`
rows still apply to their companies, but those rows wait for the decision on that owner: they are not in
the off-segment recommendation. Ordinary reps keep the same `in_band` rule; only the mean they
are compared with no longer includes the house book. Set `exclude_house_owners` to false to
balance flagged owners like any rep (they stay flagged).

**Leaders who own a few accounts** [pack default]. The wiki's [territory potential balance](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/territory-potential-balance.md)
compares territories of one team, so a CEO with a handful of accounts isn't in the average, however small the book.
Role and quota in the roster decide, for active owners with no quota:

| Role | Left out when |
|---|---|
| company leader (CEO and other C-level, chief ... officer, founder, president, managing director, chair, owner) | someone else has a quota; or, when the files have no quotas at all, the roster gives them no segment and they own fewer than half as many companies as the median of the other owners [pack default] |
| sales leader (VP, head of, sales director or manager, team lead), or a title from another function (finance, operations, engineering, IT, marketing, HR, legal, support, admin ...) | others have a quota, nobody with the same title has one, and the roster gives them no segment |

- Anyone with a quota stays, whatever the title: a player-coach or a founder who carries a number is a rep. So
  does a seller with a blank quota, anyone whose quota can't be read, and a known role such as AE, AM, SDR or CSM.
- A title on neither list ("BDM", "Hunter", "Vendedor") with a blank quota is a question, not an answer: the owner is
  counted and named under "to confirm". So is a leader in files with no quotas whose book is like the others'.
- If only leaders own accounts (company or sales leaders, whatever the titles) they are the sales team, and nobody is
  left out.
- With no role in the files nobody can be left out this way, and the report says so. The house-owner rule above
  still applies, because it goes by the size of the book.
- Output: `balance.left_out` (rep, role, reason, companies, potential), `balance.kept_owners` (unclear cases that
  were counted, and why), `balance.role_check`, the `not_a_seller` column in the scorecard, and one line in the report.
  They are left out of the same figures as house owners; `exclude_house_owners` false counts them as reps.

**Currency.** Amounts are summed as written, never converted. The run's currency comes from, in
order: `--currency` (or config `currency`), else the one currency that a `currency` column or the
signs and codes on amount cells (pipeline, ARR, potential, revenue, quota, OTE, deal amount) state:
`CA$`, `€`, `£`, `CAD 545,400`, `1200 EUR`. A bare `$` names no country, so it states no currency.
Printing follows the pack convention (the pipeline-forecast skill's): `$`, `€` and `£` as signs,
any other currency as its ISO code before the figure ("CAD 545,400"). When the files state two or
more currencies the report prints no sign and says once that totals mix currencies; fixed
thresholds such as the large-customer ARR are then written as "50,000 (in the data's currency)".
With no currency stated, amounts keep the `$` and the report says no currency was stated.
`territories_summary.json` carries `currency` (the ISO code, or null) and `currency_check`
(`code`, `source`, `found`, `mixed`, `conflict`).

## 5. Moves

1. **Roll-up first.** A subsidiary owned by a different rep moves to the parent's rep. If it has
   an open deal (or is locked in the file), it is **held** until the deal closes.
2. **Locks.** A company never moves if any account in it has open pipeline or is locked (a
   `locked` column or `--locks` file), or if it is a large customer (ARR of 50,000 or more, in the
   run's currency, `large_arr`) with high
   engagement. Clay keeps accounts with an open opportunity out of *new* books [company]; the pack
   applies the same rule to reassignment, which is an adaptation.
3. **Balance moves**, per peer group, on the same account-level books as the scorecard (a
   held subsidiary stays with its current rep):
   - Donors are reps above the group mean, tried from the most loaded down; if one donor has no
     movable company, the next is tried before the group stops.
   - Recipients are reps below the mean. A ramping rep already at or above their ramp-adjusted
     share (group total × their ramp ÷ the sum of ramps) receives nothing.
   - The donor's least-engaged, then smallest, unlocked company (parent and subsidiaries together,
     in the donor's primary group) moves, without pushing the donor below the recipient. Every
     move goes from above the mean to below it, so the spread never rises.
   - Repeat until every rep is in the band, CV ≤ 0.25 and max/min ≤ 1.5.
   - Or stop when the disruption budget runs out: 10% of the group's companies or 10% of its
     potential [pack default]. The budget is a cap counted in whole companies (10% of 19 companies
     allows 1), so the stop reason states what actually moved: "1 of 19 companies moved (5.3%);
     one more would pass the 10% cap on companies", or the share of the group's potential moved.
   - With `balance_on: pipeline`, accounts with open pipeline are still locked, so only companies
     without pipeline can move. The report says so.
   - Roll-ups run first and can raise the spread; the report notes when they did.
4. **Handover note** on every moved company with ARR at or above `large_arr` (50,000 in the run's
   currency). Zoltners and Lorimer found sales
   to reassigned large accounts fell about 20%, while accounts under $50K a year, and large ones
   with a relationship-transition programme, showed no loss [research]. Their $50K was annual
   sales in a 2000 field-sales study; using it as an ARR cut-off is an adaptation.
5. **`moves.csv`** has one row per account. A company moved for balance lists every account in it
   under the same `company_id`, so applying the file can't split a company. Holds are listed with
   `action = hold`.
6. **Timing.** Apply moves at the start of a year or quarter, not mid-cycle:
   - Mostly Metrics [practitioner];
   - Alexander Group: realign annually [consultancy];
   - Gong: quarter start [vendor];
   - Gradient Works: plan in Q3 [vendor].

## 6. Capacity

**Roles.** Bookings capacity counts only reps in a quota-carrying role: `quota_roles`, default `["AE", "AM"]`
(capacity is planned by role: Kellogg [practitioner]). Role text is read loosely ("Enterprise Account
Executive" is AE, "Sales Engineer" is SE). Reps in a recognised other role (SDR, BDR, SE, CSM) are left out of
capacity, quota vs target and attrition, and listed (`capacity.roles_excluded`); their quotas are meetings or
assists, not bookings. A blank or unrecognised role still counts and is listed (`capacity.roles_unknown_counted`),
so a roster without roles keeps working.

**Ramp by role.** `ramp_months` (6.2, Bridge Group's 2026 AE average [research firm]) applies unless
`ramp_months_by_role` names the role: default `{"SDR": 3.0, "BDR": 3.0}` (Bridge Group's 2025 SDR average
[research firm]). The wiki's rep-ramp-time page prefers a curve measured from the team's own hiring cohorts;
the skill doesn't measure it yet.

```
rep capacity = quota × attainment × average ramp factor over the next 12 months
ramp factor  = months since start ÷ ramp months, capped at 1 (linear)
gap          = target − sum of rep capacity
hires        = gap ÷ (median quota × attainment × ramp factor averaged over the months left)
```

The formula follows QuotaPath and Lative [vendor]: ramped reps plus ramping reps × ramp %,
× quota × attainment. Ramp months default to 6.2, Bridge Group's 2026 average ramp
[research firm]; the linear shape is a [pack default].

**Attainment**, in this order:
1. `expected_attainment` in the config.
2. The median trailing-12-month attainment of reps **fully ramped for the whole window**, from history
   with a rep column: a rep counts only if they started at least their ramp months before the window
   opens (start ≤ as-of − 12 months − ramp months). Reps ramped today but still ramping during the window
   are left out and listed (`capacity.ramping_in_window`): counting them against full quota makes
   attainment look worse than performance and inflates hires (quota-attainment: Kellogg's ramped rep
   equivalents [practitioner]). Only won deals with a readable amount, a date and a rep count; with none,
   attainment is not computed (never 0%).
3. Otherwise capacity is "not assessed". A hire count that can't be computed is shown as "not
   assessed", never as a blank number.

**Attrition buffer** (`rep_attrition_pct`, default 0; a user input, ideally their own trailing rep
attrition, never a benchmark):
- Expected departures = rate × reps with a quota, spread evenly over the 12 months.
- Each departure loses the departed rep's remaining months. A backfill starts `backfill_lead_months`
  (default 3) after the rep leaves and ramps on the same linear ramp, so the loss is quota × attainment ×
  (1 − backfill ramp factor, 0 before the backfill starts) summed over the months left, using the median
  quota. Three months follows the wiki's "allow about three months to hire" (Kellogg; RevOps Impact
  [practitioner]); set it to 0 for the old immediate backfill.
- Capacity is shown net of that loss, with the gross figure beside it.
- Backfills = departures rounded up [pack default]. Each hiring line adds them to the hires the
  gap needs; when the target is covered, a separate candidate says to plan the backfills.
- At 0 the report prints "no attrition assumed" and, for scale, what one departure would cost this year
  (`capacity.attrition.loss_per_departure`), without assuming any rate.

**Hiring lead time** (`hire_lead_months`, default 3 [practitioner: allow about three months to hire]). Each
hiring line is a role opened at that point (the plan-year start, Q2, Q3, Q4); the hire starts lead months
later and ramps from there. Hires assumed to start on the planned date are a named pitfall in the wiki's
capacity-coverage page. Set it to 0 to read the lines as start dates.

**Quota assigned vs target** = sum of active reps' quotas ÷ target.
- Under `quota_cover_min` (0.8, [pack default]) the capacity section leads with "quotas cover only
  N x of target: set or raise quotas before hiring", and `capacity.quota_shortfall` is true.
  Capacity is quota × attainment, so a gap there is mostly quota no rep carries; the hire counts are
  shown as what closes the gap "if quotas stay as they are", and the hiring candidate becomes
  "Set or raise quotas to cover the target before deciding on hires".
- A hire count above `max_hire_multiple` (3, [pack default]) × the active team is flagged
  (`exceeds_team_multiple` on that line, `capacity.max_plausible_hires`) and marked "not a plan":
  no team absorbs that many hires in a year. Such counts stay in `capacity.hires` for the
  arithmetic but are never put forward as a recommendation.
- Two or more hires that take the team past `hire_team_multiple` (1.5, [pack default]) × today's active
  team (`shows_gap_only` and `team_after` on that line) are shown as the size of the gap, not as a hiring
  recommendation. The first step becomes: check the target, the quotas, the ramp and the attainment; the gap that
  is left is then the hiring plan, or the target comes down (wiki capacity-coverage).
- A target below what the same reps booked in the last 12 months is named, so it can be confirmed first.

Bridge Group's 48% of reps at quota is shown as a reference, never used as a default.

**Other checks:**
- Quota-to-OTE is checked per rep against a band for the rep's roster segment: `quota_ote_range_smb`
  2.5-3.5x for SMB and startup segments (a band around Lemkin's "about 3x" for SMB [practitioner]), and
  `quota_ote_range` 4-5x otherwise (Lemkin's 4-5x for mid-market and enterprise [practitioner]; Bridge
  Group's 2026 median is 4.6x [research firm]). The segment is read from its words (startup, SMB, small).
  Reps outside their band are listed (`capacity.quota_to_ote_outside`).
- Hires starting after Q2 add little this year: Mostly Metrics [practitioner].

## 6b. Pipeline coverage

```
coverage  = rep's open pipeline ÷ remaining target
remaining = quota × (ramp factor averaged over the 12 months of the period) − won in the period so far
needed    = 1 ÷ the team's win rate on deals closed in the last 12 months
```

- Every won or lost deal in the history counts, including deals at companies that aren't in the accounts
  file (they are left out of balancing, not out of the team's win rate); deals with no readable close date
  can't be placed in the last 12 months and are said so.
- The win rate by count (won deals ÷ closed deals) is always worked out. The value rate (won amount ÷ closed
  amount) is read only when at least `coverage_value_min_share` (90% [pack default]) of won deals and of lost
  deals carry an amount above zero: many CRMs zero or blank a lost deal's amount, and a value rate on those
  reads close to 100% (1x needed). When both rates can be read, the **lower** one sets the multiple and both
  are reported: one divided by win rate is already a floor (it leaves out slipped deals), so a few large wins
  shouldn't lower it further. Example: 16 of 96 deals won is 16.7%, so about 6x is needed, and a rep at 4x is
  `low` even if the value rate is 37.5%. The basis used is named in the report and summary
  (`pipeline_coverage.basis`, `count_win_rate`, `value_win_rate`).

- The period is 12 months from `period_start` (config, e.g. the fiscal year start), or the next 12 months
  from the as-of date when it isn't given (nothing won yet).
- A rep below the needed multiple is `low`; at or above it `ok`. Reps in non-quota roles, reps with no quota
  and reps with nothing left to close are blank.
- **Not assessed**, with no recommendation, when fewer than `coverage_min_deals` (20 [pack default]) deals
  closed in the last 12 months, when none was won, or when the median won cycle is longer than the days left
  in the period (most open pipeline can't close in it).
- Source: Kellogg [practitioner] via the wiki's pipeline-coverage metric and fixed-coverage-rule failure mode:
  required coverage comes from the team's own history, not a fixed 3x. Kellogg prefers the conversion of
  pipeline open at a fixed point (week 3) because one divided by win rate leaves out slipped deals; with only
  closed deals the skill uses the win rate and calls the result a floor.
- Open pipeline on the accounts file has no close date, so deals beyond the period count too. Clean stale
  deals first: a need well above 3x usually means unclean pipeline (Kellogg).
- `pricing_model` (`usage`, `hybrid` or blank): for usage or hybrid pricing the report notes that coverage
  applies to committed new business only, not consumption expansion (RevOps Impact [practitioner]).

## 6c. Idle owned accounts and team size

- **Idle owned account rate** (needs a `last_activity_date` column): owned accounts with no open pipeline and
  no activity for `idle_days`, of all owned accounts, overall and per rep. `idle_days` defaults to 60 days or
  the median won cycle, whichever is longer: set beyond the sales cycle, 60 days in the wiki's operator
  example [operator]. A blank activity date counts as idle and is counted separately. Accounts owned by
  inactive reps are counted too (LeanData [vendor]).
- **Territories may be premature**: with `round_robin_max_reps` (5 [pack default]) or fewer quota-carrying
  reps, the report suggests round robin or an open pool until ownership matters. "Territories added too
  early" is a failure mode in the wiki's segmentation page [operator].

## 7. Recommendation triggers

| Candidate | Trigger |
|---|---|
| Apply balance moves in a group | any rep outside the band or CV ≥ 0.30 |
| Roll subsidiaries up | any split company |
| Cover a leaver's book (decision) | a rep marked inactive still owns companies |
| Assign unowned companies | any company without an owner (rule: none unowned for more than a week, Mostly Metrics [practitioner]) |
| Specialise within a group | a secondary dimension was found (section 3) |
| Named tier | top 5% hold 25%+ of potential |
| Hire | capacity gap above zero and quotas cover at least `quota_cover_min` of target (hiring lines include backfills; options above `max_hire_multiple` × the team are not proposed) |
| Check target, quotas and ramp first (decision) | as Hire, but the hires would take the team past `hire_team_multiple` × today's |
| Set or raise quotas first | capacity gap above zero and quotas cover under `quota_cover_min` of target |
| Confirm a house owner (decision) | an owner flagged as a likely house or catch-all owner (section 4) |
| Plan backfills | attrition input above 0 and the target is covered |
| Named-account owner or co-owner | a book where one company holds more than 40% of its potential |
| Off-segment clean-up | any company listed in `moves.csv` as an off-segment `review` row with a suggested rep. Left out: companies of a house owner or non-seller (they wait for that decision). Locked companies are counted apart and stay until the lock ends |
| Infer company type / use case | coverage under 80% |
| Pipeline generation | coverage assessed (section 6b) and active reps below the multiple their own win rate needs |
| Stay on round robin (decision) | `round_robin_max_reps` or fewer quota-carrying reps |
| Return idle owned accounts (decision) | any owned account idle for longer than `idle_days` |

At most 3 are "this week"; the rest move to "this quarter" [pack rule from the spec].

## Config keys (all optional)

`size_bands`, `size_labels`, `enterprise_revenue`, `startup_employees`, `startup_funding`,
`named_share`, `named_flag_share`, `balance_on`, `band_pct`, `cv_ok`, `cv_rebalance`, `max_min`,
`min_peer_reps`, `coverage_min_deals`, `coverage_value_min_share`, `period_start`, `disruption_accounts_pct`, `disruption_potential_pct`,
`large_arr`, `tier_shares`, `tier_weights`, `proxy_employee_cap`, `min_coverage`, `staff_share`,
`min_group_deals`, `min_group_won`, `winrate_gap`, `retention_gap`, `size_ratio`, `cycle_ratio`,
`fdr_q`, `permutations`, `permutation_cap`, `stop_hits`, `seed`, `named_min_companies`,
`ramp_months`, `ramp_months_by_role`, `quota_roles`, `hire_lead_months`, `backfill_lead_months`, `idle_days`,
`round_robin_max_reps`, `pricing_model`, `expected_attainment`, `target`, `rep_attrition_pct`, `concentration_share`,
`quota_ote_range`, `quota_ote_range_smb`, `small_sample`, `currency` (ISO code; `--currency` wins), `quota_cover_min`,
`max_hire_multiple`, `hire_team_multiple`, `exclude_house_owners`, `date_order`.

## CSV formula safety

In every CSV the skill writes, a text cell that starts with `=`, `+`, `-`, `@`, a tab or a carriage
return gets a leading `'`, so a spreadsheet shows it rather than running it (an account named
`=HYPERLINK("x")` stays text). Numbers, and text that is only a number such as `+15%`, are left as
they are [convention: OWASP CSV injection guidance].

Engagement given as a 0-100 score counts as high from 67 and medium from 34: the pack's shared engagement
scale (section 1), a [pack convention] the ICP skill uses too.
