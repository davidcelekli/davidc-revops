# Sources

The Redash and d3 sources were read in their own repositories; books and papers are cited at title
level. Tags: [research] peer-reviewed or standards work, [practitioner] published
practice, [convention] common usage, [vendor] product documentation, [survey] a published survey,
[filing] a public company's filing, [company] a company's published handbook, [pack default] our choice.

## Code and data this skill builds on

| What | How it is used | Licence | Source |
|---|---|---|---|
| Redash | Grid constants (12 columns, 50 px rows, 15 px margins, 800 px breakpoint, per-type default sizes), auto-placement rule, visualization option names and the API request bodies the export and its tests follow. Re-implemented; no Redash code is copied. Licence text in `third_party/REDASH-LICENSE`. [vendor] | BSD-2-Clause, (c) Arik Fraimovich | https://github.com/getredash/redash (`client/app/config/dashboard-grid-options.js`, `client/app/services/widget.js`, `tests/handlers/`) |
| d3 v7.9.0 | Scales, axes, shapes and stacks, inlined in each page; SHA-256 checked at build time. Licence text in `third_party/D3-LICENSE`. | ISC, (c) Mike Bostock | https://d3js.org, https://github.com/d3/d3 |
| Redash alerts and parameters | Alert fields (`column`, `op`, `value`, `selector`), the operators and evaluation order, the POST /api/alerts body, and the typed parameter definitions (`enum` with `enumOptions` and `multiValuesOptions`, `date-range`). Re-implemented; payloads not tested against a live Redash. [vendor] | BSD-2-Clause, (c) Arik Fraimovich | `redash/models/__init__.py` (Alert, `next_state`), `redash/models/parameterized_query.py`, `redash/handlers/alerts.py` |
| retentioneering (gotchas) | The idea that every rate shown carries its n and an interval, and small samples are marked. Ideas only, no code. | Apache-2.0 | retentioneering (repository name as given; URL not checked) |
| ECC skills, `quality-nonconformance` | XmR limits and Western Electric run rules to separate signal from noise on line charts. Ideas only, no code. | MIT | ECC skills (as given; URL not checked) |
| seed-skill, `seed-plan` | Warn when a tool's output is older than its input. Ideas only, no code. | MIT | seed-skill (as given; URL not checked) |
| numeral.js | The format-string syntax, so specs carry over to Redash. Re-implemented subset. [convention] | MIT | http://numeraljs.com |

## Colour and accessibility

| Topic | What it supports | Source |
|---|---|---|
| Colour-vision simulation | The protan, deutan and tritan matrices at severity 1.0 used by `palette_check.py` [research] | Machado, Oliveira, Fernandes (2009), "A Physiologically-based Model for Simulation of Color Vision Deficiency", IEEE TVCG 15(6): 1291-1298, doi:10.1109/TVCG.2009.113 |
| OKLab / OKLCH | Perceptual colour space for distances, lightness bands and chroma floors [research] | Ottosson (2020), "A perceptual color space for image processing": https://bottosson.github.io/posts/oklab/ ; CSS Color 4: https://www.w3.org/TR/css-color-4/#ok-lab |
| Contrast | Relative luminance and contrast ratio; 4.5:1 text (1.4.3), 3:1 graphics (1.4.11) [research] | WCAG 2.2: https://www.w3.org/TR/WCAG22/ |
| Not by colour alone | Delta direction carried by a triangle and words, not only red/green (1.4.1) [research] | WCAG 2.2 SC 1.4.1 |
| Keyboard and names | Focusable charts, `aria-pressed`, `aria-sort`, live region [research] | WAI-ARIA Authoring Practices: https://www.w3.org/WAI/ARIA/apg/ |
| How many categorical colours | Distinguishable nominal colours run out around 8-10 [research] | Ware, *Information Visualization: Perception for Design*, chapter on colour |

## Chart practice

