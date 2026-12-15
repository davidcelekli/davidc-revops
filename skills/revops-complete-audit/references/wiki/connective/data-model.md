---
type: Connective Topic
title: "Data model"
description: "The objects, keys and lifecycle stages that every area reads and writes: account, contact, lead, opportunity, quote, order, contract, subscription, invoice."
status: stable
tags: [connective]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: posthog, resource: /sources/posthog-crm-handbook.md }
  - { id: hsobj, resource: /sources/hubspot-understand-objects.md }
  - { id: hspipes, resource: /sources/hubspot-object-pipelines.md }
  - { id: validity, resource: /sources/validity-crm-data-2024.md }
  - { id: rcoop25, resource: /sources/revops-coop-state-2025.md }
  - { id: a16z, resource: /sources/a16z-16-metrics-2015.md }
  - { id: a16zmore, resource: /sources/a16z-16-more-metrics-2015.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: trailheadval, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: trailheaddq, resource: /sources/trailhead-data-quality-assess.md }
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: gitmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: dream, resource: /sources/dreamdata-win-rate.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: gartner, resource: /sources/gartner-forecast-confidence-2020.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: kchurn, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: skokcomp, resource: /sources/skok-sales-comp.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: ldv, resource: /sources/trailhead-ldv-data-model.md }
  - { id: validity25, resource: /sources/validity-crm-data-2025.md }
  - { id: redman, resource: /sources/redman-mitsmr-data-quality-2017.md }
  - { id: sfdash, resource: /sources/salesforce-sales-management-dashboards.md }
  - { id: sfagent1, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: glrhythm, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: mongodb, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: ddog, resource: /sources/datadog-10q-q3-2026.md }
  - { id: glean, resource: /sources/techcrunch-glean-300m-2026.md }
  - { id: dbtsl, resource: /sources/dbt-semantic-layer-docs.md }
  - { id: hightouch, resource: /sources/hightouch-dear-crm-2022.md }
x-revops-relations:
  - { rel: runs_on, to: /connective/systems.md }
  - { rel: part_of, to: /stages/revops-operating-system.md }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "builds objects, fields, validation rules and duplicate matching" }
  - { rel: owned_by, to: /roles/business-systems-analyst.md, note: "keeps the data dictionary and designs hierarchy and cross-system keys" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "owns field and data-quality standards and the segment rule" }
---

# Data model

## Summary

The shared records every go-to-market area reads and writes, plus account hierarchy, revenue fields,
the data dictionary, field ownership, data quality and duplicates; part of the
[RevOps operating system](../stages/revops-operating-system.md) stage.

What good looks like:

- Each key field has a written meaning, allowed values, an owner and a control level: hard block,
  warning or report-only.[^operator] Use the [GTM data dictionary](../templates/gtm-data-dictionary.md)
  and the [validation rule catalogue](../templates/validation-rule-catalogue.md).
- Large customers sit in a grandparent, parent and child tree; each buying unit with its own
  subscription is a child.[^operator] No parent holds over 10,000 child records.[^ldv]
- Amount, new ARR and ACV are separate fields. On renewals and add-ons only the change counts as new
  value,[^gitlab] and ARR leaves out one-off, services and variable usage fees.[^a16zmore]
- Duplicates are matched on a written key on entry,[^hsobj] and errors are fixed where records are
  created, with a named business owner.[^redman] In one vendor survey 55% of admins had no
  full-time person for CRM data quality.[^validity]

Data is usually worse than people think: in one study only 3% of departments' recent records met an
acceptable error rate.[^redman]

Top failure modes: [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md),
[Account hierarchy missing](../failure-modes/account-hierarchy-missing.md),
[Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md),
[Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md) and
[Renewal not created at close](../failure-modes/renewal-not-created-at-close.md).

