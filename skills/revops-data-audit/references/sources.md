# Sources behind the defaults

Read on 2026-12-05. Labels as in `method.md`. Vendor material supports the practice described,
not the size of any number. "(excerpt)" means only a search excerpt was read.

| Topic | What it supports | Source |
|---|---|---|
| Quality dimensions | six dimensions with a test each; next steps among the most often missing fields [company] | Salesforce Trailhead: https://trailhead.salesforce.com/content/learn/modules/data_quality/data_quality_assess_your_data |
| Stewardship, broken integrations | stewards review on a schedule; alert when a field stops being filled [company] | Salesforce Trailhead: https://trailhead.salesforce.com/content/learn/modules/data-management-fundamentals/ensure-data-quality |
| Duplicate rules | Jaro-Winkler on first names in the standard contact and lead matching rule; block or alert; report bypassed alerts [company] | Salesforce Trailhead: https://trailhead.salesforce.com/content/learn/modules/sales_admin_duplicate_management/sales_admin_duplicate_management_unit_2 |
| Unused fields, picklists | unused vs abandoned; skip fields created in about the last 6 months; compare value counts; safe retirement [company] | Salesforce Trailhead: https://trailhead.salesforce.com/content/learn/modules/data-cleanup-fundamentals/clean-up-unused-fields-and-field-configuration |
| Stage requirements | Won and Lost stages; probability per stage; conditional stage properties [company] | HubSpot: https://knowledge.hubspot.com/object-settings/set-up-and-customize-pipelines |
| Data quality tools | duplicate, empty and unused properties [company] | HubSpot: https://knowledge.hubspot.com/data-management/use-data-quality-tools |
| Overall score | percentage of records with no data issues; read-only grader [vendor] | Insycle CRM Data Grader: https://ecosystem.hubspot.com/marketplace/listing/crm-data-grader |
| Merge safety | preview, stored operations, rollback (excerpt) [vendor] | Insycle: https://ecosystem.hubspot.com/marketplace/listing/insycle |
| Contact matching | match on email, never on name alone (excerpt) [practitioner] | SalesforceBen: https://salesforceben.com/salesforce-duplicate-rules/ |
| Account matching | fuzzy name, domain; legal suffixes; personal email domains excluded; by default a shared domain alone is not enough for a match (excerpt) [vendor] | LeanData: https://leandata.com/blog/lead-to-account-matching/ |
| Pipeline hygiene | past-due close dates, push counter, auto-close with override, inactive-owner dashboard, contact roles [practitioner] | RevOps Co-op: https://revopscoop.com/post/crm-pipeline-hygiene-fixes |
| Audit rules | past close date, 30 days without activity, fewer than 2 contacts, amount missing, fixes ranked by amount [vendor] | HG Insights: https://phoenix.hginsights.com/gtm/workflows/pipeline-hygiene-audit |
| Hygiene signals, sweeps | past close dates, no next step, "not updated in 90 days" as a signal (the 90-day auto-close is the pack's own default); weekly/monthly/quarterly sweeps; cleanup sprint format [practitioner] | Rework: https://resources.rework.com/libraries/revenue-operations/crm-data-hygiene |
| Field governance | one owner per field; require only when known; placeholder rate [practitioner] | Rework: https://resources.rework.com/libraries/revenue-operations/crm-field-governance |
| Data dictionary | entry fields; start with costly fields [practitioner] | Rework: https://resources.rework.com/libraries/revenue-operations/revenue-data-dictionary |
| Stage age | flag against segment averages and days in stage (excerpt) [vendor] | Clari: https://www.clari.com/blog/top-sales-metrics-to-identify-at-risk-opportunities/ |
| Stage criteria | clear, objective criteria between stages (excerpt) [practitioner] | Winning by Design: https://winningbydesign.com/design/gtm-process-design |
| Account hierarchy | one parent per account; reparenting doesn't update child owners [vendor] | Traction Complete: https://tractioncomplete.com/articles/salesforce-account-hierarchy-audit/ · Fullcast: https://support.fullcast.com/docs/configuring-the-account-hierarchy-policy-in-salesforce |
| Public example | stages with exit criteria [company] | GitLab handbook: https://handbook.gitlab.com/handbook/sales/commercial/comm-sales-opp-stages/ |
| Decay figures | the common "30% a year" has no primary source; Lusha's own 12.25% is narrow [vendor] | Lusha: https://lusha.com/blog/b2b-data-decay-rate-measured/ |
| Merge rollback test | apply the merge proposals to a copy, apply the rollback, require the original back; no record in two groups. Idea only, no code copied | agentic-qe (MIT), database-testing skill |
| Finding fingerprints, decisions | a stable hash per finding; reviewed findings suppressed by fingerprint until their records change. Idea only; the 12-character length and the verdicts are [pack default] | Cloudflare security-audit-skill (MIT), VALIDATION-AND-REPORTING |
| Merge evidence | per-field match evidence, a confidence label, nicknames as supporting evidence only. Idea only; the confidence rules and the nickname list are [pack default] | agency-agents (MIT), specialized/identity-graph-operator |
| Formula-safe CSVs | prefix cells starting with = + - @ tab or CR [practitioner] | OWASP: https://owasp.org/www-community/attacks/CSV_Injection |

Check ideas prompted by B2B-revops-skills (MIT, Rutger Katz / Neon Triforce), revopsskills (MIT, Stan Rymkiewicz / DefaultHQ) and coreyhaines31/marketingskills; no thresholds adopted.
revopsskills is published by a vendor and cites no sources [vendor]. Every threshold behind those checks
(loss-reason share, merge size ratio, role-mailbox and junk lists, 365-day archive line) is a [pack default].
RFC 2142 (https://www.rfc-editor.org/rfc/rfc2142) lists common role mailbox names [research].

Not used as benchmarks: data decay and duplicate percentages, Validity and Openprise survey
figures, Gartner's cost figure (excerpt only), Openprise's Nutanix case figures (reported by the
vendor), and the 85/70 score bands from one author's blog. Forrester's view on stage criteria is
cited in the pack spec but isn't in this skill's research notes, so it isn't used here.
