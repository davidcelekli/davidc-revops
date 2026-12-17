# Method: formulas, thresholds and defaults

Source labels: [research], [practitioner], [company], [vendor], [filing], [standard], [operator] or
[pack default], as defined in `../../revops-icp-scoring/references/method.md` ([filing] is a public
company's annual or quarterly report; [standard] an accounting standard or its official summary;
[operator] the wiki's anonymised operator interviews). A [pack default] is this pack's own choice, with
no source behind its size. "The wiki" means the RevOps wiki pages listed in SKILL.md; where the wiki
marks a claim as its own reasoning (`unsourced`), this file says so. Every threshold can be changed in
the config. Full citations are in `sources.md`.

**Not accounting advice.** Revenue, deferred revenue and RPO are finance's figures. The skill checks
billing against contracts, lists inputs, and checks billings against finance's own revenue file.

## Config file

```json
{
  "ageing_buckets": [30, 60, 90], "over_days_share": 60,
  "dso_months": 12, "dso_trailing_months": 3,
  "dso_benchmark_median": 59, "dso_benchmark_top_quartile": 38, "dso_min_invoices": 10,
  "default_terms_days": 30, "standard_terms_days": 30,
  "chase_after_days": 30, "chase_recency_days": 14, "owner_after_days": 60,
  "usage_billing_lag_days": 15, "usage_in_arrears": true, "first_invoice_days": 30,
  "burn_fast": 1.2, "burn_slow": 0.8, "burn_window_months": 3, "burn_runout_margin_days": 30,
  "rpo_include_arrears": true, "price_changes": [], "price_change_months": 2, "price_change_min_accounts": 30,
  "price_change_min_events": 5,
  "amount_tolerance_pct": 0.5, "amount_tolerance_abs": 1.0, "reconcile_tolerance_pct": 2.0,
  "timezone": "UTC", "fiscal_year_start_month": 1, "date_order": "auto", "bookings_basis": "as in the deals file"
}
```

Keys left out keep their defaults. Also read: `columns` and `names` (see SKILL.md). An unknown key, a
value of the wrong kind or an unknown time zone stops the run with a JSON error (exit 1). A usage error
(no `--invoices` or `--out`) exits 2.

## Reading the data

- **Columns:** one column per field, chosen once per file: the config's `columns` first, then the
  built-in names (see `ALIASES` in the script). Headers not read are listed under Data notes.
- **Day/month order:** one order per file. Only dates that read one way (`25/03/2026`, `03/25/2026`) vote; ISO dates,
  impossible ones (`45/13/2026`) and `03/04/2026` don't. Two thirds of the votes [pack default] decide, and the odd
  values are left unread and listed: 2 against 1 is decided, 3 against 2 and 1 against 1 are not. A file with no vote,
  or an undecided one, takes the order the run's other files agree on, and a note says so. When they disagree or none
  tells, it is read month first: the assumption, the number of dates it touches and the setting stand at the top of
  the data notes. In an undecided file a date with one reading keeps it. Only an undecided file that no other file
  settles, with more than 5% of its rows [pack default] on a date with two readings, is withheld: a file the run needs
  (invoices, contracts or payments) stops it with an error that names the setting, any other file is left out and what
  needs it says "not assessed" and why. `date_order` in the config (`dmy`: 03/04 is 3 April; `mdy`: 4 March; `auto`)
  always wins. A time after the date (`01/02/2026, 10:15 AM`) is fine.
- **Dates:** ISO, `YYYY-MM`, US, day-first and text dates.
  A timestamp with an offset (`2026-03-31T23:30:00-05:00`, `...Z`) is converted to `timezone` before its
  date is taken; one without an offset keeps its written date. Billing tools differ here: Stripe's
  reports use UTC while its charts use the account's zone, so monthly totals can differ [vendor:
  Stripe]. Set `timezone` to the zone finance closes the books in. Ageing and DSO count calendar days:
  payment terms and days past due are calendar days, so no business-day clock applies.
- **Numbers and currency:** `.` decimal point, optional `,` thousands, a currency sign or code before
  or after. The currency column wins; a code or sign in the amount is used when there is no column; a
  cell whose code differs from the column is left out and named. Amounts in different currencies are
  never added: every total is per currency. A bare `$` or `¥` names no currency on its own.
