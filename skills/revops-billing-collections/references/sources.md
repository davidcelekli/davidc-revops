# Sources behind the rules

Read on 2026-12-11 through the RevOps wiki's source pages (publisher, title, date and URL as the wiki
records them in each page's `resource:`). Labels as in `method.md`. Ideas only: no code or text was
copied from any source. Where the wiki marks a rule as its own reasoning, `method.md` says "unsourced".

| Topic | What it supports | Publisher, title, date | URL |
|---|---|---|---|
| DSO benchmark and countback | SaaS median about 59 days, top quartile 38, all industries 56; countback method; card over 40% of the mix: about 1 day median delay vs about 15 under 20%; 500+ organisations, data period not stated [vendor] | Upflow, "State of B2B Payments 2024", 2024-07-12 | https://upflow.io/blog/business-to-business-payments/b2b-payment-insights |
| Ageing report; time zones | AR ageing groups unpaid balances by age; reports in UTC, charts in the account's zone; MRR leaves metered usage out [vendor] | Stripe, "Billing analytics" documentation, undated | https://docs.stripe.com/billing/subscriptions/analytics |
| Revenue leakage | spreadsheet usage billing and manual quote-to-contract transfer named as causes; leakage framed at 3-5% or more of revenue (analyst summary) [research] | MGI Research, "Revenue leakage", 2025-12-19 | https://mgiresearch.com/research/revenue-leakage/ |
| Commitment in advance, overage in arrears | committed usage apportioned monthly or delivered as used, plus monthly usage; overage monthly in arrears; RPO substantially all within 24 months [filing] | Datadog, Form 10-K for the year ended 2025-12-31, 2026 | https://www.sec.gov/Archives/edgar/data/1561550/000162828026008819/ddog-20251231.htm |
| Consumption timing, RPO definition, rollover | revenue as customers consume; capacity can roll over at renewal; consumption often exceeds commitments and leads to early renewals; RPO = deferred revenue + unbilled non-cancellable; 12-month share estimated from past consumption [filing] | Snowflake, 10-K for fiscal 2026, 2026-03-20 | https://www.sec.gov/Archives/edgar/data/1640147/000164014726000008/snow-20260131.htm |
| Burn window | ARR annualises 90 days of usage for direct customers, 30 for self-serve; customers control timing [filing] | MongoDB, 10-K for fiscal 2026, 2026-03-11 | https://www.sec.gov/Archives/edgar/data/1441816/000162828026016799/mdb-20260131.htm |
| Self-serve in arrears, sales-led annual | self-serve billed monthly in arrears, sales-led on annual contracts [filing] | MongoDB, 10-Q for the quarter ended 2026-10-31, 2026-12-01 | https://www.sec.gov/Archives/edgar/data/1441816/000162828026076464/mdb-20261031.htm |
| RPO exclusions | RPO excludes contracts billed in arrears; three-year terms [filing] | ServiceNow, 10-K for fiscal 2025, 2026-01 | https://www.sec.gov/Archives/edgar/data/1373715/000137371526000007/now-20251231.htm |
| RPO exclusions | RPO excludes pay-as-you-go; committed drawdown or pay-as-you-go [filing] | Confluent, Form 10-K FY2025, 2026-02-11 | https://www.sec.gov/Archives/edgar/data/1699838/000169983826000006/cflt-20251231.htm |
| Annual in advance, cRPO | annual invoices in advance on typical 30-day terms; cRPO reported with growth and currency effect [filing] | Salesforce, Form 10-K for fiscal 2026, 2026-03-02 | https://www.sec.gov/Archives/edgar/data/1108524/000110852426000060/crm-20260131.htm |
| Billings identity | billings = revenue + change in deferred revenue, less the change in unbilled receivables; billings grew 76%, or 60% without billing customers earlier [filing] | Okta, 10-K for fiscal 2022, 2022-03 | https://www.sec.gov/Archives/edgar/data/1660134/000166013422000010/okta-20220131.htm |
| Bookings vs billings | billings = revenue + change in deferred revenue; billings mixes new and renewal and moves with prepay length [practitioner] | Kellogg, "Bookings vs. Billings in a SaaS Company", 2018-05-10 | https://kellblog.com/2018/05/10/bookings-vs-billings-in-a-saas-company/ |
| Bookings definition | bookings are signed contract value; letters of intent and verbal agreements are not; bookings are not revenue [practitioner] | a16z, "16 Startup Metrics", 2015-08-21 | https://a16z.com/16-startup-metrics/ |
| Five steps | revenue as goods or services transfer; contract, obligations, price incl. variable consideration, allocation by stand-alone price, recognition [standard] | IFRS Foundation, "IFRS 15 Revenue from Contracts with Customers", 2014-05 | https://www.ifrs.org/issued-standards/list-of-standards/ifrs-15-revenue-from-contracts-with-customers/ |
| ASC 606 five steps | the US twin of the five steps [standard] | Deloitte, "Revenue recognition: the five steps", 2025-11-24 | https://www.deloitte.com/us/en/services/audit-assurance/articles/a-roadmap-to-applying-the-new-revenue-recognition-standard.html |
| Usage as variable consideration | minimums, their reset period and rates decide the treatment; a practical expedient for pure per-unit pricing [research] | Deloitte, "Accounting for cloud-based or hosted software arrangements with variable consideration", 2019-12-02 | https://www2.deloitte.com/content/dam/Deloitte/us/Documents/audit/us-audit-tech-alert-accounting-for-cloud-basedor-hosted-software-arrangements-with-variable-consideration.pdf |
| Payment terms priced | discount lowered 2.5 points per 15 days beyond net 30; no discount for monthly payers [company] | PostHog Handbook, "Contract rules", undated | https://posthog.com/handbook/growth/sales/contract-rules |
| Pay as you go in arrears | pay-as-you-go charged after use; credit granted a year at a time unless paid upfront [company] | PostHog Handbook, "Managing contracts", undated | https://posthog.com/handbook/growth/sales/contracts |
| Standard terms | 30 days from invoice in 62% of agreements; monthly billing 48%, annual 46% [vendor] | Common Paper, contract benchmark, second edition, 2024 | https://commonpaper.com/resources/contract-benchmark-2024-q1/ |
| Supplier set-up | a buyer can't pay a supplier it hasn't set up (banking, tax) [company] | GitLab Handbook, "Procurement", 2026-11-04 | https://handbook.gitlab.com/handbook/finance/procurement/ |
| Usage forecast streams | committed, expected and variable consumption forecast apart; commitment, consumption and run-out travel to the renewal owner [practitioner] | Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31 | https://revengine.substack.com/p/forecasting-in-a-usage-based-world |
| Marketplace private offers | private offers set price, terms and instalments; usage reverts to public rates when an offer ends [company] | AWS, "Preparing a private offer for your AWS Marketplace product", undated | https://docs.aws.amazon.com/marketplace/latest/userguide/private-offers-overview.html |
| Operator practice | net 30/60/90 terms; commitments with overage about 40-50% above the committed price; CRM passes billing parameters to billing [operator] | Operator interviews, anonymised, 2026-12-10 and 2026-12-11 (via the wiki) | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/billing-collections.md |
| CSV injection | neutralise cells starting with = + - @ tab or CR with a leading quote [practitioner] | OWASP, "CSV Injection" | https://owasp.org/www-community/attacks/CSV_Injection |
| Same burn rule in the pack | burn ratio, run-out and the 1.2 / 0.8 / 30-day defaults match `revops-renewals` | this pack | `skills/revops-renewals/references/method.md` |

Wiki pages read (the definitions and the auditor questions BIL-Q01 to BIL-Q10, FIN-Q01 to FIN-Q09):
`areas/billing-collections.md`, `areas/finance-revenue-recognition.md`, `areas/closed-won-handoff.md`
(revenue-recognition inputs), `metrics/days-sales-outstanding.md`, `metrics/unbilled-usage-rate.md`,
`metrics/commitment-burn-rate.md`, `metrics/bookings-billings-revenue.md`,
`metrics/remaining-performance-obligations.md`, `failure-modes/unbilled-usage.md`,
`failure-modes/overdue-invoices-not-chased.md`, `failure-modes/pricing-change-surprises-customers.md`,
`failure-modes/rpo-read-as-forecast.md`, under
https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/
