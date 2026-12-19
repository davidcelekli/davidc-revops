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
  "review_terms": ["opt_out", "mfn", "uncapped_liability", "free_months", "ramp", "termination_for_convenience",
                   "roadmap", "custom_product", "custom_delivery"],
  "standard_payment_terms": ["annual_upfront", "net_30"],
  "tiers_by_segment": {
    "SMB": [{"max_discount": 5, "approver": "none"}, {"max_discount": 15, "approver": "Manager"},
            {"max_discount": 100, "approver": "VP Sales"}]
  },
  "standard_uplift_pct": 5,
  "term_min": 12, "term_max": 36,
  "multi_year_discount_flag": 20,
  "reason_required_from": 10,
  "fiscal_year_start_month": 1
}
```

A discount exactly on a boundary (e.g. 20%) stays in the lower tier: `max_discount` reads "up to"
(see Shared definitions). `tiers_by_segment` gives a segment its own tiers (matched to the deal's
segment ignoring case); other segments use `tiers`. The wiki's matrix keeps one table per segment
because typical discounts differ: many enterprise buyers expect 10-20% off, while a product-led
company publishes a ladder with no approval inside it. `standard_uplift_pct` (default none, so no
check) flags a deal whose renewal uplift is below it. Every approver named in `tiers` or
`tiers_by_segment` must have a rank in `approver_rank`, or the run stops with a JSON error. Unknown keys also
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
  month-first is decided once per file, from the numeric dates in all its date columns that are a real date one way only
  (25/03/2026; an impossible 31/02 says nothing); `requested_at`, `approved_at` and the discount expiry count as evidence
  too. At least two thirds of them decide, and each date that isn't real in that order is listed and left unread. Under
  two thirds the file is undecided: a column whose own dates agree (at least 3, two thirds) is read its own way, and a
  date with one possible reading is read that way. An undecided file and one that shows nothing (quotes, approvals and
  booking checks often don't) follow the order the run's other files agree on. When none tells, or they disagree, slash
  dates are month first and dot or dash dates day first. The Data check names the files followed or the assumption first,
  with the number of dates it affects (`data_notes.date_check`; the rule is `scripts/date_order.py`, the same in every
  skill). Only an undecided file that no other file settles, with a two-way date in more than 5% of its rows, is withheld
  [pack default]: the deals file stops the run with an error that names `date_order`; another file's dates are not used
  and what needs them (reconciliation, turnaround, procurement, early discounts) is not assessed. One date that can't be
  read never stops a run. An order set in the config is followed, not judged, but when it makes more than 5% of a
  column's dates impossible, what rests on that column is not assessed. The note gives the number of dates and
  says that the columns may be written in different orders ("auto" reads each its own way). At 5% or under the figures
  stand and the dates are listed. `date_order` takes one value for all columns, not one per column. `date_order` in the policy (`dmy`, `mdy`, `auto`) or `--date-order`
  (which wins) sets the order for every file. The decision per file is in the summary under
  `data_notes.date_order` (evidence in `date_order_evidence`). Unreadable values are counted per
  column in the report's "Data check". An `--as-of` that doesn't parse stops the run.
- **Amounts** (deal list and net price, price-book list price, invoice amount, amendment change):
  a currency symbol or ISO code before or after the number (`CA$ 12,000`, `¥1,200,000`,
  `12 000 EUR`, `USD 5,000`) or a `currency` column on the row (deals, price book, invoices, amendments), a minus sign or brackets for a negative, and spaces or `'` as
  thousands separators. A bare `$` is read as USD and a bare `¥` as JPY [pack default], unless the currency
  column says which dollar it is (CAD, AUD ...). A currency written with the amount wins over the column, and the Data
  check counts the rows where they differ and lists column values that aren't a currency. An amount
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
    they are keyed "unstated" everywhere, also when the price book states a currency (exception `currency`, `realization.csv`, every per-currency
    figure), and their amounts are shown with no symbol. When no file states a currency at all, every amount is a plain
    number and the Data check says so. Whenever more than one currency appears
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
| Discount tier vs recorded approver | up to 10 none, over 10 to 20 Manager, over 20 to 30 VP/CRO, over 30 CFO/CEO; a discount at a limit stays in the lower tier; passes when the recorded approver's rank is at least the rank of the tier's approver | bands are a [pack default] shaped like HubSpot's tiered approvals [company] and a Resonate example [vendor]; "up to" limits as in Larkin's 2013 matrix (reps up to 20%) [research] and Salesforce's training example (above 25% to the manager) [vendor]; the 30% line follows McKinsey's directional 2014 analysis [practitioner] |
| Segment tiers | `tiers_by_segment`: a segment's own bands | the wiki's discount approval matrix: "keep one table per segment" [synthesis]; enterprise buyers often expect 10-20% (SaaStr [practitioner]); PostHog's published ladder [company] |
| Non-standard term or custom line with no approval | any term in the non-standard field, or any product not in the price book (a custom line), needs at least the first approval tier, whatever the discount; "nonstandard_unapproved" when nothing was recorded | GitLab: every non-standard element on the quote is approved [company]; Evolv's 10-K: financially significant terms reach finance before signature [filing] |
| Custom (non-catalogue) line | a product not in the price book: needs a recorded approval and a product or engineering feasibility check, or the price book needs the product | wiki: custom requests go to their own desk with engineering approval [operator]; GitLab roadmap approvals [company] |
| Renewal uplift below standard | uplift below `standard_uplift_pct`: a review term ("uplift_below_standard"), escalating one tier | discount approval matrix: "renewal uplift waived or capped" needs sales VP approval [synthesis]; "treat removing an uplift as a discount" [unsourced reasoning in the wiki] |
| Approved after close | `approved_at` later than the close date | wiki metric non-standard deal share: approval completeness; GitLab approves non-standard quotes before sending [company] |
| Approver text not in `approver_rank` | its own finding, "approver not recognised", not an under-approval | [pack default] |
| Line-level discount | each line is checked against the tiers too; a line worth 10% or more of the deal's list value sets the approver for the whole deal, a smaller one is still listed | [pack default] |
| Non-standard terms | opt-out, MFN, uncapped liability, free months, ramps, termination for convenience, roadmap, custom product, custom delivery: always review, and one approver level up | a moderate discount plus a risky term should escalate further than the discount alone [practitioner, weak]; the one-level rule is a [pack default] |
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
| Bands, segment, product, rep | where discounting concentrates. Segment, rep and week of quarter lead with the wiki's average discount: Σ(list × discount) ÷ Σ list over the group's won deals (`weighted_discount`, `by_segment_weighted`), 100% discounts left out, with the median deal discount beside it, by the same function as `discount_by_band.csv`, so the two agree. A group in more than one currency gets no weighted figure. The simple mean of per-deal discounts (each deal counted once) is kept and labelled (`avg_discount`, `by_segment`, `late_avg`, `other_avg`; `simple_mean_basis` says so). The rep outlier rule stays on the simple mean: 1.5x the team's simple mean or more, with 5+ deals; read the weighted column before calling it behaviour | wiki average discount by band; outlier ratio [pack default] |
| Week of quarter (1-13) | average discount by week of the fiscal quarter, value-weighted with the median and the simple mean beside it | spec §5; weeks are a [pack default] cut |
| Last 14 days of the quarter vs the rest | quarter-end pressure, as a simple mean per deal (`late_avg`, `other_avg`) with the value-weighted pair beside it (`late_weighted`, `other_weighted`). The 14-day window is a [pack default]. InsideSales Labs data (2017, general B2B) showed lower win rates at quarter end, as context only; it gives no day window | [vendor] |
| Discount approval time (deals file) | with `requested_at` and `approved_at` on the deals file: median and 90th percentile in business hours (`approval_business_hours`, `business_hours` [9, 17], Monday to Friday) and, labelled, in calendar hours (`approval_hours`, kept as it was). The deals file can't show time waiting on the rep, so this is not the deal desk turnaround metric; that needs `--approval-requests` (Deal process) | [pack default] clock |
| Round numbers | share of discounts on multiples of 5%; habit rather than a calculation | Winning by Design reads high, round discounts as a sign of weak process [practitioner]; the 40% flag is a [pack default] |
| Explained variation | R-squared of discount on log deal size and term years. A low share means discounts are ad hoc or the reasons aren't recorded. "Not testable" when size, term or discount doesn't vary; "too few deals" under 10 | Ibbaka's dispersion test [practitioner]; the 30% flag is a [pack default] |
| Win rate by band | only with lost deals; open deals left out; confounded by deal size and competition | Umbrex analysis set [practitioner] |
| Break-even | a discount d needs win rate x 1/(1-d) to keep revenue flat; e.g. 20% off needs 20% → 25% | Winning by Design [practitioner] |
| Sample size | under 30 won deals the report and every recommendation say "indicative only" | [pack default] |
| Intervals on rates | win rates (by band and overall), repeated-exception shares and the shares in `rate_intervals` carry n and a 95% Wilson score interval (`ci_low`, `ci_high`); n under 30 is flagged `small_sample` (`small_sample_n`). Only for rates counted from deals, never for value-weighted figures | Wilson interval: standard statistics; the 30 cutoff is a [pack default] |
| Price realization | net / price-book list, summed over won deals (annual values), overall and by fiscal quarter, segment and rep, in `realization.csv`. Weighted by value, so one big deal counts for more than a small one; overall it is 100 minus the weighted discount | [pack default] cut |
| Bunching under an approval line | for each tier boundary B (global tiers), won deals with a discount in [B-2, B] vs (B, B+2]; a discount at the line needs no higher approver, so it counts as under it. Flagged when 5 or more sit under the line and at least 3x as many as over it: "discounts cluster just under the B% approval line". Deals shaped to avoid the next approver | window, minimum and ratio are [pack default] |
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
after the end fall into the first or last year. One invoice that covers two or more whole contract years on its own
(a prepaid ramp, uplift or amendment) is the exception when days would show one year over and another under: each
year gets its own expected amount, and a difference in the total, if it is beyond tolerance, falls on the
latest year begun. An amendment prepaid on its own invoice to the same end is read with it, when together they
bill exactly what is due; if not, days decide. So a correct prepayment raises nothing and a short one raises a single row for the missing amount.

