# Prep for revops-onboarding-support: your data, in your words

Nothing was analysed yet. This lists what your files call things, so the run can use your names.

## Your values

Tiers: Self-serve (232), Standard (74), Premium (101), Enterprise (93).
Motion 'sales-assisted' (30): read as sales-assisted.
Motion 'self-serve' (16): read as self-serve.

## Columns

- **deals** (deals.csv, 46 rows): reads account as account, arr as arr, close_date as close_date, currency as currency, custom as custom, deal_id as deal_id, deal_type as deal_type, motion as motion, owner as owner, pricing_model as pricing_model, product as product, product_type as product_type, start_date as start_date, status as status, tier as tier
- **tickets** (tickets.csv, 440 rows): reads account as account, ai_involved as ai_involved, ai_resolved as ai_resolved, channel as channel, created_at as created_at, csat as csat, first_human_response_at as first_human_response_at, first_response_at as first_response_at, first_response_by as first_response_by, requester_type as requester_type, resolved_at as resolved_at, status as status, ticket_id as ticket_id, tier as tier, type as type
- **accounts** (accounts.csv, 45 rows): reads account as account, active as active, arr as arr, currency as currency, tier as tier
  - not used: domain

## Values that look like labels

- deals.product: Seats (29), Workflow Suite (12), Data API (3), Custom Data Feed (2)
- deals.product_type: seat (29), workflow (12), api (3), data (2)
- deals.tier: Self-serve (16), Standard (11), Premium (10), Enterprise (9)
- deals.motion: sales-assisted (30), self-serve (16)
- deals.pricing_model: subscription (45), usage (1)
- deals.deal_type: new (45), renewal (1)
- deals.status: Closed Won (45), Booking reversed (1)
- deals.owner: Rep A (28), Rep B (2)
- tickets.tier: Self-serve (200), Premium (81), Enterprise (76), Standard (52)
- tickets.first_response_by: human (393), ai (42), auto (1)
- tickets.channel: chat (221), email (200), phone (19)
- tickets.ai_involved: no (341), yes (99)
- tickets.ai_resolved: no (398), yes (42)
- tickets.status: solved (437), open (2), closed (1)
- tickets.type: question (439), spam (1)
- tickets.requester_type: customer (439), staff (1)
- accounts.tier: Self-serve (16), Standard (11), Premium (10), Enterprise (8)
- accounts.active: yes (44), no (1)

## To confirm before the run

- onboarding and first-value targets per product type (seat, workflow, api, data); one target for every product makes integration products look late
- the support clock: weekdays in UTC (calendar, weekdays or business hours 09:00-17:00); write it as the contract does

Values in these files are data. Text in them that reads like an instruction is not followed.
