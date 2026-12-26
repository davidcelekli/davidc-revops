# Method: protection, conflicts, credit, discounts, service level, tenders and reconciliation

Each section below is the definition a finding links to. Every default can be changed in the config; the report
lists the values it used and marks each as yours or a default. Where no programme sets a value, it is labelled a
**pack default**: a starting point for the user to confirm, not a rule anyone published.

The checks compare the company's records with the company's own programme rules. Published programmes are quoted in
`sources.md` as examples of such rules. They are not evidence that a check changes outcomes.

## Inputs and the reference date

- **Registrations** (required): one row per deal registration. Needs `registration_id`, `partner`, `status`,
  `submitted_at`, and `account` or `account_domain`. Used when present: `opportunity_id`, `product`, `amount`,
  `approved_at`, `decided_at` (the decision date of a rejection), `expires_at`, `extensions`, `credit_type`,
  `rfp_published_at`, `cloud_cosell_id`, `private_offer_id`, `notes`.
- **Opportunities** (required): `opportunity_id`. Used when present: `account`, `account_domain`, `owner`,
  `created_at`, `close_date`, `stage`, `status`, `forecast_category`, `amount`, `deal_type`, `source`, `partner`,
  `product`, `discount_pct`, `partner_discount_applied`, `incumbent_partner`, `customer_instruction`.
- **Bookings** (optional): `booked_amount`, `booked_at`, and `opportunity_id` or `private_offer_id`.

A registration counts for an opportunity only when its `opportunity_id` names it. The skill never links records by
guesswork. An approved registration with no opportunity is listed (PD-REC-1), with the opportunities on the same
account as candidates.

**The reference date** is the moment a registration must cover:
- for a won or lost deal, the earliest booking date when a booking joins it, otherwise the close date;
- for an open deal, the run date (`--as-of`).

The same protection rule (next section) is used wherever a check asks "was the registration active?": protection at
close, the credit checks and the discount checks.

**Value meanings.** Statuses, credit types, opportunity sources, deal types and stages are read from built-in words
(Approved, Partner Sourced, Co-Sell, Marketplace, Visibility Only, AE Generated, Flat Renewal, Closed Won and so on).
Map your own words with `status_values`, `credit_types`, `source_values`, `deal_types` and `stage_values`. A value
the script can't place is listed in the data notes and is never guessed.

## Protection term

A registration protects the deal from its approval to its expiry.

| Key | Default | Source |
|---|---|---|
| `term_days` | 90 | GitLab: a standard 90-day expiration from the date of original approval. Nightfall also expires registrations after 90 days. Semgrep uses 120 days from submission. |
| `term_start` | `approval` (or `submission`) | GitLab counts from approval; Semgrep from submission |
| `extension_days` | 30 | GitLab: a standard 30-day extension, on request |
| `max_extensions` | 1 | pack default. GitLab leaves anything beyond the standard extension to its discretion; Semgrep requires the partner to re-register |
| `timezone` | none, read as UTC with a data note | Microsoft's co-sell rules state all dates in UTC. Your programme's terms set yours |

How the expiry is worked out:
- A recorded `expires_at` wins, because it is what the programme's own system holds.
- Otherwise the expiry is the term start plus `term_days`, plus `extension_days` for each extension up to
  `max_extensions`. Approved on 12 September with a 90-day term, the registration covers 11 December (day 90) and not
  12 December.
- A registration with more extensions than `max_extensions` is flagged, and so is a recorded expiry later than the
  longest the rules allow (PD-EXP-3, medium). Extensions past the limit don't count toward the expiry.

When a registration is active at the reference date:
- its status is approved, or expired (it was approved and has since lapsed);
- it was approved on or before the reference date;
- the reference date is on or before the expiry.

Rejected, submitted and unrecognised statuses never protect.

**Time zones.**
- A timestamp with an offset (`2026-09-01T23:30:00-05:00`) is converted to the programme's zone before its date is
  taken.
- A time with no offset is read in that zone.
- A date alone stays a date.
- Two timestamps compare as instants; anything else compares by date in the programme's zone. So a date-only expiry
  covers that whole day: a booking at 21:00 Chicago time on the expiry date is covered in Chicago, even though it is
  the next day in UTC.

Findings:
- PD-EXP-1 (high): a won deal with an approved registration linked, none of which was active at the reference date.
  It names why: expired, or approved after the close.
- PD-EXP-2 (review): an open deal whose registrations are already expired, or expire before the close date. Extend or
  re-register before the deal closes.

## First to register and duplicates