| Topic | What it supports | Source |
|---|---|---|
| Position and length beat area and angle | Bars and dots first; pies rarely [research] | Cleveland and McGill (1984), "Graphical Perception", JASA 79(387): 531-554 |
| Zero baselines for bars | Length encodes value [research] | Cleveland and McGill (1984); Tufte, *The Visual Display of Quantitative Information* (2nd ed., 2001) |
| Data ink, recessive chrome | Hairline grid, no frames, no decoration [practitioner] | Tufte (2001) |
| No dual axes | Two scales invite false comparisons [practitioner] | Few (2008), "Dual-Scaled Axes in Graphs": https://www.perceptualedge.com/articles/visual_business_intelligence/dual-scaled_axes.pdf |
| Bullet graph | Value, target tick and qualitative bands in one bar [practitioner] | Few, "Bullet Graph Design Specification" (Perceptual Edge): https://www.perceptualedge.com/articles/misc/Bullet_Graph_Design_Spec.pdf |
| Dashboard layout | One screen of findings, context before detail, no gauges [practitioner] | Few, *Information Dashboard Design* (2nd ed., 2013) |
| Headline findings | Action titles: the title or lead line states the point [practitioner] | Knaflic, *Storytelling with Data* (2015) |
| Direct labelling | Label lines at their ends instead of a legend when few [practitioner] | Knaflic (2015); Schwabish, *Better Data Visualizations* (2021) |

## Design guidance

The chart, palette and page guidance in `method.md` and `design.md` re-expresses, in this pack's
own words, general practice also covered by the `dataviz` and `frontend-design` skills (form
chosen by question, validated palettes, light and dark as separate sets, tokens, states, a named
visual direction). No text or code from those skills is copied here.

## Statistics

| Topic | What it supports | Source |
|---|---|---|
| Wilson score interval | The pooled 95% interval when rate rows merge [research] | Wilson (1927), "Probable inference, the law of succession, and statistical inference", JASA 22(158): 209-212 |
| XmR chart | Limits at mean ± 2.66 × mean moving range (3 / d2, d2 = 1.128) [pack default] | Wheeler, *Understanding Variation* (2nd ed., 2000); Western Electric, *Statistical Quality Control Handbook* (1956) for run rules |

## Revenue metric definitions

Copied into this skill from the RevOps wiki (never read at run time). Wiki pages:
https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/net-revenue-retention.md,
`.../metrics/gross-revenue-retention.md`, `.../metrics/arr-bridge.md`, `.../metrics/net-new-arr.md`,
`.../metrics/saas-quick-ratio.md`, `.../metrics/magic-number.md`, `.../metrics/cac-payback-period.md`,
`.../metrics/burn-multiple.md`, `.../metrics/rule-of-40.md` (same folder).

