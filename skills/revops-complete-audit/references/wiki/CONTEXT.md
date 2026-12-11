# Wiki routing

This page says what to load for each task, and nothing else. The rules for writing pages are in
`SCHEMA.md`. To see every page, read `index.md`. To see every edge, read `graph.json`.

Load as little as the task needs. Go top down: `overview.md` (layer 0), then a stage page (layer 1),
then the `## Summary` of an area or topic page (layer 2), and only then the detail (layer 3).

| Task | Load | Section |
|---|---|---|
| Start any task | `overview.md` (layer 0), then the one `stages/<stage>.md` it points to (layer 1) | full page; stop if answered |
| Answer a question about one area or topic | `areas/<area>.md` or `connective/<topic>.md` | "Summary" first (layer 2); open other sections only if needed |
| Find what exists | `index.md` | one line per page; sources are listed last |
| Design or staff a RevOps team | `connective/revops-team-design.md`, then `roles/*.md` | "Summary", "How it works"; roles' "When to hire" |
| Find something ready to use | `templates/*.md` | "Template", "How to adapt" |
| See a worked example | `cases/*.md`, or `illustrates` edges in `graph.json` | full page |
| Write or edit any page | `SCHEMA.md` | "Page header", "Citing claims", and the template for that page type |
| Take in the maintainer's notes for an area | `SCHEMA.md`, then `areas/<area>.md` | "Operator input"; the area's "Operator view" |
| Interview the maintainer about an area | `areas/<area>.md` and its neighbours in `graph.json` (`hands_off_to` in and out) | "Scope", "Handoffs" |
| Research an area | `areas/<area>.md`, `segments/*.md` | whole area page; "Definition" and "Named examples" of each segment (axes: size, motion, model, offering, deal complexity, data sensitivity, market focus) |
| Audit a shared model (lead lifecycle, ICP and territories, pipeline, planning and quotas, forecasting, data model, systems, handoffs, reporting, operating cadences, enablement) | `connective/<topic>.md`, then its failure modes | "How it works", "Auditor questions" |
| Check a metric's definition | `metrics/<metric>.md` | "Definition", "Formula" |
| Audit an area for a company | `areas/<area>.md`, then the failure-mode pages its questions link to | "Auditor questions", "Maturity rubric"; failure modes' "Signal", "Fix" |
| Trace a failure across areas | `graph.json` | `causes`, `occurs_in` and `hands_off_to` edges |
| See what happens to a customer next | `graph.json` | `hands_off_to` edges, then the "from" area's "Handoffs" |
| Find the rules, systems or meetings an area relies on | `graph.json` | `governed_by`, `runs_on` and `reviewed_in` edges |
| Find what goes into a board deck or forecast call | `graph.json` | `reviewed_in` edges into `connective/reporting-dashboards.md`, `operating-cadences.md`, `revenue-forecasting.md` |
| Find early warnings for a metric | `graph.json` | `leading_indicator_of` and `input_to` edges into that metric |
| Check sources before citing | `sources/<source>.md` | header, "Limits and bias" |
| Health check | run `python3 scripts/wiki_graph.py lint` | n/a |
