# CRM data audit

Data as of 2026-11-30 (the date given for this run). Read-only: nothing was changed in the CRM. Merges are proposals for you to review and apply.

## Data readiness

| Input | Rows | Duplicate IDs | Dates | Columns not found | Columns not recognised (ignored) |
|---|---|---|---|---|---|
| Opportunities | 400 | 0 | 2024-06-13 to 2027-03-30 | last_modified, probability, status | competitor_notes, economic_buyer, forecast_category, lead_source, partner_region, renewal_owner, type |
| Accounts | 128 | 0 | 2022-10-24 to 2026-10-22 | revenue, size_band | industry, legacy_segment |
| Contacts | 389 | 0 | 2024-06-13 to 2026-11-11 | lead_source, name, signup_date | email_opt_out, phone, title |
| Field list | 36 | 0 | 2021-01-15 to 2026-10-01 | definition, fill_count, fill_rate | - |
| Users | 10 | 0 | - | - | - |
| Stage settings | 12 | 0 | - | - | - |
| Contact roles | 798 | 0 | - | - | - |
| Field-owner notes | not supplied | - | - | - | - |
| Trusted source | not supplied | - | - | - | - |

A column that isn't recognised is ignored. If it holds something the audit needs (an owner, a stage, an amount), rename it in the export to the standard name (owner, stage, amount, close_date and so on) and run the audit again.

Stage order from: stage settings (order).

## Scorecard

Each score is the share of records that pass every check in that dimension. Scores are for tracking over time; there is no published standard to compare them with.

Checks run: 97% of the record checks that apply (opportunity: 13 of 13; account: 7 of 7; contact: 11 of 12).

| Measure | Score | Records | Failing |
|---|---|---|---|
| **Overall: records with no issues** | **87%** | 917 | 120 |
| **Pipeline-weighted: open pipeline on clean deals** | **83%** | 19,501,000 open | 3,356,500 |
| Completeness | 95% | 917 | 43 |
| Uniqueness | 98% | 917 | 16 |
| Validity | 99% | 917 | 10 |
| Timeliness | 97% | 649 | 21 |
| Integrity | 96% | 777 | 33 |
| Accuracy | not assessed | - | needs a trusted source file to compare against |
| Usage | 89% | 36 | - |

The pipeline-weighted score counts open deals only. Deals with no amount carry no weight, so they show up in the overall score and the zero-amount check instead. The export states no currency, so amounts are plain numbers.

## Change since last run

First run: no earlier audit was given to compare with, so there is nothing to compare.

### Notes on the data

- 27 of 78 closed-lost deals (35%) have no real loss reason (blank or a placeholder such as Other or N/A). Win/loss analysis and ICP scoring depend on these.
- No stage history export, so time in stage wasn't compared with the 75th percentile of won deals' time in that stage (RevOps wiki, stale pipeline). Add a stage history export to check it. Stale deals here are judged on last activity, on days in stage against other open deals at that stage, and on the deal's whole age against how long won deals took to close, whichever the export allows.
- Stage use is measured from each deal's current stage. Stage history would show stages deals skip, which current stage can't.

## Top issues

| Check | Records | Issues | Open amount affected | Worst severity |
|---|---|---|---|---|
| Picklist values outside the list or misspelt | 7 | 8 | 650,000 | medium |
| Duplicate accounts | 8 | 8 | 611,000 | high |
| Stale deals | 8 | 8 | 561,500 | medium |
| Open deals with a past close date | 8 | 8 | 481,500 | high |
| No next step where one is required | 6 | 6 | 455,000 | high |
| Single-threaded late-stage deals | 7 | 7 | 367,500 | high |
| Orphan records and inactive owners | 21 | 21 | 290,500 | high |
| Required fields left blank | 6 | 6 | 234,500 | medium |
| Close date pushed repeatedly | 4 | 4 | 215,000 | medium |
| Account hierarchy gaps | 4 | 4 | 207,500 | medium |
| Likely duplicate deals | 2 | 2 | 101,000 | high |
| Closed-lost deals with no real loss reason | 27 | 27 | 0 | medium |

