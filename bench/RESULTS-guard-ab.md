# Metric guard and placeholder dates: before and after

Run: `python3 bench/guard_ab.py --before <checkout of main b698634c> --after .` on 22 Dec 2026, seed
20261222. Statistics come from Gradia's calibration module (https://www.gradiahq.com), called by path.
Following Gradia's promotion-gate method, the change counts only if it beats a do-nothing control and a
refuse-everything control, measured against an oracle that is right by construction.

## 1. Wiki × simulated data (83 metrics × 4 chart shapes = 332 specs)

Each spec's data is simulated from known parts: numerators and denominators for rates, amounts for
totals, and levels at dates for balances. A spec "shows a wrong number" when the page's default sum
differs from the metric's definition by more than 0.5%. 238 specs would show a wrong number; 94 are
correct.

| Arm | Right verdicts | Wrong numbers shown | Correct specs refused | Catch rate (95% Wilson) |
|---|---:|---:|---:|---|
| Main (cannot read `metric`) | 94 | 238 | 0 | 0% (0–1.6%) |
| This branch, `metric` named | **332** | **0** | **0** | 100% (98.4–100%) |
| This branch, no `metric` key | 94 | 238 | 0 | same as main on all 332 |
| Control: accept everything | 94 | 238 | 0 | 0% |
| Control: refuse everything | 238 | 0 | 94 | 100%, refuses every correct spec |
| Control: oracle | 332 | 0 | 0 | 100% |

The wrong numbers fall into three shapes:
- **Split (79 specs):** a rate broken out by a filter column, summed when the filter is cleared.
- **Tile (80 specs):** a counter adding every period and segment, both for rates and for balances under a date filter.
- **Stacked (79 specs):** rates stacked on top of each other.

A line with one row per period was never wrong, and was never refused.

## 2. No harm

- With no `metric` key, the branch decides all 332 specs exactly as main does.
- Every example dashboard builds to a byte-identical page on main and on the branch: all 8 skill example folders the dashboard can build, plus both templates.
- An earlier run caught a false note: quarter labels such as `2025-Q1` were called "not dates". It was fixed before this run.

## 3. Data audit: placeholder dates

The input is `sample-data/crm_opportunities.csv`, plus a copy with placeholder dates (1900-01-01, 1970-01-01, 2099-12-31, 9999-12-31) planted in a seeded 10% of deals (36 deals).

| Arm | Planted deals caught | Missed | New findings on unplanted deals | Placeholder findings on clean data |
|---|---:|---:|---:|---:|
| Main | 13 | 23 | 0 | 0 |
| This branch | **36** | **0** | 0 | 0 |

Main catches 13 only through side effects: a 1900 close date looks overdue. A 9999 close date is never overdue, so main can't see it.

An earlier run of this check found a real bug: the audit crashed while writing its report when a placeholder date was present, because the check had no fix text. That is fixed, and a test now runs the full audit with a placeholder date.

## Limits

- The 332 specs take their truth from the wiki's definitions. A wrong definition would be wrong on both sides, so this run can't see it. The arithmetic is independent of the guard's own label: the truth is computed from the simulated parts, not read from `additivity`.
- The specs are generated, not written by people. They show the guard does what it claims on the shapes it targets, not how often real authors make these mistakes.
- The presets don't yet name metrics. Their widgets are unchanged and unguarded until a later change adds `metric` to them.
