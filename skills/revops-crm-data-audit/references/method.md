# Method: checks, defaults and scoring

Source labels: [research], [practitioner], [company], [vendor], [pack default] (see
`../../revops-icp-scoring/references/method.md` for definitions). "(excerpt)" means only a search
excerpt of the source was read. Every threshold can be changed in the config file. Links are in
`sources.md`.

## Reading the exports

| Rule | Default | Source |
|---|---|---|
| Text encoding | each line is read as UTF-8 (a byte-order mark is fine); only a line that isn't UTF-8 is read as Windows-1252, the encoding Excel often saves CSVs in, so one stray byte doesn't garble the rest of the file. The report and the summary notes say, per file, how many lines were read as Windows-1252. A line that is neither stops the run with an error naming the file | pack rule (the same fallback as `revops-pipeline-health-forecast` and `revops-territories`, applied per line) |
| Missing file, empty file or missing column | the checks that need it are "not assessed", never passed or failed. An accounts or contacts file with no recognised ID column counts as not supplied, with a note | pack rule |
| Column names | the audit's own names plus common Salesforce, HubSpot and Close export names (`OwnerId`, `StageName`, `CloseDate`, `AccountId`, `IsActive`, `IsClosed`, `IsWon`, `Deal Stage`, `Deal owner`, `Associated Company IDs`, `Record ID`...). The readiness table lists columns that weren't recognised; `templates/` has the expected headers | pack rule |
| Dates | ISO, numeric and text dates are read. Day/month order is decided once per file, from every date column together (`scripts/date_order.py`, the same rule in every skill): `date_order` in the config (`dmy`, `mdy`) always wins, else at least two thirds of the dates that are real one way only (25/03 or 03/25); impossible (31/02) and ISO dates don't count, and the odd dates are unreadable and listed. Under two thirds the file is undecided (a column whose own dates agree, at least 3 and two thirds, is read its own way; a date with one possible reading is read that way). An undecided file and one with no evidence follow the order the audit's other files agree on, else month-first; the first data note says which, for how many dates, and names the setting. Only when an undecided file is settled by no other file and more than 5% of its rows have a two-way date is no numeric date of that file used, and the checks that need one say "not assessed". An order set in the config is followed, not judged, but when it makes more than 5% of a column's dates impossible, what rests on that column is not assessed. The note gives the number of dates and says that the columns may be written in different orders ("auto" reads each its own way). At 5% or under the figures stand and the dates are listed. `date_order` takes one value for all columns, not one per column. An unreadable date is a validity issue ("format problem"), not a blank, and isn't read as "no activity" | [pack default] |
| Amounts | "50,000", "$50,000", "€ 12.500", "1 234,56", "EUR 50000" are read, and so are prefixed dollars ("A$339,608.62", AU$, C$, CA$, US$, NZ$, HK$, S$, SG$, MX$, R$); other letters before $ ("ZZ$5") leave the amount unreadable. The decimal separator is detected once per file (1.234,56 or 12,50 mean a decimal comma). A single separator before exactly three digits with no other evidence is grouping (12.500 = 12500). In a file that mixes both formats, or where a value reads two ways under the file's format, the amount counts as unreadable. `decimal_separator` in the config overrides detection. An unreadable amount is a format problem, not a zero amount, and carries no pipeline weight | [pack default] |
| Currency of the amounts | `currency` in the config (a 3-letter code), else the one the deals state (a currency column, or a sign or code on the amounts), else the one on the accounts. $, € and £ are shown as signs, any other as its code. None stated: plain numbers, and the report says so. A bare $ is shown as $, and the report says it doesn't say which dollar. Two or more: added as written, with no sign, and the report names them | pack rule: never guessed |
| Percentages | "1%" is 1 percent. Probabilities and fill rates without a % sign are fractions when every value is 1 or less (0.8 = 80%), and the report says so | [pack default] |
| Won / lost / open | stage settings first, then closed and won flags (true/yes/1/"Closed"), then a status column, then the stage name ("Closed Won", "closed-won", "Lost"; "Not won", "Closed - not won" and "Unwon" are lost). Anything else is open, and the report lists those stages | [pack default] |
| Active users | active unless the value says otherwise: false, no, 0, inactive, deactivated, disabled, frozen, suspended. "Enabled", "Active" and "Yes" are active | [pack default] |
| Stage order | stage settings (order, else probability), else the median probability on the deals, else `stage_order` in the config (also when stage settings exist but carry no order or probability). Otherwise stage-relative checks are not assessed | pack rule: never guessed |
| As-of date | `--as-of`, else the latest created, modified or activity date in the export | [pack default] |

## Checks