Usually owned by the [CRM administrator](../roles/crm-administrator.md) (build), the
[business systems analyst](../roles/business-systems-analyst.md) (dictionary and design) and the
[RevOps leader](../roles/revops-leader.md) (standards).

## Scope

Core objects, account hierarchies, record types, revenue and snapshot fields, the data dictionary and
field ownership, and data quality and duplicates. Elsewhere: system of record, integrations,
validation mechanics and change control on [Systems](systems.md); stages and required fields on
[Pipeline management](pipeline-management.md); lead matching and routing on
[Lead lifecycle](lead-lifecycle.md); metric definitions on
[Reporting and dashboards](reporting-dashboards.md); orders and invoices on
[CPQ and quoting](../areas/cpq-quoting.md) and [Billing and collections](../areas/billing-collections.md).

## Operator view

From the maintainer's interviews, describing one set-up on a major CRM:[^operator]

- **Objects:** accounts and contacts, with no separate lead object; every person went in as a
  contact. This is one variant. Other set-ups keep a lead object until qualification (see
  [Lead lifecycle](lead-lifecycle.md)).[^operator]
- Opportunities carried opportunity products (line items), and custom objects were added where the
  standard ones didn't fit how the business ran.[^operator]
- **Hierarchy:** each team or buying unit with its own subscription was a child account under a
  parent. Where the parent was itself a subsidiary, it rolled up to a grandparent: grandparent,
  then parents, then children.[^operator]
- **Account record types:** prospect, customer, partner, competitor and non-target.[^operator]
- **Opportunity record types:** new business, upsell and renewal.[^operator]
- A data dictionary existed.[^operator]
- **Validation:** rules mainly blocked moving a stage, or closing won, without the required fields.
  They also required a close date, no close date in the past, a new-ARR amount and a lead
  source.[^operator]
- **Three levels of control:**[^operator]
  - hard blocks, for stage entry and exit criteria;
  - warnings, for fields not needed to close but important for analytics;
  - reports, for patterns that only show across many opportunities.
- RevOps ran CRM hygiene dashboards showing missing fields and duplicates, alongside each team's
  own dashboards.[^operator]

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Entitlement and deployment reconciliation for leased equipment

**Situation.** An infrastructure vendor’s CRM, Finance records and engineering inventory disagreed on revenue and leased assets.[^operator]

**Operating change.** RevOps reconciled agreements and amendments against commercial records and used the approved records to correct CRM. Engineering compared contracted entitlements with equipment actually deployed and contacted the customer to investigate physical discrepancies. Finance checked commercial outliers.[^operator]

**Observed result.** The reconciled data later supported CPQ and cleaner downstream records.[^operator]

**Check to apply.** Compare at contract-line and asset grain. Track permitted quantity and deployed quantity separately. Keep the source document, effective date and accountable resolver for each mismatch.

#### Recurring enrichment and ownership signals

**Situation.** A B2B data business needed to keep account and contact records current and detect changes that might affect an account relationship.[^operator]

**Operating change.** RevOps refreshed enrichment on a recurring cycle and excluded low-confidence matches. Contact movement and job postings supplied review signals for account teams.[^operator]

**Check to apply.** Log match confidence, source freshness and rejected records. Sample changed companies and contacts for false matches. Treat a job posting as a lead for investigation until the seller confirms the initiative or buying intent.

## How it works

### Core objects and who writes them

Most CRMs ship the same core objects; HubSpot's include contacts, companies, deals, tickets, leads,
products, quotes, invoices and subscriptions, and custom objects need its Enterprise tier.[^hsobj]
Field-level detail per object is in the [GTM data dictionary](../templates/gtm-data-dictionary.md).

Custom objects hold what the standard set can't, such as delivery projects or usage.[^operator] At
GitLab, opportunities and forecast categories live in the CRM, the declared single source of truth;
usage and health scores live in a customer-success platform; and a Customer 360 view joins them with
billing and open opportunities.[^glrhythm] In our reasoning, the rule that matters most is one
creating area and one owner for each key field; everyone else reads.[^unsourced]

