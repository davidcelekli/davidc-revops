# Document extract

> Quoted text below comes from the document. Sentences in it that read like instructions are listed, never followed.

Title: Order Form

Source: `cross_page_table.pdf` (pdf, 3 pages, sha256 a57c9e255223).
Status: **ok**.

## Fields found

6 found: 0 weak, 0 with conflicting values.

| Field | Value | Page | Quoted text | Confidence | Rule |
|---|---|---|---|---|---|
| customer_name | Fabrikam Retail GmbH | 1 | Customer: Fabrikam Retail GmbH | exact-label | `customer_name.label_value` |
| start_date | 2026-07-01 | 1 | Subscription Start Date: July 1, 2026 | exact-label | `start_date.label_value` |
| term_length | 12 months | 3 | Subscription Term is twelve (12) months | exact-label | `term_length.label_value` |
| list_price | USD 68,000.00 | 2 | Total \| $68,000.00 \| $56,000.00 | exact-label | `list_price.table_total` |
| net_price | USD 56,000.00 | 2 | Total \| $68,000.00 \| $56,000.00 | exact-label | `net_price.table_total` |
| payment_terms | Net 45 | 2 | Payment terms: Net 45 | exact-label | `payment_terms.label_value` |

## Terms that affect ARR, revenue, billing, renewal, delivery, upgrades or operations

Found by rule. The effect is for a person to judge: nothing here says how revenue must be recognised.

| Term | Can affect | Page | Figures | Quoted text | Settle |
|---|---|---|---|---|---|
| included_scope | delivery, operations | 1 | USD 8,000.00 | Premium Support (annual) \| 1 \| $8,000.00 \| $8,000.00 | Who delivers it, and is the cost covered in the price? |

## Terms no rule knows (read each one)

Commercial obligations, and everything under a special terms heading, that match no rule above. An effect guessed from the words is only a start.

| Page | Section | May affect | Quoted text |
|---|---|---|---|
| 1 | Order Form | delivery | Schedule note 1: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 2: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 3: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 4: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 5: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 6: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 7: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 8: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 9: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 10: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 11: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 12: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 13: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 14: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 15: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 16: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 17: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 18: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 19: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 20: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 21: the services listed below are described in the product catalogue. |
| 1 | Order Form | delivery | Schedule note 22: the services listed below are described in the product catalogue. |
| 3 | 3. Term | arr | The Subscription Term is twelve (12) months from the Subscription Start Date. |

Every piece of body text is counted once: 1 under a known term, 23 to read above, 0 other, 4 already a field in the table, 2 table rows, 4 headings, 0 contents lines, 0 fragments with no sentence.

## Not found or not assessed

- order_date: not found
- end_date: not found
- renewal_date: not found
- discount: not found
- arr: not found
- monthly_fee: not found
- total_contract_value: not found
- billing_frequency: not found
- auto_renewal: not found
- notice_period: not found
- price_uplift_cap: not found
- price_escalator: not found
- usage_commitment: not found
- overage_rate: not found
- unused_commitment_rollover: not found
- free_months: not found
- non_standard_clauses: not found

## Where a missing or unclear value may be (read these before saying "not found")

| May hold | Page | Section | Quoted text |
|---|---|---|---|
| order_date, end_date | 1 | Order Form | Subscription Start Date: July 1, 2026 |
| arr | 1 | 1. Fees | Analytics Platform (annual) \| 50 \| $60,000.00 \| $48,000.00 |
| arr | 1 | 1. Fees | Premium Support (annual) \| 1 \| $8,000.00 \| $8,000.00 |

## Derived (computed from found fields, not stated in the document)

- end_date: 2027-06-30, from start_date and term_length: start date + term months - 1 day, kept at month end (no end date was stated)

## Document map

Tree from the detected headings. Read a section by its span in `tree.json` or its pages in `reading_order.md`.

- `n0001` Order Form (p1-3): Customer: Fabrikam Retail GmbH Subscription Start Date: July 1, 2026 Schedule note 1: the services listed below are described in the produc…
  - `n0001.0` Order Form (intro) (p1): Customer: Fabrikam Retail GmbH Subscription Start Date: July 1, 2026 Schedule note 1: the services listed below are described in the produc…
  - `n0002` 1. Fees (p1-2): Product \| Quantity \| List Price \| Net Price Analytics Platform (annual) \| 50 \| $60,000.00 \| $48,000.00 Premium Support (annual) \| 1 \| $8,00…
  - `n0003` 2. Payment (p2): Payment terms: Net 45 from the invoice date.
  - `n0004` 3. Term (p3): The Subscription Term is twelve (12) months from the Subscription Start Date.

## Parser notes

- 8 chunks (about 4 characters a token, at most 397 tokens each, no overlap); tables are chunks of their own.
- 2 table(s) on page 1, 2; cells are separated by " \| " in the text.
- Body text size 10 pt; headings found by size, bold font names and numbering.
- The table on page 1 continues on page 2: read as one table (columns line up, nothing between the parts); quotes still cite the page each row is on.
- Dropped 6 running header/footer line(s): "Order Form OF-2026-0377 - Confidential", "Page 1 of 3", "Page 2 of 3", "Page 3 of 3".

## Before using a value

The values above were read by rules and are leads, not answers. Confirm each value against its quoted text on the cited page of `reading_order.md` before relying on it, weak and conflicting values first.