- **Invoices:** a row whose type contains "credit", or with a negative amount, is a credit note; it
  reduces the invoice named in `credits_invoice_id` from its own date, else it is an unapplied credit.
  Status words: paid; open (open, sent, overdue, partially paid...); void (also draft, cancelled:
  left out); failed; disputed; written off (open in past month ends, zero at the as-of date); applied
  (credit-note states). Other statuses are read from payments and dates only, and counted in Data notes.
  Charge type words: recurring (subscription, seat, platform, commitment, prepaid, capacity, minimum),
  usage (usage, overage, metered, consumption, pay as you go, true-up), one_time (setup,
  implementation, services, training). Words inside a longer text count ("Annual platform fee"),
  and text that fits two kinds is unknown. An invoice with a blank or unknown charge type is left out of the usage checks and
  counted. One_time also covers migration, consulting, travel, expenses, tax, interest and late fees. On a contract with a
  fixed fee only, a blank type is read as that fee when no invoice of the contract is typed recurring, or when the amount is a
  period's fee; a word not known never is. The schedule check is "not assessed" when those left out would close a gap; RPO is
  "not final" (below). On a contract with usage it could be either, so RPO leaves the contract out and names it.
- **Due date:** the file's, else invoice date + the contract's payment terms, else net 30
  (`default_terms_days`) [vendor: Common Paper, 30 days from invoice in 62% of agreements]. Marked
  "computed" in `ar_ageing.csv`.
- **Payments:** when a payments file is given, an invoice's paid amount is the sum of its payments
  dated on or before each date; payments in another currency are left out and named. Without one,
  `paid_date` and `amount_paid` are used. An invoice marked paid with no date counts as paid at the
  as-of date, but past month ends can't be rebuilt, so DSO is "not assessed" (ageing still runs).
- **Duplicates:** an exact repeat of an invoice row (every cell the same) is counted once; two
  different rows with one invoice id are both left out of every total and named. Payments and usage
  rows repeating a `usage_id` are counted once, and so are payment rows repeating a `payment_id` for the same invoice
  (one payment can settle several invoices, so each invoice it names keeps its share; repeats that differ in date or
  amount are named); usage rows for the same contract and
  month are otherwise summed (metering exports often split a month).
- **Contracts:** end date from the file, else start + term months - 1 day. Billing frequency:
  monthly (1), quarterly (3), semi-annual (6), annual (12), upfront (the whole term at the start).
  Billing timing: arrears if the cell says so, else advance [filing: Salesforce and Okta bill most
  subscriptions annually in advance; the wiki]. Commitment period: term (blank reads as term, and is
  listed under Usage terms missing), annual (each contract year) or monthly.
- **Deals:** only rows whose status reads as won are used (no status column: every row).
  "Closed Won - awaiting PO" is won, "Won - pending signature" isn't yet. Type: new,
  expansion (upsell, add-on, cross-sell), renewal, else other. A deal with no currency takes the only
  invoice currency when there is one, and says so.

## AR ageing and collections

- **Open balance** at date D = invoice amount - payments dated on or before D - credit notes against it
  dated on or before D, floored at 0. Void invoices are 0.
- **Days past due** = as-of date - due date; **buckets** Current (not yet due), 1-30, 31-60, 61-90, 91+
  [pack default: `ageing_buckets`]. Ageing groups unpaid balances by how long they have been
  outstanding [vendor: Stripe]. **Share over 60 days** = open balance more than `over_days_share` days
  past due / all open balance; the wiki watches "share of receivables over 60 days, from the ageing
  report" [vendor: Stripe, via the wiki].
- **Not chased:** more than `chase_after_days` (30) past due and no chase (chases file or
  `last_chase_date`) since the due date, or none in the last `chase_recency_days` (14). The 30 days is
  the wiki's own audit question, "who owns an invoice that is 30 days overdue?" (BIL-Q08); the 14-day
  recency is [pack default]. A weekly ageing review with owners is the wiki's fix [vendor: Stripe;
  unsourced].
- **No owner:** more than `owner_after_days` (60) past due with no owner on the invoice or in the
  chase log; the wiki: "every invoice in the oldest ageing bands has an owner" [vendor: Stripe;
  unsourced].
