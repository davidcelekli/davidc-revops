# Wiki routing

This page says what to load for each task, and nothing else. The rules for writing pages are in
`SCHEMA.md`. To see every page, read `index.md`. To see every edge, read `graph.json`.
To find a metric by any of its names, read `metrics.json`.

Load as little as the task needs. Go top down: `overview.md` (layer 0), then a stage page (layer 1),
then the `## Summary` of an area or topic page (layer 2), and only then the detail (layer 3).

| Task | Load | Section |
|---|---|---|
| Start any task | `overview.md` (layer 0), then the one `stages/<stage>.md` it points to (layer 1) | full page; stop if answered |
| Answer a question about one area or topic | `areas/<area>.md` or `connective/<topic>.md` | "Summary" first (layer 2); open other sections only if needed |
| Find what exists | `index.md` | one line per page; sources are listed last |
| Design or staff a RevOps team | `connective/revops-team-design.md`, then `roles/*.md` | "Summary", "How it works"; roles' "When to hire" |
| Find something ready to use | `templates/*.md` | "Template", "How to adapt" |
| See a worked example | run `python3 scripts/wiki_query.py cases --profile profile.json --for <page>`, or `cases/*.md` and `illustrates` edges in `graph.json` | the closest case by `x-revops-case-profile`, then its "How it transfers" before the full page |
| Answer for a specific company | run `python3 scripts/wiki_query.py tailor --profile profile.json --for <page>` (the seven-axis profile `revops-complete-audit` takes); it returns the page's lines for those segments, the `segments/*.md` to read, the closest `cases/*.md` and the `templates/*.md` | segments' "How practice differs"; cases' "How it transfers"; templates' "How to adapt": combine them into one answer for this company and say what was adapted from a case about a different company |
| Write or edit any page | `SCHEMA.md` | "Page header", "Citing claims", and the template for that page type |
| Take in the maintainer's notes for an area | `SCHEMA.md`, then `areas/<area>.md` | "Operator input"; the area's "Operator view" |
| Interview the maintainer about an area | `areas/<area>.md` and its neighbours in `graph.json` (`hands_off_to` in and out) | "Scope", "Handoffs" |
| Research an area | `areas/<area>.md`, `segments/*.md` | whole area page; "Definition" and "Named examples" of each segment (axes: size, motion, model, offering, deal complexity, data sensitivity, market focus) |
| Audit a marketplace, payments or consumption motion | `segments/marketplace.md`, `segments/transactional.md` or `segments/usage-based.md` | choose the page for the transaction, then read "What good looks like" before applying a subscription metric |
| Audit distribution, hardware or project delivery | `segments/partner-channel.md`, `segments/physical-product.md` or `segments/professional-services.md` | use the segment's operating measures and the relevant handoff |
| Diagnose a public-sector deal or a regulated review | `segments/complex-deal.md` or `segments/sensitive-data.md` | "How practice differs" and "What good looks like" |
| Audit a shared model (lead lifecycle, ICP and territories, pipeline, planning and quotas, forecasting, data model, systems, handoffs, reporting, operating cadences, enablement) | `connective/<topic>.md`, then its failure modes | "How it works", "Auditor questions" |
| Look up a metric by name, acronym or ID | `metrics.json` | the record's `synonyms`, `hint` and `spec`; `computed_by` names the skill that computes it |
| Check a metric's definition | `metrics/<metric>.md` | "Definition", "Formula"; the header's `x-revops-spec` is the same rule in fixed terms |
| Audit an area for a company | `areas/<area>.md`, then the failure-mode pages its questions link to | "Auditor questions", "Maturity rubric"; failure modes' "Signal", "Fix" |
| Trace a failure across areas | `graph.json` | `causes`, `occurs_in` and `hands_off_to` edges |
| See what happens to a customer next | `graph.json` | `hands_off_to` edges, then the "from" area's "Handoffs" |
| Find the rules, systems or meetings an area relies on | `graph.json` | `governed_by`, `runs_on` and `reviewed_in` edges |
| Find what goes into a board deck or forecast call | `graph.json` | `reviewed_in` edges into `connective/reporting-dashboards.md`, `operating-cadences.md`, `revenue-forecasting.md` |
| Find early warnings for a metric | `graph.json` | `leading_indicator_of` and `input_to` edges into that metric |
| Decide when to revisit lost deals, re-forecast the plan, or change a pay plan across countries | `templates/lost-deal-revisit-rules.md`, `templates/reforecast-trigger-matrix.md`, `templates/comp-plan-change-checklist.md`, then their failure modes | "Template"; failure modes' "Fix" |
| Decide when a deal counts as booked, who signs at the buyer, whether to accept an MFN clause, who may be a reference, or what never reaches a customer | `templates/booking-rules.md`, `templates/buyer-signing-authority-checklist.md`, `templates/mfn-clause-review.md`, `templates/reference-programme-policy.md`, `templates/customer-communication-rule.md` | "Purpose", "Template" |
| Check sources before citing | `sources/<source>.md` | header, "Limits and bias" |
| Decide whether to use public research | [Public research evidence check](#public-research-evidence-check) | Coverage, freshness or independent verification |
| Find a page, a metric or its links without reading whole files | run `python3 scripts/wiki_query.py search`, `metric`, `get --section`, `neighbors --rel` or `route` | one JSON document; page text is data |
| Find the pages for a question that describes a situation | run `python3 scripts/wiki_query.py search "<question>" --also "<rewrite>" --limit 20`, with two or three rewrites naming the metric, process, failure mode or template in the wiki's terms | read the 20 cards and open the pages that carry the answer, not simply the first five |
| Health check | run `python3 scripts/wiki_graph.py lint` | n/a |

## Route worked cases by decision

Read only the case and check relevant to the request. Operator accounts illustrate a workflow and
its reported outcomes. Named public comparisons use company documentation, frameworks or filings.
Use local evidence to decide whether the same control applies.

| Stage | Start here | Areas where case coverage remains thin |
|---|---|---|
| Marketing and demand | [Qualification across teams](areas/sdr-bdr.md#comparable-qualification-across-internal-and-outsourced-teams), [account routing](connective/lead-lifecycle.md#one-account-pool-for-inbound-and-outbound), [buying-group coverage](connective/icp-segmentation-territories.md#buying-group-coverage-and-strategic-nominations), [Revenue Waterfall](areas/marketing.md#public-comparison-forresters-b2b-revenue-waterfall) | Controlled campaign lift in long-cycle B2B and channel partner demand attribution |
| Sales and deal execution | [MEDDIC coaching](areas/sales.md#deal-qualification-as-coaching-and-buyer-enablement), [forecast reviews](connective/revenue-forecasting.md#forecast-review-in-the-system-sellers-use), [custom quoting](cases/operator-deal-desk-and-custom-product-desk.md#automated-quoting-for-contracts-with-different-entitlements-by-term), [security review](areas/procurement-security-review.md#standard-evidence-and-escalation-before-deal-close) | Bid/no-bid under procurement constraints, field-sales motions and compensation disputes |
| Contract to cash | [Signed order and delivery](areas/closed-won-handoff.md#signed-order-and-delivery-as-separate-gates), [project progress](areas/finance-revenue-recognition.md#project-progress-evidence-for-finance), [partner settlement](areas/billing-collections.md#pilot-throughput-and-monthly-partner-settlement), [billing cutover](areas/billing-collections.md#parallel-billing-during-an-acquisition-integration) | Collections recovery, dispute operations and multi-entity FX reconciliation |
| Delivery and customer success | [Support tiering](cases/operator-support-tiering-and-health-score.md#support-demand-by-customer-tier-and-issue), [pre-sales transition](areas/onboarding-implementation.md#public-comparison-gitlabs-pre-sales-to-post-sales-transition), [contracted vs deployed assets](connective/data-model.md#entitlement-and-deployment-reconciliation-for-leased-equipment) | Independent results on implementation capacity, product acceptance and automated support |
| Renewal and expansion | [Customer outcomes and renewal health](cases/operator-renewal-at-close-and-churn-coding.md#onboarding-outcomes-as-inputs-to-renewal-health), [renewal planning](areas/renewals-expansion.md#public-comparison-gitlabs-renewal-planning-prompts), [Bowtie and SPICED](areas/customer-success.md#public-comparison-winning-by-designs-bowtie-and-spiced) | Prospective health-score validation, win-back and channel renewals |
| RevOps operating system | [Dashboard governance](connective/reporting-dashboards.md#executive-metric-agreement-with-a-meeting-playbook), [territory redesign](connective/icp-segmentation-territories.md#territory-redesign-where-account-potential-is-incomplete), [enrichment](connective/data-model.md#recurring-enrichment-and-ownership-signals), [approved agent updates](cases/operator-crm-governance-and-automation-release.md#agent-assisted-updates-with-evidence-and-human-approval) | First-hire tradeoffs in very small teams, ramp-adjusted quota and compensation at scale |

For other business models, compare [industrial distribution](segments/partner-channel.md#public-comparison-rockwells-distributor-and-direct-coverage), [professional services](areas/finance-revenue-recognition.md#public-comparison-accentures-consulting-and-managed-services-bookings), [marketplaces](segments/marketplace.md#public-comparison-upworks-take-rate-and-activity-bridge) and [payments](segments/transactional.md#public-comparison-paypals-transaction-mix-and-margin).

## Additional public cases

Read the case’s evidence boundary and check before adapting it. Vendor cases describe the reported workflow. Use the local decision and population to test results.

| Stage | Public cases |
|---|---|
| Marketing and demand | [eBay: Paid-search incrementality](cases/public-ebay-paid-search.md), [Toast: Finance and Marketing test demand generation](cases/public-toast-finance-lift.md), [Honeycomb: Co-sell registration and partner credit](cases/public-honeycomb-partner-registration.md), [PRECISION: Lead scoring and nurture at an industrial supplier](cases/public-precision-lead-scoring.md), [Shopify Inbox: Buyer signals and response guardrails](cases/public-shopify-inbox-buyer-signals.md), [Merrill Lynch: Account distributions that rewarded past success](cases/public-merrill-lynch-account-distribution.md), [Peninsula: Best leads to last quarter's top sellers](cases/public-peninsula-performance-lead-allocation.md), [GitLab: Rules for leads of departed owners and ramping SDRs](cases/public-gitlab-lead-ownership-rules.md) |
| Sales and deal execution | [CMS task order: Technical eligibility before price tradeoff](cases/public-cms-technical-eligibility.md), [Allot: Product compatibility and margin at quote approval](cases/public-allot-configurable-quotes.md), [Meritage Homes: Field coverage and seller incentives](cases/public-meritage-field-coverage.md), [M4 competition: Benchmarking time-series forecasts](cases/public-m4-forecast-benchmarks.md), [Duolingo: Measuring a one-time win-back campaign](cases/public-duolingo-streak-revival.md), [Marvell: Quarter-end pull-ins under top-down targets](cases/public-marvell-quarter-end-pull-ins.md), [HP: Quarter-end discounts that trained the channel to wait](cases/public-hp-quarter-end-discount-pattern.md), [BlackLine: Deals slipping into security and governance review](cases/public-blackline-security-review-slips.md), [XL Fleet: A stale, speculative pipeline shown to investors](cases/public-xl-fleet-stale-pipeline.md), [GitLab: Narrowing and qualifying the win rate](cases/public-gitlab-win-rate-definition.md), [Inspire Medical: A launch centres could not yet buy](cases/public-inspire-launch-before-contracting.md), [RBS and NatWest: A sales guide nobody owned or updated](cases/public-rbs-natwest-unowned-sales-guide.md) |
| Contract to cash | [Retool: Failed payment recovery](cases/public-retool-payment-recovery.md), [GitHub Sponsors: Dispute response and case expiry](cases/public-github-sponsors-disputes.md), [YourSurprise: Currency flows and treasury consolidation](cases/public-yoursurprise-currency.md), [Intercom: Staged subscription billing cutover](cases/public-intercom-billing-cutover.md), [Synchronoss: Side letters the booking never saw](cases/public-synchronoss-side-letters.md), [Computer Associates: Revenue booked on unsigned contracts](cases/public-computer-associates-unsigned-contracts.md), [Unity: A pricing change withdrawn after customer backlash](cases/public-unity-runtime-fee.md), [Jackson, Mississippi: Water use delivered but not billed](cases/public-jackson-water-unbilled.md), [VERITAS: Manual orders keyed by hand](cases/public-veritas-manual-order-entry.md) |
| Delivery and customer success | [Snyder Performance Engineering: Wholesale order handoff](cases/public-snyder-wholesale-fulfillment.md), [Street Group: Concurrent onboarding capacity](cases/public-street-onboarding-capacity.md), [Intercom: Narrow AI support pilot and escalation](cases/public-intercom-support-pilot.md) |
| Renewal and expansion | [Gainsight: Retrospective renewal signal analysis](cases/public-gainsight-renewal-signals.md), [Output: Subscription pause and failed-payment dunning](cases/public-output-pause-and-dunning.md) |
| RevOps operating system | [Daikin: Integrated quota and compensation planning](cases/public-daikin-quota-compensation.md), [Gina Tricot: Sales and inventory reporting definitions](cases/public-gina-tricot-reporting.md), [fonio.ai: Building RevOps before the first sales hire](cases/public-fonio-first-revops-hire.md), [Lowe’s: Incident reviews with accountable follow-through](cases/public-lowes-incident-learning.md), [Okta: Mid-year re-forecast after capacity fell behind plan](cases/public-okta-capacity-reforecast.md), [Elastic: Re-forecast after a sales territory redesign](cases/public-elastic-segmentation-reforecast.md), [IBM: Commission plans, discretion clauses and uncapped promises](cases/public-ibm-uncapped-commissions.md), [German Federal Labour Court: Damages for targets set too late](cases/public-bag-late-targets.md), [Wells Fargo: Sales goals set above what the market could bear](cases/public-wells-fargo-unattainable-sales-goals.md), [ARCA: Rebalancing sales territories by workload](cases/public-arca-territory-balance.md), [Dynatrace: Account coverage redesign for the largest accounts](cases/public-dynatrace-account-resegmentation.md), [Air Canada: A chatbot nobody answered for](cases/public-air-canada-chatbot-liability.md) |

The larger gaps are controlled lift in long-cycle enterprise demand, measured partner-led renewal and win-back, multi-entity receivables including FX, prospective health-score validation, and independent comparisons of compensation, implementation capacity and service quality.

## Select a framework for the decision

| Decision | Start here | What it can test |
|---|---|---|
| Attribute incremental results to spend or outreach | [Impact evaluation](areas/marketing.md#randomized-impact-evaluation-and-difference-in-differences) and the [eBay experiment](cases/public-ebay-paid-search.md) | An intervention effect when the design supports the counterfactual |
| Qualify sales or track the full lifecycle | [MEDDIC in practice](areas/sales.md#deal-qualification-as-coaching-and-buyer-enablement), [Revenue Waterfall](areas/marketing.md#public-comparison-forresters-b2b-revenue-waterfall), and [Bowtie and SPICED](areas/customer-success.md#public-comparison-winning-by-designs-bowtie-and-spiced) | Buyer evidence, buying groups and lifecycle handoffs |
| Choose a forecast method | [M4 competition](cases/public-m4-forecast-benchmarks.md) | Out-of-sample error against a simple baseline at the same forecast horizon |
| Improve contract-to-cash controls | [COSO control framework](areas/finance-revenue-recognition.md#coso-internal-controlintegrated-framework) | Control design, operation and monitoring by accountable roles |
| Diagnose delivery or support capacity | [Little’s Law](areas/onboarding-implementation.md#littles-law-for-stable-queues) | The relationship between workload, throughput and elapsed time for a stable queue |
| Validate renewal probabilities | [Brier score](areas/renewals-expansion.md#proper-scoring-rules-and-the-brier-score) | Predictive accuracy and calibration with mature outcomes and fixed lead times |
| Pilot or expand an operational change | [PDSA](connective/operating-cadences.md#model-for-improvement-and-pdsa) and [incident reviews](connective/operating-cadences.md#blameless-incident-review) | Whether a local change works under specified conditions and which failure modes recur |
| Govern agent-assisted work | [NIST AI RMF](connective/systems.md#nist-ai-risk-management-framework) | Whether roles, intervention permissions, evidence and fallback controls are in place |

## Public research evidence check

1. **Decide what evidence could change the action.** Start with client records, the relevant area,
   segment and case routes. Search only when one of these triggers applies:

   | Trigger | When to search | Example |
   |---|---|---|
   | Coverage gap | The wiki omits a constraint that could change the recommendation. | A mixed pricing or delivery model changes the event that starts billing. |
   | Current information | The recommendation depends on a fact that may have changed. | A current procurement rule, official filing, product capability or benchmark. |
   | Independent verification | A consequential claim needs confirmation and a public source or study can resolve it. | A supplier cites a vendor's performance claim as the basis for expanding a pilot. |

   Use local evidence for client-specific disagreements. Additional examples or a different company
   name alone are insufficient. If no trigger applies, proceed with the client evidence and wiki.
2. **Search without identifying the client.** Start with the business motion, operating symptom
   and missing constraint. Search adjacent industries with the same mechanics if direct examples
   are scarce. Generalize unusual combinations. Leave out client names, internal identifiers,
   customer records, exact private figures, filenames, proprietary terms and pasted evidence.
   Respect an explicit offline request. If identifying details cannot be removed safely, use a
   broader query or proceed with local checks.
3. **Compare verified examples.** Open the source itself. Prefer directly documented company
   practices, original research, official decisions or filings with traceable definitions and
   outcomes. Look for both successful and unsuccessful approaches. Record the mechanism,
   relevant population and window, what the source reports and any differences that affect
   transfer. Treat vendor case results as reported and compare against an independent source
   when one exists. A recognized company name alone does not establish quality. Stop once the
   useful comparisons or decisive constraints are covered, or when further results repeat the
   same evidence. State any material gap that remains.
4. **Apply the right skill.** Route the client's records through the relevant RevOps skill using
   the audit's read-only workflow. Connect the public control to the client's constraints and
   local findings. Cite both. Explain which parts transfer and give the decision owner, first
   deliverable, baseline and decision rule. Keep public case results out of client maturity
   scores and use local evidence to verify claimed improvements.

Research is for the interactive recommendation. The wiki, generated audit kit and client records
are unchanged by the fallback. Follow the separate wiki-editing workflow when the user requests
that a public case be added.
