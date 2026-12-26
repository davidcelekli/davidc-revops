# Method: rules, defaults and limits

Source labels: [research], [survey], [company], [vendor], [operator], [practitioner] or [pack default], as in
`../../revops-icp-scoring/references/method.md`. A [pack default] is this pack's own choice with no named
source behind its size. [operator] is the wiki maintainer's anonymised experience, as recorded in the wiki.
Every threshold can be changed in the config JSON. Sources are in `sources.md`.

## Config file

```json
{
  "timezone": "UTC",
  "business_hours": {"start": "09:00", "end": "17:00", "days": [0, 1, 2, 3, 4]},
  "holidays": [],
  "sla": {"hand_raiser": {"assign_minutes": 5, "touch_business_minutes": 60},
          "mql": {"assign_minutes": null, "touch_business_minutes": 120}},
  "accept_window_hours": 24,
  "acceptance_target": 0.70,
  "rejection_alarm": 0.30, "rejection_alarm_months": 2,
  "disposition_days": 10,
  "handoff_accept_business_hours": 8,
  "pipeline_annualise_min_days": 90,
  "reactivation_window_days": 180,
  "conversion_window_days": 90,
  "ramp_months": 3,
  "balance_band": [0.8, 1.25], "balance_min_expected": 5, "balance_skip_teams": [],
  "small_sample": 20, "date_order": "auto",
  "default_owner_roles": ["queue", "integration", "admin", "system", "default", "api", "unassigned"],
  "sdr_roles": [...], "ae_roles": [...], "csm_roles": [...], "agent_words": [...],
  "hand_raiser_sources": ["demo request", "contact sales", "contact us", "talk to sales", "pricing request", ...],
  "personal_domains": ["gmail.com", "outlook.com", ...],
  "stages": {"inquiry": [...], "mal": [...], "mql": [...], "sal": [...], "sql": [...], "sqo": [...], "customer": [...]},
  "status_words": [...],
  "exit_words": {"sql": [...], "nurture": [...], "recycled": [...], "disqualified": [...]}
}
```

Keys left out keep their defaults; `sla`, `business_hours`, `stages` and `exit_words` can name only the parts to
change. Also read: `columns` and `names` (SKILL.md). An unknown key or a value of the wrong kind stops the run
with a JSON error naming it (exit 1).

## Reading the data

- **Columns:** one column per field, chosen once per file: the config's `columns` first, then built-in names.
- **Timestamps:** ISO (`2026-11-10 10:00`, `2026-11-10T10:00:00`), with `Z` or an offset (`+01:00`, `+0100`),
  or US / day-first text with an optional AM/PM. A value with an offset
  keeps it; one without is read in `timezone`. The system time zone is never used. A date with no time can't be
  timed in minutes: "not assessed".
- **Day/month order:** one order per file. Only dates that read one way (`25/03/2026`, `03/25/2026`) vote; ISO dates,
  impossible ones (`45/13/2026`) and `03/04/2026` don't. Two thirds of the votes [pack default] decide, and the odd
  values are left unread and listed: 2 against 1 is decided, 3 against 2 and 1 against 1 are not. A file with no vote,
  or an undecided one, takes the order the run's other files agree on, and a note says so. When they disagree or none
  tells, it is read month first: the assumption, the number of dates it touches and the setting stand at the top of
  the data notes. In an undecided file a date with one reading keeps it. Only an undecided file that no other file
  settles, with more than 5% of its rows [pack default] on a date with two readings, is withheld: a file the run needs
  (leads or owners) stops it with an error that names the setting, any other file is left out and what needs it says
  "not assessed" and why. `date_order` in the config (`dmy`: 03/04 is 3 April; `mdy`: 4 March; `auto`) always wins. A
  time after the date (`01/02/2026, 10:15 AM`) is fine.
- **Amounts:** `.` decimal point, optional `,` thousands, an optional sign or code. A prefixed dollar (C$, A$, ...)
  or `€`/`£` names the currency; a bare `$` takes the currency column. Pipeline is summed per currency only.
- **Duplicates:** repeated lead ids and repeated emails are noted under Data notes; each row is still counted.
  The template's rule (merge on email, keep the oldest owner unless inactive) is quoted, not applied.

- **Missing columns:** a section whose inputs are absent is "not assessed" with no per-row findings: no
  `first_touch_at` (touch), no `accepted_at` and `rejected_at` (acceptance), no `accepted_at` or no outcome column
  (disposition), a meetings file with neither decision column (handoff). With only one of `accepted_at` /
  `rejected_at`, the status says leads without the other date may be listed as undecided.

## Tiers and the clock start