**What good looks like**

- Every core object and key field has a named owner, written in the dictionary.[^operator]
- A won opportunity creates or updates the subscription and the renewal opportunity automatically.[^sfben][^revrenew]
- Custom objects exist only for a process the standard objects can't hold, and each has an owner.[^operator]
- Usage, health and billing each have a named home, and one account view brings them together with open opportunities.[^glrhythm]
- **By company type:** product-led companies have sign-ups create contacts automatically.[^posthog]

**Common issues, root causes and fixes**

- **No lead object, so unqualified people mix with customers' contacts:** every person is a contact from day one. Fix: a lifecycle field on the contact. See [Lead lifecycle](lead-lifecycle.md).[^operator]
- **Line items not used:** the amount is typed by hand, so billing can't be checked against the deal. Fix: require products after an early stage.[^sfval] See [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md).
- **Usage and billing forced into the CRM:** the CRM handles them poorly, a vendor argues. Fix: keep detail in the warehouse and sync summaries onto the account.[^hightouch]
- **Data passed between systems by hand:** values drift between quote, CRM and billing; a research firm names this as a cause of revenue leakage.[^mgi]

**Metrics teams usually watch**

- [Quote data integrity](../metrics/quote-data-integrity.md): whether quote, deal and billing values agree.
- [Won without provisioning](../metrics/won-without-provisioning.md): whether closed deals create what comes next.
- Orphan rate: opportunities or contacts with no account.

### Account hierarchies and roll-ups

A large customer is rarely one account. The pattern from the operator's interview:[^operator]

- **Grandparent:** the ultimate parent company.
- **Parent:** a company or subsidiary under it.
- **Child:** a team, department or buying unit with its own subscription, under a parent.

Each child can have its own contract, renewal date, owner and opportunities.[^operator] Field set-up
is in the [GTM data dictionary](../templates/gtm-data-dictionary.md).

**A platform limit (Salesforce).** Data skew starts when more than 10,000 child records sit under one
parent. Parking unassigned contacts under one "Unassigned" account causes lock failures and slow
recalculation of sharing.[^ldv]

**Segment from the hierarchy.** No source says whether segment comes from the parent or the child.
A reasonable default is the ultimate parent's size, with exceptions written down; the choice changes
routing, quota credit and who owns expansion.[^unsourced] Territories are on
[ICP, segmentation and territories](icp-segmentation-territories.md); lead-to-account matching on
[Lead lifecycle](lead-lifecycle.md).

**Counting customers.** Twilio counted an active customer account as one with at least $5 of revenue
in the period's last month.[^twilio] Datadog and Snowflake report customers by spend band ($100k+
ARR; $1M+ product revenue),[^ddog][^snowflake] which needs spend rolled up correctly.

**What good looks like**

- Every customer account sits in a hierarchy, with the ultimate parent filled in.[^operator]
- Each buying unit with its own subscription is a child account with its own renewal and health.[^operator]
- No parent holds more than 10,000 child records, and there is no catch-all "Unassigned" account.[^ldv]
- The definition of a customer (parent or buying unit) is written down, as public filers do.[^twilio]
- **By company type:** enterprise and multi-team buyers need the tree most.[^operator]

**Common issues, root causes and fixes**

- **No hierarchy:** teams are unlinked accounts. See [Account hierarchy missing](../failure-modes/account-hierarchy-missing.md).[^operator]
- **A catch-all account:** unmatched contacts parked under one "Unassigned" account break at scale. Fix: leave them unlinked until matched.[^ldv]
- **Customer count inflated:** every child counted as a customer. Fix: state in the definition whether a customer is a parent or a buying unit.[^twilio]
- **Leads at a child go to new business:** the lead matched no owner. See [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md).

**Metrics teams usually watch**