Records counts each record once, as the fix plan does. Issues counts every issue, and one record can carry more than one issue: two problems on one record, or a record ID repeated in the export.

Every issue is in `issues.csv` (emails show the domain only).

## Duplicates

Proposed for merging in `merge_proposals.csv`: 3 account groups, 3 contact groups and 1 likely duplicate deal group. `merge_rollback.csv` keeps every original value by record ID, including the deals and contacts a merge would move, so a merge can be undone. Its `field` column holds your export's own headers. Email addresses, phone numbers and contact details in notes are masked there: restore those cells from your original export by record ID and field. The file still holds personal data (names, titles), so keep it local and delete it once the merges are done.

1 account group is marked **review, don't merge** because its records disagree on customer status, type or size: check it before any merge. The `keep_fields` column lists opt-out, do-not-call and consent values that the merged record must keep. `match_evidence` says which fields matched and how, and `confidence` rates the match (high, medium, low); read the low ones first.

12 cells in merge_rollback.csv are masked (marked `yes` in its `masked` column); take these from your original export when you roll back: K0004: email, phone; K0031: email, phone; K0077: email, phone; K0901: email, phone; K0902: email, phone; K0903: email, phone.

- A003 (review, don't merge: records disagree on status or type (customer vs prospect)): A0010 (Orbquinpoint Inc) and A0128. Same domain orbquinpoint.example and country us and matching names. Open pipeline 316,500.
- A001: keep A0005 (Roswexgrid Ltd), merge A0121. Same domain roswexgrid.example and country us and matching names. Open pipeline 157,500.
- A002: keep A0007 (Quinlumware Inc), merge A0123. Same name after removing legal suffixes (one record has no domain). Open pipeline 123,000.
- A004: keep A0020 (Yardellhq Ltd), merge A0124. Same name after removing legal suffixes (one record has no domain). Open pipeline 14,000.

## Duplicate record rate

Surplus copies (records in a duplicate group, minus one survivor per group) as a share of records. The new-record rate shows whether matching on entry works.

| Object | Records | Groups | Surplus copies | Rate | Created in the last 30 days | Surplus among them | New-record rate |
|---|---|---|---|---|---|---|---|
| account | 128 | 4 | 4 | 3.1% | 0 | 0 | - |
| contact | 389 | 3 | 3 | 0.8% | 5 | 0 | 0.0% |
| opportunity | 400 | 1 | 1 | 0.2% | 24 | 1 | 4.2% |

## Required fields by stage

Open deals in each stage with every field required at that stage filled (a placeholder such as TBD counts as blank), next step and amount included.

| Stage | Order | Open deals | Complete | Share |
|---|---|---|---|---|
| Discovery | 1 | 27 | 27 | 100% |
| Qualification | 2 | 27 | 25 | 93% |
| Needs Analysis | 3 | 25 | 22 | 88% |
| Technical Evaluation | 4 | 23 | 22 | 96% |
| Business Case | 5 | 38 | 33 | 87% |
| Proposal Sent | 6 | 33 | 33 | 100% |
| Security Review | 7 | 1 | 1 | 100% |
| Negotiation | 8 | 32 | 30 | 94% |
| Legal Review | 9 | 28 | 28 | 100% |
| Awaiting Signature | 10 | 26 | 26 | 100% |

## Stages

Counts all 260 open deals, each created in the last 365 days.

| Stage | Order | Probability | Open deals | Share |
|---|---|---|---|---|
| Discovery | 1 | 10% | 27 | 10.4% |
| Qualification | 2 | 20% | 27 | 10.4% |
| Needs Analysis | 3 | 30% | 25 | 9.6% |
| Technical Evaluation | 4 | 40% | 23 | 8.8% |
| Business Case | 5 | 50% | 38 | 14.6% |
| Proposal Sent | 6 | 60% | 33 | 12.7% |
| Security Review | 7 | 55% | 1 | 0.4% |
| Negotiation | 8 | 75% | 32 | 12.3% |
| Legal Review | 9 | 85% | 28 | 10.8% |
| Awaiting Signature | 10 | 90% | 26 | 10.0% |

## Fix plan

Ranked by open amount affected × stage weight ÷ effort (S=1, M=2, L=3). Fixes with no open amount follow, worst severity first. Full list: `fix_plan.csv`.

| # | Fix | Records | Open amount | Effort | Owner | Success measure |
|---|---|---|---|---|---|---|
| 1 | Update the close date or close the deal, for every open deal with a past date | 8 | 481,500 | S | reps, chased by sales managers | open deals with a past close date: 8 → 0 |
| 2 | Review the account merge proposals, largest open pipeline first, and merge in the CRM; leave the groups marked review, don't merge until checked | 8 | 611,000 | M | RevOps | duplicate accounts: 8 → 0 |
| 3 | Managers review stale deals with each rep: re-engage, re-date or close | 8 | 561,500 | S | sales managers | stale deals: 8 → 0 |
| 4 | Add a next step and date to every open deal from Needs Analysis | 6 | 455,000 | S | reps, chased by sales managers | no next step where one is required: 6 → 0 |
| 5 | Reassign records owned by inactive users; link deals and contacts to their real accounts (never a catch-all account) | 21 | 290,500 | S | sales managers and RevOps | orphan records and inactive owners: 21 → under 5 |
| 6 | Review deals pushed 3+ times in the forecast call; close or re-qualify them | 4 | 215,000 | S | sales managers | close date pushed repeatedly: 4 → 0 |
| 7 | Bring late-stage deals to 2+ contacts, ideally including the economic buyer | 7 | 367,500 | M | reps, chased by sales managers | single-threaded late-stage deals: 7 → 0 |
| 8 | Map variant values to the allowed list and restrict the picklists | 7 | 650,000 | M | CRM admin | picklist values outside the list or misspelt: 7 → 0 |
| 9 | Fill the fields your stages require; then enforce them at stage entry | 6 | 234,500 | S | reps, chased by sales managers | required fields left blank: 6 → 0 |
| 10 | Check each likely duplicate deal with its owner; close the copy and move its contacts and activity | 2 | 101,000 | S | sales managers | likely duplicate deals: 2 → 0 |
| 11 | Fix parent links and link related accounts under one parent | 4 | 207,500 | M | RevOps | account hierarchy gaps: 4 → 0 |
| 12 | Put an amount on every open deal from Qualification, or move it back a stage | 4 | 0 | S | reps, chased by sales managers | zero or blank amount where one is required: 4 → 0 |

## Prevention rules

`prevention_rules.md` lists the validation rules, the fields to require at each stage, the scheduled sweeps and the field owners. `data_dictionary_draft.csv` has one row per field to finish by hand.

## Recommendation candidates

- **this week:** Reps update or close the 8 open deals with a past close date. Why: they carry 481,500 of open pipeline that the forecast still counts. Measure: open deals with a past close date, checked every Monday. Owner: sales managers. Effort: S.
- **this week:** Review and apply the 3 account merge proposals, largest pipeline first; leave the 1 marked review, don't merge until checked. Why: 4 duplicate groups hold open pipeline (3 to merge, 1 marked review), which splits activity and double-counts accounts. Measure: duplicate account groups: 4 → 0. Owner: RevOps. Effort: M.
- **this week:** Reassign the 15 records owned by inactive users. Why: nobody is working them, and open deals among them go unforecast. Measure: records owned by inactive users: 0. Owner: sales managers and RevOps. Effort: S.
- **this quarter:** Schedule a weekly stale-deal sweep: auto-close early-stage deals inactive for 90 days, with a manager override, and warn on later stages first **(decision for you)**. Why: 8 open deals (561,500) show no recent activity or have sat far longer than usual in their stage. Measure: stale open deals and their share of pipeline. Owner: RevOps. Effort: M.
- **this quarter:** Enforce a next step and next-step date from Needs Analysis **(decision for you)**. Why: 6 open deals from Needs Analysis have neither. Measure: share of open deals from Needs Analysis with a dated next step. Owner: RevOps. Effort: S.
- **this quarter:** Add a push counter that increments on each close-date push; review 3+ in the forecast call. Why: 4 deals have been pushed 3 or more times. Measure: deals pushed 3+ times. Owner: RevOps. Effort: S.
- **this quarter:** Require 2 contact roles before a deal enters a late stage **(decision for you)**. Why: 7 late-stage deals (367,500) rely on one contact or none. Measure: late-stage deals with 2+ contacts. Owner: sales leader. Effort: M.
- **this quarter:** Clean and restrict the picklists with variant or placeholder values. Why: 7 records or fields use values outside the list, case variants or too many Other/Unknown values. Measure: values outside the allowed lists: 0; placeholder share under 20%. Owner: CRM admin. Effort: M.
- **this quarter:** Check the 2 likely duplicate deals with their owners. Why: they hold 101,000 of open pipeline that may be counted twice. Measure: likely duplicate deals: 0. Owner: sales managers. Effort: S.
- **this quarter:** Fix parent links and link related accounts under one parent **(decision for you)**. Why: 4 accounts have a broken parent link, a matching domain with no parent, or too many records parked under them. Measure: hierarchy issues: 0. Owner: RevOps. Effort: M.
- **this quarter:** Enforce a non-zero amount from Qualification **(decision for you)**. Why: 4 open deals from Qualification have no amount, so coverage is understated. Measure: open deals from Qualification with no amount: 0. Owner: RevOps. Effort: S.
- **this quarter:** Redesign stages: merge or retire rarely used ones and name each for a buyer outcome **(decision for you)**. Why: Proposal Sent: named for a seller activity; Security Review: holds 1 of 260 open deals created in the last 365 days (0.4%); Security Review: probability 55% is lower than an earlier stage's (Proposal Sent at 60%); pipeline: 10 open stages. Measure: open stages at 8 or fewer, each with written exit criteria. Owner: RevOps and sales leader. Effort: L.
- **this quarter:** Retire or repurpose 3 unused and underused fields: account.legacy_segment, opportunity.competitor_notes, opportunity.partner_region **(decision for you)**. Why: fields nobody fills clutter layouts and confuse reports. Measure: fields under 5% filled (excluding new fields). Owner: CRM admin. Effort: M.
- **this quarter:** Name an owner and source system for every important field. Why: 4 fields have no owner or source system. Measure: important fields with a named owner: all. Owner: RevOps lead. Effort: S.
- **this quarter:** Require a loss reason from a fixed list when a deal is closed lost **(decision for you)**. Why: 27 of 78 closed-lost deals (35%) have none or a placeholder, above the 20% line; win/loss analysis and ICP scoring depend on them. Measure: share of closed-lost deals with a real loss reason. Owner: RevOps. Effort: S.
- **this quarter:** Clean contact records: fix malformed and bounced emails, replace role mailboxes, delete test records, check contacts whose email domain differs from their account's. Why: 1 malformed contact emails, 1 role mailboxes stored as contacts, 1 test or junk contact records, 1 hard-bounced contact emails, 1 contact email domain differs from the account's. Measure: contact hygiene issues: 0. Owner: RevOps. Effort: S.
- **this quarter:** Archive the 1 contacts with no activity in 365+ days, after a review of archive_proposals.csv **(decision for you)**. Why: they clutter lists and campaigns and no one is working them. Measure: contacts with no activity in a year. Owner: RevOps. Effort: S.
- **this quarter:** Turn on a duplicate rule that matches contacts on exact email. Why: 6 contacts share an email with another contact. Measure: contacts sharing an email: 0. Owner: CRM admin. Effort: S.