- **Failed payment:** status failed; card-heavy sellers chase failed payments more than late ones
  [vendor: Upflow]. **Disputed:** a dispute cell or status; BIL-H02 routes it to the CS owner (the
  wiki's suggested hand-off, unsourced).
- Not chased is judged only with a chase log or a `last_chase_date` column, and No owner only with an owner
  column (invoices or chase log); without them both are "not assessed" in Data notes, never assumed.
- Unapplied credit notes and write-offs are reported apart, because a falling DSO can hide write-offs
  (the wiki, unsourced).

## Days sales outstanding

A month counts as complete only when the as-of date is after its last day. With an as-of date that is itself a month end,
that month is still open: DSO, bookings, billings, revenue, RPO and commitment burn stop at the month before, and a data note says so
(`last_complete_month` in the JSON). Run as of the next day to include it.

Per currency, at each of the last `dso_months` month ends before the as-of date:

- **AR** = open balances at the month end (above) + unapplied credit notes (negative).
- **Billed sales** in a month = invoices issued that month + credit notes issued that month.
- **Simple DSO** = AR / billed sales in the month x days in the month; **trailing** = AR / billed sales
  over the last `dso_trailing_months` (3) x their days. The simple method and the monthly-plus-trailing
  view are the wiki's own suggestions (unsourced).
- **Countback DSO:** from the latest month backwards, take each month's billed sales from AR; add that
  month's days while AR covers it, then the fraction AR left / billed x days of the month where it runs
  out. Up to 24 months; beyond that "not assessed". Upflow's benchmark uses countback [vendor: Upflow];
  it handles uneven billing better (the wiki, unsourced).
- **Excluded:** invoices paid by card on their issue date ("card payments settled at purchase"; the
  wiki, unsourced), and void invoices. Card-heavy mixes are paid far sooner (median delay about 1 day
  with card over 40% of the mix, against about 15 days under 20%) [vendor: Upflow], so they flatter DSO.
- **Benchmark:** SaaS median about 59 days, top quartile 38; all industries 56 [vendor: Upflow 2024,
  500+ organisations on its platform, countback, data period not stated]. The finding **DSO above
  median** fires when the latest countback DSO exceeds `dso_benchmark_median`. One vendor's platform
  data, not a norm: say so when quoting it.
- **Small sample:** fewer than `dso_min_invoices` (10) invoices in the trailing window [pack default].
- **Bunching:** a month billing more than twice the median month is named: annual invoicing in one
  quarter inflates that quarter's DSO with no change in payment behaviour (the wiki, from Salesforce's
  annual-in-advance billing [filing] plus its own reasoning).
- **Average terms** = mean (due date - invoice date) of invoices in the trailing window, to read DSO
  against; 30 days from invoice is the standard term in 62% of one vendor's agreements [vendor: Common
  Paper].

## Usage billing and the unbilled usage rate

Per usage contract (one with a commitment, an overage rate, a usage `pricing_model`, or a unit rate
and no annual value) and month:

- **Value drawn** = units x `unit_rate`. With a commitment, value is drawn against it within the
  commitment period (the term, each contract year, or each month); value above what is left is
  converted back to units and billed at `overage_rate`. A blank or zero commitment is pay as you go: every unit at
  `unit_rate` (else `overage_rate`). The commitment-plus-overage structure, overage monthly in arrears,
  is Datadog's [filing]; prepaid credits and dollar commitments with an overage rate are the operator's
  [operator]. Minimums that reset monthly or annually change the accounting [research: Deloitte 2019],
  so the period is a field, not a guess.
- **Invoiced** = usage-charge invoices for the contract (by contract id; by account only when the
  account has one usage contract), net of credit notes against them, placed in their **service
  month**: `period_start`, else the month before the invoice date (`usage_in_arrears`, as Datadog bills
  overage monthly in arrears [filing]).
- **Flags:** Within commitment (nothing billable, nothing invoiced); Billed (within tolerance); Billed
  above usage; Not yet due (month end + `usage_billing_lag_days` (15) [pack default] not yet passed);
  Unbilled usage (nothing invoiced); Underbilled usage (invoiced below billable, with the implied rate
  = invoiced / billable units). Tolerance = the larger of `amount_tolerance_abs` (1.0) and
  `amount_tolerance_pct` (0.5%) of the expected amount [pack default].
- **Unbilled usage rate** = (value of billable usage with no invoice + shortfall where billed low) /
  value of all billable usage, at contract rates, over closed months; per currency; also the latest
  closed month. Usage inside a prepaid commitment and usage the contract makes free are excluded. This
  is the wiki's own definition (unsourced); no published rate exists. The only benchmark nearby is
  revenue leakage of all kinds, framed at 3-5% or more of revenue [research: MGI, analyst summary].
