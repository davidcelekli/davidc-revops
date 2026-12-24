# Wiki schema

The rules for this wiki: what kinds of page exist, how pages relate to each other, how every claim
is sourced, and how the wiki is kept healthy. `CONTEXT.md` tells an agent which pages to read for a
task. This file tells it how to write them.

The wiki is a knowledge graph stored as plain Markdown:

- **Every page is a node.** Its YAML header says what kind of node it is.
- **Edges are written once, on one page.** They are typed relationships declared in that page's
  header. The reverse direction is computed by `scripts/wiki_graph.py`, never written by hand.
- **Every claim names its source.** A Markdown footnote on the claim points to an entry in the page's
  `sources` list. That entry links to a source page that records the publisher, date and evidence
  label.

Pages follow the Open Knowledge Format (OKF) v0.3: `type` is the only required field, links are
standard Markdown links, sources are a `sources` list with per-claim footnotes, there's a trust
record (`generated` / `verified`), and `index.md` and `log.md` are reserved. The wiki adds a few
fields of its own, named `x-revops-*` as OKF asks. See "Where these ideas come from" at the end.

## Layout

```
references/wiki/              the bundle root
  index.md                    generated catalogue of every page (do not edit by hand)
  log.md                      what changed and when, newest first
  CONTEXT.md                  routing: which pages to load for which task
  SCHEMA.md                   this file
  graph.json                  generated nodes and edges (do not edit by hand)
  metrics.json                generated metric catalogue: ID, names, hint, spec, additivity, skills (do not edit)
  metric-vocabulary.json      the closed values a metric spec may use
  glossary.md                 one definition per term, each with an anchor
  overview.md                 layer 0: the whole revenue engine on one page (start here)
  stages/                     layer 1: one hub page per funnel stage, in funnel order
  roles/                      one page per RevOps or revenue role: what it owns, when to hire
  templates/                  ready-to-adapt artefacts: data dictionary, rules, SQL, matrices
  cases/                      worked cases from the operator's experience (anonymised) or
                              public sources (cited)
  areas/                      one page per funnel area (13)
  connective/                 lead lifecycle, ICP and territories, pipeline, planning and quotas, forecasting, data model, handoffs, systems, reporting, operating cadences, enablement: what joins the areas
  failure-modes/              one page per failure mode: signal, check, fix, how to verify the fix
  metrics/                    one page per metric: the single place its definition lives
  segments/                   one page per value on each axis: company size, sales motion, business
                              model, offering, deal complexity, data sensitivity and market focus
  sources/                    one page per outside source: publisher, date, label, bias note
```

`index.md`, `graph.json`, `CONTEXT.md`, `SCHEMA.md` and `log.md` aren't nodes. Every other `.md` file
under the root is a node and must have a `type`.

## Node types

`type` must be one of these. The folder is fixed by the type.

| `type` | Folder | One page is | Declares edges to |
|---|---|---|---|
| `Overview` | root | layer 0: the map of the whole wiki | nothing (body links only) |
| `Stage` | `stages/` | layer 1: one stage of the funnel, summarising its areas and topics | nothing (areas declare `part_of`) |
| `Role` | `roles/` | one job on a revenue or RevOps team | Role, Segment |
| `Template` | `templates/` | one artefact to copy and adapt | Funnel Area, Connective Topic, Metric, Failure Mode, Role, Segment |
| `Case Study` | `cases/` | one worked case: situation, problem, change, result | Funnel Area, Connective Topic, Failure Mode, Metric |
| `Funnel Area` | `areas/` | one stage of the revenue funnel | Funnel Area, Connective Topic, Segment |
| `Connective Topic` | `connective/` | something every area shares: lead lifecycle, ICP and territories, pipeline, planning and quotas, forecasting, data model, handoffs, systems, reporting, operating cadences, enablement | Connective Topic, Segment |
| `Failure Mode` | `failure-modes/` | one way an area goes wrong, with its fix | Funnel Area, Connective Topic, Failure Mode, Metric, Segment |
| `Metric` | `metrics/` | one metric, defined exactly once | Funnel Area, Connective Topic, Metric, Failure Mode, Segment |
| `Segment` | `segments/` | one value on one axis: size, motion, model, offering, deal complexity, data sensitivity or market focus (horizontal or vertical) | nothing |
| `Source` | `sources/` | one outside source | nothing |
| `Glossary` | root | the glossary | nothing |
| `Reading List` | root | `further-reading.md`: the best independent blogs, newsletters, podcasts and books, each linked to its source pages | nothing |

