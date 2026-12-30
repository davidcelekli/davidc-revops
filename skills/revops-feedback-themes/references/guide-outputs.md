# Feedback themes: outputs and examples

What each output file holds, the review format, and the sample-data example commands. Paths are relative to the skill's folder.

## Outputs

- **`report.md`**: rules used, findings, themes ranked, gap / gated / shipped, overlap between themes, trend,
  connections to losses and renewals, text read as data, not assessed, data notes.
- **`themes.csv`**: one row per theme: class, accounts, items, sources, segments, loudest account and its share, ARR,
  renewing ARR, lost deals and amount (other currencies apart), plan with the feature, release date, trend, evidence.
- **`theme_accounts.csv`**: one row per theme and account: items, ARR, plan, segment, renewal, feature status.
- **`trend.csv`**, **`connections.csv`**, **`unmatched.csv`**.
- **`feedback_themes_summary.json`**: findings with id, severity, metric, definition, value, threshold, source and
  records; `feedback_match_rate`, `feature_gate_share`, revenue at risk by theme; overlaps; not assessed.

Review format:

```markdown
## Feedback themes: <period>
| Theme | Class | Accounts | ARR (renewing soon) | Lost deals | Evidence | Owner | Next step |
Not assessed: <checks and why>. Overlap: <accounts in more than one theme>.
```

## Examples

`examples/` is the output of the sample data, an invented software company. Run from this skill's folder:

```bash
python3 scripts/feedback_themes.py --feedback sample-data/feedback.csv --accounts sample-data/accounts.csv \
  --lost-deals sample-data/lost_deals.csv --entitlements sample-data/entitlements.csv \
  --releases sample-data/releases.csv --themes sample-data/themes.json --config sample-data/config.json \
  --as-of 2026-12-31 --out examples
python3 scripts/feedback_themes.py --prep --feedback sample-data/feedback.csv --accounts sample-data/accounts.csv \
  --lost-deals sample-data/lost_deals.csv --out examples/prep
```

`tools/make_feedback_themes_data.py` (repo root) regenerates the sample data and documents each planted finding. The
tests fail if `examples/` is stale.

