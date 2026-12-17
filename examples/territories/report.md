# Territory and capacity report

Data as of 2026-12-01. 538 companies (563 accounts) across 22 active reps. Balanced on **potential** within peer groups set by **size_band** (the default; confirm the segmentation below before acting on any move).

*Limit:* Without activity or call-time data this can't measure workload the way Zoltners and Lorimer do. It balances on potential, tier-weighted account count and pipeline instead.

## Data checks

- Rows read: 569. Duplicates removed: 3 repeated IDs, 3 repeated domains (T0564 merged into T0393, T0565 merged into T0214, T0566 merged into T0204; history and locks follow the kept ID). Subsidiaries sharing a parent's domain are kept.
- Companies with subsidiaries: 18. Parent ID not in the file: 0; parent loops: 0.
- Potential: 488 accounts supplied, 75 from a headcount proxy (labelled per account), 0 not assessed.
- No currency stated (no currency column, currency sign or currency given for the run): amounts are shown with $.
- Locks applied: 1 accounts (locks file and `locked` column).
- History: 1517 closed deals, 29 churned companies; 0 rows match no account.
- Field coverage: parent_id 4%, employees 100%, revenue 100%, country 100%, state 100%, zip 59%, industry 100%, sub_industry 100%, naics 100%, use_case 71%, company_type 66%, funding_stage 100%, pipeline 100%, arr 100%, fit_score 100%, potential 87%, engagement 100%.
- **Not assessed:** idle owned accounts (no last activity date column).

## Segment explorer

Each dimension is tested on all accounts, then inside each group of the applied segmentation. *Separates* means the gap clears the effect floor (win rate 10 points, retention 10 points, deal size and cycle 1.5x; [pack default]) **and** survives a Benjamini-Hochberg false-discovery correction at q = 0.05 [pack default] across all 121 tests. Each p-value comes from shuffling group labels across companies (inside size bands for other dimensions), 200 shuffles first and up to 2421 for close cases [pack default]. Groups with fewer than 20 closed deals (10 won deals for size and cycle) are left out [pack default]. *Staffable* means at least two groups each carry a full book and together hold 70%+ of the potential [pack default].

History used: 2024-12-31 to 2026-11-21 (1517 closed deals).

| Dimension | Coverage | Groups (full books) | Staffable | Win rate | Deal size | Cycle | Retention |
|---|---|---|---|---|---|---|---|
| size_band | 100% | 3 (3) | yes | no | **separates** | **separates** | no |
| size_class | 100% | 3 (2) | yes | no | **separates** | **separates** | no |
| region | 100% | 3 (3) | yes | no | no | no | no |
| country | 100% | 6 (6) | yes | no | no | no | no |
| state | 100% | 11 (11) | yes | no | no | no | no |
| zip3 | 60% | 2 (2) | no | no | no | no | not assessed |
| metro | not assessed (no metro column) | - | - | - | - | - | - |
| time_zone | not assessed (no time_zone column) | - | - | - | - | - | - |
| industry | 100% | 5 (5) | yes | **separates** | no | no | no |
| sub_industry | 100% | 11 (11) | yes | **separates** | no | no | no |
| naics | 100% | 12 (11) | yes | **separates** | no | no | no |
| use_case | 70% | 4 (4) | no | no | no | no | no |
| company_type | 67% | 4 (4) | no | no | no | no | no |
| named_tier | 100% | 2 (2) | yes | no | no | no | no |

- **Recommended primary dimension: size_band** (2 outcome measures separate).
  - Specialisation gain vs coverage cost: gain = deal size 6.5x between groups, cycle 4.4x between groups; cost = 2 extra peer groups; each group spans up to 3 regions.
- **Recommended secondary: industry within size_band = Enterprise**. Win rate by group: Fintech 68% (n=74, 95% 56%-77%), Healthtech 22% (n=88, 95% 14%-31%), Logistics 25% (n=142, 95% 19%-33%), Manufacturing 25% (n=84, 95% 17%-35%), SaaS 19% (n=136, 95% 13%-26%). 95% Wilson intervals; under 30 deals is a small sample [pack default].
  - Specialisation gain vs coverage cost: gain = win rate gap 48 points; cost = 2 extra peer groups; each group spans up to 3 regions.
