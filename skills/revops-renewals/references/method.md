# Method: rules, defaults and limits

Source labels: [research], [practitioner], [company], [vendor] or [pack default], as defined in
`../../revops-icp-scoring/references/method.md`. A [pack default] is this pack's own choice, with no
named study behind its size. Every threshold can be changed in the config JSON.

## Config file

```json
{
  "buckets": [30, 60, 90],
  "trap_window_days": 30,
  "notice_soon_days": 14,
  "notice_horizon_days": 180,
  "successor_gap_days": 45,
  "successor_min_share": 0.5,
  "uplift_tolerance_pct": 0.05,
  "champion_roles": ["champion", "executive sponsor", "exec sponsor", "sponsor"],
  "champion_inactive_days": 60,
  "health_weights": {"usage": 30, "seat_utilisation": 25, "support": 20, "nps": 15, "late_payment": 10, "champion": 20},
  "health_green": 80, "health_red": 60, "health_min_coverage": 0.5,
  "support_tickets": [0, 2], "late_days": [0, 30],
  "champion_left_is_risk": true,
  "backtest_lead_days": 120, "backtest_min_churns": 10, "backtest_auc_bar": 0.7,
  "backtest_min_tenure_months": 4,
  "burn_fast": 1.2, "burn_slow": 0.8, "burn_window_months": 3, "burn_runout_margin_days": 30,
  "fiscal_year_start_month": 1, "adoption_window_days": 30, "adoption_min_activity": 1, "adoption_onboarding_days": 90,
  "contact_quiet_days": 60, "contact_gap_days": 90,
  "meeting_types": ["meeting", "call", "qbr", "ebr", "business review", "check in", "kickoff", "onsite", "demo", "workshop", "training",
    "zoom", "google meet", "teams", "webex", "event", "video", "1:1", "one on one", "sync", "site visit"],
  "segment_rank_min_accounts": 10, "small_sample": 30, "date_order": "auto",
  "renewal_opp_lead_days": 120, "renewal_opp_horizon_days": 180
}
```

Keys left out keep their defaults; `health_weights` can name only the weights to change. Also read:
`columns` and `names` (see SKILL.md). An unknown key or a value of the wrong kind stops the run with a
JSON error naming it (exit 1). A usage error (no `--out`, neither `--contracts` nor `--doc-extract`)
exits 2.

## Reading the data

- **Columns:** one column per field, chosen once per file: the config's `columns` first, then the
  built-in names. Headers not read are listed under Data notes.
- **Dates:** ISO, `YYYY-MM`, US, day-first and text dates.
- **Day/month order:** one order per file. Only dates that read one way (`25/03/2026`, `03/25/2026`) vote; ISO dates,
  impossible ones (`45/13/2026`) and `03/04/2026` don't. Two thirds of the votes [pack default] decide, and the odd
  values are left unread and listed: 2 against 1 is decided, 3 against 2 and 1 against 1 are not. A file with no vote,
  or an undecided one, takes the order the run's other files agree on, and a note says so. When they disagree or none
  tells, it is read month first: the assumption, the number of dates it touches and the setting stand at the top of
  the data notes. In an undecided file a date with one reading keeps it. Only an undecided file that no other file
  settles, with more than 5% of its rows [pack default] on a date with two readings, is withheld: a file the run needs
  (contracts) stops it with an error that names the setting, any other file is left out and what needs it says "not
  assessed" and why. `date_order` in the config (`dmy`: 03/04 is 3 April; `mdy`: 4 March; `auto`) always wins. A time
  after the date (`01/02/2026, 10:15 AM`) is fine.
- **Numbers:** `.` as the decimal point, optional `,` thousands, an optional currency sign or code
  and `%`. A prefixed dollar (A$/AU$, C$/CA$, US$, NZ$, HK$, S$/SG$, MX$, R$) names its currency; a
  bare `$` or `¥` leaves the currency to the currency column. Anything else is unreadable: the value
  is "not assessed (unreadable value ...)".
- **Auto-renew:** yes/true/1/auto/evergreen or no/false/0/manual; anything else is unreadable.
- **Notice basis:** calendar (or "days") or business (or "working"). With notice days but no basis,
  the calendar-day date is shown as "computed: latest possible if calendar days; earlier if business
  days". It never errs late on its own: see the traps section for the business-day reading. Prep asks.
- **Status:** only explicit renewal words mean renewed (Renewed, Renewal signed, Renewal closed,
  Renewal won, Auto renewed, Renewed early). "Signed" or "Closed won" alone could be any contract, so
  they are left to the dates and named in the Check column. Cancelled / Terminated / Churned / Not
  renewing / Not renewed / Non-renewal / Did not renew / Expired mean ended. Anything else is left to the dates.

- **Durations:** notice and term cells may carry units: d/day(s), wk/wks/week(s) (x7 days),
  mo/mos/mth/mths/month(s), yr/yrs/year(s) (x12 months), and "business/working days" (sets the
  business basis). A notice in months counts back whole calendar months from the renewal date. Any
  other unit is "not assessed", never guessed. A negative notice, a notice over 10 years or a term over
  1,200 months is "not assessed" for that row; the run carries on.
- **Money:** a currency written in an amount cell ("EUR 100000", "$5,000") is kept. When the
  currency column, the annual value and the planned price disagree, uplift is "not assessed: currency
  mismatch", never Within cap. A doc-extract ARR flagged per_unit is a unit price, not an annual
  value: not assessed.

## Missing values

Every field carries its source. Two kinds of missing, kept apart in every table:

- **not found:** a source was read and holds no value: a blank cell, or a field revops-contract-extract
  searched for and didn't find.
- **not assessed:** nothing could be read: no such column, an unreadable cell, a document that is
  encrypted or has no text layer, or a value with two readings. A notice deadline is also "not
  assessed" when its inputs conflict (see Conflicts); the report's calendar legend says so, and each
  "not assessed" cell names its reason.

## revops-contract-extract output