- Share of customer accounts with an ultimate parent filled in.
- [Net revenue retention](../metrics/net-revenue-retention.md) at parent level as well as account level.
- [Logo churn rate](../metrics/logo-churn-rate.md), whose definition excludes moves to a parent account.

### Record types for accounts and opportunities

**Account record types** in the operator's set-up: prospect, customer, partner, competitor and
non-target.[^operator]

**Opportunity record types** in the operator's set-up: new business, upsell and renewal.[^operator]
PostHog, usage-priced and product-led, adds credit top-ups and conversion to annual plans; top-ups
and renewals get their own stage lists.[^posthog] GitLab derives four types (new account, new
subscription, add-on, renewal) from whether account, subscription and amount are new.[^gitlab] Why
types matter for pipeline and commission is on [Pipeline management](pipeline-management.md).

**When to add a record type.** Only when the process has different stages or required fields;
otherwise keep one pipeline and separate by a field.[^hspipes] One practitioner tracks expansion at
product level, because an add-on can also be a downgrade.[^revrenew]

Record types must mirror the contract types sold. Snowflake sells capacity contracts or on-demand
use;[^snowflake] Confluent sells pay-as-you-go or committed subscriptions;[^cflt] MongoDB bills
self-serve customers monthly on usage, while sales-sold customers sign annual contracts.[^mongodb]

**What good looks like**

- Every opportunity has a record type, and each type has its own stages only if its process differs.[^hspipes][^posthog]
- A renewal record is created automatically at close and linked to the original deal.[^revrenew][^sfben]
- Each contract type sold (commit, pay-as-you-go, monthly, annual) maps to one type or field value.[^snowflake][^cflt][^mongodb]
- **By company type:** a seat-subscription business can run on new, upsell and renewal, with ARR from line items.[^operator] Usage-based businesses add top-up or annual-conversion types with their own stages.[^posthog]

**Common issues, root causes and fixes**

- **Top-ups booked as new business:** usage purchases inflate new ARR. Fix: a separate type with its own stages.[^posthog] See [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md).
- **Renewals not created:** renewal records are made by hand, late. See [Renewal not created at close](../failure-modes/renewal-not-created-at-close.md).[^sfben]
- **Customer type set by hand:** churned customers stay "customer". In our reasoning, deriving account type from active subscriptions is the fix.[^unsourced]

**Metrics teams usually watch**

- Accounts typed customer with no active subscription, and the reverse.
- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md): whether renewal records exist early enough.

### Revenue fields and snapshots

Opportunities usually carry several money fields that answer different questions:

- **Amount:** the total value of the deal, which may include one-off fees and several years.
- **New ARR:** the change in annual recurring revenue the deal brings. For a renewal or add-on, only
  the increase or decrease counts as new value.[^gitlab] ARR means annual recurring revenue, not a
  run rate, and leaves out one-off, services and variable usage fees.[^a16zmore][^a16z] In the
  operator's set-up a new-ARR amount was required by a validation rule.[^operator]
- **ACV (annual contract value):** the first-year or annualised value. Commission is usually paid on
  ACV or MRR rather than total contract value, so the CRM needs an annualised field separate from
  the total.[^skokcomp] Use ARR rather than bookings-based measures such as TCV for retention.[^kchurn]
- **Committed and expected consumption:** usage-priced deals keep these apart.[^revengine]

Bookings are not revenue; see [Bookings, billings and revenue](../metrics/bookings-billings-revenue.md).[^a16z]

**Usage-based ARR needs a written rule.** MongoDB's ARR annualises the last 90 days of usage for
direct cloud customers and the last 30 days for self-serve customers.[^mongodb] Confluent and
Snowflake use other windows for retention,[^cflt][^snowflake] and TechCrunch calls Glean's
seat-plus-usage "ARR" closer to a run rate.[^glean] There is no standard, so the company's own rule
belongs in the field definition.

