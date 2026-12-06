# Sample data

Every company, rep, contact and amount here is made up. Company domains end in `.example`; a few
prospects and contacts use public free-mail domains (gmail.com and similar) on purpose, so the
free-mail checks have something to find. Each generator is deterministic: same seed, same files.

| Files | Skill | Generator |
|---|---|---|
| `customers.csv`, `lost_deals.csv`, `prospects.csv` | revops-icp-scoring | `tools/make_sample_data.py` (seed 7) |
| `deals.csv`, `price_book.csv`, `invoices.csv` | revops-deal-desk | `tools/make_sample_data.py` |
| `territory_accounts.csv`, `territory_reps.csv`, `territory_history.csv` | revops-territories | `tools/make_territories_data.py` |
| `pipeline_opportunities.csv`, `pipeline_targets.csv`, `pipeline_stage_history.csv`, `pipeline_close_date_history.csv`, `pipeline_snapshots.csv`, `pipeline_forecast_calls.csv` | revops-pipeline-forecast | `tools/make_pipeline_data.py` |
| `crm_opportunities.csv`, `crm_accounts.csv`, `crm_contacts.csv`, `crm_contact_roles.csv`, `crm_fields.csv`, `crm_users.csv`, `crm_stages.csv` | revops-data-audit | `tools/make_audit_data.py` |
| `revenue_arr_movements.csv`, `revenue_arr_bridge.csv`, `revenue_retention.csv`, `revenue_closed_won_daily.csv`, `revenue_forecast_tiers.csv`, `revenue_targets.csv`, `revenue_pipeline_coverage.csv`, `revenue_at_risk.csv`, `journey_touchpoints.csv`, `journey_milestones.csv` | revops-dashboards (revenue overview) | `tools/make_revenue_data.py` |

Each generator plants known problems (duplicates, discount clusters, a concentrated book, a
late-moving forecaster and so on) so the reports have findings, and the tests check that each one
is found. Header-only versions of every input are in each skill's `templates/` folder. The
dashboards in `examples/dashboards/` are drawn from these files by `tools/make_dashboard_examples.py`.
