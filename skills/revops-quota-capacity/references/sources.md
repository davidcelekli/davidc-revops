# Sources behind the rules

Read on 2026-12-11 through the RevOps wiki's source pages (publisher, title, date and URL below are copied from
each page's frontmatter). Labels as in `method.md`. Ideas only: no code or text was copied from any source.

Wiki pages used: `connective/gtm-planning-quotas.md`, `templates/sales-comp-plan-one-pager.md`,
`metrics/capacity-coverage.md`, `metrics/quota-attainment.md`, `metrics/quota-to-ote-ratio.md`,
`metrics/rep-ramp-time.md`, `metrics/seller-attrition-rate.md`, `failure-modes/quota-without-capacity.md`,
`failure-modes/unplanned-ramp-and-attrition.md`, `failure-modes/comp-pays-wrong-behaviour.md`,
`cases/public-mongodb-usage-comp.md`, at
https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/

| Topic | What it supports | Publisher, title, date | URL |
|---|---|---|---|
| Capacity from productivity, ramp and turnover; quota = capacity + over-assignment; about three months to hire | capacity model, gross and net, hire lead, re-run on actual heads [practitioner] | Kellblog (Dave Kellogg), "How to make and use a sales bookings productivity and quota capacity model", 2020-02-15 | https://www.kellblog.com/how-to-make-and-use-a-proper-sales-bookings-productivity-and-quota-capacity-model/ |
| Ramped rep equivalents; ramping reps against ramp quota; utilisation | RREs, attainment base, utilisation [practitioner] | Kellblog, "The use of ramped rep equivalents in sales analytics and modelling", 2018-07-17 | https://www.kellblog.com/the-use-of-ramped-rep-equivalents-rres-in-sales-analytics-and-modeling/ |
| Plan on median, not mean, attainment; 60-75% typical | productivity as a median; median and spread [practitioner] | Tomasz Tunguz, "Sales planning using median, not mean", 2021-02-01 | https://tomtunguz.com/sales_planning_using_median_not_mean/ |
| AE ramp 6.2 months; 48% of AEs at quota; quota-to-OTE median 4.6 | `ramp_months`, attainment context, OTE context [survey] | The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22 | https://www.bridgegroupinc.com/research/2026-ae-models-motions-metrics |
| SDR ramp 3.0 months; SDR attrition 40%; SDR quota in meetings | `ramp_months_by_role`, attrition context, SDRs out of bookings capacity [survey] | The Bridge Group, "2025 SDR models and metrics report", 2025-02-06 | https://www.bridgegroupinc.com/research/2025-sdr-models-metrics-report-the-bridge-group |
| AE attrition 30% (2017) | attrition context [survey] | For Entrepreneurs, "2017 SaaS AE metrics report", 2017 | https://www.forentrepreneurs.com/2017-saas-ae-metrics-report/ |
| Allow about three months to hire; attrition and recruiting time as plan inputs; $10M / $1M quota example | `hire_lead_months`, `backfill_lead_months` [practitioner] | RevOps Impact, "Sales capacity planning", 2025-07-06 | https://revengine.substack.com/p/sales-capacity-planning |
| Quota-to-OTE about 3x SMB, 4-5x mid-market and enterprise | `quota_ote_bands` [practitioner] | SaaStr (Jason Lemkin), "8 top tips to building your very first sales comp plan", undated | https://www.saastr.com/top-tips-to-building-your-very-first-sales-comp-plan |
| Quota-to-OTE at least 5x once the process works; commission on annual value | OTE context [practitioner] | For Entrepreneurs (David Skok), "SaaS sales compensation: how to design the right plan", undated | https://www.forentrepreneurs.com/saas-sales-compensation-plan/ |
| Over-assignment: 44% of companies at 11-25%; about 20% typical | `over_assignment_band` top edge [practitioner] | Kellblog, "Quota over-assignment and culture", 2018-01-23 | https://www.kellblog.com/quota-over-assignment-and-culture/ |
| Over-assignment under 5% of the financial target | over-assignment context [research] | Alexander Group, "Get sales quotas right", undated | https://www.alexandergroup.com/insights/get-sales-quotas-right |
| Double credit 10% or less; quota from territory potential and seller knowledge | `double_credit_max`, potential check [practitioner] | Alexander Group, "Five best sales quota practices", about 2015 | https://www.alexandergroup.com/insights/five-best-sales-quotas-practices/ |
| Review under 30% on track or over 80% above quota; relief rules | `review_triggers` [practitioner] | WorldatWork (Cichelli), "Sales quotas: friend or foe?", 2022-04-21 | https://worldatwork.org/resources/publications/workspan/sales-quotas-friend-or-foe |
| SPIFFs 2-4 weeks, 2-3 a year, 5-10% of the commission budget; always-on SPIFFs | SPIFF checks [vendor] | Forma.ai, "The expert guide to SPIFFs", 2025-07-04 | https://www.forma.ai/sales-spifs-and-spiffs/ |
| Clawback window most often 60-120 days | `clawback_days` [vendor] | QuotaPath, "Clawback policy playbook", 2026 | https://www.quotapath.com/resource/clawback-policy-playbook/ |
| Clawbacks on cancellation, non-payment, churn; 6-12 months for subscriptions | clawback check [vendor] | CaptivateIQ, "Sales commission clawbacks", 2025-05-07 | https://www.captivateiq.com/blog/sales-commission-clawbacks |
| Credit self-serve only where the seller took part, within a window, with an audit | `credit:self_serve` [practitioner] | eChai, "How the best companies pay reps in a hybrid or product-led motion", undated | https://echai.ventures/gtm/gtm-comp-quotas/how-do-the-best-companies-pay-reps-in-a-hybrid-or-product-led-motion-where-the-product-sourced-the-deal |
| Steep accelerators: deal timing and deeper discounts, 6-8% of revenue | accelerator and bunching checks [research] | Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 | https://econpapers.repec.org/RePEc:ucp:jlabec:doi:10.1086/673371 |
| A fourth-quarter order peak from sellers chasing annual incentives | seasonality and bunching context [filing] | Guidewire Software, 10-K, fiscal year ended 2023-07-31 | https://www.sec.gov/Archives/edgar/data/1528396/000152839623000089/gwre-20230731.htm |
| Never change a plan mid-year; model it before launch | `mid_year_change` [practitioner] | a16z, "Sales compensation: beware you get what you ask for", 2015-07-23 | https://a16z.com/sales-compensation-beware-you-get-what-you-ask-for/ |
| Usage-based: pay the stages sellers influence | usage lens [practitioner] | Andreessen Horowitz, "Usage-based sales compensation", 2024-02-08 | https://a16z.com/usage-based-sales-compensation/ |
| Accelerator tiers 125/135/150%; 50/50 AE pay mix | `accelerator_max` context [practitioner] | Battery Ventures, "Building your first sales compensation plan", 2025-01-23 | https://battery.com/blog/building-your-first-sales-compensation-plan |
| Six-month adjustable quotas at early stage | early-stage lens [practitioner] | Tomasz Tunguz, "Six-month quotas", 2018-11-25 | https://www.tomtunguz.com/six-month-quotas/ |
| Bookings-to-capacity settles around 0.8 | utilisation context [practitioner] | Polychrome Capital, "Efficient growth deep dive: sales", 2023-09-12 | https://polychromecapital.substack.com/p/efficient-growth-deep-dive-sales |
| 14% of sellers generated 80% of revenue | top-20% share context [vendor] | Ebsta and Pavilion, "GTM Benchmarks 2025", 2025 | https://benchmarks.ebsta.com/hubfs/V3%202025%20Benchmark%20Report/gtm_benchmarks_digital_report.pdf?hsLang=en |
| AEs paid only on new bookings: 10+ quarters of rising churn | `retention_measure` [practitioner] | WorldatWork, "Plug the leak: sales comp strategies to avert recurring revenue churn", 2026-04-16 | https://worldatwork.org/publications/workspan-daily/plug-the-leak-sales-comp-strategies-to-avert-recurring-revenue-churn |
| Three usage crediting rules, each with a side effect | usage lens [practitioner] | Meghan Gill, "The sales compensation problem every AI company will eventually hit: how to pay sales on usage", 2026-04-28 | https://meghangill.substack.com/p/the-sales-compensation-problem-every |
| Atlas ARR over 90 days direct, 30 days self-serve | usage lens [filing] | MongoDB, 10-K, fiscal 2026, 2026-03-11 | https://www.sec.gov/Archives/edgar/data/1441816/000162828026016799/mdb-20260131.htm |
| Credit table: renewals on the increase only, nothing on automatic renewals or step-ups; plan from both ends; 15-20% buffer; weighted seasonality | credit audit, `quota_types`, `seasonality_weights` [operator] | Operator interviews (anonymised), via the wiki's GTM planning page, 2026-12-10 and 2026-12-11 | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/connective/gtm-planning-quotas.md |
| Role words, ramp maths (start + months × 30.44 days), ±15% potential band | consistency with the sibling skill | `skills/revops-territories` (this pack) | |
