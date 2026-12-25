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
| revops-dashboards | 0 |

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
| revops-dashboards | 0 |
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
| revops-dashboards | 0 |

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
| revops-dashboards | 0 |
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
| revops-dashboards | 0 |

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
| revops-dashboards | 0 |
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
| revops-contract-extract | 4 | 0 | 0 |
| revops-cpq | 6 | 0 | 0 |
| revops-crm-data-audit | 98 | 0 | 0 |
| revops-dashboards | 6 | 0 | 0 |
| revops-deal-desk | 42 | 0 | 0 |
| revops-icp-scoring | 27 | 0 | 0 |
| revops-pipeline-health-forecast | 31 | 0 | 0 |
| revops-quota-capacity | 6 | 0 | 0 |
| revops-stage-conversion | 12 | 0 | 0 |
| revops-territories | 18 | 0 | 0 |
| revops-win-loss | 19 | 0 | 0 |
