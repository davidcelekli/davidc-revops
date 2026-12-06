# Credits

The skills in this pack are original work under the MIT licence (see [LICENSE](LICENSE)). These projects are
bundled in the pack or shaped it. Each skill's `references/sources.md` lists the research, practitioner and vendor
sources behind its thresholds.

## Bundled code and data

| Project | Licence | What is bundled | Where |
|---|---|---|---|
| [d3](https://d3js.org) 7.9.0 | ISC | The library, unchanged, inlined into each dashboard | `skills/revops-dashboards/assets/`, licence in `third_party/` |
| [pdf.js](https://github.com/mozilla/pdf.js) (pdfjs-dist 5.6.205) | Apache-2.0 | `pdf.min.mjs` and `pdf.worker.min.mjs`, unchanged, stored gzipped and checked by SHA-256 on every load | `skills/revops-doc-extract/vendor/pdfjs/`, licence in `third_party/` |
| Adobe core-14 font metrics (Helvetica, Helvetica-Bold) | Adobe AFM licence | Glyph advance widths only, used to wrap text in generated PDFs | `skills/revops-cpq/scripts/lib/afm.ts`, notice in `skills/revops-cpq/third_party/` |

## Formats followed

| Project | Licence | What the pack follows |
|---|---|---|
| [Redash](https://github.com/getredash/redash) | BSD-2-Clause | The 12-column dashboard grid, the numeral-style format strings, and the API objects written by the dashboard export |

## Ideas only (no code, prompts or data copied)

| Project | Licence | Idea | Where it shows up |
|---|---|---|---|
| [RAGFlow](https://github.com/infiniflow/ragflow) | Apache-2.0 | Finding columns by a whitespace gutter, with narrow "columns" treated as table cells; dropping running headers and footers that repeat across pages; chunking inside the heading hierarchy with the heading path on each chunk; tables as their own retrieval units | `skills/revops-doc-extract/scripts/lib/layout.ts`, `chunk.ts` |
| [PageIndex](https://github.com/VectifyAI/PageIndex) | MIT | Navigating a document through a tree of sections instead of vector similarity; building the tree from flat headings; preferring the document's own outline; checking an outline entry's title appears on its page; short summaries per node | `skills/revops-doc-extract/scripts/lib/tree.ts`, the skill's workflow |
| Other open RevOps skill collections | various | Check ideas, credited in each skill's `references/sources.md`; none of their thresholds were adopted | the five analysis skills |
