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
  "amount_tolerance_pct": 0.5, "amount_tolerance_abs": 1.0, "reconcile_tolerance_pct": 2.0,
  "timezone": "UTC", "bookings_basis": "as in the deals file"
}
```

Keys left out keep their defaults. Also read: `columns` and `names` (see SKILL.md). An unknown key, a
value of the wrong kind or an unknown time zone stops the run with a JSON error (exit 1). A usage error
(no `--invoices` or `--out`) exits 2.

## Reading the data

- **Columns:** one column per field, chosen once per file: the config's `columns` first, then the
  built-in names (see `ALIASES` in the script). Headers not read are listed under Data notes.
- **Dates:** ISO, `YYYY-MM`, US, day-first and text dates; day/month order decided once per file.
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
  implementation, services, training). A blank or unknown charge type is left out of the usage and
  schedule checks and counted.
- **Due date:** the file's, else invoice date + the contract's payment terms, else net 30
  (`default_terms_days`) [vendor: Common Paper, 30 days from invoice in 62% of agreements]. Marked
  "computed" in `ar_ageing.csv`.
- **Payments:** when a payments file is given, an invoice's paid amount is the sum of its payments
  dated on or before each date; payments in another currency are left out and named. Without one,
  `paid_date` and `amount_paid` are used. An invoice marked paid with no date counts as paid at the
  as-of date, but past month ends can't be rebuilt, so DSO is "not assessed" (ageing still runs).
- **Duplicates:** an exact repeat of an invoice row (every cell the same) is counted once; two
  different rows with one invoice id are both left out of every total and named. Payments and usage
  rows repeating a `payment_id` or `usage_id` are counted once; usage rows for the same contract and
  month are otherwise summed (metering exports often split a month).
- **Contracts:** end date from the file, else start + term months - 1 day. Billing frequency:
  monthly (1), quarterly (3), semi-annual (6), annual (12), upfront (the whole term at the start).
  Billing timing: arrears if the cell says so, else advance [filing: Salesforce and Okta bill most
  subscriptions annually in advance; the wiki]. Commitment period: term (blank reads as term, and is
  listed under Usage terms missing), annual (each contract year) or monthly.
- **Deals:** only rows whose status reads as won are used (no status column: every row). Type: new,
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
- **Flags:** Commitment used up (overage now); Early renewal (ratio >= `burn_fast` 1.2, or run-out more
  than `burn_runout_margin_days` 30 before the period ends); Slow burn (ratio <= `burn_slow` 0.8); On
  pace; Pay as you go (no commitment: watch the trend). 1.2, 0.8 and 30 are [pack default]; the wiki
  says "well above 1" opens an early renewal [operator], and Snowflake notes consumption often exceeds
  the commitment and leads to early renewals [filing]. A monthly minimum is not burned (see usage
  billing). BIL-H03 hands used-up and early-renewal contracts to the renewal owner (the wiki).

## Contract billing schedule

- **Schedule:** annual value (else the commitment annualised: term commitment x 12 / term months,
  annual as is, monthly x 12) x frequency / 12 per period, periods from the start date every
  `frequency` months to the end; upfront is one period for the term. Periods count when they have
  started (advance) or ended (arrears). Schedules come from the booked deal [operator]; commitments
  billed in advance, overage in arrears [filing: Datadog].
- **Billed** = recurring-charge invoices for the contract issued by the as-of date, net of credit notes.
  Usage and overage invoices are not counted (shown in `usage_billed_not_compared`).
- **Flags:** Matches (within tolerance); Schedule underbilled (with each due period that has no
  invoice within 15 days of its start, or issued from 31 days before it to its end); Billing not set up
  (no recurring invoice at all); Schedule overbilled (possible double billing); Starts later.
- Subscription line detail (uplifts, ramps, amendments, discounts) is `revops-deal-desk`'s.

## Possible double billing

An account with recurring invoices that have no contract id (self-serve) whose service months (period
start to end, else the invoice month) fall inside a contract's term (start to the as-of date) for the
same account that has recurring billing. The wiki's warning sign for hybrid motion and its audit
question BIL-Q10 ("a customer billed twice after moving to a contract"; unsourced).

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
  checked. Quarter rows sum whole quarters only.
- A finance file with no currency is read as the only invoice currency; with several invoice
  currencies, revenue is not assessed.

## RPO inputs

- **RPO** = deferred revenue + unbilled non-cancellable contract value at a point in time; cRPO is the
  part expected within 12 months [filing: Snowflake, Salesforce]. Exclusions differ by filer: ServiceNow
  leaves out contracts billed in arrears; Confluent and Snowflake leave out pay-as-you-go and on-demand
  use [filing]. So RPO is a floor, not a forecast (the wiki's failure mode "RPO read as a revenue
  forecast").
- **Per open contract:** contracted total (the schedule over the whole term), recurring billed to date,
  **unbilled contracted** = max(0, total - billed), **scheduled next 12 months** = periods starting
  (advance) or ending (arrears) in the next 12 months, capped at the unbilled value. Cancellable "yes"
  is excluded; "not stated" is included as "confirm". The 12-month figure is time-based; consumption
  businesses estimate their 12-month share from past consumption, so it can differ [filing: Snowflake].
- The totals in the report are an input. Finance adds deferred revenue and decides what is RPO.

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
