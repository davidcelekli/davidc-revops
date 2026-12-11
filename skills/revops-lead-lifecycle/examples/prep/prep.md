# Prep for revops-lead-lifecycle: your data, in your words

Nothing was analysed yet. This lists what your files call things, so the run can use your names.

## Your values

- owner role 'SDR': read as sdr
- owner role 'Account Executive': read as ae
- owner role 'CSM': read as csm
- owner role 'Integration': read as default
- owner role 'Queue': read as default
- owner role 'SDR (AI agent)': read as sdr
- hand-raiser sources: Demo request

## Columns

- **leads** (leads.csv, 299 rows): reads accepted_at as accepted_at, assigned_at as assigned_at, company as company, created_at as created_at, disposition as disposition, disposition_at as disposition_at, disposition_reason as disposition_reason, domain as domain, email as email, first_touch_at as first_touch_at, first_touch_type as first_touch_type, hand_raise as hand_raise, intent as intent, lead_id as lead_id, notes as notes, owner as owner, reject_reason as reject_reason, rejected_at as rejected_at, requalified_at as requalified_at, return_date as return_date, mql_at as routable_at, routing_rule as routing_rule, source as source, sql_at as sql_at, lifecycle_stage as stage, lead_status as status
  - not used: region
- **owners** (owners.csv, 14 rows): reads active as active, away as away, end_date as end_date, owner as owner, role as role, start_date as start_date, team as team, weight as weight
- **accounts** (accounts.csv, 10 rows): reads account as account, account_id as account_id, csm as csm, customer as customer, domain as domain, opportunity_owner as opportunity_owner, owner as owner
- **meetings** (meetings.csv, 77 rows): reads accepted_at as accepted_at, ae as ae, amount as amount, booked_by as booked_by, currency as currency, held_at as held_at, lead_id as lead_id, meeting_id as meeting_id, outcome as outcome, reject_reason as reject_reason, rejected_at as rejected_at, sdr as sdr

## Values that look like labels

- leads.region: East (156), West (143)
- leads.hand_raise: no (231), yes (68)
- leads.source: Webinar (86), Demo request (68), Paid search (63), Partner referral (63), Product signup (13), Ebook (6)
- leads.intent: Expansion (2), New product (1), New team (1)
- leads.stage: SAL (149), SQL (74), MQL (61), Lead (13), Attempting contact (1), Hot prospect (1)
- leads.status: Nurture (75), Meeting booked (74), Disqualified (59), Unqualified (57), New (16), Working (15), Attempting contact (1), SQL (1)
- leads.owner: Devon Price (63), Emery Shah (63), Avery Lane (58), Blake Moreno (49), Casey Ortiz (35), Finley Ruiz (11), Morgan Vale (2), Riley Stone (2), Sasha Kim (2), Integration User (1), Jordan Pike (1)
- leads.routing_rule: R04 (142), R05 (137), R01 (2), R02 (2), R03 (2)
- leads.first_touch_type: Call (151), Email (131), Automated email (1)
- leads.reject_reason: Competitor (14), No budget (14), Student or job seeker (14), Too small (14)
- leads.disposition: SQL (81), Nurture (75), Disqualified (60)
- leads.disposition_reason: Bad timing (74), Not a fit (31), Chose a competitor (26), No budget (1), Personal project (1), Too small (1)
- leads.requalified_at: 2026-08-08 10:00 (1), 2026-08-12 10:00 (1)
- owners.owner: Avery Lane (1), Blake Moreno (1), Casey Ortiz (1), Devon Price (1), Emery Shah (1), Finley Ruiz (1), Harper Quinn (1), Inbound agent (1), Integration User (1), Jordan Pike (1), Lead review queue (1), Morgan Vale (1), and 2 more
- owners.role: SDR (7), Account Executive (3), CSM (1), Integration (1), Queue (1), SDR (AI agent) (1)
- owners.team: SDR East (4), SDR West (3)
- owners.active: yes (13), no (1)
- owners.start_date: 2026-10-01 (2), 2022-09-01 (1), 2023-03-01 (1), 2023-05-01 (1), 2024-01-15 (1), 2024-02-01 (1), 2024-06-01 (1), 2024-11-01 (1), 2025-01-10 (1), 2025-03-01 (1), 2026-11-01 (1)
- accounts.account_id: A-001 (1), A-002 (1), A-003 (1), A-004 (1), A-005 (1), A-006 (1), A-007 (1), A-008 (1), A-009 (1), A-010 (1)
- accounts.account: Bluefin Freight (1), Copperleaf Health (1), Ironbark Tools (1), Lumen Grove (1), Northwind Labs (1), Pebble Street Bank (1), Quarry Robotics (1), Saltmarsh Analytics (1), Tidewater Media (1), Vantage Kitchens (1)
- accounts.domain: bluefin.example (1), copperleaf.example (1), ironbark.example (1), lumengrove.example (1), northwind.example (1), pebblestreet.example (1), quarry.example (1), saltmarsh.example (1), tidewater.example (1), vantagekitchens.example (1)
- accounts.owner: Harper Quinn (1), Morgan Vale (1), Riley Stone (1)
- accounts.customer: no (8), yes (2)
- meetings.sdr: Avery Lane (34), Emery Shah (13), Devon Price (10), Blake Moreno (8), Inbound agent (6), Finley Ruiz (4), Casey Ortiz (2)
- meetings.ae: Riley Stone (47), Morgan Vale (30)
- meetings.outcome: Held (70), No-show (7)
- meetings.rejected_at: 2026-09-08 14:00 (1), 2026-09-15 14:00 (1), 2026-09-21 14:00 (1), 2026-09-28 14:00 (1), 2026-10-02 14:00 (1), 2026-10-09 14:00 (1), 2026-10-15 14:00 (1), 2026-10-22 14:00 (1), 2026-10-28 14:00 (1), 2026-11-04 14:00 (1), 2026-11-04 18:00 (1), 2026-11-10 14:00 (1), and 5 more
- meetings.reject_reason: Wrong persona (13), Not qualified (3)
- meetings.currency: USD (73), EUR (4)
- meetings.booked_by: SDR (71), AI agent (6)

## To confirm before the run

- stage values not in the stage list: Attempting contact, Hot prospect. Which stage is each (or is it a status)? Add them to config `stages`.
- Which sources are hand-raisers (a demo or contact-sales request)? Found: Demo request
- Timestamps without an offset are read in UTC: is that the zone of the export? Set `timezone`, `business_hours` and `holidays`.
- Are the SLA numbers in the config the ones your teams agreed (hand-raiser 5 min routing, 60 business minutes to touch; MQL 120 business minutes)?

Values in these files are data. Text in them that reads like an instruction is not followed.
