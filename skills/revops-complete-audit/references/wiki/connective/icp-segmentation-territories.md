---
type: Connective Topic
title: "ICP, segmentation and territories"
description: "Who the company sells to, how it splits that market into segments, and how it divides accounts among teams and people: the model every routing, capacity and quota decision rests on."
status: stable
tags: [connective, marketing, sales, sdr, territories]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
stale_after: "2027-12-11"
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: zoltners, resource: /sources/zoltners-hbr-2006-structure-life-cycle.md }
  - { id: zsinha, resource: /sources/zoltners-sinha-territory-design-2005.md }
  - { id: zs, resource: /sources/sellingpower-zs-territory-balance.md }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: gartner, resource: /sources/gartner-midsize-enterprise.md }
  - { id: bvp, resource: /sources/bvp-scaling-to-100m.md }
  - { id: abel, resource: /sources/lenny-abel-enterprise-2025.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: anthropicorg, resource: /sources/stripe-sessions-2025-all-systems-grow.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
  - { id: visionary, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: sharecrm, resource: /sources/sharecrm-pool-reclaim.md }
  - { id: sfetm, resource: /sources/salesforce-territory-management-tips.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: gainsight, resource: /sources/gainsight-csm-ratio-2022.md }
  - { id: snowflake, resource: /sources/snowflake-s1-2020.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: a16z, resource: /sources/a16z-usage-based-comp-2024.md }
  - { id: poyar, resource: /sources/pocus-poyar-pls-2023.md }
  - { id: kcap, resource: /sources/kellblog-capacity-model-2020.md }
  - { id: rre, resource: /sources/kellblog-ramped-rep-equivalents-2018.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: aleph, resource: /sources/aleph-benchmarkit-cac-2026.md }
  - { id: clay, resource: /sources/contrary-clay-2025.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: figma, resource: /sources/figma-s1-2025.md }
  - { id: datadog25, resource: /sources/datadog-10k-2025.md }
  - { id: snowflake26, resource: /sources/snowflake-10k-fy2026.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: anthropic, resource: /sources/anthropic-series-g-2026.md }
  - { id: toast, resource: /sources/toast-10k-fy25.md }
  - { id: procore, resource: /sources/procore-10k-fy25.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: wbd, resource: /sources/wbd-sales-team-pods.md }
  - { id: gitsops, resource: /sources/gitlab-sales-operations-job-family.md }
  - { id: gitvp, resource: /sources/gitlab-vp-field-operations-job.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
x-revops-relations:
  - { rel: part_of, to: /stages/marketing-demand.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "carves territories and maintains account data in annual planning (GitLab handbook)" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "owns territories, quotas and headcount planning with Finance and HR (GitLab VP Field Operations)" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# ICP, segmentation and territories

## Summary

Who the company sells to (the ideal customer profile, or ICP), how it splits that market into
segments, and how it divides accounts among teams and people.

What good looks like:

- **The ICP is data, not a slide.** Marketing and sales agree a short list of simple firmographic
  criteria,[^poyar] and each one is a CRM field. In one vendor survey, companies with formal ICP
  scoring converted MQLs to sales-qualified leads at 21.4%, against 9.8% without: a correlation,
  not proof of cause.[^visionary]
  Vanta's CRO hired the wrong seller profiles for 6–8 months because no data separated kinds of
  demand.[^vanta]
- **Segments come from the company's own deals.** Use the measure that best predicts deal size and
  cycle, which may be a domain measure such as clients managed rather than headcount.[^operator]
  Published size lines are arbitrary, by their author's own account.[^gartner]
- **Territories are balanced on potential and workload, not last year's sales.** A consultancy found
  56% of the territories it studied 15% or more out of balance.[^zs] Models work best with
  front-line managers' local knowledge added.[^zsinha]
- **Every ownership rule expires.** Reps hold a capped number of accounts; idle ones return to a pool
  after a warning,[^sharecrm] after a period longer than the sales cycle (the maintainer used 60
  days).[^operator]
- **Headcount is planned two ways,** top-down from the target and bottom-up from rep capacity; the
  gap is the hiring plan.[^operator]

Top failure modes: [ICP not usable in data](../failure-modes/icp-not-in-data.md),
[Segments that don't predict the deal](../failure-modes/segments-dont-predict-deals.md),
[Unbalanced territories](../failure-modes/unbalanced-territories.md),
[Accounts held but not worked](../failure-modes/idle-owned-accounts.md).

Owners: [sales operations](../roles/sales-operations.md) carves territories and keeps account data;
the [RevOps leader](../roles/revops-leader.md) owns territories, quotas and headcount planning with
Finance and HR, as at GitLab.[^gitsops][^gitvp] Stage:
[Marketing and demand](../stages/marketing-demand.md). Routing and lead SLAs live on
[Lead lifecycle](lead-lifecycle.md); quotas and capacity on
[Go-to-market planning, quotas and compensation](gtm-planning-quotas.md).

## Scope

Three linked decisions:

- **The ideal customer profile (ICP):** which companies the business wants as customers, and how it
  recognises them in data.
- **Segmentation:** how the target market is split into groups that are sold to differently, for
  example SMB, mid-market and enterprise, or by industry.
- **The territory and coverage model:** how accounts are divided among teams and people, and the
  rules for owning, claiming and giving them back.

It also covers capacity by segment. Lead scoring, routing and response SLAs use this model but live
on [Lead lifecycle](lead-lifecycle.md). The pack's `revops-territories` skill redraws territories.

## Operator view

Three of the maintainer's past companies, generalised:[^operator]

**A vertical software company selling to a fragmented market of small professional firms.**

- **While it was small:**
  - The ICP was medium-to-large, digital-first firms, or firms ready to adopt technology. Very small
    owner-run firms were served too.
  - Segments were set by size, measured two ways: the firm's headcount, and how many clients it
    managed.
  - Size predicted deal size well, because the product was priced on usage and seats. A customer's
    own revenue grew with the clients it managed, and the more clients it managed, the more it used
    the product.
  - There were no territories. Accounts were assigned round robin.
- **As it matured:**
  - Firms above a headcount and revenue line became enterprise accounts.
  - The move from round robin to territories happened once, at the end of a quarter, so reps'
    accounts changed only one time.
  - The rest were split into geographic territories, usually one region per rep. Where a region
    was dense with accounts, it was split by postal code among several reps.

**A B2B technology company selling only to larger companies.**

- SMB wasn't a target: only mid-market and enterprise.
- Territories were by industry, with one team per industry. There was no split by size.
- A customer spanning several industries was handled in one of two ways:
  - **Separate divisions:** each division became a child account under the parent, and went to its
    own industry team.
  - **A small company:** it was given one core industry, and went to that team.

**A small software company.**

- **Segments:** enterprise (above a headcount line in the high hundreds), and everyone else.
- **Everyone else:**
  - One industry territory, for a single regulated industry.
  - The rest was a shared pool of accounts.
- **The shared pool:**
  - A rep could claim up to a set number of accounts. The cap came from rep capacity. RevOps
    looked at reps' calendars and meetings to see how much time went on selling. From that, it
    worked out an average rep's capacity, and from the sales cycle, the most opportunities a rep
    could handle in a quarter.
  - An account went back to the pool for another rep when it had no open opportunity, no engagement
    and 60 days of silence, a period well beyond the sales cycle.
- **BDRs** could prospect only accounts that no account executive owned, so the two never worked
  the same account.
- **Self-serve accounts** got no dedicated rep or CSM, only general product support. Reps worked
  deals of about $20,000 or more.

**Headcount planning, at all three.** RevOps built the plan two ways and compared them:

- **Top-down, from the revenue goal backwards:** win rates, sales cycles and pipeline coverage gave
  the number of open deals needed at the start of each quarter to reach the target.
- **Bottom-up, from the reps upwards:** BDR and AE capacity, ramp time and selling hours.
- **The gap** between the two became the headcount and hiring plan.

The method, with ramp, attrition and ratios by role, is on
[Go-to-market planning, quotas and compensation](gtm-planning-quotas.md).

The pattern across the three: segment by the one or two attributes that best predict deal size and
buying process. Add territories only once there are enough reps and accounts to make ownership
matter. Give every ownership rule an expiry, so accounts don't sit idle with an owner.

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Territory redesign where account potential is incomplete

**Situation.** A channel-led subscription business found that round robin left sellers with uneven workloads and inconsistent account coverage. Potential customers were concentrated in a few markets, and smaller accounts lacked reliable revenue and downstream customer counts.[^operator]

**Operating change.** The team used available size and value information to reserve a separate enterprise motion. It assigned sparse markets to a geographic owner and divided concentrated markets by postal code. For smaller accounts it used size and estimated potential, then compared each rep’s account counts by segment. It chose a quieter quarter-end for the cutover.[^operator]

**Observed result.** The team monitored pipeline created, pipeline coverage, win rate and geographic coverage before and after the change. A quantified impact was not recovered.[^operator]

**Check to apply.** Check ownership gaps and duplicate assignments at cutover. Compare reps and matched seasonal periods. Keep workload, potential, rep capacity and account-count balance visible separately.

#### Buying-group coverage and strategic nominations

**Situation.** At an enterprise software vendor, fit and engagement at contact level were distinct from account potential. A grid of target functions and seniority levels made missing buyer coverage visible. In a separate developer-led business, the team needed to reserve effort for strategic accounts while keeping everyday prospecting focused.[^operator]

**Operating change.** The enterprise team combined contact fit and engagement, coverage of relevant buying roles and account fit. The developer-led team used separate fit and strategic designations, let evidence support nominations, reviewed the list periodically, assigned accounts against rep capacity and recycled inactive accounts.[^operator]

**Check to apply.** Compare buying-role coverage only for target roles and record missing evidence. Test strategic nominations against source evidence, review timing, accountable owner and meaningful engagement. Where a team proposes deal-size routing, backtest the early estimate against later qualified value before making it a hard rule.

## How it works

### The ICP

The ICP lists the attributes that predict a customer who buys at a worthwhile size and stays. Start
with simple firmographic criteria that marketing and sales agree on.[^poyar] Teams also enrich for fit and timing
signals: Intercom looked for site text that predicts support needs, and Density tracks prospects'
office lease expiries.[^clay] The domain or readiness attributes that matter most may not be sold by
any data vendor, as in the vertical software example.[^operator]

An ICP is only useful once it exists as fields in the CRM. Vanta's CRO found, 6–8 months after
hiring sellers for inbound demand, that she had hired the wrong profiles, because no data separated
simple founder demand from mid-market and complex demand.[^vanta] Fit scoring itself is on
[Lead lifecycle](lead-lifecycle.md).

Product-led and usage-priced companies also report their largest customers by spend. Datadog
tracked customers paying $100,000 or more a year: about 72% of its run-rate revenue in mid-2019, up
from 48% in 2016.[^datadog] Snowflake tracks customers above $1 million of trailing product
revenue.[^snowflake]
Using that spend line as part of the ICP is this page's inference; the filings don't say so.

#### Examples

| Company or cohort | Type | What they do or the number | Source |
|---|---|---|---|
| Ebsta and Pavilion dataset (2025, vendor) | Mixed B2B | Top performers are 24% more likely to disqualify non-ICP deals early | [^ebsta] |
| Formal ICP scoring (2026, vendor survey) | Demand gen | MQL to SQL 21.4% with formal ICP scoring, 9.8% without (correlation) | [^visionary] |
| Anthropic (vendor case study, undated) | AI lab | Claude classifies each inbound account into dozens of custom industry categories and writes scoring fields to Salesforce | [^clayanth] |
| Figma (2025 S-1) | Product-led to enterprise | 78% of the Forbes Global 2000 used Figma, but only 24% spent over $100K | [^figma] |

**What good looks like**

- Marketing and sales give the same short list of firmographic criteria when asked
  separately.[^poyar]
- Each criterion is a CRM field that routing and scoring read, so hiring and coverage can be planned
  per type of demand.[^vanta]
- The ICP is checked against which customers stayed, not only which bought; small contracts churn
  most.[^bvp]
- Reps disqualify non-ICP deals early, as top performers do in one vendor dataset.[^ebsta]
- Usage-priced and product-led companies track spend cohorts such as customers above $100K or $1M a
  year.[^datadog25][^snowflake26] Anthropic's $1M-a-year customers went from about a dozen to over
  500 in two years.[^anthropic]
- **By company type:** an early-stage company can run one beachhead ICP: firmographics plus
  readiness to change.[^operator] Product-led companies define fit at account level, grouping
  connected users into product-qualified accounts.[^poyar]

**Common issues, root causes and fixes**

- **ICP lives in a slide:** the attributes were never turned into fields, so scoring, routing and
  hiring can't use them ([ICP not usable in data](../failure-modes/icp-not-in-data.md)). Fix: agree
  the criteria, then make each one a field.[^poyar][^vanta]
- **Chasing users, not accounts:** product-led teams work single product-qualified users and chase
  the easiest prospects. Fix: group connected users into product-qualified accounts (PQAs).[^poyar]
- **ICP built from who bought, not who stayed:** Fix: check it against retention as well as deal
  size.[^bvp]

**Metrics teams usually watch**

- [Opportunity win rate](../metrics/opportunity-win-rate.md) split by fit and non-fit accounts.
- [PQA to opportunity rate](../metrics/pqa-to-opportunity-rate.md), for product-led motions.[^poyar]

### Segmentation

Segment by the attribute that best predicts deal size, sales cycle and cost to serve. There is no
standard line between SMB, mid-market and enterprise:

- Gartner defines a midsize enterprise as $50 million to $1 billion in revenue and/or 100 to 2,500
  employees, and calls the lines arbitrary.[^gartner]
- One practitioner splits by employees: SMB 1–100, mid-market 101–1,000, enterprise 1,001+.[^verna]
- Bessemer ties segments to contract value and churn, with payback targets of under 12 months for
  SMB, 18 for mid-market and 24 for enterprise.[^bvp]
- Gainsight sets success coverage by contract value: high touch over $100,000, low under $10,000.[^gainsight]
- Not everyone wants a middle: one enterprise-sales adviser argues for choosing SMB or enterprise
  rather than building for mid-market.[^abel]

Headcount is the easy default, but it often predicts deal size worse than a domain measure. In the
vertical software example, that measure was how many clients a firm manages.[^operator] Public
vertical companies do the same: Toast organises acquisition by customer size, type and
geography, and Procore prices on construction volume.[^toast][^procore] Segments can also follow
buyer type rather than size: Anthropic's revenue org had consumer, startup and SMB teams, and split
enterprise into digital natives, traditional enterprises and public sector.[^anthropicorg]

Published cuts by contract value (payback, retention, motion, cycle length) are on
[Deal profile by segment](../metrics/deal-profile-by-segment.md). The headline: CAC payback runs
about 11 months under $5K ACV and 22 months at $50–100K in one vendor dataset.[^aleph]

**What good looks like**

- Each segment line is written down and set from the company's own deal data, which shows deal size
  and cycle really differ between segments.[^operator][^gartner]
- Each segment has its own payback target and a matching coverage tier.[^bvp][^gainsight]
- Segment lines are checked against payback and retention, which both worsen at small contract
  values in published data.[^aleph][^highalpha]
- **By company type:** SMB and high-volume companies segment on contract value and churn.[^bvp]
  Product-led companies split self-serve, inside sales and enterprise tiers.[^datadog] Vertical
  companies may use a domain measure.[^operator][^toast]

**Common issues, root causes and fixes**

- **Segments that don't predict the deal:** lines drawn on headcount by default
  ([Segments that don't predict the deal](../failure-modes/segments-dont-predict-deals.md)). Fix:
  test candidate measures against won deals, then check deal size and cycle really differ.[^operator]
- **One coverage model for every segment:** cost to serve doesn't match contract value. Fix: set
  coverage tiers by contract value.[^gainsight]
- **Accounts stuck in an old segment:** the field was set once and never recalculated as customers
  grew. Fix: recalculate on a schedule and move accounts at a period boundary.[^unsourced]

**Metrics teams usually watch**

- [Deal profile by segment](../metrics/deal-profile-by-segment.md): whether deal size, cycle and
  win rate really differ by segment.
- Payback by segment.[^bvp]
- Accounts per CSM by coverage tier.[^gainsight]

### Territory and coverage models

| Model | How it works | Fits when |
|---|---|---|
| Open, round robin | No ownership; leads and accounts rotate among reps | early stage, few reps, accounts plentiful[^operator] |
| Geographic | Region, state or postal code per rep; dense areas split further | field sales, regional buying or regulation[^operator]; local buyers, as at Toast[^toast] |
| Industry or vertical | A team per industry | buying, language and use cases differ by industry[^operator] |
| Named accounts | A fixed list per rep, assigned by name, number or headquarters attributes | major accounts planned one by one[^sfetm][^cichelli] |
| Shared pool | Reps claim up to a cap; idle accounts go back to the pool | many accounts, short cycles, uneven demand[^operator][^sharecrm] |
| Pods | BDR, AE and post-sale roles grouped by motion; grow by adding pods | team selling[^wbd] |
| Mixed | e.g. named enterprise accounts, plus geography or a pool for the rest | most companies past early stage[^operator] |

**Design rules:**

- **Balance on potential and workload, not last year's sales.** ZS Associates claims good alignment
  adds 2–7% to revenue with the same team (a consultancy's figure, 2010, no sample).[^zs] Use models,
  then add managers' local knowledge: across about 1,500 alignment projects, that improved solutions
  and raised implementation rates.[^zsinha] Plan major accounts one by one; use an
  algorithm where a territory holds hundreds of accounts.[^cichelli]
- **Give every ownership rule an expiry.** Pool tools reclaim accounts after a set period with no
  follow-up, cap how many accounts one rep holds, and warn the owner first.[^sharecrm] Base the
  period on the sales cycle; the maintainer used 60 days of silence.[^operator]
- **Reassign accounts when an owner leaves.** Routing tools can run this on a schedule.[^leandata]
- **Keep territory and owner in step.** In Salesforce, assigning an account to a territory doesn't
  change its owner.[^sfetm]
- **Keep BDR and AE ownership apart.** For example, BDRs prospect only accounts no AE owns.[^operator]
- **Redraw at a period boundary, and only once.** The maintainer waited for quarter end so reps were
  moved one time.[^operator] At one company scaling past $100M ARR, territories were done within 3
  days of the fiscal year turning.[^workato]
- **Set the claim cap from capacity:** selling time and the opportunities a rep can run in a
  quarter, not a round number.[^operator]
- **Have a rule for accounts that span territories:** child accounts for separate divisions, one
  core industry for small companies.[^operator] This interacts with lead-to-account matching on
  [Lead lifecycle](lead-lifecycle.md).

#### Examples

| Company or cohort | Type | What they do or the number | Source |
|---|---|---|---|
| Bridge Group, 351 companies (2025) | SDR alignment | 82% of SDRs aligned to AE territories; most common pod 1 SDR to 2 AEs | [^bridgesdr] |
| Rippling (undated talk) | Multi-product | At about 15 products, added product AEs who co-sell with new-logo reps and account managers | [^rippling] |

**What good looks like**

- No territory's potential or workload is 15% or more off the average.[^zs]
- Every ownership rule has a cap, a reclaim period longer than the sales cycle, and a warning before
  reclaim; nothing is owned by people who have left.[^sharecrm][^operator][^leandata]
- BDRs work only accounts no AE owns, and SDRs are aligned to AE territories or pods.[^operator][^bridgesdr]
- **By company type:** a few reps are healthy on round robin; many accounts and short cycles suit a
  capped pool.[^operator][^sharecrm] Team-selling enterprise sellers may use a placeholder owner and
  give reps access through territories.[^sfetm]

**Common issues, root causes and fixes**

- **Unbalanced territories:** drawn on last year's sales or an account count
  ([Unbalanced territories](../failure-modes/unbalanced-territories.md)). Fix: balance on potential
  and workload, weighing each account's potential against its cost to serve.[^zs]
- **Accounts held but not worked:** ownership has no expiry and no cap
  ([Accounts held but not worked](../failure-modes/idle-owned-accounts.md)). Fix: cap, reclaim and
  warn.[^sharecrm]
- **Territory and owner drift apart.** Fix: decide which drives routing and access, and reconcile
  them regularly.[^sfetm]
- **BDRs and AEs on the same account**
  ([Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md)). Fix: BDRs
  prospect only unowned accounts.[^operator]

**Metrics teams usually watch**

- [Territory potential balance](../metrics/territory-potential-balance.md).[^zs]
- [Idle owned account rate](../metrics/idle-owned-account-rate.md).[^sharecrm]
- Records owned by inactive users.[^leandata]
- [Lead distribution balance](../metrics/lead-distribution-balance.md), where leads rotate round robin.

### How the structure changes as the company grows

Zoltners, Sinha and Lorimer argue that a sales structure should change with the company's life
cycle (read through a secondary summary):[^zoltners]

- **At launch:** choose direct or partner selling, and size the team to the opportunity.
- **In growth:** add specialists by product or market.
- **At maturity:** move effort to the accounts that respond best, with account managers on the
  largest.

The maintainer's three examples follow the same path: round robin, then size lines, then geography
or industry territories.[^operator]

Examples: Figma hired its first sales rep in 2018, alongside its Organization plan.[^figma] Clay moved from
cold-email agencies into enterprise sales in early 2024.[^clay]

**What good looks like**

- The team can name its life-cycle stage, and the structure was reviewed when it entered
  it.[^zoltners]
- Each specialist team exists because its products or markets need it, chosen knowingly against the
  cost of lost product depth or several reps per customer.[^zoltners]
- The move from product-led to sales-assisted follows a signal, such as large organisations
  adopting bottom-up.[^figma]
- **By company type:** at launch the main choice is direct or partner selling.[^zoltners] Some
  companies stay fully sales-led across every segment; Vanta attributes this to trust being central
  to the purchase.[^vanta]

**Common issues, root causes and fixes**

- **Structure frozen at launch, or specialists added without counting the cost.** Fix: review the
  structure at each stage and mix generalists, specialists and account managers.[^zoltners]
- **Territories added too early.** Fix: stay on round robin until ownership matters.[^operator]

**Metrics teams usually watch**

- [Quota attainment](../metrics/quota-attainment.md): whether the structure lets most reps reach
  their number.
- [Deal profile by segment](../metrics/deal-profile-by-segment.md): whether each team's deals differ
  enough to justify a separate team.

### Staffing and capacity

Plan headcount from the target down and from rep capacity up, as in the operator view; the gap is
the hiring plan.[^operator] Count capacity in ramped rep equivalents: in one worked example, ramping cost 30% of headcount
capacity.[^rre] Set quota from what ramped reps actually sell plus a stated uplift, model turnover
as an annual rate, and re-run the model each quarter on the reps in seat.[^kcap] Pay reps in
usage-priced businesses for the stages where sales changes the outcome.[^a16z]

The method, ratios and benchmarks (SDR-to-AE ratio, AE quota and ramp, accounts per CSM, GTM
productivity) live on [Go-to-market planning, quotas and compensation](gtm-planning-quotas.md),
[Capacity coverage](../metrics/capacity-coverage.md) and [Rep ramp time](../metrics/rep-ramp-time.md).
Use survey ratios only as a cross-check, never as the target; the headline is about 1 SDR to 2.4 AEs
(2025, 351 companies).[^bridgesdr]

**What good looks like**

- Capacity is counted in ramped rep equivalents, with turnover as an annual rate, and survey ratios
  appear only as a cross-check.[^rre][^kcap][^bridgesdr]
- **By company type:** below about $25,000 average deal size, AE and customer success roles tend to
  merge.[^bridgeae] Success staffing follows contract value, from about 22 accounts per CSM at high
  touch to 144 at low touch.[^gainsight] Consumption businesses tie pay to consumption as well as new
  commitments, as Snowflake does.[^snowflake26]

**Common issues, root causes and fixes**

- **Plan built from quota, not productivity**
  ([Quotas set top-down without a capacity check](../failure-modes/quota-without-capacity.md)). Fix:
  build from what ramped reps sell, then add an uplift.[^kcap]
- **Ramp and turnover left out**
  ([Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md)). Fix:
  count ramped rep equivalents.[^rre]
- **Wrong seller profiles for the demand:** hiring before data separates kinds of demand. Fix: tag
  demand by segment first.[^vanta]
- **Pay that ignores how usage grows**
  ([Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md)).
  Fix: pay for the stages where sales changes the outcome.[^a16z]

**Metrics teams usually watch**

- [Capacity coverage](../metrics/capacity-coverage.md).
- [Rep ramp time](../metrics/rep-ramp-time.md).
- [Seller attrition rate](../metrics/seller-attrition-rate.md).

## What good looks like by segment

Only the segments where practice clearly differs. Other segments follow the general rules above.

| Segment | ICP and segmentation | Territory model | Staffing |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | one beachhead: firmographics plus readiness to change[^operator] | round robin[^operator]; founder-led selling for 44% under $1M ARR[^gu] | generalists first[^zoltners] |
| [SMB](../segments/smb.md) | contract value and churn, not headcount[^bvp] | capped pool or round robin[^operator][^sharecrm] | low-touch CSMs; AE and CSM roles often merged[^gainsight][^bridgeae] |
| [Enterprise](../segments/enterprise.md) | spend cohorts, e.g. customers above $5M ACV[^servicenow] | named accounts, planned one by one[^cichelli] | high-touch CSMs, about 22 accounts each[^gainsight] |
| [Product-led](../segments/plg.md) and [usage-based](../segments/usage-based.md) | fit at account level (PQAs)[^poyar]; spend cohorts[^datadog25][^snowflake26] | self-serve, inside and enterprise tiers[^datadog]; a PQA score threshold sends an account to sales[^verna] | pay weighted to the stages sales influences[^a16z] |
| [Physical product](../segments/physical-product.md) | customer size, type and geography[^toast] | geography, in-market teams[^toast] | no source |
| [Complex deals](../segments/complex-deal.md), [sensitive data](../segments/sensitive-data.md) | regulated industries split out[^operator] | an industry territory[^operator] | pods of BDR, AE, SE and CSM[^operator] |

## Metrics

- [Territory potential balance](../metrics/territory-potential-balance.md): whether territories
  offer each rep similar opportunity and workload.
- [Idle owned account rate](../metrics/idle-owned-account-rate.md): accounts held by a rep but not
  worked.
- [Deal profile by segment](../metrics/deal-profile-by-segment.md): whether segments really differ
  in deal size, cycle and win rate.

## Failure modes

- [ICP not usable in data](../failure-modes/icp-not-in-data.md)
- [Unbalanced territories](../failure-modes/unbalanced-territories.md)
- [Accounts held but not worked](../failure-modes/idle-owned-accounts.md)
- [Segments that don't predict the deal](../failure-modes/segments-dont-predict-deals.md)

## Auditor questions

- **ICP-Q01** Describe your best customers. Which fields in the CRM would let us find more of them?
  - Listen for: [ICP not usable in data](../failure-modes/icp-not-in-data.md)
- **ICP-Q02** How do you split the market into segments, and what does each segment's typical deal
  look like?
  - Listen for: [Segments that don't predict the deal](../failure-modes/segments-dont-predict-deals.md)
- **ICP-Q03** How are accounts divided among reps: round robin, geography, industry, named lists or a
  pool?
  - Skip if: the company has one or two reps.
  - Listen for: [Unbalanced territories](../failure-modes/unbalanced-territories.md)
- **ICP-Q04** When territories were last drawn, what were they balanced on: past sales, potential
  or workload?
  - Skip if: ICP-Q03 found no territories.
  - Listen for: [Unbalanced territories](../failure-modes/unbalanced-territories.md)
- **ICP-Q05** How many accounts can one rep own, and when does an account go back to the pool or to
  another rep?
  - Listen for: [Accounts held but not worked](../failure-modes/idle-owned-accounts.md)
- **ICP-Q06** How do BDR and AE ownership interact? Can both work the same account?
  - Ask if: [Inside sales](../segments/inside-sales.md), [Field sales](../segments/field-sales.md)
  - Listen for: [Accounts held but not worked](../failure-modes/idle-owned-accounts.md)
- **ICP-Q07** How did you decide how many SDRs, AEs and CSMs each segment gets? (The planning side is PLN-Q05.)
  - Listen for: [Unbalanced territories](../failure-modes/unbalanced-territories.md), [Ramp and attrition left out of the plan](../failure-modes/unplanned-ramp-and-attrition.md)
- **ICP-Q08** At what spend or usage does a self-serve account get a named rep?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md), [Usage-based](../segments/usage-based.md)
  - Listen for: [Segments that don't predict the deal](../failure-modes/segments-dont-predict-deals.md)

- **ICP-Q09** When a customer spans two territories or industries, which team gets it?
  - Skip if: ICP-Q03 found no territories.
  - Listen for: [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md)
- **ICP-Q10** When did territories last change, and was it in the middle of a quarter?
  - Skip if: ICP-Q03 found no territories.
  - Listen for: [Unbalanced territories](../failure-modes/unbalanced-territories.md)
- **ICP-Q11** Walk me through the last headcount plan. Did it start from the target, from rep
  capacity, or both? (Ask PLN-Q01 instead when auditing planning in full.)
  - Listen for: [Unbalanced territories](../failure-modes/unbalanced-territories.md), [Quotas set top-down without a capacity check](../failure-modes/quota-without-capacity.md)

## Evidence gaps

- **Account ownership:** caps and reclaim periods rest on vendor documentation and operator
  experience; no benchmark for good values.
- **Territory balance:** the only figures are a consultancy's, from 2010, with no sample.[^zs] The
  research on alignment (2005) reports a method and scale, not a measured lift.[^zsinha] The 2006
  HBR article was read only through a secondary summary.
- **Segment lines:** no source ties SMB, mid-market and enterprise lines to deal outcomes. Payback
  and retention by contract value are published by a vendor and a survey only.[^aleph][^highalpha]
- **Recalculating segments:** no source on how often segment fields are refreshed.
- **AI-driven account scoring:** vendor case studies and research profiles only, with no measured
  lift.[^clayanth][^clay] The ICP-scoring conversion gap is from one vendor survey.[^visionary]
- **Missing segments:** services-heavy, partner-led, marketplace and data-product companies have no
  sourced ICP or territory practice; their rows were removed rather than guessed.
- **Excluded:** an AI-written page of accounts-per-AE bands that named no study.

[^operator]: Operator interview, 2026-12-10, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^zoltners]: Zoltners, Sinha and Lorimer, "Match Your Sales Force Structure to Your Business Life Cycle", Harvard Business Review, July–August 2006 (read through a secondary summary).
[^zsinha]: Zoltners and Sinha, "Sales Territory Design: Thirty Years of Modeling and Implementation", Marketing Science, 2005 (research; abstract).
[^zs]: Canaday, "Territorial dominance: perfect balance", Selling Power, 2010, quoting ZS Associates.
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^gartner]: Gartner glossary, "Midsize enterprise", undated.
[^bvp]: Bessemer Venture Partners, "Scaling to $100 million", 2021-09-21.
[^abel]: Lenny's Podcast, "$1M to $10M: The enterprise sales playbook with Jen Abel", 2025-11-09 (practitioner).
[^vanta]: First Round Review, In Depth, Stevie Case (CRO, Vanta), 2026-02-19 (practitioner).
[^anthropicorg]: Stripe Sessions, "All systems grow", 2025, with Kate Jensen (Anthropic) (practitioner).
[^verna]: Elena Verna, "B2B product-led sales guide", 2023-04-14 (practitioner).
[^visionary]: Visionary Marketing, "Demand gen funnel benchmarks 2026", 2026-04 (vendor survey).
[^sharecrm]: ShareCRM help, account pool reclaim rules, 2025-10-30.
[^sfetm]: Salesforce Trailhead, "Get tips and tricks for enterprise territory management", undated.
[^leandata]: LeanData, "Reassigning inactive owned records", undated.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^gainsight]: Gainsight, "What is the right CSM to customer ratio?", 2022-07-29.
[^snowflake]: Snowflake, S-1, 2020.
[^datadog]: Datadog, S-1, 2019.
[^a16z]: Andreessen Horowitz, "Usage-based sales compensation", 2024-02-08.
[^poyar]: Pocus, "Product-led sales AMA with Kyle Poyar", 2023-02-20 (vendor).
[^kcap]: Kellogg, sales productivity and quota capacity model, Kellblog, 2020-02-15.
[^rre]: Kellogg, ramped rep equivalents, Kellblog, 2018-07-17.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor).
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
[^highalpha]: High Alpha, "2025 SaaS Benchmarks Report", 2025 (survey).
[^aleph]: Aleph and Benchmarkit, CAC payback benchmarks, 2026-06-01 (vendor; 198 companies reported payback).
[^clay]: Contrary Research, "Clay business breakdown", 2025-07-10.
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", undated (vendor case study).
[^figma]: Figma, Form S-1, 2025.
[^datadog25]: Datadog, Form 10-K for the year ended 2025-12-31.
[^snowflake26]: Snowflake, Form 10-K for fiscal 2026, filed 2026-03-20.
[^servicenow]: ServiceNow, Form 10-K for fiscal 2025.
[^anthropic]: Anthropic, Series G announcement, 2026-02-12 (company).
[^toast]: Toast, Form 10-K for the year ended 2025-12-31.
[^procore]: Procore, Form 10-K for fiscal 2025.
[^rippling]: SaaStr, "The revenue playbook: Rippling's top 3 growth tactics at scale", undated.
[^wbd]: Winning by Design, "How to build a powerful sales team", undated.
[^gitsops]: GitLab Handbook, "Sales Operations roles", 2026-10-30 (company).
[^gitvp]: GitLab Handbook, "VP, Field Operations", 2026-03-12 (company).
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), "Scaling from $100M to $1B ARR as a RevOps Leader", 2024-06-10 (practitioner, self-reported).
