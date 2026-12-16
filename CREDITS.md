# Credits

The skills in this pack are original work under the MIT licence (see [LICENSE](LICENSE)). These projects are
bundled in the pack or shaped it. Each skill's `references/sources.md` lists the research, practitioner and vendor
sources behind its thresholds.

## Bundled code and data

| Project | Licence | What is bundled | Where |
|---|---|---|---|
| [d3](https://d3js.org) 7.9.0 | ISC | The library, unchanged, inlined into each dashboard | `skills/revops-dashboards/assets/`, licence in `third_party/` |
| [pdf.js](https://github.com/mozilla/pdf.js) (pdfjs-dist 5.6.205) | Apache-2.0 | `pdf.min.mjs` and `pdf.worker.min.mjs`, unchanged, stored gzipped and checked by SHA-256 on every load | `skills/revops-contract-extract/vendor/pdfjs/`, licence in `third_party/` |
| Adobe core-14 font metrics (Helvetica, Helvetica-Bold) | Adobe AFM licence | Glyph advance widths only, used to wrap text in generated PDFs | `skills/revops-cpq/scripts/lib/afm.ts`, notice in `skills/revops-cpq/third_party/` |

## Formats followed

| Project | Licence | What the pack follows |
|---|---|---|
| [Redash](https://github.com/getredash/redash) | BSD-2-Clause | The 12-column dashboard grid, the numeral-style format strings, and the API objects written by the dashboard export |
| [Docling](https://github.com/docling-project/docling), [MinerU](https://github.com/opendatalab/MinerU), [Tesseract](https://github.com/tesseract-ocr/tesseract) | MIT; MinerU's own licence; Apache-2.0 | Their output file formats, read as input; no code from them is used or bundled | `skills/revops-contract-extract/scripts/lib/converted.ts`, `positioned.ts` |
| [Firecrawl](https://github.com/firecrawl/firecrawl) | AGPL-3.0 (API) | The shape of a parse response with per-page text, read as an input format; no Firecrawl code is used or called | `skills/revops-contract-extract/scripts/lib/firecrawl.ts` |

## Ideas only (no code, prompts or data copied)

| Project | Licence | Idea | Where it shows up |
|---|---|---|---|
| [RAGFlow](https://github.com/infiniflow/ragflow) | Apache-2.0 | Finding columns by a whitespace gutter, with narrow "columns" treated as table cells; dropping running headers and footers that repeat across pages; chunking inside the heading hierarchy with the heading path on each chunk; tables as their own retrieval units | `skills/revops-contract-extract/scripts/lib/layout.ts`, `chunk.ts` |
| [PageIndex](https://github.com/VectifyAI/PageIndex) | MIT | Navigating a document through a tree of sections instead of vector similarity; building the tree from flat headings; preferring the document's own outline; checking an outline entry's title appears on its page; short summaries per node | `skills/revops-contract-extract/scripts/lib/tree.ts`, the skill's workflow |
| ECC (Everything Claude Code) | MIT | A decision is bound to the exact draft and a stale approval releases nothing; a write that times out is "unknown", never retried; read back after writing; hold changes to closed records; invoice status and credit notes before billing checks; tracking signal; invisible characters before injection checks | call-notes write path, `revops-cpq` approval binding, `revops-deal-desk` invoices, `revops-pipeline-health-forecast` |
| [agentic-qe](https://github.com/proffesor-for-testing/agentic-qe) | MIT | Prove a rollback restores the original data | `revops-crm-data-audit` round-trip test |
| [Cloudflare security-audit-skill](https://github.com/cloudflare/security-audit-skill) | MIT | Stable finding fingerprints and a record of findings already reviewed | `revops-crm-data-audit` `--decisions` |
| pstack | MIT | Re-runs converge ("already applied"); spreadsheet formula cells in written CSVs | call-notes apply, every Python skill's CSV writer |
| bla | MIT | Report a write from its receipt, not a guess | call-notes read-back |
| [retentioneering-tools](https://github.com/retentioneering/retentioneering-tools) | Apache-2.0 | Every rate with its n and interval; time to outcome that counts open cases (Kaplan-Meier); won-vs-lost paths over an equal early window; simulation checked against history | `revops-pipeline-health-forecast`, Wilson intervals across the pack |
| [agency-agents](https://github.com/msitarzewski/agency-agents) | MIT | Simulated forecast range; price realization; merge evidence and nickname matching | `revops-pipeline-health-forecast`, `revops-deal-desk`, `revops-crm-data-audit` |
| dograh | BSD-2-Clause | Call outcome from a fixed list with observable criteria, "none supported" as an answer | call-notes `call_outcomes.json` |
| [whale-skill](https://github.com/Jakeschincariol/whale-skill) | MIT | Objection classes; offer lint for placeholders and missing terms; ranking by expected value (headroom times win chance) | call-notes `objections.csv`, `revops-cpq` lint, `revops-icp-scoring` |
| [seed-skill](https://github.com/Jakeschincariol/seed-skill) | MIT | Differential share: a reason's share in one group minus its pooled share elsewhere | `revops-icp-scoring`, `revops-pipeline-health-forecast` losses by reason |
| RAGFlow and PageIndex (more) | Apache-2.0, MIT | Printed table of contents with page offset; tables joined across pages; intro nodes and tree checks; Word files read from their XML | `revops-contract-extract` |
| Phase two: [agency-agents](https://github.com/msitarzewski/agency-agents) | MIT | Renewal calendar and health signals (customer-success-manager, sales-account-strategist); executive summary rules (support-executive-summary-generator) | `revops-renewals`, `revops-board-deck-check` |
| Phase two: ECC (Everything Claude Code) | MIT | A notice works only within the agreement's own notice terms (master-agreement-generator) | `revops-renewals` |
| Phase two: RAGFlow | Apache-2.0 | Email threads: headers, encodings, multipart bodies, attachments handed to the document parser | call-notes `email_intake.py` |
| Phase two: [agentic-qe](https://github.com/proffesor-for-testing/agentic-qe), [Cloudflare security-audit-skill](https://github.com/cloudflare/security-audit-skill), [seed-skill](https://github.com/Jakeschincariol/seed-skill) | MIT | Claims as TRUE/PARTIAL/FALSE/UNVERIFIED with what would settle them; every number traced to a source; totals that foot | `revops-board-deck-check` |
| Phase two: [retentioneering-tools](https://github.com/retentioneering/retentioneering-tools) | Apache-2.0 | Transition matrices, loops, equal early windows and leakage guards for path comparisons | `revops-stage-conversion` |
| Other open RevOps skill collections | various | Check ideas, credited in each skill's `references/sources.md`; none of their thresholds were adopted | the five analysis skills |
| Benchmark: [Gradia](https://www.gradiahq.com), an independent AI research lab working on evaluator reliability and reproducible evidence | proprietary, used with permission | The grading harness: agent-eval case datasets, write-once outputs, baseline-vs-candidate comparison, dataset diagnostics, the semantic-judge contract and judge calibration. Called by path from `bench/`; no code copied | `bench/report.py`, `bench/adapter.py`, `bench/make_cases.py`, `bench/dataset_quality.py`, `bench/judge.py`, `bench/twin_export.py` |