**Snapshots** freeze a value because the live field keeps changing. GitLab snapshots a deal's value
when it becomes sales qualified;[^gitlab] weekly pipeline snapshots let forecast weights be set from
history.[^ktri]

**What good looks like**

- New ARR on renewals and add-ons is the change only, calculated from the prior amount.[^gitlab]
- New ARR is required before a deal can close won.[^operator]
- An annualised value (ACV) is kept apart from total contract value.[^skokcomp]
- Values at qualification and weekly pipeline snapshots are stored.[^gitlab][^ktri]
- **By company type:** usage-based companies write their annualising window into the ARR definition.[^mongodb] Services-heavy companies keep services fees out of ARR.[^a16zmore]

**Common issues, root causes and fixes**

- **Amount used as ARR:** multi-year and one-off fees inflate new ARR. Fix: separate fields.[^a16zmore][^kchurn]
- **Renewals counted in full:** the whole renewal is counted as new value. Fix: store the prior amount and count only the change.[^gitlab]
- **No history:** reps overwrite amount and close date. Fix: weekly snapshots.[^ktri] See [Close-date push rate](../metrics/close-date-push-rate.md).
- **Each team defines ACV differently.** See [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).
- **Usage run-rate reported as ARR:** a spike month is annualised. Fix: a written window.[^mongodb][^glean]

**Metrics teams usually watch**

- [Booking accuracy](../metrics/booking-accuracy.md): whether booked values match the contract.
- [Net revenue retention](../metrics/net-revenue-retention.md), which needs ARR kept by account over time.
- Won deals where new ARR, amount and line-item totals disagree.

### The data dictionary and field ownership

A **data dictionary** lists every field that matters: meaning, allowed values, who fills it in, when
it is required, what uses it and who owns it. The operator's company had one.[^operator] Start the
dictionary by listing the fields each business use needs.[^trailheaddq] Use the
[GTM data dictionary](../templates/gtm-data-dictionary.md) template rather than designing one.

A metric dictionary is different: GitLab requires each KPI to name its source, formula and owning
team.[^gitlabkpi] A semantic layer such as dbt's defines each metric once for all tools (vendor
documentation).[^dbtsl] Metric definitions are on [Reporting and dashboards](reporting-dashboards.md).

**Three levels of control** for a field, from the operator's set-up:[^operator]

- **Hard block:** a validation rule stops the save. Used for stage entry and exit criteria.
- **Warning:** the field is flagged but not required. Used for fields that matter for analytics.
- **Report:** a view across many records finds patterns no single rule can catch.

The rules themselves go in the [validation rule catalogue](../templates/validation-rule-catalogue.md);
rule mechanics and change control are on [Systems](systems.md). GitLab requires a change ticket
before production automation changes.[^gitmops]

**What good looks like**

- A data dictionary exists, and each key field has a definition, allowed values and an owner.[^operator]
- Every field is marked as a hard block, a warning or report-only.[^operator]
- Field and automation changes go through change control.[^gitmops]
- Each reported metric names its source and owner.[^gitlabkpi]
- **By company type:** warehouse-centric companies keep metric definitions in a semantic layer.[^dbtsl] In our reasoning, an early-stage company needs only a short list of key fields, and sensitive-data businesses should also mark which fields hold personal data.[^unsourced]

**Common issues, root causes and fixes**

- **No dictionary, or a stale one:** fields are added on request; Gartner names missing standards as a cause of poor data.[^gartner] See [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md).
- **Too many hard blocks:** reps type filler to get past them. Fix: block only what the stage needs and warn on the rest.[^operator]
- **Rules that block edits to old records.** Fix: fire only on new or changed values, one scenario per rule.[^trailheadval]
- **Automations nobody remembers** behave unexpectedly, a survey finds.[^rcoop25] See [Untested automation changes](../failure-modes/untested-automation-changes.md).

**Metrics teams usually watch**