- **Hand-raiser:** `hand_raise` true, a tier like "hot" or "demo", or a source in `hand_raiser_sources`.
- **MQL:** an MQL / routable time, a tier like "MQL" or "standard", or a stage at MQL or later.
- **Other:** not routable (an inquiry or a product signup); not timed.
- **Clock start:** `mql_at` (the routable moment). Without it, `created_at`, noted in Data notes, because
  measuring from creation penalises leads that took weeks to qualify [wiki: time-to-first-touch pitfalls].

## Speed to lead

| Metric | Formula | Default target | Source |
|---|---|---|---|
| Time to assignment | assigned_at - routable time, wall-clock minutes; median and p90 per tier | hand-raiser 5 min; MQL none | [vendor] ShoutEx template: route and alert a high-intent lead within 5 minutes |
| Time to first touch | first person touch - routable time, business minutes; median, p90 and share within SLA per tier and source | hand-raiser 60, MQL 120 business minutes | [vendor] ShoutEx: 1 business hour for high intent; [company] GitLab: new MQLs within 2 working hours |

- Two clocks on purpose: routing is automated and should run around the clock, so its 5 minutes is wall-clock;
  the touch SLA is written in business hours, so it is counted in business hours (the wiki: "count business hours
  only if the SLA is written in business hours, and say so").
- **Business minutes:** the overlap of [start, end] with each business day's window in `timezone`, skipping
  `holidays` and non-business weekdays. Local wall times are used, so a DST change does not add or drop an hour
  inside the business day. Business hours 09:00-17:00 Monday to Friday are a [pack default].
- **Not a touch:** a `first_touch_type` with "automated", "auto", "system" or "workflow" (and not "manual") [wiki:
  time-to-first-touch, "exclude automated sends"].
- **Open vs breach:** a lead with no person's touch is a breach once business time since the clock start passes
  the SLA; before that it is "Open".
- **Percentiles:** nearest rank (the k-th smallest, k = ceil(p/100 x n)).
- Templates disagree (hand-raiser 15 minutes [vendor: Pedowitz guide], 30 minutes [vendor: Salesforce Admins],
  1 business hour [vendor: ShoutEx], 4 hours [vendor: Pedowitz 2026]); they are targets, not measurements. The
  research behind them: trying within an hour made qualifying nearly 7 times as likely as an hour later
  [research: HBR 2011]; it is 2011 data on web leads, and "qualify" meant reaching a decision maker.

## Unassigned lead rate

- **Formula:** routable leads whose owner is blank, has a role in `default_owner_roles`, or is inactive /
  routable leads [wiki: unassigned-lead-rate].
- **Inactive:** `active` false or a past `end_date`. Judged at the as-of moment for open leads (the owner field
  now) and at the assignment time for leads already closed (rejected, SQL or disqualified), so a departed rep's
  old closed leads are not counted.
- **Target:** close to zero for leads older than the routing SLA [wiki reasoning: pack default]. An owner not in
  the owners file is listed, not judged. Without an owners file, only blank owners count ("partly assessed").

## Leads at owned accounts

- **Matching:** `account_id`; else the lead's `domain`, else its email domain, against the accounts' domains,
  including parent domains (`eu.acme.example` matches `acme.example`). Personal domains (`personal_domains`) are
  "not matched: send to review" and are never matched by company name [wiki template: matching table].
- **Owned:** a customer, an account with an owner, or an open opportunity.
- **Expected owner:** the opportunity owner, the AE or the CSM; with an expansion intent (expansion, upsell,
  renewal, add-on, more seats) at a customer that has a CSM, the opportunity owner or the CSM [operator: new team
  or new product to the AE, expansion of the current agreement to the CSM].
- **Severity:** high when the lead sits with an SDR, medium otherwise. Leads already counted as unassigned are not
  repeated here.

## MQL acceptance

- **Formula:** MQLs (hand-raisers and MQLs) accepted / MQLs accepted or rejected, cohort by the month the lead
  became routable; leads still inside `accept_window_hours` of the clock start are left out [wiki:
  mql-acceptance-rate].
- **Window:** 24 hours with a reason [vendor: Pedowitz guide]. Past it with no decision: listed. A rejection with
  no reason: listed.
- **Target:** about 70% or more [operator]; 70-90% [vendor: Pedowitz guide]. Under target is flagged.
- **Scoring-review trigger:** rejection above 30% in `rejection_alarm_months` (2) consecutive months [vendor:
  Rework template, which calls its number a placeholder].
- **Near 100%** (98% or more on 20+): a caution, because reps may accept everything and reject later [wiki:
  mql-acceptance-rate pitfalls].

## Lead disposition coverage

- **Formula:** accepted leads (SAL) with an SQL, or an exit status (nurture, recycled, disqualified), dated by
  day N / accepted leads whose day-N window has closed (accepted_at + N days <= as-of) [wiki:
  lead-disposition-coverage]. Shown beside it and labelled stricter than the wiki:
  `lead_disposition_coverage_with_reason`, where an exit counts only with a `disposition_reason` (the wiki's
  "what good looks like": every non-SQL outcome has a reason code).
- **N = 10** calendar days [vendor: ShoutEx; some teams allow 14]. Target close to 100% [operator].
- An exit with no reason counts in the wiki figure, not in the stricter one, and is listed (`exit_without_reason`); an outcome after day N is "no outcome by day N" with the late date
  shown. The SQL time comes from `sql_at` or a disposition word in `exit_words` (a
  negated one, such as "Not converted", is not that exit).

## Stages and statuses

- A stage value that is a status word (`status_words`) or an exit word is "stage holds a status"; a status value
  that is a stage name is "status holds a stage" [vendor docs: HubSpot keeps a forward-only lifecycle stage and a
  separate lead status]. No status column at all: "one field".
- A stage value in neither list is "not in the configured stage list: confirm its written definition"
  [company: Forrester, one written definition per stage].
- Backward stage moves need stage field history: "not assessed" (wiki question LLC-Q04). Written, signed
  definitions can't be read from data (LLC-Q01).

## Nurture, recycle and reactivation

- Every nurture or recycled lead needs a reason and a return date [operator: a reason and a cooling period].
- **Reactivation:** nurture/recycled leads whose `requalified_at` falls within `reactivation_window_days` of the
  exit / such leads whose window has closed [wiki: recycled-lead-reactivation-rate]. 180 days follows the wiki's
  "for example 6 or 12 months". No published benchmark. Without a `requalified_at` column: "partly assessed".

## Lead distribution balance

- **Per team, calendar month and lead tier:** expected_i,t = the team's leads of tier t x w_i / sum(w), w_i = sum
  over the month's business days of weight x ramp fraction on days the rep is available (employed, active, not
  away). ratio = received of tier t / expected_i,t; the lowest and highest ratio per team, month and tier are in
  the summary (`balance.by_tier`) and the report [wiki: lead-distribution-balance, "for the same team and lead
  tier"]. The all-tier ratio (all of the team's leads) is kept beside it in `rep_balance.csv`.
- **Pool:** routable leads owned by an active person on a team, excluding leads at owned accounts (they follow
  the account [operator]).
- **Ramp fraction:** min(1, days since start / (ramp_months x 30.4375)), linear. Three months is the 2025 SDR
  survey's average ramp [survey: Bridge Group]; the linear shape is a [pack default].
- **Flag:** ratio outside [0.8, 1.25] [pack default], when expected or received is at least
  `balance_min_expected` (5) [pack default]; an over-share while ramping is worded "the rotation ignores ramp".
  The all-tier ratio raises `uneven_distribution`; a tier ratio raises `uneven_distribution_by_tier` when its
  verdict differs from the all-tier one (so an even total that hides one rep getting every hand-raiser is
  flagged, and a rep already flagged the same way overall is not flagged twice).
  Built-in round robin assigns equally and only to active users, so weighting needs setting up [vendor docs:
  HubSpot]. Teams of three or fewer get a note: a simple rotation with a shared holiday calendar can be enough
  [wiki inference].
- **Leave:** a lead assigned on a day inside the owner's `away` range is listed.

## Lead reassignment rate

- **Formula:** routed leads with an owner change that is not a planned handoff / routed leads [wiki:
  lead-reassignment-rate]. Left out: changes from a blank or default owner (the first assignment out of a queue)
  and SDR-to-AE changes (planned handoffs). A change with no reason is listed [wiki reasoning].
- **Routed leads:** routable leads that have an owner. A lead with a blank owner was never routed, so it is in
  neither count [wiki: lead-reassignment-rate].

## SDR handoff, meeting conversion and pipeline per SDR

- **Held:** meetings with a held time not after the as-of moment and an outcome that is not a no-show,
  cancellation, reschedule, "not held", "did not attend" or "missed" (counted apart as no-shows); "Declined" is one too,
  unless the meeting has an accepted or rejected time, which makes it the rep's decision [wiki: sdr-meeting-conversion-rate].
- **Window:** the AE accepts or rejects within 8 working hours of the meeting [company: GitLab], counted in
  business minutes. Meetings still inside it with no decision are left out. A meeting with a date but no time
  can't be timed: any acceptance counts, no decision is judged from the next day, and the status says how many.
- **Conversion:** held meetings accepted within the window / held meetings whose window has closed or that have a
  decision. Accepted after the window: listed, not counted as converted. No decision after the window and
  rejections without a reason: listed. The 2025 survey's quotas imply about 60% (derived from quotas, not
  measured) [survey: Bridge Group]; shown for context only.
