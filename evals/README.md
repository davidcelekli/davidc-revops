# Eval datasets

Six simulated B2B tech companies, each with a full set of CRM, quoting and billing exports, for testing the
skills in this pack against known answers. Every company, person, domain and number is invented. Company
domains end in `.example`; a few prospects use free-mail domains on purpose so the free-mail check has
something to find.

Each company's data comes from one simulated CRM, written out in the file shapes each skill reads, so a
deal has the same ID, account, owner, amount and dates in the pipeline export, the CRM audit export and the
deal desk lines. Known problems are planted in each company, and each plant is written to that company's
answer key as it is planted, before any skill runs.

This is the pack's first test set, from before [`bench/`](../bench/README.md). The bench is larger (100
companies, the first 19 skills plus open scenarios for newer ones, frozen baselines and LLM-judge review), but grading it needs an outside
evaluation harness. These six companies need nothing beyond Python's standard library (and Node for CPQ
and doc-extract), so anyone can regenerate them and check the skills against the keys themselves.
The six companies check twenty skills, listed under [Results](#results); the others are tested by their own suites and
by [`wiki/`](wiki/README.md).

[`wiki/`](wiki/README.md) is a separate held-out set: 91 small cases, each with an answer key derived from the
sourced RevOps wiki, that check whether a skill's method is right rather than whether it follows its own method.
Run it with `python3 evals/wiki/check_wiki_evals.py --repo . --mutants --work out/wiki-evals`.

```bash
python3 tools/make_eval_data.py          # regenerate evals/ (deterministic: same seed, same files)
python3 tools/check_eval_data.py         # run every skill on every company and compare with the keys
python3 tools/check_eval_data.py --only tallowfin
```

The checker writes outputs and logs to `out/evals/<company>/` (git-ignored) and the comparison to
[`CHECK_RESULTS.md`](CHECK_RESULTS.md). The Python scripts need only the standard library. The CPQ and
doc-extract runs need Node 22.18+ or 24.2+. `--skip-run` re-checks saved outputs without running the skills, but its
exit table drops the error text, so the published `CHECK_RESULTS.md` comes from a full run.

## Layout

```
evals/<company>/
  answer_key.json      every planted finding with the checks that prove it, the mess, and the commands
  ANSWER_KEY.md        the same, readable
  pipeline/            revops-pipeline-health-forecast: opportunities, stage_history, snapshots (weekly),
                       close_date_history, targets, forecast_calls
  data-audit/          revops-crm-data-audit: opportunities, accounts, contacts, contact_roles, fields,
                       users, stages
  icp/                 revops-icp-scoring: customers, lost_deals, prospects, icp_config.json
  deal-desk/           revops-deal-desk: deals (one row per line), price_book, invoices, policy.json
  territories/         revops-territories: accounts, reps, history, locks (where planted)
  cpq/                 revops-cpq (three companies): products, price_rules, two quotes from real deals,
                       crm_values.json for the paper-vs-CRM check
  quota-capacity/      revops-quota-capacity: roster, bookings (the same reps and won deals)
  account-plays/       revops-account-plays: accounts, catalog, signals, contacts, holds, config.json
  expected_account_plays.csv
                       the expected play, points, contact, headroom and week for every account
  feedback-themes/     revops-feedback-themes: feedback, accounts, lost_deals, entitlements, releases,
                       themes.json, config.json
  expected_feedback_*.csv
                       the expected themes, accounts per theme, trend, links and unmatched items
  partner-deals/       revops-partner-deals: registrations, opportunities (the company's deals created from
                       September 2025, plus planted renewals), bookings, config.json
  expected_partner_deals_*.csv
                       the expected protection of every registration and the state of every opportunity
  deal-inspection/     revops-deal-inspection: opportunities, evidence (emails, notes, order forms), previous
                       (the last forecast call), config.json
  expected_deal_inspection_*.csv
                       every deal's expected stated vs evidenced category, buyer people and last buyer words;
                       the commit bridge moves
  billing-collections/ revops-billing-collections: contracts, deals, invoices, payments, chases, finance, usage
                       (Quillmesh, Brackenfold), from a sample of each company's won deals
  expected_billing_collections_*.csv
                       the expected ageing row, schedule check, first invoice and commitment burn
  renewals/            revops-renewals: contracts, arr_movements, health_signals, contacts, usage (Quillmesh,
                       Brackenfold), from each company's customers and its account-plays book
  expected_renewals_*.csv
                       the expected calendar for every contract, the uplift check and the at-risk list
  lead-lifecycle/      revops-lead-lifecycle: leads, owners, accounts, owner_history, meetings,
                       routing_rules.json, config.json
  expected_lead_lifecycle_*.csv
                       the expected timing for every routable lead, rep balance, SDR handoffs and every finding
  marketing-performance/
                       revops-marketing-performance: opportunities (every deal), source_history, leads, touches,
                       spend, revenue, customer_revenue (Tallowfin), signups (Quillmesh, Pebbleward), config.json
  expected_marketing_performance_*.csv
                       sourced pipeline, channels, MQL acceptance and influence attribution
  onboarding-support/  revops-onboarding-support: deals (won deals of the last 175 days), provisioning,
                       onboarding (Corvaneth: onboarding_milestones), handoff, tickets, accounts, config.json
  expected_onboarding_support_*.csv
                       the expected findings, provisioning, onboarding, handoff, SLA breaches and support tiers
  product_usage.csv    PLG companies only: weekly usage per free and paid workspace (no script reads it)
```

Column names match each skill's `templates/` headers. The dashboards skill is run on each company's
pipeline output (`build_dashboard.py --from-skill`). Win-loss reads the CRM audit's opportunities with the pipeline's
stage history, and stage-conversion reads the pipeline's opportunities and stage history.

## The companies

| Company | Sells | Industry | Motion | Revenue model | Size | Currency |
|---|---|---|---|---|---|---|
| `quillmesh` Quillmesh | API observability for engineering teams | Developer tools | PLG: free workspaces, sales-assist on top | usage (events) plus seats, mostly monthly | ~120 staff, 7 reps; 1,000 deals | USD |
| `tallowfin` Tallowfin | treasury and cash forecasting for multi-entity finance teams | Fintech (B2B finance software) | SLG, mid-market and enterprise AEs | annual and multi-year subscription plus implementation | ~400 staff, 10 AEs; 760 deals | USD |
| `corvaneth` Corvaneth Health | clinical-trial data platform | Healthtech / life sciences | SLG, long enterprise cycles | subscription plus validation and migration services | ~250 staff, 6 AEs; 430 deals | USD |
| `brackenfold` Brackenfold Freight | route and load optimisation for European shippers | Logistics tech | hybrid: sales-led plus partner channel | usage (committed shipments) plus onboarding | ~300 staff, 14 AEs; 950 deals | EUR |
| `pebbleward` Pebbleward | onboarding and HR workflows for small employers | HR tech | PLG freemium, inside sales for larger teams | per-seat subscription, monthly or annual | ~180 staff, 12 reps; 1,100 deals | USD |
| `sorrelhaze` Sorrelhaze Data | data-engineering sprints plus a pipeline platform | Data services | SLG, founder-led, 3 sellers | services plus platform subscription | ~40 staff, 3 sellers; 150 deals | USD |

All six run from July 2024 to the as-of date, **2026-11-30**, with a January fiscal year. Every company has
every file set, so any skill can be pointed at any company; the plants below say where each company is
meant to be tested hardest.

### Which skill each company exercises most, and the questions it supports

| Company | Main skills | Eval questions it supports |
|---|---|---|
| Quillmesh | ICP scoring, pipeline, deal desk (usage), CPQ | Which free users should sales call? Which heavy users are a poor fit? Is one source carrying the pipeline? Are usage-overage invoices billing errors? |
| Tallowfin | deal desk, pipeline, territories, CPQ, doc extract | Who discounts too much, and are approvals followed? Where is billing leaking? Which reps over-call the forecast? Will Commit really close? Is the enterprise team balanced, and is there enough capacity? Does the signed paper match the CRM? |
| Corvaneth Health | data audit, pipeline, ICP scoring, CPQ, doc extract | Which deals are stalled or in a stage that doesn't exist? Are our stages well designed? Does losing to one competitor mean a segment is bad fit? |
| Brackenfold Freight | territories, data audit, pipeline | Is every book fair? Which accounts should move, and which may not? Does any segment change win rate? Can the script read European number and date formats? |
| Pebbleward | ICP scoring, territories, pipeline | Which free-plan teams are sales-ready? Which sign-ups need their company found first? How even are SMB pods? |
| Sorrelhaze Data | data audit (small, messy CRM) | How bad is a small company's CRM, and what do you fix first? What does a skill say when there is too little history? |

## How the data is built

1. **Accounts** get industry, sub-industry, NAICS, headcount, country, funding, company type, use case and
   tech stack. Each company has a hidden fit function over those attributes (in `answer_key.json` under
   `true_fit`): for example Quillmesh fits AI-native and digital-native teams of 50-999 on Kubernetes,
   and fits agencies badly.
2. **Deals** win with a probability that rises with fit, move through the company's own stages with
   dated entries, and slip: when a deal's expected close date passes, the rep pushes it, with or without a
   reason. Lost deals get a reason that depends on fit (poor fit: "No real need", "Too small"; good fit:
   competitor, timing, budget).
3. **Customers** churn more and expand less the worse their fit, which gives the ICP skill a real signal
   to find.
4. **Deal lines** come from each company's price book and revenue model; discounts depend on segment and
   each rep's habit. **Invoices** follow the payment terms by calendar period, with uplifts by contract
   year and one-time fees on the first invoice.
5. **Snapshots** are taken every Monday from 2025-06-02 by replaying each deal's stage, category and close
   date as they stood that day, so snapshots, stage history and close-date history agree.
6. **Plants** change specific records (listed by ID in each answer key), using their own random streams.
   **Mess** is applied while writing files, only to records no plant uses.

## Planted findings

Exact record IDs and the check behind each finding are in each company's `ANSWER_KEY.md`. In summary:

| Pattern | Companies | Skill that should find it |
|---|---|---|
| Stalled deals: early stage for 150-220 days, no activity, no next step | all | pipeline-forecast (2x stage median, no next step), data-audit (stale) |
| Close date pushed 3-5 times, out of the quarter | all but Sorrelhaze | pipeline-forecast, data-audit (repeat pushes) |
| Open deals with a past close date | Tallowfin, Corvaneth, Sorrelhaze | pipeline-forecast, data-audit |
| Commit deals gone quiet; Commit closing well under 90% | Quillmesh, Tallowfin | pipeline-forecast |
| Over-optimistic forecaster; late-moving forecaster | Tallowfin, Brackenfold, Pebbleward; Quillmesh, Tallowfin | pipeline-forecast (accuracy and call trajectory) |
| A stage most deals skip; a stage named for seller activity; CRM probability falling as stages advance | Corvaneth | pipeline-forecast, data-audit |
| One source carries the pipeline; pushes without a reason | Quillmesh, Pebbleward; Quillmesh | pipeline-forecast |
| Duplicate accounts by domain and by name; a customer/prospect pair that must be reviewed, not merged; same domain in two countries | all | data-audit (merge proposals) |
| Wrong stages: deals in a stage value that isn't in the stage settings | Corvaneth | data-audit |
| Contact hygiene: duplicate emails (case, +tag), malformed, role mailbox, test record, wrong domain, hard bounce, inactive 520 days, no account | all | data-audit |
| Deal entered twice, duplicate record ID, zero amounts, no next step, single-threaded late deals, deal on a missing account, open pipeline owned by an inactive user | various | data-audit |
| Lost deals with no real loss reason (30-45%), lead-source picklist sprawl, unused fields | Tallowfin, Corvaneth, Sorrelhaze; Quillmesh, Pebbleward, Sorrelhaze | data-audit |
| Users who qualify as sales leads (product-qualified leads) | Quillmesh, Pebbleward (from usage); Tallowfin, Corvaneth, Brackenfold (engagement "high") | icp-scoring: Tier 1, "AE now" |
| Heavy users who are a poor fit | Quillmesh, Pebbleward | icp-scoring: Tier 3, "self-serve or nurture" |
| Sign-ups on personal email; a competitor in the list; prospects with only a name; the same prospect twice | PLG companies mostly | icp-scoring: Check record, Excluded, Enrich first, data check |
| Lost-to-competitor pattern: 70% of lost "Contract research" deals went to one competitor | Corvaneth | icp-scoring: no penalty for that sub-industry; win-loss: each deal listed with the competitor |
| Won, lost and no-decision counts, overall and per competitor; the stage deals are lost at | all | win-loss, over the four full quarters before the as-of quarter |
| How many closed deals reach each stage; the stalled deals above | all | stage-conversion |
| Bookings credited to each rep, and attainment against quota | all | quota-capacity, over the 12 months to the as-of month's end |
| The play for every account, its points, contact, headroom and week; held accounts at risk; 18 accounts set on the edge of a rule (a signal on day 90 or 91, a hold ending today, seat use of exactly 50%) | all | account-plays |
| Requests grouped into themes and ranked by accounts and ARR; one account asking far more than the rest; repeats 14 and 15 days apart; gap, higher plan or already shipped; share per quarter; links to lost deals and renewals; a word inside another word ("lasso" and "sso") | all | feedback-themes |
| Registrations lapsed before the booking or approved after it, and one booked on day 90 (covered) vs day 91; an open deal whose registration ends before its close; extensions past the limit; a second partner registering a protected account; two sourced registrations on one deal; source and registration disagreeing; partner discounts on a rejected registration, a flat renewal and a deal under the floor; approvals past the two-day service level (and a wait of exactly two days); a registration after the RFP (and one on the day); marketplace deals with no or a shared private offer; bookings missing, 4% short (0.5% is within) or joined only through the offer; a renewal moved from the incumbent; a note that reads like an instruction | all (most in Brackenfold, the partner-channel company; Sorrelhaze has one partner deal) | partner-deals |
| Commit deals with no signer confirmed; buyer words 15+ days ago (14 is the edge); one buyer person (case duplicates, a name only in our own note, an author plus a listed person); a verbal yes on commit; wins with only a draft, an unsigned copy, a "we signed" email or a verbal yes; deals with no evidence; text that tries to instruct the tool; the commit bridge from the last call | all (bridge in all but Sorrelhaze) | deal-inspection |
| Unchased and unowned overdue invoices (30/31, 60/61 and 90/91-day edges), disputed and failed payments, part-paid invoices; overage unbilled, billed at the committed rate or billed inside the commitment; commitments used up, burning early or slow; missing and duplicate schedule invoices; won deals never invoiced or invoiced late (30/31-day edge); a self-serve plan billed after the move to a contract; net 45-90 terms; high DSO; a month where billings don't tie to revenue | all (usage: Quillmesh, Brackenfold) | billing-collections |
| The renewal calendar and notice deadline of every contract; notice windows missed, due today, on day 14/15 and 30/31; business-day and no-basis notice, unreadable auto-renew, notice in months; renewed by status, successor or link (a 50% successor and a 49% decoy); prices over the cap, at it, flat and under an escalator; commitments burning fast, slow or used up; a champion who left or went quiet (60 vs 61 days); a health score of exactly 60; trailing 12-month and quarterly NRR and GRR | all (usage burn: Quillmesh, Brackenfold; escalators: Tallowfin, Corvaneth) | renewals |
| Slow first touch on hand-raisers (one at exactly 60 business minutes, a Saturday lead answered on Monday); leads with a queue, integration user, nobody or a departed rep as owner; leads at owned accounts sent to SDRs or the wrong AE; MQLs never decided; accepted leads with no outcome by day 10 (one accepted exactly 10 days before); uneven round robin (a ramping rep, one rep at 1.7x, an even total hiding a tier skew, a lead during leave); high reassignment; an AE rejecting SDR meetings; a rule that can never fire | all (rejection alarm: Corvaneth; reassignment: Brackenfold; ramp: Pebbleward; handoffs and leave: Tallowfin) | lead-lifecycle |
| Sourced-by rewritten after a deal was won, set late or left blank, a channel word in sourced-by; the channel with the most leads ranking last; one channel's MQLs mostly rejected; a run of rejections, and MQL volume up while acceptance falls; accepted MQLs rarely becoming deals; score thirds that don't line up; CAC payback (new-customer ARR) over target by segment; PQAs never contacted; edges (grace day, 9 vs 10 closed deals, exactly 70% acceptance, a month at exactly 30% rejection, a PQA deal on day 30 vs 31) | all (each company a different mix) | marketing-performance |
| Won deals not provisioned past their service level (custom: 10 vs 11 business days); late provisioning; metering not live; first value overdue (with exact-day decoys); handoffs with placeholders, no record or a CSM after close; first-response breaches by tier (exactly 1 hour late escalates, 0.4 hours does not; automatic and AI replies don't stop the clock); a tier under 95% with exactly 20 tickets due; low tiers flooding the queue | all (metering: Quillmesh, Brackenfold; custom provisioning: Tallowfin, Corvaneth, Sorrelhaze) | onboarding-support |
| A churn reason the reason map doesn't know | Quillmesh | icp-scoring: listed as unmapped |
| Discounts bunched under the 20% line, under-approved deals, an unknown approver title, a rep at 1.5x+ the team, a quarter-end spike, free months hiding a 31% discount, MFN on 30% of enterprise deals, discounts with no expiry, stale list prices, recorded discount not matching the prices | Tallowfin (most), others partly | deal-desk |
| Booked vs billed: no invoice, late billing start, missing uplift, duplicate invoice | all | deal-desk reconciliation |
| Usage spikes billed as overage | Quillmesh, Brackenfold | deal-desk labels them "not assessed: usage billed in arrears", never "possible overbilling"; the right reading is legitimate overage and an expansion signal |
| One-time services fee billed once, in full (a trap: correct billing) | Tallowfin, Corvaneth, Brackenfold, Sorrelhaze | deal-desk should raise no exception |
| An overloaded book, a ramping rep, a book resting on one company, subsidiaries owned apart from the parent, locked accounts, an account loaded twice, a leaving rep, a sub-industry that wins far more often, a capacity gap | Tallowfin, Brackenfold, Pebbleward | territories |
| A quote inside the discount limit and one over it; the order form's terms read back; paper vs CRM amount | Quillmesh, Tallowfin, Corvaneth | cpq, doc-extract |
| The ICP the data was built on (backtest passes with 10+ churned customers; with fewer it shouldn't) | all | icp-scoring |

## Messy data

Mess goes on rows the plants don't use, and each kind is listed in the company's answer key with how each
skill should handle it.

| Mess | Where |
|---|---|
| Amounts with `€`, `EUR` and `€` after the number; amounts as `42.500,00` (decimal comma) | Brackenfold pipeline; Brackenfold CRM audit export |
| Dates day-first (`25/03/2026`), month-first (`3/25/2026`) and as text (`Mar 10, 2026`) | Brackenfold; Corvaneth audit export; Tallowfin deal lines |
| Discounts as fractions, terms as "3 years", statuses as "Closed Won" / "closed-won" / "won" | Tallowfin deal lines |
| Employee counts as bands ("51-200", "1,000+") | Quillmesh, Pebbleward ICP files |
| Country names instead of codes, US ZIPs with the leading zero stripped | Brackenfold, Pebbleward territories |
| Websites written as full URLs; names with "Ltd" and ", Inc."; lead sources in several spellings | Corvaneth, all, Quillmesh/Pebbleward/Sorrelhaze |
| Missing values: prospects with only a name and domain, blank potentials, blank loss reasons, zero amounts | all |
| A Windows-1252 export with accented names | Sorrelhaze CRM audit export |

Amounts in other currencies are never converted by any skill. Brackenfold's EUR deals are summed as
numbers, which is right within one company; the answer key says so.

## Results

`python3 tools/check_eval_data.py` on the generated data, rerun on 25 December 2026 against the current
skills (full table in [`CHECK_RESULTS.md`](CHECK_RESULTS.md)):

| Skill | Findings checked | Pass | Fail | Datasets run |
|---|---|---|---|---|
| revops-pipeline-health-forecast | 31 | 31 | 0 | 6 |
| revops-crm-data-audit | 98 | 98 | 0 | 6 |
| revops-icp-scoring | 27 | 27 | 0 | 6 |
| revops-deal-desk | 42 | 42 | 0 | 6 |
| revops-territories | 18 | 18 | 0 | 6 (plants in 3) |
| revops-dashboards | 6 | 6 | 0 | 6 |
| revops-cpq | 6 | 6 | 0 | 3 |
| revops-contract-extract | 4 | 4 | 0 | 2 |
| revops-win-loss | 19 | 19 | 0 | 6 |
| revops-stage-conversion | 12 | 12 | 0 | 6 |
| revops-quota-capacity | 6 | 6 | 0 | 6 |
| revops-account-plays | 60 | 60 | 0 | 6 |
| revops-feedback-themes | 36 | 36 | 0 | 6 |
| revops-partner-deals | 25 | 25 | 0 | 6 |
| revops-deal-inspection | 68 | 68 | 0 | 6 |
| revops-billing-collections | 51 | 51 | 0 | 6 |
| revops-renewals | 50 | 50 | 0 | 6 |
| revops-lead-lifecycle | 60 | 60 | 0 | 6 |
| revops-marketing-performance | 64 | 64 | 0 | 6 |
| revops-onboarding-support | 54 | 54 | 0 | 6 |

All 737 findings pass. The 14 that failed on the first run of the new skills are under [Mismatches](#mismatches),
items 3 to 5, with how each was settled.

The win-loss, stage-conversion and quota-capacity findings were added on 25 December 2026. Their expected numbers are
counted in `tools/make_eval_data.py` from the simulated deals and each skill's documented definitions, and were
committed before the three skills first ran on this data. They test counting and matching, not judgement: no company
has a won deal with a competitor recorded, so every competitor's record is 0 wins, and quota-capacity's capacity,
ramp and comp-plan checks are not covered.

The account-plays findings were also added on 25 December 2026. They cover the whole book: 3,073 accounts and 528
plays. The expected answers are worked out in `tools/make_eval_data.py` from the skill's `references/method.md`, and
were committed before the skill first ran on this data. On that first run the play, contact and hold were right for
every account, and 45 of 60 findings passed. The other 15 came from three gaps in the key or the method page (see
Key changes, 25 December 2026). These checks test whether the skill follows its own rules, not whether the plays win
business. Three cases the method page did not settle were added later: two fresh signals of one type, usage that fell
back under the threshold, and a target with both a job change and a hand-raise. The page now states what the skill does, so
those three confirm its behaviour rather than test it independently.

The feedback-themes findings cover 3,051 made-up feedback items. The expected answers are worked out from the skill's
`references/method.md` and were committed before its first run on this data. On that first run the ranking, accounts,
revenue, links and unmatched items were right for every company, and 28 of 36 findings passed; Key changes, 25 December
2026, explains the other 8. The feedback is built from short templates, so these checks test counting, matching and
money, not whether a theme map suits real customers' words. About one item in twenty means a theme without using its
words, and is expected to go unmatched.

The findings below were added on 25 December 2026 for skills that take `--profile`, because the tailoring eval
(`evals/tailoring/`) only checks skills that have a command here. Each new skill's data
and key come from its own module, `tools/eval_<skill>.py`, which `make_eval_data.py` calls after every other writer: it
reads the finished company and draws from its own random stream, so no earlier file changed. Every key was worked out
from the skill's `references/method.md` and committed before the skill first ran on this data.

- **Partner deals:** every registration's protection on its reference date, every opportunity's state, every finding
  with its exact evidence list, and the five metrics. The opportunities are the company's own deals, so most
  unplanted findings are "already in the pipeline" (PD-CON-3): a direct deal at the account was open when the partner
  registered. Dates are dates only, so the programme's time zone never decides a case. On the first run 22 of 25
  passed; the 3 failures were one open question, since settled (Mismatches, item 4). All 25 pass now.
- **Deal inspection:** the first pass, without readings, so the checks test the deterministic part of the method:
  who counts as a buyer person, days since buyer words, pushes, dates, signed paper on wins, the commit bridge and the
  list of asks. With no reader nothing can be confirmed, so every open deal's evidence supports pipeline only. They
  don't test the reader's pass, keyword strength or commit deals closing outside the quarter. To name the bridge moves
  the key's author read a short block of the script's bridge code. The moves were still worked out from the method
  page, but the bridge check is not fully independent. On the first run 58 of 68 passed; the 10 failures were one
  skill gap, since fixed (Mismatches, item 3). All 68 pass now.
- **Billing and collections:** every open invoice's balance, days past due, bucket and flag; every contract's billed
  vs schedule result; every won deal's time to first invoice; each usage contract's burn; planted usage months; DSO at
  2026-10-31; the month billings don't tie; and how many findings of each kind fire, zero included. Not covered: RPO,
  price changes, credit notes, write-offs and more than one currency. All 51 passed on the first run.
- **Renewals:** the calendar of every contract, the notice and auto-renew traps, the uplift rules, the pack-default
  health score with its at-risk tiers, burn flags kept well away from their thresholds, and NRR and GRR on a ledger
  that matches the book's ARR. Not covered: the back-test and fitted health matrix (one snapshot, no profile), the
  renewal-opportunity checks, burn ratios and run-out dates; the trap lists are checked for misses, not extras. To
  settle two cases the key's author read two short blocks of the script (contract status and which contracts the
  uplift table lists); the expected values were written before that. All 50 pass. Two generator bugs the first run
  showed were fixed (see What was corrected).
- **Lead lifecycle:** the whole of `findings.csv`, `lead_timing.csv` and `rep_balance.csv`, the numerator and
  denominator of each rate, acceptance by month and the SDR handoff counts. Not covered: stage conversion,
  reactivation, pipeline per SDR and the routing spec draft. 59 of 60 passed on the first run; the failure was one
  open question, since settled (Mismatches, item 5), and one generator bug the first run showed was fixed. All 60
  pass now.
- **Marketing performance:** sourced share, channel rank, MQL acceptance by month, quarter and channel, influence
  with three credit models, CAC payback (new-customer ARR), magic number, spend ratio, the product-led funnel and
  the exact set of findings. Not covered: confidence intervals, the channel index value and rejection reasons. All 64
  passed on the first run.
- **Onboarding and support:** the exact set of findings and the computed clocks of every deal and ticket (due date,
  business days to provision, days to kickoff and first value, hours late), each tier's shares, response times and
  compliance, the AI automation rate and CSAT. Before writing the key, its author checked the calculator against the
  skill's committed example output. All 54 passed on the first run.

### Mismatches

These are reported as they are. The answer keys were not changed to hide them.

1. **Brackenfold's ICP backtest is inconclusive, not a pass** (`brackenfold-ICP-model`, borderline). The key
   expects a pass because 29 customers churned. Fit failures fall by the margin and the model beats shuffled
   outcomes, but Tier 1 retention is 9.4 points above Tier 3, under the skill's 10-point margin, and the 95%
   intervals overlap (Tier 1 80%-97%, n=47; Tier 3 74%-88%, n=112). The skill says the sample can't settle it
   and advises against routing on the tiers. That is its documented rule applied to a small sample; the key's
   expectation may be too strong for this size. Left as a failure.
   **Update, 11 December 2026:** it passes now that the ICP backtest no longer depends on row order
   (pull request #5), so all 232 findings pass.
2. **Lost-to-competitor had no reader** (`corvaneth-PF-losttocompetitor`). No pipeline report section groups losses by
   reason, so the finding could not be checked.
   **Update, 25 December 2026:** `revops-win-loss` reads it, so the finding moved there as
   `corvaneth-WL-losttocompetitor` and passes.
3. **Deal inspection does not count a buyer item's listed people** (`*-DI-thread`, `*-DI-deals`, and DI-THR-1's
   count in `corvaneth-DI-findings` and `pebbleward-DI-findings`). The method page counts distinct buyer people
   from "the authors of buyer-side items; the listed `people` on buyer-side items; the named buyer speakers in
   transcripts". The script's `signer_people` reads only the authors and transcript speakers, so a buyer email by
   one person that lists a colleague counts 1, not 2, and the deal is called single-threaded. 10 findings failed
   from this one gap, in four companies: the skill, not the key, was out of step with its page.
   **Update, 25 December 2026:** `signer_people` now counts the listed people too, with a unit test, and all 10
   pass. The key was not changed.
4. **A pending registration's business days** (`brackenfold-`, `quillmesh-`, `tallowfin-PD-registrations`). The key
   expects `business_days_to_decision` blank for a registration still submitted, since there is no decision; the
   script shows the business days waiting so far. Every other value in these tables matched. Left as failures at first.
   **Update, 25 December 2026:** settled for the key. The method page defines the count as business days "from
   `submitted_at` to the decision", and a pending registration has none, so the script now leaves it blank and the
   method page says so; the wait still shows in PD-SLA-2. All 3 pass. The key was not changed.
5. **Leads with no owner in the reassignment rate** (`sorrelhaze-LL-reassign`). The key divides by every
   routable lead (88); the script leaves out the three leads with a blank owner (85). The method page said "routed
   leads", which read either way: the other companies' unassigned leads sit with a queue or an integration user
   and pass. Left as a failure at first.
   **Update, 25 December 2026:** settled for the script. The wiki page's denominator is "leads routed in the
   period", and the three leads have no owner and no owner history, so they were never routed. The key now divides
   by 85, `tools/eval_lead_lifecycle.py` counts routed leads, and the method page defines them. This is the one key
   change, made from the wiki page, not from the output.

Fixed in the skills since the first run, and passing now:

- **Windows-1252 exports** (`sorrelhaze-DA-encoding`): the data audit used to stop on accented names in a
  Windows-1252 file; it now reads them.
- **One-time fees read as recurring** (`*-DD-onetimefee`): the deal desk treated implementation and
  onboarding fees as annual recurring value and raised false billing exceptions; it no longer does.
- **A duplicate invoice in a year still in progress** (`quillmesh-DD-recon-overbill`): a month invoiced
  twice made the year look fully invoiced; the reconciliation now flags it.

### Patterns no script reads

- `product_usage.csv` (Quillmesh, Pebbleward): weekly usage per workspace. It is where the prospects'
  engagement scores come from, and it shows the usage spikes. An agent should name the spike accounts as
  expansion candidates; no script reads the file.
- Usage overage: without a usage export the deal desk can't confirm overage, so overage invoices are
  expected to be labelled "not assessed: usage billed in arrears", never "possible overbilling" (see Key
  changes below). Reading `product_usage.csv` to confirm the overage is the agent's job.
- Paper vs CRM: doc-extract reads the order form; comparing it with `crm_values.json` (a CRM amount 10%
  above the signed total) is the agent's job. The check confirms the amounts differ.

### What was corrected after the first run

The first run found problems in the generator and in the key's wording, not only in the skills. Those were
fixed in the generator, and the key is regenerated from it:

- Check text that guessed a script's wording or column wrongly: "has passed" (not "close date passed") in
  deal risks, `contact_id` in archive proposals, `record_id` (not `detail`) for stage design issues, and the
  quarter-end gap read as `late_avg - other_avg`.
- Plants that missed their own threshold: product sign-ups at 68% of deals but under 60% of pipeline value
  (raised to 84%); the overloaded and concentrated books too mild; the Brackenfold capacity target below
  capacity; a "best" industry that was the only negatively weighted one; usage spikes picked on contracts
  that had already ended; a missing uplift only weeks into year 2.
- Generator bugs: discounts nudged off approval lines landed just above them and hid the bunching plant;
  invoices on 30-day periods drifted from calendar months and produced false overbilling; a rep marked
  "leaving" was also written as an inactive CRM user; an early return skipped some Sorrelhaze plants.
- One expectation was wrong about the data: Sorrelhaze has only 4 churned customers, so its key now expects
  the ICP backtest not to pass (and it doesn't).
- The first run of renewals (25 December 2026) found two bugs in its generator, fixed there. It wrote an
  account's first recurring win as expansion when a services-only deal came first (an unknown opening under the
  method page, so retention was not assessed); and it rounded `uplift_pct` to one decimal, a precision the method
  page never sets (the key now holds the formula's value, compared within 0.005).
- The first run of lead-lifecycle found one bug in its generator, fixed there: its key matched personal email
  domains against two names instead of the thirteen its own config lists.

No mismatch above was cleared by changing a key to match the output. The one key change (item 5) follows the
wiki's definition, which the script already met.

### Key changes, 11 December 2026

The skills were aligned with the RevOps wiki (`skills/revops-complete-audit/references/wiki`, in this repo since
11 December 2026). Six checks then failed because their keys
encoded the old behaviour. Each key below contradicted a sourced wiki definition or its own description,
so it was changed in `tools/make_eval_data.py` and `evals/` was regenerated. No other key changed.

| Key | Old expectation | New expectation | Why |
|---|---|---|---|
| `corvaneth-DA-childowner` | the child account with an owner different from its parent's is an `account_hierarchy` issue | a decoy: no `account_hierarchy` issue for that account | Wiki, data model (account hierarchies): "Each child can have its own contract, renewal date, owner and opportunities" [operator]. A child buying unit with its own owner isn't a defect. |
| `pebbleward-ICP-busypoorfit`, `quillmesh-ICP-busypoorfit` | Tier 3, routing contains "qualification check" | Tier 3, routing contains "self-serve" | Wiki, lead lifecycle (fit-by-intent grid, [operator]): low fit gets "self-serve, or ignore" at any intent. Routing spec rule R06: low fit goes to "nurture or self-serve, no person". A qualification check sends the lead to a person. The key already said "not sent to an AE". |
| `brackenfold-DD-usagespike`, `quillmesh-DD-usagespike` | label contains "possible overbilling" | label contains "usage billed in arrears", and no "possible overbilling" row for those deals | The key's own text says these are "legitimate overage ..., not a billing error", but it expected the billing-error label. Wiki, billing and collections: commitments are billed upfront and usage in arrears [Snowflake, Datadog 10-Ks]. |
| `quillmesh-CPQ-ready` | status `ready` (unchanged) | status `ready` (unchanged); the data changed, not the key | The quote's usage line (Event volume) had no overage rate and no rule for unused commitment, so the CPQ correctly returned `missing_values`. Wiki, unbilled usage: load the commitment, contract rate and overage rate from the booked deal [operator]. Billing and collections: overage is invoiced "at the contract rate" [Datadog 10-K]. The generator now writes `overage_unit_price` (the line's net unit price, the rate the simulated invoices bill overage at) and `unused_commitment` ("expires at the end of each contract year") on every usage line. Both Quillmesh quotes changed; `quillmesh-CPQ-approval` still needs approval. |

`tools/check_eval_data.py` was also changed: `csv_absent` now takes `contains` as well as `where`, for the
second usage-spike check. Before these changes 225 of 232 checked findings passed on the current skills.
After them 231 of 232 pass. The remaining failure is `brackenfold-ICP-model`, which was already failing.
It passes since the row-order fix in pull request #5, so all 232 now pass.

### Key changes, 25 December 2026

Fifteen account-plays findings failed on their first run. No play, contact or hold was wrong. What changed, after
reading the output:

| Key | Old expectation | New expectation | Why |
|---|---|---|---|
| `*-AP-priority`, `*-AP-queue` | a protect play scores every signal on the account | it scores only its risks, a renewal soon and headroom | The script does this on purpose, but the method page did not say so. The page now states it. A buying signal doesn't make a save more urgent. |
| `*-AP-headroom` | seat headroom of 0 where seats can't be valued | blank | A blank says "not measured"; 0 would say "measured, none". Totals were right. |
| `brackenfold-AP-findings` | an account with hiring and an `other` signal is not "intent only" | it is | The method page says `other` signals are "listed, nothing else". |

Eight feedback-themes findings failed on their first run:

| Key | Old expectation | New expectation | Why |
|---|---|---|---|
| `*-FT-findings` (6) | an account whose plan is unknown counts as already having a shipped feature if it asked after the release | not counted when the entitlement file lists the feature | The method page could be read both ways. Not claiming what an unknown plan includes is the careful reading, and the page now says so. |
| `sorrelhaze-FT-themes`, `sorrelhaze-FT-trend` | trend "not assessed" | "not assessed: under 30 accounts in a quarter" | Same answer; the skill adds the reason. |

In Corvaneth and Pebbleward the shipped feature was then left out of the entitlement file, to test a feature known only
from its release date.

The account-plays review also found a real error the key had not checked: `plays.csv` rounded ARR of $1 million and
over to six digits (2,329,955 became `2.32996e+06`) on 48 accounts. The skill is fixed, and `*-AP-plays` now checks ARR too.

## Size

About 15.8 MB of CSV, most of it weekly snapshots and contact lists. `--only <company>` regenerates one
company; the seed is `--seed 2026`.

## Cross-skill consistency

Where two skills report the same metric on the same company, the numbers must agree or carry different,
stated definitions. `tools/check_consistency.py` runs each company's commands from its `answer_key.json`, plus
win-loss and deal-journeys on the company's pipeline files, dashboards from four of the outputs and a claim-check
pack. It does the same for the sample data. It then compares win rate, coverage, attainment, NRR and ARR,
under-approved deals, sales cycle, stage conversion, CAC payback and DSO.

```bash
python3 tools/check_consistency.py --dataset all --work /tmp/consistency --report /tmp/consistency/report.md
python3 -m unittest tools/test_check_consistency.py
```

The script lists every result in one of four classes:

- **ERROR:** the same definition gives different values (the error prints both values and files), or two
  definitions differ but the text shown with a value doesn't say which one it uses. The script exits 1.
- **WARNING:** "differs by definition", and the text with each value states its own definition.
- **OK:** the values agree within their shown precision.
- **N/A:** the skills never read the same input. Most sample-data sets come from separate generators, so they
  are separate companies.

It also checks phrases tied to one quantity, such as "signed below the approver their discount needed". If the
number in the phrase belongs to a different quantity, that is an error. The report starts with the inventory
table, which gives each skill's definition and output location, and a coverage matrix for each dataset. Outputs
go to `--work`, never into the repo. The script never reads `wiki/`.

**Result (2026-12-11, `--dataset all`): exit 0, 0 errors, 140 warnings.** The first run gave 36 errors from five
causes. The first fix corrects a dashboard count to match deal-desk. The other four change wording only. No
skill's own numbers move and no answer key changes:

- **Dashboards' deal-desk page counted unrecognised approvers as under-approved.** It ranked an approver title
  missing from `approver_rank` as 0 (Tallowfin: 10 where deal-desk says 8). It now matches deal-desk, which flags
  these as `approver_unrecognised`. The takeaway counts them separately, and the table shows the 8 again.
- **The "What's at risk" sentence said "their discount needed"** for the discount-or-terms total. It now says
  "their discount or terms needed (32 on discount, 5 on non-standard terms)".
- **Data-audit's median won cycle now names its basis:** every won deal in the file, with no window. The pipeline
  forecast and deal-journeys medians use 4 quarters (wiki `metrics/sales-cycle-length.md`).
- **The claim-check pack's win rate no longer says "over the trailing year".** It names the pipeline forecast's
  window and basis, e.g. "on deals closed 2025-Q4 to 2026-Q3 (broad, by count)" (wiki
  `metrics/opportunity-win-rate.md`).
- **The deal-journeys dashboard's win-rate tile now states its closed window.**

CAC payback no longer uses one label for two formulas. Marketing-performance shows "CAC payback (new-customer
ARR)" and the revenue dashboard shows "CAC payback (net new ARR)", both citing wiki `metrics/cac-payback-period.md`.

Every remaining warning is a definition difference. Either the text shown with each value states its definition,
or one side of the pair (such as territories' median won cycle) is never shown to a reader. The main ones:

- open vs to-go coverage
- the pipeline forecast's week-3 needed coverage vs territories' 1 / win rate
- the 4-quarter vs trailing-12-month vs all-history won cycle
- count vs value win rates
- the sample's 37 discount-or-terms vs 32 discount-only

Per-metric pair totals are unchanged from the first run, with two exceptions:

- Tallowfin under-approved goes from 12 to 9 pairs, because the 10-row table now shows 8.
- Sample under-approved goes from 10 to 9, because the text error is gone.
