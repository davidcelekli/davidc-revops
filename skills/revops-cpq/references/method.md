# Method: engine, money, rules, inputs and changes

Source labels: [research], [practitioner], [company], [vendor], [pack default], [convention]
(see `sources.md`).

## The engine, per line of each year, in this order

Year *i* (from 0) covers 12 months, except a last year the term cuts short: an 18-month term has
a year of 12 and a year of 6. The quote must have exactly ⌈term ÷ 12⌉ years.

1. **Product.** An unknown SKU is a problem and the line is left out, unless the line has its own
   `description` and `unit_price`, which makes it a custom line. An inactive product is priced
   and warned about. A SKU with one row per currency uses the quote's currency; with none, the
   line is a problem. A single list price in another currency is used as is and warned about. A
   recurring catalogue line in a part year needs `proration` on the quote (step 3a) or an agreed
   `unit_price`; without either, a full year's list price on it is a problem.
2. **Base price.** The line's agreed `unit_price`, or the list price, or a volume tier:
   - `volume` mode prices the whole quantity at the tier it reaches (a price, a discount or
     both); a quantity exactly at a tier's `from` takes that tier;
   - `graduated` mode prices each band at its own price, each band its own line
     (`API calls (1-1,000,000)`, `API calls (1,000,001+)`). A band's `from` is its first unit,
     so band *i* covers the units after `from`ᵢ − 1 up to `from`ᵢ₊₁ − 1. The bands always add up
     to the line's quantity, fractions included. A first band from 0 reads as from 1. A first
     band from above 1 also prices the units below it, at its own price, with a warning.
     [pack default]

   An agreed price switches tiers off. These are the "range" and "slab" discount schedules of
   common CPQ tools [vendor].
3. **Yearly uplift.** Year *n* (counting from 0) multiplies the price by (1 + p)ⁿ, to millionths
   at each step. The result is rounded half away from zero to two more decimals than the
   currency's minor unit, or than the starting price when that has more: 315 at 7% becomes
   337.05, then 360.6435, and 0.0015 becomes 0.001605. [pack default] The document shows the
   price as stored, and the line total uses it. An agreed price is kept as agreed.
3a. **Part years.** With `proration`, the year's price is cut to the part the line covers, then
   rounded as in step 3. `monthly` counts whole contract months over 12; `daily` counts days over
   the days in that contract year (366 when it holds 29 February). A line's `starts_on` starts it
   inside its year: by month it must be the first day of a contract month. Seats added that way
   take the volume tier of all the seats bought by then, while graduated bands start again, with a
   warning. List price, cost and the discount limit are measured for the same part, so proration
   alone is never a discount. An agreed price is for the part already. On a one-time or usage line,
   `starts_on` only sets when it is billed. [pack default]
4. **Automatic discounts, added up:** spend discount (see Rule kinds), tier discount, term discount, every bundle whose SKUs are
   all bought on the year (quantity above 0), and the line's package. The term discount is the
   rule with the longest `min_months` the term reaches; priority, then name, break a tie. A
   `discount_percent` agreed on the line replaces them all, and so does a `total` agreed on the
   line (the discount is then derived from it: "Pricing calculator" below). The total is capped
   at 100%.
5. **Discount limit.** The strictest `discount_limit` covering the line decides. It measures the
   line's net (every band, after its discount) against the same quantity at catalogue list
   price, prorated to the months the year covers for a recurring line. [pack default] So an
   agreed price, a tier price, a stack of rules and a percentage are all measured the same way.
   In a later year the list is the uplifted list (the `year_uplift` rule applied, rounded the
   way the line's own price is), whether or not the line's price was uplifted: uplift never
   absorbs a discount, and a year-1 price carried into year 2 shows as a discount (see Shared
   definitions). A line with no catalogue list price (a custom line) is measured by its
   percentage, and also waits for its own approval (step 5a). A discount exactly at the limit
   needs no approval. One above it needs approval:
   - `discount_percent` is the line's own percentage when that is exactly what is off list
     (`basis: discount`);
   - otherwise it is the measured percentage, to millionths of a percent
     (`basis: net_vs_list`).

   `shown_percent` is the same figure to two decimals, for people to read. An approval in the
   quote's `approved` list holds for exactly that year, SKU and `discount_percent` (`25` and
   `25.0` are the same), so approving 25.004167 does not cover a lower total that also shows
   as 25.00%. Copy `year`, `sku` and `discount_percent` from `approvals_pending` into
   `approved`, never the rounded `shown_percent`. Binding and expiry: see "Approvals bound to
   the quote" below. When the limit has `approvers`, the entry also names `approver`: the band
   the measured discount falls in (an `up_to` is inclusive), and an approval by a lower-ranked
   title releases nothing (see "Approver tiers"). The uplifted list applies to usage and one-time
   lines too, wherever the year's band prices are uplifted.
5a. **Special terms and custom lines.** Every special term is non-standard: it waits for
   approval as `{"year": "all", "sku": "special_term:<id>", "discount_percent": "0"}`, where the
   id is the first 12 hex characters of the SHA-256 of its heading and text, so a changed term
   waits again (`basis: special_term`, approver "deal desk and finance (legal for a legal
   clause)"). A custom line (a SKU the catalogue does not hold, priced from its `description`
   and `unit_price`) waits for approval as `{"year": <year>, "sku": <its sku>,
   "discount_percent": "0"}` whenever the rules hold any `discount_limit` (`basis:
   custom_line`, approver "deal desk, after a product or engineering feasibility check"). With
   no discount limit at all the rules set no approval policy, and `catalogue_check.ts` already
   reports that (`no_discount_limit`). Sources: GitLab approves every non-standard element on
   the quote [company]; reps can't add a product or change a list price on a quote [operator,
   wiki].
