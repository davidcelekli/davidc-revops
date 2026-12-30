# Renewals: outputs and lenses

Every output file and summary key, the chat summary order, and the lenses detected from the data. Paths are relative to the skill's folder.

## Outputs

`renewals-report/`: `report.md` (missed notice windows, notices due soon, accounts needing action,
open renewal calendar, traps, uplift, usage commitments, watch list, retention, past renewals, data notes),
`renewal_calendar.csv`, `at_risk.csv` (a `tier` column: action or watch), `uplift.csv` (with `escalator_pct` and
`short_of_escalator_amount`), `usage_burn.csv` (when there is usage or a commitment),
`retention.csv` (a `grain` column: month, quarter, cohort or trailing_12m; `window`, `window_start`, `window_end`
and `currency` columns) and
`renewals_summary.json` (also `missed_notice_windows`, `notices_due_soon`, `at_risk_action`,
`watch_list`, `uplift.below_escalator`, `usage` (with `measured_against`), `retention.headline` (the trailing
12-month NRR and GRR), `retention.quarterly`, `retention.latest_quarter` and `health.backtest` with its verdict),
`health_matrix.json` and `health_matrix.md` (with signals or contacts; in fitted mode also `health_matrix` in the
summary and a `## Health matrix` section in the report), and with `--opportunities`
`renewal_opportunities.csv`, `expansion_ownership.csv`, `opportunities` in the summary and a report section. Where the
inputs exist: `adoption_depth.csv`, `contact_gaps.csv` and `churn_reasons.csv` (`adoption_depth`,
`contact_only_at_renewal` and `churn_not_classified` in the summary). In the CSVs, a text cell starting with `=`, `+`, `-`,
`@` (or their full-width forms), a tab or a carriage return gets a leading `'`; numbers, negative
ones too, are unchanged.

Summarise in chat: the missed notice windows first, then notices due soon and the other traps, uplift over cap, below
escalator or not applied, usage commitments that need an early renewal or are burning slowly, at-risk accounts renewing
soonest with the back-test verdict, the retention trend, then conflicts the user must settle.

## Lenses (detected from the data, or set in the config)

| Lens | How it is detected | What changes |
|---|---|---|
| Usage-based or hybrid pricing | a `commitment` on the contract (or `usage_commitment` in a document), or rows in `--usage` | burn ratio, run-out date, early-renewal and slow-burn lists |
| Pay as you go | usage rows with a blank commitment, or `pricing_model` "pay as you go" | no burn; the consumption trend is shown |
| Seat or flat subscription | `pricing_model` seat, subscription or flat | no burn check |
| Enterprise or complex renewals | none: set `notice_horizon_days` (180 by default, the T-180 step) and `buckets` | how early missing notice periods surface |
| Self-serve (renews in billing) | a contract row with no renewal date | counted by hand (no date to place it); retention and the back-test still read its movements; no renewal opportunity expected |
| Pricing in the health matrix | `pricing` in the profile (detected from the data when absent, flags only) | seat: seat utilisation; usage or hybrid: consumption vs commitment (burn); services-heavy: milestone progress; marketplace: transaction volume. A stated pricing leaves out signals that don't fit |
| Motion | `motion` in the profile | PLG or hybrid: active users trend and expansion-ready usage; a PLG action row (route to a person) |
| Segment | `segment` in the profile | SMB: pooled, automated red action; enterprise: sponsor and relationship action, and a "few renewals: review each churn" note |
| Product type | `product` in the profile (API detected from an api_keys signal) | API, data or infrastructure: active keys, products used, integrations live |

