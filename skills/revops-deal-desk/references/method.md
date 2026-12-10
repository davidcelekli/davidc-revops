# Method: checks, defaults and process design

Source labels: [research], [practitioner], [company], [vendor], [pack default] (see
`../../revops-icp-scoring/references/method.md` for definitions). Every threshold can be changed in
`policy.json`, and the report prints the label next to each one it uses.

## Policy file

```json
{
  "tiers": [
    {"max_discount": 10, "approver": "none"},
    {"max_discount": 20, "approver": "Manager"},
    {"max_discount": 30, "approver": "VP Sales"},
    {"max_discount": 100, "approver": "CFO"}
  ],
  "approver_rank": {"none": 0, "manager": 1, "vp sales": 2, "cro": 2, "cfo": 3, "ceo": 3},
  "review_terms": ["opt_out", "mfn", "uncapped_liability", "free_months", "ramp", "termination_for_convenience"],
  "standard_payment_terms": ["annual_upfront", "net_30"],
  "term_min": 12, "term_max": 36,
  "multi_year_discount_flag": 20,
  "reason_required_from": 10,
  "fiscal_year_start_month": 1
}
```

A discount exactly on a boundary (e.g. 20%) needs the higher tier. Every approver named in
`tiers` must have a rank in `approver_rank`, or the run stops with a JSON error. Unknown keys also
stop the run, so a typo can't be silently ignored. The default `approver_rank` already ranks
common titles: manager, director, VP, vice president, head of sales, CRO, chief revenue officer,
CFO, chief financial officer, CEO, chief executive officer. A policy that sets `approver_rank`
replaces these defaults, so list every title your approver field uses; anything else is
reported as "approver not recognised".

## Reading the files

- **Statuses** are read as won ("Closed Won", "Closed-Won", "closed_won", "won"), lost ("lost",
  "Closed Lost" and variants) or open (anything else, blank included). Open deals are left out of
  win rates. With no status column every deal is treated as won and the report says so.
- **Terms** may be "36", "36 months" or "3 years". Non-standard terms are matched ignoring case and
  spaces ("MFN", "Free months: 2"). A bare `free_months` means 1 month, and the finding says so.
- **Discounts**: when every discount value without a % sign is 1 or less, the column is read as
  fractions (0.15 = 15%) and the report says so.
- **Dates**: ISO, US ("3/10/2026"), "Mar 10, 2026", "10 March 2026", "10.03.2026". Day-first or
  month-first is decided once per file (deals, invoices, amendments each on their own), from the
  numeric dates in all its date columns that can only be read one way (25/03/2026); `requested_at`,
  `approved_at` and the discount expiry count as evidence too. One column is enough to settle the
  whole file. A file with both kinds stops the run with a JSON error naming the columns and a value
  from each. With no evidence, slash dates are month-first and dot or dash dates day-first, and the
  Data check says "assumed". `date_order` in the policy (`dmy`, `mdy`, `auto`) or `--date-order`
  (which wins) sets the order for every file. The decision per file is in the summary under
  `data_notes.date_order` (evidence in `date_order_evidence`). Unreadable values are counted per
  column in the report's "Data check". An `--as-of` that doesn't parse stops the run.
