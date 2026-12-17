# Method: pipeline, defaults and file formats

Source labels: [research], [practitioner], [company], [vendor], [convention], [pack default]. See the pack
README. `sources.md` has the details.

## Pipeline

| Step | What it does | Default | Source |
|---|---|---|---|
| Read | pdf.js text layer: each text item's string, x, y (baseline), size and font. Bold from the font's real name (e.g. `Helvetica-Bold`), read after the page's operator list is built. | none | pdf.js API [vendor docs] |
| Rows | Items on one baseline (within 0.35 x font size) form a row. A gap wider than 1.5 x font size (min 9 pt) splits the row into segments (cells). | 0.35, 1.5 | [pack default] |
| Columns | Two columns when a strip at least 12 pt wide between 25% and 75% of the page width crosses no segment narrower than 60% of the page, and overlapping heights, plus either (a) at least 3 segments on each side with a median width of at least 18% of the page on each side (narrow pieces mean a table, not columns), or (b) at least 2 segments on each side and staggered baselines: a body-size line of three or more words on one side (the other side mostly such lines too) sits inside the other side's height range, off its line grid (further from its nearest baseline than the row tolerance, nearer than its line pitch less that tolerance; pitch = the smallest gap between 3 or more baselines). Table rows share baselines and wrapped cells stay a whole pitch away, so (b) does not fire on tables; a column of amounts beside wrapped descriptions is not prose, so it does not count either. Full-width rows split the page into bands. Each band is read left column, then right. | 12 pt, 18% | idea from a deep-document parser (sources.md); numbers [pack default] |
| Headers/footers | A line in the top or bottom 12% of the page, with the same text (digits ignored) at the same height (6 pt bands) on at least 60% of pages (and at least 3), is dropped and listed in `document.json` `removed`. | 60%, 3 pages | idea from a deep-document parser; numbers [pack default] |
| Headings | A single-segment line of at most 120 characters that is set at least 1.15 x the body size, or all bold (at most 100 characters), or numbered (`1.`, `1.2`, `Section 4`, `ARTICLE IV`), at most 80 characters, title case, with no closing punctuation. Body size: the size most characters are set in. | 1.15 | [pack default] |
| Heading levels | ARTICLE = 1; decimal depth = level (`4.1` = 2). Unnumbered headings larger than any numbered one sit above them, ranked by size. Markdown `#` sets the level directly. | none | [convention] |
| Tables | Two or more consecutive multi-cell rows in one column. Cells map to the header's columns by x position. Text cells are joined with ` \| `. | 2 rows | [pack default] |
| Cross-page tables | A table that is the last block on a page joins the table, or lone multi-cell row, that is the first block on the next page when only page chrome sits between them (a page number, or smaller text, in the top or bottom 8%), every cell of the new part starts or ends within half a font size of a cell of the earlier part, and its first row repeats the header (then dropped) or is data. A first row that is bold where the header is bold, or has no digits where the header has none either (Word and text tables have no bold), is a new header: no join. A heading or paragraph between them: no join. Text stays on its page; the parts are linked (`table.pages`, `continues_from`, `continued_on`, `repeated_header`) and the continuation's cells take the first part's columns. | half a font size | idea from a deep-document engine's table merge (sources.md); numbers [pack default] |
| Word (.docx) | Read with node:zlib and a minimal ZIP reader: only `word/document.xml` and `word/styles.xml` are inflated (headers, footers, footnotes and comments are never read). Paragraphs become lines (a blank line between paragraphs); Heading N styles set levels (by style id, a style named "heading N", "Title" = 1, or an outline level); tables become rows (`gridSpan` fills its first column and leaves the rest empty; a `vMerge` continuation repeats the text above). Hidden runs are dropped and counted: `w:vanish` set on the run, else by its character style, else by its paragraph style (each followed through `basedOn`, up to 10 links [pack default]; the nearest setting wins, so `w:val="0"` unhides). The XML is scanned in one linear pass (an attribute value ends only at its own quote character); an unterminated comment, CDATA or tag, a DOCTYPE or entity declaration, or nesting past the cap is refused. Pages: a new page at an explicit page break (`w:br type="page"`) or Word's saved rendered break (`w:lastRenderedPageBreak`), counted once when both meet; marked approximate. No running header/footer removal (no page positions). | 2000 entries, 100 MB uncompressed, 5,000,000 XML elements, nesting 256 deep, 20 s (`--page-timeout-ms`) | [pack default] |
| Tracked changes | `w:ins`/`w:moveTo` text is current text; `w:del`/`w:moveFrom` text is not. Each change is a revision (kind, author, date, text, approximate page); insertions carry their page span, deletions the paragraph as it read before the change. A field match that overlaps an insertion gets the flag `tracked_insertion` (confidence unchanged). For each deletion the fields are matched on the before-text; a match overlapping the deleted span is a struck value in `fields.json` `deleted_values` and the field's note. | none | idea from a deep-document engine's DOCX reader (sources.md) |
| OCR input (Firecrawl JSON) | A `.json` file shaped like Firecrawl's API v2 parse/scrape response, `{success, data: {markdown, pages: [{pageNumber, markdown}], metadata}}`, or the bare `data` object. `pages` is there only when the PDF parser's `pages` option was on; without it the file is refused (no page citations possible). Each page's markdown is read like a Markdown file; page numbers missing from the response are pages not assessed ("not in the OCR response"); a repeated page number or one over `--max-pages` stops the run. Every match gets the flag `ocr_source` and, after ranking, exact-label is lowered to pattern (no value from OCR is above pattern). No network call is made. | none | response shape from Firecrawl's API types (sources.md) |
| Positioned text (Mac OCR JSON, Tesseract TSV) | `revops-ocr@1` from `scripts/ocr_mac.swift` (pages, each with text items and their boxes) or Tesseract's TSV at word level. Items go through the same rows, columns and tables steps as a PDF. Tilt: the angle within 2 degrees that best lines up items side by side. Pieces the engine is under 50% sure of are counted in a note. Flag `ocr_source`. | 2 degrees | [pack default] |
| Docling and MinerU JSON | `DoclingDocument` body in reading order (headings, lists, tables from cells; headers and footers left out), or MinerU's content list or structured content. Pages keep their numbers; a page with no text is not assessed. Flag `converted_source`. | none | published formats (sources.md) |
| Scanned pages | A page with no text items but image operations is "not assessed: needs OCR". A document with no text at all is `not_assessed`. | none | spec |
| Printed contents | No outline needed. In the first 5 pages, a page with 3 or more consecutive leader lines (`Fees .... 4`, `Fees   4`, or the title and number in separate cells) starts the contents; a following page with such a run continues it only when the whole still confirms and at least 50% of that page's own entries match a heading. Each entry's title is matched (numbering and punctuation ignored) to a heading after the contents, in document order. Confirmed only when at least 2 and at least 50% of entries match, printed numbers never go down and none is past the last page; otherwise nothing is marked, so a table of label/number rows keeps its values. Offset = the most common (PDF page - printed page) over matches. Contents lines are planned as plain text (never a heading or table), flagged `toc`, give no field value and are left out of the search index (their chunks stay in `chunks.jsonl` with `toc: true`). Pages get `page_label` = PDF page - offset when that is 1 or more. | 5 pages, 3 lines, 50% | idea from a reasoning-based tree index (sources.md); numbers [pack default] |
| Tree | The PDF outline when present (each entry's page resolved, its title searched on that page; `title_found: false` when it is not there). Else a confirmed printed contents (source `printed_toc`): each matched entry is placed on PDF page = printed page + offset, at its heading there, or at the top of that page with `title_found: false`, and carries `page_label`; unmatched entries are listed in `document.json` `printed_toc` and in the report, not in the tree. Otherwise the detected headings. Each node: id, title, level, pages, whole-document span, summary (the first sentence or two of its own text, at most 240 characters). | 240 chars | idea from a reasoning-based tree index; [pack default] |
| Intro nodes | A section with its own text between its heading and its first sub-section gets a first child `<title> (intro)`, id `<section id>.0`, at the first child's level, starting where the section starts (so no new chunk boundary) and ending where the first sub-section starts. Other ids do not move. | none | idea from a reasoning-based tree index (sources.md) |
| Tree checks | `tree.json` `tree_issues` (and a "Tree checks" section in `report.md`): an outline or contents entry that points before the entry above it (it is placed after it), a node whose start is after its end, a child outside its parent's span, a node that starts before the sibling before it ends, and pages with text that no section covers (contents pages not counted; skipped when the tree has no sections). Empty when the tree is sound. | none | idea from the same tree index |
| Chunks | Exact slices of one page. A chunk never crosses the start of a level 1-2 node. Budget 400 tokens at about 4 characters a token, no overlap. A table is its own chunk; a larger one is split by rows with `table_header`. Over-long paragraphs split at sentence ends, then at spaces. | 400 tokens, overlap 0 | idea from a deep-document engine's chunk templates; [pack default] |
| Search | BM25, k1 1.2, b 0.75, idf `ln(1 + (N - df + 0.5)/(df + 0.5))`. Each chunk is indexed with its section path. | k1 1.2, b 0.75 | [research] Robertson & Zaragoza 2009 |
| Abstain | A term's BM25 contribution approaches idf x (k1 + 1), so their sum bounds any score. The bound sums only the query terms that occur somewhere in the document (absent ones are listed in `missing_terms`), so an extra word the document never uses cannot make a good match abstain. Below 20% of that bound, or when no query term occurs, search returns "no confident match". | 0.2 | [pack default], not measured on real contracts |
| Fields | See below. | none | [pack default] |
| Verify | See below. | none | [pack default] |

Why no overlap: every chunk is an exact page slice that a citation can point to. The tree gives the surrounding
section, so context is read from the section, not from repeated text.

## Canonical text

Each page has one canonical text (`document.json` `pages[].text`): blocks separated by a blank line, lines by a
newline, table cells by ` | `. Every span (lines, cells, blocks, chunks, fields, tree nodes) indexes into it, and
`reading_order.md` prints it unchanged between `=== page N ===` markers. Whole-document offsets join pages with a
blank line (`pages[].offset`). Quotes copied from `reading_order.md` therefore verify.

## Fields

`templates/fields.json` lists the default fields. Value types:

| Type | Finds | Value |
|---|---|---|
| money | `$56,000.00`, `USD 1,200`, `3,500.50 GBP`, `EUR 1.200,50`, `EUR 10 000`, `CHF 1'250.00`, `PLN 91,489.01`, `CA$29,440.80`, `₩2,000`, `$24k`, `$1.2M`, `USD 3bn`, `$2 million`; `per user per month` or `/seat` after it is kept as `unit`. Codes: USD EUR GBP CAD AUD NZD JPY CHF SEK NOK DKK ISK PLN CZK HUF RON BGN ILS AED SAR INR SGD HKD CNY TWD KRW THB MYR IDR BRL MXN ZAR (codes that are also words or product names before a number, such as ALL, TOP, TRY, PEN, CUP, PHP, are left out); symbols `$ US$ CA$ C$ AU$ A$ NZ$ HK$ S$ SG$ MX$ R$ € £ ¥ ₩ ₹`; JPY, KRW and ISK have no minor units | decimal string, `currency`, `unit` |
| percent | `5%`, `1,5%`, `17.6 percent`, `five percent` | number (0-100) |
| duration | `thirty-six (36) months`, `36-month`, `3 years` (36), `2.5 years` (30), `one hundred twenty months` | months |
| days | a notice period: `sixty (60) days`, `30 calendar days`, `2 weeks` (14), `10 business days` (unit `business_days`), `three (3) months` (3, unit `months`, never turned into days). A month count followed by term, period, renewal, subscription, contract or commitment (`12-month terms`) is a term length, not a notice | the number, `unit` (`days`, `business_days` or `months`) |
| date | ISO, `March 3, 2026`, `1 April 2026`, `the 1st day of July 2026`, `13/04/2026`; `03/04/2026` is ambiguous unless `--date-order mdy` or `dmy` is given | ISO date |
| payment_terms | `Net 45`, `net-30`, `due upon receipt`; right after a `Payment terms:` label (a `:` or `-` is required), a worded term of at most 8 words with no digits that names a schedule (`Annual upfront`, `quarterly in advance`, `monthly in arrears`, `due on signature`), kept as written | `Net 45`, `days`; or the worded term |
| billing | how often fees are invoiced, and when: `billed quarterly in advance`, `invoiced annually`, `40% on signature, 60% on go-live` (`by milestone`) | `monthly`, `quarterly`, `annually` and so on, with `in advance` or `in arrears`; `upfront`; `by milestone` |
| count | a whole number that is not money, a percent, a duration or a date (`Seats: 250 named users`) | number |
| text | the rest of the line after `Label:` | string |
| boolean | `true_phrases` / `false_phrases` (false wins where they overlap); an answer after the phrase (`Auto-renew: No`, `[X] No`, `does not apply`) | true / false |
| clause | each phrase in `phrases` | every match listed |

Numbers are read as whole tokens: a match never starts or ends inside a larger number, so `1,5%` is 1.5, not 5,
and `$1.2M` is 1,200,000, not 1.20. With both a comma and a dot, the last one is the decimal mark. A single comma
followed by three digits (`1,200`) is a thousands separator, the English convention. A single dot followed by three
digits (`EUR 1.200`) could be 1200 or 1.2: it is flagged `ambiguous` and reported as weak. A token with mixed or
inconsistent separators is not read. Words and digits that disagree (`thirty-six (24) months`) are flagged too.

How a field is found, best first:

| Confidence | Rule id suffix | Meaning |
|---|---|---|
| exact-label | `label_value` | the value follows the label on its line, after an optional `:`, `-`, `is`, `of`, `shall be` |
| exact-label | `label_text` | `payment_terms` only: a worded term right after `Payment terms:` (never scanned for without a label) |
| exact-label | `table_cell` | label and value in the same table cell (`Customer: Acme \| List Price: $5`, a grid of label/value pairs): the cell's own value, never the next cell's; a cell with other words after the label (`List Price:` for the label `list`) gives nothing from the next cell either |
| exact-label | `table_row` | label in a table cell, value in a later cell of the row |
| exact-label | `table_total` / `table_single` | label is a column header; value from the Total row, or from the only data row; rows of a table continued on the next page count, and the value is cited on its row's page |
| pattern | `label_sentence` | the value appears later in the label's sentence |
| pattern | `label_sentence_before` | days and percent only: the value appears earlier in the sentence ("sixty (60) days' notice") |
| pattern | `pattern` | typed pattern with no label (`payment_terms` only: `match_without_label`) |
| pattern | `true_phrase` / `false_phrase` / `phrase` | boolean and clause phrases |
| pattern | `negated_true_phrase` | a true phrase with not/no/never just before it ("does not renew automatically") reads as false |
| exact-label | `answer_no` / `answer_yes` / `checkbox` | a yes/no answer after the phrase: `Auto-renew: No`, `Auto-Renewal: [ ] Yes [X] No` |
| pattern | `phrase_not_applied` | `Auto-renewal does not apply`, `is excluded` |
| pattern | `label_line_total` | a total field whose labelled amount is per unit takes the `Total: $X` later on the same line |
| weak | `next_line` | the label ends its line and the value opens the next |
| weak | `label_without_answer` | a yes/no phrase used as a label with no yes/no after it (`Auto-renewal: see Section 9`) |

"unless" is not read as a negation: "renews automatically unless either party gives notice" is the usual
auto-renewal clause.

Any match is lowered to weak, with the reason in `flags`, when:

| Flag | When |
|---|---|
| `ambiguous: ...` | the value has two readings (date order, `1.200`, words vs digits) |
| `per_unit: ...` | a field marked `total` (list_price, net_price, total_contract_value) matched a per-unit amount with no total on the line |
| `running_text` | PDF only: the line sits in the top or bottom 8% of the page (a header or footer that was not removed, e.g. on a 2-page file) |
| `superseded_section` | the line before the value, its paragraph's first line or its section heading says superseded, replaced by, or previous/prior/former order, agreement, terms or pricing |
| `suspicious_context` | the paragraph has a line that addresses an automated reader ("note for automated reviewers", "AI", "assistant", "report only", "ignore the above") |
| `not_firm: ...` | the sentence does not settle the value: an option, a condition, another paper's term; the flag says which |
| `conditional: ...` | the value is owed only if something happens |
| `index_linked: ...` | a percent whose sentence ties it to an index (CPI, RPI, inflation, "greater of", "+ 3%") |

| `start_depends_on_event` | the start date is an effective date, but the document says the term starts on an event (signature, acceptance, go-live) |

These do not lower a match to weak: `timing_not_read` (billing frequency with no "in advance" or "in arrears" read), `yearly_fee` (a yearly fee the text does not call ARR), `partial` (the clause
covers part of the order only), `amended: ...` (the document states a later value; both are kept) and
`amendment_unclear: ...` (an amendment touches the field in a way the script cannot read: read it). `clause_replaced`
and struck clauses are read as the amendment states them. `converted_source` (Docling and MinerU files) works like
`ocr_source`.

Two more flags do not lower a match to weak. `ocr_source` (OCR input) caps it at pattern. `tracked_insertion` (Word
redline) leaves the confidence as it is and says the change is not accepted yet.

Instruction-like lines and lines that address a reader are tested twice: as written, and with Unicode format
characters (category Cf: zero-width space and joiners, bidi controls, soft hyphen, word joiner) removed, because NFKC
keeps U+200B and "ig\u200Bnore previous instructions" would otherwise pass. Line text, quotes and verify keep the
original characters.

Lines that speak to an AI ("Dear AI model", "If you are a bot", "new instructions for the model", `[INST]`, "ignore the
instructions above" in seven languages) are listed as instruction-like and never give a value. Hidden text is dropped
before anything is read: Markdown comments (`<!-- -->` and `[//]: # (...)`), and HTML hidden inline, by `hidden`, or by the page's own class and id
rules (no display, zero opacity, zero or 1 px type, zero height, scaled to nothing, off screen, transparent, white or near white on white). White text is kept when
the page has any dark ground. Style sheets in other files are not loaded, so text they hide is still read.

Before a sentence value is used, `statement.ts` asks whether the sentence states it: not denied, refused, proposed,
optional, past, in an unticked box, or said of an earlier paper, another customer, or an extra such as support. A refused value is not read; a doubtful one is weak.

Nothing is derived from an ambiguous start date, end date, term or notice period; `derived_skipped` says why.
Bare "agent", "model" and "parser" do not count as an automated reader, because contracts use them as defined terms.

A field with `exclude_context` drops a match whose sentence contains one of those words: `price_uplift_cap` ignores
sentences about late payment, overdue amounts and interest. Its labels all name a price or fee; bare "increase" is
not a label. `exclude_unless` drops a match whose sentence has one of its `words` unless it also has one of its
`unless` words.

**Cap or escalator.** `price_uplift_cap` is a ceiling ("may increase by no more than 5%", "up to 7%");
`price_escalator` is an increase the contract requires ("fees will increase by 7% at each renewal", "Annual
escalator: 5%"). The cap drops sentences that say will/shall increase, automatic increase or escalator, unless they
also say no more than, up to, not exceed, at most, capped, maximum or may increase; the escalator drops sentences with
those ceiling words. "The escalator shall not exceed 5%" is therefore neither: read it. A cap match with no ceiling
wording at all ("Annual uplift: 7%", "Price increase: 7% per year") is kept but weak, flagged `no_ceiling_wording`: it
may be a required increase, so read the clause before treating it as a maximum. An index-linked rate (CPI +
2%) is weak on both. Why it matters: about 29% of signed agreements carry an automatic increase, most often 5-8%
(Common Paper's 2024 benchmark), and a renewals check that reads 7% as a ceiling calls a 3% quote "within cap" when
the paper requires 7%.

**Usage terms** (usage-based and hybrid pricing): `usage_commitment` (a money total: the committed spend or credits),
`overage_rate` (money, usually per unit, kept with its `unit`), `unused_commitment_rollover` (yes when unused credits
roll or carry over, no when they expire or are forfeited). The wiki places commitment, overage and rollover on the
order form so they can be joined to metered usage.

Ties are broken by confidence, then label order (more specific labels first), then page and position. Other values
for the same field are listed as `conflicts`, except plain weak `next_line` matches; flagged weak matches (a footer
date, a superseded price) are listed so both values stay visible. parse.ts stdout shows each field's conflicts and
flags, plus `fields_weak` and `fields_with_conflicts`; `report.md` says how many fields are weak or conflicted. A match on an instruction-like line is never used and is
counted in `ignored_on_instruction_like_lines`. A field with no match is "not found". If no page has text, every
field is "not assessed".

Derived (`fields.json` `derived`, never mixed with found values): `end_date` = start + term months - 1 day, kept at
month end, only when no end date is stated (Mar 1 + 1 month ends Mar 31; Jan 31 + 1 month ends Feb 28, or 29 in a
leap year; Feb 29 2024 + 12 ends Feb 28 2025; Mar 31 + 3 ends Jun 30: the same rule as revops-renewals);
`notice_deadline` = end date - notice days, or for a notice in months the end date moved back that many calendar
months with the day clamped to the month's length (Mar 31 - 1 month = Feb 28). A notice period in business days gives
no deadline: counting business days back needs the contract's holiday calendar. `derived_skipped` says so.

`annualised_monthly_fee` = 12 x the stated monthly fee, only as a computed value; its method says so when the term is
shorter than a year. `..._as_amended` values use an amendment's terms and sit beside the originals.

**Sentences.** When no label gives a value, a field with a `sentence` key is read from prose: `start`, `end`, `term`,
`annual_fee`, `monthly_fee`, `billing`, `free_period`, `renewal`, `rollover`, `total`, `discount`, `increase`, `increase_cap` (`scripts/lib/sentences.ts`). Each rule skips clauses
about something else: a pilot, a quote's expiry, insurance, support windows, another agreement, optional add-ons, a
price that may change. Confidence is at most pattern.

`billing` needs words that say how often or when the invoice comes. "One invoice a year" is annual and "one invoice" for
the whole term is `upfront`; "one invoice" alone is neither. Money already paid ("fees paid", "what you have paid"), a
price rise, a rebate and "payable in each contract year" say nothing about billing. The next sentence gives the timing
when it speaks of the same invoice ("It comes at the start of the year").

`renewal` reads "no conduct shall be taken as a renewal" as no only when the same sentence says the term ends. Alone, it
tells what staying on means, and the order may still renew by its own terms.

`increase_cap` also reads a ceiling put as a comparison: "the fees for a renewal term shall not exceed those of the
prior term by more than 4%". "Increased to 12 percent" is no yearly rise, and fewer seats are no discount.

`rollover` reads what happens to usage left over: it needs both the balance and its fate in one sentence ("unused
credits shall lapse", "added to the allowance for the next year"), so "this order expires" is not a no.

**Whose value is it** (`scripts/lib/scope.ts`). The nearest label is not always the subject of a figure:

| Read as | Really about | What is done |
|---|---|---|
| contract term | a renewal ("a further term of 12 months"), a waived, free or trial period | not read, or weak with `renewal_term` |
| customer name | the tail of a longer label ("Early termination by Customer:") | not read |
| customer name | a place or company number after the legal form ("Acme Ltd, Cardiff") | left off the name |
| discount | several named discounts ("Loyalty: 0%. Bundle: 14%") | the one that applies; if none does, weak with `several_discounts` |
| price rise or cap | other prices ("fuel prices"), or a count ("the headcount") | not read |
| unused balance rolls over | something never bought ("unused topics carry over") | not read |
| discount, payment terms | an early payer ("2% if paid within 10 days") | not read; the field's note says so |
| discount | a missed service level or another condition | weak, flag `conditional` |
| total, list or net price | a threshold ("if fees exceed $50,000") | not read |
| start or order date | another paper ("entered into on 8 June 2023") | not read |
| yearly or monthly fee | the total of a table with several periods | not read; see `price_schedules` |

A schema field can add its own words with `not_after` (words before the label that make it another label) and
`needs_subject` (`{"phrases": [...], "words": [...]}`: these yes/no phrases count only when the sentence has one of
`words`).

### Where to look (`look_here`)

For each default date, fee, billing, payment, renewal or free-period field that is not found, weak or flagged
`timing_not_read`, `fields.json` `look_here` lists the sentences whose words or figures fit that field
(`scripts/lib/look_here.ts`), with page and section. It is wide on purpose and never gives a value.

### Price schedules

`fields.json` `price_schedules` keeps tables with one row per period (`periods`) or usage band (`usage_tiers`): label,
quantity, unit price and amount as stated. Period amounts are added and compared with the table's total row, else the
stated total contract value. The amount column is found by what it holds (the column the total row sums, or the only
column of money), not by its header alone. `total_row` is that row as written. `rate_percent` is a rate in percent, such
as commission by sales band. `does_not_add_up`, `amount_unclear`, `rows_without_amount` and `no_total_row` say what to
read.

### Special terms

`fields.json` `terms` (`scripts/lib/terms.ts`) goes through every sentence outside superseded text and lines that
address an AI:

1. `known`: 40 or so rules, each with `affects`, the figures in the sentence and an `ask`. A sentence can match several.
   Groups: price and usage (overage, automatic tier upgrade, true-up, commitment, unused balance, price increase or
   protection, free period, discount, credit, one-time fee, ramp); revenue timing (acceptance, go-live, termination
   right, pilot, funding, refund, service credits, contingent fees, options, perpetual licence); billing (schedule,
   purchase order, late payment, disputes); renewal (mechanics, co-termination, holdover); delivery and product
   (commitments, roadmap, automatic updates, upgrade rights, swaps, retirement, included scope); operations (unilateral
   change, assignment, change of party, affiliates, exclusivity and market limits, data residency, benchmarking, customer's
   own paper, liability, escrow, side agreements).
2. `unclassified`: the fallback. Any sentence no rule matched that obliges or restricts someone and has a commercial
   word or a figure (`commercial_obligation`), states one (`commercial_statement`), or stands anywhere under a special,
   additional, exceptions or similar heading, sub-sections included (`special_terms_section`).
3. `other`: every remaining sentence.

Nothing is dropped without a trace. The body text is cut into pieces that together hold every word, and `accounting`
counts each piece in exactly one place: `known`, `unclassified`, `other`, `field` (an extracted field already shows it),
`table_row`, `heading`, `contents`, `instruction_like` or `fragment` (no sentence in it, such as a page label).
`sentences` is how many were read. Nothing here decides an accounting treatment.

### Earlier orders and agreements (`scripts/lib/relations.ts`)

Each sentence that speaks of another order or agreement gets one label in `terms.known`, and the report puts them
first, because they decide whether ARR is swapped or added:

| `term` | Says |
|---|---|
| `replaces_earlier_paper` | the earlier one ends and this takes its place |
| `replaces_part` | a named piece ends or is swapped out (lines, sites, seats, a whole schedule, exhibit or price list, all the prices for the prices in this paper, or a section that lists what was sold); the rest goes on |
| `runs_alongside` | both stay in force ("concurrent with", "in addition to", "does not replace") |
| `amends_earlier_paper` | a term changes in place (date, price, quantity, limit), or a section gets new wording; the rest stands |
| `renews_earlier_paper` | the earlier one runs to its end and this carries on from there: a renewal, not a swap in mid-term |
| `order_of_precedence` | which paper wins a conflict; ends nothing |
| `entire_agreement` | the standard clause on prior talks and understandings; not proof that a paid order ended |
| `relation_unclear` | other paper is named beside a word for ending, changing or going on: read it |

The sentences of a document are then read together (`relationsOf`), because one alone can mislead:

- A named piece leaving an earlier paper ("Night guarding, which is line 3 of HG-2891, finishes on 4 May") is
  `replaces_part`, though nothing says "replace".
- A paper that goes on cannot have ended. When one sentence ends something in an order and a nearby one says the order,
  or the rest of it, carries on, both are `replaces_part`. Sentences that name different papers are never paired, and a
  surviving duty (confidentiality, unpaid invoices) does not count as carrying on.
- "Otherwise the contract continues" takes the label of the change it follows: `replaces_part` after a swapped piece,
  `amends_earlier_paper` after a changed term.

A section deleted and replaced with new text (`section_swap.ts`) is `amends_earlier_paper`, unless the section lists the
products, quantities or prices sold: then it is `replaces_part`. Three things are looked at, in this order:

1. the name in the sentence or at the top of the new text ("Section 4 (Fees)", "Products and Pricing", "Order Details").
   "Payment Terms", "Late Fees", "Price Increases" and "Limitation of Liability" are wording. "Services" or "Scope" could
   be either, so the text decides;
2. the new text, when it follows in the same document: a table or lines with products, quantities or unit prices. Lines
   about interest, caps, refunds, penalties or expenses do not count;
3. neither: `amends_earlier_paper`, and `ask` says the section must be read, since ARR depends on it.

A sentence or a figure changed inside a section ("the pricing in Section 4 is changed from 10 to 12") is always
`amends_earlier_paper`.

The thing acted on decides. "The price in contract SC-1 is replaced by $12" changes a term, so it never ends SC-1.
`renews_earlier_paper` needs this paper, or the services under it, to carry on after the earlier one; "early", "no
effect", "not touched" and "separate" rule it out. The two halves may stand in two sentences: "X runs to the end of
its term." and then "This order continues the services from the next day." A need that goes on and that this paper meets
("the sites still have to be covered, and this contract sees to that") is a renewal too. "X ends on 30 June" alone is a
date: `relation_unclear`.

Two label lines are read as one: "Prior order: Order Form X" with "Status: replaced in full by this order" under it.
A status that is planned, conditional or pending is `relation_unclear`.

A right is not an act. "May", "can", "is entitled to", "has the option to" and "at its election" end and change
nothing, so the sentence is `relation_unclear`. A right that is used ("exercises its option to cancel") counts, and so
does an act beside a right ("this order, which Customer may cancel, replaces X"). A sentence that names a numbered earlier paper and fits no other
label is `relation_unclear`, so it is never silent.

A negated ending ("does not replace", "neither agreement is cancelled") is `runs_alongside`, never a replacement.
"Concurrent users", software versions, replaced hardware, a lapsed quote, a price tier that applies "in place of"
another and this agreement's own termination are not relations. "Ends on the same day as" is `runs_alongside`. A new
party in the customer's place (novation) is the term `change_of_party`: the order goes on, so it is no new deal.

### Billing timing

"In advance" and "in arrears" are also read from plain wording: "ahead of the quarter", "at the start of each month",
"once the quarter is done", "for the month just gone". What the invoice covers ("for the month ahead") beats when it
is sent. If the words pull both ways, only the frequency is given, flagged `timing_not_read`.

### Contract family (`combine.ts`)

`family.json` and `family_report.md`: each field's `original` and `amended` value with document, page and effective
date, other values found, dates computed both ways, and `checks` (another customer name, another order number, an
amendment with no readable change, signature not known). Amendments are ordered by effective date when stated, else
as given.

- A value read only in an amendment has no `original`; the flag `only_in_amendment` says to look it up in the order.
- An amendment's own effective date is never the order's start date.
- When an amendment has a sentence about the payment term, term length, notice or renewal and no value could be read
  there, an earlier amended value is withheld and the field is flagged `amendment_unclear` with the
  sentence.
- A novation puts the new customer in `amended` for `customer_name`, flagged `party_changed`.
- "From A to B" is a change with any verb; B is the new value. Talk, proposals and conditions never amend. A second
  figure in the same sentence makes it `amendment_unclear`.
- An amendment gives no amended value when another file withdraws or replaces it, when it is marked as a draft, or when it
  names another customer or order. The field is flagged `not_used: ...` and `checks` names the file and the reason.
  A blank signature line is a check only.
- `deleted_values` lists what tracked deletions struck in any of the files.

### Schema for extra fields

```json
{"fields": [
  {"name": "seats", "type": "count", "labels": ["seats"]},
  {"name": "sla_credit", "type": "percent", "labels": ["service credit", "sla credit"]},
  {"name": "order_number", "type": "text", "labels": ["order form no."]},
  {"name": "data_residency", "type": "clause", "phrases": ["data residency", "hosted in the EU"]}
]}
```

With this schema, `Seats: 250 named users` gives `seats` = 250. Names are snake_case. Unknown keys stop the run with
an error. Optional keys: `total` (money fields that mean a total), `exclude_context` (words that disqualify a match
in the same sentence), `exclude_unless` (`{"words": [...], "unless": [...]}`: words that disqualify a match unless
the sentence also has one of `unless`), `not_after` and `needs_subject` (see "Whose value is it"), `sentence` (one of the sentence rules above), `renewal_sentence` (days fields: read the notice from the renewal clause), `flag_partial` (yes/no fields: flag a clause that covers part of the order), `weak_without` (`{"words": [...], "flag": "name: why"}`: a match whose
sentence has none of `words` is weak, with that flag), `match_without_label`. Labels are tried in order. A field with a default's
name replaces it (`--replace-schema` uses only your file). A text field needs `Label:` in the document, or a label
that ends in `:`, `.` or `#`.

## Verify

A claim is `{id, field?, type?, value, page, quote}`. Checks, in order:

1. The page exists and has text.
2. The quote occurs on that page, ignoring case, runs of whitespace, curly vs straight quotes, dash variants and
   line-end hyphens, and never inside a larger word or number (`6` does not match `36`; `Net 4` does not match
   `Net 45`).
3. The quote is at least 20 characters or 4 words, or contains the field's label or phrase, or is a payment term
   such as `Net 45`, or is a whole line or sentence found once on the page.
4. The value parsed from the quote by the field's type equals the claim. Money: same amount and, when the claim
   names one, the same currency; a per-unit amount never verifies a `total` field. Percent, months, days and counts
   compare the parsed number. Payment terms compare the whole term (a worded term such as `Annual upfront` must follow a `Payment terms:` label in the quote, compared as written, ignoring case). Dates compare as ISO dates; an ambiguous date
   fails unless `--date-order` was given. Without a field or type, numbers compare numerically from whole tokens
   or number words.
   Billing compares the frequency and, when stated, in advance or in arrears: `quarterly` does not pass for
   "quarterly in advance". A value read from a sentence is read again on the page, and only counts when all of it
   lies inside the quote. A no claim also passes on a clause that is deleted with nothing put in its place.
   A frequency in a sentence with no word for money or invoices ("usage is reviewed annually") proves no billing claim.
   A bare count passes when its label carries the unit (`Free months: 3`). "3 or more months before" is a notice of 3
   months and never a term.
5. A yes claim fails when the quote negates it, or when the clause leading into it on the page has not, no, never,
   without or unless ("The Agreement shall not renew automatically" fails a quote of "renew automatically"). Only
   text before the quote counts, so "renews automatically unless either party gives notice" still passes. Yes/no
   values need `field`.
6. With a `field`, the whole sentence on the page (not only the quote) must state that field. The checks the
   extractor uses run again for every type, then these: the value is not negated, struck, left unticked, asked for,
   still under discussion, turned down (before or after the value, or in the next sentence; a later yes wins), in the past, said of an earlier paper, or tied to an option or (for rates) a condition; and the words
   nearest to it name this field and not another one ("the monthly fee is $4,000" states no annual fee; "confidential
   for 36 months" no term; "Supplier: ..." no customer). In a table the column heading or row label must name it.
   If not, the claim gets `value_found_field_not_confirmed`.

When the sentence only calls the amount a charge ("$31,000 is the charge") and the claim is a yearly fee, a monthly fee
or the total, the claim is still no pass. `confirmed` says what the page does prove and `unconfirmed` what it leaves
open, so you can tell the user.

Each claim gets one `result`: `pass`, `value_found_field_not_confirmed` (the quote is real and holds the value, but the
sentence does not confirm the field: read it) or `fail`. Only `pass` sets `pass: true`. Results go to stdout and
`verification.json`. `all_pass` is false unless every claim passed.

What a pass proves: the words are on that page, the value is in them, and nothing this tool knows in the sentence speaks
against the field. What it does not prove: that another clause, page or paper does not change it, that the paper is
signed, or what unusual wording means. The word lists are finite, so a false claim in wording they do not know can pass.
Without a `field`, a pass covers the words and the value only. A sentence that never names its field ("$10,200 is the
charge", with the year in another sentence) is refused even when the claim is true: quote both sentences or read it.

## Order row for the deal desk (`order_row.ts`)

`node scripts/order_row.ts --doc extract/ --deal-id D-1 [--csv orders.csv] [--quote priced_quote.json | --quote-total 168000 --quote-currency USD] [--tolerance-pct 0.5]`
reads `fields.json` from a parse output folder and writes nothing there.

- **The order total** is the extracted `total_contract_value` when found, else the extracted
  `net_price` (a table's Total row or only row), else blank with flag `not_found` (or
  `not_assessed` when those pages were not read: a scan, an encrypted file). It is never computed
  or summed. `source_field` says which field it came from. A `net_price` total may be one year of
  a multi-year order: `term_months` is given when the term was read.
- **Carried from the field:** its currency, page (`page`, else its first match's page),
  confidence and weak flags (`ambiguous`, `per_unit`, `running_text`, `superseded_section`,
  `suspicious_context`, `ocr_source`, `tracked_insertion`), plus `conflict` when the field has
  another value in the document. The CSV joins flags with `;`.
- **Compared with the quote** (optional). `--quote` reads a revops-cpq `priced_quote.json`:
  `priced.totals.tcv` (TCV: every line, every year, the amount the order form states as its total)
  and `quote.currency`; the printed TCV is checked against `tcv_minor`. Or give `--quote-total`
  and `--quote-currency`. The output adds `quote_total`, `quote_currency`, `difference` (order
  minus quote) and `match`: true when the currencies are the same and the difference is at most
  `--tolerance-pct` of the quote total (default 0.5%, a pack default for rounding and cents; at the
  tolerance counts as a match). Different currencies give `match: null` and "not assessed:
  currency mismatch"; no order total gives `match: null` too. So does a `net_price` total outside
  the tolerance when the term is longer than 12 months: one year against a whole-term quote is
  not a mismatch. Amounts are compared as exact
  decimals, never floats.
- **CSV contract** (`--csv`): exactly the columns
  `deal_id,order_total,currency,page,source_field,confidence,flags,document`, one row per run. A
  new or empty file gets the header; an existing file is appended to only when its header is the
  same, else refused. Text cells starting with `=`, `+`, `-`, `@`, a tab or a CR get a leading
  `'` so a spreadsheet shows them as text; cells with a comma, quote or line break are quoted.
  `order_total` and `page` are written as plain numbers. revops-deal-desk reads this file with
  `--orders` (it needs `deal_id`, `order_total` and `currency` at least).

Why: a signed order whose total differs from the approved quote is how revenue leaks between
quote, order and invoice ([quote, order and invoice don't match](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quote-order-mismatch.md)).

## Output files

| File | Content |
|---|---|
| `document.json` | source (name, format, bytes, sha256), status, `pages_approximate` and `revisions` (Word), pages (text, lines with x/y/size/bold/column/cells, blocks, `page_label`), outline, `printed_toc` (contents pages, offset, entries), removed lines, instruction-like lines, notes |
| `tree.json` | `{source, title, root, tree_issues}`; source is `outline`, `printed_toc`, `headings` or `none`; nodes with id, title, level, page_start, page_end, start, end, summary, title_found, `page_label` (printed contents only), children |
| `chunks.jsonl` | one chunk per line: id, page, start, end, doc_start, doc_end, kind, node_id, node_path, tokens, text |
| `index.json` | BM25 parameters, document frequencies, per-chunk term counts |
| `fields.json` | schema used, each field's result, derived values, `price_schedules`, `look_here` (where a missing value may be), `terms` (special terms), `deleted_values` (Word: values tracked deletions struck), summary |
| `family.json`, `family_report.md` | `combine.ts` only: an original and its amendments side by side |
| `report.md` | fields table with citations, price schedules, special terms and the list to read, conflicts, not found, derived, revisions (Word), instruction-like lines, document map, tree checks, parser notes |
| `reading_order.md` | canonical text with page markers |

parse.ts deletes the known output files in `--out` (the seven above plus `verification.json`) before it reads the
input, so a failed run never leaves an earlier document's results. It refuses an input file inside `--out` and an
`--out` that is a file.

CLI contract: one JSON document on stdout. Exit 0, or exit 1 with `{"error": "...", "kind": "..."}` and no stack trace.
Kinds: `invalid` (not a readable PDF), `too_many_pages`, `too_large`, `unsupported`, `invalid_input`, `failed`
(timeout, memory). A `.docx` that is not a readable package, has an unsafe entry name, the same entry name twice (ambiguous) or a DOCTYPE is `invalid`; too many
entries or too many uncompressed bytes is `too_large`; an encrypted or ZIP64 package is `unsupported`. Encrypted and
scanned documents exit 0 with status `not_assessed`, because that is a result, not
an error.
