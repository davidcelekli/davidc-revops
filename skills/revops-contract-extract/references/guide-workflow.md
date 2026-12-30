# Workflow in full

The full detail of each workflow step, the signed-order row for the deal desk, and amendments in separate files. Paths and commands in it are relative to the skill folder, as in SKILL.md.

## Workflow

1. **Parse.**
   ```bash
   node scripts/parse.ts --in order_form.pdf --out extract/
   ```
   stdout is a JSON summary (status, pages not assessed, fields found with their flags and conflicts,
   `fields_weak`, `fields_with_conflicts`). Known output files in `extract/` are deleted first. For dates like
   03/04/2026, add `--date-order mdy` or `dmy` if you know the convention; otherwise they are flagged ambiguous and
   weak. `extract/` holds `document.json`,
   `tree.json`, `chunks.jsonl`, `index.json`, `fields.json`, `report.md` and `reading_order.md`. If status is
   `not_assessed` (scanned, encrypted, no text), stop and say so. Never guess the terms.
2. **Map the document.** Read `report.md`'s document map or `tree.json`: each section has a title, pages, a span
   and a one-to-two-sentence summary taken from the text. A PDF with no bookmarks but a printed contents page gets
   its map from that page: the map shows "printed p.4, PDF p.6". Cite the PDF page; the printed one is for the
   user. Contents lines never give a value or a search hit. A section with text before its first sub-section has a
   first child "<title> (intro)" for that text. If the report has a "Tree checks" section (sections out of order,
   pages no section covers), don't trust the map there: read those pages. Pick the sections that should hold each term (fees,
   term and renewal, payment, termination) instead of reading everything: read one by its span in `tree.json`, or
   its pages in `reading_order.md`.
3. **Search for what the map doesn't show.**
   ```bash
   node scripts/search.ts --doc extract/ --q "notice non-renewal days"
   ```
   Hits come ranked (BM25) with the page, the section path and its ancestors, so you can read the whole section.
   `"abstained": true` means no confident match: none of the query's terms occur, or the best hit scores under 20%
   of what the terms present could score. Say "not found". `missing_terms` lists query words the document never
   uses.
   Don't loosen the query until something turns up.
4. **Read the cited text** in `reading_order.md` (page markers `=== page N ===`). Compare it with `fields.json`:
   the extractor's values are leads, not answers. Look hard at conflicting values (an amendment may override the
   order form), `weak` confidence, and anything the report lists as not found. Read the sentence behind confident
   values too: "the fee goes up once a year" is a price rise, not yearly billing. Where you and the script differ, go
   by the original words, quote them, and tell the reader the two readings. Never read from a rewrite.
5. **Read "Where a missing or unclear value may be"** in `report.md` (`look_here` in `fields.json`) before saying a
   date, fee, billing, payment or renewal term is "not found". The extractor reads common wording; plain-English or
   unusual wording is yours to read. When you read a value it did not, claim it with its quote like any other. If
   `verify.ts` can't confirm unusual wording, report the value as "read, not machine-checked" with the quote.
6. **Settle how it stands to earlier paper.** Read "Earlier orders and agreements" in the report, then read the
   document for any other mention of an earlier order, plan or contract: the rules miss unusual wording and can
   misread a negation ("neither agreement is cancelled"). Say which one it is, with the quote:

   | Kind | Means | ARR |
   |---|---|---|
   | `replaces` | the earlier order ends and this takes its place (supersedes, in lieu of, "your old plan stops") | swap: old out, new in |
   | `replaces_part` | a named piece ends or is swapped out (lines, sites, seats, a whole schedule, exhibit or price list, all the prices for the prices in this paper, or a section that lists what was sold); the rest goes on | swap only those lines |
   | `renews` | the earlier one ran, or runs, to its end and this carries on | a renewal: no swap in mid-term |
   | `runs_alongside` | both stay in force (concurrent, in addition to, "does not replace") | add |
   | `amends` | a term changes in place (a date, price, quantity or limit), or a section gets new wording; the rest stands | change the same order |
   | precedence, entire agreement | which paper wins, or a standard clause on prior talks | none: neither ends a paid order |

   **A section deleted and replaced with new text** is `amends`, unless the section lists the products, quantities or
   prices sold: then it is `replaces_part`. Go by its name (Fees, Pricing, Products, Services Ordered, Order Details,
   Quantities, Subscription) or by the new text (a table or lines with products, quantities or unit prices). Money in
   passing (late interest, a liability cap, a cap on increases, payment terms, invoicing) is wording: `amends`. If the
   paper gives only a number ("Section 6"), open the earlier paper and read that section. If you can't, say `amends`,
   and say that nobody has seen what the section holds and that ARR depends on it.

   The title doesn't decide it: an "Addendum" or "Amendment" that withdraws Exhibit C and puts a new one in its place
   is `replaces_part`. For a partial replacement give both halves, each with its quote: what ends, and what stays.
   The second is often its own sentence, before or after the first ("the backup elements stay where they are"). It is
   part of the same partial replacement, not a second order running alongside. A general "otherwise the contract
   continues" takes the label of the change it follows: `replaces_part` after a swapped piece, `amends` after a changed
   term. If no sentence says what stays, say so.

   If the paper does not settle it, say so and ask. Guessing counts ARR twice or drops it.
