# Sources behind the defaults

Read on 2026-12-24. Each quoted phrase was found word for word on the page linked.

How to read them:
- **Company pages are one company's practice.** They show how a team counts and labels feedback, not that doing so
  improves outcomes.
- **Vendor pages and vendor research** are labelled as such. They support why the topic matters, not the size of any
  effect.
- Values no source sets are **pack defaults** in `method.md`.

| Topic | What it supports | Source |
|---|---|---|
| Feedback arrives through several channels | feedback comes "through multiple channels—support tickets, sales conversations, CSM interactions, and direct customer issues" [company] | GitLab Handbook, "Customer Issues Prioritization Framework": https://handbook.gitlab.com/handbook/product/product-processes/customer-issues-prioritization-framework/ |
| A request is not churn risk by itself | use the retention label "when a customer has explicitly indicated they cannot continue with the SKU, not just when they've requested a feature during a renewal conversation" [company] | same page |
| Findings are input, not an order | teams "use these labels as input to their planning processes, not as strict ordering mechanisms" [company] | same page |
| Plan matters to a request | labels are per product and SKU: "Cannot sell customer the SKU without this capability"; "Affected customer segment/tier when relevant" [company] | same page |
| Each company counted once | the request-level revenue total "counts each associated company once, even when several people from that company are Requesters" [vendor] | Featurebase help, "Prioritizing Requests using customer and company data": https://help.featurebase.app/articles/9492051-prioritizing-feedback-by-customer-revenue |
| Unused features cost money (FT-4-2) | public cloud companies "collectively invested up to $29.5 billion in R&D costs associated with these unadopted or underutilized features"; features "need to be improved, promoted, or retired" [vendor research, 2019] | Pendo press release, 2019-02-05: https://www.prnewswire.com/news-releases/pendo-data-suggests-29-5-billion-in-global-cloud-rd-investment-squandered-when-software-features-go-unused-300789477.html |
| Renewal window 180 days | the same horizon as revops-renewals' `notice_horizon_days` (180), whose sources are listed there | revops-renewals `references/sources.md` |
| Trend thresholds | 10-point change, p < 0.05, 30 per quarter: the same pack defaults as revops-win-loss's reason shifts | revops-win-loss `references/method.md` |
| Two-proportion z-test | the pooled test of a difference between two proportions [research] | Agresti, A., *Categorical Data Analysis*, Wiley (textbook; no web page) |

## Not verified

- The often-quoted figure that 80% of features are rarely or never used comes from Pendo's 2019 Feature Adoption
  Report. The press release above does not state it, so it is not used here.
- No source was found for the duplicate window (14 days), the unmatched share (25%), the concentration share (50%)
  or the single-source size (5). They are pack defaults.
