# Sources behind the method

Read on 2026-12-10. Ideas only: no text or code was copied from any of these sources. The sources
for the RevOps claims themselves are pages in `wiki/sources/`, one per source.

| Topic | What it supports | Source |
|---|---|---|
| Page format | the page header fields (`type`, `title`, `description`, `tags`, `status`, `stale_after`), `sources` with per-claim footnotes, `generated` / `verified` trust tiers, `x-` extension keys, `index.md` and `log.md` | Open Knowledge Format v0.3 SPEC.md: https://github.com/open-knowledge-format/open-knowledge-format/blob/main/SPEC.md |
| Context routing | layered loading through a routing file (`CONTEXT.md`), one canonical home per fact, one-way references, stable sections that can be loaded selectively | Interpretable Context Methodology, Van Clief (MIT): https://github.com/RinDig/Interpretable-Context-Methodology · paper: https://arxiv.org/abs/2603.16021 |
| Compiled wiki | a persistent wiki between raw sources and answers; ingest, query and lint; a content index and an append-only log | Karpathy, "LLM Wiki" (gist): https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f |
| Concept and entity pages | pages per concept and per named entity, an agent-maintained schema file, and lint for orphans and missing fields | OpenKB (Apache-2.0): https://github.com/VectifyAI/OpenKB |
| Graph gaps as research prompts | treating weakly linked pages and isolated clusters as places to research next | llm_wiki (GPL-3.0, ideas only): https://github.com/nashsu/llm_wiki |