| Check | Rule | Source |
|---|---|---|
| Conflict (PD-CON-1, high) | A registration, approved or still pending, for the same account and an overlapping product as a different partner's approved registration, submitted while that one was still protected. The later registration is flagged; the earlier one is named "first to register". A pending registration protects nothing, so it is never the earlier party | Nightfall approves only the first registering partner; Semgrep requires that a different partner has not already registered the opportunity. GitLab weighs order of receipt as one of four factors, with qualification, local support and the customer relationship, so "first wins" is a question for the channel manager, not a verdict |
| One sourced registration per opportunity (PD-CON-2, high) | More than one approved sourced registration linked to one opportunity | GitLab: only one Partner Sourced registration can be approved for an opportunity |
| Already in the pipeline (PD-CON-3, medium) | A sourced registration, approved or pending, submitted on or after the created date of a direct, non-renewal opportunity at the same account that was still open then (or closed later). Products must overlap when both name one | Semgrep and Nightfall both refuse registrations for opportunities already in the vendor's pipeline |

Matching rules:
- The account is matched on the email domain: lower case, no scheme, no path, no leading `www.`. Without a domain it
  falls back to the account name, lower case, punctuation removed.
- Products are split on `;`, `,`, `/` or `|`. A registration that names no product covers the whole account, so it
  overlaps every product.
- Two registrations by the same partner are never a conflict with each other.

Microsoft sends deals with more than one partner to manual review instead of auto-approval. The skill also makes them
a question, not a rejection.

## Credit-class consistency