**One-time fees.** A deal line is one-time when its `charge_type` (deal line first, then the
price book) says one-time, once, one-off, non-recurring, setup, implementation, onboarding or
installation and has no recurring or period
word: "Subscription incl. setup" or "Retainer - monthly" stay recurring, and "Services" alone says
neither. Without a charge type that decides, the unit (a `unit` on the deal line, else the price
book's) must be made of one-time words
only (`one_time_units`: one_time, once, project, setup, sprint, engagement, workshop,
implementation, fixed_fee, flat_fee, non_recurring [pack default], plus filler like "per" or
"fee"). A unit that mentions one among other words ("per site (setup included)") is assumed
recurring and listed in the Data check. When the unit names no period (blank, "flat", "each",
"fee"), a product named only in one-time words ("Implementation", "Setup fee") is one-time; a
period in the unit ("project/year") keeps it recurring. Any other unit stays recurring.

**Annual value leaves one-time fees out.** `net_annual` and `list_annual` in `deal_checks.csv` are
the annual recurring value: one-time fees are not recurring revenue and are left out of ARR and
NRR (wiki [bookings, billings and revenue](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/bookings-billings-revenue.md),
[net revenue retention](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/net-revenue-retention.md)).
The fees are reported on their own: the `one_time_fees` column and the summary's `one_time_fees`
block (deals, total). Contract years,
uplifts, free months and the late-start amount use the recurring value only. When the invoices
carry `charge_type`, one-time rows are compared with the booked one-time total. Otherwise the
fee is taken off year 1's billing, since it usually rides on the first invoice; a fee never
billed then shows as a year-1 underbill that names it. Discounts, approvals and realization
still use the whole deal (list and net including the fee), so realization's numerator and
denominator are on one basis; free months reduce only the recurring part. Setting `one_time_units` replaces the list, so name every word you need.
A charge type that says neither one-time nor recurring (e.g. "Advance") leaves the unit to decide.
Column names read as the charge type: `charge_type`, `billing_type`, `charge_model`, `recurrence`,
`revenue_type`; map any other header with `columns`. Known gap: when a first invoice carrying the
fee runs past the first anniversary, the part of the fee spread into year 2 isn't taken off.

**Usage and overage billing.** A commitment is billed in advance; usage above it is billed as
consumed, usually monthly in arrears (Datadog and Snowflake 10-Ks [filing]). Those invoices are not
the commitment billed twice, so they are kept out of booked vs billed. An invoice row is usage when:

- its `charge_type` says usage, metered, overage, consumption, pay-as-you-go, on-demand, drawdown or
  arrears, with no commitment word (commit, committed, commitment, prepaid, minimum, credits,
  capacity), which keep it recurring; or
- with no charge type that decides, it is dated after the end of the period it bills, and another
  invoice billed in advance already covers at least half that period for a different amount. A late
  invoice for a period nobody else billed is a catch-up and stays recurring. A late second bill for a
  period on a seat-only deal looks the same, so the exception says how many rows were inferred from
  dates only and the overbilling they would be if they are not usage. `infer_usage_from_dates: false`
  turns this reading off (then only `charge_type` marks usage). [pack default]

Each deal with usage rows gets one exception, "usage billed in arrears", labelled "not assessed: usage
billed in arrears (needs usage export)", with the usage total. It is never added to leakage, timing or
overbilling totals. Checking it needs the metered usage and the contract's overage rate (wiki failure
mode "usage delivered but not billed"); steady overage is an expansion signal. Usage rows never switch
on the one-time fee comparison. Deal lines priced as usage stay in the contract value: what was booked
is the commitment. The summary's `reconciliation.usage_billing` counts deals, invoices and how many were
read from their dates.

