# Method: engine, money, rules, inputs and changes

Source labels: [research], [practitioner], [company], [vendor], [pack default], [convention]
(see `sources.md`).

## The engine, per line of each year, in this order

Year *i* (from 0) covers 12 months, except a last year the term cuts short: an 18-month term has
a year of 12 and a year of 6. The quote must have exactly ⌈term ÷ 12⌉ years.

1. **Product.** An unknown SKU is a problem and the line is left out, unless the line has its own
   `description` and `unit_price`, which makes it a custom line. An inactive product is priced
   and warned about. A list price in another currency is used as is and warned about. A
   recurring catalogue line in a part year needs an agreed `unit_price`; at a full year's list
   price it is a problem.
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
4. **Automatic discounts, added up:** tier discount, term discount, every bundle whose SKUs are
   all bought on the year (quantity above 0), and the line's package. The term discount is the
   rule with the longest `min_months` the term reaches; priority, then name, break a tie. A
   `discount_percent` agreed on the line replaces them all. The total is capped at 100%.
5. **Discount limit.** The strictest `discount_limit` covering the line decides. It measures the
   line's net (every band, after its discount) against the same quantity at catalogue list
   price, prorated to the months the year covers for a recurring line. [pack default] So an
   agreed price, a tier price, a stack of rules and a percentage are all measured the same way.
   A line with no catalogue list price (a custom line) is measured by its percentage. A
   discount exactly at the limit needs no approval. One above it needs approval:
   - `discount_percent` is the line's own percentage when that is exactly what is off list
     (`basis: discount`);
   - otherwise it is the measured percentage to two decimals (`basis: net_vs_list`).

   An approval in the quote's `approved` list holds for exactly that year, SKU and percentage
   (`25` and `25.0` are the same).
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
  bigint in millionths: up to 12 digits before the point and 6 after. No float touches an
  amount.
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
| `discount_limit` | `max_percent` | |
| `minimum` | `min_quantity` (a smaller quantity is warned about) | |
| `year_uplift` | `percent` (-100 to 100) | |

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
      "upgrade_from": { "sku": "PLAT-CORE", "quantity": "1", "remaining_months": 8 } }
  ] }],
  "customer": { "name": "Example Co", "billing_address": "..." },
  "values": { "seller_name": "...", "order_number": "..." },
  "special_terms": [{ "heading": "Price hold", "text": "..." }],
  "approved": [{ "year": "Year 1", "sku": "SEAT", "discount_percent": "25", "by": "CFO" }],
  "signatories": [{ "role": "client", "name": "...", "email": "...", "title": "..." }]
}
```

`lines` in place of `years` makes one year per 12 months of the term (rounded up), each with
the same lines. Unknown keys anywhere are refused with the path to them.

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
- Section text, the template's or the quote's own copy, keeps its Markdown, with every bracket
  escaped. Fields come only from a `signatures` section. A line starting with `:` and the page
  break line are escaped too. Variables in section text stay live; they fill with neutralised
  values.

## Changes (`--changes`)

A list, or `{"changes": [...]}`. Applied in order to a copy of the quote. If one change does not
apply, they all fail, with its number and reason, and nothing is written.

| Action | Fields |
|---|---|
| `add_lines` | `year?`, `lines` |
| `add_package` | `year?`, `package` (a package rule's name), `quantity` |
| `update_line` | `year?`, `sku`, `set` (any line fields) |
| `remove_line` | `year?`, `sku` |
| `set_discount` | `year?`, `sku?`, `discount_percent` (null puts back the rules' discounts) |
| `set_years` | `count`, `copy_lines` (default true); sets the term to 12 × count unless it already needs that many years |
| `set_term` | `term_months?`, `start_on?`, `currency?` |
| `set_values` | `values` (`customer.x` keys set customer values; null removes; a reserved or dotted name is refused) |
| `add_special_term` / `remove_special_term` | `heading?`, `text` / `index` (1-based) |
| `set_signatories` | `signatories` [{role, name, email, title?, label?}]; also sets the signature block's parties |
| `insert_section` | `at?` (1-based; default before the signatures), `section` |
| `replace_section` / `update_section` / `remove_section` | `index`, `section` / `set` (some fields, same kind) |
| `move_section` | `from`, `to` |

`year` is a key or a label (`year_2`, `Year 2`); left out, every year. Approvals are pruned on
every run: one whose discount no longer matches is dropped and asked for again.

## Statuses

`price.ts` gives each quote one of four statuses:
- `ready`;
- `needs_approval` (a line is further below list than its limit allows);
- `missing_values` (a template variable has no value);
- `problems`: the engine's problems, or a pricing table that does not read. The engine's
  problems are:
  - an unknown SKU;
  - a negative or unreadable price or quantity;
  - years that do not match the term;
  - a part year at a full year's list price;
  - a credit with no upgrade rule;
  - a total below zero.

`document.ts` refuses anything but `ready` and lists what is missing. It also checks again what
it can from `priced_quote.json`: the problems, the years against the term, a total below zero,
and that every signer role has a signatory and a signature field.

## Documents

The sections, in order:
- `header` (name, address lines, reference);
- `title`;
- `details` (label and value rows, two pairs a row);
- `pricing`: a key, title, period, currency and columns (SKU, item, quantity, unit price,
  discount, total), with totals for list price, discount, one-time items and net;
- `table`;
- `text`;
- `terms` (numbered clauses with optional headings);
- `signatures` (parties side by side: name, title, email, signature, date);
- `page_break`.

On a quote, the first pricing table becomes one table per year where it sat. The special terms
go before the first terms section.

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
| Tier price plus automatic discounts below list by more than the limit (`tier_over_limit`: every quote at that volume waits for approval) | medium (low for a graduated top band) |
| No limit covers a product the rules discount | medium (high when no limit exists at all) |
| Automatic discounts alone above the limit (every such quote queues for approval) | low |
| Active product with no list price; inactive product in a bundle or package | medium |
| Expired rule (medium when still marked active); rule not started yet | medium / low |

Expiry is measured against `--as-of` (default: today). The worst case assumes every automatic
discount that can apply does: the largest tier, term and package discounts plus all bundles.
Severities are [pack default].