5b. **Margin floor.** Where a `margin_floor` covers the line, (net − cost) ÷ net below `min_percent`
   waits for approval as `{"year": <year>, "sku": "margin:<sku>", "discount_percent": <points short>}`
   (`basis: margin`). Exactly at the floor passes. The strictest floor decides. The shortfall is
   part of the approval, so a lower price or a higher cost waits again; approving the discount does
   not approve the margin. A product with no cost in the quote's currency is warned about. An
   upgrade credit and a bundle's free items are not in the figure. [pack default]
5c. **Payment terms.** Where a `payment_terms` rule applies, billing terms outside it wait for approval as
   `{"year": "all", "sku": "payment_terms:<frequency>-<timing>-net<days>", "discount_percent": "0"}`
   (`basis: payment_terms`), by the rule's `approver`, else "finance" (anyone recorded in `by`).
6. **Upgrade credit.** A line with `upgrade_from {sku, quantity?, remaining_months}` adds a
   one-time credit, truncated to millionths:

   ```
   credit = list price × quantity × remaining months ÷ 12 × credit_percent
   ```

   An `upgrade` rule from → to must exist and sets `credit_percent`; with no rule, no credit is
   given and the quote has a problem. The credit is capped at the net of the line it comes
   with, with a warning. [pack default]

After the lines, each bundle adds its `includes` free (100% off). A one-time included product
(onboarding) comes with the first year only. A quote whose total is below zero has a problem.

No quote line may have a negative quantity or price, and no catalogue product a negative list
price. The only credits are the ones the engine makes.

A rule applies to the SKUs and families it names, or to every product when it names neither.
Where only one tier or uplift rule applies, the higher `priority` wins, then the name. Rules
that are inactive, or out of date on the quote's `start_on`, are skipped and listed with the
reason. A dated rule on a quote with no `start_on` is skipped too.

## Money [convention]

- **Exact decimals.** Every quantity, price and percentage is a decimal string, held as a
  bigint in millionths: up to 12 digits before the point and 6 after. An agreed total (a line's
  `total`, and `calc.ts --total` or `--discount-amount`) may have 24, as far as quantity × price
  can reach. Commas are read only as thousands grouping (`12,000`); `1,2,0,0,0` is refused. No
  float touches an amount.
- **Prices past the limit.** A yearly uplift that takes a price past 12 digits, or an upgrade
  credit that large, is a problem on the quote, never a price of zero.
- **Rounding per line.** A line's total is quantity × unit price × (1 − discount), rounded once,
  half away from zero, to the currency's minor unit. Every row of the document therefore checks
  out to the cent. Its list amount (quantity × unit price) is rounded the same way, and the
  discount shown is the difference between the two. [pack default]
- **Minor units** follow ISO 4217 [convention] with one payment-processor practice
  [pack default]:
  - 0 digits: JPY, KRW, VND, CLP, ISK, UGX, XAF, XOF, PYG, RWF, GNF, KMF, VUV, XPF, BIF, DJF;
    and HUF and TWD, which ISO 4217 gives 2 digits but which are commonly charged in whole units;
  - 3 digits: KWD, BHD, OMR, JOD, IQD, LYD, TND;
  - 2 digits: everything else.
- **Totals** are sums of rounded lines, so every table adds up.
- **Output.** Amounts come both formatted (`$43,200.00`, `1.235 KWD`) and in minor units as
  decimal-integer strings (`*_minor`, for example `"4320000"`). Strings, so values above 2⁵³
  stay exact.
- **TCV** is the sum of every line in every year, one-time items and credits included.
- **ACV** is the recurring net per year of the term: recurring net × 12 ÷ term months.
- **Effective discount vs list** = 1 − recurring net ÷ (the same recurring lines at catalogue
  list price, for the months each year covers). It counts tier prices, agreed prices and
  percentage discounts; an uplift lowers it. [pack default]

## Rule kinds and settings (`config`, JSON)

| Kind | Settings | Defaults |
|---|---|---|
| `volume_tier` | `mode` (`volume` or `graduated`), `tiers` [{`from`, `unit_price` and/or `discount_percent`}] 1-20 | mode `volume` |
| `term_discount` | `min_months` (1-120), `discount_percent` | |
| `bundle` | `skus` (2-20, all on the year), `discount_percent`, `includes` [{`sku`, `quantity`}] | discount 0, includes none, quantity 1 |
| `package` | `items` [{`sku`, `quantity`}] 1-30, `discount_percent` | quantity 1 |
| `upgrade` | `from_sku`, `to_sku`, `credit_percent` | credit 100 |
| `discount_limit` | `max_percent`; optional `approvers` [{`up_to`, `approver`}], ascending, each `up_to` inclusive and above the one before, the last at 100 | no approvers: anyone recorded in `by` approves |
| `minimum` | `min_quantity` (a smaller quantity is warned about) | |
| `year_uplift` | `percent` (-100 to 100) | |
| `requires` | `all_of` [skus] and/or `any_of` [skus]; `level`, `reason` | level `block` |
| `excludes` | `skus`; `level`, `reason` | level `block` |
| `quantity_rule` | any of `min`, `max`, `multiple_of`, `match_sku` (the same quantity as that SKU); `level`, `reason` | level `block` |
| `spend_discount` | `tiers` [{`from`, `discount_percent`}] 1-20; `currency`, `applies_when` | |
| `margin_floor` | `min_percent`; `approver` | no approver: anyone recorded in `by` approves |
| `payment_terms` | any of `max_net_days`, `frequencies`, `timing`; `approver` | approver "finance" |