- **Coverage:** the usage file's first to last month is its range. Inside it, a month with no row for a contract
  is zero usage; a month outside it (or a commitment period that began before it) is "not assessed: usage does
  not cover ...", for usage billing and burn alike, so a short export never reads as low usage.
- A contract missing the rate, start date or a readable commitment period is "not assessed"; a month
  with overage and no overage rate is "not assessed", never priced at the committed or list rate.
  Usage given by account where the account has two usage contracts, or with two metrics against one
  rate, is "not assessed".

## Commitment burn

The same formula and defaults as `revops-renewals` (consumption here is valued as units x unit rate, and day counts include both ends, so figures can differ slightly):

- **Burn ratio** = (consumed / committed) / (days elapsed / days in the commitment period), through the
  last whole month of usage; **run-out** = that date + (committed - consumed) / average daily
  consumption over the last `burn_window_months` (3) months. The wiki's own definition (unsourced);
  MongoDB annualises 90 days of usage for direct customers [filing].
  `counted_to` is the day both shares run to, so usage in a month still open is in neither.
- **Flags:** Commitment used up (overage now); Early renewal (ratio >= `burn_fast` 1.2, or run-out more
  than `burn_runout_margin_days` 30 before the period ends); Slow burn (ratio <= `burn_slow` 0.8); On
  pace; Pay as you go (no commitment: watch the trend). 1.2, 0.8 and 30 are [pack default]; the wiki
  says "well above 1" opens an early renewal [operator], and Snowflake notes consumption often exceeds
  the commitment and leads to early renewals [filing]. A monthly minimum is not burned (see usage
  billing). BIL-H03 hands used-up and early-renewal contracts to the renewal owner (the wiki).

## Contract billing schedule

- **Schedule:** annual value (else the commitment annualised: term commitment x 12 / term months,
  annual as is, monthly x 12) x frequency / 12 per period, periods from the start date every
  `frequency` months to the end; upfront is one period for the term. A last period the end
  date cuts short is expected pro rata (whole months, else days), as in RPO. Periods count when they have
  started (advance) or ended (arrears). Schedules come from the booked deal [operator]; commitments
  billed in advance, overage in arrears [filing: Datadog].
- **Billed** = recurring-charge invoices for the contract issued by the as-of date, net of credit notes.
  Usage and overage invoices are not counted (shown in `usage_billed_not_compared`).
- **Flags:** Matches (within tolerance); Schedule underbilled (with each due period that has no
  invoice within 15 days of its start, or issued from 31 days before it to its end); Billing not set up
  (no recurring invoice at all); Schedule overbilled (possible double billing); Short last
  period (a question: the cut-short last period was invoiced at the full fee, so check whether the contract bills it in
  full; a pro-rata invoice is never flagged); Starts later.
- Subscription line detail (uplifts, ramps, amendments, discounts) is `revops-deal-desk`'s.

## Possible double billing

An account with recurring invoices that have no contract id (self-serve) whose service months (period
start to end, else the invoice month) fall inside a contract's term (start to the as-of date) for the
same account that has recurring billing. The wiki's warning sign for hybrid motion and its audit
question BIL-Q10 ("a customer billed twice after moving to a contract"; unsourced).

Two findings that are easy to mix up: **Schedule overbilled** is a contract's own recurring invoices adding up to more than its
schedule; **Possible double billing** is a self-serve charge, with no contract, in a month that a contract also bills. The report
names them apart and points from one to the other.

## Closed won to first invoice

- **Billing start** = the later of close date and contract start (deal's, else the linked contract's).
  For a pay-as-you-go or arrears contract, the first day after the first service month, since billing
  follows use.
- **First invoice** = earliest non-void invoice with the deal id or a linked contract id; else, for a
  deal with no linked contract, the account's invoices if the account had none before the close (marked
  "account"). The metric is the wiki's (closed-won handoff and BIL-Q02).
- A deal with no deal id, or whose account was billed before it closed, and no linked contract is "not
  assessed" rather than "Won, not invoiced".
- **Flags:** Late first invoice (more than `first_invoice_days` 30 [pack default]); Won, not invoiced
  (billing start over 30 days ago, no invoice); Starts later; Not yet due; On time. Median and
  90th percentile (nearest rank).

## Bookings, billings and revenue

