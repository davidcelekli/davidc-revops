# CRM data audit: full workflow detail

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every workflow step in full, including how to read the output critically, the checks from operating examples and how to record reviewed findings, moved verbatim from SKILL.md.

The skill reads files. It never writes to the CRM, never merges or reassigns anything, and never
sends records to an enrichment service. Merges come out as proposals with a rollback file that
the user applies, or doesn't.

## Workflow

1. **Check the files.** Rows per file, columns found and missing, duplicate IDs, date ranges,
   how open and closed deals are told apart, and where the stage order comes from. Tell the user
   which checks will be "not assessed" and what would turn each one on.
2. **Confirm the stage setup.** Ask which stage counts as discovery or qualification, and which
   stages are late. If there is no stage settings export, ask for the stage order and put it in
   the config (`stage_order`), or leave those checks not assessed.
3. **Run the audit:**
   ```bash
   python3 scripts/data_audit.py --opportunities opps.csv [--accounts accounts.csv] \
     [--contacts contacts.csv] [--fields fields.csv] [--users users.csv] [--stages stages.csv] \
     [--contact-roles roles.csv] [--field-owners owners.csv] [--trusted trusted.csv] \
     [--config config.json] [--previous last-audit/] [--decisions decisions.csv] \
     [--automations automations.csv] [--automation-runs runs.csv] [--stage-requirements stage_reqs.csv] \
     [--stage-history stage_history.csv] --as-of YYYY-MM-DD --out data-audit/
   ```
4. **Read the output critically before writing anything:**
   - Merge proposals: open a few groups, low `confidence` first; `match_evidence` says which fields
     matched and how. Same-domain accounts in different countries are flagged as hierarchy gaps, not
     duplicates; check the survivor choice and the reason in each group.
   - Stale deals: if staleness came from last modified, automation edits can hide stale deals.
     Say so. "Aged" compares each open deal's age with twice the median won cycle of every won
     deal in the file, no window (`won_deal_age` in the summary; the pipeline forecast's median uses
     4 quarters, so quote the window with the number), so stale deals can't inflate their own threshold. The 75th
     percentile of won deals is a time-in-stage rule: it runs only with a stage history export.
   - Required fields: a placeholder such as TBD, n/a or "unknown" counts as blank. Read the
     "Required fields by stage" table to find the stage where fields are skipped.
   - Unused fields: a field filled by an integration or used only in reports may still matter.
     Ask before proposing to retire it.
   - Stage share comes from each deal's current stage. A stage deals pass through quickly can
     look unused. Ask before calling it dead.
   - Any file that mixes day-first and month-first dates, or decimal commas and points: confirm
     the format with the user (set `decimal_separator` in the config for amounts, `date_order` for dates).
   - Likely duplicate deals: same account, similar amount and close date can also be a genuine
     second deal (a renewal and an expansion). Check with the owner.
   - If the scorecard says "indicative only", say so in the summary and name the missing inputs.
   - Account hierarchy: a child with a different owner from its parent is normal and isn't flagged
     unless `child_owner_follows_parent` is set. Don't tell the user to reassign child accounts.
     A "catch-all" account holds more than 10,000 contacts, deals and child accounts: unmatched
     records parked in one place.
   - Groups marked "review, don't merge" disagree on customer status or size; "possible subsidiary"
     accounts share a domain but not a name. Ask before treating either as a duplicate. Carry every
     `keep_fields` value (opt-outs, consent) into a merge.
   - Contact archive list (`archive_proposals.csv`): a proposal only. Check for open deals and
     legal holds before archiving.
   - Governance: a field that "repeats another's meaning" matched on its name or description; ask
     which one reports use before retiring either. An automation "not in the user list" may be a system
     or integration user: add it to the users file rather than reassigning it. The automation failure
     rate has no benchmark; read it over time and next to the change record. Validation-rule blocks and
     condition skips are not failures.
5. **Write the fix plan and prevention rules** from `fix_plan.csv` and `prevention_rules.md`.
   Require a field only at the stage where the rep can know the answer.
6. **Write the recommendations** (format below) from the report's candidates plus what you found
   in step 4.

## Checks from operating examples

When auditing enrichment or leased assets, pair effective dates and source confidence with an explicit distinction between contractual entitlement and observed delivery. Check low-confidence or stale records in an exception queue. For agent-assisted edits, sample acceptance and correction by field and compare proposed changes with authorized writes.

Report the eligible population and coverage before interpreting defect-rate changes. For an automation-caused incident, preserve the timeline, identify the affected records, assign remediation and retest recurrence after rollout.

## Decisions: findings already reviewed

Every finding in `issues.csv` and every merge group has a `fingerprint`: a short hash of the check and
its record IDs, the same on every run. When the user has looked at one, record it in a copy of
`templates/decisions.csv`:

| Column | Value |
|---|---|
| `fingerprint` | from `issues.csv` or `merge_proposals.csv` |
| `verdict` | `keep_apart` (not duplicates), `accepted_exception` (known and accepted) or `fixed` |
| `reason`, `date` | free text, for the next reader |

Pass it with `--decisions`. Keep-apart and accepted findings move to "Reviewed earlier" and stop
counting in the scores, issues, fix plan and merge proposals. If a group gains or loses a record, its
fingerprint changes and it shows again. A finding marked `fixed` that is still found stays counted
and is listed as back.
