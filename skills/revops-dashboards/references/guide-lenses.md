# Dashboards guide: lenses

How to set the spec for usage-based pricing, monthly plans and a team that watches one quarter, moved from SKILL.md. Paths in backticks are relative to the skill folder.

## Lenses

- **Usage-based or hybrid pricing:** if usage is annualised into ARR, say over how many days in the
  tile's `definition` (public companies use 30 to 90 days, and short windows swing more). The bridge
  has no usage line yet: put usage in expansion and contraction and say so in a note.
- **PLG or monthly plans:** give the bridge monthly periods (`2026-11`); the trailing window is then
  the last 12 months.
- **A team that watches one quarter:** `window: period` on the bridge and `window: quarter` on the
  tile and its target; the page labels it "not annualised" and never compares it with an annual
  benchmark.