- **Pipeline per SDR:** the amount on every meeting the AE accepted, inside the window or late, per currency,
  / ramped SDR FTE (each SDR's average ramp fraction over the period, employed days only) [wiki:
  pipeline-per-sdr, "accepted by an AE in the period"]. The acceptance window belongs to meeting conversion, not
  to pipeline: late acceptances count and are shown apart (`pipeline_accepted_late`). Rejected and undecided
  meetings are left out. The period runs from the first to the last held meeting; the figure is x 365 / days
  only when that span is at least `pipeline_annualise_min_days` (90) [wiki: "annualised from a quarter"; 90 days
  is the pack's reading of a quarter]. A shorter span is given for the days covered
  (`pipeline_per_sdr_in_period`, with `annualised: false`) and `metrics.pipeline_per_sdr` is null. Split into
  meetings held, accepted, and accepted x average value per currency: the average divides a currency's pipeline
  by the accepted meetings with an amount in that currency, never by all of them. Accepted meetings with no
  readable amount are counted apart. The value is the meeting row's amount; the wiki asks for the value at
  sales-qualified, which the file does not hold separately. Agent-booked meetings are left out of the human
  figure. Survey median $3.78M a year, driven by deal size [survey: Bridge Group 2025]: context, not a target.
- **AI agent:** meetings whose `booked_by` or SDR name holds an agent word. Conversion on the same definition as
  people; human meetings in the same period and before the agent's first meeting are shown. No human meeting
  before the first agent meeting: "no baseline" [practitioner: Vercel ran six weeks in shadow mode, self-reported].

## Lead stage conversion

- **Pairs:** MQL->SAL, SAL->SQL, SQL->SQO; cohort by the date the lead entered the earlier stage; converted if the
  later stage came within `conversion_window_days` (90) [wiki: lead-stage-conversion-rate]; cohorts whose window
  has not closed are left out. SQO comes from `sqo_at` or a meeting the AE accepted for that lead.
- A skipped stage counts as passed through [wiki pitfall], on the day of the next stage the lead reached, at both ends: a
  hand-raiser that went straight to SQL is converted in MQL->SAL and has entered SAL->SQL. The same holds for an SQO time with
  no SQL time.
- A stage with no column, or with a blank one, is "not assessed" for both steps it belongs to, never 0%. A blank column after
  a dated stage, with nothing dated later, is a stage nobody has reached yet: that is a real 0%.
- A date without a time is compared by day. A later stage dated before the earlier one, within the window, was filled
  in late: the lead counts as passed (`dated_before`). One from longer before, or an acceptance from before the lead
  became an MQL, is an earlier cycle or a wrong date: the lead entered the stage and has not passed it since, so it
  stays in `entered` only (`not_passed_dated_before`). With more than one such lead and over 10% of the step [pack
  default], it is "not assessed". The report gives both numbers. With several accepted meetings the first one counts.
- Output: the report table, `stage_conversion.csv` (step, source, converted, entered, conversion_rate as a share,
  window_days, small_sample, status, dated_before, not_passed_dated_before) and `stage_conversion` in the JSON, with
  these limits: MAL->MQL is not assessed (no time for entering MAL in the file), and the split is by source only, not
  by segment or motion.
- Published MQL-to-SQL figures differ five-fold because definitions differ, and the "13%" figure was lead to
  opportunity [vendor: Visionary Marketing; practitioner: MarketScale]: the report compares only with the
  company's own trend.

## Routing spec

- **Evaluation:** first match wins; a rule matches when every condition holds (AND); a list value means any of;
  text compares case- and punctuation-blind; booleans read yes/true/1 [vendor docs: Salesforce assignment rules].
  Nothing matched: the spec's fallback; no fallback: "no rule matched".
- **Targets:** `account_owner`, `csm`, `opportunity_owner` (from the matched account), `team:X` (the owner's team),
  `owner:X`, `queue:X`, `nurture` (no person).
- **Shadowed rule:** a later rule whose every value set is inside an earlier rule's conditions (the earlier rule
  has no condition the later one lacks), so it can never fire.
- **Field names:** rule fields are matched like headers (case and punctuation blind). A field that is neither a
  leads column nor a derived fact (`hand_raiser`, `customer`, `owned_account`, `open_opportunity`,
  `matched_account`, `personal_email`, `source`, `tier`, `intent`, `stage`, `status`) is a high finding: the
  rule can never match.
- **Logged rule:** a `routing_rule` value that differs from the rule that should fire is noted.
- **Draft:** `routing_spec_draft.md` follows the wiki template's eight sections, filled from the data and the
  config; the example rule order (R01-R09) is the wiki's, which it marks as its own inference.

## Limits

- One business calendar per run. Regional SLAs need one run per region.
- No stage history, so backward moves and time-in-stage are not assessed.
- No activity log: only the first touch on the lead row is read, so "5-8 touches over 7-10 days" is not checked.
- Matching is by domain only. Subsidiaries with other domains need their domains listed on the parent account.
- The SLA defaults are vendor and company templates. Confirm the team's own numbers in prep.
