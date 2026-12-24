# Sources behind the defaults

Read on 2026-12-22. Each quoted phrase was found word for word on the page linked.

How to read them:
- **Programme pages are rules, not outcomes.** They show what a vendor requires of its partners. They say nothing
  about how often the rules are broken or what checking them is worth.
- **Vendor claims and surveys** are labelled as such. They support why the topic matters, not the size of any
  effect.
- Values no source sets are **pack defaults** in `method.md`.

## Programme rules

| Topic | What it supports | Source |
|---|---|---|
| Protection term and extension | "a standard 90-day expiration from the date of original approval"; "a standard 30-day extension" on request; anything beyond is at GitLab's discretion [company programme] | GitLab Handbook, "Channel Partners: Working with GitLab": https://handbook.gitlab.com/handbook/resellers/channel-working-with-gitlab/ |
| First to register is one factor | approval is based on "order of receipt", opportunity qualification, in-region support and the partner's customer relationship [company programme] | same page |
| Flat renewals | "Flat renewals are not eligible." [company programme] | same page |
| Approval service level | the SLA to communicate with a partner on a Partner Sourced registration "is two business days"; the approver "has one business day" [company programme] | same page |
| One sourced registration per opportunity | "only be one Partner Sourced Deal Registration approved for an opportunity" [company programme] | GitLab Handbook, channel operations (raw page): https://gitlab.com/gitlab-com/content-sites/handbook/-/raw/main/content/handbook/sales/field-operations/channel-operations/_index.md |
| Registration sets the source | an approved Partner Sourced registration results in `Sales Qualified Source = Partner Generated` [company programme] | same page |
| Discount follows the registration | "Only one partner can earn a Partner Sourced discount per opportunity"; without an approved sourced registration, generally the co-sell rate [company programme] | same page |
| Renewal incumbency | the partner that transacts the most recent sale is the incumbent; a different partner earns the incumbency discount "only through formal written communications from the customer" [company programme] | same page |
| Time zone | "All dates are in Coordinated Universal Time (UTC)." [company programme] | Microsoft Learn, Partner Center, "Register deals": https://learn.microsoft.com/en-us/partner-center/referrals/register-deals |
| Amount floor, multi-partner review | the deal value must be at least USD 25,000; deals with "multiple partners involved in the same referral" go to manual review [company programme] | same page |
| Registration window after signature | 60 days from contract signature to register a co-sell deal; wait 72 hours before marking a deal won [company programme] | same page |
| Response time on referrals | partners "have 5 business days to either accept or reject" AWS-referred opportunities [company programme] | AWS Partner Central sales guide, accepting opportunities: https://docs.aws.amazon.com/partner-central/latest/sales-guide/accepting-opportunities.html |
| Credit classes | involvement values "For Visibility Only \| Co-Sell" [company API documentation] | AWS Partner Central API, SubmitOpportunity: https://docs.aws.amazon.com/partner-central/latest/APIReference/API_SubmitOpportunity.html |
| Close date checks | "Ensure the Target Close Date isn't in the past." [company API documentation] | AWS Partner Central API, LifeCycle: https://docs.aws.amazon.com/partner-central/latest/APIReference/API_LifeCycle.html |
| Private offers on opportunities | an opportunity can be associated with an "AWS Marketplace private offer" [company API documentation] | AWS Partner Central API, AssociateOpportunity: https://docs.aws.amazon.com/partner-central/latest/APIReference/API_AssociateOpportunity.html |
| Not registered by another partner, not in pipeline | "not already registered by a different Partner"; "not already in the Semgrep sales pipeline" [company programme] | Semgrep, deal registration program rules: https://get.semgrep.dev/Deal-registration-program-rules.html |
| Term from submission, re-register | closed "within 120 days from the time of submission"; then "the Partner must re-register the opportunity" [company programme] | same page |
| Related-deal protection | registered pricing on related opportunities at a new account "for a period of 90 days" [company programme] | same page |
| First registering partner, floor, tenders | "Approved only for the first registering Partner"; applies to transactions of $20,000 and greater (MSRP); opportunities under a published RFP or tender "are ineligible unless approved prior to publication" [company programme] | Nightfall AI, "Deal Registration Terms": https://www.nightfall.ai/deal-registration-terms |
| Already registered or in pipeline, 90 days | may deny a deal "already registered, or in the sales pipeline"; "Registration expires after 90 days" [company programme] | same page |

## Why it matters (claims, not benchmarks)

| Claim | What it supports | Source |
|---|---|---|
| Registered deals win more | "more than a 50% increase in win rate for partner registered deals" (Google Workspace, 13 August 2021) [vendor claim; no method published] | Google Cloud blog, "Partner Advantage: two years of growth": https://cloud.google.com/blog/topics/partners/google-cloud-partner-advantage-momentum |
| Channel conflict is common | "Eight in 10 say conflict has affected their business negatively" (5 June 2013) [industry association survey, via press release] | CompTIA, "Conflicts between IT Vendors, Channel Partners on the Rise": https://www.prnewswire.com/news-releases/conflicts-between-it-vendors-channel-partners-on-the-rise-new-comptia-study-finds-210223651.html |

## Could not verify (not cited)

- Annual reports on channel dependence (Fortinet, Palo Alto Networks, CrowdStrike, ScanSource 10-K filings). EDGAR
  refused automated reads, so no snippet was checked against the filing. Filings would support channel dependence
  only, not any default.
- A GitLab partner FAQ page for the one-sourced-registration rule. The rule is cited from the channel operations page
  instead.
- GitLab 2-hour and 24-hour response targets, and a rule that cloud partners don't self-register: not found on the
  pages fetched.
- An AWS rule of one offer per opportunity: the page fetched was a redirect. one private offer per opportunity is
  a pack default.
- A Microsoft 14-day window to accept co-sell invitations: the page was not fetched.

## Ideas, not code

| Idea | From |
|---|---|
| Prep run that proposes a config in the team's own words | this repo's shared `revops_labels.py` |
| Day-first or month-first, one rule per file | this repo's shared `date_order.py` |
| CSV formula safety, proposals for a person to approve | this repo's shared practice (every skill) |
