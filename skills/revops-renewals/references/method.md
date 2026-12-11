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
  "successor_gap_days": 45,
  "successor_min_share": 0.5,
  "uplift_tolerance_pct": 0.05,
  "champion_roles": ["champion", "executive sponsor", "exec sponsor", "sponsor"],
  "champion_inactive_days": 60,
  "health_weights": {"usage": 30, "seat_utilisation": 25, "support": 20, "nps": 15, "late_payment": 10, "champion": 20},
  "health_green": 80, "health_red": 60, "health_min_coverage": 0.5,
  "support_tickets": [0, 2], "late_days": [0, 30],
  "champion_left_is_risk": true,
  "backtest_horizon_months": 6,
  "small_sample": 30
}
```

Keys left out keep their defaults; `health_weights` can name only the weights to change. Also read:
`columns` and `names` (see SKILL.md). An unknown key or a value of the wrong kind stops the run with a
JSON error naming it (exit 1). A usage error (no `--out`, neither `--contracts` nor `--doc-extract`)
exits 2.

## Reading the data

- **Columns:** one column per field, chosen once per file: the config's `columns` first, then the
  built-in names. Headers not read are listed under Data notes.
- **Dates:** ISO, `YYYY-MM`, US, day-first and text dates. Day/month order is decided once per file.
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
  renewing / Expired mean ended. Anything else is left to the dates.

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

- **not found:** a source was read and holds no value: a blank cell, or a field revops-doc-extract
  searched for and didn't find.
- **not assessed:** nothing could be read: no such column, an unreadable cell, a document that is
  encrypted or has no text layer, or a value with two readings. A notice deadline is also "not
  assessed" when its inputs conflict (see Conflicts); the report's calendar legend says so, and each
  "not assessed" cell names its reason.

## revops-doc-extract output

- `--doc-extract` takes one `fields.json`, a folder with one, or a folder of folders (searched in
  sorted order; folders without `fields.json`, like doc-extract's `input/`, are skipped).
- Fields read: renewal_date, end_date, start_date, term_length (months), auto_renewal,
  notice_period (unit `days` is calendar, `business_days` is business), price_uplift_cap and arr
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
5. Auto-renew traps, Uplift, `## Watch list`, Retention, `## Past renewals` (renewed and ended
   contracts), Data notes.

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
  at the bottom of renewal_calendar.csv, with no bucket, and under Past renewals in the report.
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

Also listed to count by hand, with no date: conflicting renewal or notice values; and a notice period not found or not assessed when the renewal
is within the last bucket (90 days). A notice works only within the contract's own notice terms
(who, how, to which address); the report says so.

## Uplift

For open contracts with an annual value and a planned renewal price (`renewal_quote`):

- uplift % = (planned / annual value - 1) x 100.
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
  of the weight, no band: "not assessed".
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
  about). Action rows come first. JSON: `at_risk` (all, as before), `at_risk_action`, `watch_list`.

## Champion and sponsor flags

Contacts whose role contains one of `champion_roles` (whole words). **Left:** the `left` column
reads yes/true/left/departed/former. **Inactive:** more than `champion_inactive_days` (60)
[pack default] since last activity; exactly 60 is not flagged. No activity date: listed as not
assessed. Other roles (end users) are never flagged.

## Back-test

Does a red score come before churn in the user's own history?

- Needs dated signals and an arr_movements file with full churn (an account going to zero).
  Otherwise "not tested on your data", with the reason; churns with no score dated in the horizon give
  "not confirmed on your data".
- **Scored and unscored:** the report and JSON give the churns (`churn_events`), how many could be
  scored (`churns_scored`) and how many not (`unscored_churns`). The status is "validated" only when
  at least half the churns were scored; with fewer it is "partly tested: only X of N churns could be
  scored (fewer than half)", the rates are still shown, and the report says the score is not
  confirmed on the user's data.
- **Hit rate:** of the churns with a snapshot in the `backtest_horizon_months` (6) [pack default]
  before the churn month, the share whose latest such snapshot was red.
- **Red then churned:** of the accounts that went red (first red snapshot, with the full horizon
  observed before the last movement month), the share that churned within the horizon. No figure is
  given for accounts never red: they have no comparable starting point, and a rate over a different
  window would mislead.
- Each with n and a 95% Wilson interval; under 30, "small sample" [pack default]. Champion status is
  current only, so it is left out of the back-test score. One snapshot per account per question, so
  repeated months don't inflate n.
- The report names each rate's starting point ("churns whose latest score before the churn was red";
  "accounts that turned red, with 6 months observed after their first red score, and churned within
  those 6 months"). They can differ widely, and the report says by how much: JSON
  `red_earlier_not_last` counts churns red earlier in the horizon but not at their last score (left out
  of the first rate); `red_too_recent` counts accounts whose first red score has under 6 months
  observed after it (left out of the second), and `red_too_recent_churned` how many of those churned.

## Retention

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
  counts as expansion.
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
- Business-day deadlines and contract notice mechanics (address, form, who may send) are for a
  person reading the contract.