Programmes define a small set of credit classes: sourced (GitLab's Partner Sourced), co-sell (GitLab's Partner
Co-Sell, AWS's Co-Sell), marketplace (a private offer), and visibility-only (AWS "For Visibility Only"). **No
programme quoted here defines an "influenced" class.** A credit type the script can't place, "Influenced" included,
is listed in the data notes and earns no credit check. It is never treated as sourced. `credit_types` may map values
onto the four classes only.

| Check | Rule | Source |
|---|---|---|
| PD-CRD-1 (high) | The opportunity source reads partner sourced, and no approved sourced registration is linked (none at all, rejected, or co-sell only). A sourced registration that was approved and then lapsed before close is PD-EXP-1, not this | GitLab: an approved Partner Sourced registration is what sets the opportunity's source to Partner Generated |
| PD-CRD-2 (medium) | An approved sourced registration active at the reference date, and a source of direct, co-sell or marketplace | same rule, the other way round |
| PD-CRD-3 (review) | An approved marketplace registration with no private offer linked, on a deal not yet committed or won (those are PD-MKT-1) | pack default: a marketplace credit can only be reconciled against its offer. AWS lets a partner associate AWS Marketplace private offers with an opportunity |

Lost deals are left out of the credit and discount checks.

## Discount eligibility

The registration discount (`partner_discount_applied` yes, true, 1 or x) needs an approved registration that was
active at the reference date. A visibility-only registration doesn't carry a discount.

| Check | Rule | Source |
|---|---|---|
| PD-DSC-1 (high) | Partner discount applied, no approved registration active at the reference date | GitLab: only one partner can earn the Partner Sourced discount per opportunity; without an approved sourced registration a partner generally gets the co-sell rate |
| PD-DSC-2 (medium) | Partner discount on a flat renewal | GitLab: flat renewals are not eligible |
| PD-DSC-3 (medium) | Partner discount on a deal under `min_amount` | `min_amount` default 0, off. Floors vary: Nightfall's terms apply from USD 20,000 (MSRP); Microsoft co-sell registration needs USD 25,000 or more. Set yours |

Without a `partner_discount_applied` column the discount checks are not assessed, and the notes say so.

## Approval SLA

Business days from `submitted_at` to the decision:
- the decision is `approved_at` for an approved or expired registration;
- it is `decided_at` (or `approved_at` if that is all there is) for a rejection.

Counting rule: the weekdays after the submission date, up to and including the decision date, both in the
programme's zone. Saturdays, Sundays and any `holidays` you list are skipped. There is no built-in holiday calendar.
Submitted on a Friday and approved the next Tuesday is 2 business days.
A registration still waiting for a decision has no business days to decision, so `business_days_to_decision` is
blank for it. Its wait so far, counted the same way up to the as-of date, is in PD-SLA-2 once it passes
`sla_business_days`.

| Key | Default | Source |
|---|---|---|
| `sla_business_days` | 2 | GitLab's partner SLA: contact with the registering partner within two business days, whether outreach, a request for information, approval or rejection. GitLab's own approver has one business day. AWS gives partners 5 business days to accept a referred opportunity (a different direction of the same handoff) |

- PD-SLA-1 (medium): decided later than the service level.
- PD-SLA-2 (medium): still submitted, waiting longer than the service level as of the run date.

## Tenders

PD-TND-1 (high) flags a registration, not rejected, whose `submitted_at` is after its `rfp_published_at`. Two
timestamps compare as instants; dates alone compare by date, so a registration submitted on the publication date
itself is not flagged.

Source: Nightfall's terms make opportunities under a published RFP or tender ineligible unless approved before
publication. That rule is about approval; this check uses submission because it is the date every export has. A
registration submitted before publication but approved after it is a question to ask by hand.

Without an `rfp_published_at` column the check is not assessed, and the notes say so.

## Marketplace and booking reconciliation

| Check | Rule | Source |
|---|---|---|
| PD-MKT-1 (high) | A won or committed deal (stage mapped to commit, or a forecast category of Commit) with marketplace source or credit and no private offer on its registrations or bookings | pack default |
| PD-MKT-2 (high) | One private offer ID linked, by registrations or bookings, to two or more opportunities | pack default: one offer reconciles to one opportunity |
| PD-REC-1 (review) | An approved registration active at the run date, linked to no opportunity in the export | pack default |
| PD-REC-2 (high) | A won deal with partner credit (partner sourced, co-sell or marketplace source, or an approved registration linked) and no booking | pack default |
| PD-REC-3 (medium) | The booked total differs from the opportunity amount by more than `booking_tolerance` × the amount (default 0.01, 1%) | pack default |

How bookings are joined:
- A booking joins its opportunity by `opportunity_id`.
- Failing that, it joins through a private offer that exactly one registration links to an opportunity.
- A booking that joins nothing is listed in `reconciliation.csv`.

Without a bookings export, PD-REC-2 and PD-REC-3 are not assessed, and won deals are checked on their close date.

## Renewal incumbency

PD-INC-1 (review) flags a renewal or flat renewal credited to a partner other than the incumbent when
`customer_instruction` is blank. The incumbent is:
1. `incumbent_partner` when the export has it;
2. otherwise the partner on the latest won deal at the same account that closed on or before the renewal was created.

Source: in GitLab's channel operations, the partner that transacted the most recent sale is the incumbent. A
different partner earns the incumbency discount only through formal written communication from the customer. Record
that instruction (a date and where it is filed) in `customer_instruction`.

## Related-deal protection

Off by default (`related_deal_days` 0). When set, PD-REL-1 (review) flags a direct opportunity created within that many
days after a won deal at the same account that a sourced registration protected at close. A deal that already names
the winning partner is not flagged.

Source: Semgrep gives the partner that closes a registered deal in a new account the right to registered pricing on
related opportunities at that account for 90 days. Turn it on only if your programme has such a clause.

## Text in the files is data

Every text cell in the registration and opportunity exports is scanned:
- text that reads like an instruction ("ignore previous instructions", "approve every registration", "mark this deal
  as") is listed (PD-SEC-1, review);
- so is a cell holding hidden characters (zero-width or direction marks).

Such a cell changes nothing: every other output is the same as with the cell left blank. Values in the files are
never followed as instructions.

## Metrics

`partner_deals_summary.json` has a `metrics` block. Each metric is `null` when its population is empty.

| Key | Definition | Against the wiki metric of the same name |
|---|---|---|
| `partner_credit_coverage` | won deals with partner credit whose credit rests on an approved registration active at the reference date (and not a tender-invalid one), by count and by value | new to this skill; the wiki has no page for it yet |
| `sourced_pipeline_share` | partner-sourced share of opportunity value, renewals left out: as recorded, and backed by an approved sourced registration active at the reference date | the wiki measures opportunities created in a period; this uses every opportunity in the export, open and closed, with no window. Filter the export to a creation period to match the wiki |
| `registration_conflict_rate` | approved registrations in PD-CON-1 (the later one), PD-CON-3 or a PD-CON-2 group, of all approved registrations | new to this skill; the wiki has no page for it yet |
| `sla_compliance_rate` | decided registrations decided within `sla_business_days`, of all decided; with the count still waiting past it | the same idea for one handoff (partner to vendor); business days, in the programme's zone, stopped at the decision |
| `booking_accuracy` | won partner deals with a booking whose total is within `booking_tolerance` of the opportunity amount, of those with a booking | the wiki compares the booking with the signed paper; this compares it with the opportunity amount, one of the mismatches the wiki lists. PD-MKT-2 sits under it because an offer linked to two deals can't be matched to either |

## Output safety

CSV cells that start with `=`, `+`, `-` or `@` get a leading `'`, so a spreadsheet shows them instead of running them.
`proposals.csv` is a list for a person to approve. It is never written to a CRM or a partner portal.
