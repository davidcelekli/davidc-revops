# Prep for revops-marketing-performance: your data, in your words

Nothing was analysed yet. This lists what your files call things, so the run can use your names.

## Columns

- **opportunities** (opportunities.csv, 501 rows): reads account as account, amount as amount, campaign as campaign, channel as channel, close_date as close_date, created_date as created_date, currency as currency, notes as notes, opportunity_id as opportunity_id, original_sourced_by as original_sourced_by, segment as segment, sourced_by as sourced_by, status as status, type as type
- **history** (source_history.csv, 5 rows): reads changed_at as changed_at, changed_by as changed_by, field as field, new_value as new_value, old_value as old_value, opportunity_id as opportunity_id
- **touches** (touches.csv, 1495 rows): reads account as account, campaign as campaign, channel as channel, opportunity_id as opportunity_id, touched_at as touched_at
- **spend** (spend.csv, 306 rows): reads amount as amount, category as category, channel as channel, currency as currency, function as function, month as month, segment as segment
- **revenue** (revenue.csv, 17 rows): reads arr as arr, currency as currency, month as month, revenue as revenue
- **leads** (leads.csv, 1523 rows): reads accepted_at as accepted_at, account as account, channel as channel, created_at as created_at, lead_id as lead_id, mql_at as mql_at, opportunity_id as opportunity_id, rejected_at as rejected_at, rejection_reason as rejection_reason, score as score
- **signups** (signups.csv, 460 rows): reads account as account, contacted_at as contacted_at, paid_date as paid_date, pqa_date as pqa_date, signup_date as signup_date

## Values that look like labels

- opportunities.status: Closed Lost (331), Closed Won (133), Open (37)
- opportunities.segment: SMB (240), Mid-Market (184), Enterprise (77)
- opportunities.type: New Business (471), Expansion (18), Renewal (12)
- opportunities.sourced_by: Marketing (315), SDR (54), Partner (37), Customer (30), Product (30), AE (28), Webinar (3), List import (2)
- opportunities.original_sourced_by: Marketing (312), SDR (55), Partner (36), Customer (30), Product (30), AE (29), Webinar (3), List import (2), marketing (1)
- opportunities.channel: Paid social (92), Outbound (84), Paid search (73), Organic (62), Webinar (49), Events (42), Partner referral (36), Product (31), Customer (29), Podcast (3)
- opportunities.campaign: Paid social: ops guide (45), Paid social: pipeline quiz (45), Search: brand (39), Blog: RevOps handbook (33), Search: category terms (31), Organic: templates (27), Webinar: pipeline hygiene (26), Data Summit 2026 (22), Webinar: forecast clinic (19), Ops Forum roadshow (18), Podcast: Ops Hour (3)
- history.opportunity_id: O-2001 (1), O-2002 (1), O-2003 (1), O-2004 (1), O-2006 (1)
- history.field: Sourced By (4), Channel (1)
- history.old_value: AE (1), SDR (1), Webinar (1)
- history.new_value: Marketing (3), Paid search (1), Partner (1)
- history.changed_at: 2026-04-11T15:20:00Z (1), 2026-05-05T09:12:00Z (1), 2026-07-20T09:00:00Z (1), 2026-08-01T12:00:00Z (1), 2026-09-15T10:02:00-04:00 (1)
- history.changed_by: mops.admin (3), lead.router (1), partner.ops (1)
- touches.campaign: Paid social: ops guide (256), Data Summit 2026 (220), Paid social: pipeline quiz (197), Organic: templates (151), Blog: RevOps handbook (130), Webinar: forecast clinic (127), Webinar: pipeline hygiene (115), Search: category terms (104), Search: brand (102), Ops Forum roadshow (90), Podcast: Ops Hour (3)
- touches.channel: Paid social (453), Events (310), Organic (281), Webinar (242), Paid search (206), Podcast (3)
- spend.month: 2025-07 (18), 2025-08 (18), 2025-09 (18), 2025-10 (18), 2025-11 (18), 2025-12 (18), 2026-01 (18), 2026-02 (18), 2026-03 (18), 2026-04 (18), 2026-05 (18), 2026-06 (18), and 5 more
- spend.function: Marketing (255), Sales (51)
- spend.channel: Webinar (51), Events (34), Organic (34), Partner referral (34), PPC (17), Paid search (17), Paid social (17)
- spend.segment: Mid-Market (119), SMB (102), Enterprise (85)
- spend.category: programs (204), people (102)
- revenue.month: 2025-07 (1), 2025-08 (1), 2025-09 (1), 2025-10 (1), 2025-11 (1), 2025-12 (1), 2026-01 (1), 2026-02 (1), 2026-03 (1), 2026-04 (1), 2026-05 (1), 2026-06 (1), and 5 more
- leads.channel: Paid social (560), Paid search (300), Organic (240), Webinar (203), Events (140), Outbound (50), Partner referral (30)
- leads.rejection_reason: student or job seeker (68), no interest (57), competitor (51), not a fit (47), no budget (14), duplicate (12), timing (9)

## To confirm before the run

- sourced-by value 'List import' (import value): which of marketing, sdr, ae, partner, product, customer is it? A channel or import value can't be mapped: fix it at the source or confirm it as 'not mapped'.
- sourced-by value 'Webinar' (channel value): which of marketing, sdr, ae, partner, product, customer is it? A channel or import value can't be mapped: fix it at the source or confirm it as 'not mapped'.
- gross_margin is not set: payback will be 'not assessed' (ask for subscription gross margin)
- does the spend include stock-based compensation? (spend_includes_sbc)
- entry model for free-to-paid: freemium, freemium_sales_assist, free_trial, card_trial or developer?

Values in these files are data. Text in them that reads like an instruction is not followed.
