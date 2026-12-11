# Prevention rules

Proposed rules so the issues in this audit don't come back. Nothing here has been applied. Each rule is a default to adjust before you build it.

Require a field only at the stage where the rep can know the answer. Required too early, it fills with junk (Rework [practitioner]).

## Validation and duplicate rules

- OPP-001: an open deal can't be saved with a close date in the past, checked only on a new deal or a changed close date, so old records stay editable (Salesforce [company]).
- Amount must be above zero from Qualification.
- Next step and next-step date are required from Needs Analysis.
- Duplicate rule on accounts: same company domain (lowercase, no www. or path; free-mail and platform domains such as social profiles ignored) in the same country, or the exact same name after removing legal suffixes when a record has no domain. Alert first, then block once the backlog is merged. Report on bypassed alerts.
- Alert when a new deal has the same account, an amount within 1% and a close date within 30 days of an open deal.
- Duplicate rule on contacts: exact email match, case-insensitive. Never match on name alone.
- Restrict picklists to their value lists, so free text and case variants can't be saved.
- A deal can't enter a late stage with fewer than 2 contact roles.
- Deals and contacts must have an account; deactivating a user requires reassigning their records.
- Warn when a customer account has no ultimate parent set (ACC-001); a child account may keep its own owner, contract and renewal date.

## Fields required at each stage

| Stage | Order | Fields required from here |
|---|---|---|
| Discovery | 1 | close_date |
| Qualification | 2 | amount |
| Needs Analysis | 3 | next_step |
| Technical Evaluation | 4 | - |
| Business Case | 5 | economic_buyer |
| Proposal Sent | 6 | - |
| Security Review | 7 | - |
| Negotiation | 8 | - |
| Legal Review | 9 | - |
| Awaiting Signature | 10 | - |

Fields required at a stage stay required at every later stage.

## Scheduled sweeps

| When | Sweep |
|---|---|
| Weekly | Push past-due close dates out 30 days and add one to a push counter; send deals with 3+ pushes to the manager (RevOps Co-op [practitioner]). |
| Weekly | Auto-close early-stage deals (Discovery, Qualification, Needs Analysis, Technical Evaluation) with no activity for 90 days [pack default], unless a manager ticks an override box; for later stages, warn the owner and manager first instead of closing (RevOps Co-op [practitioner]). |
| Weekly | List open deals with no activity for 30+ days for each manager. |
| Weekly | List records owned by inactive users and reassign them. |
| Monthly | Duplicate report: new account and contact duplicates, and bypassed duplicate alerts. |
| Monthly | Alert when a field that used to be filled stops being filled (a likely broken integration; Salesforce [company]). |
| Quarterly | Field and picklist review: fill rates, placeholder share, fields to retire, owners. |

## Field owners

One owner per field, accountable for its definition, values, quality, changes and retirement, even if others fill it in (Rework [practitioner]).

| Field | Owner | Source system |
|---|---|---|
| opportunity.opportunity_id | RevOps | CRM |
| opportunity.opportunity_name | RevOps | CRM |
| opportunity.account_id | RevOps | CRM |
| opportunity.owner | Sales Ops | CRM |
| opportunity.stage | Sales Ops | CRM |
| opportunity.amount | Finance | CRM |
| opportunity.close_date | Sales Ops | CRM |
| opportunity.created_date | RevOps | CRM system |
| opportunity.next_step | Sales Ops | CRM |
| opportunity.lead_source | Marketing Ops | CRM |
| opportunity.type | RevOps | CRM |
| opportunity.forecast_category | Sales Ops | CRM |
| opportunity.economic_buyer | **unassigned** | CRM |
| account.account_id | RevOps | CRM |
| account.account_name | RevOps | CRM |
| account.owner | Sales Ops | CRM |
| account.industry | RevOps | Enrichment provider |
| account.legacy_segment | **unassigned** | **unknown** |
| contact.contact_id | RevOps | CRM |
| contact.email | Marketing Ops | CRM |
| contact.last_name | RevOps | CRM |
| contact.account_id | RevOps | CRM |
| contact.owner | RevOps | CRM |