- `--doc-extract` takes one `fields.json`, a folder with one, or a folder of folders (searched in
  sorted order; folders without `fields.json`, like doc-extract's `input/`, are skipped).
- Fields read: renewal_date, end_date, start_date, term_length (months), auto_renewal,
  notice_period (unit `days` is calendar, `business_days` is business, `months` counts back whole months),
  price_uplift_cap, price_escalator and usage_commitment (both optional: an older fields.json without them is read as
  before) and arr
  (with its currency). Each value keeps "document p.N" and its confidence (exact-label, pattern, weak)
  and flags (an unaccepted tracked change, OCR text, running text). Weak readings and flags show in
  the Check column; they are used, but a person should confirm them on the page.
- A value with an `ambiguous` flag (two readings, such as 03/04/2026) is not used: "not assessed",
  as doc-extract itself computes nothing from it.
- doc-extract's derived end date (start + term) is used only when no end date was found, labelled
  "computed". Struck values from Word redlines are listed under Data notes.
- **Which contract a document belongs to:** the contracts file's `documents` column (folder or
  document name, `;`-separated) first; else the only contract for that customer name; documents left
  over make one contract per customer name (folder name as the ID). Two documents of the same
  customer therefore merge: right for an order form and its amendment, wrong for two separate
  contracts. Add a `documents` column to match exactly.

## Conflicts

A field with two different values across sources (contracts file vs a document, order form vs
amendment) or inside one document (doc-extract's `conflicts`) becomes a conflict. The script lists
every candidate with its source and settles none: anything that depends on it (the deadline, the
uplift check) is "not assessed: conflicting values". Equal values from several sources are not a
conflict; the strongest reading is shown (exact-label, then pattern, then weak; a found value before
a computed one).

## Report order

Urgent items come first. After the title, the inputs and a one-line run summary:

1. `## Missed notice windows`: every open contract (not renewed or cancelled as of the as-of date)
   whose computed notice deadline has passed while its renewal date has not, whatever its auto-renew
   value: contract id, account, renewal date, notice deadline, days since the deadline, auto-renew,
   annual value with its currency. Soonest renewal first. With none, one line says so. Business-day
   notice whose rough reading (below) has passed is named under the table, to count by hand. The JSON
   lists the ids as `missed_notice_windows`; `traps.missed_window` keeps its narrower meaning (the
   auto-renewing ones only).
   The summary line above it counts open contracts (JSON `open`) and, separately, contracts past their
   renewal date with no renewal recorded; together they are the contracts in the calendar. The bucket
   line names any with no renewal date (in no bucket), and the ARR-at-stake table says how many calendar
   contracts it leaves out (no renewal date or no readable annual value).
2. `## Notices due soon`: open contracts whose deadline is today or within `notice_soon_days` (14)
   [pack default]; JSON `notices_due_soon`.
3. `## Accounts at risk`: the accounts needing action, the health method, the back-test line and a
   pointer to the watch list.
4. `## Renewal calendar`: open renewals only (open, or "past renewal: confirm status").
5. Auto-renew traps, Uplift, `## Usage commitments` (when there is usage or a commitment), `## Watch list`,
   Retention, `## Renewed and ended contracts`, Data notes.

Headings are never renamed by `names`.

## Renewal calendar

- **Renewal date:** renewal_date; else end_date (the term ends and renews then); else start + term
  months - 1 day, labelled "computed". The source column says which.
- **Days to renewal** = renewal date - as-of date (`--as-of`, else today).
- **Buckets** [pack default, from the customer-success timeline of T-90/T-60/T-30]: 0-30 days T-30,
  31-60 T-60, 61-90 T-90, later "Later", negative "Past renewal". `buckets` changes the edges.
- **Notice deadline** = renewal date - notice days, for calendar-day notice, labelled "computed".
  Business-day notice gets no date: "not computed: business days, count with the contract's
  calendar". A business-day count needs the governing holiday calendar; the only estimate is the
  rough trap check below, never shown as the deadline.
- **Computed end** = start + term months - 1 day, kept at month end: Mar 1 + 1 month ends Mar 31,
  Jan 31 + 1 month ends Feb 28 (29 in a leap year), Feb 29 2024 + 12 ends Feb 28 2025, Mar 31 + 3
  ends Jun 30.
- **Renewed:** the status column says so; or a later contract names this one in a `renews_contract`
  column (aliases renews, previous_contract, replaces); or another contract for the same account
  (account_id, else name) starts within `successor_gap_days` (45) [pack default] of this one's renewal
  date, renews later, isn't cancelled or ended, is the same product (when a product column is given)
  and is worth at least `successor_min_share` (0.5) [pack default] of this one's annual value. A
  nearby contract that fails any of these (a cancelled or small add-on) is named in the Check column
  and the old contract stays open or "past renewal: confirm status". Renewed and ended contracts sit
  at the bottom of renewal_calendar.csv, with no bucket, and under Renewed and ended contracts in the report.
- **Check column:** an open contract whose deadline has passed says "notice deadline passed N days
  ago" (plus "(latest possible date)" when the basis isn't stated); business-day notice whose rough
  reading has passed says "business-day notice deadline roughly <date> has probably passed"; a
  "past renewal: confirm status" row says "renewal date and notice deadline both passed (deadline N
  days ago): confirm status". The same
  text is in the CSV `checks` column, before any document note.
- **Past renewal, no evidence:** "past renewal: confirm status". Never rolled forward on an assumed
  renewal term: the contract may have renewed, lapsed or been replaced.

## Auto-renew traps

Open, auto-renewing contracts with a computed deadline:

- **Missed window:** the deadline is before the as-of date. The contract renews on its renewal date
  unless its own terms allow otherwise.
- **Deadline close:** the deadline is today or within `trap_window_days` (30) [pack default].

**No notice basis:** every open contract with notice days but no basis is listed to count by hand,
with the calendar-day date (the latest possible) and an approximate business-day date: notice days x
7/5 calendar days back from the renewal date, rounded up, holidays ignored [pack default
approximation]. An auto-renewing one whose calendar-day date already makes it a trap stays Missed window
or Deadline close (the text says the date may be earlier). Otherwise, if the business-day reading has
passed or falls within the window, it is **At risk if business days**. The approximate date is only
for this check and is never put in the deadline column.