- **Bookings** = won deal amount by close month, split new, expansion, renewal, other; letters of intent
  and verbal agreements are not bookings, and new and renewal are reported apart [practitioner: a16z;
  Kellogg]. State `bookings_basis` (total or annual value) [practitioner: a16z].
- **Billings** = invoices by invoice month, by charge type, plus credit notes (negative) [practitioner:
  Kellogg].
- **Revenue, deferred revenue, unbilled receivables:** finance's file, never computed here. Revenue is
  recognised as each obligation is satisfied [standard: IFRS 15].
- **Check:** billings = revenue + change in deferred revenue - change in unbilled receivables
  [practitioner: Kellogg; filing: Okta also subtracts the change in unbilled receivables]. A month whose
  gap exceeds the larger of `amount_tolerance_abs` and `reconcile_tolerance_pct` (2%) of billings
  [pack default] is a **Reconciliation gap**. The first finance month has no prior balance and is not
  checked. Quarter rows sum whole quarters only; `fiscal_year_start_month` (1) sets where quarters start. With another month
  the label is FY2027-Q1, named by the calendar year the fiscal year ends in. A plain 2026-Q1 is always a calendar quarter.
- A finance file with no currency is read as the only invoice currency; with several invoice
  currencies, revenue is not assessed.

## RPO inputs