- [Stage field completeness](../metrics/stage-field-completeness.md): whether required fields are filled.
- [Metric definition coverage](../metrics/metric-definition-coverage.md): the share of reported numbers with a written definition.
- Share of custom fields with a dictionary entry and an owner.

### Data quality and duplicates

**How bad it is.** The one independent study and several vendor surveys agree data is poor:

- 75 executives each reviewed their department's last 100 records: only 3% of collections were
  within an acceptable error rate, and nearly half of new records had critical errors.[^redman]
- Gartner (2020): only 47% thought their organisation's data was high quality; causes named were
  weak CRM adoption, no data-quality standards and no inspection.[^gartner]
- A data vendor's 2024 survey: 24% of admins said less than half their data was accurate and
  complete.[^validity] Its 2025 survey found 76% of users and admins saying so, a different
  population, so not a trend.[^validity25]
- In a 2025 RevOps community survey co-run with a data vendor, 99% reported data issues.[^rcoop25]

**What to measure.** Five dimensions: age, completeness, accuracy, consistency and
duplication.[^trailheaddq] A cheap baseline is the "Friday afternoon measurement": review the last 100
records created and count those with errors.[^redman] Salesforce's sample "Clean Your Room" dashboard
checks reps keep deals current, without which other dashboards are unreliable.[^sfdash]

**Fix at the source.** Remove root causes where data is created, and make the business, not IT,
responsible.[^redman] For duplicates that means matching on entry, for example on email for contacts
and domain for companies, as HubSpot does.[^hsobj] Formula and benchmarks are on
[Duplicate record rate](../metrics/duplicate-record-rate.md).

**Duplicates and AI agents.** Salesforce's own agents invented answers from conflicting sources;
removing duplicate and outdated content was part of the fix, and clean-up cut its SDR agent's "I
don't know" rate from 30% to under 10% (company-reported).[^sfagent1]

**What good looks like**

- Each object has a written matching key, and new records are checked against it on entry.[^hsobj][^redman]
- A hygiene dashboard shows missing fields and duplicates.[^operator][^sfdash]
- Quality is baselined on recent records, by dimension.[^trailheaddq][^redman]
- Someone in the business is named as responsible for CRM data quality.[^redman][^validity]
- Duplicate opportunities leave through their own stage, not as losses.[^gitlab]
- **By company type:** product-led companies need sign-ups matched to companies automatically.[^posthog] Companies putting AI agents on CRM data clear duplicates first.[^sfagent1]

**Common issues, root causes and fixes**

- **Duplicates from forms, imports and enrichment:** no matching on entry. Fix: match where records are created rather than cleaning downstream.[^redman] See [Duplicate record rate](../metrics/duplicate-record-rate.md).
- **No owner for data quality:** it is everyone's job, so nobody's.[^validity] Fix: a named owner in the business and a regular hygiene review.[^redman][^operator]
- **Duplicate deals counted as losses:** win rates fall. Fix: a duplicate stage excluded from counts.[^gitlab][^dream]

**Metrics teams usually watch**

- [Duplicate record rate](../metrics/duplicate-record-rate.md): surplus copies as a share of records, by object.
- [Stage field completeness](../metrics/stage-field-completeness.md): required fields filled.
- Error rate in the last 100 records created (the Friday afternoon measurement).[^redman]
- Agent "I don't know" rate on CRM questions, where agents read the data.[^sfagent1]

## What good looks like by segment

