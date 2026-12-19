# Method: formulas, thresholds and their sources

Source labels follow the wiki's evidence labels: [company] (one firm's own practice or target), [operator]
(the maintainer's anonymised experience, as recorded in the wiki), [vendor], [filing], [research], and
[unsourced] (the wiki's own working rule, marked unsourced there). A **[pack default]** is this pack's own
choice with no source behind its size. Every threshold is a config key; a company's own written targets
replace these defaults.

Wiki root: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/

## Config file

```json
{
  "timezone": "UTC", "date_order": "auto", "business_hours": ["09:00", "17:00"], "weekend": [5, 6], "holidays": [],
  "window_days": 90, "cohort_days": 180, "wwp_window_days": 90,
  "provision_sla_business_days": {"standard": 0, "custom": 10},
  "kickoff_target_days": 14,
  "first_value_target_days": {"default": 30},
  "onboarding_target_days": {"default": 45},
  "support_targets": {"Enterprise": 8, "Premium": 24, "Standard": 48, "Self-serve": 72},
  "support_clock": "weekdays",
  "sla_goal": 0.95, "escalate_after_hours": 1, "ai_reply_counts_as_first_response": false,
  "repeat_contact_days": 7, "ticket_share_ratio": 1.5, "ticket_share_min": 0.2,
  "unlinked_ticket_max": 0.05, "min_tickets_for_rate": 20,
  "excluded_ticket_values": ["spam", "duplicate", "merged", "test"],
  "csm_before_close_tiers": ["Enterprise"], "csat_satisfied_min": 4,
  "handoff_required": null
}
```

`templates/config.json` holds the same defaults. Keys left out keep them. `first_value_target_days` and
`onboarding_target_days` take product types as keys (`{"default": 30, "api": 60}`); `support_targets` takes
tier names, each as hours or `{"hours": 8, "clock": "business"}`, from the highest tier down: the first one is the top
tier in the checks below, and a data note says so when a later tier on the same clock has a tighter target. Also read: `columns` and `names` (SKILL.md).
An unknown key or a value of the wrong kind stops the run with a JSON error naming it (exit 1).

## Reading the data

- **Columns:** one column per field per file: the config's `columns` first, then built-in names (`closed_won_date`,
  `opportunity_id`, `case_id`, `first_reply_at` ...). Headers not read are listed by `--prep`.
- **Dates and times:** ISO (`2026-11-02`, `2026-11-02 14:05`, `2026-11-02T14:05:00Z`, with or without an offset),
  `YYYY/MM/DD`, US or day-first numeric dates (one order per file, see the next line), and text dates. A time with an offset is converted to `timezone`; a time without one is
  read as `timezone` wall-clock time. Hours are counted on the local wall clock.
- **Day/month order:** one order per file. Only dates that read one way (`25/03/2026`, `03/25/2026`) vote; ISO dates,
  impossible ones (`45/13/2026`) and `03/04/2026` don't. Two thirds of the votes [pack default] decide, and the odd
  values are left unread and listed: 2 against 1 is decided, 3 against 2 and 1 against 1 are not. A file with no vote,
  or an undecided one, takes the order the run's other files agree on, and a note says so. When they disagree or none
  tells, it is read month first: the assumption, the number of dates it touches and the setting stand at the top of
  the data notes. In an undecided file a date with one reading keeps it. Only an undecided file that no other file
  settles, with more than 5% of its rows [pack default] on a date with two readings, is withheld: with neither deals
  nor tickets left the run stops with an error that names the setting, any other file is left out and what needs it
  says "not assessed" and why. `date_order` in the config (`dmy`: 03/04 is 3 April; `mdy`: 4 March; `auto`) always
  wins. A time after the date (`01/02/2026, 10:15 AM`) is fine.
- **Amounts:** `.` decimal point, optional `,` thousands, an optional currency sign or code. A prefixed dollar
  (C$, A$, US$ ...) names its currency; a bare `$` leaves it to the currency column. ARR is never summed across
  currencies: with more than one, revenue share is "not assessed".
- **Duplicates:** a repeated deal id or ticket id uses the first row and says so in Data notes.
- **Matching** provisioning, onboarding and handoff rows to deals: on `deal_id`; a row with only an account
  matches when that account has exactly one won deal, else it is listed as unmatched. The wiki: "with no shared
  ID between the CRM and the product, matching is guesswork; fix the ID first" (won-without-provisioning).
- **Does the file join?** The share of rows that match no won deal is noted. With rows and not one match, that check is "not
  assessed: no row ... matches a won deal": "no record" for every deal would be about the IDs. An empty file is still judged.
- **Won deals:** status Closed Won, Won, Signed, Booked or blank; negated forms ("Closed - Not Won") are not won.
  "Closed Won - awaiting PO" is won, "Won - pending signature" isn't yet. Stages not
  known as won or lost (such as HubSpot's numeric codes) are listed, and with no won deal at all provisioning, onboarding and
  handoff are not assessed. Reversed, Cancelled or Void bookings are left
  out, as the wiki's won-without-provisioning formula excludes deals reversed by the booking check.
- **Self-serve deals** (`motion` self-serve, PLG, online, checkout, in app) are left out of provisioning and the
  handoff: the product provisions them [wiki formula exclusion], and the handoff template says Part B shrinks to
  fields captured at signup for self-serve.

## Clocks

| Clock | Counts | Use |
|---|---|---|
| `calendar` | every hour | targets written in calendar hours |
| `weekdays` (default) | 24 hours on each working day; weekends and `holidays` count nothing | PostHog's targets are hours "Monday to Friday" [company] |
| `business` | `business_hours` on working days | targets written in business hours |

The wiki: "Business hours or calendar hours must match how the target is written" and "Business-hours and
calendar-hours figures can't be compared" (first-response-time). Prep asks which clock the contract uses.
Business days (provisioning) are working days: not in `weekend`, not in `holidays`.

## Closed-won handoff and provisioning

| Measure | Formula | Threshold | Source |
|---|---|---|---|
| Time to provision | business days d with start_ref < d <= provisioned date, where start_ref = later of close date and contract start, moved to the next business day when it falls on a weekend or holiday; 0 when provisioned on or before start_ref. Median and nearest-rank p90, split by product type, standard vs custom and method | -- | wiki working definition [unsourced] on metrics/time-to-provision.md ("the later of the closed-won timestamp and the contract start date"; median and p90; split standard/custom and automatic/manual) |
| Provisioning service level | standard products: `provision_sla_business_days.standard` = 0 (the same business day; for a start on a weekend or holiday, the next business day, and a note counts those deals) | 0 | [operator] "Standard products are provisioned automatically, the same day" (time-to-provision) |
| | custom products (`custom` = yes): 10 business days | 10 | **[pack default]**: the wiki says only that custom products "have a written service level"; set yours |
| Won without provisioning | deals won in the last `wwp_window_days` (90) whose service level has passed (as-of date after the due date) with no completed provisioning record ÷ all such deals past their service level. A record whose status is failed, pending or in progress, or with no completion date, is not a completion. List every deal with its owner | any deal is a finding | wiki working definition [unsourced] on metrics/won-without-provisioning.md: 90-day window, exclusions (future starts, self-serve, reversed), "report the list as well as the rate"; [operator] daily list of unprovisioned deals |
| Metering not confirmed | usage, hybrid, credit or pay-as-you-go deals with no `metering_live_at` on or before the later of start_ref and provisioning | any | [filing] usage revenue arrives only as customers consume (Snowflake 10-K), via won-without-provisioning and manual-provisioning-after-close ("metering and contract rates are live before a usage deal's start date") |
| Kickoff before access | kickoff date earlier than the provisioning date | any | wiki working rule [unsourced]: "Provisioning finishes before the kickoff meeting"; "Kickoff before access ... check provisioning before booking the kickoff" (onboarding-implementation) |
| Handoff completeness | filled required fields ÷ required fields, per deal; a deal is complete when nothing is missing. Blank cells and placeholders (TBD, TBA, todo, ?, -, see notes, see email, pending ...) are missing; "None" and "n/a" are answers | every field | [company] the template's Part A and Part B (closed-won-handoff-package), built on GitLab's handoff (objectives and success measures, stakeholders, risks, services scope, open issues) |
| Conditional fields | `usage_terms` only for usage-priced deals; `non_standard_approval` only when `non_standard_terms` is yes; Part B only for new customers (expansions carry Part A only); `technical_environment` only for api, data, platform and integration products | -- | the template ("usage commitment, credits, overage" rows; "every deviation has an approval"; adapt for API and data products: context-lost-at-cs-handoff) |
| No handoff record | a sales-assisted won deal (new or expansion, in the last `cohort_days`) with no package row | any | wiki failure mode context-lost-at-cs-handoff: "Won deals with no handoff record" is a signal [unsourced] |
| CSM before close | for tiers in `csm_before_close_tiers`: `csm_assigned_at` on or before the close date | any miss | [company] GitLab introduces the CSM during technical evaluation or proposal, before close |

## Onboarding and time to value

New customers only (deal type new, read after renewal and expansion words, so "New product for existing customer" is an
expansion: blank, "New Business", "New logo" and HubSpot's stored `newbusiness` read as new;
`existingbusiness` as expansion; any other word ("Logo", "Neukunde") is not guessed and is listed in the data notes
  and the JSON (`inputs.deals.unknown_types`); not renewals, expansions, self-serve or reversed deals), with a start in the
last `cohort_days` (180, **[pack default]**). Onboarding start = the later of the contract start date and the
provisioning date (with no provisioning file, the contract start date, and the report says so).

| Measure | Formula | Threshold | Source |
|---|---|---|---|
| Days to kickoff | kickoff date - contract start date; missing once the target has passed | 14 days | [company] GitLab: engage the customer within 14 days of the start date |
| Success plan | present, with a baseline, a success measure and a target date (placeholders do not count) | all four | [operator] "Every onboarding account has a written success plan with a baseline, a dated success measure and a first-value milestone" (onboarding-without-success-criteria). Checked once a kickoff or plan is recorded |
| Time to value | first-value date - onboarding start, in days; median and p90 by product type and by tier; plus the share that reached first value by its target date, of those whose target date has passed | 30 days default, per product type | wiki working definition [unsourced] (metrics/time-to-value.md: the later of start and provisioning; "report next to it the share of the cohort that has not reached first value"); [company] GitLab: first value within 30 days |
| First value overdue | no first value and onboarding start + target < as-of | per product type | as above |
| First value is go-live | first value on the go-live date with an event that is blank or names go-live / set-up | Check, not a failure | wiki: "Counting go-live or set-up complete as value makes the number look good while customers don't use the product" [unsourced]; [company] GitLab counts first value at 10% of licences in use |
| Onboarding duration | exit date - onboarding start, in days; median and p90 by product type and tier | 45 days default, per product type | wiki working definition (metrics/onboarding-duration.md); [company] GitLab: onboarding complete within 45 days |
| Onboarding past target | open (no exit) and as-of - onboarding start > target | per product type | wiki: "Also report open onboardings older than their target" |
| Exit without first value | an exit date with no first value | any | [company] GitLab and [operator]: exit on criteria (first value reached, plan agreed), not a date |
| One target for every product | only `default` is set and the data holds more than one product type | a note in the report | [operator] "One target for every product makes integration products look late; set targets by product type" |

The operator's example durations ("about a week" for a simpler product, longer for an API product) and
vendor targets ("under 14 days") are not used as defaults: the wiki calls the vendor figure asserted, not
measured. Set your own per product type.

## Support

The window is the `window_days` (90) before the as-of date (inclusive). A tier comes from the account (the CRM
account is the master [operator]); a ticket's own tier is used only when its account is unknown. A ticket whose
status or type is one of `excluded_ticket_values` (spam, duplicate, merged, test; the whole value, any case), a
repeated ticket id, and tickets raised by staff are left out of every support measure and counted [wiki:
tickets-per-account-by-tier, "Excluded: ... spam and duplicates"; first-response-time exclusions; merged and test
are a **[pack default]**]. The report and the JSON (`support.excluded_in_window`) give how many spam and duplicate
tickets were left out in the window, by value; add your helpdesk's own value (such as "junk" or "abuse") to the
list. A type such as "Duplicate charge" is not the value "duplicate" and stays in.

| Measure | Formula | Threshold | Source |
|---|---|---|---|
| First response time | first human reply - created, in hours on the tier's clock. `first_human_response_at` when given; else `first_response_at` when `first_response_by` is a person (or blank). An automatic acknowledgement never counts; an AI reply counts only with `ai_reply_counts_as_first_response` | -- | wiki (first-response-time): "Automatic acknowledgements don't count"; "Decide whether its [an AI agent's] reply counts as a first response" |
| Due time | created + target hours on the tier's clock | per tier: Enterprise 8, Premium 24, Standard 48, Self-serve 72, weekdays | [company] PostHog's four plan targets (Enterprise 8 h, Scale 24 h, Boost 48 h, pay-as-you-go 72 h, Monday to Friday), renamed; replace with your own |
| SLA compliance | tickets answered within target ÷ tickets whose due time fell in the window, per tier. An unanswered ticket past due is a breach; one not yet due is pending and left out; a ticket closed before its due time with no reply is left out; AI-resolved tickets with no human reply are left out (reported under AI) | 95% (`sla_goal`), with at least `min_tickets_for_rate` (20, **[pack default]**) due | [company] GitLab: a goal of 95% achievement on support first response, "so some breaches are expected" |
| Breach to escalate | hours past target on the same clock >= `escalate_after_hours` (1) | 1 hour | [company] GitLab escalates when the first-response target is missed by an hour or more. Each top-tier escalation is a finding; every breach is in `sla_breaches.csv` |
| Top tier not faster | median FRT of the first tier in `support_targets` >= the median of the last tier present | any | [operator] untiered-support-load: "First response time for enterprise no better than for small accounts" |
| Tickets per account by tier | tickets in the window from linked accounts in the tier ÷ active accounts in the tier; ticket share, client share and revenue share side by side; tickets per 10,000 of ARR | -- | wiki (tickets-per-account-by-tier); [operator] example: enterprise about 20% of clients, 70% of revenue, 25% of tickets; lowest tier about half the clients and 55% of tickets |
| Ticket share over revenue share | ticket share >= `ticket_share_ratio` (1.5) x revenue share **and** ticket share >= `ticket_share_min` (20%) | 1.5x and 20% | **[pack default]** sizes, chosen so the operator's example (55% of tickets on under 30% of revenue) is caught and a small tier with few tickets is not |
| Tickets without an account | tickets with a blank or unknown account ÷ tickets in the window | 5% (`unlinked_ticket_max`) | **[pack default]** size; the wiki: "the share with no account is small and reported", "near zero" |
| AI automation rate | AI-resolved conversations ÷ all conversations; involvement rate = AI-involved ÷ all; resolution rate = AI-resolved ÷ AI-involved; automation = involvement x resolution | reported, no threshold | [company] Intercom's definitions (intercom-fin-metrics-2026); the wiki: "report the share of all conversations resolved without a person, not the vendor's resolution rate" |
| Repeat contact | share of AI-resolved (and of human-handled) tickets followed by another ticket from the same account within `repeat_contact_days` (7) of resolution | reported | the wiki's SUP-Q10: "how many of those customers come back within a week?" |
| CSAT | responses at or above `csat_satisfied_min` (4 on a 1-5 scale, the top two points) ÷ responses; response rate = responses ÷ resolved tickets; split AI vs human | reported | wiki working definition (customer-satisfaction-score); [research] CSAT predicts loyalty poorly (Dixon et al., 2010) |

`ticket_features.csv` gives, per account and month end, tickets raised, tickets open at month end and breaches,
in the shape `revops-renewals` reads (`account,date,open_tickets`) for its health signals. The wiki warns that
ticket count can point the wrong way as a churn predictor [practitioner, simulated data]; test it there.

## Limits

- No published benchmark exists for time to provision, won without provisioning, time to value or onboarding
  duration in sales-assisted B2B (the wiki says so on each metric page). Every target here is one company's own
  or a pack default: say so when quoting it.
- Vendor first-response medians (Freshworks) mix consumer and business support and are not used as thresholds.
- Hours are counted on the configured time zone's wall clock; a ticket spanning a daylight-saving change can be
  off by one hour.
- One time zone and one holiday calendar per run. Split the export by region when support works to several.
