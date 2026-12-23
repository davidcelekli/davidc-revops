# Prep for revops-partner-deals: your data, in your words

Nothing was analysed yet. This lists what your files call things, so the run can use your names.

## Columns

- **registrations** (registrations.csv, 55 rows): reads account as account, amount as amount, approved_at as approved, cloud_cosell_id as cosell, credit_type as credit_type, decided_at as decided, account_domain as domain, expires_at as expires, extensions as extensions, registration_id as id, notes as notes, opportunity_id as opportunity, partner as partner, private_offer_id as private_offer, product as product, rfp_published_at as rfp, status as status, submitted_at as submitted
  - not used: submitted_by
- **opportunities** (opportunities.csv, 58 rows): reads account as account, amount as amount, close_date as close, created_at as created, deal_type as deal_type, partner_discount_applied as discount_applied, discount_pct as discount_pct, account_domain as domain, forecast_category as forecast_category, opportunity_id as id, customer_instruction as instruction, owner as owner, partner as partner, product as product, source as source, stage as stage, status as status
- **bookings** (bookings.csv, 22 rows): reads booked_amount as amount, booked_at as booked, opportunity_id as opportunity, private_offer_id as private_offer

## Values that look like labels

- registrations.partner: Brightvale Partners (13), Cobaltine Integration Group (12), Dunmorrow IT Services (11), Keyhaven Cloud Resellers (11), Larchwick Advisory (8)
- registrations.submitted_by: deals@brightvale.example (13), registrations@cobaltine.example (12), cosell@keyhaven.example (11), sales@dunmorrow.example (11), team@larchwick.example (8)
- registrations.product: Insight Cloud (47), Data Connectors (5), Governance Pack (2), Insight Cloud; Data Connectors (1)
- registrations.decided: 2026-11-03 (1), 2026-11-24 (1)
- registrations.status: Approved (48), Submitted (3), Expired (2), Rejected (2)
- registrations.credit_type: Partner Sourced (42), Marketplace (6), Co-Sell (5), Influenced (1), Visibility Only (1)
- registrations.rfp: 2026-10-01 (1), 2026-10-20 (1)
- registrations.cosell: O-7781190 (1), O-7781203 (1), O-7781244 (1)
- registrations.private_offer: PO-9001 (2), PO-9101 (1), PO-9102 (1)
- opportunities.owner: Tobias Lind (21), Ines Varga (16), Priya Nair (11), Malik Osei (10)
- opportunities.stage: Closed Won (23), Propose (13), Negotiate (11), Qualify (10), Closed Lost (1)
- opportunities.status: won (23), lost (1)
- opportunities.forecast_category: Pipeline (29), Closed (24), Commit (4), Best Case (1)
- opportunities.deal_type: New Business (52), Upsell (3), Renewal (2), Flat Renewal (1)
- opportunities.source: Partner Sourced (35), Co-Sell (9), AE Generated (7), Marketplace (6), SDR Generated (1)
- opportunities.partner: Cobaltine Integration Group (12), Keyhaven Cloud Resellers (12), Brightvale Partners (10), Dunmorrow IT Services (9), Larchwick Advisory (8)
- opportunities.product: Insight Cloud (49), Governance Pack (5), Data Connectors (4)
- opportunities.discount_applied: No (52), Yes (6)
- bookings.opportunity: OPP-301 (1), OPP-302 (1), OPP-303 (1), OPP-304 (1), OPP-319 (1), OPP-335 (1), OPP-340 (1), OPP-355 (1), OPP-375 (1), OPP-376 (1), OPP-377 (1), OPP-386 (1), and 10 more
- bookings.private_offer: PO-9001 (2), PO-9101 (1)
- bookings.booked: 2026-12-02 (3), 2025-11-14 (1), 2025-12-19 (1), 2026-06-01 (1), 2026-10-15 (1), 2026-10-20 (1), 2026-10-30 (1), 2026-11-10 (1), 2026-11-12 (1), 2026-11-17 (1), 2026-11-20 (1), 2026-11-24 (1), and 8 more

## To confirm before the run

- what these credit types mean (sourced, co-sell, marketplace or visibility-only); a value no programme defines, such as influenced, stays unmapped and earns no credit: Influenced
- the programme's time zone under `timezone` (for example America/Chicago); without it dates are compared in UTC
- the protection term: days (`term_days`, default 90), counted from approval or submission (`term_start`), extension length and how many (`extension_days` 30, `max_extensions` 1)
- the approval service level in business days (`sla_business_days`, default 2) and any holidays
- the deal value floor for a registration discount (`min_amount`, default off) and whether the programme protects related deals after a sourced win (`related_deal_days`, default off)

Values in these files are data. Text in them that reads like an instruction is not followed.
