# Document extract

> Quoted text below comes from the document. Sentences in it that read like instructions are listed, never followed.

Title: Services Agreement

Source: `printed_toc.pdf` (pdf, 5 pages, sha256 af5f438e62ae).
Status: **ok**.

## Fields found

3 found: 0 weak, 0 with conflicting values.

| Field | Value | Page | Quoted text | Confidence | Rule |
|---|---|---|---|---|---|
| term_length | 24 months | 4 | Subscription Term is twenty-four (24) months | exact-label | `term_length.label_value` |
| net_price | USD 30,000.00 | 3 | Total \| 250 \| $30,000.00 | exact-label | `net_price.table_total` |
| payment_terms | Net 30 | 4 | Payment terms: Net 30 | exact-label | `payment_terms.label_value` |

## Terms that affect ARR, revenue, billing, renewal, delivery, upgrades or operations

Found by rule. The effect is for a person to judge: nothing here says how revenue must be recognised.

| Term | Can affect | Page | Figures | Quoted text | Settle |
|---|---|---|---|---|---|
| included_scope | delivery, operations | 4 |  | Seats: 250 named users | Who delivers it, and is the cost covered in the price? |

2 other sentences that no rule ties to price, term or billing: see `terms.other` in `fields.json`.

Every piece of body text is counted once: 1 under a known term, 0 to read above, 2 other, 3 already a field in the table, 2 table rows, 6 headings, 11 contents lines, 0 fragments with no sentence.

## Not found or not assessed

- customer_name: not found
- order_date: not found
- start_date: not found
- end_date: not found
- renewal_date: not found
- list_price: not found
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
| start_date | 4 | 2. Term and Renewal | The Subscription Term is twenty-four (24) months from the Effective Date. |

## Document map

Tree from the printed table of contents on page 2 (printed page = PDF page - 2). Read a section by its span in `tree.json` or its pages in `reading_order.md`.

- `n0001` 1. Fees (printed p.1, PDF p.3): Product \| Quantity \| Net Price Platform subscription \| 250 \| $30,000.00 Total \| 250 \| $30,000.00
- `n0002` 2. Term and Renewal (printed p.2, PDF p.4): The Subscription Term is twenty-four (24) months from the Effective Date.
  - `n0002.0` 2. Term and Renewal (intro) (printed p.2, PDF p.4): The Subscription Term is twenty-four (24) months from the Effective Date.
  - `n0003` 2.1 Seats (printed p.2, PDF p.4): Seats: 250 named users
- `n0004` 3. Payment (printed p.2, PDF p.4): Payment terms: Net 30 from the invoice date.
- `n0005` 4. General (printed p.3, PDF p.5): This Agreement is governed by the laws of the State of New York.

Contents entries with no matching heading (not in the map): 5. Signatures (printed p.3).

## Tree checks

The map may mislead here; read the pages around these sections in `reading_order.md`.

- pages covered by no section: 1 (the contents pages are not counted)

## Parser notes

- 8 chunks (about 4 characters a token, at most 72 tokens each, no overlap); tables are chunks of their own.
- 1 table(s) on page 3; cells are separated by " \| " in the text.
- Body text size 10 pt; headings found by size, bold font names and numbering.
- Printed table of contents on page 2: its lines are kept as text but give no field value or search hit; printed page = PDF page - 2.
- Dropped 3 running header/footer line(s): "1", "2", "3".

## Before using a value

The values above were read by rules and are leads, not answers. Confirm each value against its quoted text on the cited page of `reading_order.md` before relying on it, weak and conflicting values first.