Only segments where the model really differs.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | few objects and fields | in our reasoning, a short list of key fields[^unsourced] | dozens of unused custom fields |
| [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md) | several buying units per group[^operator] | grandparent, parent, child; spend bands at parent level[^operator][^snowflake] | a catch-all account over 10,000 children[^ldv] |
| [Product-led](../segments/plg.md) | users and workspaces, not form leads | sign-ups create contacts and match to accounts automatically[^posthog] | users never grouped under companies |
| [Usage-based](../segments/usage-based.md) | top-ups, commits and on-demand use[^posthog][^snowflake] | own types for top-ups; committed vs expected fields; a written annualising window[^posthog][^revengine][^mongodb] | a spike month annualised as ARR[^mongodb] |
| [Hybrid pricing](../segments/hybrid-pricing.md) | fixed and usage charges on one deal[^glean] | run-rate labelled as run-rate[^glean] | one amount field for both |
| [Services-heavy](../segments/services-heavy.md) | delivery projects after the deal | a custom delivery object linked to the deal[^operator]; services out of ARR[^a16zmore] | services fees in ARR[^a16zmore] |
| [Partner and channel](../segments/partner-channel.md) | partner accounts and registered deals | a partner account type; partner on the opportunity[^operator] | partners counted as customers |
| [API product](../segments/api-product.md) | developers sign up; usage by key | an active-customer rule written down[^twilio] | no usage on the account |
| [Software platform](../segments/software-platform.md) | modules and add-ons | product-level line items[^revrenew] | add-ons with no product detail |

## Metrics

- [Duplicate record rate](../metrics/duplicate-record-rate.md): surplus copies, by object.
- [Stage field completeness](../metrics/stage-field-completeness.md): required fields filled.
- [Metric definition coverage](../metrics/metric-definition-coverage.md): numbers with written definitions.
- [Quote data integrity](../metrics/quote-data-integrity.md) and [Booking accuracy](../metrics/booking-accuracy.md): values agree across objects and with the contract.
- [Net revenue retention](../metrics/net-revenue-retention.md): needs ARR by account and parent over time.

## Failure modes

- [Account hierarchy missing](../failure-modes/account-hierarchy-missing.md): segment, roll-ups and expansion are wrong.
- [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md): nobody knows what a field means.
- [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md): one number, several calculations.
- [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md): records disagree.
- [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md): shown but not blocked.
- [Renewal not created at close](../failure-modes/renewal-not-created-at-close.md): renewal record missing.
- [Untested automation changes](../failure-modes/untested-automation-changes.md): data changed without review.

## Auditor questions

- **DMO-Q01** Which objects do you use for people, companies and deals? Is there a lead object, and
  who creates and edits each object?
  - Listen for: [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md)
- **DMO-Q02** How do you link subsidiaries and teams inside one customer? Show me your largest
  customer's account tree.
  - Ask if: [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md), [Partner and channel](../segments/partner-channel.md)
  - Listen for: [Account hierarchy missing](../failure-modes/account-hierarchy-missing.md)
- **DMO-Q03** Where does an account's segment come from: its own size, or its parent's? What
  happens when a small team at a large company signs up?
  - Listen for: [Account hierarchy missing](../failure-modes/account-hierarchy-missing.md), [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md)
- **DMO-Q04** What account and opportunity record types do you have, and what makes an account a
  customer?
  - Listen for: [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md), [Renewal not created at close](../failure-modes/renewal-not-created-at-close.md)
- **DMO-Q05** How are credit top-ups, usage commitments and annual-plan conversions recorded?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md)
  - Listen for: [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md)
- **DMO-Q06** What is the difference between amount, new ARR and ACV here? Who wrote that down, and
  does finance agree?
  - Listen for: [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md)
- **DMO-Q07** Do you keep the history of amount, close date and stage, and a snapshot of the
  pipeline each week?
  - Listen for: [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md)
- **DMO-Q08** Show me the data dictionary. When was it last updated, and who adds new fields?
  - Listen for: [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md)
- **DMO-Q09** Which fields are hard blocks, which are warnings, and which are only checked in
  reports?
  - Listen for: [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md), [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md)
- **DMO-Q10** How many duplicate accounts and contacts do you have, how do you find them, and who
  merges them?
  - Listen for: [Account hierarchy missing](../failure-modes/account-hierarchy-missing.md)