| Check | Rule (default) | Source |
|---|---|---|
| Company domain | registrable domain after lowercasing and removing the scheme, `www.`, port and path. Free-mail domains and shared platform hosts (LinkedIn and other social profiles, myshopify.com, github.io, sites.google.com, wordpress.com, blogspot.com, wixsite.com, squarespace.com, notion.site and similar; `platform_domains` in the config) count as no domain. Country-code suffixes like co.uk, com.au, ne.jp, or.jp, nhs.uk, ac.nz, gov.au and k12.ca.us are handled. Known gap: this is a built-in list, not the full public suffix list, so a rarer registry suffix can be cut too short | [pack default] |
| Duplicate accounts by domain | same company domain, same country and matching names (equal after cleaning, or Jaro-Winkler ≥ 0.92). Same domain and country with clearly different names (below 0.92) is a "possible subsidiary or related company", flagged as a hierarchy gap for review, never merged. A record with no country joins only when every record on that domain is in one country; if the domain spans several countries it is flagged for review ("has no country"), not merged | [pack default]. This is stricter than domain alone but looser than LeanData's default, under which a shared domain alone is not enough for a match (excerpt) [vendor]; here the output is a proposal a person reviews |
| Duplicate accounts by name | a record with no domain joins a domain group only on an exact name match (after removing punctuation, a leading "The" and legal suffixes such as Inc, Ltd, LLC, GmbH) with exactly one group. If its name matches several companies it isn't merged but flagged for review. Two records that both have no domain also match at Jaro-Winkler ≥ 0.97, unless a word marks a different company: the words that differ must pair up as spelling variants (same first letter, Jaro-Winkler ≥ 0.9), and a number or Roman numeral (alone or glued on: Health1 / Health2, FundI / FundII), a one- or two-letter word or code (Fund A / Fund B), a direction word (North, East, Central, New...) or an extra word keeps them apart. This applies to records without a domain; the same-domain path is unchanged. It trades some recall for precision: a split word (Bright Path / Brightpath) or an abbreviation (Group / Grp) now goes to review instead of merging. The score alone merged long names that differ in one such word (Summit Partners East / West scores 0.978, Capital Fund I / II 0.991, Pharma UK / US 0.973); pairs kept apart this way are listed in the notes and in `names_kept_apart` in the summary. Two records with different real domains are never merged | [pack default]; LeanData tolerates legal suffixes (excerpt) [vendor] |
| No chaining | a group never holds two different real domains, or the same domain in two countries, even through a record with no domain | pack rule |
| Same domain, different countries | not a duplicate: flagged as a hierarchy gap ("link them rather than merge") | [pack default] |
| Merge survivor | has open pipeline, then has a domain, then most filled-in fields, then oldest, then lowest ID | [pack default] |
| Repeated IDs | a record whose ID appears more than once in its export is left out of duplicate matching and merge proposals (a merge or rollback by ID would be ambiguous); it is reported as a duplicate ID, with a note | pack rule |
| Merge evidence | `match_evidence` lists, for each merged record against the survivor, the fields compared and how they matched: `exact` (same text), `normalised` (same after the matching rules above: domain, legal suffixes, case and spacing, email `+tag`), `nickname` (first names in the built-in table: Bill/William, Bob/Robert, Liz/Elizabeth and about 30 more), `fuzzy` (Jaro-Winkler at or above `name_similarity`), `differs`, or a range for deal amounts and dates. A field blank on either side is left out. Accounts: domain (only when both records have a company domain; free-mail and platform hosts count as none), country, name. Contacts: email, first and last name (else full name), account. Deals: account, amount, close date, name | [pack default] |
| Merge confidence | per group, the lowest over its merged records. High: the names agree (exact, normalised or nickname) and nothing else compared differs. Medium: names close (fuzzy) or missing on one side; a contact on another account; an account matched on an exact name with no domain on one side. Low: a name differs; an account's country differs; near-identical names with no domain. Descriptive only: groups are formed exactly as above, and a nickname never makes a match on its own | [pack default] |
| Review, don't merge | a duplicate account group whose records disagree on status or type (customer vs prospect, lifecycle stage) or size band, or whose employees or revenue differ by more than 3x, is listed with verdict "review" instead of a merge proposal | [pack default] |
| Never-lose fields | each merge proposal lists opt-out, do-not-call, do-not-email, unsubscribe and consent values set on any record in the group (`keep_fields`); the merged record must keep them | [pack default] |
| Likely duplicate deals | same account, amounts within 1%, close dates within 30 days, different IDs; lost deals left out. Survivor: oldest, then most filled-in | [pack default] |
| Duplicate contacts | same email after normalising: trimmed, lowercase, a `+tag` removed, googlemail.com read as gmail.com. Never matched on name alone | SalesforceBen (excerpt) [practitioner]; the normalising is a [pack default] |
| Malformed email | not one @ followed by a domain with a dot | [pack default] |
| Role mailbox | the part before the @ is a shared mailbox word (info, sales, support, billing, office and others; `role_mailboxes`) | [pack default]; RFC 2142 names some common ones [research] |
| Test or junk record | a name or email word such as test, asdf, qwerty, dummy, fake, or a placeholder domain such as example.com (`junk_words`, `junk_domains`) | [pack default] |
| Email domain differs from the account's | the contact's company email domain isn't the account's domain; free-mail, platform, malformed and junk addresses are skipped. Often a job change or a wrong account link | [pack default] |
| Hard bounce | an email status column saying hard bounce, bounced, undeliverable or invalid, or a bounce flag column set; soft bounces don't count | [pack default] |
| Inactive contact | no activity for 365+ days: listed in `archive_proposals.csv` for review, never archived by the audit | [pack default] |
| Duplicate record IDs | an ID that appears twice in one export | pack rule (data checks first) |
| Required fields per stage | open deals: stage settings' required fields, which stay required at later stages; otherwise close date on every open deal. Amount, next step, account and owner on open deals are left to their own checks so a blank counts once | Salesforce Trailhead [company]; HubSpot conditional stage properties [company]; the default map is a [pack default] |
| Placeholders count as blank | in every required-field check (deals, won deals, accounts, contacts, next step), a value in `required_placeholders` (tbd, tba, n/a, na, -, --, ?, ., x, unknown, none, todo, pending, not specified) is blank; the detail says "a placeholder ('TBD')" | RevOps wiki, stage field completeness: placeholders pass a filled check (Kellogg [practitioner]); the list is a [pack default] |
| Required fields by stage | per open stage: open deals with no blank or placeholder required field, next step or amount, over open deals in the stage (report table, `stage_completeness` in the summary) | RevOps wiki, stage field completeness (per-stage formula, unsourced reasoning there) |
| Required fields on closed-won deals | account, owner, amount (not zero) and close date (`won_required`) | [pack default] |
| Required fields on accounts and contacts | accounts: name, domain, owner (`account_required`); contacts: email, account (`contact_required`); plus every field the field list marks required for that object. Owner and contact account are skipped when the orphan check already reports them | [pack default] |
| Closed-lost with no loss reason | a closed-lost deal whose loss reason is blank or a placeholder (other, n/a, -, unknown, none, tbd...; `loss_reason_placeholders`). The share is reported; a recommendation appears above 20% | [pack default]; win/loss analysis and ICP scoring use these reasons |
| Required field never filled | a field marked required that is 0% filled (or under 5%) is a form problem, "required but never filled: fix the form", not a field to retire | [pack default] |
| No next step where one is required | open deal at or past the stage where next step is required (default: stage 2), with neither a next step nor a next-step date | Salesforce Trailhead example, where next steps were among the most often missing [company]; RevOps Co-op [practitioner]; stage 2 is a [pack default] |
| Zero or blank amount where one is required | open deal at or past the stage where amount is required (default: stage 2) | HG Insights "uncategorized: amount missing" [vendor]; stage 2 is a [pack default] |
| Past close date | open deal with a close date before the as-of date | HG Insights [vendor]; RevOps Co-op [practitioner]; Rework [practitioner] |
| Stale deal | no activity for 30+ days (no activity date at all also counts), or "aged": open longer (as-of date minus created date) than 2x the median won cycle (created to close, over every won deal in the file with no window, and the issue text says so: `revops-pipeline-health-forecast` and `revops-stage-conversion` report a 4-quarter median, so the two can differ; wiki `metrics/sales-cycle-length.md`; needs 5+ won deals with both dates, `won_cycle_multiple`, `min_won_for_age`), or, with a stage history export, days in the current stage past the 75th percentile of won deals' time in that stage (5+ won deals in the stage, `won_stage_percentile`; skipped with a note without the export; the entry date is the opportunity row's, else the stage history's latest visit when it is the deal's current stage and has no exit date, and the issue says which; `won_deal_age.stage_entry_from` counts them, only when the export is given), or days in the current stage at 2x that stage's median among open deals or more | 30 days: HG Insights [vendor]; the sources in the research ranged 14-45 days. Whole-deal age: RevOps wiki, stale pipeline, "older than twice the usual sales cycle", after Salesloft [vendor]; validation-rule catalogue OPP-R02 ("times the median cycle"); the median, not the mean, per sales-cycle length. Won-deal 75th percentile: the same stale-pipeline page, after Revspire [vendor], is a time-in-stage rule, so it is never applied to whole-deal age (that flags about a quarter of deals that go on to win). A base from won deals can't be inflated by the stale deals it is meant to find, unlike the open-deal median. Aged (flag) at 2x the median: [pack default] (of open deals in the stage), kept as a second signal (the same label as `revops-pipeline-health-forecast`) |
| Stage median | needs 5+ open deals with a stage-entered date in that stage | [pack default] |
| Last modified as fallback | used when there is no activity date; the report warns that automation edits can hide stale deals | [pack default] |
| Repeat pushes | close date pushed 3+ times (a push count column) | the push counter is RevOps Co-op's [practitioner]; 3 is a [pack default] |
| Single-threaded | late-stage open deal with fewer than 2 contact roles. Late = stage probability ≥ 50%, else the later half of the open stages | fewer than 2 contacts: HG Insights [vendor]; the late-stage line is a [pack default] |
| Deal with no contact | earlier-stage open deal with no contact role (late-stage ones are counted as single-threaded instead) | RevOps Co-op [practitioner] |
| Probabilities that don't rise | an open stage whose probability is lower than an earlier stage's, when the order comes from stage settings' order or the config (an order taken from probability can't break this) | [pack default] |
| Too many stages | more than 8 open stages, or more than 5 with `segment` smb or early-stage | RevOps wiki: early-stage about five stages (First Round [practitioner]); enterprise 6-8 (GitLab [company], Gong [vendor]); SMB short cycles and light qualification (Gong [vendor]). 8 stays the default [pack default] |
| Unused stage | an open stage holding under 2% of the open deals created in the last 12 months; "indicative only" under 50 deals. The Stages table counts the same deals and says how many of all open deals that is | [pack default] |
| Activity-named stage | stage name with a seller verb (sent, called, emailed, scheduled, booked, held, done, follow-up...) | Winning by Design on clear, objective stage criteria (excerpt) [practitioner] |
| Picklist values | value not in the allowed list; case variant; spelling variant (Jaro-Winkler ≥ 0.92 to an allowed value). Without a field list, only case variants on common fields | Salesforce: compare value counts with the configured values [company]; 0.92 is a [pack default] |
| Placeholder share | "Other", "Unknown", "N/A", "None", "TBD", "-" above 20% of filled values | Rework watches the placeholder rate [practitioner]; 20% and the list are [pack default] |
| Unused and underused fields | 0% filled (unused) or under 5% (underused); fields created in the last 183 days and required fields skipped. A field this audit asks people to fill (a stage or record requirement, the next step, the loss reason) is not listed either: a note names it instead, so no report asks for a field and retires it. Fill comes from the field list, or from the export column with the same name | 0% and the 6-month skip: Salesforce cleanup module [company]; 5% is a [pack default] |
| Orphans | open deal with no account or an account not in the export; contact with no account (not flagged when it is a matching backlog: in a product-led motion, set by `motion: plg` or `unmatched_contacts_expected`, or detected when at least `plg_signup_share` of contacts have a self-serve sign-up source, every contact with no account; in any motion, a contact whose source is a self-serve sign-up. The backlog is one note, never an orphan issue, and the fix is automatic matching, never a catch-all account); record with no owner, an owner not in the user list, or an inactive owner. Closed deals are not checked for inactive owners | RevOps Co-op admin dashboard for inactive owners [practitioner]; leave unmatched contacts unlinked: RevOps wiki, data model (Salesforce Trailhead [company], PostHog [company]); the rest is a [pack default] |
| Field ownership | a field with no owner or no source system, when the field list or owner notes carry that information. Owner notes work on their own, without a field list | Rework field governance [practitioner] |
| Account hierarchy | parent ID not in the export; same domain, different country, no parent link (needs domain and country columns); a catch-all account with more than 10,000 contacts, deals and child accounts under it (`catch_all_children`, high). A child owner different from the parent's is **not** a defect by default: a child can have its own contract, renewal date, owner and opportunities. Set `child_owner_follows_parent` to flag it (medium) | RevOps wiki, data model (operator practice; 10,000 children: Salesforce Trailhead, large data volumes [company]). When children must follow the parent: Traction Complete and Fullcast, reparenting doesn't update child owners [vendor] |
| Duplicate record rate | per object: records in a duplicate group minus one survivor per group, over all records of the object; also among records created in the last 30 days (`duplicate_new_days`). Report table and `duplicate_rates` in the summary. Issues still list every member so each can be reviewed | RevOps wiki, duplicate record rate (formula there is reasoning, matching key after HubSpot [company]) |
| Unreadable values | a date or amount that can't be read or reads two ways; a file mixing day-first and month-first dates | [pack default] |
| Placeholder dates | a date that reads cleanly but stands in for a missing one: `placeholder_dates` (1900-01-01, 1970-01-01, 2099-12-31, 9999-12-31) or any year before 1901 or after 2098 (`placeholder_date_years`). Age, staleness and close-date figures built on them are wrong, and an open deal closing in 9999 is never overdue | [pack default] |

