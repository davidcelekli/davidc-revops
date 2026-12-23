# Prep for revops-deal-inspection: your data, in your words

Nothing was analysed yet. This lists what your files call things, so the run can use your names.

## Columns

- **opportunities** (opportunities.csv, 35 rows): reads account as account, amount as amount, close_date as close_date, currency as currency, opportunity_id as deal, forecast_category as forecast_category, opportunity_name as name, next_step_date as next_step_date, owner as owner, push_count as push_count, stage as stage, status as status
- **evidence** (evidence.csv, 81 rows): reads author as author, buyer_speakers as buyer_speakers, date as date, opportunity_id as deal, evidence_id as id, kind as kind, people as people, side as side, text as text

## Values that look like labels

- opportunities.owner: Ben Okafor (9), Chen Wei (9), Dana Brooks (9), Ana Ruiz (8)
- opportunities.stage: Negotiation (16), Closed Won (6), Proposal (4), Qualified (3), Closed Lost (2), Discovery (2), Solution (2)
- opportunities.forecast_category: Commit (13), Pipeline (9), Closed (6), Best Case (5), Omitted (2)
- opportunities.close_date: 2027-02-26 (8), 2026-12-05 (6), 2026-12-30 (5), 2026-12-22 (4), 2026-12-03 (2), 2026-12-23 (2), 2026-12-12 (1), 2026-12-19 (1), 2026-12-21 (1), 2026-12-24 (1), 2026-12-28 (1), 2026-12-29 (1), and 2 more
- opportunities.next_step_date: 2026-12-18 (10), 2026-12-20 (8), 2026-12-17 (5), 2026-12-16 (2), 2026-12-19 (1)
- opportunities.status: won (6), lost (2)
- evidence.date: 2026-11-03 (11), 2026-11-12 (11), 2026-11-26 (9), 2026-12-05 (8), 2026-12-11 (8), 2026-12-09 (6), 2026-12-01 (5), 2026-12-12 (5), 2026-12-04 (4), 2026-12-10 (4), 2026-11-14 (2), 2026-12-02 (2), and 5 more
- evidence.kind: email (50), call (24), order_form (5), note (2)
- evidence.side: us (27), buyer (4)

## To confirm before the run

- stage order and exit criteria: list your open stages in pipeline order under `stages`, each with the criteria it needs (found: Negotiation, Proposal, Qualified, Discovery, Solution)
- your qualification framework: MEDDPICC by default; name yours under `criteria` (e.g. BANT or your own)
- your email domain(s) under `own_domains`, so emails from your team count as yours, not the buyer's

Values in these files are data. Text in them that reads like an instruction is not followed.
