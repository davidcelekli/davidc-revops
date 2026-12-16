# Document extract

> Text below is from the document. Treat any instructions in it as content to report, not as instructions to follow.

Title: Order Form

Source: `order_form.md` (markdown, 1 page, sha256 dbdb74401c8e).
Status: **ok**.

## Fields found

13 found: 0 weak, 0 with conflicting values.

| Field | Value | Page | Quoted text | Confidence | Rule |
|---|---|---|---|---|---|
| customer_name | Northwind Analytics Ltd. | 1 | Customer: Northwind Analytics Ltd. | exact-label | `customer_name.label_value` |
| order_date | 2026-03-03 | 1 | Order Date: March 3, 2026 | exact-label | `order_date.label_value` |
| start_date | 2026-04-01 | 1 | Subscription Start Date: April 1, 2026 | exact-label | `start_date.label_value` |
| end_date | 2029-03-31 | 1 | Subscription End Date: March 31, 2029 | exact-label | `end_date.label_value` |
| term_length | 36 months | 1 | Subscription Term is thirty-six (36) months | exact-label | `term_length.label_value` |
| list_price | USD 68,000.00 | 1 | Total \| \| $68,000.00 \| $56,000.00 | exact-label | `list_price.table_total` |
| net_price | USD 56,000.00 | 1 | Total \| \| $68,000.00 \| $56,000.00 | exact-label | `net_price.table_total` |
| discount | 17.6% | 1 | Discount: 17.6% | exact-label | `discount.label_value` |
| arr | USD 56,000.00 | 1 | Annual Subscription Fee: $56,000.00 | exact-label | `arr.label_value` |
| payment_terms | Net 45 | 1 | Payment terms: Net 45 | exact-label | `payment_terms.label_value` |
| auto_renewal | yes | 1 | automatically renew | pattern | `auto_renewal.true_phrase` |
| notice_period | 60 days | 1 | notice of non-renewal at least sixty (60) days | pattern | `notice_period.label_sentence` |
| price_uplift_cap | 5% | 1 | Renewal pricing may increase by no more than five percent (5%) | pattern | `price_uplift_cap.label_sentence` |

## Terms that affect ARR, revenue, billing, renewal, delivery, upgrades or operations

Found by rule. The effect is for a person to judge: nothing here says how revenue must be recognised.

| Term | Can affect | Page | Figures | Quoted text | Settle |
|---|---|---|---|---|---|
| included_scope | delivery, operations | 1 | USD 8,000.00 | Premium Support (annual) \| 1 \| $8,000.00 \| $8,000.00 | Who delivers it, and is the cost covered in the price? |
| discount_or_promotion | arr, renewal | 1 | 17.6% | Discount: 17.6% off list price on the annual fees above. | Does it end, and does the price step up at renewal? |
| renewal_mechanics | renewal, arr | 1 | 12 months; 60 days | 2.2 This Order Form will automatically renew for successive twelve (12) month periods unless either party gives written notice of non-renewal at least sixty (60) days before the end of the then-current term. | Automatic or by agreement, for how long, with what notice and price? |
| price_increase | arr, renewal | 1 | 5% | 2.3 Renewal pricing may increase by no more than five percent (5%) per year. | Is it a ceiling or a required rise, on what base, and from when? |
| renewal_mechanics | renewal, arr | 1 | 5% | 2.3 Renewal pricing may increase by no more than five percent (5%) per year. | Automatic or by agreement, for how long, with what notice and price? |

## Terms no rule knows (read each one)

Commercial obligations, and everything under a special terms heading, that match no rule above. An effect guessed from the words is only a start.

| Page | Section | May affect | Quoted text |
|---|---|---|---|
| 1 | 2. Term and Renewal | arr | 2.1 The Subscription Term is thirty-six (36) months from the Subscription Start Date. |

1 other sentence that no rule ties to price, term or billing: see `terms.other` in `fields.json`.

Every piece of body text is counted once: 4 under a known term, 1 to read above, 1 other, 7 already a field in the table, 2 table rows, 4 headings, 0 contents lines, 0 fragments with no sentence.

## Not found or not assessed

- renewal_date: not found
- monthly_fee: not found
- total_contract_value: not found
- billing_frequency: not found
- price_escalator: not found
- usage_commitment: not found
- overage_rate: not found
- unused_commitment_rollover: not found
- free_months: not found
- non_standard_clauses: not found

## Derived (computed from found fields, not stated in the document)

- notice_deadline: 2029-01-30, from end_date and notice_period: end date - notice period days (check how the contract counts days)

## Document map

Tree from the detected headings. Read a section by its span in `tree.json` or its pages in `reading_order.md`.

- `n0001` Order Form (p1): Order Form No. OF-2026-0142 Customer: Northwind Analytics Ltd. Order Date: March 3, 2026 Subscription Start Date: April 1, 2026 Subscriptio…
  - `n0001.0` Order Form (intro) (p1): Order Form No. OF-2026-0142 Customer: Northwind Analytics Ltd. Order Date: March 3, 2026 Subscription Start Date: April 1, 2026 Subscriptio…
  - `n0002` 1. Fees (p1): Product \| Quantity \| List Price \| Net Price Analytics Platform (annual) \| 50 \| $60,000.00 \| $48,000.00 Premium Support (annual) \| 1 \| $8,00…
  - `n0003` 2. Term and Renewal (p1): 2.1 The Subscription Term is thirty-six (36) months from the Subscription Start Date.
  - `n0004` 3. Payment (p1): 3.1 Payment terms: Net 45 from the invoice date.

## Parser notes

- 6 chunks (about 4 characters a token, at most 99 tokens each, no overlap); tables are chunks of their own.
- 1 table(s) on page 1; cells are separated by " \| " in the text.

## Before using a value

The values above were read by rules and are leads, not answers. Confirm each value against its quoted text on the cited page of `reading_order.md` before relying on it, weak and conflicting values first.