**Product rules.** `requires`, `excludes` and `quantity_rule` must name the SKUs or families they are
about, and are checked on each contract year. `level: "block"` makes a broken rule a problem; `"warn"`
only a warning; `reason` is shown beside it. A SKU counts as present when its quantity on the year is
above 0, when it is in the quote's `owned_skus`, or when a bundle on the year includes it free.
Quantities are summed over all of a SKU's lines in the year. `excludes` works from either side.

**Spend discount.** The year's covered recurring and usage lines, at catalogue list price for a full
year and before any discount, reach the highest tier whose `from` they meet. It is added to each
covered line's automatic discounts. One-time items neither count nor get it. [pack default]

**Currency on a rule.** `volume_tier` and `spend_discount` take `currency`; the rule then applies only to
quotes in it. For a SKU with a price per currency it is needed: without it, tier prices block the line
and a spend discount is not given.

**Conditions.** `discount_limit`, `term_discount` and `spend_discount` take
`applies_when: {"billing_frequency": [...], "customer": {"segment": ["enterprise"]}}`. Every condition
must hold; customer values are compared without case. When the quote does not say, a limit applies and
a discount is not given, so a missing fact never loosens a price. [pack default]

Unknown keys in `config` make the rule unreadable: it is listed with its problem and never
applied, so a typo is never silently ignored. In CSV, `skus` and `families` hold several values
separated by commas (quote the cell), semicolons or pipes.

## The quote file

```json
{
  "name": "Order form: Example Co",
  "template": "order_form",
  "currency": "USD",
  "term_months": 36,
  "start_on": "2027-02-01",
  "years": [{ "key": "year_1", "label": "Year 1", "period": "optional text", "lines": [
    { "sku": "SEAT", "quantity": "120", "unit_price": "300", "discount_percent": "10",
      "description": "...", "one_time": false, "package": "Starter pack",
      "upgrade_from": { "sku": "PLAT-CORE", "quantity": "1", "remaining_months": 8 } },
    { "sku": "API-CALLS", "quantity": "2500000", "overage_unit_price": "0.0025",
      "unused_commitment": "expires at the end of each contract year" }
  ] }],
  "customer": { "name": "Example Co", "billing_address": "..." },
  "values": { "seller_name": "...", "order_number": "..." },
  "special_terms": [{ "heading": "Price hold", "text": "..." }],
  "renewal_uplift_percent": "5",
  "approved": [{ "year": "Year 1", "sku": "SEAT", "discount_percent": "25", "by": "Ana Ruiz", "role": "CFO",
    "at": "2026-12-01", "expires_on": "2027-01-31", "quote_hash": "<64 hex characters>" }],
  "signatories": [{ "role": "client", "name": "...", "email": "...", "title": "..." }]
}
```

**Billing terms.** `billing: {"frequency": "quarterly", "timing": "advance", "net_days": 30}`. Frequencies:
`monthly`, `quarterly`, `semiannual`, `annual`, `upfront`. `timing` is `advance` (the default) or
`arrears`; `net_days` is 0-365. They fill the document's payment terms and billing frequency, so leave
`values.payment_terms` and `values.billing_frequency` out; words that disagree are a problem. With a
`start_on`, the quote gets an invoice schedule: `invoice_schedule.csv`, `invoice_schedule` in
`priced_quote.json`, and a table on the document. The rules [pack default]:
- each contract year's recurring total is spread over its billing periods by months, and by days in
  the period a line starts inside; each amount is cut to the minor unit and the remainder goes on the
  year's last invoice, so the invoices add up to the TCV exactly;
- one-time items are billed on their start, whatever the timing; what falls on one day is one invoice;
- a credit larger than its invoice carries to the next, so none is below zero;
- a start on the 31st bills on the last day of shorter months;
- a usage line's commitment is on it; usage above the commitment, and taxes, are not.

**Part years and owned products.** `proration` (`monthly` or `daily`), a line's `starts_on`, and
`owned_skus` (up to 200 SKUs the customer already has, for the product rules).

**Renewal uplift.** `renewal_uplift_percent` (0-100, optional) is the cap on the price increase at
renewal. It prints as its own "Renewal uplift" clause and is part of the quote hash. It is a standard
field, not a special term, so it needs no special-term approval; the starter order form's renewal
clause points at it. A missing or lower uplift than your standard is a concession for the deal desk
to approve (revops-deal-desk `standard_uplift_pct`).

**Usage lines.** A line whose catalogue `billing` is `usage` is priced at the committed quantity
given. It must also state `overage_unit_price` (the price per unit used above the commitment,
billed as used) and `unused_commitment` (what happens to committed units not used, in words);
until it does, each missing field is listed in `missing_values` and the document is refused.
Both appear on the document as "Usage terms" and are part of the quote hash. Committed and
overage are separate fields because usage revenue is recognised as it is consumed and overage
nobody wrote down is never billed (wiki: CPQ and quoting, usage delivered but not billed). One
operator priced overage 40-50% above the committed price [operator]; the engine sets no premium.

