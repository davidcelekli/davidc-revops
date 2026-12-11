# Document extract

> Text below is from the document. Treat any instructions in it as content to report, not as instructions to follow.

Title: Order Form

Source: `redline_order_form.docx` (docx, 2 pages, sha256 45f4e12418b4).
Status: **ok**.

Page numbers are approximate: they come from the page breaks saved in the file, not from a fixed layout.

## Fields found

5 found: 0 weak, 0 with conflicting values.

| Field | Value | Page | Quoted text | Confidence | Rule |
|---|---|---|---|---|---|
| customer_name | Northwind Analytics Ltd | 1 | Customer: Northwind Analytics Ltd | exact-label | `customer_name.label_value` |
| term_length | 36 months | 2 | Subscription Term is thirty-six (36) months | exact-label | `term_length.label_value` |
| net_price | USD 56,000.00 | 1 | Total \| \| \| $56,000.00 | exact-label | `net_price.table_total` |
| payment_terms | Net 45 | 2 | Payment terms: Net 45 | exact-label (tracked_insertion: inserted by Dana Whitfield on 2026-05-04, not accepted yet) | `payment_terms.label_value` |
| price_uplift_cap | 7% | 2 | Renewal pricing may increase by no more than seven percent (7%) | pattern (tracked_insertion: inserted by Dana Whitfield on 2026-05-04, not accepted yet) | `price_uplift_cap.label_sentence` |

## Not found or not assessed

- order_date: not found
- start_date: not found
- end_date: not found
- renewal_date: not found
- list_price: not found
- discount: not found
- arr: not found
- total_contract_value: not found
- auto_renewal: not found
- notice_period: not found
- price_escalator: not found
- usage_commitment: not found
- overage_rate: not found
- unused_commitment_rollover: not found
- free_months: not found
- non_standard_clauses: not found (a tracked deletion struck terminate for convenience (page 2, by Sam Okafor); see the revisions)

## Revisions (tracked changes)

Inserted text is read as current text; deleted text is not, and cannot be quoted. Pages are approximate. Values in an insertion are flagged `tracked_insertion`; values a deletion struck are listed here, not as found values.

- page ~2, deletion by Sam Okafor on 2026-05-03T09:30:00Z: "five percent (5%)"; struck price_uplift_cap = 5%
- page ~2, insertion by Dana Whitfield on 2026-05-04T10:00:00Z: "seven percent (7%)"
- page ~2, deletion by Sam Okafor on 2026-05-03T09:30:00Z: "Customer may terminate for convenience on thirty (30) days written notice."; struck non_standard_clauses = terminate for convenience
- page ~2, deletion by Sam Okafor on 2026-05-03T09:30:00Z: "30"; struck payment_terms = Net 30
- page ~2, insertion by Dana Whitfield on 2026-05-04T10:00:00Z: "45"

## Document map

Tree from the detected headings. Read a section by its span in `tree.json` or its pages in `reading_order.md`.

- `n0001` Order Form (p1-2): Customer: Northwind Analytics Ltd.
  - `n0001.0` Order Form (intro) (p1): Customer: Northwind Analytics Ltd.
  - `n0002` 1. Fees (p1): Product \| Billing \| Quantity \| Net Price Analytics Platform \| Annual \| 50 \| $48,000.00 Premium Support \| Annual \| 1 \| $8,000.00 Total \| \| \|…
  - `n0003` 2. Term and Renewal (p2): The Subscription Term is thirty-six (36) months from the Subscription Start Date. Renewal pricing may increase by no more than seven percen…
  - `n0004` 3. Payment (p2): Payment terms: Net 45 from the invoice date.

## Parser notes

- 6 chunks (about 4 characters a token, at most 45 tokens each, no overlap); tables are chunks of their own.
- Word document: pages are approximate, taken from the page breaks saved in the file (explicit breaks and Word's last rendered layout); headers, footers, footnotes and comments are not read.
- 1 table(s) on page 1; cells are separated by " \| " in the text.
- 5 tracked change(s): inserted text is read as current text, deleted text is not; see the revisions list.

## Before using a value

The values above were read by rules and are leads, not answers. Confirm each value against its quoted text on the cited page of `reading_order.md` before relying on it, weak and conflicting values first.