- **RPO** = deferred revenue + unbilled non-cancellable contract value for service still to come, at a point in time; cRPO is the
  part expected within 12 months [filing: Snowflake, Salesforce]. Exclusions differ by filer: ServiceNow
  leaves out contracts billed in arrears; Confluent and Snowflake leave out pay-as-you-go and on-demand
  use [filing]. So RPO is a floor, not a forecast (the wiki's failure mode "RPO read as a revenue
  forecast").
- **Per open contract:** contracted total (the schedule over the whole term; a last period the end date cuts short counts for
  the months, else days, it runs: 18 months billed yearly is 1.5 years of the fee), recurring billed to date,
  **unbilled contracted** = max(0, total - billed), **scheduled next 12 months** = periods starting
  (advance) or ending (arrears) in the next 12 months, capped at the unbilled value. Cancellable "yes"
  is excluded; "not stated" is included as "confirm". The 12-month figure is time-based; consumption
  businesses estimate their 12-month share from past consumption, so it can differ [filing: Snowflake].
- The totals in the report are an input. Finance adds deferred revenue and decides what is RPO.

## Remaining performance obligations

Written to `rpo.csv` and `remaining_performance_obligations` in the JSON, one row per currency
[wiki: remaining-performance-obligations]:

- **RPO** = deferred revenue + unbilled non-cancellable contract value for service after that day, both at the same day: the
  latest closed month end for which the finance file has a deferred balance. A contract whose linked deal closed later was
  not signed yet and is left out.
- **How the columns tie:** `rpo` = `deferred_revenue` + `unbilled_non_cancellable` - `delivered_not_billed`.
  `unbilled_non_cancellable` is all that is contracted and not billed (the per-contract sum above, worked out again at that
  day); `delivered_not_billed` is the part of it for service already given: contracts billed in arrears, or an advance
  invoice that is late. The wiki's RPO is "not yet recognised", so that part is revenue earned, not RPO.
- **Usage commitments** are in with all that is unbilled: without usage nobody knows how much of one was delivered.
- **Counted:** only contracts stated as not cancellable. Where the contract doesn't say, the unbilled value has its own
  column (`unbilled_cancellable_not_stated`) and is not in RPO.
- **Left out and named** (`contracts_left_out`): no readable schedule, a later start with no signing date, and a
  commitment that is billed as usage, or that has an invoice with no charge type (it could be the fee or usage).
- **Not assessed:** no contracts, no finance file, no deferred balance in that currency, a negative deferred balance (a trial
  balance shows a liability with a minus: give it as a positive one), or no fee invoice that names one of the contracts. When
  some don't, the status says how many. Currencies are never added.
- **cRPO** = `deferred_revenue_12m` from the finance file (the part of deferred revenue finance expects to recognise in the
  next 12 months; balance sheets call it current deferred revenue) + the unbilled non-cancellable fees that fall in the 12
  months after that day. As in RPO, an `annual_value` fee is spread evenly over the days of the schedule period it pays for; what is
  billed fills the oldest periods first. Without the finance column, or with a usage commitment that runs past the 12
  months (the customer decides when to consume it), cRPO is "not assessed" and says why. Columns `deferred_next_12m`,
  `unbilled_next_12m`, `crpo`, `crpo_status`.
- **Arrears:** contracts billed in arrears are in RPO by default, with their service still to come. One filer leaves them out:
  `rpo_include_arrears: false` does that. `of_which_billed_in_arrears` shows their whole unbilled value either way.
- **Unknown charge types:** an invoice on a counted contract typed with a word not known ("Widgets") is not guessed to be the
  fee. The figures are given without it, it is listed (`invoices_not_counted`), and the status starts with "not final", as
  does cRPO's: if it is the fee, the unbilled part is too high by it.
- **contracts_counted:** the contracts whose unbilled value is in `unbilled_non_cancellable`: not cancellable, signed by that
  day, not ended, with a readable schedule. One that is billed in full counts, with 0 unbilled. Cancellable contracts, those
  that don't say, those in `contracts_left_out` and, with `rpo_include_arrears: false`, those billed in arrears don't.
- **Limits:** an operating estimate, not the figure for a filing. Not a forecast either (wiki: rpo-read-as-forecast): it is
  a committed floor that leaves out usage above a commitment, pay-as-you-go use and renewals, and longer contracts raise it
  with no more revenue a year.

## Price changes

Written to `price_changes.csv` and `price_changes` in the JSON, only when the config names a change [wiki:
pricing-change-surprises-customers]:

```json
{"price_changes": [{"name": "List price rise", "date": "2026-07-01", "notice_date": "2026-05-06"}]}
```

- **Windows:** the two months before the effective date and the two months from it (`price_change_months`, the wiki's "in
  the following two months"). The effective date is in the second window.
- **Measure:** customers with an event / customers billed in the window, per currency, for three events: an invoice issued
  in the window that is disputed, a credit note issued in it, and a refund (a negative payment) dated in it. Customers are
  counted, not invoices, so one customer disputing ten invoices is one. An event for a customer not billed in that window
  is left out.
- **"rose after the change"** needs all of: both windows with `price_change_min_accounts` (30) customers,
  `price_change_min_events` (5) customers after, a higher share, and p under 0.01 in a two-sided two-proportion test [pack
  defaults: three measures are tested at once]. Else "no clear rise", "not judged" (too few customers) or "too early" (the
  second window has not ended by the as-of date).
- **Not assessed:** no dispute column, no credit notes or no negative payments anywhere in the files: an absent kind of
  record is not a zero.
- **Limits:** a rise is not proof that the change caused it. A dispute flag cleared once settled hides older disputes.
  Churn on the affected plans is for revops-renewals.

## IFRS 15 / ASC 606 inputs on usage contracts

The five steps: identify the contract; identify the performance obligations; determine the transaction
price, including variable consideration; allocate it by relative stand-alone selling price; recognise
revenue as each obligation is satisfied [standard: IFRS 15; Deloitte's ASC 606 summary]. For usage
contracts step 3 needs the rate, the commitment, its reset period and the overage rate [research:
Deloitte 2019], and the rollover or expiry rule changes when revenue is recognised (the wiki,
unsourced). **Usage terms missing** lists open usage contracts lacking any of: unit rate, overage rate
(with a commitment), commitment period, rollover rule, start date, end date or term. The wiki: every
usage contract has these loaded before the start date [operator; unsourced].

## Payment terms and method

Invoices whose stated due date is more than `standard_terms_days` (30) after issue are listed by
contract; PostHog lowers the discount by 2.5 points for every 15 days beyond net 30 [company], so long
terms should be priced at the deal desk. The payment method mix of invoices paid in the last 12 months
is shown (card share shortens payment delays [vendor: Upflow]).

## Findings

Every finding carries `kind`, `subject`, `evidence` (the numbers and ids it rests on), `amount` (in
its own currency), and the `definition` and `source` above. Order: collections, DSO, usage, burn,
schedule, double billing, first invoice, reconciliation, usage terms, payment terms.

## Limits

- No dunning sequences, retry logic or dispute workflow: the wiki has no source for collections
  practice beyond ageing and DSO.
- No tax, FX conversion or country invoicing rules.
- Marketplace orders: only noted when the payment method says marketplace; disbursements are not
  reconciled.
- Rollover is listed, not applied: a rolled-over balance from a prior term is not added to the
  commitment.
- First-invoice matching by account is a fallback, marked as such.
