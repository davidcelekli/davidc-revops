# Sources behind the methods and defaults

Read on 2026-12-06.

| Topic | What it supports | Source |
|---|---|---|
| BM25 scoring | k1 1.2, b 0.75; the non-negative idf; saturation of a term's contribution at idf x (k1 + 1), which bounds the score used for abstention [research] | Robertson, S. & Zaragoza, H. (2009), "The Probabilistic Relevance Framework: BM25 and Beyond", Foundations and Trends in Information Retrieval 3(4): https://doi.org/10.1561/1500000019 |
| PDF text layer | text items with a transform (x, y), width, height and font; document outline; destinations resolved to pages [vendor docs] | pdf.js API: https://mozilla.github.io/pdf.js/api/ |
| PDF structure | page tree, outline (bookmarks), encryption dictionary [convention] | ISO 32000-1 (PDF 1.7), sections 7.6, 7.7 and 12.3: https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/PDF32000_2008.pdf |
| Payment terms "Net N" | invoice due N days after the invoice date [convention] | common trade usage |
| Notice and renewal fields | auto-renewal, non-renewal notice and uplift caps are the terms renewals and deal desk track; they match the pack's deal-desk checks [practitioner] | see `../../revops-deal-desk/references/sources.md` |
| Thresholds in the layout and extraction steps | row and gap tolerances, column test, 60% header rule, heading size ratio, 400-token chunks, 0.2 abstention ratio, 240-character summaries [pack default] | set by the pack, checked on the samples in `examples-input/`, not tuned on real contracts |

## Ideas taken from other open-source projects

Two projects were read for ideas only: RAGFlow (Apache-2.0) and PageIndex (MIT). No code, prompts or data were
copied. The code here was written fresh. The pack-level credits name both projects and their licences.

| Idea | Where it came from | How it is used here |
|---|---|---|
| Find columns by a vertical whitespace gutter, and treat narrow "columns" as table cells rather than a second text column | a deep-document RAG engine's PDF layout parser (Apache-2.0) | `findGutter` in `scripts/lib/layout.ts`: widest uncovered strip in the middle of the page, with a minimum median width on each side |
| Drop running headers and footers by repetition across pages | the same engine's header/footer and table-of-contents cleanup | `removeRepeated` in `layout.ts`: same text (digits ignored) at the same height on most pages |
| Chunk inside the heading hierarchy, so a chunk belongs to one section and carries its heading path | the same engine's hierarchical and manual chunking templates | `buildChunks` in `chunk.ts` (no chunk crosses a level 1-2 heading) and `node_path` on each chunk |
| Keep tables as their own retrieval units, not split into prose | the same engine's table chunking template (it uses one chunk per row; here a whole table is one chunk unless it is over budget) | `emitTable` in `chunk.ts` |
| Join a table split by a page break: consecutive pages, overlapping columns, keep apart when the headers disagree or a caption sits between, drop a repeated header | RAGFlow's deep-document parser (Apache-2.0): `MergeTablesAcrossPages` in `internal/deepdoc/parser/pdf/table/table_merge.go` (it works on detected table boxes; here on text rows and cell positions) | `joinTables` in `scripts/lib/layout.ts`, `tableRows` in `fields.ts` |
| Read a .docx from its XML parts: paragraph styles as heading levels, tables with gridSpan and vMerge, header/footer parts left out | RAGFlow (Apache-2.0): `internal/parser/parser/docx_ir.go` and `docx_postprocess.go` (heading outline stack, table cell joining); here a fresh tag scanner with tracked-change handling, which the source does not do | `readDocx` in `scripts/lib/docx.ts`, `ZipReader` in `zip.ts` |
| Tracked changes: inserted text is current, deleted text is not; ZIP entry and size limits | Office Open XML, ECMA-376 Part 1, the revision elements `w:ins`, `w:del`, `w:moveFrom`, `w:moveTo` (section number not checked), and the ZIP application note (APPNOTE.TXT, PKWARE) [convention] | `readDocx`, `ZipReader` |
| Per-page OCR text as input: the parse/scrape response shape (`data.pages[].pageNumber`, `data.pages[].markdown`, present only with the PDF parser's `pages` option) and the `zeroDataRetention` request flag | Firecrawl API v2 types (AGPL-3.0): `apps/api/src/controllers/v2/types.ts` (`Document`, `ScrapeResponse`, the PDF parser options, `parseRequestSchema`). Only the documented data format is used; no code was read into the skill [vendor docs] | `readFirecrawl` in `scripts/lib/firecrawl.ts`; the "Scanned PDFs" steps in `SKILL.md` |
| Navigate a long document through a tree of sections (title, pages, summary) instead of by vector similarity | a reasoning-based tree index for document retrieval (MIT) | `tree.json` and the agent workflow in `SKILL.md` (map, pick sections, then read) |
| Build the tree from a flat list of headings with a level stack, and prefer the document's own table of contents when it has one | the same tree index | `buildTree` in `tree.ts`: PDF outline first, detected headings second |
| Check that a table-of-contents entry's title really appears on the page it points to | the same tree index (it verifies its page mapping) | `title_found` on outline nodes |
| Use a printed table of contents when there is no outline: find contents pages in the first pages, match entry titles to the body, and take the page offset as the most common (physical - printed) difference | PageIndex, a reasoning-based tree index (MIT): `find_toc_pages`, `extract_matching_page_pairs`, `calculate_page_offset` in `page_index_classic.py` (it asks a model to detect contents pages; here leader lines are matched by pattern) | `detectPrintedToc` in `scripts/lib/toc.ts`, `fromPrintedToc` in `tree.ts`, `page_label` |
| Intro nodes for text before a section's first sub-section, and structural checks on the finished tree (start after end, child outside parent, sibling order, pages no node covers) | PageIndex (MIT): `add_intro_nodes` and `validate` in `tree_optimize.py` (there by page; here by character span, with the intro starting at its section so chunk boundaries do not move) | `addIntroNodes` and `validateTree` in `scripts/lib/tree.ts`; `tree_issues` |
| Node summaries for picking sections | the same tree index (it asks a model; here the summary is extractive, the first sentence or two) | `extractiveSummary` in `tree.ts` |

Written fresh from the owner's own earlier work, with no shared code: the text, Markdown and HTML reading; the
4-characters-a-token estimate; and the idea of abstaining when evidence is weak.
