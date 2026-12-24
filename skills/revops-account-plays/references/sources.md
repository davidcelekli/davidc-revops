# Sources behind the defaults

Read on 2026-12-22. Every quoted phrase below was checked word for word against the page. Vendor material supports
the practice described, not the size of any number. Company disclosures are one company's report about itself.
Where a default has no source, `method.md` says it is a pack default or a design choice.

| Topic | What it supports | Source |
|---|---|---|
| Headroom axes | module adoption rates of 67%, 48%, 32% and 21% for customers with five, six, seven and eight or more modules, as of 31 January 2025, defined as customers with that many modules over all subscription customers; 97% gross retention [company disclosure] | CrowdStrike, Form 8-K Exhibit 99.1 (4 March 2025): https://www.sec.gov/Archives/edgar/data/1535527/000153552725000005/crwd-20250304xex991.htm |
| Headroom axes | cloud net revenue retention of 120%+, with customers expanding use "with more users, apps, and upgrades"; Teamwork Collection seat counts 10%+ over the standalone app footprint [company disclosure] | Atlassian, Q2 FY26 shareholder letter (5 February 2026): https://www.atlassian.com/blog/announcements/shareholder-letter-q2fy26 |
| Protect before expand | 43% of the Pro Plus installed base by ARR on three core hubs and 39% on four or more, in the same quarter as net revenue retention of 103% and customer dollar retention "in the high 80s" [company earnings call; the reading that breadth and churn coexist is this pack's, the call does not say it] | HubSpot, Q3 2025 earnings call transcript (5 November 2025): https://www.fool.com/earnings/call-transcripts/2025/11/05/hubspot-hubs-q3-2025-earnings-call-transcript |
| PQA | a PQL is usage-based or hand-raise; the usage level "will be determined and agreed upon between Product, Marketing, and Sales"; no level is published [company handbook] | GitLab Handbook, product principles: https://handbook.gitlab.com/handbook/product/product-principles/ |
| Hand-raise | "A hand-raise PQL is a user who requests to speak to sales from within the product" [company docs] | GitLab Docs, PQL development guidelines: https://docs.gitlab.com/development/product_qualified_lead_guide/ |
| Intent | the "rapid decay of insight value" is one of the challenges in comparing intent data providers; the reason for an intent expiry, not the 30 days [analyst blog] | Forrester, "How To Evaluate Intent Data Providers" (1 July 2025): https://www.forrester.com/blogs/how-to-evaluate-intent-data-providers/ |
| Champion job change | "deals with previous champions have a 54% bigger deal size" [vendor data, the vendor's own studies; not independently verified] | UserGems, champion tracking: https://usergems.com/blog/champion-tracking |
| Explanations | an account prioritisation engine for LinkedIn's account directors (5 to 60+ accounts in a book); reps in a focus group said scores alone may not be the most helpful and they need the reasons; the authors state the explanation layer "increases trust" and leads to higher adoption; product usage and ROI are significant factors in buying more [company paper, one company's report of its own system; the adoption statement is the authors', not a measured effect] | Jena, Yang and Tan, "Unlocking Sales Growth: Account Prioritization Engine with Explainable AI", KDD '23: https://arxiv.org/abs/2306.07464 |
| Measurement | stratified randomisation at the level of each rep's accounts, so each rep saw scores for a random 50% of their accounts; the sales cycle "typically spans 3-6 months"; +8.08% renewal incremental growth, which the authors say "is applicable only when the sales rep" visits the product where scores are shown [company paper, as above] | same paper, PDF: https://arxiv.org/pdf/2306.07464 |
| Measurement | contact policy set by the estimated causal effect of contacting each customer, validated in a 3-month A/B test at an online marketplace (a consumer business, not B2B) [research] | Parush et al., "A Causal Approach for Business Optimization: Application on an Online Marketplace" (2022): https://arxiv.org/abs/2207.01722 |
| Capacity | reps have "roughly 1,500 selling hours per year"; accounts per rep by ACV: $1M+ 2-6, $500K-$1M 6-20, $50K-$500K 20-50, $10K-$50K 50-150 [practitioner; consulting firm blueprint. The copy read is a file hosted on a CDN, not a page on the firm's own site] | Winning by Design, "Calculating Your Target Account List" blueprint (PDF): https://uploads-ssl.webflow.com/60a58e1ddb9acea876a196cb/616efdbbe912d33c1a8a04fd_ROM%20Blueprint%20-%20Calculating%20Your%20Target%20Account%20List.pdf |
| Whitespace models at scale | OnTARGET identified sales opportunities at existing accounts and non-customers; MAP estimated each account's "wallet" and redeployed a subset of sales resources to accounts with higher expected revenue [professional society fact sheet] | INFORMS, "Fact Sheet: IBM Competing for INFORMS Edelman Prize": https://www.informs.org/News-Room/INFORMS-Releases/Awards-Releases/Fact-Sheet-IBM-Competing-for-INFORMS-Edelman-Prize |
| Whitespace models at scale | business impact the authors "estimate as hundreds of millions of dollars annually" [research; the authors' own estimate, IBM staff] | Lawrence et al., "Operations Research Improves Sales Force Productivity at IBM", Interfaces 40(1), 2010, abstract: https://econpapers.repec.org/RePEc:inm:orinte:v:40:y:2010:i:1:p:33-46 |

## What is not sourced

| Default | Status |
|---|---|
| 90-day signal window, 30-day intent expiry, 90-day economic buyer and idle windows, 120-day renewal window | pack defaults |
| 50% low seat use | pack default; no source gives a band for licence use |
| Point weights and priority bands | pack defaults |
| 10 plays per rep per week | derived: about 1,500 selling hours a year is about 30 a week; at about 3 hours per play, 10 |
| Economic buyer first, then champion | design choice: no source shows reaching the economic buyer beats reaching the most responsive contact |
| Top three drivers | pack default; the LinkedIn paper does not set a number |

## Ideas, not code

| Idea | From |
|---|---|
| Your names: the prep run | this repo's shared `revops_labels.py` |
| One rule for day-first and month-first dates | this repo's shared `date_order.py` |
| CSV formula safety | this repo's shared practice (every skill) |