- Named tier: the top 27 companies hold 33% of potential (flag at 25% [pack default]); a named-account tier is worth carving out.
- Tested, none separate: region, country, state, zip3, use_case, company_type, named_tier. These cuts were tested on all accounts and no outcome measure differs between their groups.
- Not tested: no metro column (metro); no time_zone column (time_zone). A cut that was not tested is not evidence either way.
- Full table, including every dimension inside each group: `segment_options.csv`.

## Balance by peer group

Main metric: potential. Band: ±15% of the peer mean [research, adapted from Zoltners and Lorimer's workload band]. CV: fine at or under 0.25, rebalance at 0.3+ [practitioner, Umbrex, adapted from workload per capacity]. Largest / smallest book: 1.5 or less [pack default]. Groups under 10 reps are indicative only [practitioner].

| Peer group | Reps | Mean | CV | Max / min | Outside band | Verdict | After moves: CV, outside band |
|---|---|---|---|---|---|---|---|
| Enterprise (indicative only) | 6 | $21,039,453 | 0.109 | 1.38 | 1 | rebalance | 0.082, 0 |
| Mid-market | 10 | $7,103,649 | 0.176 | 1.8 | 2 | rebalance | 0.071, 0 |
| Startups (indicative only) | 6 | $1,688,501 | 0.043 | 1.12 | 0 | fine | 0.043, 0 |

Roll-ups come first and can raise the spread: CV rose after roll-ups in Enterprise (0.109 to 0.113). Balance moves then start from the rolled-up books.

Reps outside the band: R12 (+19%, Enterprise), R01 (-20%, Mid-market), R03 (+44%, Mid-market).
Customers (companies with ARR above 0) and the largest company's share of potential, per rep: R11 5 / 10%, R12 6 / 21%, R13 7 / 17%, R14 7 / 14%, R15 5 / 50%, R16 6 / 25%, R01 7 / 10%, R02 7 / 9%, R03 3 / 13%, R04 7 / 11%, R05 5 / 11%, R06 9 / 8%, R07 10 / 13%, R08 10 / 17%, R09 7 / 10%, R10 7 / 9%, R17 15 / 8%, R18 8 / 8%, R19 17 / 7%, R20 19 / 6%, R21 13 / 6%, R22 12 / 6%.
Concentrated books (one company holds more than 40% of the book's potential [pack default]): R15 (T0313 Ashyarpoint, 50%). Consider a named-account owner or a co-owner for that company.
Ramping reps (ramp-adjusted fair share in `balance_scorecard.csv`): R10 32% ramped, +164% vs a ramp-adjusted share.
Companies per rep: Enterprise 20, Mid-market 22, Startups 32. For context only, not a test: published loads differ (Clay: 60 / 50 / 45 by size band [company]; Umbrex: SMB 150-300, mid-market 50-150, enterprise 15-40 [practitioner, no source cited]).
Pipeline coverage: open pipeline ÷ what each rep still has to close this period (quota, ramp-adjusted, less won deals in the period: the next 12 months from the as-of date). Needed: 4.1x = 1 ÷ your 24.5% value win rate (won amount / closed amount, 800 closed deals), deals closed in the last 12 months [practitioner: Kellogg; a floor, since it leaves out slipped deals]. Below it: R13 3.28x, R14 3.15x, R15 3.14x, R16 3.38x, R01 1.46x, R02 3.02x, R03 3.8x, R04 3.1x, R05 3.07x, R06 2.82x, R07 1.68x, R08 2.4x, R09 2.92x, R10 3.47x, R17 2.33x, R18 1.62x, R19 1.87x, R20 2.5x, R21 2.16x, R22 2.23x. Open pipeline has no close date here, so deals beyond the period count too; clean stale deals first.

## Proposed moves

- Balance moves: **8** companies (1.5% of companies, 1.7% of potential). Budget: 10% of companies or 10% of potential per peer group [pack default]. A company only moves from a rep above the peer mean to one below it, and never to a ramping rep already at or above their ramp-adjusted share.
- Roll-up moves (subsidiary to parent's rep): 3. Held until an open deal closes: 1.
- Locked and never moved: open pipeline, accounts locked in the file, and customers with ARR of $50,000 or more and high engagement. Moved customers of that size get a handover note [research, adapted: Zoltners and Lorimer found large accounts lost sales after reassignment unless a handover was run].
- Where each group stopped: Enterprise: thresholds met; Mid-market: thresholds met; Startups: thresholds met.

- move T0540 (Toryarstack Europe) R02 → R06: subsidiary of T0123; one owner per company, so it goes to the parent's rep.
- move T0541 (Toryarstack Labs) R04 → R06: subsidiary of T0123; one owner per company, so it goes to the parent's rep.
- move T0542 (Iskcalhq Europe) R14 → R16: subsidiary of T0321; one owner per company, so it goes to the parent's rep.
- move T0253 (Ulmyarhq) R12 → R14: R12 is +19% vs the Enterprise mean on potential, R14 is -15%; low engagement, no open pipeline, 1 account(s) move together.
- move T0249 (Lumbrampath) R12 → R14: R12 is +17% vs the Enterprise mean on potential, R14 is -13%; low engagement, no open pipeline, 1 account(s) move together.
- move T0047 (Ashsallabs) R03 → R01: R03 is +44% vs the Mid-market mean on potential, R01 is -20%; low engagement, no open pipeline, 1 account(s) move together.
- move T0050 (Normarflow) R03 → R01: R03 is +40% vs the Mid-market mean on potential, R01 is -16%; low engagement, no open pipeline, 1 account(s) move together.
- move T0046 (Lumgarlabs) R03 → R07: R03 is +36% vs the Mid-market mean on potential, R07 is -14%; low engagement, no open pipeline, 1 account(s) move together.
- move T0054 (Orbmarpoint) R03 → R09: R03 is +29% vs the Mid-market mean on potential, R09 is -14%; low engagement, no open pipeline, 1 account(s) move together; large customer: joint handover call before the switch.
- move T0065 (Salsalware) R03 → R01: R03 is +20% vs the Mid-market mean on potential, R01 is -12%; medium engagement, no open pipeline, 1 account(s) move together.
- move T0043 (Rosnorlabs) R03 → R01: R03 is +16% vs the Mid-market mean on potential, R01 is -9%; medium engagement, no open pipeline, 1 account(s) move together.
- hold T0539 (Ashcalbase Europe) R11 → -: subsidiary of T0323 (owned by R16), but it has an open deal: hand over after the deal closes.

Per rep before and after: `before_after.csv`. Apply moves at the start of a quarter, not mid-cycle.

## Capacity

- Capacity for the next 12 months: **$30,093,339** = quota × attainment (96%, trailing 12 months, median of reps ramped for the whole window) × ramp (6.2-month linear ramp [research firm: Bridge Group average; linear is a pack default]), for 22 active reps with a quota. Capacity is counted by role [practitioner: Kellogg]: 22 in a quota-carrying role (AE, AM).
- Attainment counts only reps fully ramped for the whole 12-month window (start at least the ramp period before the window opens) [practitioner: Kellogg, ramped rep equivalents]; still ramping in the window and left out: R07, R09, R10, R12, R16, R21.
- Attrition: no attrition assumed. Supply your own trailing rep attrition rate to add backfills (the pack sets no default rate). For scale: each rep who leaves costs about $447,487 of capacity this year, with a 3-month gap before the backfill starts and its ramp.
- Target $30,000,000: covered with $93,339 to spare.
  - The target is below the $33,852,200 these reps booked in the last 12 months: confirm it is the right target (period, scope, currency) before reading the gap.
- Quota assigned vs target: 1.05x (sum of active reps' quotas ÷ target; under 0.8x it leads this section [pack default]).
- Median quota-to-OTE: 4.62x. Bands by segment: 2.5-3.5x for SMB and startup reps, 4-5x otherwise [practitioner: Lemkin, about 3x SMB and 4-5x mid-market and enterprise; Bridge Group's 2026 median is 4.6x]. Outside their band: R17 4.09x (Startups), R18 4.09x (Startups), R19 4.09x (Startups), R20 4.09x (Startups), R21 4.09x (Startups), R22 4.09x (Startups).
- Median quota $1,200,000. Reference only (Bridge Group 2026): 48% of reps reach quota; median SaaS quota $875K; average ramp 6.2 months.
- Trailing 12-month bookings and attainment per rep (also in `balance_scorecard.csv`): R01 $1,439,600 (120%), R02 $731,100 (61%), R03 $1,714,100 (143%), R04 $1,126,300 (94%), R05 $1,737,900 (145%), R06 $1,177,100 (98%), R07 $1,023,400 (85%), R08 $1,959,400 (163%), R09 $549,900 (46%), R10 $1,097,300 (91%), R11 $4,390,200 (157%), R12 $2,901,600 (104%), R13 $3,502,700 (125%), R14 $2,280,000 (81%), R15 $2,028,600 (72%), R16 $4,225,500 (151%), R17 $462,200 (103%), R18 $257,800 (57%), R19 $379,300 (84%), R20 $413,100 (92%), R21 $202,900 (45%), R22 $252,200 (56%).

## Rules of engagement (draft, from your data)

- Multinationals: 14 companies have accounts in more than one country. Proposed: the parent's rep owns the whole company; local reps support with split credit.
- Leaving reps: R23 with 10 companies. Choose: split now, hold for the backfill, or move strategic accounts now.
- Unowned: 6 companies have no owner today. Rule: no active account unowned for more than a week.
- Split companies: 3. Rule: subsidiaries go to the parent's rep.
- Split credit, to agree before the year starts: 80/20 (the owner 80%, the supporting rep 20%), 50/50 for genuinely shared deals, or a set share each for the rep who sourced the deal and the rep who closed it.
- Escalation: reps talk first; then the manager or RevOps; then the sales leader, whose decision is final, within a set number of business days.

## Recommendation candidates

Proposed actions, each with why, how to measure it and an owner. Items marked **(decision for you)** need your call before anything changes.

- **this week:** Move 3 subsidiaries to their parent's rep; hold 1 until their open deal closes. Why: 3 companies are split across reps; one company should have one owner. Measure: companies with more than one owner. Owner: RevOps. Effort: S.
- **this week:** Decide how to cover the books of reps marked inactive (R23): split now, hold for the backfill, or move strategic accounts now **(decision for you)**. Why: 10 companies sit with reps who are leaving. Measure: days any active account goes without an owner. Owner: sales leader. Effort: S.
- **this week:** Assign the 6 companies with no owner. Why: no active account should be unowned for more than a week. Measure: unowned companies. Owner: RevOps. Effort: S.
- **this quarter:** Apply the 2 proposed balance moves in Enterprise at the start of the next quarter **(decision for you)**. Why: 1 of 6 reps sit outside the ±15% band on potential (worst: R12 at +19%); CV 0.109; fewer than 10 reps, so indicative only. Measure: reps inside the ±15% band and CV in Enterprise after the moves. Owner: RevOps and sales leader. Effort: M.
- **this quarter:** Apply the 6 proposed balance moves in Mid-market at the start of the next quarter **(decision for you)**. Why: 2 of 10 reps sit outside the ±15% band on potential (worst: R03 at +44%); CV 0.176. Measure: reps inside the ±15% band and CV in Mid-market after the moves. Owner: RevOps and sales leader. Effort: M.
- **this quarter:** Within size_band = Enterprise, specialise by industry **(decision for you)**. Why: it separates outcomes there: win rate 68% in Fintech vs 19% in SaaS, and each group can carry a full book. Measure: win rate by group two quarters after the change. Owner: sales leader. Effort: L.
- **this quarter:** Consider a named-account owner or a co-owner for T0313 (Ashyarpoint) in R15's book **(decision for you)**. Why: it holds 50% of R15's potential, so one account decides the book. Measure: largest company's share of the book. Owner: sales leader. Effort: S.
- **this quarter:** Carve out a named-account tier for the top 27 companies by potential **(decision for you)**. Why: they hold 33% of all potential. Measure: coverage and pipeline on named accounts. Owner: sales leader. Effort: M.
- **this quarter:** Fill use_case and company_type from each company's website (labelled inferred). Why: these dimensions can't be judged at their current coverage. Measure: field coverage. Owner: RevOps. Effort: M.
- **this quarter:** Review pipeline generation for the 20 reps under 4.1x pipeline to remaining target. Why: R13, R14, R15, R16, R01, R02... hold less open pipeline than 4.1x what they still have to close; 4.1x is 1 / your 24.5% win rate over the last 12 months (value win rate (won amount / closed amount, 800 closed deals)). Clean stale deals first, then check. Measure: pipeline / remaining target per rep. Owner: sales leader. Effort: M.