### Layers

Load the wiki from the top down and stop as soon as the question is answered:

| Layer | Pages | Size | Answers |
|---|---|---|---|
| 0 | `overview.md` | about 2,000 words | what the stages are, where each topic lives, which page to open next |
| 1 | `stages/*.md` | about 1,000–1,500 words each | what good looks like across a stage, its key metrics, top failures, handoffs |
| 2 | the `## Summary` of each area and connective page | at most 350 words | the answer for one area without reading the page |
| 3 | the rest of the area and connective pages, and failure-mode, metric, role, template, case and source pages | any | the detail and the evidence |

The stages follow the revenue funnel, in this order (`x-revops-order`):

1. **Marketing and demand**: marketing, business development (SDR/BDR); ICP and territories, lead lifecycle.
2. **Sales and deal execution**: sales, CPQ and quoting, deal desk, procurement and security review; pipeline management, forecasting.
3. **Contract to cash and revenue recognition**: closed-won handoff, billing and collections, finance and revenue recognition.
4. **Delivery and customer success**: onboarding and implementation, customer success, customer support.
5. **Renewal and expansion**: renewals and expansion.
6. **The RevOps operating system**: planning and quotas, data model, systems, handoffs, reporting, operating cadences, enablement, and RevOps team design (with the role pages).

Layer 0 and 1 pages and every `## Summary` may cite only sourced or operator claims: no
`[^unsourced]`, and every number carries a footnote. The lint enforces the word limit and the
`[^unsourced]` rule.

### One home per fact

Each fact lives on one page; every other page links to it.

- A benchmark lives on its **metric** page, in "Benchmarks". Area and connective pages quote at most
  the one headline figure and link to the metric page for the rest.
- A rule or process lives on the page that owns it: lead SLAs on lead lifecycle, forecast-call
  rhythm on operating cadences, coverage on pipeline management, renewal ownership on renewals and
  expansion, handoff service levels on handoffs. Other pages link.
- A company example lives where the practice it shows is defined.

Practices, auditor questions and handoffs live **inside** the area pages as numbered items. They
aren't separate files, so they don't multiply into hundreds of small pages, but each one has a stable
ID, so the finished skill can quote it and the lint can check it (see "Item IDs").

## Relations

Edges go in the `x-revops-relations` header list. The vocabulary is closed: the lint rejects any
other relation, and any edge that joins the wrong types.

The relations follow how a revenue team actually works: customers and work move between areas;
areas follow rules, run on systems and are reviewed in meetings; failures show up somewhere, have a
signal and need proof that the fix worked; metrics roll up into other metrics and some move first.

| Relation | From | To | Means |
|---|---|---|---|
| **Flow** | | | |
| `hands_off_to` | Funnel Area | Funnel Area | passes a customer, deal or work item to it; the handoff (its `-H` item, trigger, owner, data and service level) is described on the "from" page, and the note names the handoff code |
| **What an area leans on** | | | |
| `governed_by` | Funnel Area, Connective Topic | Connective Topic | follows the rules or model set there: lifecycle stages, ICP and territories, plan and quotas, pipeline rules, handoff rules, playbooks |
| `runs_on` | Funnel Area, Connective Topic | Connective Topic | reads and writes the objects, systems and automations described there (data model, systems) |
| `reviewed_in` | Funnel Area, Connective Topic, Metric | Connective Topic | is inspected in that rhythm or report: forecast calls, operating cadences, dashboards and board decks |
| **Diagnosis** | | | |
| `occurs_in` | Failure Mode | Funnel Area, Connective Topic | this failure shows up in that area |
| `causes` | Failure Mode | Failure Mode | left alone, this failure produces that one downstream |
| `signalled_by` | Failure Mode | Metric | this metric moving is the signal that reveals the failure |
| `fix_verified_by` | Failure Mode | Metric | this metric shows whether the fix worked |
| **Measurement** | | | |
| `measures` | Metric | Funnel Area, Connective Topic | the metric belongs to that area |
| `input_to` | Metric | Metric | this metric is part of the formula for that one |
| `leading_indicator_of` | Metric | Metric | this metric usually moves before that one, so it warns early; the note says by how long when a source says so |
| **Layers and ownership** | | | |
| `part_of` | Funnel Area, Connective Topic | Stage | belongs to that stage of the funnel |
| `owned_by` | Funnel Area, Connective Topic, Metric, Template | Role | that role usually owns it; the note says in which kind of company if it varies |
| `reports_to` | Role | Role | the usual reporting line; the note gives the alternatives |
| `implements` | Template | Funnel Area, Connective Topic, Metric, Failure Mode | the template puts that practice, metric or fix into practice |
| `illustrates` | Case Study | Funnel Area, Connective Topic, Failure Mode, Metric | the case shows that page's point in a real situation |
| **Scope and evidence** | | | |
| `applies_to` | Funnel Area, Connective Topic, Failure Mode, Metric | Segment | only relevant to (or materially different in) that segment; no `applies_to` means all segments |
| `contradicts` | Failure Mode, Metric | Failure Mode, Metric | the evidence on the two pages disagrees; the note says how |

