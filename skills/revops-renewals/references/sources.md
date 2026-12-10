# Sources behind the rules

Read on 2026-12-10: the GRR/NRR and NPS pages were fetched that day; the Wilson and OWASP rows are as cited in `revops-pipeline-forecast`'s sources; this pack's files were read in the repo. Labels as in `method.md`. Ideas only: no code or text was copied from any source.

| Topic | What it supports | Source |
|---|---|---|
| GRR and NRR | GRR = (starting - contraction - churn) / starting, with new business and expansion left out [vendor]; NRR = (starting + expansion - downgrades - churn) / starting [practitioner] | ChartMogul: https://chartmogul.com/saas-metrics/grr/ · First Round Review glossary: https://review.firstround.com/glossary/net-revenue-retention-nrr-definition.md |
| Same formulas in the pack | the dashboards' ARR bridge states NRR and GRR from start, expansion, contraction and churn per period; a test checks this skill matches it | `skills/revops-dashboards/scripts/revenue_types.py` (this pack) |
| Cohort retention | the cohort form (a fixed group's revenue now vs at its base) and the movement form give the same GRR [vendor] | ChartMogul: https://chartmogul.com/saas-metrics/grr/ |
| NPS groups | promoters 9-10, passives 7-8, detractors 0-6 [company] | Bain & Company: https://www.bain.com/insights/introducing-the-net-promoter-system-loyalty-insights/ |
| Wilson interval | score interval for a proportion, sound at small n and near 0% or 100% [research] | Wilson, E. B. (1927), JASA 22(158): 209-212 · NIST/SEMATECH e-Handbook 7.2.4.1: https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm |
| CSV injection | neutralise cells starting with = + - @ tab or CR with a leading quote [practitioner] | OWASP: https://owasp.org/www-community/attacks/CSV_Injection |
| Business-day notice | counting business days back needs the governing holiday calendar, so no date is given | `skills/revops-doc-extract` (this pack): it skips the notice deadline for business days for the same reason |
| Health dimensions and weights | product adoption, outcomes, relationship, support and commercial signals weighted 30/25/20/15/10; green/yellow/red at 80 and 60; open-ticket and payment tiers. The weights and cut-offs are the agent's own and unsourced, so here they are [pack default] | agency-agents, `specialized/customer-success-manager.md` (MIT) |
| Renewal timeline | renewal work starting at T-90, with T-60 and T-30 checkpoints [pack default buckets] | agency-agents, `specialized/customer-success-manager.md` (MIT) |
| Champion departure | a champion leaving is a red risk event on its own; an executive sponsor quiet for more than 60 days is a risk [pack default 60 days] | agency-agents, `specialized/customer-success-manager.md` and `sales/sales-account-strategist.md` (MIT) |
| Notices within the agreement's terms | a notice only works within the notice authority and channel the executed agreement sets; it can't change the agreement's standing terms | ECC, `skills/master-agreement-generator` (MIT) |