Optional `opportunity_id` and `opportunity_stage` on the quote, and `requested_at` and
`decided_at` on an approval, are described under "Deal process" below.

`lines` in place of `years` makes one year per 12 months of the term (rounded up), each with
the same lines. Unknown keys anywhere are refused with the path to them. A line's `total` (its
agreed net for the year, for example `"12000"`) and its `discount_percent` are never both given.

`values` holds the template's own variables. Its names are lower case with no dot. It may not
use a name the engine or the roster fills: `currency`, `term`, `term_months`, `start_on`,
`end_on`, `tcv`, `acv`, `net_total`, `total`, `customer`, `name`. Customer details go in
`customer`, and a signer's name, email and title in `signatories`. The document therefore shows
the people `sign.ts` checks.

`price.ts` copies the template's sections into `quote.json` as `sections`. From then on the
quote keeps its own copy, which section changes edit.

**Template variables:**
- `{{seller_name}}` (any plain name) reads `values`.
- `{{customer.x}}` reads `customer`.
- `{{<role>.name}}`, `{{<role>.email}}` and `{{<role>.title}}` read the signatories.
- `currency`, `term`, `start_on` and `end_on` come from the quote.

**Neutralising.**
- Data becomes one line, with these backslash-escaped: `\ ` * _ { } [ ] < > | ~ #`, a `:`
  before another `:`, a leading `-`, `+` or `=`, and the point of a leading number (`12\.`).
  Data here means:
  - a filled value;
  - a year's label or period;
  - product names, SKUs and line descriptions;
  - special terms;
  - signer input.
- A value can therefore never open a variable, a signature field, a table cell, a block, a
  heading, a link or an HTML tag.
- Section text, the template's or the quote's own copy, keeps its Markdown (bold, headings), with
  every bracket and every `<` and `>` escaped. Fields come only from a `signatures` section. A
  line starting with `:` or `|` and the page break line are escaped too, so section text opens no
  block, table, page break or HTML tag. Variables in section text stay live; they fill with
  neutralised values. Brace runs that are not a variable (`{{Not A Var}}`, a lone `}}`) stay text.
- The text is read as CommonMark reads it: a backslash and the punctuation after it are one pair,
  kept as written, and every other bracket or angle bracket is escaped. So no run of backslashes
  (`\\<img>`, `\\[here\\](…)`) can leave one live. A variable after an odd run of backslashes
  gets one more, so its value's own escape still holds.

## Changes (`--changes`)

A list, or `{"changes": [...]}`. Applied in order to a copy of the quote. If one change does not
apply, they all fail, with its number and reason, and nothing is written.