**Stated business-day basis:** the same rule, but no calendar-day date is shown. Every open one is
listed to count by hand (with the rough date), and an auto-renewing one whose rough date has passed or
falls within the window is **At risk if business days**.

Contracts whose auto-renew value is not found, not assessed or in conflict are never called a trap;
when their computed deadline has passed or falls in the window they are listed to count by hand, since
they may renew on their own.

Also listed to count by hand, with no date: conflicting renewal or notice values; and a notice period not found or
not assessed when the renewal is within `notice_horizon_days` (180) or the last bucket, whichever is later, for an
auto-renewing contract or one whose auto-renew value is unknown. Why 180: the wiki's renewal playbook starts renewal
work at T-120 (operator; GitLab plans four months out) and adds a T-180 step for large or complex renewals (marked
unsourced there); a missing notice period could be three months or more, already due at T-120, so the wider point is
used [pack default from the wiki]. A notice works only within the contract's own notice terms
(who, how, to which address); the report says so.

## Uplift

For open contracts with an annual value and a planned renewal price (`renewal_quote`). A **cap** is a ceiling (the
most the price may rise); an **escalator** (`escalator_pct`, or doc-extract's `price_escalator`) is an increase the
contract requires. Reading one as the other is the error the wiki's contract-paper benchmark makes common: 29% of
agreements carry an automatic increase, most often 5-8% [vendor: Common Paper 2024].

- uplift % = (planned / annual value - 1) x 100.
- **Below escalator** (checked first, with or without a cap): uplift < escalator - tolerance. Short by = annual value
  x (1 + escalator) - planned.
- **Over cap:** uplift > cap + `uplift_tolerance_pct` (0.05 points) [pack default, for rounding].
  Over by = planned - annual value x (1 + cap).
- **Uplift not applied:** the cap is above 0 and the uplift is at most the tolerance (flat or down).
  The cap allows annual value x cap.
- **Within cap:** anything between; an uplift exactly at the cap is within it.
- No planned price, no cap or no annual value: "not found" or "not assessed", named.
- **ARR at stake:** annual value of open contracts per bucket and currency (Past renewal included:
  contracts past their renewal date with no renewal recorded), with what the caps allow and the
  planned total. Currencies are never added together.

## Health score

Each signal on 0-100 from the account's latest snapshot on or before the as-of date (undated rows
count as current):

| Signal | Input | Score [pack default] |
|---|---|---|
| usage | logins_30d / logins_prev_30d | ratio x 100, capped at 100 (a fall lowers it) |
| seat_utilisation | seats_used / seats_purchased | share x 100, capped at 100 |
| support | open_tickets | 0: 100, 1-2: 70, 3+: 30 (`support_tickets`) |
| nps | 0-10 answer | 9-10: 100, 7-8: 60, 0-6: 10 (groups from Bain; scores [pack default]) |
| late_payment | days_late | 0: 100, 1-30: 50, 31+: 10 (`late_days`) |
| champion | contacts | left: 0, any active: 100, only inactive: 40 |

- **Weights** [pack default, unsourced]: usage 30, seat_utilisation 25, support 20, nps 15,
  late_payment 10, champion 20. The first five take the 30/25/20/15/10 split of the customer-success
  agent's five dimensions, mapped in order to the five signals this skill reads; that split has no
  study behind it. The champion's 20 is the pack's own. **They sum to 120, not 100, on purpose:**
  weights are relative, and the score is the weighted mean over the signals the account has (divided
  by their weights), so only the shares count (usage 25%, seats 20.8%, support 16.7%, NPS 12.5%,
  payment 8.3%, champion 16.7%). Keeping the five at 100 lets the back-test, which leaves the champion
  out, use the same base. The report prints the sum and each share; JSON `health.weights_sum`.
  `coverage` is the share of the total weight the account's signals carry.
- **Bands** [pack default]: Green 80+, Yellow 60-79, Red under 60. Under `health_min_coverage` (50%)
  of the weight, no band: "not assessed". Accounts paying for under 4 months: no score, "not scored: new account"
  (JSON `health.not_scored_new`; the rule is under Health matrix, New accounts).
- **At risk:** an account with an open contract that is Red, or whose champion or sponsor left
  (`champion_left_is_risk`), or went quiet. Accounts with no open contract (already churned) are left
  out and counted.