Questions an agent can answer by walking these edges alone: "what happens to a customer after
closed won?" (`hands_off_to`), "which rules does sales follow?" (`governed_by`), "what breaks if the
CRM changes?" (`runs_on`, reversed), "what goes into the board deck?" (`reviewed_in`, reversed),
"what should I look at to spot this problem, and how do I prove it's fixed?" (`signalled_by`,
`fix_verified_by`), "what drives NRR?" (`input_to`, `leading_indicator_of`).

Each edge is one line, `- { rel: <relation>, to: <path>, note: "<optional short note>" }`. Paths
start with `/`, measured from the wiki root, so an edge reads the same wherever it's written.

**Write each edge once, on the page named in the "From" column.** Inbound edges (for example "which
failure modes does this metric detect?") come only from `graph.json`; `index.md` is a compact
catalogue of pages with no edges. This is ICM's one-way reference rule: pages never point back at the pages that point at
them, so the links can't drift out of step.

Links written in the body text are kept as well, as untyped `link` edges, which is what OKF calls
them.

The script also adds a `cites` edge from a page to every Source page in its `sources` list. That is
how a source page shows what cites it.

## Page header

The header must be valid YAML. `scripts/wiki_graph.py` reads it with the standard library only, so
the wiki writes a small subset of YAML:

- `key: value` on one line. Quote any value that contains `: `, `#`, `,` or starts with `[` or `{`.
- A list on one line: `tags: [pipeline, handoff]`.
- A list over several lines, one item per line, each item either a plain value or a one-line
  mapping: `  - { id: bridge-2025, resource: /sources/bridge-group-sdr-2025.md }`.
- No multi-line strings, anchors or custom tags.

```yaml
---
type: Failure Mode
title: Stages without exit criteria
description: Pipeline stages are named but have no buyer-verified evidence to enter or leave them.
status: stable                     # draft while being written; stable once the maintainer accepts it
tags: [sales, pipeline]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude", at: "2026-12-10T00:00:00Z" }
verified: { by: "human:maintainer", at: "2026-12-11T00:00:00Z" }   # only after review
stale_after: "2027-12-10"          # set when the evidence has an expected shelf life
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: bridge-2025, resource: /sources/bridge-group-sdr-2025.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/stage-conversion-rate.md }
---
```

The trust record follows OKF. `generated` changes whenever the content changes meaningfully. A page
counts as **human-reviewed** only when a `verified` event by `human:` is dated at or after
`generated.at`. When an agent rewrites a reviewed page, it goes back to unreviewed until the
maintainer checks it again.

## Citing claims

Every factual claim ends with a footnote whose label is a `sources` id on the same page:

```markdown
Median SDR ramp was about three months in that survey.[^bridge-2025]

[^bridge-2025]: Bridge Group, SDR Metrics report, 2025.
```

- A `sources` entry for outside material points at a page in `sources/`. That page holds the URL, the
  publication date, the date it was read, the evidence label and any bias note, so the details are
  written once however many pages cite it.
- The maintainer's own experience uses the id `operator`, a resource that describes it ("operator
  interview, anonymised") and `x-revops-evidence: operator`. It's never presented as research.
- A claim nobody can source yet still gets a footnote, `[^unsourced]`, with
  `{ id: unsourced, resource: "needs a source", x-revops-evidence: none }`. The lint lists these in
  the research backlog. It doesn't fail on them.

### Evidence labels

Each source page has an `x-revops-evidence` label. The labels `research`, `company`, `practitioner`,
`vendor` and `pack-default` match the rest of this pack (the pack writes "pack default"; here it is
hyphenated). The wiki adds four of its own: `standard`, `filing`, `survey` and `operator`. A
`sources` entry for a claim with no source yet uses `none`.

| Label | Means | Weight |
|---|---|---|
| `standard` | an accounting or legal standard, regulation or official guidance (for example ASC 606) | settles definitions |
| `filing` | a public company filing or investor material | strong for that company, not a norm |
| `research` | peer-reviewed or academic work | strong, check the date and sample |
| `survey` | a benchmark survey with a stated method and sample | useful, always dated, check who was sampled |
| `company` | a firm's own published method or definition | describes that firm's practice |
| `practitioner` | an operator write-up, book or talk | experience, not proof |
| `vendor` | material from a firm that sells into the problem | flag it; factual product docs are fine, claims of outcomes are weak |
| `operator` | the maintainer's own experience, anonymised | experience, kept apart from research |
| `pack-default` | a number this pack chose without a source | must say so wherever it's used |

A claim that rests only on `vendor` or `operator` evidence says so in the text.

## Item IDs

Items inside area pages get IDs of the form `<AREA>-<KIND><NN>`. The kinds are `P` (practice),
`Q` (auditor question) and `H` (handoff). For example, `SAL-Q03` is the third auditor question on the
sales page. IDs are never reused or renumbered. A retired item keeps its ID with "(retired)".

The area codes are MKT, SDR, SAL, CPQ, DDK, CWH, PSC, FIN, BIL, ONB, CSM, REN and SUP. Connective
topics have their own codes (see the Connective Topic template).

An auditor question is written like this, so that it can become the question bank without
rewriting:

```markdown
- **SAL-Q03** How does a deal move from stage 2 to stage 3, and who checks it?
  - Ask if: [Inside sales](../segments/inside-sales.md), [Field sales](../segments/field-sales.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Skip if: SAL-Q01 found no CRM pipeline.
  - Listen for: [Stages without exit criteria](../failure-modes/stages-without-exit-criteria.md)
  - Follow-up: if "the rep decides", ask SAL-Q04.
```

The condition lines are read by the finished skill as well as by people:

- **Ask if** lists the segment pages the question applies to. No links means it applies to every
  segment. These links may only point at segment pages.
- **Skip if** names earlier question IDs, or links segment pages.
- **Listen for** links each failure mode a weak answer reveals. That link is how the skill gets from
  an answer to a recommendation.

Links in page text must be **relative** (`../failure-modes/x.md`). GitHub resolves a link that starts
with `/` from the repository root, not the wiki root, so the lint rejects those. Paths in the page
header (`to:`, `resource:`) start with `/` and are measured from the wiki root.

## Page templates

Every page of one type uses the same headings, in the same order, so the finished skill can load only
the sections it needs. The lint checks the headings on every page type except the glossary.

### Overview

```markdown
## How to use this wiki
## The revenue engine
## Stages
## The RevOps operating system
## Where to go deeper
```

### Stage

```markdown
## Summary
## Areas and topics in this stage
## What good looks like
## Key metrics
## Top failure modes
## Handoffs in and out
## Go deeper
```

Needs `x-revops-order` (1–6). "What good looks like" is written by company type (stage, motion,
pricing model, market focus). Every claim is sourced.

### Role

```markdown
## Summary
## Responsibilities
## Skills and tools
## When to hire
## How the role is measured
## Variations by company type
```

### Template

```markdown
## Purpose
## Template
## How to adapt
## Pitfalls
```

Templates are generic, anonymised artefacts. Mark where a choice depends on the company.

### Case Study

```markdown
## Situation
## What was wrong
## What changed
## Results
## Lessons
## How it transfers
```

A case is either the operator's experience, anonymised and generalised (cite `[^operator]`), or a
public case (cite its source). Never invent a case.

**Case profile.** A case's header carries `x-revops-case-profile`: the company in the case on the
seven axes of the audit's company profile, so an audit or an answer can pick the case closest to the
company it is for. It is a one-line mapping:

```yaml
x-revops-case-profile: { size: enterprise, motion: [field-sales, partner-channel], model: seat-subscription, offering: software-platform, complexity: complex-deal, data-sensitivity: sensitive-data, market-focus: horizontal-saas, industry: "developer software", ownership: public, era: 2022 }
```

- `size`, `motion`, `model`, `offering`, `complexity`, `data-sensitivity` and `market-focus` take
  slugs from `segments/` on that axis (the axis is the segment page's tag). Give one slug or a list.
  `size` is the size of the company in the case, not of its customers.
- `industry` is short free text. `ownership` is `public` (a listed company), `pe`, `vc`, `private`
  or `public-sector`. `era` is the four-digit year the page dates the case by: the year of the events,
  or, when they span years or end in a charge or ruling, the year the problem was found, charged or
  decided. A case dated only by its source uses the source's publication year.
- Fill a value only from the page or the Source pages it cites. Leave an unknown value out; never
  guess it. A case that isn't about a selling company (a court ruling, a forecasting competition)
  may give only `industry` and `era`, and `{}` is valid.
- `scripts/wiki_graph.py lint` rejects an unknown key, a slug that isn't a segment, a slug on the
  wrong axis, an unknown ownership and an era that isn't a year. Public cases (`public-*.md`) must
  carry the key; for operator cases it is backlog.

**How it transfers.** The last section, exactly three bullets with these labels, one line each:

```markdown
## How it transfers

- **What carries over:** the mechanism or control that applies in another company.[^id]
- **What was specific to this case:** the company's scale, regulation, public-market disclosure, industry or pricing that won't carry over.[^id]
- **For a smaller or differently priced company:** how the check or fix changes for a smaller company, or one with another pricing model or motion.
```

The first two bullets state facts from the page and cite them. The third is the pack's reasoning
about adapting the case; it cites only when it states a fact. The audit report quotes the first
bullet as "why it applies" and the second as "what differs", adding the third when the company's
size, pricing model or motion differs from the case. Public cases must have the section; for
operator cases it is backlog.

### Funnel Area

```markdown
## Summary
## Scope
## Operator view
## What good looks like by segment
## Practices
## Metrics
## Failure modes
## Auditor questions
## Maturity rubric
## Handoffs
## Evidence gaps
```

Every area and connective page starts with `## Summary`: at most 350 words, written for an agent that
will read nothing else. It gives the scope in one sentence, what good looks like in three to five
points, the one or two headline numbers (footnoted), the top failure modes as links, and which
stage it belongs to. Sourced or operator claims only.

- **Operator view** holds the maintainer's experience, generalised (see "Operator input").
- **What good looks like by segment** is a table: segment, practice, what good looks like, warning
  sign. List only the segments where practice really differs.
- **Metrics** and **Failure modes** are lists of links to their own pages, each with a one-line reason
  it matters here. Definitions are never repeated.
- **Practices** is split into `###` subsections. Each ends with the same three blocks as a Connective
  Topic subsection: What good looks like, Common issues, root causes and fixes, and Metrics teams
  usually watch.
- **Maturity rubric** gives levels 0–4, each with something an auditor can observe.
- **Handoffs** lists `<AREA>-H<NN>` items: direction, trigger, owner, data that must travel, service
  level and the signal that the handoff is failing.

### Failure Mode

```markdown
## What happens
## Signal
## How to check
## Fix
## How to verify the fix
## What good looks like
## Varies by segment
```

The **Fix** section is where a recommendation comes from. It holds the change, who owns it, and what
usually goes wrong while it's being made. Two header fields feed the ranking:

- `x-revops-severity`: `high` (money or customers are being lost now), `medium` (the funnel is slower
  or decisions are blind), or `low` (inefficiency).
- `x-revops-effort`: how big the fix is, `S`, `M` or `L`.

If either is missing, the page goes on the backlog.

### Metric

```markdown
## Definition
## Formula
## When and how it is measured
## Benchmarks
## What good looks like
## Pitfalls
```

**Formula** names the numerator, the denominator, the time window and what's excluded. Every
**Benchmarks** row gives a figure, its segment, its source and the source's date.

Every Metric page also carries four header fields, so agents and skills read one definition
instead of re-reading the prose:

```yaml
x-revops-id: revops.renewal-expansion.net_revenue_retention
x-revops-synonyms: ["NRR", "net dollar retention"]
x-revops-hint: "Cohort method over the trailing 12 months: only customers paying at the start; ..."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: trailing_12m, cohort: start_of_window, grain: account, excludes: [new_customers_in_period, one_off_revenue], splits: [segment], direction: higher_better }
```

- **`x-revops-id`** is `revops.<stage>.<slug with _>`, with `<stage>` the slug of a Stage page. It
  never changes once published; the slug stays the key that skills and the registry use.
- **`x-revops-synonyms`** lists other names (`[]` for none). A name belongs to one metric only.
- **`x-revops-hint`** is one sentence of at most 240 characters: the rule agents most often get
  wrong. It must agree with **Formula**.
- **`x-revops-spec`** restates **Formula** in closed terms. Required: `kind`, `unit`,
  `aggregation`, `window`, `cohort`, `grain`, `direction`. Optional lists: `stats` (required for
  percentiles), `excludes`, `splits` and `inputs` (the metric pages a formula uses; required, maybe
  `[]`, for formulas). Durations need a `clock`. Every value must be defined in
  `metric-vocabulary.json`; add a value there, with its meaning, before using it.

The build writes `metrics.json`: one record per metric with its ID, names, hint, spec and the skills
that compute it (from `../skill-registry.json`). Skills' behaviour tests read it, so a spec that no
longer matches what a skill computes fails that skill's tests.

Each record also carries `additivity`, derived from the spec, never written on a page: `additive` (a money
or count total over a period, which adds across rows and periods), `balance` (a money or count level at a
date: rows at one date add, dates never do) or `non_additive` (rates, averages, medians, multiples and
per-person figures). Anything the rule doesn't recognise is `non_additive`. The build also writes the
extract `revops-dashboards/references/metric_specs.json` when that skill sits beside this one, so a
dashboard widget can name a metric and be refused when it would add values that don't add.

### Connective Topic

```markdown
## Summary
## Scope
## Operator view
## How it works
## What good looks like by segment
## Metrics
## Failure modes
## Auditor questions
## Evidence gaps
```

**How it works** is the shared model the areas link to: for the lead lifecycle, that means the stage
definitions, scoring, routing and SLAs. Each `###` subsection of How it works ends with three
blocks:

- **What good looks like:** 3–5 checkable statements of the healthy state, plus a "By company type"
  bullet on how good differs by segment and business model.
- **Common issues, root causes and fixes:** 3–6 bullets, each "**Issue:** root cause. Fix: …",
  footnoted, linking a failure-mode page where one matches.
- **Metrics teams usually watch:** 2–5 bullets, linking a metric page where one exists, or naming the
  metric with a one-line definition.

A connective topic's auditor questions use the code `LLC`
(lead lifecycle), `ICP` (ICP, segmentation and territories), `PIP` (pipeline), `PLN` (go-to-market planning, quotas
and compensation), `FCS` (revenue forecasting), `DMO` (data model), `HND` (handoffs), `SYS` (systems), `RPT` (reporting and dashboards), `CAD`
(operating cadences), `ENB` (enablement: playbooks, SOPs and battlecards) or `RTD` (RevOps team design).

### Segment

```markdown
## Definition
## How practice differs
## What good looks like
```

On Metric, Failure Mode and Segment pages, **What good looks like** holds 3–5 checkable statements of
the healthy state, each footnoted, plus a "By company type" bullet where good differs by segment or
business model. On a Segment page, it describes a well-run revenue engine for that kind of company.

### Source

```markdown
## What it is
## What it supports
## Limits and bias
```

A source page's header also carries `resource` (the URL), `x-revops-published` (the publication
date, or the edition year), `x-revops-read` (the date it was read), `x-revops-evidence` and
`x-revops-licence` (needed so that copyleft text is never copied).

## Worked example: from interview to recommendation

This is how the finished skill walks the graph. It is illustrative only: none of these pages exist
yet.

```text
operator answers  ─▶  segment: smb + inside-sales + seat-subscription
                       │ load areas whose applies_to is empty or includes those segments
                       ▼
area: sales  ─▶  SAL-Q03 "How does a deal move from stage 2 to 3?"   (ask-if matches)
                       │ answer "the rep decides" → Listen-for link
                       ▼
failure mode: stages-without-exit-criteria
   occurs_in   /areas/sales.md
   signalled_by /metrics/stage-conversion-rate.md   ← what to look at in their data
   fix_verified_by /metrics/forecast-accuracy.md       ← how they'll know the fix worked
   causes      /failure-modes/forecast-misses-commit.md
                       │ Fix section → recommendation text, owner, effort
                       ▼
recommendation, ranked by: severity of the failure × how many failures it causes downstream
                × how well the evidence supports it × effort
```

The ranking factors are only proposals until consolidation. The point is that the walk needs the
`Listen for` links, `signalled_by`, `fix_verified_by` and `causes`. If an area page lacks them, the lint
reports a gap.

## Operator input

The maintainer's own experience comes in as free writing, then an interview.

1. Raw notes and transcripts **stay out of this repository**. They go in the maintainer's private notes
   folder, outside any git repository.
2. Only a generalised version goes on a page, under **Operator view**, cited `[^operator]`.
3. Generalising means more than removing names. Describe an employer by segment ("a mid-market
   SaaS company selling seat subscriptions through an inside sales team"). Leave out any combination
   of details (year, size, product, place, a rare event) that would identify a company, a customer or
   a person. Round numbers.
4. A new or changed operator passage keeps its page at `status: draft`, with no `verified` event,
   until the maintainer has read the generalised text.

## Operations

- **Ingest operator notes.** Read the notes, interview, write the generalised **Operator view**,
  draft the failure modes and questions they reveal, and add a `log.md` entry.
- **Research.** For each claim, add a source page, then the footnote and the `sources` entry. Prefer
  standards, filings, research and dated surveys. Record vendor bias on the source page.
- **Lint.** `python3 scripts/wiki_graph.py lint` reports **errors**, which must be fixed: unreadable
  headers, unknown types or relations, edges between the wrong types, broken links, footnotes with no
  matching source, duplicate item IDs, missing area headings, and generated files that are out of
  date, relative links written with a leading `/`, `Ask if` links to pages that aren't segments, and
  severity or effort values outside their lists, Metric pages without a complete spec (ID, synonyms,
  hint, spec values from `metric-vocabulary.json`, unique names), and `CONTEXT.md` routes or links
  to files, sections or headings that don't exist. It also prints a **research backlog**, which
  doesn't fail: draft pages, `unsourced` claims, pages that rest on operator evidence only, failure
  modes missing `occurs_in`, `signalled_by`, `fix_verified_by`, severity or effort, metrics with no
  `owned_by` or `measures` edge or no skill output linked in the registry, questions with no
  `Listen for` link, and isolated pages.
- **Build.** `python3 scripts/wiki_graph.py build` rewrites `index.md` (the page catalogue),
  `graph.json` (every node and edge, inbound included) and `metrics.json` (the metric catalogue)
  from the page headers.
- **Query.** `python3 scripts/wiki_query.py` answers search, metric, section, neighbour and routing
  questions as JSON, so an agent reads only what it needs.
- **Consolidate.** When the maintainer says the funnel is done, the question bank, rubrics and
  recommendation logic are generated from the item IDs, failure-mode pages and edges. They aren't
  written a second time.

## Open decisions

- **Relation names.** Settled on 2026-12-11 (see "Relations"). `feeds` became `hands_off_to`;
  `depends_on` split into `governed_by`, `runs_on` and `reviewed_in`; `detected_by`, `checked_by` and
  `component_of` became `signalled_by`, `fix_verified_by` and `input_to`; `leading_indicator_of` is new.

## Where these ideas come from

These ideas are adapted with credit; no text or code was copied (see `../sources.md`).

- **Open Knowledge Format v0.3**: the page header fields, per-claim footnotes, the trust tiers, and
  `index.md` / `log.md`.
- **Interpretable Context Methodology (ICM)**: layered loading through `CONTEXT.md`, one canonical
  home for each fact, one-way references, and stable sections an agent can load selectively.
- **The LLM Wiki pattern** (Karpathy) and **OpenKB**: a compiled wiki that sits between raw sources
  and answers, with ingest, query and lint operations, a generated index, an append-only log, and
  pages per concept and per entity.
- **llm_wiki** (GPL-3.0, ideas only, nothing copied): treating graph gaps (pages with few links, isolated clusters)
  as research prompts.
- **Cube** (Apache-2.0, ideas only): declaring each metric once as structured fields (measure type,
  rolling window, granularity, named filters, a separate note for AI agents) that every consumer
  reads, which is what `x-revops-spec`, `x-revops-hint` and `metric-vocabulary.json` do.
- **Unity Catalog** (Apache-2.0, ideas only): one stable namespace for governed assets, which is what
  `x-revops-id` does; and agents searching a catalogue before reading or running anything.
- **ICM's validation stage**: checking that every file and section a routing file names exists,
  which `lint` now does for `CONTEXT.md`.
