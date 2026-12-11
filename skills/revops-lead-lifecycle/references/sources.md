# Sources behind the rules

Taken from the wiki's source pages (`resource:` and `x-revops-published`) on 2026-12-11, except the OWASP row,
which is as cited in this pack's other skills (for example `revops-renewals`). Labels as in `method.md`. Ideas only: no code or text was copied from any source. [operator] rules come from the wiki's
anonymised operator interview, not a publication.

| Topic | What it supports | Publisher, title, date | URL |
|---|---|---|---|
| Hand-raiser routing and touch SLA; outcome by day 10 | route and alert a high-intent lead within 5 minutes, first contact within 1 business hour; by day 10 every lead is an SQL, disqualified with a reason, or recycled (some teams 14) [vendor] | ShoutEx, "Marketing and sales SLA", data checked 2026-09-26 | https://hub.shoutex.com/saas/marketing-sales-sla/ |
| MQL touch target | new MQLs answered within 2 working hours; no more than 10% of tasks past due [company] | GitLab Handbook, sales development response targets, modified 2026-12-01 | https://handbook.gitlab.com/handbook/sales/sales-development/ |
| AE acceptance window | AEs accept handed-off opportunities within 8 working hours; SDR goals on accepted opportunities [company] | GitLab Handbook, "Sales development", modified 2026-12-01 | https://handbook.gitlab.com/handbook/marketing/sales-development/ |
| MQL decision window and acceptance band; other tier targets | accept or reject each MQL within 24 hours with a reason; acceptance 70-90%; hot 15 minutes, standard 2 business hours [vendor] | The Pedowitz Group, "What SLAs should exist between sales and marketing", undated | https://www.pedowitzgroup.com/what-slas-should-exist-between-sales-and-marketing-revops-guide |
| Other tier targets | demo requests 4 hours, other MQLs 24 hours; rejection feedback within 48 hours [vendor] | The Pedowitz Group, "How to write a sales and marketing SLA both teams respect", 2026-04-23 | https://www.pedowitzgroup.com/blog/how-to-write-a-sales-and-marketing-sla-that-both-teams-actually-respect |
| Hot/warm example | hot MQLs 30 minutes, warm 60, with alerts [vendor] | Salesforce Admins, "Improve sales funnel velocity using Flow", 2024-10-24 | https://admin.salesforce.com/blog/2024/improve-sales-funnel-velocity-using-flow-automate-this |
| Scoring-review trigger | rejection above 30% for two months running starts a scoring audit (called a placeholder) [vendor] | Rework, "Marketing-sales SLA template", 2026-05-04 | https://resources.rework.com/libraries/marketing-sales-alignment/marketing-sales-sla-template |
| Why speed matters | trying within an hour: nearly 7x as likely to qualify as an hour later; 23% of 2,241 companies never replied [research] | Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", Harvard Business Review, 2011-03 | https://hbr.org/2011/03/the-short-life-of-online-sales-leads |
| Same, older | odds of contact 100x lower at 30 minutes than at 5 (odds ratios, not rates) [vendor] | InsideSales.com / MIT, "Lead Response Management Study" (summary), 2007-10 | https://www.mortech.com/hs-fs/hub/25649/file-13535879-pdf/docs/mit_study.pdf |
| Current practice | 1 of 114 companies emailed a demo request within 5 minutes; routing tools 3h32m vs nearly 13 hours [vendor] | Workato, "B2B lead response times across 114 companies", 2026-03-19 | https://workato.com/the-connector/lead-response-time-study |
| First match wins; default owner | assignment rules are checked in order, the first match wins, unmatched records go to a default owner [vendor docs] | Salesforce Help, "Set up assignment rules", undated | https://help.salesforce.com/s/articleView?language=en_US&id=service.creating_assignment_rules.htm&type=5 |
| Round robin behaviour | built-in rotation assigns evenly, only to active paid users [vendor docs] | HubSpot Knowledge Base, "Assign and rotate record owners using workflows", undated | https://knowledge.hubspot.com/workflows/assign-and-rotate-record-owners-using-workflows |
| Inactive owners | records owned by deactivated users found and reassigned on a schedule [vendor docs] | LeanData, "Reassigning records owned by inactive users", undated | https://leandata.com/resources/reassigning-inactive-owned-records |
| Stage vs status | lifecycle stage moves forward only; lead status holds working states (Attempted to Contact, Bad Timing...) [vendor docs] | HubSpot Knowledge Base, "Use contact and company lifecycle stages", 2026-10-20 | https://knowledge.hubspot.com/records/use-lifecycle-stages |
| Written stage definitions | agree common definitions first, signed by marketing and sales [company] | Forrester, "The Demand Waterfall: what sales operations needs to know", 2018-05-17 | https://www.forrester.com/blogs/demand-unit-waterfall-what-sales-operations-needs-to-know/ |
| Stage-rate benchmarks differ | MQL to SQL median 13.7%; 18.7% with written BDR-to-AE criteria vs 11.2% without (correlation) [vendor] | Visionary Marketing, "Demand gen funnel benchmarks 2026", 2026-04 | https://visionary-marketing.co.uk/blog/demand-gen-funnel-benchmarks-2026 |
| The "13%" figure | the oldest source measured lead to opportunity, not MQL to SQL [practitioner] | MarketScale, "The oldest source for the 13% MQL to SQL benchmark never mentions MQLs", 2026-11-24 | https://www.marketscale.com/industries/marketing-tech/the-oldest-source-for-the-13-mql-to-sql-benchmark-never-mentions-mqls |
| SDR ramp, quotas, pipeline per SDR | ramp about 3 months; median quota 10 meetings held or 6 converted (about 60% implied); $3.78M pipeline per SDR a year [survey] | The Bridge Group, "2025 SDR models and metrics report", 2025-02-06 | https://www.bridgegroupinc.com/research/2025-sdr-models-metrics-report-the-bridge-group |
| AI agent baseline | six weeks in shadow mode; conversion held flat against the human team (self-reported) [practitioner] | SaaStr, "Top 5 learnings from Vercel's COO", 2026 | https://saastr.com/top-5-learnings-from-vercels-coo-10-sdrs-down-to-1-a-5k-a-year-lead-agent-and-93-of-support-cases-handled-by-ai |
| Same | the agent judged on the human definition (self-reported) [practitioner] | Tunguz, "Vercel's AI sales agents", 2025-11-30 | https://www.tomtunguz.com/vercel-ai-sales-agents-jeanne-grosser/index.md |
| CSV injection | neutralise cells starting with = + - @ tab or CR [practitioner] | OWASP, "CSV Injection" | https://owasp.org/www-community/attacks/CSV_Injection |

## Operator rules (anonymised interview, via the wiki)

- Sales should accept roughly 70% or more of MQLs; every accepted lead ends with an outcome.
- Leads at owned accounts follow the account: a new team, net-new opportunity or unrelated product to the AE;
  the same team expanding the current agreement to the CSM. SDRs work only accounts no AE owns.
- Nurture carries a reason and a cooling period, then goes back to the start of the pipeline.

## Wiki pages used

- https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/connective/lead-lifecycle.md
- https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/sdr-bdr.md
- https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/lead-account-routing-spec.md
- Metrics: time-to-assignment, time-to-first-touch, unassigned-lead-rate, lead-disposition-coverage,
  mql-acceptance-rate, lead-distribution-balance, lead-reassignment-rate, recycled-lead-reactivation-rate,
  sdr-meeting-conversion-rate, pipeline-per-sdr, lead-stage-conversion-rate (under `.../wiki/metrics/`).
- Failure modes: slow-untiered-lead-response, unassigned-leads, opaque-routing-rules, uneven-lead-distribution,
  owned-account-leads-misrouted, undefined-lifecycle-stages, stage-and-status-mixed, no-recycle-path,
  sdr-handoff-without-criteria, ai-sdr-without-baseline (under `.../wiki/failure-modes/`).
