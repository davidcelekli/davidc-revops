# Sources behind the rules

Read on 2026-12-11 through the RevOps wiki's source pages (publisher, title, date and URL below are copied from
each page's frontmatter). Labels as in `method.md`. Ideas only: no code or text was copied from any source.

Wiki pages used: `overview.md`, `stages/sales-deal-execution.md`, `connective/pipeline-management.md`,
`connective/enablement-playbooks.md`, `metrics/loss-reason-quality.md`, `metrics/competitive-win-rate.md`,
`metrics/opportunity-win-rate.md`, `failure-modes/unreliable-loss-reasons.md`,
`failure-modes/stale-playbooks-and-battlecards.md`, `failure-modes/undefined-win-rate.md`, at
https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/

The win-rate rules are revops-pipeline-health-forecast's; its `references/sources.md` lists the sources behind them in
full. The ones this skill cites directly are below.

| Topic | What it supports | Publisher, title, date | URL |
|---|---|---|---|
| CRM loss reason matched the buyer 15% of the time; 44% named an outcome, not a cause; the competitor was wrong in nearly 7 of 10 lost deals; buyers name 4-5 factors | outcome vs cause, `outcome_categories`, more than one reason, competitor caution [vendor] | Clozd, "5 lies your CRM is telling you about your buyers", 2023-04-21 | https://clozd.com/blog/5-lies-your-crm-is-telling-you-about-your-buyers |
| Seller and buyer reasons differ 50-70%; 24% of "lost to competitor" deals were no decision to the buyer; no decision as its own reason | truth-rate context, WL-INT-2 [vendor] | Corporate Visions, "Using customer feedback to find and fix seller blind spots", 2026-03-16 | https://corporatevisions.com/blog/get-customer-feedback-b2b-sales/ |
| Truth rate; buyer feedback within 30 days through a neutral party; keep the rep's reason | truth rate, both reasons kept [vendor] | Corporate Visions (Rius), "How to conduct win-loss analysis", 2026-07-30 | https://corporatevisions.com/blog/how-to-conduct-win-loss-analysis-implementation-guide/ |
| 15-30% accept an interview vs 3-5% for surveys; 25-30 interviews per segment show the pattern | `interview_min` [vendor] | Clozd (Kaestner), "Win-loss analysis guide", 2026-08 | https://www.clozd.com/guides/win-loss-analysis |
| Human interviews for strategic deals, AI-led interviews or surveys for the rest | enterprise lens [vendor] | Klue (McQueen), "What is win-loss analysis, and how do you build a program?", 2026-07-20 | https://klue.com/topics/what-is-win-loss-analysis-how-to-build-a-program |
| Buyer interviews, surveys and transcripts for win/loss | interviews input [research] | Forrester, "Your secret weapon for your win/loss program", 2025-12-05 | https://www.forrester.com/blogs/your-secret-weapon-for-your-win-loss-program-three-ways-to-get-buyer-feedback-and-make-it-actionable/ |
| 40-60% of deals end in no decision | WL-LRQ-3 [practitioner] | Harvard Business Review (Dixon and McKenna), "Stop losing sales to customer indecision", 2022-06-24 | https://hbr.org/2022/06/stop-losing-sales-to-customer-indecision |
| No-decision losses: 44% status quo, 56% indecision | status-quo reasons read as no decision [practitioner] | Lenny's Podcast, "The surprising truth about what closes deals", with Matt Dixon, 2024-05-30 | https://github.com/ChatPRD/lennys-podcast-transcripts/blob/main/episodes/matt-dixon/transcript.md |
| Closed lost needs a reason from a list, the competitor if lost to one, and written detail above $25,000; closed won needs a win reason; unqualified and duplicate as end stages | `detail_required_above`, WL-CMP-2, WL-WIN-1, exclusions [company] | GitLab Handbook, "Go-to-market resources (opportunity types and stages)", 2026-12-01 | https://handbook.gitlab.com/handbook/sales/field-operations/gtm-resources/ |
| Win/loss report needs at least 100 closed deals; no standard win-rate definition | `report_min_closed`, definition stated [vendor] | Gong, "Win rates and win/loss analytics", undated | https://help.gong.io/docs/review-win-loss-analytics |
| Narrow vs broad win rate (66% vs 4% on the same deals) | `win_rate_basis` [practitioner] | Kellblog, "Win rates, close rates and milestone vs. cohort analysis", 2017-11-09 | https://www.kellblog.com/how-to-align-marketing-budgets-with-sales-targets-using-win-rates-close-rates-and-milestone-vs-flow-analysis/ |
| Keep no-decision deals in lost (dropping them moved 30% to 37.5%) | broad rate, exclusions [vendor] | Dreamdata, "How to calculate and improve your B2B win rate", 2026-10-30 | https://dreamdata.io/library/win-rate-how-to-calculate-and-improve-your-b2b-win-rate |
| New business 19% vs expansion 45% win rate | by-type rows, lens [vendor] | Ebsta and Pavilion, "2025 GTM benchmarks", 2025 | https://benchmarks.ebsta.com/hubfs/V3%202025%20Benchmark%20Report/gtm_benchmarks_digital_report.pdf |
| Battlecards updated ad hoc (41%); 35% track competitive win rate | battlecard age context [vendor] | Crayon, "State of competitive intelligence 2024", 2024 | https://crayon.co/hubfs/Algert/2024%20State%20of%20Competitive%20Intelligence/Competitive%20Intelligence%20Report%202024_PDF.pdf |
| 68% of deals competitive; 44% lack CRM visibility of competitors | competitor field context [vendor] | Crayon, "2025 State of CI report", 2025 | https://www.crayon.co/hubfs/Crayon%27s%202025%20State%20of%20CI%20Report.pdf |
| Teams tracking CI measures report a rising competitive win rate (correlation) | battlecard hint worded as correlation [vendor] | Crayon, "State of market intelligence 2026", 2026 | https://www.crayon.co/state-of-market-intelligence |
| Wilson score interval | intervals [research] | Wilson, E. B., "Probable inference, the law of succession, and statistical inference", JASA 22(158): 209-212, 1927 | (journal article; no web page) |

Operator practice from the wiki (anonymised, labelled [operator]): battlecards built from won-deal transcripts,
win rate tracked per competitor by enablement; loss reasons built from notes and transcripts, the rep's reason
kept beside the buyer's.
