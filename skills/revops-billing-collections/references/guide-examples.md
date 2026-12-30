# Billing and collections: examples and grounding

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The sample data, the worked run and the wiki pages the skill is grounded in, moved verbatim from SKILL.md.

## Examples

- `examples/data/`: invented sample files (invented names, `.example` domains only) built by
  `tools/make_billing_collections_data.py`, with planted problems and decoys listed in its docstring.
- `examples/report/`: the full run on them (18 findings: an unbilled overage month, overage billed at the
  committed rate, a 75-day invoice nobody chased, a missing quarterly invoice, a won deal never invoiced,
  double billing after a move to contract, a reconciliation gap, and more).
- `examples/prep/`: the prep run on the same files.
- Asked "is all our usage billed?": run with `--contracts` and `--usage`, then report the unbilled usage rate
  with its months and amounts, and the contracts that could not be assessed and why.

## Grounded in

- Billing and collections: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/billing-collections.md
- Finance and revenue recognition: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/finance-revenue-recognition.md
- Days sales outstanding: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/days-sales-outstanding.md
- Unbilled usage rate: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/unbilled-usage-rate.md
- Bookings, billings and revenue: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/bookings-billings-revenue.md
- Remaining performance obligations: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/remaining-performance-obligations.md