- **Needing action vs watch list:** `at_risk.csv` keeps every at-risk row and adds a `tier` column.
  `action`: Red or Yellow, a champion or sponsor who left, or two kinds of signal: a quiet champion
  plus a single signal (usage, seats, support, NPS or payment; the champion's own score aside) scoring
  under `health_red`, named in reasons as "weak signal". Two quiet champions are one kind. `watch`:
  Green or unscored accounts whose only signal is a quiet champion or sponsor. Which accounts are
  listed is unchanged (Red, or a champion flag); a Yellow account with no champion flag is not listed. A departed champion is
  action even on a Green account (a green score with a champion gone is the case the skill warns
  about). When the back-test verdict is "does not separate" and no fitted matrix is used, a band alone puts no
  account in `action` (the report tells the reader not to act on the bands yet): a champion who left or two kinds of
  signal still do, and there each single signal under `health_red` counts as its own kind (low usage and late payment are two). Action rows come first.
  `annual_value` adds up all the account's open contracts; when only part of it renews on `renewal_date`, the report
  shows that part too (JSON `renewing_then`). JSON: `at_risk` (all, as before), `at_risk_action`, `watch_list`.

## Champion and sponsor flags

Contacts whose role contains one of `champion_roles` (whole words). **Left:** the `left` column
reads yes/true/left/departed/former. **Inactive:** more than `champion_inactive_days` (60)
[pack default] since last activity; exactly 60 is not flagged. No activity date: listed as not
assessed. Other roles (end users) are never flagged.

## Back-test

Does the score separate accounts that churned from accounts that stayed? The method is the wiki's
health-score-churn-lift working definition and the calibration steps of its customer health score spec
(see `sources.md`).

- Needs dated signals and an arr_movements file with full churn (an account going to zero).
  Otherwise "not tested on your data", with the reason.
- **Outcomes:** every churn (the month the account's ARR goes to zero), and every account still holding ARR at the
  end of the movements file (stayed). One outcome per churn and one per staying account, so repeated months don't
  inflate n. Limit: without renewal opportunities, accounts that stayed are placed at the file's end rather than at
  their own renewal dates.
- **Fixed lead:** the band is the account's latest snapshot dated within 92 days up to `backtest_lead_days` (120)
  before the outcome [operator: renewal work starts at T-120, via the wiki]. A score taken just before churn, or
  today's score against past churn, would flatter the score.
- **Left out and counted:** accounts first holding ARR fewer than `backtest_min_tenure_months` (4) months before the
  snapshot [company: PostHog scores accounts only after 4 months of paying]; unavoidable churn, read from a
  `churn_reason` cell that starts with a U-code (U1-U5 in the wiki's renewal playbook) or says unavoidable, acquired,
  merged, bankrupt, closed down or out of business (an A-code is avoidable); outcomes with no score at the lead.
- **Lift table:** for Green, Yellow and Red: accounts, churned, churn rate (with a 95% Wilson interval), lift = band
  churn rate / base churn rate of all banded accounts tested, and the band's share of all churn. The report names the
  months the movements file covers: the base rate counts churn over that span, so a longer file gives a higher rate.
  Plus **missed churn** (green at the lead snapshot, then churned) and **false alarms** (red at the lead snapshot,
  then stayed; an account red at some other time is not counted).
- **AUC:** the chance a churned account scored below one that stayed (ties half); 0.5 is a coin toss. A usage-only
  baseline (the logins ratio alone) is scored the same way; when it does as well as the score, the report says to use
  the simpler rule [the spec's step 6].
- **Verdict** (the status says it; never "validated"):
  - `small sample`: fewer than `backtest_min_churns` (10) churns or fewer than `small_sample` (30) accounts tested
    [pack default; the wiki notes tens of churns give a wide margin of error];
  - `separates`: red lift above 1, green lift below 1 and AUC at least `backtest_auc_bar` (0.7) [practitioner, from
    simulated data: Hackernoon 2026; no published lift benchmark exists];
  - `does not separate`: anything else.
  The status is "tested: <verdict>", or "partly tested: only X of N churns could be scored ...; <verdict>" when
  fewer than half the churns had a score at the lead, or "not confirmed on your data" when none had.
- `backtest_horizon_months`, read by an older version, is accepted and ignored; the paragraph says so.
- Champion status is current only, so it is left out of the back-test score. Saved accounts make a score look worse
  (the wiki's pitfall): record saves separately. The verdict is about ordering, not a calibrated churn probability.

## Health matrix

The score fitted to the business, laid out as the wiki's customer health score spec. Written as
`health_matrix.json` and `health_matrix.md` whenever there are signals or contacts.

- **Profile** (`--profile`, JSON): `pricing` seat / usage / hybrid / services-heavy / marketplace, `motion` plg /
  sales-led / hybrid, `segment` smb / mid-market / enterprise, `product` application / api / data / infrastructure;
  `key_integrations` and `success_milestones` (lists of long-signal names); `signals` ({name: {weight, direction
  higher or lower, scale share / trend / percentile / score, label}}); `weights` "start" (default) or "recommended";
  `contraction_share` (0.2); `expansion_owner`. Anything else stops the run with a JSON error naming the key.
- **Detection** when a dimension is not stated: pricing from the contracts' `pricing_model` words (seat, usage,
  hybrid, services, marketplace; seat and usage together read as hybrid), else commitments or a usage file (hybrid
  when the signals also carry seat columns, else usage), else seat columns (seat); product api from an api_keys
  signal. Motion and segment are never guessed: the wiki's segment definitions carry no sourced size bands.
  Detected values only raise flags; they never change weights.
- **Modes.** *Pack default*: no profile and no long signals. The score is the health score above, unchanged, and
  `renewals_summary.json`, `report.md` and `at_risk.csv` are byte-for-byte what they were before the matrix existed
  (a test holds this), except for accounts too new to score. *Fitted*: a profile or a long signals file. The at-risk list, the report's `## Health matrix`
  section and the summary's `health_matrix` key then use the matrix score.
- **Catalogue** (every entry cites its wiki page and evidence in `health_matrix.md`):

| Signal | Fits | Start weight [pack default] | Scale | Wiki page (evidence) |
|---|---|---|---|---|
| usage (logins trend) | all | 30 | built-in | customer-success (operator); logins are not adoption |
| seat_utilisation | pricing seat or hybrid | 25 | built-in | product-adoption-depth (company: first value at 10% of licences) |
| support (open tickets) | all | 20 | built-in; test the direction | operator case on support tiering; health score spec |
| nps | all | 15 | built-in | customer-success (operator; contested by one investor) |
| late_payment | all | 10 | built-in | health score spec ("payment overdue") |
| champion | all | 20 | contacts, current only | customer-success (practitioner: losing the champion) |
| commitment_burn | pricing usage or hybrid | 25 | burn ratio x 100, capped at 1 | commitment-burn-rate (operator) |
| api_keys_active | product api, data, infrastructure | 20 | trend | product-adoption-depth (operator) |
| products_used | product api, data, infrastructure | 20 | percentile | product-adoption-depth (filing: Datadog multi-product) |
| integrations_live | product api, data, infrastructure, or key_integrations listed | 15 | percentile, or the share of the listed integrations live | operator case (integrations as an input) |
| milestone_progress | pricing services-heavy, or success_milestones listed | 25 | share | services-heavy (company: named production milestone) |
| active_users_trend | motion plg or hybrid | 25 | trend | plg (company: engagement and stickiness) |
| plan_limit_used (expansion-ready usage) | motion plg or hybrid | 10 | share | plg (survey: product-qualified accounts) |
| transaction_volume | pricing marketplace | 25 | trend | marketplace (filing: volume reported beside revenue) |
| support_by_tier | all | 0 (offered beside support) | open tickets ranked among accounts in the same third of annual value on the same date, fewer is healthier | operator case (small customers filed most tickets) |
| contacts_engaged | all | 10 | percentile | customer-success (operator: several relationships) |
| csm_sentiment | all | 10 | score (0-100 or green/yellow/red) | health score spec (company: GitLab); circular, test with and without |

  A dimension that is not stated never rules a signal out. A signal the catalogue doesn't know gets weight 10
  [pack default] and is scaled by percentile among accounts on the same date. Scales: *share* reads 0-1 or 0-100;
  *trend* is this value against the one 20-45 days earlier, capped at 100; *percentile* = 100 x (accounts on the same
  date with a lower value + half of the other accounts with the same value) / (accounts on that date - 1), so the lowest
  is 0, the top is 100, ties share the middle of their places and a lone account is 50 (shown to 1 decimal; ranked and scored unrounded, so rounding never makes a tie); *score* reads 0-100 or green/yellow/red. "Lower is healthier" flips the scale.
- **Flags:** *mismatch* (a scored signal that doesn't fit the profile: left out when a stated dimension rules it out,
  unless the profile weights it; only flagged when the dimension was detected); *missing* (a signal the profile
  calls for is not in the data); *predicts nothing* and *wrong direction* (from the calibration); *notes* (logins
  are not adoption; CSM sentiment is circular; few renewals a year: review each churn).
- **Bands and actions:** the spec's rows (Green: normal cadence, look for expansion; Yellow within 14 days: extra
  check-in; Red within 7 days: risk plan, sponsor call; any band not green with renewal within 120 days: renewal
  risk review), plus a row by segment (SMB pooled and automated; enterprise sponsor and relationships), usage
  (early-renewal talk on fast burn) and PLG (route to a person). Day counts are [pack default].
- **Calibration:** outcomes are avoidable churn and any month whose contraction is at least `contraction_share`
  (0.2) of the account's ARR [pack default; the wiki: "downgraded below a set share of its value"], plus accounts
  still holding ARR at the end with neither; one outcome per account, its first churn or contraction (as the
  back-test counts one per churn). Each signal's value is read `backtest_lead_days` (120) before the
  outcome, from the snapshots in the 92 days up to that point; new accounts and unavoidable churn are left out, as
  in the back-test. `events` by kind counts the outcomes in the whole-score row; those on accounts too new are in
  `excluded_new`, and those with too few signals at that date to score in `events_without_score`. Per signal and for
  the whole score: accounts, events, AUC (over every pair of one account with the event and one without: 1 when the
  first scored lower, 0.5 when they tie, else 0; the mean, rounded to 2 decimals, and the verdict reads the rounded
  value), the event rate of the lowest-scoring third (a third of the accounts, rounded up) over the rate of all, and
  a verdict. Accounts tied at the third's edge share the places left, each counting in part, so a signal that is the
  same for everyone has lift 1:
  - *not tested*: no dated history (the champion; burn without a usage file);
  - *small sample*: under `backtest_min_churns` (10) events or `small_sample` (30) accounts;
  - *predicts nothing*: AUC within 0.5 +/- 1.96 x sqrt((events + others + 1) / (12 x events x others)), the
    no-signal standard error of the AUC for these group sizes [research: Hanley and McNeil 1982] (about +/-0.2 for
    12 churns among 40 accounts);
  - *points the wrong way*: below that band; *predicts*: above it.
  The whole-score row uses the start weights (champion left out, as in the back-test). With recommended weights in
  use, a "score in use" row scores them on the same history and is labelled in-sample.
  Value tiers for `support_by_tier` are thirds of the accounts' total annual value [pack default]; with fewer than 6
  accounts carrying a value there is no tier signal.
- **Which day an outcome falls on:** a churn or contraction falls on the first day of its month in the movements
  file. An account that stayed falls on the last day of the last month in that file. The signals are read
  `backtest_lead_days` (120) before that day: a churn in 2026-06 is read at 2026-02-01, and an account that stayed
  in a file ending 2026-11 at 2026-08-02.
- **New accounts:** an account paying for fewer than `backtest_min_tenure_months` (4) at the as-of date gets no score
  and the band "not scored: new account" [company: PostHog; the wiki's spec], so no Red action follows from a score; a
  champion who left is still listed. Since when it has paid is its first ARR month in `--arr-movements`. Without
  movements for it, a recent first contract may be the renewal of one the file doesn't show, so the score stays and
  the at-risk reason says when the contract started and to check (not said when a contract names the one it renews, a
  start is missing, or a signal is over 4 months old). The same rule holds without a profile.
- **An old customer whose first row is "new"** (an upsell booked that way in a file with no starting ARR) keeps its
  score and band: a contract that started, or a signal dated, 4 months or more before the as-of date shows it is not
  new.
- **Recommended weights:** each predicting signal's AUC minus 0.5, normalised to 100; everything else 0, including a
  signal a stated profile rules out; current-only signals keep their start weight. Withheld ("history too small")
  when the whole-score row is a small sample. They are in-sample: check them on a later period. They are applied
  only when the profile says `"weights": "recommended"`; otherwise they are a recommendation. A signal whose own row
  is a small sample gets no recommendation and keeps its start weight. When one signal alone
  does as well as the whole score, the note says the simpler rule is the better tool [the spec's step 6].
- **Support by tier:** the operator case found the smallest customers filed most tickets, so the support signal's
  direction is tested, never assumed, and `support_by_tier` ranks tickets only against accounts of similar value.
- **Segments** (`segments` in the profile): one matrix per customer segment beside the company-wide one.
  - *Block:* {name: keys}. A block takes `pricing`, `motion`, `segment`, `product`, `key_integrations`,
    `success_milestones`, `signals`, `weights`, `contraction_share`, plus `labels` (the names your files use; the
    block's own name always counts) and `bands` {green, red}. What it doesn't name comes from the profile, and the
    bands and built-in weights from the config. `signals` merge signal by signal and key by key; lists are replaced.
    One label in two blocks, or an unknown key, stops the run. `expansion_owner` stays company-wide.
  - *Which segment:* a `segment`, `customer_segment`, `account_segment`, `company_segment` or `market_segment` column
    (or the one named in the config's `columns`) on contracts, signals, long signals or contacts; case, spaces and
    punctuation don't count. Contracts: the open ones, else the latest to start. Signals: the latest date that has a
    label, so a customer that moved is not a conflict. Labels that don't lead to one block: "conflicting segments".
    Blank: "no segment". One label no block has: "segment not in the profile". All three use the company-wide matrix.
  - *Own scale:* percentiles, value tiers, detection, flags, weights, bands and calibration use that segment's
    accounts only; outcomes are read over the whole movements file's months. The company-wide matrix uses every
    account and is the same as without the block.
  - *Few accounts:* when a segment has fewer than `segment_rank_min_accounts` (10) [pack default] accounts with a
    percentile signal, that signal is ranked against the whole company, and the matrix says so. Among two accounts
    the lower one is at 0 whatever the difference.
  - *Small history* (the whole-score row under 10 events or 30 accounts, or no outcomes): no recommended weights;
    `calibration.fallback` carries the company-wide score row, labelled. If the segment asks for "recommended" and the
    company-wide history is large enough, the company-wide recommended weights are used ("recommended,
    company-wide"), except where the block sets a weight itself or the segment's stated profile rules a signal out.
  - *Behaves differently:* two segments, same direction setting, neither a small sample. *Opposite directions*: it
    predicts in one and points the wrong way in the other. *Predicts in one only*: the other predicts nothing and the
    two AUCs differ by more than 1.96 x sqrt(se1^2 + se2^2), se as in the calibration. Every pair and signal is
    tested, so a lone "predicts in one only" among many can still be chance.
  - *Ranking:* at_risk.csv by tier, band (Red, Yellow, not assessed, Green), one currency at a time (A to Z; accounts
    with several last), annual value from the largest. Never by score across segments.
  - *Limits:* today's segment is applied to the whole history; churned customers with no segment are in the
    company-wide calibration only (`movement_accounts_without_segment` counts them).
- **Report:** in fitted mode the `## Accounts at risk` paragraph describes the matrix score and its calibration, and
  names the pack back-test's status (still in `health.backtest`).

## Renewal opportunities and expansion ownership

With `--opportunities` (opportunity_id, account, type, stage, created_date, close_date, owner, owner_role, segment,
contract_id; optional first_activity_date). Types are read loosely: renewal; new business / new logo; expansion / upsell / cross-sell / add-on.

- **Renewal opportunity lead time** (wiki metric: due date minus created date): every open contract renewing in the
  next `renewal_opp_horizon_days` (180) days (the wiki: renewals due in the next two quarters have an open renewal opportunity) is matched to a
  renewal opportunity by contract_id, else by account when the opportunity names no contract (one that names another
  contract never counts). *No renewal opportunity*, or *Created late* when created fewer
  than `renewal_opp_lead_days` (120) days before the renewal date [pack default from the operator's T-120; the wiki
  has no lead-time benchmark]. Contracts with no renewal date and pay-as-you-go or self-serve contracts renew in
  billing and are skipped (the wiki: self-serve monthly plans need no opportunity).
- **Median and share** (the wiki: report the median and the share below a set number of days): over the renewals in
  the horizon whose opportunity has a created date, the median lead time and the share under `renewal_opp_lead_days`
  with a 95% Wilson interval, overall and by owner (the contract's) and segment (the opportunity's). Renewals with no
  opportunity are counted apart (`no_opportunity`), not as a lead time. JSON `opportunities.renewal_lead_time`.
- **Worked lead time** = renewal date - `first_activity_date` on the renewal opportunity (aliases first_activity,
  first_touch_date, first_worked_date, first_renewal_activity), because opportunities created automatically at
  signing make creation lead time look long while nothing happens. Median and share as above, in
  `renewal_lead_time.worked`; with no such column it is "not assessed" (the account-level activity file is not read
  for it: it does not say which activity was renewal work, and the created date is never used instead). Per row:
  `first_activity_date` and `worked_lead_days` in renewal_opportunities.csv; the flag still reads the created date.
- **Not created at close** (failure mode renewal-not-created-at-close): new-business deals won in the last 12
  months with no linked renewal opportunity created within 1 day of the close date [operator, via the wiki's
  how-to-check]. Linked by contract_id; a won deal with no contract_id is linked by account, leaving out a renewal that
  names a contract which started over 3 months before the deal closed [pack default].
- **Expansion ownership** (failure mode unclear-expansion-ownership): open expansion opportunities. *No owner role*
  always. With no rule, *Mixed owners* when roles differ within a segment (the minority are named; a tie names
  all): the wiki finds no single right owner, so only the lack of one lane is flagged. With `expansion_owner` in the
  profile (a role, or {segment: role, "default": role}), *Off rule* for any owned by another role. Roles are read as
  CSM, AM, AE or Renewals.
- Outputs: `renewal_opportunities.csv`, `expansion_ownership.csv`, `opportunities` in the summary and a report
  section. Without `--opportunities` nothing changes.

## Adoption depth, contact and churn reasons

Three checks from the pack's wiki, in one report section. Each says "not assessed" when its input is missing. All look at
customers with an open contract that has started.

**Product adoption depth** (`adoption_depth.csv`, `adoption_depth` in the JSON; wiki: product-adoption-depth). Units in
active use in the window / units bought, per account and unit.

- Input `--adoption`: account, bought, and active (units in use) or activity (qualifying actions); optional date, unit
  (seats, products, use cases, integrations, api keys; blank = seats), item, window_days, environment, onboarding. One row
  per account and unit, or one per item, added up. With only `activity`, a row's units count as active from
  `adoption_min_activity` (1) [pack default].
- With no `--adoption`, `seats_used / seats_purchased` from the signals file. The file doesn't say what counts as used.
- The latest date on or before the as-of date is used, if it is at most `adoption_window_days` (30, or 90) old; the date
  before it gives the change in points. Rows counted over another window are not assessed.
- Units in use above units bought count as all bought. Depth per unit is the sum in use / the sum bought over the assessed
  accounts, with the median account beside it, one decimal. Units are never added together. For products, the share of
  accounts using 2+, 4+ and 6+.
- Left out: accounts whose first contract started under `adoption_onboarding_days` (90) ago [pack default] or marked
  onboarding; rows whose environment (or API key name) says sandbox, test, staging, dev or demo.
- Limits: a login is not adoption; no benchmark across companies exists, so read the trend.

**Contact only at renewal** (`contact_gaps.csv`, `contact_only_at_renewal`; wiki: contact-only-at-renewal). Customer
accounts with no logged meeting in the last 60 and 90 days (`contact_quiet_days`, `contact_gap_days`).

- Input `--activity`: account, date, optional type and status. With a type column only `meeting_types` count, so emails
  and chat messages don't; the types left out are listed with their counts. A conversation that didn't happen doesn't count:
  no-show, cancelled, declined, not held, did not attend, no answer, voicemail, still planned, or an open task (Not Started, In Progress, Waiting, Deferred, Open). "Completed (rescheduled
  from 3 May)" does. Days = as-of date - last meeting; over 90
  is "no meeting in 90 days", 61 to 90 "no meeting in 60 days". Nothing logged counts as over 90.
- A status no word explains counts as held and is listed (`statuses_not_known`).
- A customer whose first contract started in the last 90 days is left out, unless met in the last 60.
- Not assessed when the file starts less than 90 days before the as-of date: the log is too short to show a gap.
- The share of activity rows that name a customer in the contracts is reported; with none it is not assessed. The same holds
  for adoption depth and for the renewal opportunities file.
- Limits: a meeting held and not logged looks like no contact; pooled contact is not a meeting.

**Churn not classified** (`churn_reasons.csv`, `churn_not_classified`; wiki: churn-not-classified). Lost renewals closed in
the 12 months to the as-of date, with a blank or catch-all reason / all of them.

- Input: `churn_reason` (or loss_reason, closed_lost_reason) on renewal opportunities whose stage says lost, churned,
  cancelled, declined or not renewed. Negated forms are read first ("Closed - Not Won", "Did not renew", "Non-Renewed"); Won,
  Renewed, Signed, Booked and Completed are won; "Closed Won - awaiting PO" is won, "pending signature" is open; any other stage is open and, past its close date, listed by name. Also optional churn_outcome, avoidable, churn_explanation, each with its own filled share. With no lost renewal
  there, churned rows of the ARR movements that have a churn_reason column.
- Catch-all is a value such as "Other", "Unknown", "N/A" or "Churned", also when a remark follows ("Other - see notes").
  "Other vendor chosen" is a reason.
- No reason column is "not assessed", not 100% blank. `complete` is "yes" only with all four fields filled.

## Usage commitments

For open contracts with a `commitment` (contracts file) or `usage_commitment` (doc-extract), and usage rows from
`--usage` (account or contract_id, month, consumed; daily rows add up into their month; a row with a contract_id is
matched to that contract, else by account):

- **Burn ratio** = (consumed / committed) / (days elapsed / days in the commitment period), with usage counted over
  whole months up to the last full month before the as-of date. The period follows a `commitment_period` column on
  the contracts (term, annual or monthly; the same words revops-billing-collections reads): **annual** is the
  contract year holding the last counted month (start + 12k months, cut at the renewal date), with the commitment
  read as that year's grant and only that year's usage counted (wiki: "where credit is granted a year at a time on a
  multi-year deal, measure against the current year's grant"); **term**, a blank cell or no column is the whole term
  from the start date to the renewal date, and the row's `commitment_period` says "term (whole term: no commitment
  period given)" when nothing was stated; **monthly** (a minimum that resets each month) and an unreadable value are
  "not assessed". `period_start` and `period_end` give the period measured. The health matrix's burn signal follows
  the same period. Difference from revops-billing-collections: there usage is units x unit_rate, the term ends on
  the contract end date and a whole term the usage file does not cover from its start is not assessed (here the usage there is counted); for an annual grant both skills say "not assessed" when the usage file starts inside the grant year. The formula is
  the wiki's commitment-burn-rate working definition (it marks it unsourced: no source defines the metric).
- **Projected run-out** = the last usage day + (committed - consumed) / the average daily usage over the last
  `burn_window_months` (3) months [filing: MongoDB annualises 90 days of usage for direct customers].
- **Flags:** Commitment used up (consumed at or above the commitment: overage now); Early renewal (ratio at least
  `burn_fast` 1.2, or a run-out date more than `burn_runout_margin_days` (30) before the period ends: the renewal
  date for a whole term, the end of the grant year for an annual grant, so a ratio
  just over 1 that runs out days before renewal stays On pace); Slow burn (ratio at most `burn_slow` 0.8: unused
  commitment, the renewal may shrink; check rollover terms); On pace. Both thresholds are [pack default]: the wiki
  says only "well above 1" opens an early renewal [operator].
- **Pay as you go:** usage rows and a blank commitment cell (or `pricing_model` saying pay as you go): no commitment
  to burn; the last 3 months against the 3 before are shown [company: PostHog]. With no commitment column at all the
  row is "not assessed": a missing column is not read as pay as you go. `pricing_model` seat, subscription or flat
  skips the check.
- A commitment with no usage file: the report says burn is not assessed and asks for `--usage`.
- Usage rows keyed by account only, for an account with more than one open contract with a commitment: "not
  assessed" (the same usage would count against each); add a contract_id column.

## Retention

- **Headline: trailing 12 months** (wiki net-revenue-retention and gross-revenue-retention: "recurring revenue at the
  end of 12 months from customers paying at the start", window trailing 12 months, reported quarterly). At each
  whole quarter's end with 12 months of movements behind it, the accounts holding ARR on the first day of the
  12-month window are followed to the quarter's end: NRR counts their expansion (new ARR from one of them counts as
  expansion), contraction and churn; GRR leaves expansion out and caps each account's losses at its starting amount.
  Accounts that joined inside the window are outside both. Rows have `grain` trailing_12m, `period` the quarter the
  window ends with, `window` "trailing 12 months" (the board-pack claim check's agreed window) and
  `window_start`/`window_end`. The latest assessed one is `retention.headline` (listed first, with the definition
  and the two wiki links) and the first line of the report's retention section and summary. With fewer than 12
  months of movements, or an unknown opening in the window, the headline is "not assessed": the quarterly figure is
  never promoted to NRR or GRR. On the sample, the 2025-Q4 row equals the opening cohort's fourth-quarter row.
- **Quarterly, monthly and cohort rows** keep their earlier meaning and are labelled by `window` (quarter, month,
  since cohort start); the report calls the quarter's figures quarterly NRR and GRR, not comparable with annual
  benchmarks. `retention.latest_quarter` is kept for older readers; `retention.quarterly` lists every quarter.
- **Starting ARR per account:** a `starting` value sets the balance; otherwise balances carry
  forward (end = start + new + expansion - contraction - churn). Signs are ignored (a contraction
  written -500 is 500; a column written with both signs gets a note). A negative new, expansion or
  starting value is not flipped: the row is left out and named in the notes, since it may be a
  decrease in the wrong column. An account whose first row is only new ARR opens at 0.
- **Unknown opening:** an account whose first row has no starting value and isn't a new customer, or
  that first appears after the first month already holding ARR, makes the affected periods "not
  assessed". Never counted from zero. Accounts missing from the file altogether aren't in the
  denominator: the report names contracted accounts that never appear. Long lists are cut to the first
  five names and a count.
- **Formulas:** NRR = (start + expansion - contraction - churn) / start x 100;
  GRR = (start - contraction - churn) / start x 100; rounded to 0.1. A period starting at 0 has none.
  Only accounts holding ARR at the period start count: an account that is new in the period (or
  returns from 0) is outside both, and new ARR from a starting account counts as expansion.
  **Difference from revops-dashboards:** `revenue_types.py` divides the period's total expansion,
  contraction and churn by the starting ARR, so churn of an account that started in the period lowers
  GRR (a 100,000 book plus a new 50,000 account that churns 80,000 in-quarter gives 20% there, 100%
  here). That figure is kept in retention.csv as `bridge_nrr_pct` / `bridge_grr_pct`, and a test
  checks it matches `revenue_types.py`; `cohort_expansion` / `cohort_contraction` / `cohort_churn`
  are the amounts behind the primary figures. The two agree when no in-period account moves.
  For GRR and revenue churn an account's loss is capped at its starting ARR (expansion inside the
  period doesn't count as gross retention), so neither drops below 0% or above 100% churn.
- **Fiscal quarters:** `fiscal_year_start_month` (1) sets where quarters start. Any other month gives quarters named by the
  calendar year the fiscal year ends in: with 2 (February), November to January is `FY2026-Q4` and February to April
  `FY2027-Q1`. Quarter rows and start cohorts both follow it.
- **Month and quarter:** start = balances at the period's first month; movements summed over it.
  Quarters only partly in the file get no quarter row, and no cohort row ends in one; the notes say
  so. (A cohort can still be named after the partial quarter it started in.)
- **Currency:** the movements' own currency wins: a `currency` column, or the code or sign in the
  amount cells (EUR 100, €100, CA$100). A bare `$` or `¥` reads as the one dollar (or yen) currency
  among the contracts; when the contracts hold two (USD and AUD) or none, the amounts are shown with
  the sign, the note says which currency it means is not stated, and JSON `retention.currency` is the
  sign itself. With none stated, the currency of the accounts' contracts is used. If the
  movements, or (with none stated) the accounts' contracts, mix currencies, retention is "not
  assessed": amounts in different currencies are never added. Accounts whose contracts are in another
  currency than the movements are named: their movements are taken as already converted to the
  movements' currency, and the note asks the user to check that conversion was done before the export. Money
  in the report follows the pack's convention: $, € and £ as signs, any other currency as its ISO
  code before the figure ("CAD 1,234"). retention.csv carries a `currency` column; JSON
  `retention.currency`.
- **Start cohort:** the quarter of an account's first new ARR; accounts holding ARR in the first
  month are "before <month>"; unknown openings are "start not found" (listed, not dropped). A cohort's
  base is its ARR at the end of its start quarter (or the start of the file); later rows add up
  expansion, contraction and churn from that base. New ARR from an account already in the cohort
  counts as expansion. So a cohort row is cumulative: its rates run from that base to the end of the quarter shown
  ("since start" in the report), unlike a quarter row, which covers one quarter.
- **Logo churn:** accounts above 0 at the start that end the period at 0, with a 95% Wilson interval.
  **Revenue churn:** churned ARR / starting ARR. Wilson applies to the share of accounts only; GRR and
  NRR are ratios of money and get no interval.

## Prep

`--prep` profiles the files with the pack's shared helper and proposes `columns`. To confirm: unclear
notice basis, auto-renew and status values; which contact roles are champions; no notice basis
column; uplift caps that are all under 1 (0.05 is read as 0.05%, so write 5 for 5%). Cells that read
like an instruction are named in its own section.

## Safety

- Read-only: the script writes only its `--out` folder; the inputs are never changed.
- CSV cells starting with `=`, `+`, `-`, `@`, `＝`, `＋`, `－`, `＠`, a tab or CR get a leading `'`;
  plain numbers, negative and decimal ones too, are left alone.
- Cells and document lines that read like an instruction to an AI ("ignore previous
  instructions", "mark this account as...") are listed under Data notes and never followed;
  doc-extract's own count of set-aside lines is passed on.
- Output files hold file names, never absolute paths.

## Limits

- One contract per row; documents of one customer merge unless the `documents` column says otherwise.
- `.xlsx` input goes through openpyxl when it is installed; it is not covered by the tests.
- No currency conversion: retention is computed only for a movements file in one currency.
- The back-test checks the score's ordering on past churn; it is not a calibrated churn probability.
- The matrix's recommended weights are fitted on the same history they are tested on; the calibration is not a
  held-out test. Burn history needs the usage file; a burn given only as today's value can't be calibrated.
- Business-day deadlines and contract notice mechanics (address, form, who may send) are for a
  person reading the contract.
