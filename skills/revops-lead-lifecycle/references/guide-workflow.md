# Lead lifecycle: full workflow detail

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every workflow step in full, including the sample-data commands, how to read each report section with its thresholds and sources, and the checks from operating examples, moved verbatim from SKILL.md.

Answer one question from a company's own exports: is every lead routed, answered in time, given a decision and
an outcome, and sent to the right owner? Every finding names its metric, the metric's definition, the evidence
row and the threshold with its source. A value the files can't establish is "not assessed", never a guess.

The skill reads files only. It never reassigns a lead, changes a routing rule, or contacts anyone. The routing
spec it writes is a draft for people to agree.

## Workflow

1. **Check the files.** Tell the user which sections will be "not assessed" and what unlocks them (no owners:
   no queue or ramp checks; no accounts: no owned-account routing; no meetings: no handoff section).
2. **Run:**
   ```bash
   python3 scripts/lead_lifecycle.py --leads leads.csv --owners owners.csv --accounts accounts.csv \
     [--meetings meetings.csv] [--owner-history owner_history.csv] [--routing-rules routing_rules.json] \
     [--config config.json] [--as-of YYYY-MM-DD] --out lead-lifecycle-report/
   ```
   On the sample data (from the pack root):
   ```bash
   D=skills/revops-lead-lifecycle/examples/data
   python3 skills/revops-lead-lifecycle/scripts/lead_lifecycle.py --leads $D/leads.csv --owners $D/owners.csv \
     --accounts $D/accounts.csv --meetings $D/meetings.csv --owner-history $D/owner_history.csv \
     --routing-rules $D/routing_rules.json --config $D/config.json --as-of 2026-12-01 \
     --out skills/revops-lead-lifecycle/examples/report
   ```
   The same command (and `--prep` with the first four files, `--out .../examples/prep`) regenerates the examples;
   a test fails when they are stale. `tools/make_lead_lifecycle_data.py` rebuilds `examples/data/`.
   `--as-of` is midnight at the start of that day in the config zone; without it, the latest time in the files.
3. **Read the report critically before writing anything.**
   - **Speed to lead** per tier (hand-raiser, MQL) and source: median and p90 time to assignment (wall clock:
     routing should be instant around the clock) and time to first touch (business minutes, because the SLA is
     written in business hours). Defaults: route a hand-raiser in 5 minutes and touch it within 60 business
     minutes [vendor template]; MQLs within 120 business minutes [company]. A Saturday demo request answered at
     09:40 Monday is 40 business minutes: inside. A lead with only an automated send is a breach once the SLA
     time has passed. Say these are agreed targets, not research results.
   - **Unassigned:** a queue, default, integration or inactive owner, or none, is unassigned, never "assigned
     fast". The owner is judged now for open leads and at assignment for closed ones.
   - **Owned accounts:** leads are matched by account_id, then email or company domain (subdomains too);
     personal email domains are "not matched", never matched by company name. A lead at a customer, an owned
     prospect or an open opportunity must go to the opportunity owner, the AE or the CSM (the CSM when the
     intent is expansion). One sent to an SDR is high severity.
   - **MQL acceptance:** accepted / decided, with leads still inside the 24-hour window left out and leads past
     it with no decision listed. Target 70% or more [operator; vendor template 70-90%]. Rejection above 30% two
     months running triggers a scoring review [vendor template, called a placeholder]. Near 100% is a warning,
     not a success: read it beside SAL-to-SQL.
   - **Outcome by day 10:** of accepted leads whose window has closed, the share with an SQL or an exit status
     by day 10 [wiki; vendor template]. Beside it, labelled as stricter: the share with a reason on every exit.
   - **Distribution:** per team, month and lead tier (hand-raiser, MQL), received / expected, expected from weight
     x available business days x ramp fraction (linear over 3 months [survey; linear shape pack default]); the
     lowest and highest ratio per team, month and tier, with the all-tier ratio beside it. Outside 0.8-1.25 is
     flagged [pack default], all tiers together (`uneven_distribution`) and within a tier when that shows what the
     total hides (`uneven_distribution_by_tier`: an even count where one rep gets one tier's leads); an over-share while ramping says "the rotation ignores ramp". Leads assigned during leave are
     listed. Leads at owned accounts are left out (they follow the account). Small teams get a note, not a verdict.
   - **Stages and statuses:** activity words in the stage field, stage names in the status field, stage values
     not in the configured list. Backward moves need field history: "not assessed".
   - **Nurture and recycle:** nurture or recycled leads without a reason or return date; reactivation within 180
     days, counting only closed windows (no published benchmark).
   - **SDR handoff:** held meetings (no-shows out, meetings still inside the 8-working-hour window out) the AE
     accepted within the window [company]. Late acceptances, no decision and rejections with no reason are listed.
     Pipeline per ramped SDR counts every meeting the AE accepted, late ones too (shown apart), and is split into
     meetings held, accepted, and accepted x average value, each currency on its own. It is annualised only when the
     meetings span at least 90 days (`pipeline_annualise_min_days`) [wiki: "annualised from a quarter"]; a shorter
     file gives the figure for the days covered and says so. Agent-booked meetings are compared with people on the same definition; with no human meetings
     before the agent's first one, "no baseline".
   - **Routing:** with a spec, each routable lead is run through the rules (first match wins) and its owner
     compared; rules that can never fire (a specific rule under a general one) are named. Without one, read
     `routing_spec_draft.md` with the user.
4. **Write the deliverables** from the report and CSVs. Quote rates with their n; "small sample" under 20.

## Checks from operating examples

For mixed inbound, outbound and outsourced teams, replay an inbound event on an outbound-active account, a duplicate account and an expired pool assignment. Check ownership precedence, suppression of duplicate outreach, the release clock and receiving-team acceptance. Compare qualified handoffs across source and region with the same stage definitions and observation window.

Test routing changes on an eligible, bounded cohort. Pair faster routing with sales acceptance and suppression of duplicate contact. Time and classify assignment, acknowledgement and qualifying response separately.