**No term on file.** A deal with a blank term is checked year by year for as long as it is invoiced, so the
invoices of month 13 on are read as a second year, not as overbilling. A stated term is kept as stated.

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
| Usage or overage billed as consumed (see Usage and overage billing) | "usage billed in arrears", not assessed: needs the usage export; not in any total |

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

  Source: Umbrex [practitioner]. A public example: GitLab targets a first response within 6
  business hours and escalates at 24 hours (the escalation point, not a target), and it averaged
  8 hours 16 minutes over 12,278 cases in one quarter, missing its target [company]. It measures
  speed with accuracy: 95% of opportunities approved by finance without rejection [company].
- **Metrics:** approval cycle time, discount rate, share of non-standard deals, contract error rate,
  deal margin (Salesforce, Zuora [vendor]).
- **Give-gets:** longer term, annual prepayment, case study or reference, volume commitment;
  reason codes: multi-year, volume, competitive, reference, strategic (Ibbaka; Winning by Design
  [practitioner]).
- **No-negotiation option:** Atlassian publishes all prices and avoids one-off discounts, with set
  discounts for academic, nonprofit and similar groups [company].
- **Contract shapes:** Snowflake and Datadog bill committed amounts annually in advance and usage
  above the commitment in arrears (10-K filings [company]). The reconciliation covers the committed
  part and lists usage billing apart; checking usage needs the usage export.