- **Amounts** (deal list and net price, price-book list price, invoice amount, amendment change):
  a currency symbol or ISO code before or after the number (`CA$ 12,000`, `¥1,200,000`,
  `12 000 EUR`, `USD 5,000`), a minus sign or brackets for a negative, and spaces or `'` as
  thousands separators. A bare `$` is read as USD and a bare `¥` as JPY [pack default]; an amount
  with no currency written fits any currency. Thousands and decimal separators are decided per
  column from values that read one way only (`1,234.56`, `8.400,50`, `9500.00`, `1.200.000`), else
  from the file's other amount columns. A single separator before three digits is a decimal mark
  when the part before it is 0 or longer than three digits (`0.125`, `12345.678`). With no evidence,
  `1,200` reads as 1200 (as before) but `1.200` is left out and counted ("separator could be
  thousands or decimals"), never guessed. In a deals file that shows comma decimals and nothing else,
  discount, uplift and quantity are read the same way (`12,5` is 12.5). In a
  column that uses both conventions each value is read by its own separators and the ones that read
  either way are left out. An unreadable net price is not a sale at list: the line is left out
  unless a discount gives the net. An unreadable invoice or amendment amount makes that deal's
  reconciliation "not assessed: unreadable amount", so it can't pose as leakage.
- **Currencies.** Each deal, exception and realization row records its currency (new last columns
  `currency` in all three CSVs, and `source_currency` in `deal_checks.csv`). Amounts in two
  currencies are never added or compared:
  - deal vs price book in different currencies: the price-book check is "not assessed: currency
    mismatch" and the deal is priced against its own list price;
  - lines of one deal in different currencies: the odd line is left out, with a finding;
  - invoices or amendments in another currency than the deal: that deal's reconciliation is "not
    assessed: currency mismatch" (summary `reconciliation.not_assessed`);
  - won deals in several currencies: `weighted_discount`, overall realization and the leakage,
    timing and overbilling totals are `null`, with one figure per currency next to them
    (`weighted_discount_by_currency`, `realization.by_currency`, `reconciliation.by_currency`);
    `realization.csv` gets one row per group and currency (deals with no currency written form an
    "unstated" group when two or more currencies are stated, else join the one stated); R-squared on deal size is "not
    assessed: currency mismatch". Rates and shares counted from deals are unaffected.
  - deals with no currency written join the run's only currency; when the files hold two or more,
    they are keyed "unstated" everywhere (exception `currency`, `realization.csv`, every per-currency
    figure), and their amounts are shown with no symbol. Whenever more than one currency appears
    anywhere in the run (deals, price book, invoices or amendments), the leakage, timing and
    overbilling totals are `null` with `reconciliation.by_currency` beside them, even if only one
    currency has exceptions; `reconciliation.currencies_in_run` lists them.
  - `fx_rates` (`{"USD": 1, "EUR": 1.08}`, value of one unit in the report currency, which is the
    one at 1) converts every amount when it is read, so all checks run in one currency; amounts
    with no currency written are taken as the report currency. The report's Data check states the
    rates, `source_currency` keeps the original, and a currency in the files with no rate stops the
    run.
- **Missing inputs** make a check "not assessed", never a violation: no approver column (approval
  check), no lost deals (win rate by band), no 12-month deals (multi-year check), no invoice deal
  ID column or no dates (reconciliation), no non-standard terms column (effective discount and
  repeated exceptions, unless payment terms are there), no segment column (the segment version of
  repeated exceptions), no expiry column (discount expiry). No won deals or an empty file stops
  the run with a JSON error.
- **Discount expiry** is read from `discount_expiry`, `discount_end_date` or `promo_end_date`. Any
  text counts as an expiry ("at renewal" too); only a blank is flagged.

## Per-deal checks

| Check | Default | Source |
|---|---|---|
| Discount tier vs recorded approver | under 10 none, 10-20 Manager, 20-30 VP/CRO, 30+ CFO/CEO; passes when the recorded approver's rank is at least the rank of the tier's approver | synthesis of HubSpot's tiered approvals [company], a Resonate example [vendor] and a T2D3 matrix [practitioner]; the 30% line follows McKinsey's directional 2014 analysis [practitioner] |
| Approver text not in `approver_rank` | its own finding, "approver not recognised", not an under-approval | [pack default] |
| Line-level discount | each line is checked against the tiers too; a line worth 10% or more of the deal's list value sets the approver for the whole deal, a smaller one is still listed | [pack default] |
| Non-standard terms | opt-out, MFN, uncapped liability, free months, ramps, termination for convenience: always review, and one approver level up | a moderate discount plus a risky term should escalate further than the discount alone [practitioner, weak]; the one-level rule is a [pack default] |
| Payment terms | anything but annual upfront or net 30 is flagged | [pack default] |
| Term | outside 12-36 months is flagged | [pack default] |
| Multi-year discount | flagged when a multi-year deal's discount is more than 20 points above the median discount of 12-month deals | the 20-point cutoff is a [pack default]; SaaStr says multi-year deals typically carry an *extra* 10-20% [practitioner] |
| Reason code | required from 10% | the 10% cutoff is a [pack default]; Ibbaka says to log a reason on every discount [practitioner] |
| Effective discount | with free months, the effective rate sets the tier when it reaches a higher one than the headline discount (see below) | [pack default] |
| Discount expiry | a discounted won deal with a blank expiry, when the column exists | [pack default] |
| List price vs price book | more than 0.5% apart | [pack default] |
| Net vs list x (1 - discount) | more than 1% of list apart | [pack default] |

Deal discount = 1 - (sum of net x quantity) / (sum of price-book list x quantity). A line with no
net price and no discount is counted at list price, and the report counts such lines.

**Effective discount.** Free months are a discount the headline rate doesn't show. With free
months on a deal:

```
effective = 1 - net contract value / (list annual x term years)
net contract value = net annual x (term months - free months) / 12
```

For example, 8% off a 12-month deal with 3 free months is 1 - 0.92 x 9/12 = 31% effective. When
the effective rate falls in a higher approval tier than the headline discount, the effective rate
sets the tier, and the finding names both rates. In that case the free months don't also push the
deal one more level up (they are already priced in); other review terms still do, and free months
still go to finance or legal for review. A bare `free_months` counts as 1 month and the finding
says "assumed". A deal with free months but no readable term is "not assessed" (the report counts
them), never measured against an assumed 12 months. Uplifts are left out of both sides, and ramps
aren't covered (they need a price schedule per year).

**Why expiry matters.** A discount with no end date carries into the renewal, because the renewal
quote usually starts from the current price. A one-off concession then becomes a permanent price
cut.

## Discount analysis

| Analysis | What it shows | Source |
|---|---|---|
| Bands, segment, product, rep | where discounting concentrates; reps at 1.5x the team average or more, with 5+ deals | [pack default] |
| Week of quarter (1-13) | average discount by week of the fiscal quarter | spec §5; weeks are a [pack default] cut |
| Last 14 days of the quarter vs the rest | quarter-end pressure. The 14-day window is a [pack default]. InsideSales Labs data (2017, general B2B) showed lower win rates at quarter end, as context only; it gives no day window | [vendor] |
| Round numbers | share of discounts on multiples of 5%; habit rather than a calculation | Winning by Design reads high, round discounts as a sign of weak process [practitioner]; the 40% flag is a [pack default] |
| Explained variation | R-squared of discount on log deal size and term years. A low share means discounts are ad hoc or the reasons aren't recorded. "Not testable" when size, term or discount doesn't vary; "too few deals" under 10 | Ibbaka's dispersion test [practitioner]; the 30% flag is a [pack default] |
| Win rate by band | only with lost deals; open deals left out; confounded by deal size and competition | Umbrex analysis set [practitioner] |
| Break-even | a discount d needs win rate x 1/(1-d) to keep revenue flat; e.g. 20% off needs 20% → 25% | Winning by Design [practitioner] |
| Sample size | under 30 won deals the report and every recommendation say "indicative only" | [pack default] |
| Intervals on rates | win rates (by band and overall), repeated-exception shares and the shares in `rate_intervals` carry n and a 95% Wilson score interval (`ci_low`, `ci_high`); n under 30 is flagged `small_sample` (`small_sample_n`). Only for rates counted from deals, never for value-weighted figures | Wilson interval: standard statistics; the 30 cutoff is a [pack default] |
| Price realization | net / price-book list, summed over won deals (annual values), overall and by fiscal quarter, segment and rep, in `realization.csv`. Weighted by value, so one big deal counts for more than a small one; overall it is 100 minus the weighted discount | [pack default] cut |
| Bunching under an approval line | for each tier boundary B, won deals with a discount in [B-2, B) vs [B, B+2). Flagged when 5 or more sit under the line and at least 3x as many as over it: "discounts cluster just under the B% approval line". Deals shaped to avoid the next approver | window, minimum and ratio are [pack default] |
| Exceptions granted again and again | each non-standard term, and each non-standard payment term, on 20% or more of won deals overall (with 10+ won deals), or within one segment with 10+ won deals. A segment is reported only for terms not already that common overall | [pack default] |

## Recommendation triggers

| Recommendation | Trigger | Label |
|---|---|---|
| Enforce approval in the quoting tool | any under-approved deal | [pack default] |
| Map approver values | any unrecognised approver | [pack default] |
| Finance reviews reconciliation | any possible leakage | [pack default] |
| Require reason codes | more than 20% of won deals discounted at or above the reason cutoff with no reason | [pack default] |
| Review a rep's discounting | rep at 1.5x the team average with 5+ deals | [pack default] |
| End-of-quarter guardrail | late-quarter average more than 3 points above the rest | [pack default] |
| Publish discount bands and give-gets | R-squared under 30%, or round-number share above 40% | [pack default] |
| Lock list prices | any price-book or net-math mismatch | [pack default] |
| Billing start required at close | any late billing start | [pack default] |
| Review deals just under an approval line; consider approval by deal-level margin, not the discount line alone (decision) | any flagged boundary | [pack default] |
| Make a repeated exception a standard option with set rules, or stop granting it (decision); names the term, share and segment | any repeated exception, top 3 terms | [pack default] |

## Reconciliation (booked vs billed)

**Expected per contract year k** = annual net x (1 + uplift)^k. Year 1 is reduced by free
months. With monthly or quarterly billing they may also be taken as months with no invoice, so
a first invoice that starts when the free months end is not a late start. A final partial year (e.g. months 13-18 of an 18-month term) is prorated. Amendments
(`--amendments`: deal_id, effective_date, annual_change) add their annual change from the
effective date, prorated by days.

**Expansions billed on the parent.** An amendment may name the deal that sold it
(`source_deal_id`; also read from `expansion_deal_id`, `source_opportunity_id`,
`expansion_opportunity_id`, `upsell_deal_id`). That won deal, when it has no invoices of its own,
is billed through the amendment: it is not checked for invoices and the report counts it. The
amendment's billing is checked in the contract year it takes effect, on the parent's days
invoiced since then: the rate billed after the effective date less the rate billed before it in
that year (or, when it takes effect at the start of a year, less the contracted base rate), against
the annual change prorated by days. A shortfall beyond 2% of that expected amount is "amendment
not invoiced" (nothing billed) or "amendment underbilled" against the source deal, possible timing
difference within 45 days of the effective date and possible leakage after. That shortfall is then
left out of the parent's year check so it isn't counted twice. In later years the change is part
of the parent's rate. Without the column nothing changes.

**Assigning invoices.** Each invoice's service period (period start to period end) is spread
over contract years by the days it overlaps each year; never by rounding dates. When there is no
period end, the period is one billing period long, capped at the next invoice's start. The billing
period comes from the invoice periods, else `payment_terms` (monthly, quarterly, semi-annual,
annual), else the spacing between invoices, else 12 months. Invoice starts within 7 days of a
contract anniversary [pack default] are treated as on it. Amounts billed before the start or
after the end fall into the first or last year.

**One-time fees.** A deal line is one-time when its `charge_type` (deal line first, then the
price book) says one-time, once, one-off, non-recurring or setup and has no recurring or period
word: "Subscription incl. setup" or "Retainer - monthly" stay recurring, and "Services" alone says
neither. Without a charge type that decides, the price-book unit must be made of one-time words
only (`one_time_units`: one_time, once, project, setup, sprint, engagement, workshop,
implementation, fixed_fee, flat_fee, non_recurring [pack default], plus filler like "per" or
"fee"). A unit that mentions one among other words ("per site (setup included)") is assumed
recurring and listed in the Data check. A blank or unknown unit stays recurring. Contract years,
uplifts, free months and the late-start amount use the recurring value only. When the invoices
carry `charge_type`, one-time rows are compared with the booked one-time total. Otherwise the
fee is taken off year 1's billing, since it usually rides on the first invoice; a fee never
billed then shows as a year-1 underbill that names it. Discounts, approvals and realization
still use the whole deal. Setting `one_time_units` replaces the list, so name every word you need.
A charge type that says neither one-time nor recurring (e.g. "Advance") leaves the unit to decide.
Column names read as the charge type: `charge_type`, `billing_type`, `charge_model`, `recurrence`,
`revenue_type`; map any other header with `columns`. Known gap: when a first invoice carrying the
fee runs past the first anniversary, the part of the fee spread into year 2 isn't taken off.

**Invoice status and credit notes.** With a `status` column, void, voided, failed, draft,
uncollectible, cancelled and deleted invoices are left out of billed. Paid, open and other known
billed statuses count; an unknown status counts as billed and is listed in the report. With a
`type` column, credit notes and refunds (the whole value: credit note, credit memo, credit,
refund, CN; not "Credit card payment") net against billed (as negatives, whatever sign the
export uses). A credit for a duplicate's amount cancels it when it falls inside the duplicate's
period or, with no period of its own, is dated within 60 days of it (`credit_match_days`
[pack default]); both then drop out. Credits never count as days invoiced or as a billing
start. Status is read from `status`, `invoice_status` or `payment_status`; type from `type`,
`invoice_type`, `document_type`, `doc_type` or `transaction_type`. Without these columns nothing
changes.

**Double billing.** Invoices are paired when their service periods overlap by at least half the
shorter one, the amounts are within the 2% tolerance, and together they bill more than the rate
in force for that period, uplifts and amendments included, less what the other invoices already
bill for it. So two lines billed separately for one period, or an upsell billed on its own invoice
after an amendment, are not a pair; nor is an overlapping invoice for a different amount. An
amendment top-up invoiced twice on top of a year already prepaid is a pair. Days invoiced are counted once, however many
invoices cover them, and amendments are expected from their effective date. An
invoice without a period end runs one billing period, cut at the next later start; so without
period ends only invoices on the same start date can pair. The half-period overlap
(`double_billing_overlap`, 0.5) is a [pack default].

**Annual prepayment.** An invoice with no period end whose amount matches a year at the rate in
force, with no other invoice starting within that year, is read as covering 12 months, whatever
the payment terms say.

**Late billing start.** When the first invoice starts more than 30 days after the contract start
[pack default], one "late billing start" exception (annual x gap days / 365) is raised: "possible
timing difference — check the service start date" up to 90 days [pack default], "possible
leakage" beyond. If every invoice follows a schedule that starts on the later date, the contract
years are measured from that date, so the delay isn't counted twice. Otherwise the late-start
amount is taken off any year-1 shortfall.

**Years checked.** A finished year, or one fully covered by invoices, is compared with its full
expected amount. The year in progress is checked two ways: the rate billed on the days invoiced
so far (catches a missed uplift or wrong price), and how far invoicing lags the days elapsed,
with one billing period of slack. A period skipped inside the year (a gap of more than half a
billing period, at least 7 and at most 30 days, before the as-of date, with a later period of the
same year invoiced) gets no slack: it is a "year N underbilled" row naming the dates, valued at the
year's rate for those days. Year 1's gap before the first invoice stays under late billing start,
and year 1 gaps adding up to no more than the free months are read as the free months. "Uplift not applied" compares the
base rate only: the amendment share of each year is taken off what was billed in it, so an
amendment billed alongside the base doesn't hide a missed uplift. Defaults: 2% tolerance, 45-day timing window for a missing
invoice [pack default].

| Exception | Label |
|---|---|
| No invoice, contract started more than 30 days ago (not raised when nothing recurring is due and the one-time charges were billed: those are checked against the fee) | possible timing difference within 45 days, otherwise possible leakage |
| First invoice starts more than 30 days after contract start | timing difference up to 90 days, otherwise possible leakage; check the service start date |
| A contract year that started more than 30 days ago with no invoice starting in it | possible timing difference within 45 days, otherwise possible leakage |
| Year billed at the previous year's rate despite an uplift | possible leakage |
| Year underbilled beyond tolerance (including an amendment not billed) | possible leakage |
| Amendment naming its source deal not billed, or billed short, in the year it takes effect | "amendment not invoiced" / "amendment underbilled" on the source deal; timing within 45 days, otherwise possible leakage |
| Year overbilled beyond tolerance | possible overbilling (customer risk) |

| Two invoices whose service periods overlap by half the shorter one or more, amounts within tolerance, that together bill more than the contract rate for that period | "possible double billing", possible overbilling (customer risk); the second invoice is left out of the year checks so the dollars aren't counted twice |
| One-time charges billed above or below the booked one-time fees (only when invoices carry `charge_type`) | "one-time fee overbilled" (customer risk) or "one-time fee underbilled" (timing within 45 days, otherwise leakage) |

These are the leakage points named across Conga, Sentra, Zuora and DealHub [vendor]. Reconcile
exports taken on the same date and for the same customers; sync lag creates false mismatches. An
invoice file with no deal ID column means reconciliation is "not assessed".

## Process design (for the recommendations)

- **When a deal desk is needed:** frequent order-form errors and approval delays, not company size
  (Salesforce [vendor]). Start with a written process and an audit of the last year's deals
  (RevOps.io [vendor]).
- **Service levels:**
  - same-day response; standard decisions within 1 business day, complex within 2;
  - the clock starts only when the request is complete;
  - report median and 90th percentile; escalate at 50/80/100% of the SLA;
  - approvals in parallel, not one after another.

  Source: Umbrex [practitioner]. A public example: GitLab's handbook gives a 6-business-hour
  response target (search excerpt) and tracked approval time against a 24-hour target
  [company].
- **Metrics:** approval cycle time, discount rate, share of non-standard deals, contract error rate,
  deal margin (Salesforce, Zuora [vendor]).
- **Give-gets:** longer term, annual prepayment, case study or reference, volume commitment;
  reason codes: multi-year, volume, competitive, reference, strategic (Ibbaka; Winning by Design
  [practitioner]).
- **No-negotiation option:** Atlassian publishes all prices and avoids one-off discounts, with set
  discounts for academic, nonprofit and similar groups [company].
- **Contract shapes:** Snowflake and Datadog bill committed amounts annually in advance and usage
  above the commitment in arrears (10-K filings [company]). The reconciliation covers the committed
  part; usage billing needs the usage export.

## Policy keys (all optional)

`tiers`, `approver_rank`, `review_terms`, `standard_payment_terms`, `term_min`, `term_max`,
`multi_year_discount_flag`, `price_tolerance_pct`, `net_math_tolerance_pct`,
`reason_required_from`, `line_share_floor_pct`, `fiscal_year_start_month`, `late_quarter_days`,
`rep_outlier_ratio`, `rep_min_deals`, `round_number_flag`, `r2_flag`, `missing_reason_flag`,
`late_quarter_gap_points`, `min_won_deals`, `billing_gap_days`, `late_start_timing_days`,
`recon_tolerance_pct`, `timing_window_days`, `anniversary_snap_days`, `bunching_window_points` (2),
`bunching_min_under` (5), `bunching_ratio` (3), `repeat_exception_share` (0.2),
`repeat_exception_min_deals` (10), `one_time_units` (see One-time fees), `small_sample_n` (30), `double_billing_overlap` (0.5), `credit_match_days` (60),
`date_order` ("auto"), `fx_rates` ({}; see Currencies).

## Output safety

`deal_checks.csv`, `reconciliation_exceptions.csv` and `realization.csv` are for review. A text
cell starting with =, +, -, @, a tab or a carriage return gets a leading `'`, so a spreadsheet
shows it instead of running it as a formula. Numbers, and text that is just a number ("-12.5"),
are left alone.
