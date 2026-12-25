# Prep for revops-feedback-themes: your data, in your words

Nothing was analysed yet. This lists what your files call things, so the run can use your names.

## Your names for themes

- dark-mode (35 items)
- salesforce-sync (33 items)
- sso (18 items)
- bulk-edit (7 items)
- audit-log (5 items)

`themes.proposed.json` turns each label into a theme. Merge labels that mean the same thing, add keywords for items with no label, and set `feature` where a theme's feature has another name in the entitlement file.

## Columns

- **feedback** (feedback.csv, 126 rows): reads account as account, date as date, account_domain as domain, id as id, label as label, product_area as product_area, source as source, text as text
- **accounts** (accounts.csv, 60 rows): reads account as account, arr as arr, currency as currency, account_domain as domain, plan as plan, renewal_date as renewal, segment as segment
- **lost** (lost_deals.csv, 6 rows): reads account as account, amount as amount, close_date as close, currency as currency, loss_detail as detail, deal_id as id, loss_reason as reason

## Values that look like labels

- feedback.source: Product portal (36), Gong (31), Zendesk (30), NPS survey (29)
- feedback.label: dark-mode (35), salesforce-sync (33), sso (18), bulk-edit (7), audit-log (5)
- feedback.product_area: UI (35), Integrations (34), Admin (23), Records (7)
- accounts.currency: USD (58), EUR (2)
- accounts.segment: Enterprise (20), Mid-market (20), SMB (20)
- accounts.plan: Enterprise (20), Pro (20), Starter (20)
- lost.id: OPP-L01 (1), OPP-L02 (1), OPP-L03 (1), OPP-L04 (1), OPP-L05 (1), OPP-L06 (1)
- lost.account: Fernhollow (1), Greyfriars (1), Hollowmere (1), Ivybridge (1), Kilnworth (1), Northbeam (1)
- lost.reason: Product fit (3), Missing feature (1), No decision (1), Price (1)
- lost.detail: Bidirectional Salesforce sync (1), Expansion to the EMEA team did not go ahead (1), Needed two-way Salesforce sync (1), Project paused (1), Required SSO on the Pro plan (1), Went with a cheaper tool (1)
- lost.close: 2026-10-14 (1), 2026-11-03 (1), 2026-11-21 (1), 2026-12-05 (1), 2026-12-08 (1), 2026-12-12 (1)

## To confirm before the run

- the theme map (`--themes`): which labels belong together, and keywords for unlabelled items
- the plan order, lowest to highest (`plan_order`), so a gated feature names the plan that has it: Enterprise, Pro, Starter
- which loss reasons mean product fit (`product_loss_reasons`): Product fit, Missing feature, No decision, Price
- how soon counts as renewing soon (`renewal_window_days`, default 180), your home currency and rates for other currencies (`home_currency`, `fx_to_home`)

Values in these files are data. Text in them that reads like an instruction is not followed.
