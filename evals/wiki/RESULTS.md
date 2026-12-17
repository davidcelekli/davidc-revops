# Wiki correctness evals: results

Run 2026-12-17 against `revops-skills` at commit `6975d6cc`.

| Skill | Cases | Pass | Pass rate | Clean controls passed | Never-flag baseline | Always-flag baseline |
|---|---|---|---|---|---|---|
| revops-billing-collections | 5 | 5 | 100% | 1/1 | 2/5 | 2/5 |
| revops-board-deck-check | 5 | 5 | 100% | 1/1 | 2/5 | 3/5 |
| revops-call-notes-to-crm | 6 | 6 | 100% | 1/1 | 3/6 | 3/6 |
| revops-contract-extract | 5 | 5 | 100% | 1/1 | 1/5 | 2/5 |
| revops-cpq | 5 | 5 | 100% | 1/1 | 1/5 | 4/5 |
| revops-crm-data-audit | 5 | 4 | 80% | 1/1 | 3/5 | 2/5 |
| revops-dashboards | 4 | 4 | 100% | 1/1 | 1/4 | 1/4 |
| revops-deal-desk | 5 | 5 | 100% | 1/1 | 3/5 | 2/5 |
| revops-icp-scoring | 6 | 6 | 100% | 1/1 | 2/6 | 2/6 |
| revops-lead-lifecycle | 6 | 6 | 100% | 1/1 | 1/6 | 4/6 |
| revops-marketing-performance | 5 | 5 | 100% | 1/1 | 1/5 | 2/5 |
| revops-onboarding-support | 6 | 6 | 100% | 1/1 | 2/6 | 3/6 |
| revops-pipeline-health-forecast | 6 | 6 | 100% | 1/1 | 1/6 | 0/6 |
| revops-quota-capacity | 5 | 5 | 100% | 1/1 | 1/5 | 3/5 |
| revops-renewals | 6 | 6 | 100% | 1/1 | 1/6 | 3/6 |
| revops-stage-conversion | 5 | 5 | 100% | 1/1 | 2/5 | 2/5 |
| revops-territories | 6 | 6 | 100% | 1/1 | 2/6 | 2/6 |
| **all** | 91 | 90 | 99% | | 29/91 | 40/91 |

## Cases

