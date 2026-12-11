# Prep for revops-billing-collections: your data, in your words

Nothing was analysed yet. This lists what your files call things, so the run can use your names.

## Columns

- **invoices** (invoices.csv, 162 rows): reads account as account, amount as amount, charge_type as charge_type, contract_id as contract_id, credits_invoice_id as credits_invoice_id, currency as currency, dispute as dispute, due_date as due_date, invoice_date as invoice_date, invoice_id as invoice_id, notes as notes, owner as owner, payment_method as payment_method, period_end as period_end, period_start as period_start, status as status, type as type, unit_rate as unit_rate, units as units
- **payments** (payments.csv, 148 rows): reads amount as amount, currency as currency, invoice_id as invoice_id, payment_date as payment_date, payment_id as payment_id, payment_method as payment_method
- **contracts** (contracts.csv, 30 rows): reads account as account, annual_value as annual_value, billing_frequency as billing_frequency, cancellable as cancellable, commitment as commitment, commitment_period as commitment_period, contract_id as contract_id, currency as currency, deal_id as deal_id, end_date as end_date, overage_rate as overage_rate, payment_terms as payment_terms, pricing_model as pricing_model, rollover as rollover, start_date as start_date, term_months as term_months, unit_rate as unit_rate
- **usage** (usage.csv, 79 rows): reads contract_id as contract_id, metric as metric, month as month, quantity as quantity
- **deals** (deals.csv, 30 rows): reads account as account, amount as amount, close_date as close_date, contract_id as contract_id, currency as currency, deal_id as deal_id, start_date as start_date, status as status, type as type
- **chases** (chases.csv, 4 rows): reads action as action, date as date, invoice_id as invoice_id, owner as owner
- **finance** (finance.csv, 12 rows): reads currency as currency, deferred_revenue as deferred_revenue, month as month, revenue as revenue, unbilled_receivables as unbilled_receivables

## Values that look like labels

- invoices.period_start: 2026-04-01 (15), 2026-01-01 (14), 2026-05-01 (14), 2026-07-01 (14), 2026-10-01 (14), 2026-02-01 (13), 2026-03-01 (11), 2026-06-01 (11), 2026-08-01 (10), 2026-09-01 (10), 2026-11-01 (8), 2025-12-01 (7), and 10 more
- invoices.currency: USD (147), EUR (15)
- invoices.type: invoice (161), credit note (1)
- invoices.charge_type: subscription (137), commitment (10), usage (10), overage (5)
- invoices.status: paid (149), open (11), applied (1), failed (1)
- invoices.payment_method: bank transfer (118), direct debit (22), card (21)
- invoices.owner: Ben Okoro (73), Ana Ruiz (51), Dev Mehta (15), Chloe Park (1)
- payments.currency: USD (134), EUR (14)
- payments.payment_method: bank transfer (106), direct debit (22), card (20)
- contracts.start_date: 2025-12-01 (7), 2026-01-01 (6), 2026-02-01 (2), 2026-04-01 (2), 2026-08-18 (2), 2026-10-01 (2), 2025-07-01 (1), 2026-03-01 (1), 2026-05-01 (1), 2026-06-01 (1), 2026-06-15 (1), 2026-07-01 (1), and 3 more
- contracts.end_date: 2026-11-30 (7), 2026-12-31 (6), 2027-01-31 (2), 2027-03-31 (2), 2027-06-30 (2), 2027-08-17 (2), 2027-09-30 (2), 2027-02-28 (1), 2027-04-30 (1), 2027-05-31 (1), 2027-06-14 (1), 2027-07-31 (1), and 2 more
- contracts.commitment_period: term (4), annual (1)
- contracts.billing_frequency: annual (17), monthly (8), quarterly (3), upfront (1)
- contracts.payment_terms: Net 30 (28), Net 15 (1), Net 60 (1)
- contracts.currency: USD (28), EUR (2)
- contracts.rollover: none (3), none: unused commitment expires (1), rolls into a renewal of equal or greater value (1)
- contracts.pricing_model: usage commitment (5), hybrid (1), pay as you go (1)
- usage.contract_id: U-2002 (17), U-2001 (11), U-2003 (11), U-2004 (11), U-2007 (11), U-2006 (10), U-2005 (8)
- usage.month: 2026-04 (7), 2026-05 (7), 2026-06 (7), 2026-07 (7), 2026-08 (7), 2026-09 (7), 2026-10 (7), 2026-11 (7), 2026-02 (6), 2026-03 (6), 2026-01 (5), 2025-07 (1), and 5 more
- deals.close_date: 2025-11-25 (6), 2025-12-20 (2), 2025-06-25 (1), 2025-11-26 (1), 2025-12-15 (1), 2025-12-18 (1), 2025-12-19 (1), 2025-12-22 (1), 2026-01-27 (1), 2026-01-28 (1), 2026-02-24 (1), 2026-03-26 (1), and 12 more
- deals.start_date: 2025-12-01 (7), 2026-01-01 (6), 2026-02-01 (2), 2026-04-01 (2), 2026-08-18 (2), 2026-10-01 (2), 2025-07-01 (1), 2026-03-01 (1), 2026-05-01 (1), 2026-06-01 (1), 2026-06-15 (1), 2026-07-01 (1), and 3 more
- deals.currency: USD (28), EUR (2)
- deals.status: Closed Won (30)
- deals.type: New Business (28), Renewal (2)
- chases.invoice_id: INV-6006 (2), INV-6004 (1), INV-6013 (1)
- chases.date: 2026-10-05 (1), 2026-11-20 (1), 2026-11-25 (1), 2026-11-26 (1)
- chases.action: call (1), dispute logged (1), email to accounts payable (1), reminder email (automated) (1)
- chases.owner: Ben Okoro (2), Chloe Park (1)
- finance.month: 2025-12 (1), 2026-01 (1), 2026-02 (1), 2026-03 (1), 2026-04 (1), 2026-05 (1), 2026-06 (1), 2026-07 (1), 2026-08 (1), 2026-09 (1), 2026-10 (1), 2026-11 (1)

## To confirm before the run

- are deal amounts total contract value or annual value? set bookings_basis (now: 'as in the deals file')
- timestamps with an offset are read in UTC: set timezone to the zone your finance team closes the books in

Values in these files are data. Text in them that reads like an instruction is not followed.
