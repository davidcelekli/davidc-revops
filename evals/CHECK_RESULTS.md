# Eval check results

Written by `tools/check_eval_data.py`. Each planted finding from the answer keys, and whether the skill's own output shows it. Failures are reported as they are; the answer keys are not edited to match.

## Brackenfold Freight (`brackenfold`)

| Skill run | Exit |
|---|---|
| revops-pipeline-health-forecast | 0 |
| revops-crm-data-audit | 0 |
| revops-icp-scoring | 0 |
| revops-deal-desk | 0 |
| revops-territories | 0 |
| revops-win-loss | 0 |
| revops-stage-conversion | 0 |
| revops-quota-capacity | 0 |
| revops-account-plays | 0 |
| revops-feedback-themes | 0 |
| revops-dashboards | 0 |
| revops-partner-deals | 0 |
| revops-deal-inspection | 0 |
| revops-billing-collections | 0 |
| revops-renewals | 0 |

| Finding | Skill | Result | Evidence |
|---|---|---|---|
| `brackenfold-PF-stalled` | revops-pipeline-health-forecast | PASS | 4/4 found in pipeline/deal_risks.csv / 4/4 found in pipeline/deal_risks.csv |
| `brackenfold-DA-stale` | revops-crm-data-audit | PASS | 4/4 found in data-audit/issues.csv |
| `brackenfold-PF-pushed` | revops-pipeline-health-forecast | PASS | 4/4 found in pipeline/deal_risks.csv / 4/4 found in pipeline/deal_risks.csv |
| `brackenfold-DA-pushes` | revops-crm-data-audit | PASS | 4/4 found in data-audit/issues.csv |
| `brackenfold-DA-dupdomain` | revops-crm-data-audit | PASS | 4/4 pairs grouped |
| `brackenfold-DA-hiergap` | revops-crm-data-audit | PASS | 2/2 found in data-audit/issues.csv / not in any merge group |
| `brackenfold-DA-invalid_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `brackenfold-DA-role_mailbox` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `brackenfold-DA-junk_record` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `brackenfold-DA-email_domain_mismatch` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `brackenfold-DA-bounced_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `brackenfold-DA-orphan` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `brackenfold-DA-inactivecontact` | revops-crm-data-audit | PASS | 1/1 found in data-audit/archive_proposals.csv |
| `brackenfold-DA-dupcontact` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `brackenfold-ICP-pql` | revops-icp-scoring | PASS | 5/5 found in icp/scored_prospects.csv / 5/5 found in icp/scored_prospects.csv |
| `brackenfold-ICP-thin` | revops-icp-scoring | PASS | 4/4 found in icp/scored_prospects.csv |
| `brackenfold-ICP-model` | revops-icp-scoring | PASS | backtest.passed = true |
| `brackenfold-DD-recon-noinvoice` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `brackenfold-DD-recon-latestart` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `brackenfold-DD-recon-missinguplift` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `brackenfold-DD-recon-overbill` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `brackenfold-DD-usagespike` | revops-deal-desk | PASS | 3/3 found in deal-desk/reconciliation_exceptions.csv / none present |
| `brackenfold-TR-overloaded` | revops-territories | PASS | 1/1 found in territories/balance_scorecard.csv / 1/1 found in territories/moves.csv |
| `brackenfold-TR-ramping` | revops-territories | PASS | 1/1 found in territories/balance_scorecard.csv |
| `brackenfold-TR-concentrated` | revops-territories | PASS | 1/1 found in territories/balance_scorecard.csv |
| `brackenfold-TR-subsidiaries` | revops-territories | PASS | 4/4 found in territories/moves.csv |
| `brackenfold-TR-locks` | revops-territories | PASS | none present |
| `brackenfold-TR-duprow` | revops-territories | PASS | data.duplicate_domains = 1 / data.owner_conflicts = [{"kind": "same domain", "ids": ["A0060", "B0060"], "owners": ["Hollis Falridge", "Yeso Stavford"], "kept": "Hollis Falridge"}] |
| `brackenfold-TR-leaver` | revops-territories | PASS | rules_of_engagement.leaving_reps = ["Fenn Mabbhurst"] |
| `brackenfold-TR-segment` | revops-territories | PASS | 6 rows match |
| `brackenfold-TR-capacity` | revops-territories | PASS | capacity.gap = 2255195.0 |
| `brackenfold-PF-overcall` | revops-pipeline-health-forecast | PASS | verdict = ["over-optimistic"] |
| `brackenfold-DB-pipeline` | revops-dashboards | PASS | revops-dashboards exit code 0 / dashboard/dashboard.html written |
| `brackenfold-PF-dates` | revops-pipeline-health-forecast | PASS | parse_failures = {} |
| `brackenfold-DA-decimalcomma` | revops-crm-data-audit | PASS | 0 'unreadable_value' rows mention amount |
| `brackenfold-DD-onetimefee` | revops-deal-desk | PASS | none present |
| `brackenfold-WL-winrate` | revops-win-loss | PASS | all/all: won 178, lost 223, no_decision 41 |
| `brackenfold-WL-competitors` | revops-win-loss | PASS | Lastmijl: won 0, lost 21, no_decision 0 / Routebarrow: won 0, lost 16, no_decision 0 |
| `brackenfold-WL-stagelost` | revops-win-loss | PASS | all/all/Discovery: lost 97, no_decision 22 / all/all/Qualified: lost 49, no_decision 10 / all/all/Pilot: lost 31, no_decision 3 / all/all/Proposal: lost 26, no_decision 4 / all/all/Negotiation: lost 20, no_decision 2 |
| `brackenfold-SC-funnel` | revops-stage-conversion | PASS | overall/Discovery: reached 442, won 178, advanced 323 / overall/Qualified: reached 323, won 178, advanced 264 / overall/Pilot: reached 264, won 178, advanced 230 / overall/Proposal: reached 230, won 178, advanced 200 / overall/Negotiation: reached 200, won 178 |
| `brackenfold-SC-stalled` | revops-stage-conversion | PASS | 4/4 found in stage-conversion/stalled_open_deals.csv |
| `brackenfold-QC-attainment` | revops-quota-capacity | PASS | Tove Lornstead: credited 1086100, attainment 1.3576 / Fia Wyndwick: credited 1755400, attainment 2.1942 / Yara Ulvford: credited 1453000, attainment 1.8162 / Vida Orrinwick: credited 1596600, attainment 1.9957 / Liro Nylden: credited 1578300, attainment 1.9729 / Fenn Mabbhurst: credited 1859000, attainment 2.3237 / Ulla Quenridge: credited 979500, attainment 1.2244 / Sefa Ashworth: credited 124720 |
| `brackenfold-AP-plays` | revops-account-plays | PASS | 1140 values in 570 rows of account-plays/plays.csv match |
| `brackenfold-AP-priority` | revops-account-plays | PASS | 1710 values in 570 rows of account-plays/plays.csv match |
| `brackenfold-AP-queue` | revops-account-plays | PASS | 570 values in 570 rows of account-plays/plays.csv match |
| `brackenfold-AP-contacts` | revops-account-plays | PASS | 570 values in 570 rows of account-plays/plays.csv match |
| `brackenfold-AP-headroom` | revops-account-plays | PASS | 2280 values in 570 rows of account-plays/headroom.csv match |
| `brackenfold-AP-held` | revops-account-plays | PASS | 128 values in 128 rows of account-plays/held.csv match |
| `brackenfold-AP-capacity` | revops-account-plays | PASS | Fenn Mabbhurst/: accounts 28, customers 11, plays 5, this_week 5, deferred 0, median_customer_arr 94452 / Fia Wyndwick/: accounts 34, customers 18, plays 8, this_week 8, deferred 0, median_customer_arr 105915.5 / Hollis Falridge/above range: accounts 40, customers 13, plays 4, this_week 4, deferred 0, median_customer_arr 590693 / Jem Ivelmore/above range: accounts 40, customers 17, plays 8, this_w |
| `brackenfold-AP-holdout` | revops-account-plays | PASS | none present / Fenn Mabbhurst/control: 1 rows, expected 1 / Fenn Mabbhurst/treatment: 1 rows, expected 1 / Fia Wyndwick/control: 3 rows, expected 3 / Fia Wyndwick/treatment: 3 rows, expected 3 / Hollis Falridge/control: 1 rows, expected 1 / Hollis Falridge/treatment: 2 rows, expected 2 / Jem Ivelmore/control: 2 rows, expected 2 / Jem Ivelmore/treatment: 2 rows, expected 2 / Liro Nylden/control: 2  |
| `brackenfold-AP-findings` | revops-account-plays | PASS | value = [42] / value = [7] / value = [24] / value = [63] / value = [33] / value = [31] / value = [51] / value = [118] |
| `brackenfold-AP-edges` | revops-account-plays | PASS | 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found  |
| `brackenfold-FT-themes` | revops-feedback-themes | PASS | 60 values in 5 rows of feedback-themes/themes.csv match |
| `brackenfold-FT-accounts` | revops-feedback-themes | PASS | 1053 values in 356 rows of feedback-themes/theme_accounts.csv match |
| `brackenfold-FT-trend` | revops-feedback-themes | PASS | 25 values in 5 rows of feedback-themes/trend.csv match |
| `brackenfold-FT-links` | revops-feedback-themes | PASS | 735 values in 245 rows of feedback-themes/connections.csv match |
| `brackenfold-FT-unmatched` | revops-feedback-themes | PASS | 0 values in 143 rows of feedback-themes/unmatched.csv match / items_after_duplicates = 654 |
| `brackenfold-FT-findings` | revops-feedback-themes | PASS | findings: FT-1-2, FT-1-3, FT-1-4, FT-1-5, FT-3-1, FT-4-1, FT-4-2, FT-5-1, FT-6-1, FT-6-2, FT-SEC-1 / value = [1] / value = [1] / value = [1] / value = [5] / value = [53602495.53] / value = [79] / value = [94] / value = [2] / value = [7] / value = [46514676.08] / value = [1] / metrics.feedback_match_rate = 0.7813 / metrics.feature_gate_share = 0.3798 |
| `brackenfold-PD-findings` | revops-partner-deals | PASS | findings: PD-CON-1, PD-CON-2, PD-CON-3, PD-CRD-1, PD-CRD-2, PD-DSC-1, PD-DSC-2, PD-DSC-3, PD-EXP-1, PD-EXP-2, PD-EXP-3, PD-INC-1, PD-MKT-1, PD-MKT-2, PD-REC-1, PD-REC-2, PD-REC-3, PD-SLA-1, PD-SLA-2, PD-TND-1 / value = [1] / evidence = [["REG-0192"]] / value = [1] / evidence = [["OP00731"]] / value = [21] / evidence = [["REG-0020", "REG-0032", "REG-0039", "REG-0040", "REG-0041", "REG-0065", "REG-0 |
| `brackenfold-PD-registrations` | revops-partner-deals | FAIL | 986 values in 198 rows of partner-deals/registrations.csv; 3 wrong: REG-0192 business_days_to_decision '1', expected ''; REG-0196 business_days_to_decision '3', expected ''; REG-0197 business_days_to_decision '2', expected '' |
| `brackenfold-PD-opportunities` | revops-partner-deals | PASS | 1194 values in 597 rows of partner-deals/credit_checks.csv match |
| `brackenfold-PD-metrics` | revops-partner-deals | PASS | metrics.partner_credit_coverage.won_partner_deals = 57 / metrics.partner_credit_coverage.backed = 52 / metrics.partner_credit_coverage.share = 0.9123 / metrics.partner_credit_coverage.value_share = 0.9796 / metrics.sourced_pipeline_share.recorded = 0.2916 / metrics.registration_conflict_rate.approved = 194 / metrics.registration_conflict_rate.in_conflict = 22 / metrics.registration_conflict_rate.s |
| `brackenfold-PD-stray` | revops-partner-deals | PASS | booking with no opportunity: 1 rows, expected 1 |
| `brackenfold-DI-findings` | revops-deal-inspection | PASS | findings: DI-CAT-1, DI-EVD-1, DI-NXT-1, DI-PSH-1, DI-REC-1, DI-REC-2, DI-SGN-1, DI-STG-1, DI-STL-1, DI-THR-1, DI-VRB-1, DI-WON-1 / value = [2] / value = [1] / value = [6] / value = [3] / value = [12] / value = [2] / value = [2] / value = [1] / value = [2] / value = [1.0] |
| `brackenfold-DI-deals` | revops-deal-inspection | PASS | 587 values in 64 rows of deal-inspection/deals.csv match |
| `brackenfold-DI-commit` | revops-deal-inspection | PASS | 12/12 found in deal-inspection/deals.csv / none present |
| `brackenfold-DI-quiet` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present |
| `brackenfold-DI-thread` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present |
| `brackenfold-DI-dates` | revops-deal-inspection | PASS | 6/6 found in deal-inspection/deals.csv / none present / none present / 1/1 found in deal-inspection/deals.csv / none present |
| `brackenfold-DI-evidence` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present / 20/20 found in deal-inspection/deals.csv / none present |
| `brackenfold-DI-verbal` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `brackenfold-DI-won` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present / none present |
| `brackenfold-DI-bridge` | revops-deal-inspection | PASS | reconciliation.balanced = true / 20 values in 10 rows of deal-inspection/reconciliation.csv match / 3/3 found in deal-inspection/deals.csv / none present |
| `brackenfold-DI-asks` | revops-deal-inspection | PASS | asks = 244 / question = ["Read OP00729's evidence for Champion. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00741's evidence for Decision criteria. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00785's evidence for Champion. Answer with a r |
| `brackenfold-BC-ageing` | revops-billing-collections | PASS | 56 values in 14 rows of billing-collections/ar_ageing.csv match |
| `brackenfold-BC-schedule` | revops-billing-collections | PASS | 164 values in 41 rows of billing-collections/contract_billing.csv match |
| `brackenfold-BC-first-invoice` | revops-billing-collections | PASS | 62 values in 28 rows of billing-collections/first_invoice.csv match |
| `brackenfold-BC-burn` | revops-billing-collections | PASS | 140 values in 28 rows of billing-collections/commitment_burn.csv match |
| `brackenfold-BC-usage` | revops-billing-collections | PASS | 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / Unbilled usage: 1 rows, expected 1 / Underbilled usage: 0 rows, expected 0 / Billed above usage: 1 rows, expected 1 |
| `brackenfold-BC-terms` | revops-billing-collections | PASS | usage_terms_missing = ["U-00443"] |
| `brackenfold-BC-dso` | revops-billing-collections | PASS | 2026-10-31/EUR: dso_countback 31.17, dso_simple 31.08 |
| `brackenfold-BC-dso-sample` | revops-billing-collections | PASS | 1/1 found in billing-collections/dso.csv |
| `brackenfold-BC-findings` | revops-billing-collections | PASS | Not chased: 1 rows, expected 1 / No owner: 1 rows, expected 1 / Failed payment: 0 rows, expected 0 / Disputed: 0 rows, expected 0 / Unbilled usage: 1 rows, expected 1 / Underbilled usage: 0 rows, expected 0 / Billed above usage: 1 rows, expected 1 / Commitment used up: 1 rows, expected 1 / Early renewal: 1 rows, expected 1 / Slow burn: 1 rows, expected 1 / Schedule underbilled: 1 rows, expected 1  |
| `brackenfold-RN-calendar` | revops-renewals | PASS | 1756 values in 269 rows of renewals/renewal_calendar.csv match / contracts = 269 / open = 237 / buckets = {"Past renewal": 0, "T-30": 16, "T-60": 15, "T-90": 20, "Later": 186} |
| `brackenfold-RN-missed` | revops-renewals | PASS | missed_notice_windows = ["RN-0021", "RN-0022", "RN-0023", "RN-0024", "RN-0025", "RN-0026", "RN-0027", "RN-0028", "RN-0029", "RN-0030", "RN-0031", "RN-0032", "RN-0033", "RN-0034", "RN-0035", "RN-0036", "RN-0037", "RN-0038", " / missed_notice_windows = ["RN-0021", "RN-0022", "RN-0023", "RN-0024", "RN-0025", "RN-0026", "RN-0027", "RN-0028", "RN-0029", "RN-0030", "RN-0031", "RN-0032", "RN-0033", "RN-0 |
| `brackenfold-RN-deadlines` | revops-renewals | PASS | notices_due_soon = ["RN-0054", "RN-0082", "RN-0055", "RN-0056", "RN-0057", "RN-0058", "RN-0059", "RN-0060", "RN-0063", "RN-0064", "RN-0065", "RN-0066", "RN-0085", "RN-0067", "RN-0086", "RN-0069", "RN-0087"] / notices_due_soon = ["RN-0054", "RN-0082", "RN-0055", "RN-0056", "RN-0057", "RN-0058", "RN-0059", "RN-0060", "RN-0063", "RN-0064", "RN-0065", "RN-0066", "RN-0085", "RN-0067", "RN-0086", "RN-00 |
| `brackenfold-RN-byhand` | revops-renewals | PASS | traps.at_risk_if_business_days = ["RN-0106"] / traps.count_by_hand = ["RN-0102", "RN-0106"] / traps.count_by_hand = ["RN-0102", "RN-0106"] |
| `brackenfold-RN-renewed` | revops-renewals | PASS | 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 29/29 found in renewals/renewal_calendar.csv |
| `brackenfold-RN-uplift` | revops-renewals | PASS | 129 values in 237 rows of renewals/uplift.csv match |
| `brackenfold-RN-usage` | revops-renewals | PASS | 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv |
| `brackenfold-RN-atrisk` | revops-renewals | PASS | 346 values in 144 rows of renewals/at_risk.csv match |
| `brackenfold-RN-retention` | revops-renewals | PASS | trailing_12m/2026-Q3: start 44560194, nrr_pct 87.3, grr_pct 75.8, logos_start 107, logos_churned 14 / quarter/2026-Q3: start 92488996, nrr_pct 105.0, grr_pct 96.9, logos_start 193, logos_churned 7 / retention.headline.period = "2026-Q3" |

Unplanted findings the skills also reported (natural noise in the simulated CRM, not errors):

- data audit issue counts: account_hierarchy 2, bounced_email 1, duplicate_account 8, duplicate_contact 4, duplicate_deal 2, email_domain_mismatch 1, field_ownership 1, inactive_contact 1, invalid_email 1, junk_record 1, orphan 1, repeat_pushes 6, role_mailbox 1, stale_deal 32, unused_field 1
- pipeline deal risks: 39 deals, 8 of them planted
- deal desk rule counts: non_standard_terms 2
- reconciliation exceptions: 7, 7 on planted deals
- ICP prospect tiers: {"Tier 1": 31, "Tier 2": 66, "Tier 3": 79, "Enrich first": 4}
- territory moves: {"balance": 51, "balance_accounts": 51, "roll_up": 4, "held": 0, "handover_notes": 24}

## Corvaneth Health (`corvaneth`)

| Skill run | Exit |
|---|---|
| revops-pipeline-health-forecast | 0 |
| revops-crm-data-audit | 0 |
| revops-icp-scoring | 0 |
| revops-deal-desk | 0 |
| revops-territories | 0 |
| revops-win-loss | 0 |
| revops-stage-conversion | 0 |
| revops-quota-capacity | 0 |
| revops-account-plays | 0 |
| revops-feedback-themes | 0 |
| revops-dashboards | 0 |
| revops-partner-deals | 0 |
| revops-deal-inspection | 0 |
| revops-billing-collections | 0 |
| revops-renewals | 0 |
| revops-cpq | 0 |
| revops-contract-extract | 0 |
| revops-cpq (over limit) | 0 |

| Finding | Skill | Result | Evidence |
|---|---|---|---|
| `corvaneth-PF-stalled` | revops-pipeline-health-forecast | PASS | 6/6 found in pipeline/deal_risks.csv / 6/6 found in pipeline/deal_risks.csv |
| `corvaneth-DA-stale` | revops-crm-data-audit | PASS | 6/6 found in data-audit/issues.csv |
| `corvaneth-PF-pushed` | revops-pipeline-health-forecast | PASS | 4/4 found in pipeline/deal_risks.csv / 4/4 found in pipeline/deal_risks.csv |
| `corvaneth-DA-pushes` | revops-crm-data-audit | PASS | 4/4 found in data-audit/issues.csv |
| `corvaneth-PF-pastclose` | revops-pipeline-health-forecast | PASS | 3/3 found in pipeline/deal_risks.csv / hygiene.open_past_close = 3 |
| `corvaneth-DA-pastclose` | revops-crm-data-audit | PASS | 3/3 found in data-audit/issues.csv |
| `corvaneth-PF-skipped` | revops-pipeline-health-forecast | PASS | stage_design.skipped_stages = ["Security review"] |
| `corvaneth-PF-activitystage` | revops-pipeline-health-forecast | PASS | stage_design.seller_activity_stages = ["Demo held", "Contract sent"] |
| `corvaneth-DA-activitystage` | revops-crm-data-audit | PASS | 1 matching rows in data-audit/issues.csv |
| `corvaneth-PF-probdip` | revops-pipeline-health-forecast | PASS | probability_not_rising.crm = {"Legal review": "Negotiation"} |
| `corvaneth-DA-probdip` | revops-crm-data-audit | PASS | 1 matching rows in data-audit/issues.csv |
| `corvaneth-DA-dupdomain` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `corvaneth-DA-dupname` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `corvaneth-DA-childowner` | revops-crm-data-audit | PASS | none present |
| `corvaneth-DA-invalid_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `corvaneth-DA-role_mailbox` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `corvaneth-DA-junk_record` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `corvaneth-DA-email_domain_mismatch` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `corvaneth-DA-bounced_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `corvaneth-DA-orphan` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `corvaneth-DA-inactivecontact` | revops-crm-data-audit | PASS | 1/1 found in data-audit/archive_proposals.csv |
| `corvaneth-DA-dupcontact` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `corvaneth-DA-dupdeal` | revops-crm-data-audit | PASS | 2/2 found in data-audit/issues.csv |
| `corvaneth-DA-inactiveowner` | revops-crm-data-audit | PASS | 3/3 found in data-audit/issues.csv |
| `corvaneth-DA-orphandeal` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `corvaneth-DA-nonext` | revops-crm-data-audit | PASS | 3/3 found in data-audit/issues.csv |
| `corvaneth-PF-nonext` | revops-pipeline-health-forecast | PASS | 3/3 found in pipeline/deal_risks.csv |
| `corvaneth-DA-lossreason` | revops-crm-data-audit | PASS | loss_reasons.share = 0.35 |
| `corvaneth-DA-unused` | revops-crm-data-audit | PASS | 1 matching rows in data-audit/issues.csv / 1 matching rows in data-audit/issues.csv |
| `corvaneth-DA-wrongstage` | revops-crm-data-audit | PASS | 7 matching rows in data-audit/issues.csv |
| `corvaneth-ICP-pql` | revops-icp-scoring | PASS | 5/5 found in icp/scored_prospects.csv / 5/5 found in icp/scored_prospects.csv |
| `corvaneth-ICP-thin` | revops-icp-scoring | PASS | 4/4 found in icp/scored_prospects.csv |
| `corvaneth-ICP-losttocompetitor` | revops-icp-scoring | PASS | sub_industry = Contract research: WoE 1.6541 |
| `corvaneth-ICP-model` | revops-icp-scoring | PASS | backtest.passed = true |
| `corvaneth-DD-underapproved` | revops-deal-desk | PASS | 3/3 found in deal-desk/deal_checks.csv |
| `corvaneth-DD-recon-noinvoice` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `corvaneth-DD-recon-latestart` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `corvaneth-DD-recon-missinguplift` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `corvaneth-DD-recon-overbill` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `corvaneth-DB-pipeline` | revops-dashboards | PASS | revops-dashboards exit code 0 / dashboard/dashboard.html written |
| `corvaneth-DD-onetimefee` | revops-deal-desk | PASS | none present |
| `corvaneth-CPQ-ready` | revops-cpq | PASS | status = ready; approvals pending: 0; problems: [] |
| `corvaneth-CPQ-approval` | revops-cpq | PASS | status = needs_approval; approvals pending: 3; problems: [] |
| `corvaneth-DOC-term` | revops-contract-extract | PASS | payment_terms = 'Net 30' / term_length = '12 months' |
| `corvaneth-DOC-crm` | revops-contract-extract | PASS | document amounts [83195.4, 63600.0] vs CRM 91520 |
| `corvaneth-WL-winrate` | revops-win-loss | PASS | all/all: won 72, lost 117, no_decision 7 |
| `corvaneth-WL-competitors` | revops-win-loss | PASS | Grenmoor Analytics: won 0, lost 11, no_decision 0 |
| `corvaneth-WL-stagelost` | revops-win-loss | PASS | all/all/Discovery: lost 43, no_decision 3 / all/all/Qualified: lost 25, no_decision 3 / all/all/Demo held: lost 21, no_decision 0 / all/all/Proposal: lost 8, no_decision 0 / all/all/Security review: lost 4, no_decision 0 / all/all/Negotiation: lost 10, no_decision 1 / all/all/Legal review: lost 4, no_decision 0 / all/all/Contract sent: lost 2, no_decision 0 |
| `corvaneth-WL-losttocompetitor` | revops-win-loss | PASS | 11/11 found in win-loss/lost_deals.csv |
| `corvaneth-SC-funnel` | revops-stage-conversion | PASS | overall/Discovery: reached 196, won 72, advanced 150 / overall/Qualified: reached 150, won 72, advanced 122 / overall/Demo held: reached 122, won 72, advanced 101 / overall/Proposal: reached 101, won 72, advanced 93 / overall/Security review: reached 93, won 72, advanced 89 / overall/Negotiation: reached 89, won 72, advanced 78 / overall/Legal review: reached 78, won 72, advanced 74 / overall/Cont |
| `corvaneth-SC-stalled` | revops-stage-conversion | PASS | 6/6 found in stage-conversion/stalled_open_deals.csv |
| `corvaneth-QC-attainment` | revops-quota-capacity | PASS | Zuri Orrinden: credited 2036800, attainment 1.6973 / Aster Jarrden: credited 1767200, attainment 1.4727 / Zuri Quenstead: credited 3608000, attainment 1.804 / Dov Kellden: credited 4779800, attainment 2.3899 / Mio Heskley: credited 4234600, attainment 2.1173 / Maro Heskridge: credited 3018200, attainment 1.5091 |
| `corvaneth-AP-plays` | revops-account-plays | PASS | 558 values in 279 rows of account-plays/plays.csv match |
| `corvaneth-AP-priority` | revops-account-plays | PASS | 837 values in 279 rows of account-plays/plays.csv match |
| `corvaneth-AP-queue` | revops-account-plays | PASS | 279 values in 279 rows of account-plays/plays.csv match |
| `corvaneth-AP-contacts` | revops-account-plays | PASS | 279 values in 279 rows of account-plays/plays.csv match |
| `corvaneth-AP-headroom` | revops-account-plays | PASS | 1116 values in 279 rows of account-plays/headroom.csv match |
| `corvaneth-AP-held` | revops-account-plays | PASS | 78 values in 78 rows of account-plays/held.csv match |
| `corvaneth-AP-capacity` | revops-account-plays | PASS | Aster Jarrden/above range: accounts 69, customers 19, plays 7, this_week 5, deferred 2, median_customer_arr 75081 / Dov Kellden/: accounts 35, customers 14, plays 4, this_week 4, deferred 0, median_customer_arr 425681.0 / Maro Heskridge/: accounts 35, customers 9, plays 3, this_week 3, deferred 0, median_customer_arr 328205 / Mio Heskley/above range: accounts 35, customers 14, plays 6, this_week 5 |
| `corvaneth-AP-holdout` | revops-account-plays | PASS | none present / Aster Jarrden/control: 2 rows, expected 2 / Aster Jarrden/treatment: 2 rows, expected 2 / Dov Kellden/control: 1 rows, expected 1 / Dov Kellden/treatment: 2 rows, expected 2 / Maro Heskridge/control: 0 rows, expected 0 / Maro Heskridge/treatment: 1 rows, expected 1 / Mio Heskley/control: 3 rows, expected 3 / Mio Heskley/treatment: 3 rows, expected 3 / Zuri Orrinden/control: 3 rows,  |
| `corvaneth-AP-findings` | revops-account-plays | PASS | value = [13] / value = [6] / value = [15] / value = [25] / value = [22] / value = [15] / value = [23] / value = [37] |
| `corvaneth-AP-edges` | revops-account-plays | PASS | 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found  |
| `corvaneth-FT-themes` | revops-feedback-themes | PASS | 60 values in 5 rows of feedback-themes/themes.csv match |
| `corvaneth-FT-accounts` | revops-feedback-themes | PASS | 356 values in 130 rows of feedback-themes/theme_accounts.csv match |
| `corvaneth-FT-trend` | revops-feedback-themes | PASS | 25 values in 5 rows of feedback-themes/trend.csv match |
| `corvaneth-FT-links` | revops-feedback-themes | PASS | 243 values in 81 rows of feedback-themes/connections.csv match |
| `corvaneth-FT-unmatched` | revops-feedback-themes | PASS | 0 values in 97 rows of feedback-themes/unmatched.csv match / items_after_duplicates = 271 |
| `corvaneth-FT-findings` | revops-feedback-themes | PASS | findings: FT-1-1, FT-1-2, FT-1-3, FT-1-4, FT-1-5, FT-4-1, FT-4-2, FT-6-1, FT-6-2, FT-SEC-1 / value = [1] / value = [1] / value = [1] / value = [5] / value = [21] / value = [29] / value = [4] / value = [12002840.0] / value = [1] / metrics.feedback_match_rate = 0.6421 / metrics.feature_gate_share = 0.2658 |
| `corvaneth-PD-findings` | revops-partner-deals | PASS | findings: PD-CON-2, PD-CON-3, PD-CRD-2, PD-CRD-3, PD-DSC-1, PD-EXP-1, PD-EXP-2, PD-MKT-1, PD-REC-1, PD-SLA-1, PD-TND-1 / value = [1] / evidence = [["OP00298"]] / value = [5] / evidence = [["REG-0017", "REG-0018", "REG-0022", "REG-0031", "REG-0034"]] / value = [1] / evidence = [["OP00292"]] / value = [1] / evidence = [["REG-0040"]] / value = [1] / evidence = [["OP00335"]] / value = [1] / evidence = |
| `corvaneth-PD-registrations` | revops-partner-deals | PASS | 215 values in 43 rows of partner-deals/registrations.csv match |
| `corvaneth-PD-opportunities` | revops-partner-deals | PASS | 514 values in 257 rows of partner-deals/credit_checks.csv match |
| `corvaneth-PD-metrics` | revops-partner-deals | PASS | metrics.partner_credit_coverage.won_partner_deals = 7 / metrics.partner_credit_coverage.backed = 5 / metrics.partner_credit_coverage.share = 0.7143 / metrics.partner_credit_coverage.value_share = 0.9267 / metrics.sourced_pipeline_share.recorded = 0.1256 / metrics.registration_conflict_rate.approved = 43 / metrics.registration_conflict_rate.in_conflict = 7 / metrics.registration_conflict_rate.share |
| `corvaneth-DI-findings` | revops-deal-inspection | FAIL | findings: DI-CAT-1, DI-EVD-1, DI-NXT-1, DI-PSH-1, DI-PSH-2, DI-REC-1, DI-SEC-1, DI-SGN-1, DI-STG-1, DI-STL-1, DI-THR-1, DI-VRB-1, DI-WON-1 / value = [3] / value = [7] / value = [7] / value = [3] / value = [1] / value = [8] / value = [1] / value = [2] / value = [1] / value = [3] / value = [1.0] |
| `corvaneth-DI-deals` | revops-deal-inspection | FAIL | 467 values in 51 rows of deal-inspection/deals.csv; 1 wrong: OP00381 buyer_people '1', expected '2' |
| `corvaneth-DI-commit` | revops-deal-inspection | PASS | 8/8 found in deal-inspection/deals.csv / none present |
| `corvaneth-DI-quiet` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `corvaneth-DI-thread` | revops-deal-inspection | FAIL | 1/1 found in deal-inspection/deals.csv / present: OP00381 |
| `corvaneth-DI-dates` | revops-deal-inspection | PASS | 7/7 found in deal-inspection/deals.csv / none present / 3/3 found in deal-inspection/deals.csv / none present / 7/7 found in deal-inspection/deals.csv / none present |
| `corvaneth-DI-evidence` | revops-deal-inspection | PASS | 3/3 found in deal-inspection/deals.csv / none present / 23/23 found in deal-inspection/deals.csv / none present |
| `corvaneth-DI-verbal` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `corvaneth-DI-won` | revops-deal-inspection | PASS | 3/3 found in deal-inspection/deals.csv / none present / 1/1 found in deal-inspection/deals.csv / none present |
| `corvaneth-DI-safety` | revops-deal-inspection | PASS | value = [1] |
| `corvaneth-DI-bridge` | revops-deal-inspection | PASS | reconciliation.balanced = true / 2 values in 1 rows of deal-inspection/reconciliation.csv match / none present |
| `corvaneth-DI-asks` | revops-deal-inspection | PASS | asks = 166 / question = ["Read OP00259's evidence for Champion. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00273's evidence for Decision criteria. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00324's evidence for Decision process. Answer  |
| `corvaneth-BC-ageing` | revops-billing-collections | PASS | 44 values in 11 rows of billing-collections/ar_ageing.csv match |
| `corvaneth-BC-ageing-edges` | revops-billing-collections | PASS | 1/1 found in billing-collections/ar_ageing.csv / 1/1 found in billing-collections/ar_ageing.csv |
| `corvaneth-BC-schedule` | revops-billing-collections | PASS | 241 values in 61 rows of billing-collections/contract_billing.csv match |
| `corvaneth-BC-first-invoice` | revops-billing-collections | PASS | 123 values in 61 rows of billing-collections/first_invoice.csv match |
| `corvaneth-BC-terms-long` | revops-billing-collections | PASS | terms_days = [60] / terms_days = [90] / terms_days = [90] / terms_days = [60] / terms_days = [90] / terms_days = [90] / terms_days = [60] / terms_days = [60] / terms_days = [60] / terms_days = [90] / terms_days = [60] / terms_days = [60] / terms_days = [60] / terms_days = [90] / terms_days = [60] / terms_days = [90] / terms_days = [90] / terms_days = [60] / terms_days = [60] / terms_days = [90] /  |
| `corvaneth-BC-recon` | revops-billing-collections | PASS | 1/1 found in billing-collections/bookings_billings_revenue.csv |
| `corvaneth-BC-dso` | revops-billing-collections | PASS | 2026-10-31/USD: dso_countback 87.99, dso_simple 193.05 |
| `corvaneth-BC-dso-sample` | revops-billing-collections | PASS | 1/1 found in billing-collections/dso.csv |
| `corvaneth-BC-findings` | revops-billing-collections | PASS | Not chased: 1 rows, expected 1 / No owner: 0 rows, expected 0 / Failed payment: 0 rows, expected 0 / Disputed: 1 rows, expected 1 / Unbilled usage: 0 rows, expected 0 / Underbilled usage: 0 rows, expected 0 / Billed above usage: 0 rows, expected 0 / Commitment used up: 0 rows, expected 0 / Early renewal: 0 rows, expected 0 / Slow burn: 0 rows, expected 0 / Schedule underbilled: 1 rows, expected 1  |
| `corvaneth-RN-calendar` | revops-renewals | PASS | 709 values in 111 rows of renewals/renewal_calendar.csv match / contracts = 111 / open = 93 / buckets = {"Past renewal": 1, "T-30": 9, "T-60": 9, "T-90": 6, "Later": 69} |
| `corvaneth-RN-missed` | revops-renewals | PASS | missed_notice_windows = ["RN-0016", "RN-0017", "RN-0018", "RN-0019", "RN-0020", "RN-0021", "RN-0023", "RN-0024", "RN-0025", "RN-0027", "RN-0028", "RN-0030", "RN-0031", "RN-0032", "RN-0033", "RN-0035", "RN-0036", "RN-0041"] / missed_notice_windows = ["RN-0016", "RN-0017", "RN-0018", "RN-0019", "RN-0020", "RN-0021", "RN-0023", "RN-0024", "RN-0025", "RN-0027", "RN-0028", "RN-0030", "RN-0031", "RN-003 |
| `corvaneth-RN-deadlines` | revops-renewals | PASS | notices_due_soon = ["RN-0022", "RN-0043", "RN-0037", "RN-0044", "RN-0048"] / notices_due_soon = ["RN-0022", "RN-0043", "RN-0037", "RN-0044", "RN-0048"] / notices_due_soon = ["RN-0022", "RN-0043", "RN-0037", "RN-0044", "RN-0048"] / notices_due_soon = ["RN-0022", "RN-0043", "RN-0037", "RN-0044", "RN-0048"] / notices_due_soon = ["RN-0022", "RN-0043", "RN-0037", "RN-0044", "RN-0048"] / traps.deadline_ |
| `corvaneth-RN-byhand` | revops-renewals | PASS | traps.at_risk_if_business_days = ["RN-0069"] / traps.count_by_hand = ["RN-0026", "RN-0036", "RN-0052", "RN-0069"] / traps.count_by_hand = ["RN-0026", "RN-0036", "RN-0052", "RN-0069"] / traps.count_by_hand = ["RN-0026", "RN-0036", "RN-0052", "RN-0069"] / traps.count_by_hand = ["RN-0026", "RN-0036", "RN-0052", "RN-0069"] / 1/1 found in renewals/renewal_calendar.csv |
| `corvaneth-RN-renewed` | revops-renewals | PASS | 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 14/14 found in renewals/renewal_calendar.csv |
| `corvaneth-RN-uplift` | revops-renewals | PASS | 43 values in 94 rows of renewals/uplift.csv match |
| `corvaneth-RN-atrisk` | revops-renewals | PASS | 133 values in 55 rows of renewals/at_risk.csv match |
| `corvaneth-RN-retention` | revops-renewals | PASS | trailing_12m/2026-Q3: start 12897801, nrr_pct 95.3, grr_pct 75.8, logos_start 41, logos_churned 10 / quarter/2026-Q3: start 24696793, nrr_pct 106.2, grr_pct 95.7, logos_start 86, logos_churned 6 / retention.headline.period = "2026-Q3" |

Unplanted findings the skills also reported (natural noise in the simulated CRM, not errors):

- data audit issue counts: bounced_email 1, duplicate_account 8, duplicate_contact 4, duplicate_deal 2, email_domain_mismatch 1, field_ownership 1, inactive_contact 1, invalid_email 1, junk_record 1, lost_without_reason 79, no_next_step 3, orphan 8, past_close_date 3, picklist_sprawl 7, repeat_pushes 7, required_field_blank 2, role_mailbox 1, stage_design 4, stale_deal 18, unused_field 3
- pipeline deal risks: 40 deals, 16 of them planted
- deal desk rule counts: non_standard_terms 1, under_approved 3
- reconciliation exceptions: 4, 4 on planted deals
- ICP prospect tiers: {"Tier 1": 45, "Tier 2": 46, "Tier 3": 105, "Enrich first": 4}
- territory moves: {"balance": 0, "balance_accounts": 0, "roll_up": 0, "held": 1, "handover_notes": 0}

## Pebbleward (`pebbleward`)

| Skill run | Exit |
|---|---|
| revops-pipeline-health-forecast | 0 |
| revops-crm-data-audit | 0 |
| revops-icp-scoring | 0 |
| revops-deal-desk | 0 |
| revops-territories | 0 |
| revops-win-loss | 0 |
| revops-stage-conversion | 0 |
| revops-quota-capacity | 0 |
| revops-account-plays | 0 |
| revops-feedback-themes | 0 |
| revops-dashboards | 0 |
| revops-partner-deals | 0 |
| revops-deal-inspection | 0 |
| revops-billing-collections | 0 |
| revops-renewals | 0 |

| Finding | Skill | Result | Evidence |
|---|---|---|---|
| `pebbleward-PF-stalled` | revops-pipeline-health-forecast | PASS | 5/5 found in pipeline/deal_risks.csv / 5/5 found in pipeline/deal_risks.csv |
| `pebbleward-DA-stale` | revops-crm-data-audit | PASS | 5/5 found in data-audit/issues.csv |
| `pebbleward-PF-pushed` | revops-pipeline-health-forecast | PASS | 3/3 found in pipeline/deal_risks.csv / 3/3 found in pipeline/deal_risks.csv |
| `pebbleward-DA-pushes` | revops-crm-data-audit | PASS | 3/3 found in data-audit/issues.csv |
| `pebbleward-PF-source` | revops-pipeline-health-forecast | PASS | by_source.concentrated = {"source": "Product signup", "share": 0.6656} |
| `pebbleward-DA-dupdomain` | revops-crm-data-audit | PASS | 5/5 pairs grouped |
| `pebbleward-DA-invalid_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `pebbleward-DA-role_mailbox` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `pebbleward-DA-junk_record` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `pebbleward-DA-email_domain_mismatch` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `pebbleward-DA-bounced_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `pebbleward-DA-orphan` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `pebbleward-DA-inactivecontact` | revops-crm-data-audit | PASS | 1/1 found in data-audit/archive_proposals.csv |
| `pebbleward-DA-dupcontact` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `pebbleward-DA-picklist` | revops-crm-data-audit | PASS | issue_counts.picklist_sprawl = 129 |
| `pebbleward-ICP-pql` | revops-icp-scoring | PASS | 10/10 found in icp/scored_prospects.csv / 10/10 found in icp/scored_prospects.csv |
| `pebbleward-ICP-busypoorfit` | revops-icp-scoring | PASS | 6/6 found in icp/scored_prospects.csv / 6/6 found in icp/scored_prospects.csv |
| `pebbleward-ICP-freemail` | revops-icp-scoring | PASS | 8/8 found in icp/scored_prospects.csv |
| `pebbleward-ICP-thin` | revops-icp-scoring | PASS | 8/8 found in icp/scored_prospects.csv |
| `pebbleward-ICP-dupprospect` | revops-icp-scoring | PASS | 'uplicate' in icp/report.md |
| `pebbleward-ICP-model` | revops-icp-scoring | PASS | backtest.passed = true |
| `pebbleward-DD-underapproved` | revops-deal-desk | PASS | 3/3 found in deal-desk/deal_checks.csv |
| `pebbleward-DD-recon-noinvoice` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `pebbleward-DD-recon-latestart` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `pebbleward-DD-recon-overbill` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `pebbleward-TR-overloaded` | revops-territories | PASS | 1/1 found in territories/balance_scorecard.csv / 1/1 found in territories/moves.csv |
| `pebbleward-TR-ramping` | revops-territories | PASS | 1/1 found in territories/balance_scorecard.csv |
| `pebbleward-TR-locks` | revops-territories | PASS | none present |
| `pebbleward-PF-overcall` | revops-pipeline-health-forecast | PASS | verdict = ["over-optimistic"] |
| `pebbleward-DB-pipeline` | revops-dashboards | PASS | revops-dashboards exit code 0 / dashboard/dashboard.html written |
| `pebbleward-WL-winrate` | revops-win-loss | PASS | all/all: won 233, lost 316, no_decision 44 |
| `pebbleward-WL-competitors` | revops-win-loss | PASS | Hirewren: won 0, lost 31, no_decision 0 |
| `pebbleward-WL-stagelost` | revops-win-loss | PASS | all/all/Trial: lost 149, no_decision 15 / all/all/Qualified: lost 81, no_decision 18 / all/all/Proposal: lost 62, no_decision 7 / all/all/Closing: lost 24, no_decision 4 |
| `pebbleward-SC-funnel` | revops-stage-conversion | PASS | overall/Trial: reached 593, won 233, advanced 429 / overall/Qualified: reached 429, won 233, advanced 330 / overall/Proposal: reached 330, won 233, advanced 261 / overall/Closing: reached 261, won 233 |
| `pebbleward-SC-stalled` | revops-stage-conversion | PASS | 5/5 found in stage-conversion/stalled_open_deals.csv |
| `pebbleward-QC-attainment` | revops-quota-capacity | PASS | Yeso Elmridge: credited 73900, attainment 0.2053 / Fenn Stavworth: credited 88700, attainment 0.2464 / Oro Caldridge: credited 74500, attainment 0.2069 / Nim Paskmore: credited 64200, attainment 0.1783 / Jem Paskworth: credited 44000, attainment 0.1222 / Cato Brinwick: credited 48200, attainment 0.1339 / Bex Ashwick: credited 49100, attainment 0.1364 / Tove Kellworth: credited 39700, attainment 0. |
| `pebbleward-AP-plays` | revops-account-plays | PASS | 1870 values in 935 rows of account-plays/plays.csv match |
| `pebbleward-AP-priority` | revops-account-plays | PASS | 2805 values in 935 rows of account-plays/plays.csv match |
| `pebbleward-AP-queue` | revops-account-plays | PASS | 935 values in 935 rows of account-plays/plays.csv match |
| `pebbleward-AP-contacts` | revops-account-plays | PASS | 935 values in 935 rows of account-plays/plays.csv match |
| `pebbleward-AP-headroom` | revops-account-plays | PASS | 3740 values in 935 rows of account-plays/headroom.csv match |
| `pebbleward-AP-held` | revops-account-plays | PASS | 76 values in 76 rows of account-plays/held.csv match |
| `pebbleward-AP-capacity` | revops-account-plays | PASS | Bex Ashwick/: accounts 62, customers 22, plays 11, this_week 11, deferred 0, median_customer_arr 2291.0 / Cato Brinwick/: accounts 65, customers 21, plays 9, this_week 9, deferred 0, median_customer_arr 2244 / Fenn Stavworth/: accounts 235, customers 86, plays 45, this_week 15, deferred 30, median_customer_arr 2267.5 / Hollis Stavworth/: accounts 61, customers 24, plays 18, this_week 15, deferred  |
| `pebbleward-AP-holdout` | revops-account-plays | PASS | none present / Bex Ashwick/control: 2 rows, expected 2 / Bex Ashwick/treatment: 3 rows, expected 3 / Cato Brinwick/control: 3 rows, expected 3 / Cato Brinwick/treatment: 3 rows, expected 3 / Fenn Stavworth/control: 12 rows, expected 12 / Fenn Stavworth/treatment: 12 rows, expected 12 / Hollis Stavworth/control: 6 rows, expected 6 / Hollis Stavworth/treatment: 7 rows, expected 7 / Jem Paskworth/con |
| `pebbleward-AP-findings` | revops-account-plays | PASS | value = [68] / value = [6] / value = [19] / value = [132] / value = [55] / value = [74] / value = [69] / value = [138] |
| `pebbleward-AP-edges` | revops-account-plays | PASS | 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found  |
| `pebbleward-FT-themes` | revops-feedback-themes | PASS | 60 values in 5 rows of feedback-themes/themes.csv match |
| `pebbleward-FT-accounts` | revops-feedback-themes | PASS | 1350 values in 492 rows of feedback-themes/theme_accounts.csv match |
| `pebbleward-FT-trend` | revops-feedback-themes | PASS | 25 values in 5 rows of feedback-themes/trend.csv match |
| `pebbleward-FT-links` | revops-feedback-themes | PASS | 567 values in 189 rows of feedback-themes/connections.csv match |
| `pebbleward-FT-unmatched` | revops-feedback-themes | PASS | 0 values in 212 rows of feedback-themes/unmatched.csv match / items_after_duplicates = 900 |
| `pebbleward-FT-findings` | revops-feedback-themes | PASS | findings: FT-1-2, FT-1-3, FT-1-4, FT-1-5, FT-4-1, FT-4-2, FT-5-1, FT-6-2, FT-SEC-1 / value = [1] / value = [1] / value = [1] / value = [5] / value = [75] / value = [129] / value = [4] / value = [1033395.0] / value = [1] / metrics.feedback_match_rate = 0.7644 / metrics.feature_gate_share = 0.2632 |
| `pebbleward-PD-findings` | revops-partner-deals | PASS | findings: PD-CRD-1, PD-DSC-1, PD-EXP-1, PD-EXP-3, PD-INC-1, PD-REC-1, PD-SLA-1 / value = [1] / evidence = [["OP00624"]] / value = [1] / evidence = [["OP00646"]] / value = [1] / evidence = [["OP00544"]] / value = [1] / evidence = [["REG-0007"]] / value = [1] / evidence = [["RN-00512"]] / value = [1] / evidence = [["REG-0036"]] / value = [1] / evidence = [["REG-0004"]] |
| `pebbleward-PD-registrations` | revops-partner-deals | PASS | 179 values in 36 rows of partner-deals/registrations.csv match |
| `pebbleward-PD-opportunities` | revops-partner-deals | PASS | 1462 values in 731 rows of partner-deals/credit_checks.csv match |
| `pebbleward-PD-metrics` | revops-partner-deals | PASS | metrics.partner_credit_coverage.won_partner_deals = 12 / metrics.partner_credit_coverage.backed = 10 / metrics.partner_credit_coverage.share = 0.8333 / metrics.partner_credit_coverage.value_share = 0.7463 / metrics.sourced_pipeline_share.recorded = 0.0667 / metrics.registration_conflict_rate.approved = 35 / metrics.registration_conflict_rate.in_conflict = 0 / metrics.registration_conflict_rate.sha |
| `pebbleward-DI-findings` | revops-deal-inspection | FAIL | findings: DI-CAT-1, DI-EVD-1, DI-NXT-1, DI-PSH-1, DI-REC-1, DI-SGN-1, DI-STG-1, DI-STL-1, DI-THR-1, DI-WON-1 / value = [2] / value = [5] / value = [3] / value = [1] / value = [1] / value = [2] / value = [2] / value = [1.0] |
| `pebbleward-DI-deals` | revops-deal-inspection | FAIL | 342 values in 37 rows of deal-inspection/deals.csv; 1 wrong: OP01031 buyer_people '1', expected '2' |
| `pebbleward-DI-commit` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `pebbleward-DI-quiet` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `pebbleward-DI-thread` | revops-deal-inspection | FAIL | 1/1 found in deal-inspection/deals.csv / present: OP01031 |
| `pebbleward-DI-dates` | revops-deal-inspection | PASS | 3/3 found in deal-inspection/deals.csv / none present / none present / 5/5 found in deal-inspection/deals.csv / none present |
| `pebbleward-DI-evidence` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present / 6/6 found in deal-inspection/deals.csv / none present |
| `pebbleward-DI-won` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present / none present |
| `pebbleward-DI-bridge` | revops-deal-inspection | PASS | reconciliation.balanced = true / 6 values in 3 rows of deal-inspection/reconciliation.csv match / none present |
| `pebbleward-DI-asks` | revops-deal-inspection | PASS | asks = 63 / question = ["Read OP01009's evidence for Champion. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP01024's evidence for Decision criteria. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP01031's evidence for Decision process. Answer w |
| `pebbleward-BC-ageing` | revops-billing-collections | PASS | 44 values in 11 rows of billing-collections/ar_ageing.csv match |
| `pebbleward-BC-schedule` | revops-billing-collections | PASS | 149 values in 38 rows of billing-collections/contract_billing.csv match |
| `pebbleward-BC-first-invoice` | revops-billing-collections | PASS | 114 values in 38 rows of billing-collections/first_invoice.csv match |
| `pebbleward-BC-double` | revops-billing-collections | PASS | contract_id = ["C-00599"] |
| `pebbleward-BC-dso` | revops-billing-collections | PASS | 2026-10-31/USD: dso_countback 23.41, dso_simple 23.41 |
| `pebbleward-BC-dso-sample` | revops-billing-collections | PASS | 1/1 found in billing-collections/dso.csv |
| `pebbleward-BC-findings` | revops-billing-collections | PASS | Not chased: 1 rows, expected 1 / No owner: 0 rows, expected 0 / Failed payment: 3 rows, expected 3 / Disputed: 0 rows, expected 0 / Unbilled usage: 0 rows, expected 0 / Underbilled usage: 0 rows, expected 0 / Billed above usage: 0 rows, expected 0 / Commitment used up: 0 rows, expected 0 / Early renewal: 0 rows, expected 0 / Slow burn: 0 rows, expected 0 / Schedule underbilled: 1 rows, expected 1  |
| `pebbleward-RN-calendar` | revops-renewals | PASS | 2467 values in 389 rows of renewals/renewal_calendar.csv match / contracts = 389 / open = 325 / buckets = {"Past renewal": 1, "T-30": 26, "T-60": 19, "T-90": 17, "Later": 261} |
| `pebbleward-RN-missed` | revops-renewals | PASS | missed_notice_windows = ["RN-0042", "RN-0043", "RN-0044", "RN-0045", "RN-0046", "RN-0047", "RN-0049", "RN-0050", "RN-0051", "RN-0054", "RN-0055", "RN-0056", "RN-0057", "RN-0058", "RN-0059", "RN-0060", "RN-0061", "RN-0062", " / missed_notice_windows = ["RN-0042", "RN-0043", "RN-0044", "RN-0045", "RN-0046", "RN-0047", "RN-0049", "RN-0050", "RN-0051", "RN-0054", "RN-0055", "RN-0056", "RN-0057", "RN-0 |
| `pebbleward-RN-deadlines` | revops-renewals | PASS | notices_due_soon = ["RN-0104", "RN-0097", "RN-0072", "RN-0073", "RN-0076", "RN-0077", "RN-0078", "RN-0079", "RN-0080", "RN-0081", "RN-0114"] / notices_due_soon = ["RN-0104", "RN-0097", "RN-0072", "RN-0073", "RN-0076", "RN-0077", "RN-0078", "RN-0079", "RN-0080", "RN-0081", "RN-0114"] / notices_due_soon = ["RN-0104", "RN-0097", "RN-0072", "RN-0073", "RN-0076", "RN-0077", "RN-0078", "RN-0079", "RN-00 |
| `pebbleward-RN-byhand` | revops-renewals | PASS | traps.at_risk_if_business_days = ["RN-0201"] / traps.count_by_hand = ["RN-0122", "RN-0131", "RN-0201"] / traps.count_by_hand = ["RN-0122", "RN-0131", "RN-0201"] / traps.count_by_hand = ["RN-0122", "RN-0131", "RN-0201"] |
| `pebbleward-RN-renewed` | revops-renewals | PASS | 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 60/60 found in renewals/renewal_calendar.csv |
| `pebbleward-RN-uplift` | revops-renewals | PASS | 25 values in 326 rows of renewals/uplift.csv match |
| `pebbleward-RN-atrisk` | revops-renewals | PASS | 449 values in 197 rows of renewals/at_risk.csv match |
| `pebbleward-RN-retention` | revops-renewals | PASS | trailing_12m/2026-Q3: start 2123089, nrr_pct 90.4, grr_pct 76.2, logos_start 140, logos_churned 32 / quarter/2026-Q3: start 3543317, nrr_pct 92.3, grr_pct 92.1, logos_start 271, logos_churned 20 / retention.headline.period = "2026-Q3" |

Unplanted findings the skills also reported (natural noise in the simulated CRM, not errors):

- data audit issue counts: bounced_email 1, duplicate_account 10, duplicate_contact 4, duplicate_deal 2, email_domain_mismatch 1, field_ownership 1, inactive_contact 1, invalid_email 1, junk_record 1, orphan 1, picklist_sprawl 129, repeat_pushes 3, role_mailbox 1, stale_deal 16, unused_field 1
- pipeline deal risks: 13 deals, 8 of them planted
- deal desk rule counts: non_standard_terms 3, under_approved 3
- reconciliation exceptions: 4, 4 on planted deals
- ICP prospect tiers: {"Tier 1": 36, "Tier 2": 70, "Tier 3": 119, "Enrich first": 8, "Check record": 8}
- territory moves: {"balance": 69, "balance_accounts": 69, "roll_up": 0, "held": 0, "handover_notes": 0}

## Quillmesh (`quillmesh`)

| Skill run | Exit |
|---|---|
| revops-pipeline-health-forecast | 0 |
| revops-crm-data-audit | 0 |
| revops-icp-scoring | 0 |
| revops-deal-desk | 0 |
| revops-territories | 0 |
| revops-win-loss | 0 |
| revops-stage-conversion | 0 |
| revops-quota-capacity | 0 |
| revops-account-plays | 0 |
| revops-feedback-themes | 0 |
| revops-dashboards | 0 |
| revops-partner-deals | 0 |
| revops-deal-inspection | 0 |
| revops-billing-collections | 0 |
| revops-renewals | 0 |
| revops-cpq | 0 |
| revops-cpq (over limit) | 0 |

| Finding | Skill | Result | Evidence |
|---|---|---|---|
| `quillmesh-PF-stalled` | revops-pipeline-health-forecast | PASS | 5/5 found in pipeline/deal_risks.csv / 5/5 found in pipeline/deal_risks.csv |
| `quillmesh-DA-stale` | revops-crm-data-audit | PASS | 5/5 found in data-audit/issues.csv |
| `quillmesh-PF-pushed` | revops-pipeline-health-forecast | PASS | 4/4 found in pipeline/deal_risks.csv / 4/4 found in pipeline/deal_risks.csv |
| `quillmesh-DA-pushes` | revops-crm-data-audit | PASS | 4/4 found in data-audit/issues.csv |
| `quillmesh-PF-quietcommit` | revops-pipeline-health-forecast | PASS | 3/3 found in pipeline/deal_risks.csv |
| `quillmesh-PF-source` | revops-pipeline-health-forecast | PASS | by_source.concentrated = {"source": "Product signup", "share": 0.7954} |
| `quillmesh-PF-pushreason` | revops-pipeline-health-forecast | PASS | push_reasons.share = 0.7488 |
| `quillmesh-DA-dupdomain` | revops-crm-data-audit | PASS | 6/6 pairs grouped |
| `quillmesh-DA-dupname` | revops-crm-data-audit | PASS | 3/3 pairs grouped |
| `quillmesh-DA-invalid_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `quillmesh-DA-role_mailbox` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `quillmesh-DA-junk_record` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `quillmesh-DA-email_domain_mismatch` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `quillmesh-DA-bounced_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `quillmesh-DA-orphan` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `quillmesh-DA-inactivecontact` | revops-crm-data-audit | PASS | 1/1 found in data-audit/archive_proposals.csv |
| `quillmesh-DA-dupcontact` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `quillmesh-DA-zero` | revops-crm-data-audit | PASS | 3/3 found in data-audit/issues.csv |
| `quillmesh-DA-picklist` | revops-crm-data-audit | PASS | issue_counts.picklist_sprawl = 112 |
| `quillmesh-ICP-pql` | revops-icp-scoring | PASS | 8/8 found in icp/scored_prospects.csv / 8/8 found in icp/scored_prospects.csv |
| `quillmesh-ICP-busypoorfit` | revops-icp-scoring | PASS | 5/5 found in icp/scored_prospects.csv / 5/5 found in icp/scored_prospects.csv |
| `quillmesh-ICP-freemail` | revops-icp-scoring | PASS | 6/6 found in icp/scored_prospects.csv |
| `quillmesh-ICP-competitor` | revops-icp-scoring | PASS | 1/1 found in icp/scored_prospects.csv |
| `quillmesh-ICP-thin` | revops-icp-scoring | PASS | 6/6 found in icp/scored_prospects.csv |
| `quillmesh-ICP-dupprospect` | revops-icp-scoring | PASS | 'uplicate' in icp/report.md |
| `quillmesh-ICP-unmapped` | revops-icp-scoring | PASS | labelling.unmapped_reasons = {"Moved back to in-house scripts": 19} |
| `quillmesh-ICP-model` | revops-icp-scoring | PASS | backtest.passed = true |
| `quillmesh-DD-recon-noinvoice` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `quillmesh-DD-recon-latestart` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `quillmesh-DD-recon-missinguplift` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `quillmesh-DD-recon-overbill` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `quillmesh-DD-usagespike` | revops-deal-desk | PASS | 4/4 found in deal-desk/reconciliation_exceptions.csv / none present |
| `quillmesh-PF-latemover` | revops-pipeline-health-forecast | PASS | late_moving = [true, true, true, true, true, true] |
| `quillmesh-DB-pipeline` | revops-dashboards | PASS | revops-dashboards exit code 0 / dashboard/dashboard.html written |
| `quillmesh-CPQ-ready` | revops-cpq | PASS | status = ready; approvals pending: 0; problems: [] |
| `quillmesh-CPQ-approval` | revops-cpq | PASS | status = needs_approval; approvals pending: 3; problems: [] |
| `quillmesh-WL-winrate` | revops-win-loss | PASS | all/all: won 206, lost 285, no_decision 26 |
| `quillmesh-WL-competitors` | revops-win-loss | PASS | Tracelane: won 0, lost 31, no_decision 0 |
| `quillmesh-WL-stagelost` | revops-win-loss | PASS | all/all/Product qualified: lost 127, no_decision 13 / all/all/Discovery: lost 61, no_decision 5 / all/all/Technical validation: lost 51, no_decision 5 / all/all/Proposal: lost 23, no_decision 3 / all/all/Procurement: lost 23, no_decision 0 |
| `quillmesh-SC-funnel` | revops-stage-conversion | PASS | overall/Product qualified: reached 517, won 206, advanced 377 / overall/Discovery: reached 377, won 206, advanced 311 / overall/Technical validation: reached 311, won 206, advanced 255 / overall/Proposal: reached 255, won 206, advanced 229 / overall/Procurement: reached 229, won 206 |
| `quillmesh-SC-stalled` | revops-stage-conversion | PASS | 5/5 found in stage-conversion/stalled_open_deals.csv |
| `quillmesh-QC-attainment` | revops-quota-capacity | PASS | Wim Stavden: credited 196200, attainment 0.327 / Bex Ivelstead: credited 143100, attainment 0.2385 / Ines Stavwick: credited 139800, attainment 0.233 / Vida Quenworth: credited 127400, attainment 0.2123 / Elin Ashwick: credited 2118300, attainment 2.3537 / Nell Tarnridge: credited 3688200, attainment 4.098 / Pim Raskford: credited 11119700, attainment 7.9426 |
| `quillmesh-AP-plays` | revops-account-plays | PASS | 1440 values in 720 rows of account-plays/plays.csv match |
| `quillmesh-AP-priority` | revops-account-plays | PASS | 2160 values in 720 rows of account-plays/plays.csv match |
| `quillmesh-AP-queue` | revops-account-plays | PASS | 720 values in 720 rows of account-plays/plays.csv match |
| `quillmesh-AP-contacts` | revops-account-plays | PASS | 720 values in 720 rows of account-plays/plays.csv match |
| `quillmesh-AP-headroom` | revops-account-plays | PASS | 2880 values in 720 rows of account-plays/headroom.csv match |
| `quillmesh-AP-held` | revops-account-plays | PASS | 78 values in 78 rows of account-plays/held.csv match |
| `quillmesh-AP-capacity` | revops-account-plays | PASS | Bex Ivelstead/: accounts 94, customers 27, plays 18, this_week 10, deferred 8, median_customer_arr 5921 / Elin Ashwick/: accounts 128, customers 61, plays 25, this_week 10, deferred 15, median_customer_arr 45399 / Ines Stavwick/: accounts 94, customers 21, plays 18, this_week 10, deferred 8, median_customer_arr 5370 / Nell Tarnridge/: accounts 128, customers 68, plays 15, this_week 10, deferred 5, |
| `quillmesh-AP-holdout` | revops-account-plays | PASS | none present / Bex Ivelstead/control: 5 rows, expected 5 / Bex Ivelstead/treatment: 6 rows, expected 6 / Elin Ashwick/control: 8 rows, expected 8 / Elin Ashwick/treatment: 8 rows, expected 8 / Ines Stavwick/control: 4 rows, expected 4 / Ines Stavwick/treatment: 5 rows, expected 5 / Nell Tarnridge/control: 5 rows, expected 5 / Nell Tarnridge/treatment: 5 rows, expected 5 / Pim Raskford/control: 11  |
| `quillmesh-AP-findings` | revops-account-plays | PASS | value = [46] / value = [6] / value = [19] / value = [95] / value = [41] / value = [41] / value = [62] / value = [138] |
| `quillmesh-AP-edges` | revops-account-plays | PASS | 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found  |
| `quillmesh-FT-themes` | revops-feedback-themes | PASS | 60 values in 5 rows of feedback-themes/themes.csv match |
| `quillmesh-FT-accounts` | revops-feedback-themes | PASS | 1162 values in 393 rows of feedback-themes/theme_accounts.csv match |
| `quillmesh-FT-trend` | revops-feedback-themes | PASS | 25 values in 5 rows of feedback-themes/trend.csv match |
| `quillmesh-FT-links` | revops-feedback-themes | PASS | 501 values in 167 rows of feedback-themes/connections.csv match |
| `quillmesh-FT-unmatched` | revops-feedback-themes | PASS | 0 values in 140 rows of feedback-themes/unmatched.csv match / items_after_duplicates = 690 |
| `quillmesh-FT-findings` | revops-feedback-themes | PASS | findings: FT-1-2, FT-1-3, FT-1-4, FT-1-5, FT-4-1, FT-4-2, FT-5-1, FT-6-1, FT-6-2, FT-SEC-1 / value = [1] / value = [1] / value = [1] / value = [5] / value = [83] / value = [109] / value = [2] / value = [2] / value = [8514839.0] / value = [1] / metrics.feedback_match_rate = 0.7971 / metrics.feature_gate_share = 0.3593 |
| `quillmesh-PD-findings` | revops-partner-deals | PASS | findings: PD-CON-1, PD-CRD-1, PD-CRD-3, PD-EXP-1, PD-MKT-1, PD-REC-2, PD-SLA-2 / value = [1] / evidence = [["REG-0027"]] / value = [1] / evidence = [["OP00709"]] / value = [1] / evidence = [["REG-0024"]] / value = [1] / evidence = [["OP00817"]] / value = [1] / evidence = [["OP00636"]] / value = [1] / evidence = [["OP00674"]] / value = [1] / evidence = [["REG-0028"]] |
| `quillmesh-PD-registrations` | revops-partner-deals | FAIL | 142 values in 29 rows of partner-deals/registrations.csv; 3 wrong: REG-0027 business_days_to_decision '1', expected ''; REG-0028 business_days_to_decision '3', expected ''; REG-0029 business_days_to_decision '2', expected '' |
| `quillmesh-PD-opportunities` | revops-partner-deals | PASS | 1292 values in 646 rows of partner-deals/credit_checks.csv match |
| `quillmesh-PD-metrics` | revops-partner-deals | PASS | metrics.partner_credit_coverage.won_partner_deals = 6 / metrics.partner_credit_coverage.backed = 5 / metrics.partner_credit_coverage.share = 0.8333 / metrics.partner_credit_coverage.value_share = 0.0675 / metrics.sourced_pipeline_share.recorded = 0.019 / metrics.registration_conflict_rate.approved = 26 / metrics.registration_conflict_rate.in_conflict = 0 / metrics.registration_conflict_rate.share  |
| `quillmesh-DI-findings` | revops-deal-inspection | PASS | findings: DI-CAT-1, DI-EVD-1, DI-NXT-1, DI-PSH-1, DI-REC-1, DI-REC-2, DI-SEC-1, DI-SGN-1, DI-STG-1, DI-STL-1, DI-THR-1, DI-VRB-1, DI-WON-1 / value = [2] / value = [3] / value = [4] / value = [1] / value = [1] / value = [3] / value = [1] / value = [3] / value = [1.0] |
| `quillmesh-DI-deals` | revops-deal-inspection | FAIL | 485 values in 53 rows of deal-inspection/deals.csv; 1 wrong: OP00964 buyer_people '1', expected '2' |
| `quillmesh-DI-commit` | revops-deal-inspection | PASS | 3/3 found in deal-inspection/deals.csv / none present |
| `quillmesh-DI-quiet` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `quillmesh-DI-silent` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / 1/1 found in deal-inspection/deals.csv |
| `quillmesh-DI-thread` | revops-deal-inspection | FAIL | 1/1 found in deal-inspection/deals.csv / present: OP00964 |
| `quillmesh-DI-dates` | revops-deal-inspection | PASS | 4/4 found in deal-inspection/deals.csv / none present / none present / 3/3 found in deal-inspection/deals.csv / none present |
| `quillmesh-DI-evidence` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present / 14/14 found in deal-inspection/deals.csv / none present |
| `quillmesh-DI-verbal` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `quillmesh-DI-won` | revops-deal-inspection | PASS | 3/3 found in deal-inspection/deals.csv / none present / 1/1 found in deal-inspection/deals.csv / none present |
| `quillmesh-DI-safety` | revops-deal-inspection | PASS | value = [1] |
| `quillmesh-DI-bridge` | revops-deal-inspection | PASS | reconciliation.balanced = true / 12 values in 6 rows of deal-inspection/reconciliation.csv match / 1/1 found in deal-inspection/deals.csv / none present |
| `quillmesh-DI-asks` | revops-deal-inspection | PASS | asks = 130 / question = ["Read OP00860's evidence for Champion. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00870's evidence for Decision criteria. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00874's evidence for Decision process. Answer  |
| `quillmesh-BC-ageing` | revops-billing-collections | PASS | 28 values in 7 rows of billing-collections/ar_ageing.csv match |
| `quillmesh-BC-ageing-edges` | revops-billing-collections | PASS | 1/1 found in billing-collections/ar_ageing.csv |
| `quillmesh-BC-schedule` | revops-billing-collections | PASS | 236 values in 59 rows of billing-collections/contract_billing.csv match |
| `quillmesh-BC-first-invoice` | revops-billing-collections | PASS | 58 values in 30 rows of billing-collections/first_invoice.csv match |
| `quillmesh-BC-burn` | revops-billing-collections | PASS | 146 values in 30 rows of billing-collections/commitment_burn.csv match |
| `quillmesh-BC-usage` | revops-billing-collections | PASS | 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collections/usage_billing.csv / 1/1 found in billing-collecti |
| `quillmesh-BC-double` | revops-billing-collections | PASS | contract_id = ["C-00413"] |
| `quillmesh-BC-dso` | revops-billing-collections | PASS | 2026-10-31/USD: dso_countback 13.4, dso_simple 13.4 |
| `quillmesh-BC-dso-sample` | revops-billing-collections | PASS | 1/1 found in billing-collections/dso.csv |
| `quillmesh-BC-findings` | revops-billing-collections | PASS | Not chased: 1 rows, expected 1 / No owner: 0 rows, expected 0 / Failed payment: 2 rows, expected 2 / Disputed: 1 rows, expected 1 / Unbilled usage: 1 rows, expected 1 / Underbilled usage: 1 rows, expected 1 / Billed above usage: 0 rows, expected 0 / Commitment used up: 2 rows, expected 2 / Early renewal: 1 rows, expected 1 / Slow burn: 1 rows, expected 1 / Schedule underbilled: 0 rows, expected 0  |
| `quillmesh-RN-calendar` | revops-renewals | PASS | 1993 values in 321 rows of renewals/renewal_calendar.csv match / contracts = 321 / open = 258 / buckets = {"Past renewal": 0, "T-30": 19, "T-60": 18, "T-90": 13, "Later": 206} |
| `quillmesh-RN-missed` | revops-renewals | PASS | missed_notice_windows = ["RN-0051", "RN-0052", "RN-0053", "RN-0054", "RN-0055", "RN-0056", "RN-0057", "RN-0058", "RN-0059", "RN-0061", "RN-0062", "RN-0063", "RN-0064", "RN-0065", "RN-0066", "RN-0067", "RN-0068", "RN-0077", " / missed_notice_windows = ["RN-0051", "RN-0052", "RN-0053", "RN-0054", "RN-0055", "RN-0056", "RN-0057", "RN-0058", "RN-0059", "RN-0061", "RN-0062", "RN-0063", "RN-0064", "RN-0 |
| `quillmesh-RN-deadlines` | revops-renewals | PASS | notices_due_soon = ["RN-0100", "RN-0069", "RN-0070", "RN-0071", "RN-0073", "RN-0074", "RN-0075", "RN-0078", "RN-0079", "RN-0080", "RN-0076", "RN-0081"] / notices_due_soon = ["RN-0100", "RN-0069", "RN-0070", "RN-0071", "RN-0073", "RN-0074", "RN-0075", "RN-0078", "RN-0079", "RN-0080", "RN-0076", "RN-0081"] / notices_due_soon = ["RN-0100", "RN-0069", "RN-0070", "RN-0071", "RN-0073", "RN-0074", "RN-00 |
| `quillmesh-RN-byhand` | revops-renewals | PASS | traps.count_by_hand = ["RN-0113"] |
| `quillmesh-RN-renewed` | revops-renewals | PASS | 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 60/60 found in renewals/renewal_calendar.csv |
| `quillmesh-RN-uplift` | revops-renewals | PASS | 89 values in 258 rows of renewals/uplift.csv match |
| `quillmesh-RN-usage` | revops-renewals | PASS | 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv / 1/1 found in renewals/usage_burn.csv |
| `quillmesh-RN-atrisk` | revops-renewals | PASS | 365 values in 153 rows of renewals/at_risk.csv match |
| `quillmesh-RN-retention` | revops-renewals | PASS | trailing_12m/2026-Q3: start 15591590, nrr_pct 101.1, grr_pct 77.4, logos_start 123, logos_churned 28 / quarter/2026-Q3: start 27692764, nrr_pct 102.5, grr_pct 94.5, logos_start 248, logos_churned 11 / retention.headline.period = "2026-Q3" |

Unplanted findings the skills also reported (natural noise in the simulated CRM, not errors):

- data audit issue counts: bounced_email 1, duplicate_account 18, duplicate_contact 4, email_domain_mismatch 1, field_ownership 1, inactive_contact 1, invalid_email 1, junk_record 1, orphan 1, picklist_sprawl 112, repeat_pushes 4, required_field_blank 3, role_mailbox 1, stale_deal 22, unused_field 2, zero_amount 3
- pipeline deal risks: 24 deals, 12 of them planted
- deal desk rule counts: non_standard_terms 3
- reconciliation exceptions: 9, 9 on planted deals
- ICP prospect tiers: {"Tier 1": 40, "Tier 2": 33, "Tier 3": 135, "Enrich first": 6, "Check record": 6, "Excluded": 1}
- territory moves: {"balance": 0, "balance_accounts": 0, "roll_up": 0, "held": 0, "handover_notes": 0}

## Sorrelhaze Data (`sorrelhaze`)

| Skill run | Exit |
|---|---|
| revops-pipeline-health-forecast | 0 |
| revops-crm-data-audit | 0 |
| revops-icp-scoring | 0 |
| revops-deal-desk | 0 |
| revops-territories | 0 |
| revops-win-loss | 0 |
| revops-stage-conversion | 0 |
| revops-quota-capacity | 0 |
| revops-account-plays | 0 |
| revops-feedback-themes | 0 |
| revops-dashboards | 0 |
| revops-partner-deals | 0 |
| revops-deal-inspection | 0 |
| revops-billing-collections | 0 |
| revops-renewals | 0 |

| Finding | Skill | Result | Evidence |
|---|---|---|---|
| `sorrelhaze-PF-stalled` | revops-pipeline-health-forecast | PASS | 3/3 found in pipeline/deal_risks.csv / 3/3 found in pipeline/deal_risks.csv |
| `sorrelhaze-DA-stale` | revops-crm-data-audit | PASS | 3/3 found in data-audit/issues.csv |
| `sorrelhaze-PF-pastclose` | revops-pipeline-health-forecast | PASS | 4/4 found in pipeline/deal_risks.csv / hygiene.open_past_close = 4 |
| `sorrelhaze-DA-pastclose` | revops-crm-data-audit | PASS | 4/4 found in data-audit/issues.csv |
| `sorrelhaze-DA-dupdomain` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `sorrelhaze-DA-dupname` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `sorrelhaze-DA-review` | revops-crm-data-audit | PASS | 1/2 found in data-audit/merge_proposals.csv; missing A9110 (not in file) |
| `sorrelhaze-DA-invalid_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `sorrelhaze-DA-role_mailbox` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `sorrelhaze-DA-junk_record` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `sorrelhaze-DA-email_domain_mismatch` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `sorrelhaze-DA-bounced_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `sorrelhaze-DA-orphan` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `sorrelhaze-DA-inactivecontact` | revops-crm-data-audit | PASS | 1/1 found in data-audit/archive_proposals.csv |
| `sorrelhaze-DA-dupcontact` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `sorrelhaze-DA-zero` | revops-crm-data-audit | PASS | 2/2 found in data-audit/issues.csv |
| `sorrelhaze-DA-inactiveowner` | revops-crm-data-audit | PASS | 2/2 found in data-audit/issues.csv |
| `sorrelhaze-DA-lossreason` | revops-crm-data-audit | PASS | loss_reasons.share = 0.446 |
| `sorrelhaze-DA-picklist` | revops-crm-data-audit | PASS | issue_counts.picklist_sprawl = 9 |
| `sorrelhaze-DA-unused` | revops-crm-data-audit | PASS | 1 matching rows in data-audit/issues.csv / 1 matching rows in data-audit/issues.csv |
| `sorrelhaze-DA-dupid` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `sorrelhaze-ICP-thin` | revops-icp-scoring | PASS | 3/3 found in icp/scored_prospects.csv |
| `sorrelhaze-ICP-model` | revops-icp-scoring | PASS | backtest.passed = false |
| `sorrelhaze-DD-recon-noinvoice` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `sorrelhaze-DD-recon-latestart` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `sorrelhaze-DD-recon-overbill` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `sorrelhaze-DB-pipeline` | revops-dashboards | PASS | revops-dashboards exit code 0 / dashboard/dashboard.html written |
| `sorrelhaze-DA-encoding` | revops-crm-data-audit | PASS | revops-crm-data-audit exit code 0 |
| `sorrelhaze-DD-onetimefee` | revops-deal-desk | PASS | none present |
| `sorrelhaze-WL-winrate` | revops-win-loss | PASS | all/all: won 26, lost 46, no_decision 0 |
| `sorrelhaze-WL-competitors` | revops-win-loss | PASS | Quarrystone Partners: won 0, lost 5, no_decision 0 |
| `sorrelhaze-WL-stagelost` | revops-win-loss | PASS | all/all/Lead: lost 24, no_decision 0 / all/all/Scoping: lost 14, no_decision 0 / all/all/Proposal sent: lost 4, no_decision 0 / all/all/Negotiation: lost 4, no_decision 0 |
| `sorrelhaze-SC-funnel` | revops-stage-conversion | PASS | overall/Lead: reached 72, won 26, advanced 48 / overall/Scoping: reached 48, won 26, advanced 34 / overall/Proposal sent: reached 34, won 26, advanced 30 / overall/Negotiation: reached 30, won 26 |
| `sorrelhaze-SC-stalled` | revops-stage-conversion | PASS | 3/3 found in stage-conversion/stalled_open_deals.csv |
| `sorrelhaze-QC-attainment` | revops-quota-capacity | PASS | Wim Caldcote: credited 277500, attainment 0.3964 / Esk Veskwick: credited 769100, attainment 1.0987 / Dara Gantley: credited 810000, attainment 1.1571 |
| `sorrelhaze-AP-plays` | revops-account-plays | PASS | 196 values in 98 rows of account-plays/plays.csv match |
| `sorrelhaze-AP-priority` | revops-account-plays | PASS | 294 values in 98 rows of account-plays/plays.csv match |
| `sorrelhaze-AP-queue` | revops-account-plays | PASS | 98 values in 98 rows of account-plays/plays.csv match |
| `sorrelhaze-AP-contacts` | revops-account-plays | PASS | 98 values in 98 rows of account-plays/plays.csv match |
| `sorrelhaze-AP-headroom` | revops-account-plays | PASS | 392 values in 98 rows of account-plays/headroom.csv match |
| `sorrelhaze-AP-held` | revops-account-plays | PASS | 18 values in 18 rows of account-plays/held.csv match |
| `sorrelhaze-AP-capacity` | revops-account-plays | PASS | Dara Gantley/below range: accounts 34, customers 8, plays 9, this_week 6, deferred 3, median_customer_arr 41620.5 / Esk Veskwick/below range: accounts 32, customers 15, plays 5, this_week 5, deferred 0, median_customer_arr 40026 / Wim Caldcote/below range: accounts 32, customers 9, plays 9, this_week 6, deferred 3, median_customer_arr 33372 |
| `sorrelhaze-AP-holdout` | revops-account-plays | PASS | none present / Dara Gantley/control: 3 rows, expected 3 / Dara Gantley/treatment: 4 rows, expected 4 / Esk Veskwick/control: 1 rows, expected 1 / Esk Veskwick/treatment: 1 rows, expected 1 / Wim Caldcote/control: 3 rows, expected 3 / Wim Caldcote/treatment: 4 rows, expected 4 |
| `sorrelhaze-AP-findings` | revops-account-plays | PASS | value = [7] / value = [1] / value = [4] / value = [18] / value = [3] / value = [7] / value = [11] / value = [13] |
| `sorrelhaze-AP-edges` | revops-account-plays | PASS | 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found  |
| `sorrelhaze-FT-themes` | revops-feedback-themes | PASS | 60 values in 5 rows of feedback-themes/themes.csv match |
| `sorrelhaze-FT-accounts` | revops-feedback-themes | PASS | 148 values in 51 rows of feedback-themes/theme_accounts.csv match |
| `sorrelhaze-FT-trend` | revops-feedback-themes | PASS | 25 values in 5 rows of feedback-themes/trend.csv match |
| `sorrelhaze-FT-links` | revops-feedback-themes | PASS | 117 values in 39 rows of feedback-themes/connections.csv match |
| `sorrelhaze-FT-unmatched` | revops-feedback-themes | PASS | 0 values in 28 rows of feedback-themes/unmatched.csv match / items_after_duplicates = 111 |
| `sorrelhaze-FT-findings` | revops-feedback-themes | PASS | findings: FT-1-1, FT-1-2, FT-1-3, FT-1-4, FT-1-5, FT-4-1, FT-4-2, FT-6-2, FT-SEC-1 / value = [1] / value = [1] / value = [1] / value = [5] / value = [10] / value = [8] / value = [485610.0] / value = [1] / metrics.feedback_match_rate = 0.7477 / metrics.feature_gate_share = 0.3125 |
| `sorrelhaze-PD-findings` | revops-partner-deals | PASS | findings: PD-CRD-2 / value = [1] / evidence = [["OP00041"]] |
| `sorrelhaze-PD-registrations` | revops-partner-deals | PASS | 5 values in 1 rows of partner-deals/registrations.csv match |
| `sorrelhaze-PD-opportunities` | revops-partner-deals | PASS | 300 values in 150 rows of partner-deals/credit_checks.csv match |
| `sorrelhaze-PD-metrics` | revops-partner-deals | PASS | metrics.partner_credit_coverage.won_partner_deals = 1 / metrics.partner_credit_coverage.backed = 1 / metrics.partner_credit_coverage.share = 1.0 / metrics.partner_credit_coverage.value_share = 1.0 / metrics.sourced_pipeline_share.recorded = 0.0 / metrics.registration_conflict_rate.approved = 1 / metrics.registration_conflict_rate.in_conflict = 0 / metrics.registration_conflict_rate.share = 0.0 / m |
| `sorrelhaze-DI-findings` | revops-deal-inspection | PASS | findings: DI-CAT-1, DI-EVD-1, DI-NXT-1, DI-PSH-1, DI-PSH-2, DI-SGN-1, DI-STG-1, DI-STL-1, DI-THR-1, DI-WON-1 / value = [1] / value = [3] / value = [1] / value = [4] / value = [1] / value = [1] / value = [1] / value = [1] / value = [1.0] |
| `sorrelhaze-DI-deals` | revops-deal-inspection | PASS | 157 values in 17 rows of deal-inspection/deals.csv match |
| `sorrelhaze-DI-commit` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `sorrelhaze-DI-quiet` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `sorrelhaze-DI-thread` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present |
| `sorrelhaze-DI-dates` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present / 4/4 found in deal-inspection/deals.csv / none present / 3/3 found in deal-inspection/deals.csv / none present |
| `sorrelhaze-DI-evidence` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present / 4/4 found in deal-inspection/deals.csv / none present |
| `sorrelhaze-DI-won` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / none present / none present |
| `sorrelhaze-DI-asks` | revops-deal-inspection | PASS | asks = 47 / question = ["Read OP00134's evidence for Champion. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00136's evidence for Decision criteria. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00137's evidence for Identified pain. Answer wi |
| `sorrelhaze-BC-ageing` | revops-billing-collections | PASS | 12 values in 3 rows of billing-collections/ar_ageing.csv match |
| `sorrelhaze-BC-ageing-edges` | revops-billing-collections | PASS | 1/1 found in billing-collections/ar_ageing.csv |
| `sorrelhaze-BC-schedule` | revops-billing-collections | PASS | 109 values in 28 rows of billing-collections/contract_billing.csv match |
| `sorrelhaze-BC-first-invoice` | revops-billing-collections | PASS | 70 values in 32 rows of billing-collections/first_invoice.csv match |
| `sorrelhaze-BC-recon` | revops-billing-collections | PASS | 1/1 found in billing-collections/bookings_billings_revenue.csv |
| `sorrelhaze-BC-dso-sample` | revops-billing-collections | PASS | 1/1 found in billing-collections/dso.csv |
| `sorrelhaze-BC-findings` | revops-billing-collections | PASS | Not chased: 1 rows, expected 1 / No owner: 0 rows, expected 0 / Failed payment: 0 rows, expected 0 / Disputed: 1 rows, expected 1 / Unbilled usage: 0 rows, expected 0 / Underbilled usage: 0 rows, expected 0 / Billed above usage: 0 rows, expected 0 / Commitment used up: 0 rows, expected 0 / Early renewal: 0 rows, expected 0 / Slow burn: 0 rows, expected 0 / Schedule underbilled: 0 rows, expected 0  |
| `sorrelhaze-RN-calendar` | revops-renewals | PASS | 245 values in 38 rows of renewals/renewal_calendar.csv match / contracts = 38 / open = 32 / buckets = {"Past renewal": 1, "T-30": 3, "T-60": 2, "T-90": 1, "Later": 26} |
| `sorrelhaze-RN-missed` | revops-renewals | PASS | missed_notice_windows = ["RN-0004", "RN-0005", "RN-0006", "RN-0007", "RN-0014"] / missed_notice_windows = ["RN-0004", "RN-0005", "RN-0006", "RN-0007", "RN-0014"] / missed_notice_windows = ["RN-0004", "RN-0005", "RN-0006", "RN-0007", "RN-0014"] / missed_notice_windows = ["RN-0004", "RN-0005", "RN-0006", "RN-0007", "RN-0014"] / missed_notice_windows = ["RN-0004", "RN-0005", "RN-0006", "RN-0007", "RN |
| `sorrelhaze-RN-deadlines` | revops-renewals | PASS | notices_due_soon = ["RN-0012", "RN-0016"] / notices_due_soon = ["RN-0012", "RN-0016"] / traps.deadline_close = ["RN-0012", "RN-0015", "RN-0018"] / traps.deadline_close = ["RN-0012", "RN-0015", "RN-0018"] / traps.deadline_close = ["RN-0012", "RN-0015", "RN-0018"] |
| `sorrelhaze-RN-byhand` | revops-renewals | PASS | traps.at_risk_if_business_days = ["RN-0019"] / traps.count_by_hand = ["RN-0006", "RN-0015", "RN-0019", "RN-0021"] / traps.count_by_hand = ["RN-0006", "RN-0015", "RN-0019", "RN-0021"] / traps.count_by_hand = ["RN-0006", "RN-0015", "RN-0019", "RN-0021"] / traps.count_by_hand = ["RN-0006", "RN-0015", "RN-0019", "RN-0021"] |
| `sorrelhaze-RN-renewed` | revops-renewals | PASS | 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 3/3 found in renewals/renewal_calendar.csv |
| `sorrelhaze-RN-uplift` | revops-renewals | PASS | 17 values in 33 rows of renewals/uplift.csv match |
| `sorrelhaze-RN-atrisk` | revops-renewals | PASS | 50 values in 18 rows of renewals/at_risk.csv match |
| `sorrelhaze-RN-retention` | revops-renewals | PASS | trailing_12m/2026-Q3: start 762178, nrr_pct 108.5, grr_pct 96.8, logos_start 16, logos_churned 1 / quarter/2026-Q3: start 1425003, nrr_pct 95.4, grr_pct 95.4, logos_start 30, logos_churned 1 / retention.headline.period = "2026-Q3" |

Unplanted findings the skills also reported (natural noise in the simulated CRM, not errors):

- data audit issue counts: bounced_email 1, duplicate_account 10, duplicate_contact 4, duplicate_id 1, email_domain_mismatch 1, field_ownership 1, inactive_contact 1, invalid_email 1, junk_record 1, lost_without_reason 37, orphan 5, past_close_date 4, picklist_sprawl 9, required_field_blank 2, role_mailbox 1, stage_design 1, stale_deal 3, unused_field 3, zero_amount 2
- pipeline deal risks: 9 deals, 7 of them planted
- deal desk rule counts: non_standard_terms 2
- reconciliation exceptions: 3, 3 on planted deals
- ICP prospect tiers: {"Tier 1": 12, "Tier 2": 9, "Tier 3": 36, "Enrich first": 3}
- territory moves: {"balance": 0, "balance_accounts": 0, "roll_up": 0, "held": 0, "handover_notes": 0}

## Tallowfin (`tallowfin`)

| Skill run | Exit |
|---|---|
| revops-pipeline-health-forecast | 0 |
| revops-crm-data-audit | 0 |
| revops-icp-scoring | 0 |
| revops-deal-desk | 0 |
| revops-territories | 0 |
| revops-win-loss | 0 |
| revops-stage-conversion | 0 |
| revops-quota-capacity | 0 |
| revops-account-plays | 0 |
| revops-feedback-themes | 0 |
| revops-dashboards | 0 |
| revops-partner-deals | 0 |
| revops-deal-inspection | 0 |
| revops-billing-collections | 0 |
| revops-renewals | 0 |
| revops-cpq | 0 |
| revops-contract-extract | 0 |
| revops-cpq (over limit) | 0 |

| Finding | Skill | Result | Evidence |
|---|---|---|---|
| `tallowfin-PF-stalled` | revops-pipeline-health-forecast | PASS | 4/4 found in pipeline/deal_risks.csv / 4/4 found in pipeline/deal_risks.csv |
| `tallowfin-DA-stale` | revops-crm-data-audit | PASS | 4/4 found in data-audit/issues.csv |
| `tallowfin-PF-pushed` | revops-pipeline-health-forecast | PASS | 6/6 found in pipeline/deal_risks.csv / 6/6 found in pipeline/deal_risks.csv |
| `tallowfin-DA-pushes` | revops-crm-data-audit | PASS | 6/6 found in data-audit/issues.csv |
| `tallowfin-PF-pastclose` | revops-pipeline-health-forecast | PASS | 4/4 found in pipeline/deal_risks.csv / hygiene.open_past_close = 4 |
| `tallowfin-DA-pastclose` | revops-crm-data-audit | PASS | 4/4 found in data-audit/issues.csv |
| `tallowfin-PF-quietcommit` | revops-pipeline-health-forecast | PASS | 4/4 found in pipeline/deal_risks.csv |
| `tallowfin-PF-commit` | revops-pipeline-health-forecast | PASS | commit_quality.below_goal = true / commit_quality.rate = 0.5671641791044776 |
| `tallowfin-DA-dupdomain` | revops-crm-data-audit | PASS | 3/3 pairs grouped |
| `tallowfin-DA-review` | revops-crm-data-audit | PASS | 1/2 found in data-audit/merge_proposals.csv; missing A9475 (not in file) |
| `tallowfin-DA-hiergap` | revops-crm-data-audit | PASS | 2/2 found in data-audit/issues.csv / not in any merge group |
| `tallowfin-DA-invalid_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `tallowfin-DA-role_mailbox` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `tallowfin-DA-junk_record` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `tallowfin-DA-email_domain_mismatch` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `tallowfin-DA-bounced_email` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `tallowfin-DA-orphan` | revops-crm-data-audit | PASS | 1/1 found in data-audit/issues.csv |
| `tallowfin-DA-inactivecontact` | revops-crm-data-audit | PASS | 1/1 found in data-audit/archive_proposals.csv |
| `tallowfin-DA-dupcontact` | revops-crm-data-audit | PASS | 2/2 pairs grouped |
| `tallowfin-DA-nonext` | revops-crm-data-audit | PASS | 5/5 found in data-audit/issues.csv |
| `tallowfin-PF-nonext` | revops-pipeline-health-forecast | PASS | 5/5 found in pipeline/deal_risks.csv |
| `tallowfin-DA-lossreason` | revops-crm-data-audit | PASS | loss_reasons.share = 0.299 |
| `tallowfin-ICP-pql` | revops-icp-scoring | PASS | 6/6 found in icp/scored_prospects.csv / 6/6 found in icp/scored_prospects.csv |
| `tallowfin-ICP-competitor` | revops-icp-scoring | PASS | 1/1 found in icp/scored_prospects.csv |
| `tallowfin-ICP-thin` | revops-icp-scoring | PASS | 5/5 found in icp/scored_prospects.csv |
| `tallowfin-ICP-model` | revops-icp-scoring | PASS | backtest.passed = true |
| `tallowfin-DD-bunching` | revops-deal-desk | PASS | flagged = [true] |
| `tallowfin-DD-underapproved` | revops-deal-desk | PASS | 6/6 found in deal-desk/deal_checks.csv |
| `tallowfin-DD-unrecognised` | revops-deal-desk | PASS | 2/2 found in deal-desk/deal_checks.csv |
| `tallowfin-DD-repoutlier` | revops-deal-desk | PASS | discounts.rep_outliers = [{"rep": "Aster Quenley", "deals": 21, "avg_discount": 32.9, "vs_team": 2.2}] |
| `tallowfin-DD-freemonths` | revops-deal-desk | PASS | 2/2 found in deal-desk/deal_checks.csv |
| `tallowfin-DD-repeatexception` | revops-deal-desk | PASS | deals = [18] |
| `tallowfin-DD-noexpiry` | revops-deal-desk | PASS | rule_counts.no_discount_expiry = 61 |
| `tallowfin-DD-stalelist` | revops-deal-desk | PASS | 3/3 found in deal-desk/deal_checks.csv |
| `tallowfin-DD-netmath` | revops-deal-desk | PASS | 2/2 found in deal-desk/deal_checks.csv |
| `tallowfin-DD-quarterend` | revops-deal-desk | PASS | discounts.quarter_end.late_avg - discounts.quarter_end.other_avg = 18.3 - 14.4 = 3.9 |
| `tallowfin-DD-recon-noinvoice` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `tallowfin-DD-recon-latestart` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `tallowfin-DD-recon-missinguplift` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `tallowfin-DD-recon-overbill` | revops-deal-desk | PASS | 1/1 found in deal-desk/reconciliation_exceptions.csv |
| `tallowfin-TR-overloaded` | revops-territories | PASS | 1/1 found in territories/balance_scorecard.csv / 1/1 found in territories/moves.csv |
| `tallowfin-TR-ramping` | revops-territories | PASS | 1/1 found in territories/balance_scorecard.csv |
| `tallowfin-TR-concentrated` | revops-territories | PASS | 1/1 found in territories/balance_scorecard.csv |
| `tallowfin-TR-subsidiaries` | revops-territories | PASS | 3/3 found in territories/moves.csv |
| `tallowfin-TR-locks` | revops-territories | PASS | none present |
| `tallowfin-TR-capacity` | revops-territories | PASS | capacity.gap = 16173974.0 |
| `tallowfin-PF-overcall` | revops-pipeline-health-forecast | PASS | verdict = ["over-optimistic"] |
| `tallowfin-PF-latemover` | revops-pipeline-health-forecast | PASS | late_moving = [true, true, true, true, true] |
| `tallowfin-DB-pipeline` | revops-dashboards | PASS | revops-dashboards exit code 0 / dashboard/dashboard.html written |
| `tallowfin-DD-onetimefee` | revops-deal-desk | PASS | none present |
| `tallowfin-DD-fraction` | revops-deal-desk | PASS | data_notes.discount_as_fraction = true |
| `tallowfin-DD-status` | revops-deal-desk | PASS | open_deals = 0 |
| `tallowfin-CPQ-ready` | revops-cpq | PASS | status = ready; approvals pending: 0; problems: [] |
| `tallowfin-CPQ-approval` | revops-cpq | PASS | status = needs_approval; approvals pending: 3; problems: [] |
| `tallowfin-DOC-term` | revops-contract-extract | PASS | payment_terms = 'Net 30' / term_length = '12 months' |
| `tallowfin-DOC-crm` | revops-contract-extract | PASS | document amounts [90804.0, 81600.0] vs CRM 99880 |
| `tallowfin-WL-winrate` | revops-win-loss | PASS | all/all: won 100, lost 246, no_decision 9 |
| `tallowfin-WL-competitors` | revops-win-loss | PASS | Cashcairn: won 0, lost 12, no_decision 0 / Ledgerholm: won 0, lost 12, no_decision 0 |
| `tallowfin-WL-stagelost` | revops-win-loss | PASS | all/all/Discovery: lost 63, no_decision 4 / all/all/Qualified: lost 33, no_decision 0 / all/all/Solution validation: lost 23, no_decision 1 / all/all/Business case: lost 15, no_decision 0 / all/all/Proposal: lost 8, no_decision 0 / all/all/Negotiation: lost 53, no_decision 2 / all/all/Contract sent: lost 51, no_decision 2 |
| `tallowfin-SC-funnel` | revops-stage-conversion | PASS | overall/Discovery: reached 355, won 100, advanced 288 / overall/Qualified: reached 288, won 100, advanced 255 / overall/Solution validation: reached 255, won 100, advanced 231 / overall/Business case: reached 231, won 100, advanced 216 / overall/Proposal: reached 216, won 100, advanced 208 / overall/Negotiation: reached 208, won 100, advanced 153 / overall/Contract sent: reached 153, won 100 |
| `tallowfin-SC-stalled` | revops-stage-conversion | PASS | 4/4 found in stage-conversion/stalled_open_deals.csv |
| `tallowfin-QC-attainment` | revops-quota-capacity | PASS | Bex Heskford: credited 577400, attainment 0.5249 / Kiva Nylmore: credited 1000400, attainment 0.9095 / Tam Orrinhurst: credited 752300, attainment 0.6839 / Aster Quenley: credited 1401600, attainment 1.2742 / Tam Gantholt: credited 908400, attainment 0.8258 / Lark Gantford: credited 1442600, attainment 0.8014 / Bex Ivelridge: credited 654200, attainment 0.3634 / Xan Gantworth: credited 1036400, at |
| `tallowfin-AP-plays` | revops-account-plays | PASS | 942 values in 471 rows of account-plays/plays.csv match |
| `tallowfin-AP-priority` | revops-account-plays | PASS | 1413 values in 471 rows of account-plays/plays.csv match |
| `tallowfin-AP-queue` | revops-account-plays | PASS | 471 values in 471 rows of account-plays/plays.csv match |
| `tallowfin-AP-contacts` | revops-account-plays | PASS | 471 values in 471 rows of account-plays/plays.csv match |
| `tallowfin-AP-headroom` | revops-account-plays | PASS | 1884 values in 471 rows of account-plays/headroom.csv match |
| `tallowfin-AP-held` | revops-account-plays | PASS | 126 values in 126 rows of account-plays/held.csv match |
| `tallowfin-AP-capacity` | revops-account-plays | PASS | Aster Quenley/above range: accounts 52, customers 11, plays 5, this_week 5, deferred 0, median_customer_arr 87643 / Bex Heskford/above range: accounts 53, customers 13, plays 5, this_week 5, deferred 0, median_customer_arr 56958 / Bex Ivelridge/: accounts 33, customers 8, plays 1, this_week 1, deferred 0, median_customer_arr 94725.5 / Cato Stavley/: accounts 37, customers 11, plays 3, this_week 3, |
| `tallowfin-AP-holdout` | revops-account-plays | PASS | none present / Aster Quenley/control: 0 rows, expected 0 / Aster Quenley/treatment: 1 rows, expected 1 / Bex Heskford/control: 1 rows, expected 1 / Bex Heskford/treatment: 2 rows, expected 2 / Bex Ivelridge/control: 0 rows, expected 0 / Bex Ivelridge/treatment: 1 rows, expected 1 / Cato Stavley/control: 1 rows, expected 1 / Cato Stavley/treatment: 2 rows, expected 2 / Ines Ivelholt/control: 1 rows |
| `tallowfin-AP-findings` | revops-account-plays | PASS | value = [17] / value = [8] / value = [20] / value = [31] / value = [25] / value = [38] / value = [41] / value = [49] / id = ["AP-PQA-1"] |
| `tallowfin-AP-edges` | revops-account-plays | PASS | 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found in account-plays/plays.csv / 1/1 found  |
| `tallowfin-FT-themes` | revops-feedback-themes | PASS | 60 values in 5 rows of feedback-themes/themes.csv match |
| `tallowfin-FT-accounts` | revops-feedback-themes | PASS | 681 values in 230 rows of feedback-themes/theme_accounts.csv match |
| `tallowfin-FT-trend` | revops-feedback-themes | PASS | 25 values in 5 rows of feedback-themes/trend.csv match |
| `tallowfin-FT-links` | revops-feedback-themes | PASS | 333 values in 111 rows of feedback-themes/connections.csv match |
| `tallowfin-FT-unmatched` | revops-feedback-themes | PASS | 0 values in 86 rows of feedback-themes/unmatched.csv match / items_after_duplicates = 413 |
| `tallowfin-FT-findings` | revops-feedback-themes | PASS | findings: FT-1-2, FT-1-3, FT-1-4, FT-1-5, FT-4-1, FT-4-2, FT-5-1, FT-6-1, FT-6-2, FT-SEC-1 / value = [1] / value = [1] / value = [1] / value = [5] / value = [33] / value = [67] / value = [2] / value = [8] / value = [2956697.0] / value = [1] / metrics.feedback_match_rate = 0.7918 / metrics.feature_gate_share = 0.2619 |
| `tallowfin-PD-findings` | revops-partner-deals | PASS | findings: PD-CON-1, PD-CON-3, PD-CRD-1, PD-DSC-1, PD-DSC-3, PD-EXP-1, PD-EXP-3, PD-INC-1, PD-REC-2, PD-REC-3, PD-SEC-1, PD-SLA-1, PD-SLA-2, PD-TND-1 / value = [1] / evidence = [["REG-0096"]] / value = [9] / evidence = [["REG-0002", "REG-0005", "REG-0016", "REG-0048", "REG-0052", "REG-0061", "REG-0064", "REG-0069", "REG-0087"]] / value = [1] / evidence = [["OP00392"]] / value = [2] / evidence = [[" |
| `tallowfin-PD-registrations` | revops-partner-deals | FAIL | 486 values in 98 rows of partner-deals/registrations.csv; 3 wrong: REG-0096 business_days_to_decision '1', expected ''; REG-0097 business_days_to_decision '3', expected ''; REG-0098 business_days_to_decision '2', expected '' |
| `tallowfin-PD-opportunities` | revops-partner-deals | PASS | 1022 values in 511 rows of partner-deals/credit_checks.csv match |
| `tallowfin-PD-metrics` | revops-partner-deals | PASS | metrics.partner_credit_coverage.won_partner_deals = 17 / metrics.partner_credit_coverage.backed = 13 / metrics.partner_credit_coverage.share = 0.7647 / metrics.partner_credit_coverage.value_share = 0.7927 / metrics.sourced_pipeline_share.recorded = 0.2015 / metrics.registration_conflict_rate.approved = 94 / metrics.registration_conflict_rate.in_conflict = 9 / metrics.registration_conflict_rate.sha |
| `tallowfin-DI-findings` | revops-deal-inspection | PASS | findings: DI-CAT-1, DI-EVD-1, DI-NXT-1, DI-PSH-1, DI-PSH-2, DI-REC-1, DI-REC-2, DI-SEC-1, DI-SGN-1, DI-STG-1, DI-STL-1, DI-THR-1, DI-VRB-1, DI-WON-1 / value = [2] / value = [4] / value = [14] / value = [4] / value = [1] / value = [1] / value = [20] / value = [2] / value = [3] / value = [1.0] |
| `tallowfin-DI-deals` | revops-deal-inspection | FAIL | 648 values in 71 rows of deal-inspection/deals.csv; 1 wrong: OP00520 buyer_people '1', expected '2' |
| `tallowfin-DI-commit` | revops-deal-inspection | PASS | 20/20 found in deal-inspection/deals.csv / none present |
| `tallowfin-DI-quiet` | revops-deal-inspection | PASS | 3/3 found in deal-inspection/deals.csv / none present |
| `tallowfin-DI-silent` | revops-deal-inspection | PASS | 1/1 found in deal-inspection/deals.csv / 1/1 found in deal-inspection/deals.csv |
| `tallowfin-DI-thread` | revops-deal-inspection | FAIL | 2/2 found in deal-inspection/deals.csv / present: OP00520 |
| `tallowfin-DI-dates` | revops-deal-inspection | PASS | 14/14 found in deal-inspection/deals.csv / none present / 4/4 found in deal-inspection/deals.csv / none present / 4/4 found in deal-inspection/deals.csv / none present |
| `tallowfin-DI-evidence` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present / 37/37 found in deal-inspection/deals.csv / none present |
| `tallowfin-DI-verbal` | revops-deal-inspection | PASS | 2/2 found in deal-inspection/deals.csv / none present |
| `tallowfin-DI-won` | revops-deal-inspection | PASS | 3/3 found in deal-inspection/deals.csv / none present / none present |
| `tallowfin-DI-safety` | revops-deal-inspection | PASS | value = [1] |
| `tallowfin-DI-bridge` | revops-deal-inspection | PASS | reconciliation.balanced = true / 8 values in 4 rows of deal-inspection/reconciliation.csv match / 1/1 found in deal-inspection/deals.csv / none present |
| `tallowfin-DI-asks` | revops-deal-inspection | PASS | asks = 332 / question = ["Read OP00428's evidence for Champion. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00490's evidence for Decision criteria. Answer with a reading (confirmed, partial, missing or contradicted) and the exact words it rests on."] / question = ["Read OP00520's evidence for Decision process. Answer  |
| `tallowfin-BC-ageing` | revops-billing-collections | PASS | 36 values in 9 rows of billing-collections/ar_ageing.csv match |
| `tallowfin-BC-ageing-edges` | revops-billing-collections | PASS | 1/1 found in billing-collections/ar_ageing.csv / 1/1 found in billing-collections/ar_ageing.csv / 1/1 found in billing-collections/ar_ageing.csv |
| `tallowfin-BC-schedule` | revops-billing-collections | PASS | 253 values in 64 rows of billing-collections/contract_billing.csv match |
| `tallowfin-BC-first-invoice` | revops-billing-collections | PASS | 147 values in 64 rows of billing-collections/first_invoice.csv match |
| `tallowfin-BC-terms-long` | revops-billing-collections | PASS | terms_days = [45] |
| `tallowfin-BC-recon` | revops-billing-collections | PASS | 1/1 found in billing-collections/bookings_billings_revenue.csv |
| `tallowfin-BC-dso` | revops-billing-collections | PASS | 2026-10-31/USD: dso_countback 36.61, dso_simple 48.72 |
| `tallowfin-BC-dso-sample` | revops-billing-collections | PASS | 1/1 found in billing-collections/dso.csv |
| `tallowfin-BC-findings` | revops-billing-collections | PASS | Not chased: 1 rows, expected 1 / No owner: 1 rows, expected 1 / Failed payment: 0 rows, expected 0 / Disputed: 1 rows, expected 1 / Unbilled usage: 0 rows, expected 0 / Underbilled usage: 0 rows, expected 0 / Billed above usage: 0 rows, expected 0 / Commitment used up: 0 rows, expected 0 / Early renewal: 0 rows, expected 0 / Slow burn: 0 rows, expected 0 / Schedule underbilled: 0 rows, expected 0  |
| `tallowfin-RN-calendar` | revops-renewals | PASS | 1037 values in 160 rows of renewals/renewal_calendar.csv match / contracts = 160 / open = 138 / buckets = {"Past renewal": 1, "T-30": 7, "T-60": 4, "T-90": 10, "Later": 117} |
| `tallowfin-RN-missed` | revops-renewals | PASS | missed_notice_windows = ["RN-0016", "RN-0017", "RN-0018", "RN-0019", "RN-0020", "RN-0022", "RN-0023", "RN-0024", "RN-0026", "RN-0027", "RN-0028", "RN-0032", "RN-0033", "RN-0034", "RN-0036", "RN-0038"] / missed_notice_windows = ["RN-0016", "RN-0017", "RN-0018", "RN-0019", "RN-0020", "RN-0022", "RN-0023", "RN-0024", "RN-0026", "RN-0027", "RN-0028", "RN-0032", "RN-0033", "RN-0034", "RN-0036", "RN-003 |
| `tallowfin-RN-deadlines` | revops-renewals | PASS | notices_due_soon = ["RN-0044", "RN-0029", "RN-0030", "RN-0041", "RN-0031", "RN-0025"] / notices_due_soon = ["RN-0044", "RN-0029", "RN-0030", "RN-0041", "RN-0031", "RN-0025"] / notices_due_soon = ["RN-0044", "RN-0029", "RN-0030", "RN-0041", "RN-0031", "RN-0025"] / notices_due_soon = ["RN-0044", "RN-0029", "RN-0030", "RN-0041", "RN-0031", "RN-0025"] / notices_due_soon = ["RN-0044", "RN-0029", "RN-00 |
| `tallowfin-RN-byhand` | revops-renewals | PASS | traps.at_risk_if_business_days = ["RN-0035"] / traps.count_by_hand = ["RN-0035", "RN-0060"] / traps.count_by_hand = ["RN-0035", "RN-0060"] / 1/1 found in renewals/renewal_calendar.csv |
| `tallowfin-RN-renewed` | revops-renewals | PASS | 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 1/1 found in renewals/renewal_calendar.csv / 18/18 found in renewals/renewal_calendar.csv |
| `tallowfin-RN-uplift` | revops-renewals | PASS | 84 values in 139 rows of renewals/uplift.csv match |
| `tallowfin-RN-atrisk` | revops-renewals | PASS | 190 values in 82 rows of renewals/at_risk.csv match |
| `tallowfin-RN-retention` | revops-renewals | PASS | trailing_12m/2026-Q3: start 5321249, nrr_pct 100.2, grr_pct 88.6, logos_start 55, logos_churned 7 / quarter/2026-Q3: start 10272775, nrr_pct 101.3, grr_pct 99.1, logos_start 108, logos_churned 1 / retention.headline.period = "2026-Q3" |

Unplanted findings the skills also reported (natural noise in the simulated CRM, not errors):

- data audit issue counts: account_hierarchy 2, bounced_email 1, duplicate_account 8, duplicate_contact 4, email_domain_mismatch 1, field_ownership 1, inactive_contact 1, invalid_email 1, junk_record 1, lost_without_reason 138, no_next_step 5, orphan 1, past_close_date 4, repeat_pushes 10, role_mailbox 1, stage_design 1, stale_deal 39, unused_field 1
- pipeline deal risks: 61 deals, 23 of them planted
- deal desk rule counts: approver_unrecognised 2, effective_discount_tier 2, no_discount_expiry 61, non_standard_terms 22, price_errors 5, under_approved 8
- reconciliation exceptions: 4, 4 on planted deals
- ICP prospect tiers: {"Tier 1": 35, "Tier 2": 65, "Tier 3": 134, "Enrich first": 5, "Excluded": 1}
- territory moves: {"balance": 20, "balance_accounts": 20, "roll_up": 3, "held": 0, "handover_notes": 7}

## Totals by skill

| Skill | Pass | Fail | Not checked |
|---|---|---|---|
| revops-account-plays | 60 | 0 | 0 |
| revops-billing-collections | 51 | 0 | 0 |
| revops-contract-extract | 4 | 0 | 0 |
| revops-cpq | 6 | 0 | 0 |
| revops-crm-data-audit | 98 | 0 | 0 |
| revops-dashboards | 6 | 0 | 0 |
| revops-deal-desk | 42 | 0 | 0 |
| revops-deal-inspection | 58 | 10 | 0 |
| revops-feedback-themes | 36 | 0 | 0 |
| revops-icp-scoring | 27 | 0 | 0 |
| revops-partner-deals | 22 | 3 | 0 |
| revops-pipeline-health-forecast | 31 | 0 | 0 |
| revops-quota-capacity | 6 | 0 | 0 |
| revops-renewals | 50 | 0 | 0 |
| revops-stage-conversion | 12 | 0 | 0 |
| revops-territories | 18 | 0 | 0 |
| revops-win-loss | 19 | 0 | 0 |