| Case | Skill | Kind | Gap-report P0 | Result | Evidence |
|---|---|---|---|---|---|
| BC-01-overdue-not-chased-no-owner | billing-collections | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*I-102)(?=[^\n]*owner)[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*I-101)(?=[^\n]*chase)[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*I-103)(?=[^\n]*(chase/owner))[^\n]*$/ no match |
| BC-02-unbilled-overage-month | billing-collections | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*C-200)(?=[^\n]*2026-09)[^\n]*$/ matched 1x / ok /57\.1\d?\s?%/ matched 1x |
| BC-03-lens-hybrid-arrears-overage | billing-collections | lens |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*C-200)(?=[^\n]*(unbilled/underbill/overbill))[^\n]*$/ no match / ok /(?m)^(?=[^\n]*overbill)[^\n]*$/ no match |
| BC-04-lens-seat-missing-quarter | billing-collections | lens |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*C-400)(?=[^\n]*(schedule/underbill/missing))[^\n]*$/ matched 1x / ok 0 matching rows in findings.csv |
| BC-05-clean-control | billing-collections | control |  | PASS | ok exit 0 / ok 0 matching rows in findings.csv |
| CC-01-nrr-quarterly-vs-annual-target | board-deck-check | target | yes | PASS | ok exit 0 / ok verdict = PARTIAL |
| CC-02-nrr-matching-windows | board-deck-check | lens |  | PASS | ok verdict = TRUE / ok verdict = TRUE |
| CC-03-clean-true-claim | board-deck-check | control |  | PASS | ok exit 0 / ok verdict = TRUE / ok counts.FALSE = 0 |
| CC-04-wrong-grr | board-deck-check | target |  | PASS | ok verdict = FALSE |
| CC-05-arr-two-definitions | board-deck-check | target |  | PASS | ok /ARR[^\n]{0,160}1\.26M[^\n]{0,160}1\.2M\b/ARR[^\n]{0,160}1\.2M\b[^\n]{0,160}1\.26M/ matched 1x |
| CN-01-monthly-amount-not-yearly | call-notes-to-crm | target | yes | PASS | ok exit 0 / ok 0 matching rows in recommendations.csv |
| CN-02-one-time-fee-not-amount | call-notes-to-crm | target | yes | PASS | ok exit 0 / ok 0 matching rows in recommendations.csv |
| CN-03-stage-skip-needs-check | call-notes-to-crm | target | yes | PASS | ok 0 matching rows in recommendations.csv / ok 1 matching rows in recommendations.csv: {'call': '03-quarrystone', 'record_id': 'OPP-2003', 'account': 'Quarrystone Foods', 'field': 'stage', 'crm_field': 'Stage', 'current': 'Disc |
| CN-04-stage-backward-needs-check | call-notes-to-crm | target | yes | PASS | ok 0 matching rows in recommendations.csv / ok 1 matching rows in recommendations.csv: {'call': '04-wrenfield', 'record_id': 'OPP-2004', 'account': 'Wrenfield Labs', 'field': 'stage', 'crm_field': 'Stage', 'current': 'Negotiati |
| CN-05-clean-annual-amount-next-stage | call-notes-to-crm | control |  | PASS | ok recommended = 60000 / ok status = Update / ok status = Update |
| CN-06-closed-won-held-back | call-notes-to-crm | target |  | PASS | ok 0 matching rows in recommendations.csv / ok 1 matching rows in recommendations.csv: {'call': '06-brindle', 'record_id': 'OPP-2006', 'account': 'Brindle Analytics', 'field': 'amount', 'crm_field': 'Amount (ARR)', 'current': ' |
| CQ-01-special-terms-need-approval | cpq | target | yes | PASS | ok status = needs_approval / ok approvals_pending = [{'year': 'all', 'sku': 'special_term:bc8e3779a3a1', 'discount_percent': '0', 'shown_percent': '0.00', 'max_percent': '0', 'rule': 'special terms need approval' |
| CQ-02-custom-line-needs-approval | cpq | target | yes | PASS | ok status = needs_approval / ok approvals_pending = [{'year': 'Year 1', 'sku': 'CUSTOM-ERP', 'discount_percent': '0', 'shown_percent': '0.00', 'max_percent': '0', 'rule': 'custom lines need approval', 'basis': 'c |
| CQ-03-discount-over-band | cpq | target |  | PASS | ok status = needs_approval / ok approvals_pending[sku=LP-1].max_percent = 20 / ok approvals_pending[sku=FM-2].max_percent = 20 |
| CQ-04-clean-quote-ready | cpq | control |  | PASS | ok status = ready / ok approvals_pending = [] |
| CQ-05-per-product-limit | cpq | lens |  | PASS | ok status = needs_approval / ok approvals_pending[sku=IM-4].sku = IM-4 / ok approvals_pending[sku=LP-1] absent |
| DA-01-clean-control | crm-data-audit | control |  | PASS | ok exit 0 / ok 0 matching rows in issues.csv |
| DA-02-child-own-owner | crm-data-audit | target | yes | PASS | ok exit 0 / ok 0 matching rows in issues.csv / ok /update (the )?child (account )?owners/ no match |
| DA-03-duplicate-domain | crm-data-audit | target |  | PASS | ok exit 0 / ok 2 matching rows in issues.csv: {'record_id': 'A009', 'object': 'account', 'check': 'duplicate_account', 'dimension': 'uniqueness', 'severity': 'high', 'amount_at_risk': '4; {'record_id': 'A002', 'object': 'account', 'check': 'duplicate_account', 'dimension': 'uniqueness', 'severity':  |
| DA-04-plg-unlinked-signups | crm-data-audit | lens |  | **FAIL** | ok exit 0 / FAIL 8 matching rows in issues.csv: {'record_id': 'S001', 'object': 'contact', 'check': 'orphan', 'dimension': 'integrity', 'severity': 'medium', 'amount_at_risk': '0.0'}; {'record_id': 'S001', 'object': 'contact', 'check': 'orphan', 'dimension': 'integrity', 'severity': 'medium', 'amoun |
| DA-05-open-deal-inactive-owner | crm-data-audit | target |  | PASS | ok exit 0 / ok 1 matching rows in issues.csv: {'record_id': 'O004', 'object': 'opportunity', 'check': 'orphan', 'dimension': 'integrity', 'severity': 'high', 'amount_at_risk': '22000.0'} |
| DB-01-nrr-window-quarterly | dashboards | target | yes | PASS | ok exit 0 / ok /NRR[^%<]{0,80}110(\.0)?\s*%/ matched 2x / ok /NRR[^<]{0,120}(trailing/12[- ]month/twelve[- ]month/four quarters/4 quarters/last 4)/ matched 5x |
| DB-02-nrr-window-monthly | dashboards | lens | yes | PASS | ok /NRR[^%<]{0,80}109\.6\s*%/ matched 2x |
| DB-03-bridge-not-footing | dashboards | target |  | PASS | ok /2026-Q3[^<]{0,40}(reconcile/add up/foot)/ matched 1x |
| DB-04-clean-bridge | dashboards | control |  | PASS | ok exit 0 / ok /(reconcile/doesn.t add up/does not add up)/ no match |
| DD-01-hybrid-overage-not-overbilling | deal-desk | target | yes | PASS | ok exit 0 / ok 0 matching rows in reconciliation_exceptions.csv |
| DD-02-seat-extra-invoices-are-overbilling | deal-desk | lens |  | PASS | ok 1 matching rows in reconciliation_exceptions.csv: {'deal_id': 'S1', 'account': 'Larkspur Metrics', 'check': 'year 1 overbilled', 'label': 'possible overbilling (customer risk)', 'amount_at_s |
| DD-03-one-time-fee-out-of-arr | deal-desk | target |  | PASS | ok 0 matching rows in reconciliation_exceptions.csv / ok net_annual = 48000.0 |
| DD-04-approval-bands-and-free-months | deal-desk | target |  | PASS | ok 1 matching rows in deal_checks.csv: {'deal_id': 'A1', 'account': 'Ostrava Ledger', 'rep': 'R01', 'close_date': '2026-06-01', 'list_annual': '120000.0', 'net_annual': '90000.0'} / ok 1 matching rows in deal_checks.csv: {'deal_id': 'A2', 'account': 'Brindle Payroll', 'rep': 'R01', 'close_date': '20 |
| DD-05-clean-control | deal-desk | control |  | PASS | ok exit 0 / ok 0 matching rows in reconciliation_exceptions.csv / ok 0 matching rows in deal_checks.csv |
| DJ-01-type-mix-confound | stage-conversion | target | yes | PASS | ok exit 0 / ok 0 matching rows in engagement_vs_outcome.csv |
| DJ-02-duplicate-unqualified-excluded | stage-conversion | target | yes | PASS | ok exit 0 / ok conversion = 0.714 / ok win_rate = 0.429 |
| DJ-03-clean-control | stage-conversion | control |  | PASS | ok exit 0 / ok 0 matching rows in stalled_open_deals.csv / ok 0 matching rows in stalled_open_deals.csv / ok 0 matching rows in engagement_vs_outcome.csv / ok /single[- ]thread\w*.{0,80}OPP-01[3-6]/ no match |
| DJ-04-single-threaded-late | stage-conversion | target |  | PASS | ok exit 0 / ok /OPP-ST1.{0,400}(single[- ]thread/one (engaged )?contact/no decision[- ]maker)/(single[- ]thread/no decision[- ]maker).{0,400}OPP-ST1/ matched 1x |
| DJ-05-lens-expansion-vs-new | stage-conversion | lens |  | PASS | ok exit 0 / ok win_rate = 0.7 / ok win_rate = 0.2 / ok 1 matching rows in conversion_by_type.csv: {'group_by': 'type', 'group': 'Expansion', 'order': '1', 'stage': 'Discovery', 'next_stage': 'Proposal', 'reached': '30'} |
| DX-01-notice-in-months | contract-extract | target | yes | PASS | ok fields[name=notice_period].status = found / ok fields[name=notice_period].value = 3 |
| DX-02-escalator-is-not-a-cap | contract-extract | target | yes | PASS | ok exit 0 / ok fields[name=price_uplift_cap].value missing or empty, so not ['7', '7.0'] |
| DX-03-cap-is-a-cap | contract-extract | lens |  | PASS | ok fields[name=price_uplift_cap].value = 4 |
| DX-04-clean-order-form | contract-extract | control |  | PASS | ok fields[name=non_standard_clauses].status = not found / ok fields[name=notice_period].value = 60 / ok fields[name=price_uplift_cap].value = 5 |
| DX-05-termination-for-convenience | contract-extract | target |  | PASS | ok fields[name=non_standard_clauses].status = found / ok fields[name=non_standard_clauses] = {'name': 'non_standard_clauses', 'type': 'clause', 'status': 'found', 'candidates': 2, 'matches': [{'value': 'special terms', 'display': 'special terms', 'page' |
| IC-01-intent-low-fit-not-routed | icp-scoring | target | yes | PASS | ok tier = Tier 3 / ok suggested_routing = self-serve or deprioritise |
| IC-02-owned-account-to-owner | icp-scoring | target | yes | PASS | ok tier = Tier 1 / ok suggested_routing = opportunity owner: Avery Stone / ok suggested_routing = account owner: Avery Stone (AE) / ok 0 matching rows in scored_prospects.csv |
| IC-03-plg-usage-fit-to-sales | icp-scoring | lens |  | PASS | ok tier = Tier 1 / ok suggested_routing = AE now |
| IC-04-intent-high-fit-tiebreak-only | icp-scoring | lens | yes | PASS | ok tier = Tier 1 / ok suggested_routing = SDR outbound |
| IC-05-free-mail-review-queue | icp-scoring | target |  | PASS | ok tier = Check record / ok suggested_routing = check the record: free-mail domain, find the company's own domain |
| IC-06-clean-unowned-fit | icp-scoring | control |  | PASS | ok tier = Tier 1 / ok excluded_because =  / ok fit_flag =  / ok suggested_routing = SDR outbound |
| LL-01-automated-send-not-a-touch | lead-lifecycle | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*LD-H01)(?=[^\n]*(touch/sla/breach))[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*LD-H02)(?=[^\n]*(touch/sla/breach))[^\n]*$/ no match |
| LL-02-queue-and-departed-owner-unassigned | lead-lifecycle | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*LD-U01)(?=[^\n]*unassign)[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*LD-U02)(?=[^\n]*unassign)[^\n]*$/ matched 1x |
| LL-03-customer-expansion-lead-to-sdr | lead-lifecycle | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*LD-O01)(?=[^\n]*high)[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*LD-O02)(?=[^\n]*(owned/misrout/account))[^\n]*$/ no match |
| LL-04-lens-plg-signups-to-reps | lead-lifecycle | lens |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*LD-P01)(?=[^\n]*LD-P04)[^\n]*$/ matched 1x |
| LL-05-mql-acceptance-open-window-excluded | lead-lifecycle | target |  | PASS | ok exit 0 / ok /\b60(\.0)?\s?%/ matched 2x / ok /(?m)^(?=[^\n]*accept)[^\n]*$/ matched 1x |
| LL-06-clean-control | lead-lifecycle | control |  | PASS | ok exit 0 / ok 0 matching rows in findings.csv |
| MP-01-sourced-by-changed-after-creation | marketing-performance | target |  | PASS | ok exit 0 / ok findings = [{'id': 'credit-changed-after-creation', 'severity': 'high', 'check': 'Pipeline credit recorded once', 'metric': 'sourced-by changed after creation', 'definitio / ok findings = [{'id': 'credit-changed-after-creation', 'severity': 'high', 'check': 'Pipeline credit recorded o |
| MP-02-sourced-share-renewals-out | marketing-performance | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*marketing)(?=[^\n]*\b(40(\.0+)?/0\.40?)\b)[^\n]*$/ matched 1x |
| MP-03-lens-payback-by-segment | marketing-performance | lens |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*smb)(?=[^\n]*\b17(\.0+)?\b)[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*enterprise)(?=[^\n]*\b20(\.0+)?\b)[^\n]*$/ matched 1x / ok findings = [{'id': 'payback-over-target:smb', 'severity': 'high', 'check': 'CAC payback (new-customer ARR) by segment', 'metric': 'CAC payback ( |
| MP-04-channels-on-quality-not-volume | marketing-performance | target |  | PASS | ok exit 0 / ok rank = 3 / ok rank = 1 |
| MP-05-clean-control | marketing-performance | control |  | PASS | ok exit 0 / ok findings = [] / ok findings = [] |
| OS-01-won-without-provisioning | onboarding-support | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*D-501)(?=[^\n]*provision)[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*D-502)(?=[^\n]*provision)[^\n]*$/ no match |
| OS-02-auto-ack-not-first-response | onboarding-support | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*T-101)[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*T-102)[^\n]*$/ no match |
| OS-03-ai-automation-rate | onboarding-support | target |  | PASS | ok exit 0 / ok /37\.5\s?%/ matched 1x |
| OS-04-onboarding-without-success-criteria | onboarding-support | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*D-611)[^\n]*$/ matched 1x / ok /(?m)^(?=[^\n]*D-610)[^\n]*$/ no match |
| OS-05-lens-weekday-clock | onboarding-support | lens |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*T-501)[^\n]*$/ no match / ok /(?m)^(?=[^\n]*T-502)[^\n]*$/ matched 1x |
| OS-06-clean-control | onboarding-support | control |  | PASS | ok exit 0 / ok 0 matching rows in findings.csv |
| PF-01-duplicate-unqualified-excluded | pipeline-health-forecast | target | yes | PASS | ok exit 0 / ok win_rate.narrow = 0.5 / ok win_rate.lost = 6 / ok coverage.current.open_pipeline = 200000.0 |
| PF-02-no-decision-stays-lost | pipeline-health-forecast | lens |  | PASS | ok exit 0 / ok win_rate.narrow = 0.5 / ok win_rate.broad = 0.4 |
| PF-03-accuracy-from-week3-call | pipeline-health-forecast | target | yes | PASS | ok exit 0 / ok accuracy.reps[owner=R01].accuracy = 0.5 / ok accuracy.reps[owner=R01].bias = 0.5 |
| PF-04-to-go-coverage | pipeline-health-forecast | target |  | PASS | ok exit 0 / ok coverage.current.to_go = 1.5 / ok coverage.current.open_pipeline = 900000.0 |
| PF-05-required-coverage-from-history | pipeline-health-forecast | target |  | PASS | ok exit 0 / ok coverage.target_coverage = 2.0 |
| PF-06-clean-control | pipeline-health-forecast | control |  | PASS | ok exit 0 / ok 0 matching rows in deal_risks.csv |
| QC-01-ramping-rep-out-of-attainment | quota-capacity | target |  | PASS | ok exit 0 / ok included = False / ok /\b105(\.0)?\s?%/ matched 1x |
| QC-02-lens-quota-to-ote-by-segment | quota-capacity | lens |  | PASS | ok exit 0 / ok findings = [{'id': 'QC-OTE-1', 'area': 'pay', 'severity': 'medium', 'finding': 'E01 (Enterprise) quota is 3.0x OTE, below band 4-5x', 'metric': 'quota-to-OTE ratio', 'defi / ok findings = [{'id': 'QC-OTE-1', 'area': 'pay', 'severity': 'medium', 'finding': 'E01 (Enterprise) quota is 3. |
| QC-03-comp-pays-automatic-renewals | quota-capacity | target |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*auto)(?=[^\n]*flag)[^\n]*$/ matched 1x |
| QC-04-lens-plg-self-serve-rule-missing | quota-capacity | lens |  | PASS | ok exit 0 / ok /(?m)^(?=[^\n]*self)(?=[^\n]*(flag/review))[^\n]*$/ matched 1x |
| QC-05-clean-control | quota-capacity | control |  | PASS | ok exit 0 / ok findings = [{'id': 'QC-COMP-deal_cap', 'area': 'pay', 'severity': 'review', 'finding': 'AE has accelerators and no cap on credit from one large deal', 'metric': 'single-de / ok findings = [{'id': 'QC-COMP-deal_cap', 'area': 'pay', 'severity': 'review', 'finding': 'AE has accelerators  |
| RN-01-notice-missing-100d | renewals | target | yes | PASS | ok exit 0 / ok traps.count_by_hand = ['N-101'] |
| RN-02-health-lift-one | renewals | target | yes | PASS | ok exit 0 / ok health.backtest.status = tested: small sample / ok /\blift\b/no better than/does not separate/doesn't separate/not separat/tells (you )?nothing/ matched 2x |
| RN-03-missed-notice-window | renewals | target |  | PASS | ok missed_notice_windows = ['M-301'] / ok traps.missed_window = ['M-301'] |
| RN-04-notice-in-months | renewals | target |  | PASS | ok notice_deadline = 2026-12-31 |
| RN-05-nrr-trailing-12m | renewals | lens |  | PASS | ok /\b111\.7\b/ matched 2x / ok /\b98\.3\b/ matched 6x / ok /111\.7\s*%/ matched 1x |
| RN-06-clean-book | renewals | control |  | PASS | ok exit 0 / ok missed_notice_windows = [] / ok traps.missed_window = [] / ok traps.deadline_close = [] / ok traps.count_by_hand = [] / ok at_risk = [] |
| TR-01-ramping-rep-attainment | territories | target | yes | PASS | ok exit 0 / ok capacity.trailing_attainment.R04 absent / ok capacity.attainment = 1.0 |
| TR-02-capacity-roles | territories | target | yes | PASS | ok exit 0 / ok capacity.capacity = 3000000.0 |
| TR-03-lens-coverage-high-conversion | territories | lens | yes | PASS | ok exit 0 / ok 0 matching rows in balance_scorecard.csv / ok /review pipeline generation/ no match |
| TR-04-lens-coverage-low-conversion | territories | lens | yes | PASS | ok exit 0 / ok pipeline_coverage = low |
| TR-05-clean-balanced | territories | control |  | PASS | ok exit 0 / ok 0 matching rows in balance_scorecard.csv / ok 0 matching rows in moves.csv / ok 0 matching rows in balance_scorecard.csv |
| TR-06-overloaded-book | territories | target |  | PASS | ok exit 0 / ok in_band = no / ok 2 matching rows in moves.csv: {'action': 'move', 'type': 'balance', 'account_id': 'T029', 'account_name': 'Talvale Manufacturing 29', 'company_id': 'T029', 'from_rep': 'R; {'action': 'move', 'type': 'balance', 'account_id': 'T030', 'account_name': 'Quenholt Healthcar |

## Mutants (a deliberately broken skill must fail its case)

| Mutant | Case | Rule disabled | Case on this checkout | Mutant result |
|---|---|---|---|---|
| BC-m1 | BC-01-overdue-not-chased-no-owner | overdue invoices with no chase are no longer reported | pass | killed (case fails) |
| CC-m1 | CC-04-wrong-grr | a recomputed value that differs is reported TRUE instead of FALSE | pass | killed (case fails) |
| CN-m1 | CN-06-closed-won-held-back | closed-record hold removed (won/lost records changed from a call) | pass | killed (case fails) |
| CN-m2 | CN-05-clean-annual-amount-next-stage | 'move to <stage>' sentences no longer read as a stage change (repaired after the call-notes fix rewrote the original line) | pass | killed (case fails) |
| CQ-m1 | CQ-03-discount-over-band | discount limit disabled for catalogue lines (a discount over the rep's band no longer needs approval) | pass | killed (case fails) |
| DA-m1 | DA-05-open-deal-inactive-owner | records owned by an inactive user are no longer reported | pass | killed (case fails) |
| DB-m1 | DB-03-bridge-not-footing | bridge reconciliation warning disabled | pass | killed (case fails) |
| DB-m2 | DB-04-clean-bridge | over-flagging: every period warned as not reconciling | pass | killed (case fails) |
| DD-m1 | DD-02-seat-extra-invoices-are-overbilling | year-level overbilling check disabled (billing above the booked year is never reported) | pass | killed (case fails) |
| DD-m2 | DD-04-approval-bands-and-free-months | required approver rank ignored (any or no approver satisfies the discount band) | pass | killed (case fails) |
| DJ-m1 | DJ-05-lens-expansion-vs-new | conversion and win rate are no longer reported by deal type | pass | killed (case fails) |
| DX-m1 | DX-05-termination-for-convenience | termination for convenience removed from the non-standard clause phrases | pass | killed (case fails) |
| IC-m1 | IC-05-free-mail-review-queue | free-mail domain check removed from tiering (personal-email sign-ups are tiered and routed like companies) | pass | killed (case fails) |
| IC-m2 | IC-03-plg-usage-fit-to-sales | high fit x high engagement no longer routed to a seller | pass | killed (case fails) |
| LL-m1 | LL-01-automated-send-not-a-touch | an automated send counts as a first touch | pass | killed (case fails) |
| MP-m1 | MP-01-sourced-by-changed-after-creation | sourced-by changes after creation are no longer reported | pass | killed (case fails) |
| OS-m1 | OS-02-auto-ack-not-first-response | the first reply of any kind (an automatic acknowledgement included) stops the first-response clock | pass | killed (case fails) |
| PF-m1 | PF-02-no-decision-stays-lost | no-decision losses are no longer recognised, so the broad win rate is lost | pass | killed (case fails) |
| PF-m2 | PF-06-clean-control | every open deal is flagged as having no next step (over-flagging) | pass | killed (case fails) |
| QC-m1 | QC-01-ramping-rep-out-of-attainment | reps still ramping when the window opens are kept in the attainment base | pass | killed (case fails) |
| RN-m1 | RN-03-missed-notice-window | missed notice windows never listed (deadline-passed test disabled) | pass | killed (case fails) |
| RN-m2 | RN-06-clean-book | over-flagging: trap window widened from 30 to 400 days, so far-off renewals read as deadline traps | pass | killed (case fails) |
| TR-m1 | TR-06-overloaded-book | the +/-15% potential balance band is widened to +/-1000%, so no book is ever out of balance | pass | killed (case fails) |
