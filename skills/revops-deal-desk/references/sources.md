# Sources behind the defaults

Read on 2026-12-05. Vendor material supports the practice described, not the size of any number.

| Topic | What it supports | Source |
|---|---|---|
| Deal desk scope and trigger | definition, intake → review → routing → handoff; trigger = order-form errors and approval delays [vendor] | Salesforce: https://www.salesforce.com/blog/sales/deal-desk/ |
| Deal desk role and metrics | quote-to-cash role, deal margin, contract error rate [vendor] | Zuora: https://www.zuora.com/guides/what-is-a-deal-desk |
| Starting a deal desk | audit last year's deals; process, committee, systems [vendor] | RevOps.io: https://www.revops.io/blog/deal-desk-framework |
| Service levels | response vs decision SLA, completeness gate, median/p90, parallel approvals, give-get [practitioner] | Umbrex: https://umbrex.com/resources/deal-desk-playbook/approvals-slas-and-decision-quality-faster-without-getting-sloppy/ |
| Public example | first response within 6 business hours, escalation at 24 hours; 8 h 16 min average over 12,278 cases in one quarter; 95% first-time finance approval target [company] | GitLab Handbook, "Deal Desk" (2026-10-12): https://handbook.gitlab.com/handbook/sales/field-operations/sales-operations/deal-desk/ · GitLab Handbook, "deal desk and order management KPI results" (2024-08-16): https://handbook.gitlab.com/handbook/sales/field-operations/sales-operations/deal-desk-order-mgmt-kpis/ · wiki: https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/deal-desk-turnaround-time.md |
| Approval tiers | tiered approvals by discount % [company docs] | HubSpot: https://knowledge.hubspot.com/quotes/quote-approval-use-cases-and-commonly-used-properties |
| Approval rule logic | condition-based approval rules [company docs] | Salesforce Trailhead: https://trailhead.salesforce.com/content/learn/modules/advanced-approvals-for-admins/manage-approval-logic-with-approval-rules-conditions-and-variables |
| Example bands | under 10 / 10-20 / over 20 [vendor] | Resonate: https://www.resonatehq.com/blog/hubspot-approval-workflows |
| Discount vs win rate | break-even arithmetic; round, high discounts signal weak process; trade, don't cut [practitioner] | Winning by Design: https://winningbydesign.com/resources/research/the-relationship-between-discount-and-win-rate/ |
| Dispersion and reason codes | variance explained by price drivers; reason code per discount [practitioner] | Ibbaka: https://oleander-parsnip-c6hh.squarespace.com/ibbaka-market-blog/saas-discounting-practices-and-pricing |
| Win rate by band | analysis set incl. quarter-end spike [practitioner] | Umbrex: https://umbrex.com/resources/company-analysis/sales/discount-impact-on-win-rate/ |
| Quarter-end effect | lower win rates at quarter end (2017, general B2B) [vendor] | InsideSales Labs via Sales Growth: https://salesgrowth.com/cost-of-quarter-end-discounting/ |
| Multi-year discount | 10-20% extra is typical; more gives up downstream revenue [practitioner] | SaaStr: https://www.saastr.com/how-big-a-discount-should-i-give-for-multi-year-deals/ |
| 30% line | discounts above 30% erode lifetime value (2014, ~30 companies, read as a summary) [practitioner] | McKinsey: https://www.mckinsey.com/capabilities/growth-marketing-and-sales/our-insights/how-much-value-did-you-give-away-to-close-your-last-saas-deal |
| Leakage points | unbilled escalators, out-of-policy discounts, amendments, start dates [vendor] | Conga: https://conga.com/node/11891 · Sentra: https://www.sentra.app/articles/revenue-leakage-unbilled-revenue · Zuora: https://www.zuora.com/guides/how-to-detect-and-prevent-revenue-leakage/ · DealHub: https://dealhub.io/blog/quote-to-revenue/why-quotes-order-forms-and-invoices-dont-match/ |
| Reconciliation practice | same-date exports, billing start required [vendor] | Orb: https://www.withorb.com/blog/saas-revenue-reconciliation |
| No-negotiation model | public pricing, no one-off discounts [company] | Atlassian: https://www.atlassian.com/blog/innovation/8-principles-to-guide-your-saas-pricing-strategy |
| Invoice status and credit notes | void/draft/failed/uncollectible not billed; credit notes and refunds net against billed (idea only, no code) | ECC skills customer-billing-ops and finance-billing-ops (MIT) |
| Intervals on small-sample rates | report n and an interval, not a bare rate, when counts are small (idea only) | retentioneering (Apache-2.0) |
| Price realization | value-weighted net / list by period, segment and rep (idea only) | agency-agents specialized-pricing-analyst (MIT) |
| CSV formula safety | neutralise cells that start with = + - @ in exported CSVs (idea only) | pstack show-me-your-work (MIT) |
| Contract shapes | committed capacity billed annually in advance, usage in arrears [company filings] | Snowflake 10-K: https://www.sec.gov/Archives/edgar/data/1640147/000164014726000008/R11.htm · Datadog 10-K: https://www.sec.gov/Archives/edgar/data/1561550/000156155024000009/ddog-20231231.htm |
| One-time fees are not annual recurring value | `net_annual` / `list_annual` leave implementation and setup fees out; reported in `one_time_fees`; retention and ARR exclude one-off amounts [practitioner] | Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27: https://kellblog.com/2016/12/27/a-fresh-look-at-how-to-measure-saas-churn-rates ; wiki [net-revenue-retention](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/net-revenue-retention.md), [bookings-billings-revenue](https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/metrics/bookings-billings-revenue.md) |