## Governance checks (optional inputs)

Each runs only when its own file or column is given, and is otherwise silent (not listed as "not assessed"),
so a run without them writes exactly what it wrote before; a test pins the outputs. They are about set-up, not
records, so they never change the scores. Wiki pages and sources are in `sources.md`.

| Check | Rule (default) | Source |
|---|---|---|
| Runs when | field checks: the field list has a `description` (or `definition`) or `last_used` column, or `field_governance: true`; automation checks: `--automations` or `--automation-runs`; stage checks: `--stage-requirements`, or `stage_governance: true` for the name checks only; parent signals: a `parent_name` column on accounts | pack rule |
| Fields with no description | every field in the field list except ID fields, with a blank or placeholder description; medium on an important field, else low. The summary gives description coverage (fields with one ÷ fields) | RevOps wiki, undocumented CRM fields and data model: each key field has a written meaning, allowed values and an owner (operator practice; Trailhead [company] for listing the fields each use needs) |
| Fields that repeat another's meaning | same object, and the same label once case, punctuation and the words old, new, legacy, deprecated, copy, backup, temp, "do not use", version tags, numbers and `c` are removed ("Segment", "Segment 2", "Legacy Segment"), provided one field carries that plain label (so
"Address Line 1" and "Address Line 2" aren't copies); or the same description of 3+ words. Every field in the pair is listed, medium | signal ("fields with similar names") from the RevOps wiki, undocumented CRM fields, where it is unsourced reasoning; the word list is a [pack default] |
| Catch-all picklist values | a picklist whose allowed values include other, others, misc, miscellaneous, unknown, n/a, na, none, tbd, general, not specified, various or "-" (`catch_all_values`; exact value, so "Other Partner" isn't one); low | [pack default]; complements the placeholder-share check, which looks at the values used |
| Field not used lately | `last_used` more than `field_unused_days` (365) days before the as-of date, on a field that isn't required or new (created in the last 183 days) and isn't already unused by fill rate; reported under unused fields, low | 365 days is a [pack default]; Trailhead measures age (last modified) per field [company] |
| Automation changes with no change record or test | an automation changed in the last `automation_change_days` (90) days whose tested flag isn't set and whose change record is blank or a placeholder; medium if switched on, low if off. Without a last-modified column every automation is checked (with a note) | GitLab Handbook, sales systems change management: ticket, sandbox test, sign-off [company]; the last-quarter window is the wiki's "how to check" (untested automation changes) |
| Automations owned by departed users | the owner (else the last-modified-by user) is inactive in the user list (medium if the automation is on, else low) or isn't in it (low; may be a system user to add); an owner column with a blank owner is low. Needs `--users` | RevOps wiki, systems: every automation has a purpose and an owner (Salesforce [vendor]); leavers' records are reassigned (LeanData [vendor]) |
| Automation failure rate | runs that ended in an error ÷ runs, per automation and overall, over the last `automation_error_days` (7) days and over the whole log. A status with error, fail, fault, exception, abort or crash is an error; skipped, stopped, filtered, condition not met, cancelled, blocked or no action is a run stopped on purpose and left out; success, completed, ok, done, finished, passed count as runs. Other statuses count as runs without an error, with a note. No grade: no benchmark exists | RevOps wiki, automation failure rate (formula there is reasoning; leave out runs stopped on purpose) |
| Failing automation | one or more errors in the last 7 days; medium | HubSpot's "errors in the last 7 days" workflow filter [vendor product window, not a target] |
| Idle automation | switched on (automation list) with no run in the last `automation_idle_days` (90) days; low. Checked only when the log starts at least 90 days before the as-of date | HubSpot's 90-day idle filter [vendor product window, not a target] |
| Stage with no requirements | an open stage (stage settings, deals or the requirements file) with no required fields (requirements file or stage settings) and no exit criteria; medium | RevOps wiki, opportunity stage definitions and seller-activity stages: written exit criteria per stage (First Round [practitioner], GitLab [company]) |
| Requirement not enforced | a stage with required fields whose `control` (only when the column exists) is blank, none, shown, display, guidance, optional, path or report; hard block, required, validation, warning, rule or enforced count as enforced; medium | RevOps wiki, unenforced stage requirements: Salesforce Path shows fields without requiring them [vendor]; HubSpot stage-required properties [vendor] |
| Stage named as a status | an open stage matching on hold, hold, paused, stalled, parked, dormant, nurture, recycled, attempting, connected, no response, unresponsive, bad timing, waiting, inactive, cold or re-engage; medium | RevOps wiki, stage and status mixed: HubSpot keeps lead status apart from the forward-only lifecycle stage [vendor]; the word list is a [pack default] |
| Stage named for a seller activity (extra words) | demo, demos, presentation, meeting, call, trial started, when the stage-design check's own words (sent, scheduled, held...) don't already flag it; low | RevOps wiki, seller-activity stages (Kellogg, demo is not a stage [practitioner]) |
| Parent named, no link | an account with a `parent_name` and no parent ID: medium when the name (after removing legal suffixes) or domain matches another account, low when it matches none; an account naming itself is skipped. Same-domain accounts with no link are covered by the hierarchy check above | RevOps wiki, account hierarchy missing (operator practice; HubSpot de-duplicates by domain only [vendor]) |

"Important" fields (for ownership severity and the field-owner table): required fields, picklists,
fields required at a stage, and amount, stage, close date, next step, owner, account, email and
domain [pack default].

## Fingerprints and decisions

| Rule | Default | Source |
|---|---|---|
| Fingerprint | "f" and the first 11 hex characters of SHA-256 over the check, the object, the sorted record IDs and a short fixed key. The letter stops a spreadsheet reading it as a number. A duplicate group's issue rows and its merge proposal share one (members: every record in the group). The key separates the ways one record can fail one check: the field for blank required fields, unreadable values and picklist values; the kind of problem for orphans (no account, account not in the export, no owner, owner not in the user list, inactive owner, no contact), hierarchy (parent, parent owner, subsidiary, regional entity, catch-all, parent signal), stage design (unused, probability, activity name), stage requirements (no requirements, unenforced, status, activity), failing automations (errors, idle), unused fields (last used) and field-level picklist findings (placeholders, values). No numbers or values from the detail go in, so fixing one finding never changes another's fingerprint. Exact repeat rows (from a repeated ID) share one | [pack default] |
| Decisions file | `--decisions`: CSV with `fingerprint`, `verdict`, `reason`, `date` (template `templates/decisions.csv`). Verdicts: `keep_apart`, `accepted_exception`, `fixed`; any other verdict stops the run with an error | [pack default] |
| Effect | keep_apart and accepted_exception: the finding (and a group's proposal and rollback rows) leaves `issues.csv`, the scores, the fix plan and the recommendations, (an accepted inactive contact also leaves `archive_proposals.csv`) and is listed under "Reviewed earlier" in the report and in `reviewed_earlier.csv`. fixed: a finding still found stays counted and is listed as back. A decision that matches nothing is listed as no longer found. Group IDs (A001...) keep their numbers | [pack default]; the suppress-by-fingerprint pattern follows Cloudflare's security-audit-skill |
| Changed members | adding or removing a record changes the fingerprint, so the group shows again for review | pack rule |

## Severity

| Severity | When | Source |
|---|---|---|
| High | duplicate accounts holding open pipeline; likely duplicate deals holding open pipeline; duplicate IDs; zero amount; past close date; single-threaded; deal with no account; inactive owner on open pipeline; no next step at a late stage; catch-all account | [pack default] |
| Medium | other duplicates; closed-lost with no loss reason; malformed emails; junk records; hard bounces; required field blank on a deal, or on an account with open pipeline; required field never filled; no next step; stale; repeat pushes; stage value not in stage settings; placeholder share; hierarchy gaps; inactive owner without pipeline; no owner; no contact; unreadable dates and amounts; placeholder dates; too many stages; ownership gap on an important field | [pack default] |
| Governance | medium: field with no description on an important field; fields repeating a meaning; automation changed untested (on); automation owned by an inactive user (on); automation with errors in the last 7 days; stage with no requirements, unenforced requirement or status name; parent named and found but not linked. Low: the rest of these checks | [pack default] |
| Low | role mailboxes; email domain differs from the account's; inactive contacts; possible subsidiaries; probabilities that don't rise; account or contact duplicates flagged "review by hand" (no domain matching several companies; no country on a multi-country domain); required field blank on a contact or an account without open pipeline; picklist variants; owner not in the user list; unused or activity-named stages; unused fields; other ownership gaps | [pack default] |

## Scoring

- **Dimensions.** Each score is the share of records (opportunities, accounts, contacts) that pass
  every assessed check in that dimension. Completeness: required fields, next step, amount.
  Uniqueness: duplicate accounts, contacts, deals and IDs. Validity: picklists, unreadable dates and amounts, malformed
  emails, role mailboxes, junk records, hard bounces. Timeliness: past close date, stale, repeat
  pushes, inactive contacts. Integrity: orphans, single-threaded, hierarchy, email domain vs account.
  Completeness also covers closed-lost deals with no loss reason (scored over closed-lost deals). A dimension is
  scored only over the records its assessed checks examined: checks on deal hygiene look at open
  deals only, so closed deals don't count in those denominators. This starts from Salesforce's
  data-quality dimensions [company].
- **Overall:** share of records with no issue, counting a record with several issues once (the way
  Insycle's CRM Data Grader counts [vendor]). A record is only "clean" for the checks that ran on it.
- **Checks run:** for each object, the record checks that ran out of those that apply to it. The
  scores are labelled "indicative only" when under 50% of the checks ran or fewer than 30 records
  were scored [pack default].
- **Pipeline-weighted:** open amount on deals with no issue ÷ total open amount [pack default].
  Deals with no amount carry no weight here.
- **Accuracy:** only with `--trusted`: share of matched accounts whose industry, country and
  employees (within 10%) agree [pack default for the tolerance]. **Usage:** only when the field
  list has report or automation usage: share of fields used at least once. Otherwise "not
  assessed" (Salesforce [company]).
- **Change since last run:** with `--previous <earlier audit folder>`, the report compares the
  headline scores, the dimension scores and the issue count per check with that run's
  `audit_summary.json`. Without it the report says "first run". Changes in the inputs supplied
  move the numbers too [pack default].
- **No score bands.** No source sets a "healthy" score; one author's 85/70 bands were excluded.
  Scores are for tracking over time.

## Fix plan

`priority = open amount affected × amount-weighted stage weight ÷ effort` [pack default], ranked
highest first; fixes with no open amount follow, worst severity first. HG Insights ranks fixes by
amount × intent signal [vendor]; the pack uses stage weight instead of intent.

- **Stage weight:** the stage's probability (from stage settings or the deals), else its position
  ÷ (open stages + 1), else 0.5 when the stage order is unknown. For accounts, the highest weight
  among their open deals. Other records: 0 [pack default].
- **Effort:** S = 1, M = 2, L = 3. Governance: catch-all picklists and departed owners S; undocumented
  and duplicate-meaning fields, untested changes and failing automations M; stage requirements L. S: contact duplicates, likely duplicate deals, loss reasons, contact hygiene, required fields, next step, amount, past
  close date, stale, pushes, orphans, ownership, unreadable values. M: account duplicates, duplicate IDs,
  single-threaded, picklists, unused fields, hierarchy. L: stage redesign [pack default].
- **Success measure:** "check: N → under T", where T is 10% of N rounded up to the next 5, or 0
  when N is under 10 [pack default]. The format follows Rework's example ("duplicate accounts with
  open pipeline over $25k: 84 down to under 10"), which is an illustration, not a benchmark
  [practitioner].

## Recommendations

Each candidate appears when its check found at least one issue [pack default]. Past close dates,
inactive owners and account merges are "this week" candidates because they distort the forecast
and ownership now; so are automations with errors in the last 7 days (they are breaking records now); the rest
are "this quarter" [pack default]. Within each group candidates are
ordered by fix-plan priority, and at most 3 stay "this week" (pack rule).
Policy changes (required fields, auto-close, stage redesign, field retirement, hierarchy rules)
are marked as decisions. A "re-run with the missing exports" candidate appears when any check
was not assessed.

## Prevention rules and sweeps

| Rule | Default | Source |
|---|---|---|
| Push past-due close dates | weekly flow: +30 days and add one to a push counter | RevOps Co-op [practitioner] |
| Past close date (OPP-001) | block saving an open deal with a past close date, only on a new deal or a changed close date, so old records stay editable | Salesforce sample validation rules [company]; RevOps wiki validation rule catalogue |
| Auto-close inactive deals | early stages only (stages before the late ones): after 90 days without activity, with a manager-override box; later stages get a warning to the owner and manager instead | early-stage only and warn on later stages: RevOps Co-op [practitioner], via the RevOps wiki (stale pipeline); 90 days is a [pack default] (Rework uses "not updated in 90 days" as a hygiene signal, not as an auto-close rule [practitioner]; one operator used 90 days on a 40-60 day cycle) |
| Inactive-owner sweep | weekly | RevOps Co-op admin dashboard [practitioner] |
| Sweep cadence | weekly for revenue risk, monthly for patterns, quarterly for governance | Rework [practitioner] |
| Broken-integration alert | a field that stops being filled | Salesforce [company] |
| Duplicate rules | alert first, block once the backlog is merged; report bypassed alerts | Salesforce duplicate management [company] |
| Required too early | require a field only at the stage where the rep can know the answer | Rework [practitioner] |
| Field retirement | hide from layouts, mark deprecated, stop writes, wait, then delete | Salesforce cleanup module [company] |
| Merge safety | proposals plus a rollback file, applied by the user | Insycle's preview-and-rollback pattern (excerpt) [vendor] |
| Data dictionary | object, field, label, type, definition, owner, allowed values, required-at stage, source system, update rule | Rework [practitioner] |

## Privacy

Masking goes by column. Email addresses are shown as `***@domain` wherever they appear. Phone
columns (phone, mobile, fax, cell, tel) show the last two digits. Free-text columns (notes, comments,
descriptions, memos, messages) also have phone numbers masked by pattern. Other columns are left as
they are, so a ZIP+4 or an account ID like 8100-2001 is never mistaken for a phone. IDs and key
columns (record, survivor, merge and group IDs, every `*_id` column) are never masked.

In the rollback file, `field` holds the export's own header (Billing Zip, AccountId), so a rollback
applies to the export as it was. A cell whose value was masked has `yes` in the `masked` column, and
the report lists those cells by record and field: restore them from the original export. A moved
contact role has no ID of its own: the row's `record_id` is the other side of the role, and
`linked_key` holds the row's other values as JSON (keys are the export's headers), with IDs as they
were before any merge. The rollback file still holds names and titles; keep it local and delete it
once the merges are done.

## Spreadsheet formulas

In `issues.csv`, `fix_plan.csv`, `merge_proposals.csv`, `data_dictionary_draft.csv`,
`archive_proposals.csv` and `reviewed_earlier.csv`, a text cell starting with `=`, `+`, `-`, `@`, a tab
or a carriage return gets a leading apostrophe, so a spreadsheet shows it instead of running it. Plain
numbers (-500, +3, 1e5) are left alone. `merge_rollback.csv` keeps original values exactly so a
rollback restores them; the report counts the values there that a spreadsheet would read as a formula
and names their records [pack default]; OWASP CSV injection guidance [practitioner].

## Config keys (all optional)

`free_mail_domains`, `platform_domains`, `legal_suffixes`, `name_similarity` (picklist spelling
variants), `name_similarity_no_domain`, `stale_days`, `stage_median_multiple`,
`min_deals_for_stage_median`, `push_flag`, `default_required` (field → stage position it applies
from; 1 = every open stage), `won_required`, `account_required`, `contact_required`,
`late_stage_probability`, `min_contact_roles`, `max_open_stages`, `min_stage_share`,
`stage_window_days`, `min_deals_for_stage_share`, `placeholder_share`, `placeholder_values`,
`underused_fill`, `new_field_days`, `auto_close_days`, `accuracy_number_tolerance`,
`duplicate_deal_amount_pct`, `duplicate_deal_days`, `indicative_checks_share`, `loss_reason_placeholders`,
`loss_reason_share`, `merge_size_ratio`, `role_mailboxes`, `junk_words`, `junk_domains`,
`inactive_contact_days`, `never_lose_fields`, `child_owner_follows_parent` (false), `required_placeholders`,
`won_cycle_multiple` (2.0), `won_stage_percentile` (75), `min_won_for_age` (5), `duplicate_new_days` (30), `motion` (blank: detected), `plg_signup_share` (0.5), `unmatched_contacts_expected`
(false), `catch_all_children` (10000), `segment` ("", smb, early-stage, mid-market, enterprise),
governance keys (recorded in the summary's config only when you set them): `field_governance` (false),
`stage_governance` (false), `field_unused_days` (365), `automation_change_days` (90), `automation_error_days` (7),
`automation_idle_days` (90), `catch_all_values`,
`indicative_min_records`, `decimal_separator` ("," or "."), `currency` (3-letter code), `stage_order` (list of open stages,
first to last).

```json
{"stale_days": 21, "stage_order": ["Discovery", "Qualification", "Proposal", "Negotiation"],
 "default_required": {"close_date": 1, "amount": 2, "next_step": 2}}
```

## Not used

Vendor statistics such as "30% of CRM data decays each year" or "25% of records are duplicates"
have no traceable primary source and are never shown. Lusha's own measured figure (12.25% a year,
for one narrow group) shows how shaky the common number is [vendor]. Vendor survey figures
(Validity, Openprise) and Gartner's cost-of-poor-data figure (seen only in an excerpt) are not used
as benchmarks.
