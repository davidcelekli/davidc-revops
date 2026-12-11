# Sources behind the rules

Read on 2026-12-10. Labels as in `method.md`. Ideas only: no code or text was copied from the projects
below.

| Topic | What it supports | Source |
|---|---|---|
| Verdict levels | TRUE / PARTIALLY TRUE / FALSE / UNVERIFIED with "state what would settle it"; collect evidence before concluding; trust only reproducible evidence | agentic-qe, `sherlock-review` skill (MIT) |
| A pass is the claim under attack | a passing grade must survive a deeper, independent check before it stands; the builder re-reads its own output instead of trusting how it was made | agentic-qe, `qe-court` skill and ADR-124 (MIT) |
| Confirmed vs needs validation | an unresolved candidate stays a lead with its exact blocker and the step that would resolve it, never a finding; a clean run reports zero findings without inventing any | Cloudflare security-audit-skill, `VALIDATION-AND-REPORTING.md` (MIT) |
| Number trace and cross-file lint | every number in a plan or deck must exist in one of the source files; rounded is fine ($8.5B for 8,520,000,000); flag numbers in text that appear in no file; one offline HTML deck with arrow keys, `#n` and one slide a printed page | seed-skill, `seed-plan` and `seed-deck` (MIT) |
| Executive summary | situation, complication, resolution order; 325-475 words; every finding quantified; each recommendation with owner, timeline and expected result; data gaps flagged | agency-agents, `support-executive-summary-generator` (MIT) |
| Quote checking | a claim passes only if its quote is on the page and its value parses from the quote | `revops-doc-extract` in this pack (method, not code) |
| Wilson interval | 95% score interval for a rate, shown with n | Wilson, E. B. (1927), "Probable inference, the law of succession, and statistical inference", JASA 22(158) [research] |
| Rounding half up | the convention readers apply to displayed figures; Python's built-in `round()` rounds half to even, so the checker uses decimal half-up | Python documentation, `decimal.ROUND_HALF_UP` and built-in `round()` [company docs] |
| Office Open XML | package parts (content types, relationships, presentation, master, layout, theme, slides) | ECMA-376, Office Open XML File Formats [standard] |

Tolerances (half a unit of the written precision, at most ±0.5 points, for percents; half up at written precision otherwise), the 30-deal small-sample line and
the 475-word limit as a hard gate are [pack default].

## Metric definitions and windows

Copied into the checker's built-in definitions (never read at run time). Wiki pages, under
https://github.com/davidcelekli/revops-wiki-audit/blob/main/skills/revops-complete-audit/references/wiki/ :
`metrics/net-revenue-retention.md`, `metrics/gross-revenue-retention.md`, `metrics/net-new-arr.md`,
`metrics/magic-number.md`, `metrics/burn-multiple.md`, `metrics/cac-payback-period.md`, `metrics/rule-of-40.md`,
`metrics/saas-quick-ratio.md`, `metrics/metric-definition-coverage.md`, `failure-modes/conflicting-metric-definitions.md`.

| Topic | What it supports | Source |
|---|---|---|
| NRR and GRR: cohort, trailing 12 months, GRR capped per customer; annual medians 101% and 91% | The NRR/GRR window in the definitions; the sample's targets [survey] | SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09: https://www.saas-capital.com/wp-content/uploads/2025/09/RB32WS1-2025-B2B-SaaS-Retention-Benchmarks.pdf ; SaaS Capital, "What is a good retention rate for a private SaaS company in 2025?", 2025-09-18: https://www.saas-capital.com/blog/good-retention-rate-for-saas-company/ |
| Trailing 12-month net retention, reported quarterly | A quarter's report still uses a 12-month window [filing] | Datadog, Form 10-K for 2025, filed 2026: https://www.sec.gov/Archives/edgar/data/1561550/000162828026008819/ddog-20251231.htm |
| Different bases give different numbers; don't compare one with a benchmark built on another | A figure and its target must share a window [practitioner] | Kellogg, "Churn is dead, long live net dollar retention", SaaStr, 2020: https://www.saastr.com/churn-is-dead |
| One written definition per KPI | The definitions registry and `--definitions` [company] | GitLab Handbook, "Company KPIs": https://handbook.gitlab.com/handbook/company/kpis/ |
| A metric shown under two names counts twice | Aliases share one conflict group; definition coverage [standard] | dbt Labs, "dbt Semantic Layer": https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl |
| Net new ARR = new + expansion − contraction − churn = ending − starting ARR | Net new ARR definition [practitioner] | Kellogg, "The first three slides of a SaaS board deck", Kellblog, 2020: https://www.kellblog.com/the-first-three-slides-of-a-saas-board-deck-with-company-key-metrics/ |
| Magic number (ARR version); burn multiple, undefined at or below zero | Magic number and burn multiple definitions [practitioner] | Sacks, "The SaaS Metrics That Matter", 2021: https://sacks.substack.com/p/the-saas-metrics-that-matter ; Sacks, "The Burn Multiple", 2020: https://sacks.substack.com/p/the-burn-multiple-51a7e43cb200 |
| CAC payback (public-company version); Rule of 40 on FCF margin, same window | CAC payback and Rule of 40 definitions [practitioner] | Ball, "Clouded Judgement 10.30.26", 2026-10-30: https://cloudedjudgement.substack.com/p/clouded-judgement-103026-dispelling ; Feld, "The Rule of 40% For a Healthy SaaS Company", 2015-02: https://feld.com/archives/2015/02/rule-40-healthy-saas-company/ |
