# Board deck check: outputs, report format, grounding and lenses

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

This holds the full output file lists, the report to the user, the wiki pages the checks are grounded in, and the lenses for special cases, moved verbatim from SKILL.md.

## Outputs

`check_claims.py`: `claim_check.md` (verdicts, quotes, footing, conflicts, metric-definition
coverage, unclaimed numbers, instruction-like lines), `claim_results.csv` (one row per claim, with the
window the data states), `claim_check_summary.json`.

`build_pack.py`: `pack.md` (the pack, with the appendix "Where each number comes from" and, last, how to check it again), `deck.html`
(the slides), `claims.json`, `claim_check.md`, `claim_results.csv`, `claim_check_summary.json`,
`pack_summary.json` (inputs, data gaps, numbers not shown and why) and, with `--pptx`, `pack.pptx`
(plain text slides). On failure: `build_failures.md` and `build_failures.json` only.

In the CSV, a cell starting with `=`, `+`, `-`, `@` (or their full-width forms), a tab or a line break
gets a leading `'`; plain numbers are left alone.

Write to the user:

1. One line: how many claims, and how many TRUE, PARTIAL, FALSE, UNVERIFIED.
2. Every FALSE and PARTIAL with the stated value, the recomputed value and the fix.
3. UNVERIFIED claims with what would settle each.
4. Totals that don't foot, metrics stated twice, unclaimed numbers, instruction-like lines.

## Grounded in

- [Net revenue retention](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/net-revenue-retention.md)
- [Gross revenue retention](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/gross-revenue-retention.md)
- [Conflicting metric definitions](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/conflicting-metric-definitions.md)
- [Metric definition coverage](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/metric-definition-coverage.md)
- [Decks built by hand](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/decks-built-by-hand.md)
- [Runway](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/runway.md) and [LTV to CAC ratio](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/ltv-to-cac-ratio.md) (board metrics, from [reporting and dashboards](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/reporting-dashboards.md))
- [Net new ARR](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/net-new-arr.md) (other board metrics: `references/sources.md`)

## Lenses

- **Usage-based or hybrid pricing:** write the company's NRR definition in `definitions.json`,
  including how usage is annualised; a figure is then judged on that definition.
- **A company that reports NRR on a quarter:** set `"window": "quarter"` for NRR and GRR in
  `definitions.json`; quarter figures are then TRUE and the pack says "for 2026-Q4 alone".
- **Several names for one metric:** aliases ("NDR", "net dollar retention") share one conflict group,
  so two values under two names are caught.
