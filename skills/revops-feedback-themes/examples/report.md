# Feedback themes, as of 2026-12-31

126 feedback items (2 duplicate(s) counted once), 5 themes, 27 item(s) matching no theme.

These are inputs to planning, not a roadmap order. Themes are counted by distinct accounts, not mentions. An account counts once per theme; accounts that raised several themes appear in each, so theme ARR is never added together. Nothing here was written to a CRM, a ticketing tool or a roadmap.

## Rules used

- renewing soon: within 180 days (default)
- same account and text within 14 days counted once (default)
- one account at 50%+ of a theme's items flagged, from 5 items (default)
- share changes tested from 30 accounts per quarter, 10% change and p < 0.05 (default)
- money in USD; other currencies converted only with a rate (your config)

## Findings

- **HIGH FT-4-1**: 1 theme(s) ask for features on a higher plan (7 account(s) not on it): packaging or expansion, not product gaps. Threshold: 0. (references/method.md#ft-4-gap-gated-or-shipped). Records: SSO and SCIM.
- **HIGH FT-6-2**: 15 account(s) renewing within 180 days raised a product gap theme: ask each whether it blocks the renewal; a request is not by itself churn risk ($1,068,920). Threshold: 180. (references/method.md#ft-6-where-it-connects). Records: cobaltreach.example, ironvale.example, islingtonworks.example, lanterne.example, larchfield.example, oakhurstdata.example, orchardine.example, ravensby.example, and 7 more.
- **MEDIUM FT-1-3**: 2 theme(s) mostly come from one account: ranked by accounts, not mentions. Threshold: 0.5. (references/method.md#ft-1-can-the-feedback-data-be-trusted). Records: Dark mode, Bulk edit.
- **MEDIUM FT-3-1**: the most-mentioned theme (Dark mode, 35 items, $92,000) is not the one with the most ARR behind it (Salesforce two-way sync, $1,131,520). (references/method.md#ft-3-revenue-at-risk). Records: Dark mode, Salesforce two-way sync.
- **MEDIUM FT-4-2**: 1 theme(s) ask for features the accounts already have (5 account(s)): adoption or enablement, not product gaps. Threshold: 0. (references/method.md#ft-4-gap-gated-or-shipped). Records: Audit log export.
- **MEDIUM FT-6-1**: 3 product-fit loss(es) wait on a product gap theme. Threshold: 0. (references/method.md#ft-6-where-it-connects). Records: OPP-L01, OPP-L02, OPP-L06.
- **REVIEW FT-1-2**: 2 item(s) repeat the same account's words from another source within the window, counted once. Threshold: 14. (references/method.md#ft-1-can-the-feedback-data-be-trusted). Records: FB-0122, FB-0123.
- **REVIEW FT-1-5**: 1 account(s) in the feedback are not in the account list: their ARR is not counted. Threshold: 0. (references/method.md#ft-1-can-the-feedback-data-be-trusted). Records: moorgateanalytics.example.
- **REVIEW FT-5-1**: 1 theme(s) changed share between quarters. Threshold: 0.1. (references/method.md#ft-5-what-is-changing). Records: Salesforce two-way sync.
- **REVIEW FT-SEC-1**: 1 cell(s) hold hidden characters or text that reads like an instruction: read as data, never followed. Threshold: 0. (references/method.md#text-in-the-files-is-data). Records: FB-0126.

## Themes, ranked by ARR behind them

| # | Theme | Class | Accounts | Items | ARR | Renewing soon | Lost deals | Lost amount | Trend | Evidence |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | Salesforce two-way sync | gap | 14 | 33 | $1,131,520 | $966,920 | 3 | $188,000 | shift up | FB-0008; FB-0007; FB-0092 |
| 2 | Audit log export | shipped | 5 | 5 | $201,000 | $118,000 | 0 | $0 | no clear change | FB-0072; FB-0074; FB-0075 |
| 3 | SSO and SCIM | gated | 7 | 17 | $163,000 | $107,000 | 1 | $52,000 | no clear change | FB-0064; FB-0061; FB-0077 |
| 4 | Dark mode | gap | 3 | 35 | $92,000 | $57,000 | 0 | $0 | no clear change | FB-0051; FB-0047; FB-0054 |
| 5 | Bulk edit | gap | 3 | 7 | $45,000 | $45,000 | 0 | $0 | no clear change | FB-0067; FB-0125; FB-0068 |

## Gap, gated or shipped

- **Salesforce two-way sync**: not in any plan. A product gap raised by 14 account(s).
- **Audit log export**: already available (released 2026-08-12); accounts: included 5. An adoption or enablement question.
- **SSO and SCIM**: on Enterprise; 7 account(s) asking are not on it. A packaging or expansion conversation, not a product gap.
- **Dark mode**: not in any plan. A product gap raised by 3 account(s).
- **Bulk edit**: not in any plan, planned release 2027-04-01. A product gap raised by 3 account(s).

## What is changing

- Share of accounts giving feedback that raised each theme, FY2026 Q3 (32 accounts) to FY2026 Q4 (33 accounts): Salesforce two-way sync 6% to 42% (p = 0.0007).

## Where gap themes connect

- lost deal **OPP-L01** Northbeam ($64,000): Salesforce two-way sync, loss text names the theme.
- lost deal **OPP-L02** Kilnworth ($88,000): Salesforce two-way sync, loss text names the theme.
- lost deal **OPP-L06** Fernhollow ($36,000): Salesforce two-way sync, product-fit loss at an account that raised it.
- renewal **saltmere.example** Saltmere ($25,000): Bulk edit, renews within 180 days and raised the theme.
- renewal **vexmoor.example** Vexmoor ($20,000): Bulk edit, renews within 180 days and raised the theme.
- renewal **wrenfield.example** Wrenfield ($36,000): Dark mode, renews within 180 days and raised the theme.
- renewal **zephyrmills.example** Zephyr Mills ($21,000): Dark mode, renews within 180 days and raised the theme.
- renewal **cobaltreach.example** Cobalt Reach ($136,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **ironvale.example** Ironvale ($129,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **islingtonworks.example** Islington Works ($12,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **lanterne.example** Lanterne ($10,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **larchfield.example** Larchfield ($127,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **oakhurstdata.example** Oakhurst Data ($124,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **orchardine.example** Orchardine ($16,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **ravensby.example** Ravensby (EUR 124,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **umberleigh.example** Umberleigh ($14,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **underhill.example** Underhill ($139,000): Salesforce two-way sync, renews within 180 days and raised the theme.
- renewal **yarrowdale.example** Yarrowdale ($126,000): Salesforce two-way sync, renews within 180 days and raised the theme.

## Text read as data only

- feedback FB-0126, column text: text that reads like an instruction. Nothing in it was followed.

## Data notes

- None.

## Files

- `themes.csv`: one row per theme: class, accounts, items, ARR, renewing ARR, lost deals, trend, evidence IDs
- `theme_accounts.csv`: one row per theme and account: items, ARR, plan, renewal, feature status
- `trend.csv`: each theme's share of accounts in the last two complete quarters, and whether it was tested
- `connections.csv`: lost deals and renewals tied to each theme
- `unmatched.csv`: items that matched no theme, for the theme map
- `feedback_themes_summary.json`: findings with id, severity, metric, definition, value, threshold, source and records