- **DMO-Q11** Who changes fields and automations in the CRM, and how is a change tested and
  recorded?
  - Listen for: [Untested automation changes](../failure-modes/untested-automation-changes.md), [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md)

## Evidence gaps

- **Hierarchies:** no source covers building them, roll-ups, or parent-versus-child segment; the
  section rests on the operator, one platform limit and public customer-count rules.
- **Revenue fields:** no standard ACV definition; no comparison of usage-annualising windows.
- **Dictionary and ownership:** only vendor documentation describes field-level practice; object
  ownership is the operator's set-up and reasoning.
- **Data quality:** one independent study (2017) plus self-reported vendor surveys; no benchmark for
  duplicate rates. AI-readiness evidence is a vendor survey and Salesforce on its own use.
- **Segments:** marketplace, data-product, physical-product and professional-services data models
  have no evidence and were dropped from the table.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^posthog]: PostHog Handbook, "How sales uses the CRM", undated, read 2026-12-11.
[^hsobj]: HubSpot Knowledge Base, "Understand objects", undated, read 2026-12-11.
[^hspipes]: HubSpot Knowledge Base, "Set up and manage object pipelines", updated 2026-10-22.
[^validity]: Validity, "The state of CRM data management in 2024", 2024-05. Vendor survey.
[^rcoop25]: RevOps Co-op with Openprise, "The 2025 state of RevOps survey", 2025.
[^a16z]: a16z, "16 startup metrics", 2015-08-21.
[^a16zmore]: a16z, "16 more startup metrics", 2015-09-23.
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^trailheadval]: Salesforce Trailhead, "Validation rule best practices", undated.
[^trailheaddq]: Salesforce Trailhead, "Assess the quality of data", undated. Vendor documentation.
[^gitlabkpi]: GitLab Handbook, "Company KPIs", modified 2026-09-24.
[^gitmops]: GitLab Handbook, "Marketing operations" (automation change management), modified 2026-11-04.
[^dream]: Dreamdata, "How to calculate and improve your B2B win rate", 2026-10-30.
[^revrenew]: Ignacio, "How to manage renewals in Salesforce?", RevOps Impact, 2023-04-03.
[^sfben]: Cook, "Launch renewal opportunities with Salesforce Flow", Salesforce Ben, 2023-02-13.
[^gartner]: Gartner, press release on forecasting confidence and data quality, 2020-02-12.
[^ktri]: Kellogg, "Using triangulation forecasts...", Kellblog, 2021-04-29.
[^kchurn]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^skokcomp]: Skok, "SaaS sales compensation: how to design the right plan", For Entrepreneurs, undated.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^twilio]: Twilio, Form S-1, 2016-10-07.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^ldv]: Salesforce Trailhead, "Design your data model" (large data volumes), undated.
[^validity25]: Validity, "State of CRM data management in 2025", 2025-07-10. Vendor survey.
[^redman]: Redman, "Seizing opportunity in data quality", MIT Sloan Management Review, 2017-11-27. Cost figures are a synthesis of others' estimates.
[^sfdash]: Salesforce, "7 sales management dashboards", 2023-03-04. Vendor.
[^sfagent1]: Salesforce, "From pilot to playbook" (first year using Agentforce), 2025-09-18. Company-reported.
[^glrhythm]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas only).
[^mongodb]: MongoDB, Form 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^snowflake]: Snowflake, Form 10-K for fiscal 2026, 2026-03-20.
[^cflt]: Confluent, Form 10-K for 2025, 2026-02-11.
[^ddog]: Datadog, Form 10-Q for the quarter ended 2026-09-30, 2026-11-04.
[^glean]: TechCrunch, Glean reaches $300M ARR, 2026-05-28.
[^dbtsl]: dbt Labs, "dbt Semantic Layer" documentation, 2026-09-29. Vendor documentation.
[^hightouch]: Hightouch, "Dear CRM", 2022-09-19. Vendor.