| What | Used for | Source |
|---|---|---|
| NRR and GRR: cohort, trailing 12 months; GRR capped per customer; annual medians 101% NRR and 91% GRR | Default `window` of the bridge; the sample's targets (a benchmark, tagged [survey]); the window check on KPI tiles [survey] | SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09: https://www.saas-capital.com/wp-content/uploads/2025/09/RB32WS1-2025-B2B-SaaS-Retention-Benchmarks.pdf ; SaaS Capital, "What is a good retention rate for a private SaaS company in 2025?", 2025-09-18: https://www.saas-capital.com/blog/good-retention-rate-for-saas-company/ |
| Trailing 12-month dollar-based net retention, reported each quarter | The window reported quarterly [filing] | Datadog, Form 10-K for 2025, filed 2026: https://www.sec.gov/Archives/edgar/data/1561550/000162828026008819/ddog-20251231.htm |
| New customers excluded from NRR; usage annualised over a short window | Cohort rule; the usage note in SKILL.md [filing] | Confluent, Form 10-K for 2025, filed 2026-02-11: https://www.sec.gov/Archives/edgar/data/1699838/000169983826000006/cflt-20251231.htm |
| ARR bridge lines and net new ARR = ending − starting ARR | Bridge and the net new ARR row [practitioner] | Kellogg, "The first three slides of a SaaS board deck", Kellblog, 2020: https://www.kellblog.com/the-first-three-slides-of-a-saas-board-deck-with-company-key-metrics/ |
| Magic number (ARR version: net new ARR ÷ prior-period S&M); CAC payback per new revenue; ARR excludes one-off fees | Magic number row; what the bridge leaves out [practitioner] | Sacks, "The SaaS Metrics That Matter", 2021: https://sacks.substack.com/p/the-saas-metrics-that-matter |
| Burn multiple = net burn ÷ net new ARR; undefined at or below zero | Burn multiple row [practitioner] | Sacks, "The Burn Multiple", 2020: https://sacks.substack.com/p/the-burn-multiple-51a7e43cb200 |
| CAC payback, public-company version: prior-quarter S&M ÷ (net new ARR × gross margin) × 12; Rule of 40 on FCF margin, same 12 months for both terms | CAC payback and Rule of 40 rows [practitioner] | Ball, "Clouded Judgement 10.30.26", 2026-10-30: https://cloudedjudgement.substack.com/p/clouded-judgement-103026-dispelling |
| Rule of 40 = growth % + profit margin % | Rule of 40 row [practitioner] | Feld, "The Rule of 40% For a Healthy SaaS Company", 2015-02: https://feld.com/archives/2015/02/rule-40-healthy-saas-company/ |
| Quick ratio = (new + expansion) ÷ (churned + contraction) | Quick ratio row [practitioner] | Tunguz, "What is the Optimal Quick Ratio for Your SaaS Startup?", 2015: https://tomtunguz.com/what-is-quick-ratio-hiding/ |
| One written definition per KPI | Value and target must share a window [company] | GitLab Handbook, "Company KPIs": https://handbook.gitlab.com/handbook/company/kpis/ ; wiki page `failure-modes/conflicting-metric-definitions.md` |
| Runway = cash ÷ average monthly net burn; runway first in the board deck | Runway row; burn averaged over the months the finance row covers (the whole period unless a `through_date` says it stops early) [practitioner] | Sacks, "The SaaS board meeting", 2021-03-04: https://sacks.substack.com/p/the-saas-board-meeting ; First Round Review, "The case for startups to make radical transparency the top priority", 2015-06-29: https://review.firstround.com/the-case-for-startups-to-make-radical-transparency-the-top-priority/ ; wiki [runway](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/runway.md) |
| ARR per employee = ARR ÷ employees at period end | ARR per employee row [survey] | SaaS Capital, "2026 revenue per employee benchmarks for private SaaS companies", 2026-07-30: https://www.saas-capital.com/blog-posts/revenue-per-employee-benchmarks-for-private-saas-companies/ ; wiki [ARR per employee](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/arr-per-employee.md) |
| Logo churn: accounts at the start that churned ÷ accounts at the start; monthly and annual rates not comparable | Logo churn rate row [practitioner] | Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27: https://kellblog.com/2016/12/27/a-fresh-look-at-how-to-measure-saas-churn-rates ; wiki [logo churn rate](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/logo-churn-rate.md) |
| LTV is profit over a lifetime set by churn and is unstable; LTV:CAC only as good as its LTV | LTV and LTV:CAC rows, shown only with a stated churn basis (the gate is [pack default]) [practitioner] | a16z, "16 startup metrics", 2015-08-21: https://a16z.com/16-startup-metrics/ ; Cohen, "Why I don't like the LTV metric", 2013-10-07: https://longform.asmartbear.com/ltv/ ; Skok, "SaaS metrics 2.0": https://www.forentrepreneurs.com/saas-metrics-2/ ; wiki [customer lifetime value](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/customer-lifetime-value.md), [LTV to CAC ratio](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/ltv-to-cac-ratio.md) |
| Board deck: cash, monthly burn and months left early; the same metric set every time | Which board rows to add [practitioner] | wiki [reporting and dashboards](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/reporting-dashboards.md) |