| Action | Fields |
|---|---|
| `add_lines` | `year?`, `lines` |
| `add_package` | `year?`, `package` (a package rule's name), `quantity` |
| `update_line` | `year?`, `sku`, `set` (any line fields; a `total` clears `discount_percent`, and the other way round) |
| `remove_line` | `year?`, `sku` |
| `set_discount` | `year?`, `sku?`, `discount_percent` (null puts back the rules' discounts); clears an agreed `total` |
| `set_line_total` | `year?`, `sku`, `total` (the line's agreed net; null puts back the rules' discounts); clears `discount_percent` |
| `set_years` | `count`, `copy_lines` (default true); sets the term to 12 × count unless it already needs that many years |
| `set_term` | `term_months?`, `start_on?`, `currency?`, `proration?` (null removes) |
| `set_billing` | `billing` (null removes) |
| `set_values` | `values` (`customer.x` keys set customer values; null removes; a reserved or dotted name is refused) |
| `add_special_term` / `remove_special_term` | `heading?`, `text` / `index` (1-based) |
| `set_signatories` | `signatories` [{role, name, email, title?, label?}]; also sets the signature block's parties |
| `insert_section` | `at?` (1-based; default before the signatures), `section` |
| `replace_section` / `update_section` / `remove_section` | `index`, `section` / `set` (some fields, same kind) |
| `move_section` | `from`, `to` |

`year` is a key or a label (`year_2`, `Year 2`); left out, every year. Approvals are pruned on
every run: one whose discount no longer matches is dropped and asked for again.

## Pricing calculator

Two directions, both through the engine, never a second copy of its arithmetic:

- **Forward.** The engine has the unit price (agreed, list, tier, bands, uplift); give a
  quantity and a discount and it computes the total, rounded per line as above.
- **Backward.** Give the line's `total` (its agreed net for that year, in the quote currency).
  The engine takes the line's gross (unit price × quantity, per band) and derives the discount:
  the percentage with the fewest decimals (a whole percent, then 1, up to 6, the engine's
  millionths) whose net, rounded the engine's normal way, equals the total. Of the percentages
  with that many decimals that do, it keeps the one nearest the exact ratio
  (gross − total) ÷ gross: 47,250.00 to 40,000.00 is 15.34392%, and 10 × 0.05 to 0.30 is 40%.
  When no millionth of a percent does (graduated bands each rounded to the cent can skip a
  total), it uses the closest (the smaller discount on a tie) and warns with the difference in
  money. [pack default]
  - A total above the gross is a problem: "set unit_price instead". A total below zero is a
    problem. A total of 0 is 100% off. A total finer than the currency's minor unit is a
    problem.
  - The derived percentage replaces the rules' automatic discounts, goes through the discount
    limits like any discount, and is what an approval names. The line's note says "discount
    derived from the agreed total".

`priced_quote.json` gives each line `gross`, `discount` (the amount) and `total`, with their
`*_minor` amounts. `quote_report.md` shows unit price, quantity, gross, discount %, discount
amount and net per line.

`calc.ts` prices one line with no quote file: `--unit-price`, or `--sku` with `--catalogue` and
`--rules` (with `--year` and `--term-months` for tiers, uplift and term discounts, and
`--start-on` for dated rules: without it they are skipped and listed in `rules_skipped`). Give
`--quantity`, `--currency` (default USD) and exactly one of:

- `--discount` (a percentage);
- `--discount-amount` (taken as the total gross − amount);
- `--total`.

It prints the unit price, quantity, gross, discount %, discount amount and net, any warnings,
and, when `--rules` is given, whether a discount limit asks for approval. When a dated discount
limit was skipped because no `--start-on` was given, `approval` is
`{"needed": null, "not_assessed": "…"}`, not `needed: false`.

```bash
node scripts/calc.ts --unit-price 360 --quantity 150 --discount 12   # net $47,520.00
node scripts/calc.ts --unit-price 360 --quantity 150 --total 47520   # 12% off, $6,480.00
```

## Template changes (`template.ts edit --changes`)

A list, or `{"changes": [...]}`, applied in order to a copy of the template, all or nothing, as
quote changes are. After every change the template must still read. A change that leaves a new
problem (a signer with no signature block, a price table with no item or total column) fails
with its number. Sections, clauses and rows are numbered from 1, as `template.ts show` lists them.

| Action | Fields | Notes |
|---|---|---|
| `set_template` | `name?`, `note?` (null removes) | the slug stays; a new slug is `new --from` |
| `insert_section`, `replace_section`, `update_section`, `remove_section`, `move_section` | as quote changes | default `at`: before the signatures section |
| `add_clause` | `section?` (default the first terms section), `at?`, `heading?`, `text` | |
| `update_clause` | `section?`, `clause`, `set` {`heading?` (null removes), `text?`} | |
| `remove_clause` | `section?`, `clause` | refused for a section's last clause: remove the section |
| `move_clause` | `section?`, `from`, `to` | |
| `add_row` / `update_row` / `remove_row` | `section` (details or table), `at?` / `row`, `row` / `set` | details rows `{label, value}`; table rows a list of cells, or `set` as cells by column name |
| `set_pricing` | `section?` (default the first pricing), any of `title`, `period`, `columns`, `show_list_total`, `show_discount_total`, `note` (null removes a text) | columns from `sku`, `description`, `quantity`, `unit_price`, `discount`, `total`; `description` and `total` must stay; on a quote the period shows each year's label instead |
| `add_signer` | `slug`, `name`, `kind` (`signer`, `cc`), `step`, `label?`, `lines?` | a signer also gets a party in the first signatures section (one is made at the end if none); a cc gets none |
| `update_signer` | `slug`, `set` {`name?`, `kind?`, `step?`, `label?`, `lines?`} | role and party kept in step; signer to cc removes its party |
| `remove_signer` | `slug` | removes role and party; refused for the last signer |

```json
{ "changes": [
  { "action": "set_template", "name": "Reseller order form" },
  { "action": "add_clause", "heading": "Data protection", "text": "Each party follows the data protection law that applies to it." },
  { "action": "set_pricing", "columns": ["description", "quantity", "unit_price", "discount", "total"], "show_discount_total": true },
  { "action": "add_signer", "slug": "reseller", "name": "Reseller", "kind": "signer", "step": 2, "lines": ["name", "signature", "date"] }
] }
```

`template.ts new --from blank` gives the roles client (step 1) and provider (step 2) and the
sections header, title, customer details, pricing (`year_1`), terms with one "Fees" clause, and
signatures. `preview` fills the template with the example quote (or `--quote`), priced by the
engine. Its first line is "Preview: not for signature", and a variable with no value shows as
`[name]` and is listed in `unfilled`. It writes no `document.json`, `document.sha256` or
`audit.json`, so `sign.ts` refuses the folder.

Nothing here writes into the skill's `templates/`: `template.ts new`, `edit` and `preview --out`,
and `catalogue_edit.ts --out`, are refused there by the folder's identity and the file's (so
`..`, a symlink, a dangling symlink, a symlinked folder, a hard link to a starter or a
case-insensitive disk cannot get past), even with `--force`.

## Catalogue changes (`catalogue_edit.ts --changes`)

Applied in order to a copy, all or nothing. The result is written as `products.csv` and
`price_rules.csv`, with the header of `templates/*.csv`. Products are sorted by SKU, and rules by
priority (highest first), then name. The hygiene check then runs on the result
(`catalogue_report.md`, `catalogue_check.json`, and `new_findings` and `resolved` in the output).
Tiers, term discounts, bundles, packages, uplifts and limits are all rules.

| Action | Fields |
|---|---|
| `add_product` | `product` (catalogue columns, checked as the catalogue reader checks them) |
| `update_product` | `sku`, `currency?` (which row, for a price per currency), `set` (any column but `sku`; null clears) |
| `remove_product` | `sku`, `currency?`; refused while a rule names it (the rules are listed; set `active: false` instead) |
| `add_rule` | `rule` {`name`, `kind`, `skus?`, `families?`, `priority?`, `active?`, `starts_on?`, `ends_on?`, `config`}; config checked for the kind |
| `update_rule` | `name`, `set` (top-level fields; `config` replaces the whole config and is checked) |
| `remove_rule` | `name` |
| `set_discount_limit` | `max_percent`, `skus?`, `families?`, `name?` (default "Discount limit"); adds the limit, or updates the one with that name |

```json
{ "changes": [
  { "action": "add_product", "product": { "sku": "AUDIT-LOG", "name": "Audit log add-on", "family": "addons", "list_price": "2400", "unit": "year" } },
  { "action": "add_rule", "rule": { "name": "SSO volume", "kind": "volume_tier", "skus": ["SSO"], "priority": 10,
    "config": { "tiers": [{ "from": "1", "unit_price": "4800" }, { "from": "5", "unit_price": "4320" }] } } },
  { "action": "set_discount_limit", "name": "Add-on discount limit", "max_percent": "15", "families": ["addons"] },
  { "action": "update_product", "sku": "DATA-EXPORT", "set": { "active": false } }
] }
```

Cells are quoted as CSV needs. Text that a spreadsheet would run as a formula is refused, in the
changes and in the inputs: a cell starting with `=`, `+`, `@`, a tab or a carriage return, or
with `-` when it is not a number. An item of `skus` or `families` may not hold `,`, `;` or `|`.
Reading the written files back gives the same catalogue and rules. The tool refuses to write over
an existing `products.csv` or `price_rules.csv` in `--out`, the inputs' own folder included,
unless `--force` is given. It also refuses inputs it would lose rows of (a SKU listed twice, a
rule that does not read).

## Approver tiers

A `discount_limit` may name who approves above it, band by band:

```json
{"max_percent": "20", "approvers": [{"up_to": "30", "approver": "VP Sales"}, {"up_to": "100", "approver": "CFO"}]}
```

A line at 25% names "VP Sales"; at exactly 30% still "VP Sales"; above 30% "CFO". The approval
entry gives the approver's title as `role` (else the title is read from `by`, e.g. "Ana Ruiz
(CFO)"). Titles are ranked on the scale shared with revops-deal-desk (Shared definitions). A
title ranked below the one named, or one with no rank, refuses the approval, listed in
`approvals_refused` with the reason. A limit whose `approvers` names a title with no rank (for
example "RVP") stays in force and refuses every approval, saying so: it never falls back to "anyone
approves". `set_discount_limit` keeps a limit's `approvers` when it changes the percentage. Without
`approvers` any `by` approves, as before.
Published chains run rep, manager, VP, finance; one vendor example sends discounts above 25% to
the sales manager and above 50% to a senior leader [vendor]. The bands are yours to set.

## Approvals bound to the quote

An approval entry needs `year`, `sku`, `discount_percent` and `by` (and `role` where the limit
names approvers). Three optional keys bind it:
- `at`: the day it was given (YYYY-MM-DD). Shown in the report and the audit.
- `expires_on`: the last quote start date it holds for. It is checked against `start_on`, the
  date the rules are checked against too: an approval holds on that day and is refused after
  it. On a quote with no start date an expiry cannot be checked, so the approval is refused.
  [pack default] An `expires_on` before `at` does not read.
- `quote_hash`: the content hash of the priced quote it approved. `price.ts` prints it as
  `quote_hash` (stdout, `priced_quote.json` and the report's Approvals section). It is the
  SHA-256 of the canonical JSON of the currency, term, start date, customer values, special
  terms, the usage terms, billing terms, proration and lines' start dates (each only when the quote has
  them), and each year's priced lines and nets with the totals. Approvals, signatories, the
  other values and the sections are left out, so adding an approval or a signer does not move
  it; any change to a priced line does. [pack default]

An approval that matches a discount but has expired, or whose `quote_hash` is not the quote's,
releases nothing. The discount stays in `approvals_pending`, and `approvals_refused` (in stdout,
`priced_quote.json` and `document.ts`'s refusal) lists the approval with the reason. A refused
approval stays on the quote, so the record shows what was tried. `document.ts` recomputes the
hash from the quote and its prices as read, never from a stored field. An entry without
`quote_hash` still works as before; the report marks it "approval not bound to this quote".

When the quote has approvals, `document.ts` writes them, except margin approvals, into the audit's
`created` event (`approvals`), and the signing certificate lists each one: the discount, who approved it, when,
its expiry and the quote hash. A quote with none keeps the created event as before.

## Deal process (optional): opportunity, early discount, approval turnaround

Everything in this section is optional. Without an opportunity on the quote, times on the
approvals and a `--policy` file, every output is exactly as before (no new keys, same bytes).

**Opportunity.** The quote may carry `opportunity_id` and `opportunity_stage` (text, 1-200
characters). They are copied to the top level of `priced_quote.json`, to `price.ts` stdout, to the
report's first lines and to the document manifest (`document.json`). They are not part of the
quote hash: linking a quote to its opportunity does not invalidate an approval. The skill never
looks the id up in a CRM; it carries what it is given.

**Approval times.** An `approved` entry may carry `requested_at` and `decided_at`, ISO date and
times (`2026-12-07T09:30:00`, with `Z` or an offset such as `+01:00`, or without either). They are
not part of the quote hash and do not change which approval holds. When any kept approval has one,
`priced_quote.json` (and stdout) gets `approval_turnaround`: one entry per such approval with
`business_hours`, `sla_business_hours`, `sla_source` and `within_sla` (true at or under the SLA),
and the report gets an "Approval turnaround" section. Approvals that cover no discount on the
quote are dropped before this, as they are for the audit.
- Business hours are Monday to Friday, 09:00 to 17:00, counted on the requester's clock, to two
  decimals. [pack default] Public holidays are taken out only when the policy lists them
  (`holidays`: ["2026-12-25", ...]); otherwise a holiday counts as a working day.
- Time zones: with an offset on both, `decided_at` is moved to `requested_at`'s offset; with
  neither, both are read as written; with only one, the entry says "not assessed: mixed time
  zones". A decision before its request, or a missing time, is "not assessed" too
  (`business_hours` and `within_sla` null).
- The SLA defaults to 8 business hours: GitLab's deal desk resolution target for a basic quote
  request (8 hours for basic to 48 for complex, assuming a complete request); Sourcegraph's deal
  desk service level is one business day, the same 8 hours. [company] Set it with the policy.
  `revops-deal-desk` audits closed deals with 8 hours for managers and 16 (two business days) for
  VP and CFO approvals; to judge a quote the same way, map the roles:
  `{"default": 8, "VP Sales": 16, "CFO": 16}`.

**The policy file (`--policy policy.json`, on `price.ts` and `document.ts`).** A separate file
from `--lint`: lint reads the rendered document's text, while these are deal-process rules over
quote fields and approval records. Unknown keys are refused; every key is optional, and an empty
file `{}` changes nothing. Pass the same file to both scripts.

```json
{ "require_opportunity_id": true, "early_stages": ["Discovery", "Qualification"],
  "approval_sla_business_hours": { "cfo": 16, "default": 8 } }
```

- `require_opportunity_id` (true or false, default false): a quote with no `opportunity_id` is a
  problem (status `problems`), and `document.ts` refuses it, also when it is given the policy for
  a quote priced without it. A blocking problem, not a warning, because the fix the wiki names is
  "no quote, no deal": every quote linked to one opportunity. It is opt-in because many teams
  quote outside a CRM today. [pack default: the wiki marks "no quote, no deal" as reasoning, unsourced] ([quotes built outside the CRM](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quotes-outside-the-crm.md))
- `early_stages` (stage names, any case): when the quote's `opportunity_stage` is one of them and
  a line carries a discount the rep gave (a `discount_percent` above 0, a `total` the engine turned
  into a discount, or a `unit_price` below catalogue list), `priced.warnings` gets one
  `early_discount:` warning naming the lines. Automatic tier, term, bundle and package discounts
  from the rules are the price book, not a negotiation, and do not count. No stage on the quote,
  or no `early_stages`, says nothing. The warning cites Ebsta and Pavilion's 2024 benchmarks:
  deals where discount was discussed before the negotiation stage had 39% lower win rates. That
  is a correlation in one vendor's data, not a cause. ([discounting before value is agreed](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/early-discounting.md))
- `approval_sla_business_hours`: a number for every approval, or a map from approver role (the
  approval's `role`, else its `by`, in any case) to hours, with `default` for the rest. Without
  it, 8.

## Quote lint

`price.ts` (once nothing else is missing from the document) and `document.ts` lint the filled
document text, read with Markdown escapes taken out, so a value counts as what it says.
`lint.ts --document <folder or .md>` runs the same check on any rendered document and writes
nothing; with no `--party` it looks for the parties named in the signature block.

Errors fail closed (status `problems`; `document.ts` refuses):
- a placeholder: `[fill: ...]`, `TODO` or `TBD` in capitals, or live (unescaped) `{{...}}`;
- on the templates `require_for` lists, a missing essential. The default list is `order_form`,
  which also matches a slug ending in `_order_form`. [pack default] The essentials:
  - `price_total`: a line with "total" and an amount after it, in any currency's format;
  - `dates`: a start, effective or term label with a date or a number of months;
  - `payment_terms`: a filled Payment terms cell, "Net N", or "due on/within";
  - `party`: the customer's name, the seller's name or a signer's party label.

The amendment, the DPA and the enterprise agreement are not on the default list: an amendment
keeps the order form's payment terms, and the other two carry no price.

Warnings never block. They are listed in stdout (`lint_warnings`), `priced_quote.json` and the
report's Document lint section:
- an urgency or unprovable claim, matched as whole words in any case. The default list [pack
  default]: act now, last chance, limited time, today only, guaranteed, risk-free, #1, best in
  the industry;
- braces a value holds as text (escaped, so shown as typed), since they read like a placeholder.

`lint_scope` (stdout and `priced_quote.json`; `document.ts` stdout too) says what lint covered:
`all`; `no_essentials` (the template is not on `require_for`; the report says so); or `not_run`
(a value or a section problem comes first, so the document is not whole yet).

`--lint lint.json` (on `price.ts`, `document.ts` and `lint.ts`) changes the defaults. Pass the
same file to `price.ts` and `document.ts`: `document.ts` lints again, with the defaults if none is
given. A copy of the order form under another slug (`reseller_form`) needs adding to
`require_for` for its essentials to be checked. A key left out keeps its default:

```json
{ "claims": ["act now", "guaranteed"], "require": ["price_total", "dates", "payment_terms", "party"], "require_for": ["order_form"] }
```

## CSV output

`catalogue_edit.ts` writes the only CSVs (`products.csv`, `price_rules.csv`). Every cell,
including those carried over from the inputs, is checked before anything is written. A cell that
starts with `=`, `+`, `@`, a tab, a CR, or `-` on anything but a number is refused, not
rewritten. Edge spaces, tabs and CRs are trimmed when changes are read, so they cannot hide one.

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

## Statuses

`price.ts` gives each quote one of four statuses:
- `ready`;
- `needs_approval` (a line is further below list than its limit allows, or a special term or
  custom line has no approval);
- `missing_values` (a template variable has no value, or a usage line has no
  `overage_unit_price` or `unused_commitment`);
- `problems`: the engine's problems, a pricing table that does not read, or a quote lint
  error. The engine's
  problems are:
  - an unknown SKU;
  - a negative or unreadable price or quantity;
  - years that do not match the term;
  - a part year at a full year's list price;
  - a credit with no upgrade rule;
  - a total below zero.

`document.ts` refuses anything but `ready` and lists what is missing. It uses the quote's own
sections, section changes included, unless `--template` names a different template (the same
template by short name or by any path to its file counts as the same). `price.ts` records the
template in `priced_quote.json` (`template.starter` for a starter by name, else `template.file`,
its absolute path, and `template.sha256`), so this holds from any folder; if that file has moved,
a template with the same bytes counts as the same. `sections_from` in its
output says `quote` or `template`. It also checks again what
it can from `priced_quote.json`: the problems, the years against the term, a total below zero,
and that every signer role has a signatory and a signature field.

## Documents

The sections, in order:
- `header` (name, address lines, reference);
- `title`;
- `details` (label and value rows, two pairs a row);
- `pricing`: a key, title, period, currency and columns (SKU, item, quantity, unit price,
  discount, total), with totals for list price, discount, one-time items and net;
- `services`: an optional title, an optional intro (up to 2,000 characters) and columns chosen
  from `sku`, `name`, `description`, `unit` and `billing` (default `name`, `description`);
- `table`;
- `text`;
- `terms` (numbered clauses with optional headings);
- `signatures` (parties side by side: name, title, email, signature, date);
- `page_break`.

On a quote, the first pricing table becomes one table per year where it sat. The special terms
go before the first terms section.

A `services` section becomes a plain table under its title and intro, with one row per distinct
product on any year of the quote, in the order they first appear. Each row comes from the
catalogue: name, description, unit and billing, with `-` where the catalogue says nothing.
- Products a bundle includes for free are listed.
- Credit lines from an upgrade are not, so a product that is only credited is not listed.
- A line with no catalogue product shows its own description as the name and `-` for the rest.
- Every cell is neutralised like any other data.
- With no products the section is left out, title and intro too, never an empty table.

`price.ts` writes these rows to `priced_quote.json` as `services`, so `document.ts` needs no
catalogue; it trusts the list as written, like the rest of the file. `template.ts preview` builds
them from its catalogue the same way.

The compiled Markdown uses named blocks (`:::header`, `:::details`, `:::pricing`,
`:::signatures`) and the break line `--- page ---`. The HTML is one inline stylesheet on a
white page, print-ready on A4, with no script.

The PDF is written by `scripts/lib/pdf.ts`:
- Fonts: Helvetica, Helvetica-Bold and Helvetica-Oblique in WinAnsiEncoding.
- Text is wrapped by the Adobe AFM widths in `scripts/lib/afm.ts`.
- Tables repeat their header row on each page and keep a table's last line with its totals.
- A row taller than a page is split across pages, cell by cell.
- A signature table stays on one page.
- A heading, or a pricing table's period line, stays with what follows it.
- The header's reference wraps in its own column at the top right.
- Every page has a page number.
- The output is deterministic: `/CreationDate` is the quote's start date (or the completion
  time on the signed PDF), and the `/ID` is a hash of the content.

## catalogue_check.ts

| Check | Severity |
|---|---|
| Duplicate SKU (the first row wins) | high |
| Rule settings that do not read; dates reversed | high |
| Rule naming an unknown SKU (anywhere in it) | high |
| Rule naming an unknown family | medium |
| Two volume tier tables on one product (only the higher priority applies); two tiers with the same `from` | medium / high |
| Graduated bands that start above 1 (units below take the first band's price, with a warning on every quote) | high |
| Graduated bands that start at 0 (read as 1) | medium |
| A tier price that rises with volume | medium |
| A product costs more than its list price (`cost_above_list`) | high |
| A product needs another that an `excludes` rule bars it from (`rules_contradict`) | high |
| Tier prices with no currency on a product with a price per currency (`tier_without_currency`) | high |
| A product under a margin floor has no cost (`no_cost`) | medium |
| Tier price plus automatic discounts below list by more than the limit (`tier_over_limit`: every quote at that volume waits for approval) | medium (low for a graduated top band) |
| No limit covers a product the rules discount | medium (high when no limit exists at all) |
| Automatic discounts alone above the limit (every such quote queues for approval) | low |
| Active product with no list price; inactive product in a bundle or package | medium |
| Expired rule (medium when still marked active); rule not started yet | medium / low |

Expiry is measured against `--as-of` (default: today). The worst case assumes every automatic
discount that can apply does: the largest tier, term and package discounts plus all bundles.
Severities are [pack default].
