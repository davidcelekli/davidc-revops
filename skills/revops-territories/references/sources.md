# Sources behind the defaults

Read on 2026-12-05. Labels as in `method.md`. Vendor material supports the practice described, not
the size of any number. "(excerpt)" means only a search excerpt was read.

| Topic | What it supports | Source |
|---|---|---|
| ±15% band, disruption, size of the prize | right-sized territories within ±15% of ideal workload; 56% of 4,800 territories outside it; reassigned large accounts lost about 20%, accounts under $50K and large ones with a handover programme lost nothing; balance workload vs potential [research, 2000] | Zoltners and Lorimer: https://www.researchgate.net/publication/237539426_Sales_Territory_Alignment_An_Overlooked_Productivity_Tool |
| Balance vs disruption | balance and minimal disruption as conflicting objectives [research] (excerpt) | ISMS Practice Prize paper: https://pubsonline.informs.org/doi/pdf/10.1287/mksc.1050.0133 |
| CV thresholds, peer-group size, account loads | CV ≤ 0.25 target, ≥ 0.30 rebalance (Umbrex states these for workload per capacity; the pack adapts them to potential); suppress comparisons under 10 reps; SMB 150-300, mid-market 50-150, enterprise 15-40 [practitioner, weak: no data cited] | Umbrex: https://umbrex.com/resources/company-analysis/sales/territory-workload-balance/ |
| Fairness tests, rules of engagement, timing, capacity | similar TAM, 3-5x pipeline to quota; one rep, one segment; multinational rules; leaver options; no account unowned over a week; split credit; escalation; naming convention; hires after Q2 [practitioner] | Mostly Metrics: https://www.mostlymetrics.com/p/your-complete-guide-to-sales-territory |
| Design inputs and cadence | location, size, industry, intent, potential, seller expertise; realign annually; load maximums and segment breakpoints [consultancy] | Alexander Group: https://www.alexandergroup.com/insights/territory-design-the-gateway-to-increased-sales-productivity/ |
| Roll-up, books, locks | parent headcount sets the segment; subsidiaries go to the parent's rep; books of 60 / 50 / 45; no account with an open opportunity enters a book; reason for every rejected assignment [company] | Clay: https://www.clay.com/blog/sales-territory-planning |
| Size bands | under 100 / 100-999 / 1,000+ is common, with no universal rule [vendor] (excerpt) | https://martal.ca/smb-vs-enterprise-lb/ ; ZoomInfo: https://pipeline.zoominfo.com/sales/difference-between-smb-midmarket-enterprise-account-executives |
| Size by spend potential | employees, not firm counts, drive seat revenue [practitioner] | Tomasz Tunguz: https://tomtunguz.com/saas-segmentation/ |
| Territory types | geography, industry, size, product line, named accounts; hybrids [vendor] | Salesforce: https://www.salesforce.com/sales/performance-management/sales-territory-management/ |
| Capacity formula | ramped reps + ramping reps × ramp %, × quota × attainment [vendor] | QuotaPath: https://www.quotapath.com/blog/how-to-build-sales-capacity-model/ ; Lative: https://lative.ai/blog/what-is-a-sales-capacity-model/ |
| Reference numbers | 48% of reps at quota; median quota $960K (all B2B, 4.6x OTE); median SaaS quota $875K; average ramp 6.2 months [research firm] | Bridge Group 2026: https://www.bridgegroupinc.com/research/2026-ae-models-motions-metrics |
| Timing | plan in Q3 before targets land [vendor]; realign at quarter start, avoid mid-cycle changes [vendor] | Gradient Works: https://www.gradient.works/blog/revops-guide-to-territory-planning-in-2027 ; Gong: https://www.gong.io/blog/sales-territory-planning |
| Named accounts | start from the current relationship owner; change only with a reason [vendor] (excerpt) | ORM: https://orm-tech.com/glossary/territory-planning/ |
| Holdouts and house accounts | thin: unowned pool, house and partner-owned books mentioned without detail (excerpt) | https://www.weflow.ai/blog/revops-90-day-gtm-rollout-plan ; https://mkarreth.substack.com/p/ultimate-guide-to-sales-rules-of |
| Signed transition plans | acknowledgement of new books [practitioner] | RevOps Co-op: https://www.revopscoop.com/post/executing-a-territory-plan |
| Published practice | moving heads from over-capacity territories (Snowflake, 2023); continuity, "time and territory" (Okta, 2026 call); mid-market to self-serve (MongoDB, 2025 call) [company] | https://www.fool.com/earnings/call-transcripts/2023/08/23/snowflake-snow-q2-2024-earnings-call-transcript/ ; https://www.investing.com/news/transcripts/earnings-call-transcript-okta-beats-q1-fy2027-forecasts-stock-rises-93CH-4715698 ; https://www.fool.com/earnings/call-transcripts/2025/06/04/mongodb-mdb-q1-2026-earnings-call-transcript/ |
| Intervals on group rates | 95% Wilson score interval [convention] | E. B. Wilson (1927), "Probable inference, the law of succession, and statistical inference", *JASA* 22(158) |
| CSV formula safety | Prefix cells starting = + - @ tab CR with ' | OWASP, "CSV Injection": https://owasp.org/www-community/attacks/CSV_Injection |

Not used as benchmarks:
- Contiguo's "CV of attainment above 20%" (vendor, excerpt only);
- Alexander Group's 10-20% productivity claim;
- Fullcast's quota-back formula, which double-counts win rate and coverage.

No source gives a max/min ratio or Gini threshold, which is why 1.5 is a [pack default].

Check ideas prompted by B2B-revops-skills (MIT, Rutger Katz / Neon Triforce), revopsskills (MIT, Stan Rymkiewicz / DefaultHQ) and coreyhaines31/marketingskills; no thresholds adopted.
