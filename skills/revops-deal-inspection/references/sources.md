# Sources behind the defaults

Read on 2026-12-22. Vendor material supports the practice described, not the size of any number.
The cases are public examples of the failure each check is built to catch. They are not claims about
what the skill would have changed.

| Topic | What it supports | Source |
|---|---|---|
| Stage exit criteria | each stage lists what to complete; a close plan names actions, people and dates; "Received signed order form, which signals agreement of all pricing and legal terms"; owners "can only advance sales stages forward" [company] | GitLab Handbook, GTM resources (raw, read at commit 8d6cc61f): https://gitlab.com/gitlab-com/content-sites/handbook/-/raw/main/content/handbook/sales/field-operations/gtm-resources/_index.md |
| Verbal yes is not closed | "Awaiting Signature": the customer has verbally agreed and submitted for signature, one stage before closed won [company] | same page |
| Weekly commit review, month-2 rule | managers "review the team's Commit & Best Case opportunities" every week; by month 2 a current-quarter deal not in commit or best case has its close date pushed out [company] | GitLab Handbook, mid-market manager operating rhythm (raw): https://gitlab.com/gitlab-com/content-sites/handbook/-/raw/main/content/handbook/sales/manager-operating-rhythm/mid-market-sales.md |
| Signer and time to paper | "Do you know who the actual signer is?"; is there enough time left in the quarter [company] | GitLab Handbook, MEDDPPICC: https://handbook.gitlab.com/handbook/sales/meddppicc/ |
| Why MEDDIC exists | created at PTC in 1996 to answer why deals were won, lost and slipped [practitioner; training firm] | MEDDICC, "Who created MEDDIC" (2025, updated 2026): https://meddicc.com/resources/who-created-meddic |
| Categories | commit is fully qualified with a contract and closing plan; expect to close about 90% of commit [vendor] | Salesloft, "Defining sales forecast categories" (2021): https://www.salesloft.com/resources/blog/defining-sales-forecast-categories-to-drive-reliable-revenue |
| Judgement and bias | upward adjustments to forecasts were much less likely to improve accuracy than downward ones [research; supply-chain forecasting] | Fildes, Goodwin, Lawrence & Nikolopoulos, International Journal of Forecasting 25(1), 2009: https://ideas.repec.org/a/eee/intfor/v25y2009i1p3-23.html |
| Judgement and bias | frontline assessments of opportunities become sales forecasts and are often inaccurate [research; abstract only] | Bonney, Plouffe, Hochstein & Beeler, Industrial Marketing Management (2020), doi:10.1016/j.indmarman.2020.05.012 |
| Single-threading | winning deals involve at least 3 buyer people in meetings; losing deals struggle to get past one [vendor data] | Gong, "Army of champions" (2019): https://www.gong.io/blog/army-of-champions-is-must-now-theres-data-to-prove-it |
| Close-date pushes | 13,439 opportunities: moving the close date lowers win rates [vendor data] | Gong, close date analysis (2021): https://www.gong.io/blog/your-crm-close-date-isnt-giving-you-the-full-picture-heres-what-youre-missing |
| Call-to-call bridge | pipeline change: starting pipeline plus new, pulled in and increased, against won, decreased, pushed and lost [vendor docs] | Fullcast, "Pipeline change" (2026): https://support.fullcast.com/performance/docs/pipeline-change |
| Call-to-call bridge | moved in, moved out, overdue buckets [vendor docs] | Salesforce Trailhead, Pipeline Inspection metrics: https://trailhead.salesforce.com/content/learn/modules/sell-smarter-with-pipeline-inspection/understand-pipeline-health-with-metrics-and-charts |

## Cases

| Case | What it shows | Source |
|---|---|---|
| UiPath, Q1 FY2025 (29 May 2024) | large deals "closed with a reduced size or pushed out of the quarter"; "a procurement error that happened late into the quarter"; management promised "deal scrutiny" [company transcript] | UiPath investor relations, call transcript (PDF): https://d1io3yog0oux5.cloudfront.net/_7b4e204ac424a6b1b360d44a120294d2/uipath/db/1195/13787/webcast_transcript/UiPath+-+1Q+2025+-+Transcript.pdf |
| Siebel Systems, Q1 2005 | deals slipped in the quarter's final days; Siebel was "unable to finalize some contracts" [journalism] | Computerworld (2005-04-05): https://www.computerworld.com/article/1712434/update-siebel-quarterly-results-come-up-short.html |
| Progress Software, preliminary Q4 FY2026 (17 Dec 2026) | revenue below guidance from "late-quarter slippage of some transactions into fiscal 2027" and a lower in-quarter close rate [company release, via a repost] | GlobeNewswire release on Finviz: https://finviz.com/news/434976/progress-software-announces-preliminary-fourth-quarter-and-fiscal-year-2026-results |

## Ideas, not code

| Idea | From |
|---|---|
| The model reads, the script verifies each quote before it counts | this repo's `revops-call-notes-to-crm` |
| CSV formula safety | this repo's shared practice (every skill) |