## Added from the RevOps wiki (2026-12-11)

Each row names the source behind a changed default or definition and the wiki page that collects it.
The skill copies the rule; it never reads the wiki at run time.

| Topic | What it supports | Source | Wiki page |
|---|---|---|---|
| A limit is "up to" (at the limit stays in the tier) | reps up to 20% off list, management levels up to 30, 40 and 60% [research]; approval above 25% to the sales manager [vendor] | Ian Larkin, "The cost of high-powered incentives", HBS working paper 13-073, 2013-02-20: https://www.hbs.edu/ris/Publication%20Files/13-073_cbb24c28-9e84-47d9-8a32-f01b73cfda13.pdf · Salesforce Trailhead, "Configure sales approval steps" (undated): https://trailhead.salesforce.com/content/learn/modules/workflow-optimization-with-advanced-approvals/configure-sales-approval-steps-and-stage-exit-condition | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/discount-approval-matrix.md |
| Tiers per segment | "keep one table per segment"; a published spend ladder with no discount on monthly plans [company] | PostHog Handbook, "Contract rules" (undated): https://posthog.com/handbook/growth/sales/contract-rules | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/discount-approval-matrix.md · https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/deal-desk.md |
| Non-standard terms and custom lines need approval | every non-standard element approved on the quote, re-approved after a change [company]; all financially significant terms to finance before signature [filing] | GitLab Handbook, "Sales order processing" (2026-12-01): https://handbook.gitlab.com/handbook/sales/field-operations/order-processing/ · Evolv Technologies, 10-K for fiscal 2025 (2026-03): https://www.sec.gov/Archives/edgar/data/1805385/000180538526000012/evlv-20251231.htm | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/side-terms-outside-deal-desk.md · https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/custom-deal-without-feasibility-check.md |
| Roadmap and custom terms as review terms | a deal that depends on a future release needs several stakeholders' approval, executives included [company] | GitLab Handbook, "Deal Desk" (2026-10-12): https://handbook.gitlab.com/handbook/sales/field-operations/sales-operations/deal-desk/ | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/deal-desk.md |
| Waived or cut uplift needs approval | matrix row "renewal uplift waived or capped"; "treat removing an uplift as a discount" is the wiki's reasoning, unsourced | wiki template and page only | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/templates/discount-approval-matrix.md · https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/deal-desk.md |
| Usage billed in arrears is not overbilling | commitment billed in advance, overage monthly in arrears [filing]; capacity contracts and on-demand use billed in arrears [filing] | Datadog, Form 10-K for the year ended 2025-12-31 (2026): https://www.sec.gov/Archives/edgar/data/1561550/000162828026008819/ddog-20251231.htm · Snowflake, 10-K for fiscal 2026 (2026-03-20): https://www.sec.gov/Archives/edgar/data/1640147/000164014726000008/snow-20260131.htm | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/areas/billing-collections.md · https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unbilled-usage.md |
| Usage billing needs the meter and the contract rate | spreadsheet usage billing named as a cause of revenue leakage [research] | MGI Research, "Revenue leakage" (2025-12-19): https://mgiresearch.com/research/revenue-leakage/ | https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unbilled-usage.md |

Removed: the "T2D3 matrix" citation for the default tiers (not in any listed source) and "within 24
hours of signature" in the billing-start recommendation (no source).

Not used as benchmarks: vendor leakage percentages, unsourced SaaS quarter-end discount figures,
and staffing ratios attributed to analysts without a primary source.

Check ideas prompted by B2B-revops-skills (MIT, Rutger Katz / Neon Triforce), revopsskills (MIT, Stan Rymkiewicz / DefaultHQ) and coreyhaines31/marketingskills; no thresholds adopted.

These
checks are the pack's own, with [pack default] numbers: discounts bunched under an approval line,
the effective discount with free months, exceptions granted again and again, and discount expiry.