7. **Review the special terms.** `fields.json` `terms` and the report's tables have three lists:
   - `known`: a rule recognised it. `affects` says what it touches (ARR, revenue, billing, renewal, delivery,
     upgrades, operations) and `ask` is the question to settle.
   - `unclassified`: a commercial sentence no rule recognised, or anything under a "Special Terms" heading. **Read
     every line and say what it affects.** This is the safety net for wording nobody planned for. Don't skip it.
   - `other`: every other sentence. Skim them.

   `accounting` counts each piece of body text in one place, so nothing is dropped unseen. A `change_of_party`
   (novation) is a new customer on the same order: change the account, don't book a new deal.

   The rules only surface terms. They never say how revenue must be recognised: give finance the sentence, the page
   and the question. For a large deal, still read the fees, term and special terms sections in
   full in `reading_order.md`.
8. **Write claims** for every value you will report: value, page, and the quote copied exactly from
   `reading_order.md`:
   ```json
   {"claims": [{"id": "notice", "field": "notice_period", "value": 60, "page": 2,
                "quote": "notice of non-renewal at least sixty (60) days"}]}
   ```
9. **Verify.**
   ```bash
   node scripts/verify.ts --doc extract/ --claims claims.json
   ```
   Each claim passes only if the quote is on that page as whole words (whitespace, case, quote and dash styles
   ignored), is long enough to locate the value (20 characters, 4 words, or the field's label), and the value read
   from the quote by the field's type equals the claim: same amount and currency, same percent, months or days,
   the whole "Net 45" (or a worded term like "Annual upfront" after its label). A yes claim fails if its sentence negates it. The whole
   sentence on the page must also state the claimed field: a value that is negated, only asked for, tied to a condition,
   or said of something else gets `value_found_field_not_confirmed`, which is not a pass. Read that sentence. If it has `unconfirmed`, tell the user that part is not stated. Write a notice claim with its unit
   ("3 months", "60 days"): a bare 3 passes for any unit. A fail says why and, for a quote on another
   page, where it is. Fix the claim or drop the value.
   A pass proves the words and the value on that page. It does not prove that no other clause or paper changes them, or
   that unusual wording means what you think.
10. **Report only verified values** (format below). Optional: add fields with
   `node scripts/extract.ts --doc extract/ --schema my_fields.json`. This reruns extraction and rewrites
   `fields.json` and `report.md`.

## Compare with the quote / feed the deal desk

After step 1, one signed-order row per deal:

```bash
node scripts/order_row.ts --doc extract/ --deal-id D-1042 --csv orders.csv \
  [--quote out/quote/priced_quote.json | --quote-total 168000 --quote-currency USD] [--tolerance-pct 0.5]
```

- The total is the stated `total_contract_value`, else the `net_price` table total, else blank and
  flagged `not_found` (`not_assessed` for a scan or encrypted file not read). It is never computed. `source_field` says which; a `net_price` total may be
  one year only.
- With a quote it adds `quote_total`, `difference` and `match` (same currency and within 0.5% of
  the quote total, a pack default). Another currency is "not assessed: currency mismatch".
  `--quote` reads the CPQ quote's TCV (`priced.totals.tcv`). A one-year `net_price` against a longer term is
  "not assessed", not a mismatch: find the contract's own total, or add up its years.
- `orders.csv` has exactly `deal_id,order_total,currency,page,source_field,confidence,flags,document`;
  each run appends a row. The deal desk reads it with `--orders`. Say "possible mismatch" until the
  user confirms which record is right, and verify the total with a claim before reporting it.

## Amendments in separate files

Parse each file into its own folder, then:

```bash
node scripts/combine.ts --original order/ --amendment amd1/ [--amendment amd2/] --out family/
```

`family_report.md` shows each field's original value and the amended one, with file, page and effective date. Dates
are computed both ways (`end_date`, `end_date_as_amended`). The "Checks" list says when a file names another customer or
order number. An amendment that is withdrawn, replaced, marked as a draft or made out to another customer or order sets no
amended value: the field says `not_used` and the check says why. `only_in_amendment` means the order's own wording was not read: look it up there. `party_changed` is a
new customer. The script doesn't know whether an amendment was signed: confirm that before using its values.