- **Usage deals (wiki deal desk page):** commitments sized against expected use, overage priced by
  rule against the committed price (one operator priced it 40-50% above), and rollover or expiry of
  unused commitment written on the order form [operator; Poyar, practitioner; Snowflake, filing].

## Policy keys (all optional)

`tiers`, `tiers_by_segment` ({}), `standard_uplift_pct` (none), `infer_usage_from_dates` (true), `approver_rank`, `review_terms`, `standard_payment_terms`, `term_min`, `term_max`,
`multi_year_discount_flag`, `price_tolerance_pct`, `net_math_tolerance_pct`,
`reason_required_from`, `line_share_floor_pct`, `fiscal_year_start_month`, `late_quarter_days`,
`rep_outlier_ratio`, `rep_min_deals`, `round_number_flag`, `r2_flag`, `missing_reason_flag`,
`late_quarter_gap_points`, `min_won_deals`, `billing_gap_days`, `late_start_timing_days`,
`recon_tolerance_pct`, `timing_window_days`, `anniversary_snap_days`, `bunching_window_points` (2),
`bunching_min_under` (5), `bunching_ratio` (3), `repeat_exception_share` (0.2),
`repeat_exception_min_deals` (10), `one_time_units` (see One-time fees), `small_sample_n` (30), `double_billing_overlap` (0.5), `credit_match_days` (60),
`date_order` ("auto"), `fx_rates` ({}; see Currencies). For the optional deal-process inputs (see Deal
process): `late_stages`, `security_review_late_days` (30; `false` switches the window off), `early_stages`, `quote_order_tolerance_pct`
(0.5), `business_hours` ([9, 17]), `approval_sla_hours`, `redline_floor` (off), `size_bands`
([25000, 100000]).

## Deal process (optional inputs)

Five optional inputs, in `scripts/deal_process.py`. Each runs only when given, and none of the keys below enter
the policy printed in `deal_desk_summary.json` unless your policy sets them. Header-only templates:
`templates/deal_events.csv`, `templates/quotes.csv`, `templates/signed_orders.csv`,
`templates/approval_requests.csv`. The wiki metrics after them are in `scripts/deal_metrics.py`.

### Procurement and security review (`--deal-events`)

One row per event: `deal_id`, `event`, `date`, optional `stage` (the deal's stage when it happened),
`segment` (else the deals file's), `review_type` (trust centre, SIG, CAIQ, the customer's own), and
`deal_type` and `paper` when the deals file lacks them. Event names are read loosely: security review requested,
the seller's completed answers (answered, submitted, returned, or questionnaire completed), the buyer's approval
(approved, passed, cleared, accepted, signed off) and a completion that doesn't say whose step it was (completed,
done, closed, finished), with words like security, questionnaire, vendor risk; contract or
legal sent; a redline round (redline or markup); a returned contract; signed (whole words: signed,
signature, executed). A returned contract counts as a redline round only when the file has no redline
events at all, so a team that logs both is not counted twice; `redline_source` says which was used.
Unrecognised names, undated rows and deals missing from the deals file are counted, not used.

- **Contract cycle time:** signature minus the first contract sent, in calendar days; median and
  80th percentile, overall and by segment, deal-size band (`size_bands` on annual list value) and paper (`paper`,
  `contract_paper`, `paper_type` on the deals or events file). Automatic renewals and self-serve or
  click-through deals are left out and listed by reason (`left_out`), read from a deal type column (`deal_type`,
  `opportunity_type`; words like auto-renew, evergreen, self-serve, click-through, online) or the `self_serve` and
  `auto_renewed` flags, as the wiki defines. A negotiated renewal stays in: it has its own contract round. A missing deal type or paper column is named in
  `columns_missing` and in the report. Redline counts still cover every contract. A signature before the first send is "not assessed". The
  definition and the percentile follow the wiki's contract cycle time page, whose formula is its own
  reasoning [pack default]. For scale only: Common Paper's 2024 benchmark of standard templates gives
  a median of about 3 days for small businesses and 4 for enterprises [vendor]; negotiated contracts
  take longer.
- **Security review cycle time:** calendar days from the first request to the buyer's approval, the wiki's
  definition; median and 80th percentile by segment and by `review_type`; open reviews counted apart. Which event ends
  a review is decided once per file (`clock_end`), as `redline_source` is: when the file logs buyer approvals, a
  review ends at its approval, a completed event before it is read as the seller's answers, and a review with
  answers but no approval is open. Seller time (request to the seller's completed answers, `seller_days`) and buyer
  time (answers to approval, `buyer_days`) are reported apart. A file with one completion event per review keeps
  that event as the end and says the split is not assessed. A file whose only completion is the seller's answers
  gives seller time only: cycle time to approval is not assessed (`clock_end` says so) and the reviews count as open.
- **Found late, the wiki's rule** (`late_rate_wiki`, reported first): reviews first asked for at a late stage ÷ all
  reviews, open ones included; reviews with no stage recorded are counted in `late_stage_unknown`.
- **Found late, the pack's rule** (`late`, `late_rate`, labelled "pack rule"): a review first asked for at a late stage or `security_review_late_days` (30) days
  or less before close (the deals file's close date, else the signature; a lost deal's date is not a
  close, so lost deals are judged by stage only). Late stages: `late_stages`
  if set, else stage names with commit, contract, legal, closing, signature, procurement or closed
  in them, after the wiki's late-find rate ("after the deal entered commit or the contract stage").
  The 30 days are a pack default from GitLab's own buying process: a supplier often takes one to two
  weeks to complete the questionnaire, then each security, compliance or privacy review takes 4-14
  days [company]. A stage the words don't match is not called late; only the window applies to it.
  The late-find rate carries n and a 95% interval.
- **Redlines:** rounds per contract, the share of contracts with any round, and both by segment.
  `redline_floor` (off by default): deals with redlines below this annual net value are listed.
  Published floors: PostHog considers redlines above $20,000 a year and the customer's paper above
  about $200,000; GitLab makes no changes to standard terms below $25,000 [company].

### Early discounting (`--quotes`)

Quote history: `deal_id`, `stage`, `created`, `discount_pct` (percent or fraction, read as the deals
file does), optional `quote_id`, `quote_total`, `currency`, `primary`. Per deal, the first quote
with a discount above 0.05% sets the stage of the first discount. It is an early discount when that
stage comes before negotiation, the cut Ebsta and Pavilion's 2024 benchmark uses (discount discussed
before the negotiation stage went with 39% lower win rates; correlational) [vendor]. Stages:
`early_stages` if set (every other stage is then "negotiation or later"); else words like discovery,
qualification, demo, evaluation, proof of concept or proposal read as early, and negotiation, commit,
contract, legal, closing or closed as negotiation or later. Any other name is "not ranked" and listed,
never guessed. The report gives discount by stage (average, median, maximum) and the win rate and
average final discount for closed deals with and without an early discount, with intervals and the
confounding caveat: hard deals can draw both an early discount and a loss.

### Quotes outside the CRM and quote vs order (`--quotes` with `quote_id`, `--orders`)

- **Won deals with no CRM quote:** won deals with no quote row carrying a `quote_id`, with n and an
  interval. **Quotes with no opportunity:** quote rows with a blank `deal_id`. Both are the signals
  on the wiki's quotes-outside-the-CRM page [operator].
- **Quote vs signed order:** the primary quote (marked `primary`, else the latest by `created`, else
  the last row) against the signed order total. `--orders` is the file `revops-contract-extract`'s
  `order_row.ts` writes from the order form (`deal_id, order_total, currency, page, source_field,
  confidence, flags, document`); any CSV with `deal_id` and `order_total` works. A difference above
  `quote_order_tolerance_pct` (0.5% of the quote total, the same tolerance as the price book check)
  [pack default], compared in cents so exactly 0.5% is a match, is a possible mismatch, with the
  document, page and `source_field`. Different currencies, a blank
  order total (doc-extract's `not_found` or `not_assessed`) or a deal with no CRM quote are "not
  assessed" with the reason. Compare like with like: a one-year net on the order form against a
  multi-year quote total is not a mismatch. When the order row's `flags` say the value is a price per year
  ("per_unit: per year, not a total") and the deal runs more than 12 months, or has no term, a difference is
  "not comparable" and listed under `orders_not_assessed`; a 12-month deal is still compared. Without that
  flag read `source_field`: `net_price` means the paper labels no total contract value. It can be one year, or a ramp
  table's total without the one-time fees the quote counts. So when it is below the quote and the deal runs more than
  12 months (or has no term), it is "not comparable" too, with the gap named; above the quote it is a mismatch.

### Deal desk turnaround (`--approval-requests`)

`request_id`, `deal_id`, `level` (the approver or level), `requested_at` (when the request was
complete), `decided_at`, optional `decision`, `request_type`, and time waiting on the rep: `waiting_on_rep_at` and
`rep_replied_at` (one pause), or `waiting_on_rep_hours`. Turnaround (`definition` in the summary) is business hours
between the request and the decision, Monday to Friday, `business_hours` ([9, 17]) [pack default; public holidays
are not known], less the business hours waiting on the rep: the wiki stops the clock for it. A decided request still
waiting on the rep with no end time is "not assessed"; an open one, or one whose status says it is with the rep
(waiting on rep, sent back, info requested), is pending, not a miss. By `request_type` (`by_request_type`) as well
as by level; a missing request type or pause column is named in the output.
Two stamps with offsets are read in the requester's offset; one with an offset and one without is
"not assessed: mixed time zones"; a decision before the request is "not assessed". Per level: n,
median, 90th percentile and the share within the service level; the last two weeks of the quarter
are reported apart. **SLA compliance** (`sla_compliance`, and `within_rate` per level): requests decided within
their level's service level ÷ requests whose service level fell due by the end of the as-of day. An open request
past its due time (`due_at`, the request time plus the service level in business hours, moved by any pause) is a
miss, listed in `open_past_due`; an open request not yet due is pending. `over_sla` lists decided requests only. The
as-of date is `--as-of`, else the latest close or invoice date in the files (`as_of_source` says which, and the report
says when it was inferred); a request asked for after it is "open, asked for after the as-of date" and not judged. Service level, `approval_sla_hours`: by approver title or rank, default 8
business hours for rank 1 and 16 for ranks 2 and 3 (one and two business days, the pack's existing
service levels). GitLab's deal desk targets resolution within 8 hours for a basic quote request up to
48 for complex ones and a first response within 6 business hours; Sourcegraph's deal desk service
level is one business day [company]. `revops-cpq` times a single quote's approvals against a flat 8
hours unless its policy maps roles; give it `{"default": 8, "VP Sales": 16, "CFO": 16}` to judge as this
skill does. Speed alone rewards rubber-stamping: read it with finance's
first-pass acceptance (GitLab targets 95%).

### Average discount by band (`--discount-bands`)

Won deals, value-weighted (1 - sum of net / sum of list on each deal's first-year value, one-time fees
included, the same base as the report's weighted discount; the same function as the Discounting section's
segment, rep and week cuts; the wiki asks for the total contract value, which differs only for ramp deals,
`weighted_basis`) with the median
deal discount beside it, by deal size (`size_bands` edges on annual list value, [25000, 100000]
[pack default; PostHog's published discount ladder starts at $25k a year]), segment, the approval
level the discount needs under the policy, and week of quarter. 100% discounts (trials, credits)
are left out and counted. With more than one currency, each band is per currency. Written to
`discount_by_band.csv`. The wiki's average discount by band page sets the cuts; no independent
benchmark exists for the level.

Wiki pages: [procurement and security review](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/procurement-security-review.md),
[contract cycle time](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/contract-cycle-time.md),
[security review cycle time](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/security-review-cycle-time.md),
[security review found late](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/security-review-found-late.md),
[redlines on every deal](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/redlines-on-every-deal.md),
[early discounting](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/early-discounting.md),
[quotes outside the CRM](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quotes-outside-the-crm.md),
[quote-order mismatch](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quote-order-mismatch.md),
[deal desk turnaround time](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/deal-desk-turnaround-time.md),
[quote turnaround time](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/quote-turnaround-time.md),
[average discount by band](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/average-discount-by-band.md).

## Wiki metrics for quotes and bookings

In `scripts/deal_metrics.py`, each as its wiki page defines it. All four use the period `metrics_from` to
`metrics_to` (both days included) and never anything after the as-of date. Shares are rounded to 4
decimals and carry `k`, `n` and a 95% Wilson interval. A missing input gives `not_assessed` with the reason.

### Quote turnaround ([wiki](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/quote-turnaround-time.md))

```
turnaround     = business hours from created_at to the later of ready_at and approved_at
approval wait  = business hours from approval_requested_at to approved_at
building       = turnaround - approval wait
```

- For quotes with a `sent_at` in the period. The sent time is only the filter: waiting between "ready" and
  "sent" is not in it. Business hours as in deal desk turnaround ([9, 17], Monday to Friday).
- Median and 90th percentile (the same nearest-rank rule as deal desk turnaround, rounded to 0.1 h) overall, by `request_type` and by quarter of
  sending. Building covers every quote whose parts are known (no approval: all of it is building); approval
  wait covers only the quotes that went to approval.
- Left out: drafts never sent (`drafts_never_sent`), test and template quotes, and revisions after sending:
  `revision` says yes or, when that is blank, the quote was created after another quote of the same deal had been sent.
  `revisions_per_deal` = those revisions / deals with a sent quote.
- Not assessed, with the reason: a created or ready time with no time of day (a bare date can't give hours; times are
  read as ISO, `2026-03-02 14:30`, or local, `3/2/2026 2:30 PM`, in the file's day/month order), an approval asked for with no approval time, mixed time zones, times out of order.

### Booking accuracy ([wiki](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/booking-accuracy.md))

Won deals approved on first submission / won deals submitted in the period, from `--booking-checks` (one row per
submission). The first row by `submitted_at` decides; later ones don't repair it. The result is read as a decision.
Waiting comes first ("not yet approved", "awaiting approval", "approval still outstanding"), then a refusal. It counts as
a yes only when a clause says so and nothing in that clause negates it, before or after: not, n't, never, nobody, without,
withheld, refused, lapsed and the like ("hasn't been approved", "approval not given", "approved by no one", "approved?
No"). "No comments" or "without changes" negates nothing. A yes that is asked for, expected, provisional or not needed
("approval expected Friday", "approval not required") and any other wording is listed, not counted. What follows a leading
"Approved" or "Accepted" is a remark ("Approved (replaces expired quote)"), unless it takes the yes back ("Approved, then
revoked", "declined by legal"). Rejected or returned is a
failure; so is an approval with a correction ("approved with corrections", or anything in `corrected_fields`):
the wiki counts quiet corrections. By month and quarter of the first submission. `reasons` keeps the log's own
words ("no reason given", "quiet correction" when blank). Left out: `self_serve` rows, deals that aren't won,
and first checks not decided yet (listed, because they have no result to count).

### Non-standard deal share ([wiki](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/non-standard-deal-share.md))

Won deals with at least one non-standard element / won deals, by count and by value, per quarter of close. Value is
the deal's net contract value (one year of recurring value plus one-time fees), one share per currency. Types,
a deal can have several:

| Type | When |
|---|---|
| discount_above_band | the deal's approval discount (headline, large line or effective with free months) needs an approver under the policy's tiers |
| payment_terms | not in `standard_payment_terms` |
| billing_frequency | `billing_frequency` not in `standard_billing_frequencies` (not assessed without both) |
| term_length_or_ramp | a stated term outside `term_min`-`term_max`, or a ramp term |
| renewal_or_uplift | a non-standard term about renewal, uplift, escalator or a price cap or hold, or an uplift below the standard |
| redlines | a redline or customer-paper term, or `redlined` saying yes, a number of rounds, or "redlined". "N/A", "-" and "unknown" count as blank; any other value is not counted and is listed (`redlined_not_read`) |
| custom_product | a product not in the price book, or a custom product or delivery term |
| roadmap_dependency | a roadmap term |
| other_term | any other non-standard term (the definition's "custom terms") |

**Approval completeness** = non-standard deals with every required approval dated on or before the close date /
non-standard deals closed on a known date. Required: an approval at the level the policy asks for (any approver when the
policy names none, as for payment terms alone), from the deal's `approver_role` and `approved_at` or the approval
log, and every level logged for the deal in `--approval-requests` approved, going by the last request per level. The
`decision` is read as above; a dated request with no decision word counts as approved, an unrecognised word does not and
is named in `approval_gap`.
Renewals with `auto_renewed` yes and `terms_changed` not yes leave both sides; without the column the report
says they can't be told apart. Same-day approval counts as before signature, because dates carry no time.

### Quote data integrity ([wiki](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/quote-data-integrity.md))

| Check | Share |
|---|---|
| Orphan quotes | quotes with a blank deal ID / quotes created in the period |
| Missing quotes | open deals at the quote stage or later, and apart won deals closed in the period, with no primary quote / those deals; `self_serve` deals left out |
| Incomplete quotes | quotes with any line lacking a product, a quantity or a price (blank or zero, unless `approved_free`) / quotes sent in the period |
| Mismatches | (a deal listed on several rows: its amounts are added, unless every row repeats the same amount and the sum doesn't match) deals whose amount, products, term, currency or start date differ from the primary quote / deals with a primary quote: open now, and apart won in the period |

Test and template quotes are left out everywhere. The primary quote is the one marked `primary` (the latest by
`created` if several); with no such column any quote counts and the latest is compared, and the report
says so. A field is compared only when both sides have it; a deal with nothing to compare is left out and
counted. Amounts within `quote_order_tolerance_pct` (0.5%) match, and are not compared across currencies.
The deal's amount is its `amount` column, not the sum of its lines. A sent quote with no rows in the lines file
stays in the base and is counted apart, so that share is a floor. Lost deals are not checked.

## Shared definitions (identical in revops-deal-desk and revops-cpq)

The two skills apply these four rules the same way, so a quote that passes CPQ is not flagged by
the deal desk audit for the same reason, and the other way round.

1. **A discount exactly at a tier limit stays in that tier.** A limit reads "up to": a 20% limit
   allows 20.00%, and the next approver is needed only above it. Published matrices are written this
   way: reps "up to 20%" (Larkin, HBS working paper, 2013 [research]); "above 25%" to the sales
   manager (Salesforce Trailhead [vendor]). Deal desk: `max_discount` in `tiers` is inclusive. CPQ:
   `max_percent` and each `approvers[].up_to` in a `discount_limit` rule are inclusive.
2. **Uplift never absorbs discount.** A discount is measured against list for the same period. Deal
   desk: the deal discount is year-1 net against list, and uplifts are left out of both sides. CPQ:
   each year's net is measured against that year's list after the yearly uplift rule, so a year-1
   price carried into year 2 shows as a discount. Waiving or cutting the standard uplift is a
   concession that needs approval (deal desk: `standard_uplift_pct`; CPQ: it shows as a discount
   against the uplifted list). Source: the wiki's discount approval matrix lists "renewal uplift
   waived or capped" as needing approval; "treat removing an uplift as a discount" is the wiki's own
   reasoning, not a sourced fact.
3. **Every non-standard term and every custom (non-catalogue) line needs a recorded approval,
   whatever the discount.** It passes only with an approval recorded on the deal or quote before it
   is sent; a custom line also needs a product or engineering feasibility check. GitLab approves every
   non-standard element on the quote and re-approves a changed quote [company]; Evolv's 10-K fix
   sends all financially significant terms to finance before signature [filing]. Deal desk: at least
   the first approval tier ("nonstandard_unapproved", "custom_line"); review terms go one tier
   higher. CPQ: each special term and each custom line is a pending approval until approved.
4. **Commitments are recurring; usage, overage and one-time charges are not.** A commitment
   (committed usage, prepaid credits, a minimum) is billed in advance and is recurring. Usage and
   overage above it are billed as consumed, usually monthly in arrears (Datadog and Snowflake 10-Ks
   [filing]): never "recurring overbilling". One-time fees are billed once and compared with one-time
   billing, not with each contract year. Deal desk: usage invoices are listed "not assessed: usage
   billed in arrears (needs usage export)". CPQ: usage lines are priced at the committed quantity and
   need the overage rate and what happens to unused commitment.

Approver ranks, shared: 0 none; 1 manager, sales manager, director; 2 VP, vice president, head of
sales, CRO, chief revenue officer, chief sales officer; 3 CFO, chief financial officer, CEO, chief
executive officer.

## Output safety

`deal_checks.csv`, `reconciliation_exceptions.csv`, `realization.csv` and the optional deal-process
CSVs are for review. A text
cell starting with =, +, -, @, a tab or a carriage return gets a leading `'`, so a spreadsheet
shows it instead of running it as a formula. Numbers, and text that is just a number ("-12.5"),
are left alone.
