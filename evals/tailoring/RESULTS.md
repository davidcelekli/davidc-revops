# Tailoring eval results

Written by `tools/check_tailoring_eval.py` from the keys in `evals/tailoring/keys/`. Checks T1 to T9 are described in that script and in `evals/tailoring/README.md`; a `c` suffix is the same check on the contrast profile. Failures are reported as they are; the keys are not edited to match.

**1656 checks pass, 0 fail; 0 skill runs not discriminating.**

## Brackenfold Freight (`brackenfold`)

Profile: Brackenfold Freight: size Mid-market; motion Hybrid motion / Partner and channel; pricing model Usage-based; offering Software platform; market focus Vertical SaaS. Contrast: Brackenfold Freight (contrast): size Small business (SMB); motion Product-led growth (PLG); pricing model Seat subscription; deal complexity Simple deals.

| Skill | Check | Result | Evidence |
|---|---|---|---|
| revops-pipeline-health-forecast | T1 | PASS | untailored |
| revops-pipeline-health-forecast | T2 | PASS | identical |
| revops-pipeline-health-forecast | T3 | PASS | section under the title |
| revops-pipeline-health-forecast | T4 | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5 | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6 | PASS | 4 of 16 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7 | PASS | found first |
| revops-pipeline-health-forecast | T8 | PASS | 0 closest of 2 in the pool |
| revops-pipeline-health-forecast | T9 | PASS | every gap named |
| revops-pipeline-health-forecast | T3c | PASS | section under the title |
| revops-pipeline-health-forecast | T4c | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5c | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7c | PASS | found first |
| revops-pipeline-health-forecast | T8c | PASS | 0 closest of 2 in the pool |
| revops-pipeline-health-forecast | T9c | PASS | every gap named |
| revops-crm-data-audit | T1 | PASS | untailored |
| revops-crm-data-audit | T2 | PASS | identical |
| revops-crm-data-audit | T3 | PASS | section under the title |
| revops-crm-data-audit | T4 | PASS | findings unchanged |
| revops-crm-data-audit | T5 | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-crm-data-audit | T7 | PASS | found first |
| revops-crm-data-audit | T8 | PASS | 0 closest of 2 in the pool |
| revops-crm-data-audit | T9 | PASS | every gap named |
| revops-crm-data-audit | T3c | PASS | section under the title |
| revops-crm-data-audit | T4c | PASS | findings unchanged |
| revops-crm-data-audit | T5c | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6c | PASS | 4 of 8 fitting wiki lines shown |
| revops-crm-data-audit | T7c | PASS | found first |
| revops-crm-data-audit | T8c | PASS | 0 closest of 2 in the pool |
| revops-crm-data-audit | T9c | PASS | every gap named |
| revops-icp-scoring | T1 | PASS | untailored |
| revops-icp-scoring | T2 | PASS | identical |
| revops-icp-scoring | T3 | PASS | section under the title |
| revops-icp-scoring | T4 | PASS | findings unchanged |
| revops-icp-scoring | T5 | PASS | 4 lines, all fit |
| revops-icp-scoring | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-icp-scoring | T7 | PASS | found first |
| revops-icp-scoring | T8 | PASS | 2 closest of 12 in the pool |
| revops-icp-scoring | T9 | PASS | every gap named |
| revops-icp-scoring | T3c | PASS | section under the title |
| revops-icp-scoring | T4c | PASS | findings unchanged |
| revops-icp-scoring | T5c | PASS | 1 lines, all fit |
| revops-icp-scoring | T6c | PASS | 1 of 1 fitting wiki lines shown |
| revops-icp-scoring | T7c | PASS | found first |
| revops-icp-scoring | T8c | PASS | 0 closest of 12 in the pool |
| revops-icp-scoring | T9c | PASS | every gap named |
| revops-deal-desk | T1 | PASS | untailored |
| revops-deal-desk | T2 | PASS | identical |
| revops-deal-desk | T3 | PASS | section under the title |
| revops-deal-desk | T4 | PASS | findings unchanged |
| revops-deal-desk | T5 | PASS | 4 lines, all fit |
| revops-deal-desk | T6 | PASS | 4 of 15 fitting wiki lines shown |
| revops-deal-desk | T7 | PASS | found first |
| revops-deal-desk | T8 | PASS | 2 closest of 4 in the pool |
| revops-deal-desk | T9 | PASS | every gap named |
| revops-deal-desk | T3c | PASS | section under the title |
| revops-deal-desk | T4c | PASS | findings unchanged |
| revops-deal-desk | T5c | PASS | 4 lines, all fit |
| revops-deal-desk | T6c | PASS | 4 of 11 fitting wiki lines shown |
| revops-deal-desk | T7c | PASS | found first |
| revops-deal-desk | T8c | PASS | 1 closest of 4 in the pool |
| revops-deal-desk | T9c | PASS | every gap named |
| revops-territories | T1 | PASS | untailored |
| revops-territories | T2 | PASS | identical |
| revops-territories | T3 | PASS | section under the title |
| revops-territories | T4 | PASS | findings unchanged |
| revops-territories | T5 | PASS | 4 lines, all fit |
| revops-territories | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-territories | T7 | PASS | found first |
| revops-territories | T8 | PASS | 1 closest of 5 in the pool |
| revops-territories | T9 | PASS | every gap named |
| revops-territories | T3c | PASS | section under the title |
| revops-territories | T4c | PASS | findings unchanged |
| revops-territories | T5c | PASS | 4 lines, all fit |
| revops-territories | T6c | PASS | 4 of 4 fitting wiki lines shown |
| revops-territories | T7c | PASS | found first |
| revops-territories | T8c | PASS | 0 closest of 5 in the pool |
| revops-territories | T9c | PASS | every gap named |
| revops-win-loss | T1 | PASS | untailored |
| revops-win-loss | T2 | PASS | identical |
| revops-win-loss | T3 | PASS | section under the title |
| revops-win-loss | T4 | PASS | findings unchanged |
| revops-win-loss | T5 | PASS | 3 lines, all fit |
| revops-win-loss | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-win-loss | T7 | PASS | found first |
| revops-win-loss | T8 | PASS | 0 closest of 3 in the pool |
| revops-win-loss | T9 | PASS | every gap named |
| revops-win-loss | T3c | PASS | section under the title |
| revops-win-loss | T4c | PASS | findings unchanged |
| revops-win-loss | T5c | PASS | 4 lines, all fit |
| revops-win-loss | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-win-loss | T7c | PASS | found first |
| revops-win-loss | T8c | PASS | 0 closest of 3 in the pool |
| revops-win-loss | T9c | PASS | every gap named |
| revops-stage-conversion | T1 | PASS | untailored |
| revops-stage-conversion | T2 | PASS | identical |
| revops-stage-conversion | T3 | PASS | section under the title |
| revops-stage-conversion | T4 | PASS | findings unchanged |
| revops-stage-conversion | T5 | PASS | 4 lines, all fit |
| revops-stage-conversion | T6 | PASS | 4 of 4 fitting wiki lines shown |
| revops-stage-conversion | T7 | PASS | found first |
| revops-stage-conversion | T8 | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9 | PASS | every gap named |
| revops-stage-conversion | T3c | PASS | section under the title |
| revops-stage-conversion | T4c | PASS | findings unchanged |
| revops-stage-conversion | T5c | PASS | 3 lines, all fit |
| revops-stage-conversion | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-stage-conversion | T7c | PASS | found first |
| revops-stage-conversion | T8c | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9c | PASS | every gap named |
| revops-quota-capacity | T1 | PASS | untailored |
| revops-quota-capacity | T2 | PASS | identical |
| revops-quota-capacity | T3 | PASS | section under the title |
| revops-quota-capacity | T4 | PASS | findings unchanged |
| revops-quota-capacity | T5 | PASS | 4 lines, all fit |
| revops-quota-capacity | T6 | PASS | 4 of 9 fitting wiki lines shown |
| revops-quota-capacity | T7 | PASS | found first |
| revops-quota-capacity | T8 | PASS | 0 closest of 3 in the pool |
| revops-quota-capacity | T9 | PASS | every gap named |
| revops-quota-capacity | T3c | PASS | section under the title |
| revops-quota-capacity | T4c | PASS | findings unchanged |
| revops-quota-capacity | T5c | PASS | 4 lines, all fit |
| revops-quota-capacity | T6c | PASS | 4 of 6 fitting wiki lines shown |
| revops-quota-capacity | T7c | PASS | found first |
| revops-quota-capacity | T8c | PASS | 0 closest of 3 in the pool |
| revops-quota-capacity | T9c | PASS | every gap named |
| revops-account-plays | T1 | PASS | untailored |
| revops-account-plays | T2 | PASS | identical |
| revops-account-plays | T3 | PASS | section under the title |
| revops-account-plays | T4 | PASS | findings unchanged |
| revops-account-plays | T5 | PASS | 4 lines, all fit |
| revops-account-plays | T6 | PASS | 4 of 17 fitting wiki lines shown |
| revops-account-plays | T7 | PASS | found first |
| revops-account-plays | T8 | PASS | 2 closest of 11 in the pool |
| revops-account-plays | T9 | PASS | every gap named |
| revops-account-plays | T3c | PASS | section under the title |
| revops-account-plays | T4c | PASS | findings unchanged |
| revops-account-plays | T5c | PASS | 4 lines, all fit |
| revops-account-plays | T6c | PASS | 4 of 11 fitting wiki lines shown |
| revops-account-plays | T7c | PASS | found first |
| revops-account-plays | T8c | PASS | 0 closest of 11 in the pool |
| revops-account-plays | T9c | PASS | every gap named |
| revops-feedback-themes | T1 | PASS | untailored |
| revops-feedback-themes | T2 | PASS | identical |
| revops-feedback-themes | T3 | PASS | section under the title |
| revops-feedback-themes | T4 | PASS | findings unchanged |
| revops-feedback-themes | T5 | PASS | 3 lines, all fit |
| revops-feedback-themes | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-feedback-themes | T7 | PASS | found first |
| revops-feedback-themes | T8 | PASS | 2 closest of 5 in the pool |
| revops-feedback-themes | T9 | PASS | every gap named |
| revops-feedback-themes | T3c | PASS | section under the title |
| revops-feedback-themes | T4c | PASS | findings unchanged |
| revops-feedback-themes | T5c | PASS | 2 lines, all fit |
| revops-feedback-themes | T6c | PASS | 2 of 2 fitting wiki lines shown |
| revops-feedback-themes | T7c | PASS | found first |
| revops-feedback-themes | T8c | PASS | 0 closest of 5 in the pool |
| revops-feedback-themes | T9c | PASS | every gap named |
| revops-partner-deals | T1 | PASS | untailored |
| revops-partner-deals | T2 | PASS | identical |
| revops-partner-deals | T3 | PASS | section under the title |
| revops-partner-deals | T4 | PASS | findings unchanged |
| revops-partner-deals | T5 | PASS | 4 lines, all fit |
| revops-partner-deals | T6 | PASS | 4 of 14 fitting wiki lines shown |
| revops-partner-deals | T7 | PASS | found first |
| revops-partner-deals | T8 | PASS | 2 closest of 12 in the pool |
| revops-partner-deals | T9 | PASS | every gap named |
| revops-partner-deals | T3c | PASS | section under the title |
| revops-partner-deals | T4c | PASS | findings unchanged |
| revops-partner-deals | T5c | PASS | 4 lines, all fit |
| revops-partner-deals | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-partner-deals | T7c | PASS | found first |
| revops-partner-deals | T8c | PASS | 0 closest of 12 in the pool |
| revops-partner-deals | T9c | PASS | every gap named |
| revops-deal-inspection | T1 | PASS | untailored |
| revops-deal-inspection | T2 | PASS | identical |
| revops-deal-inspection | T3 | PASS | section under the title |
| revops-deal-inspection | T4 | PASS | findings unchanged |
| revops-deal-inspection | T5 | PASS | 4 lines, all fit |
| revops-deal-inspection | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-deal-inspection | T7 | PASS | found first |
| revops-deal-inspection | T8 | PASS | 2 closest of 10 in the pool |
| revops-deal-inspection | T9 | PASS | every gap named |
| revops-deal-inspection | T3c | PASS | section under the title |
| revops-deal-inspection | T4c | PASS | findings unchanged |
| revops-deal-inspection | T5c | PASS | 4 lines, all fit |
| revops-deal-inspection | T6c | PASS | 4 of 8 fitting wiki lines shown |
| revops-deal-inspection | T7c | PASS | found first |
| revops-deal-inspection | T8c | PASS | 0 closest of 10 in the pool |
| revops-deal-inspection | T9c | PASS | every gap named |
| revops-billing-collections | T1 | PASS | untailored |
| revops-billing-collections | T2 | PASS | identical |
| revops-billing-collections | T3 | PASS | section under the title |
| revops-billing-collections | T4 | PASS | findings unchanged |
| revops-billing-collections | T5 | PASS | 4 lines, all fit |
| revops-billing-collections | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-billing-collections | T7 | PASS | found first |
| revops-billing-collections | T8 | PASS | 2 closest of 8 in the pool |
| revops-billing-collections | T9 | PASS | every gap named |
| revops-billing-collections | T3c | PASS | section under the title |
| revops-billing-collections | T4c | PASS | findings unchanged |
| revops-billing-collections | T5c | PASS | 4 lines, all fit |
| revops-billing-collections | T6c | PASS | 4 of 7 fitting wiki lines shown |
| revops-billing-collections | T7c | PASS | found first |
| revops-billing-collections | T8c | PASS | 1 closest of 8 in the pool |
| revops-billing-collections | T9c | PASS | every gap named |
| revops-renewals | T1 | PASS | untailored |
| revops-renewals | T2 | PASS | identical |
| revops-renewals | T3 | PASS | section under the title |
| revops-renewals | T4 | PASS | findings unchanged |
| revops-renewals | T5 | PASS | 4 lines, all fit |
| revops-renewals | T6 | PASS | 4 of 16 fitting wiki lines shown |
| revops-renewals | T7 | PASS | found first |
| revops-renewals | T8 | PASS | 2 closest of 7 in the pool |
| revops-renewals | T9 | PASS | every gap named |
| revops-renewals | T3c | PASS | section under the title |
| revops-renewals | T4c | PASS | findings unchanged |
| revops-renewals | T5c | PASS | 4 lines, all fit |
| revops-renewals | T6c | PASS | 4 of 10 fitting wiki lines shown |
| revops-renewals | T7c | PASS | found first |
| revops-renewals | T8c | PASS | 1 closest of 7 in the pool |
| revops-renewals | T9c | PASS | every gap named |
| revops-lead-lifecycle | T1 | PASS | untailored |
| revops-lead-lifecycle | T2 | PASS | identical |
| revops-lead-lifecycle | T3 | PASS | section under the title |
| revops-lead-lifecycle | T4 | PASS | findings unchanged |
| revops-lead-lifecycle | T5 | PASS | 4 lines, all fit |
| revops-lead-lifecycle | T6 | PASS | 4 of 8 fitting wiki lines shown |
| revops-lead-lifecycle | T7 | PASS | found first |
| revops-lead-lifecycle | T8 | PASS | 2 closest of 8 in the pool |
| revops-lead-lifecycle | T9 | PASS | every gap named |
| revops-lead-lifecycle | T3c | PASS | section under the title |
| revops-lead-lifecycle | T4c | PASS | findings unchanged |
| revops-lead-lifecycle | T5c | PASS | 2 lines, all fit |
| revops-lead-lifecycle | T6c | PASS | 2 of 2 fitting wiki lines shown |
| revops-lead-lifecycle | T7c | PASS | found first |
| revops-lead-lifecycle | T8c | PASS | 0 closest of 8 in the pool |
| revops-lead-lifecycle | T9c | PASS | every gap named |
| revops-marketing-performance | T1 | PASS | untailored |
| revops-marketing-performance | T2 | PASS | identical |
| revops-marketing-performance | T3 | PASS | section under the title |
| revops-marketing-performance | T4 | PASS | findings unchanged |
| revops-marketing-performance | T5 | PASS | 4 lines, all fit |
| revops-marketing-performance | T6 | PASS | 4 of 8 fitting wiki lines shown |
| revops-marketing-performance | T7 | PASS | found first |
| revops-marketing-performance | T8 | PASS | 2 closest of 7 in the pool |
| revops-marketing-performance | T9 | PASS | every gap named |
| revops-marketing-performance | T3c | PASS | section under the title |
| revops-marketing-performance | T4c | PASS | findings unchanged |
| revops-marketing-performance | T5c | PASS | 4 lines, all fit |
| revops-marketing-performance | T6c | PASS | 4 of 6 fitting wiki lines shown |
| revops-marketing-performance | T7c | PASS | found first |
| revops-marketing-performance | T8c | PASS | 0 closest of 7 in the pool |
| revops-marketing-performance | T9c | PASS | every gap named |
| revops-onboarding-support | T1 | PASS | untailored |
| revops-onboarding-support | T2 | PASS | identical |
| revops-onboarding-support | T3 | PASS | section under the title |
| revops-onboarding-support | T4 | PASS | findings unchanged |
| revops-onboarding-support | T5 | PASS | 4 lines, all fit |
| revops-onboarding-support | T6 | PASS | 4 of 13 fitting wiki lines shown |
| revops-onboarding-support | T7 | PASS | found first |
| revops-onboarding-support | T8 | PASS | 2 closest of 13 in the pool |
| revops-onboarding-support | T9 | PASS | every gap named |
| revops-onboarding-support | T3c | PASS | section under the title |
| revops-onboarding-support | T4c | PASS | findings unchanged |
| revops-onboarding-support | T5c | PASS | 4 lines, all fit |
| revops-onboarding-support | T6c | PASS | 4 of 12 fitting wiki lines shown |
| revops-onboarding-support | T7c | PASS | found first |
| revops-onboarding-support | T8c | PASS | 0 closest of 13 in the pool |
| revops-onboarding-support | T9c | PASS | every gap named |

## Corvaneth Health (`corvaneth`)

Profile: Corvaneth Health: size Mid-market; motion Field sales; pricing model Services-heavy; offering Software platform; deal complexity Complex deals; data sensitivity Sensitive data; market focus Vertical SaaS. Contrast: Corvaneth Health (contrast): size Small business (SMB); motion Product-led growth (PLG); pricing model Usage-based; deal complexity Simple deals.

| Skill | Check | Result | Evidence |
|---|---|---|---|
| revops-pipeline-health-forecast | T1 | PASS | untailored |
| revops-pipeline-health-forecast | T2 | PASS | identical |
| revops-pipeline-health-forecast | T3 | PASS | section under the title |
| revops-pipeline-health-forecast | T4 | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5 | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6 | PASS | 4 of 13 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7 | PASS | found first |
| revops-pipeline-health-forecast | T8 | PASS | 0 closest of 2 in the pool |
| revops-pipeline-health-forecast | T9 | PASS | every gap named |
| revops-pipeline-health-forecast | T3c | PASS | section under the title |
| revops-pipeline-health-forecast | T4c | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5c | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6c | PASS | 4 of 14 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7c | PASS | found first |
| revops-pipeline-health-forecast | T8c | PASS | 0 closest of 2 in the pool |
| revops-pipeline-health-forecast | T9c | PASS | every gap named |
| revops-crm-data-audit | T1 | PASS | untailored |
| revops-crm-data-audit | T2 | PASS | identical |
| revops-crm-data-audit | T3 | PASS | section under the title |
| revops-crm-data-audit | T4 | PASS | findings unchanged |
| revops-crm-data-audit | T5 | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6 | PASS | 4 of 8 fitting wiki lines shown |
| revops-crm-data-audit | T7 | PASS | found first |
| revops-crm-data-audit | T8 | PASS | 1 closest of 3 in the pool |
| revops-crm-data-audit | T9 | PASS | every gap named |
| revops-crm-data-audit | T3c | PASS | section under the title |
| revops-crm-data-audit | T4c | PASS | findings unchanged |
| revops-crm-data-audit | T5c | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6c | PASS | 4 of 12 fitting wiki lines shown |
| revops-crm-data-audit | T7c | PASS | found first |
| revops-crm-data-audit | T8c | PASS | 0 closest of 3 in the pool |
| revops-crm-data-audit | T9c | PASS | every gap named |
| revops-icp-scoring | T1 | PASS | untailored |
| revops-icp-scoring | T2 | PASS | identical |
| revops-icp-scoring | T3 | PASS | section under the title |
| revops-icp-scoring | T4 | PASS | findings unchanged |
| revops-icp-scoring | T5 | PASS | 3 lines, all fit |
| revops-icp-scoring | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-icp-scoring | T7 | PASS | found first |
| revops-icp-scoring | T8 | PASS | 0 closest of 8 in the pool |
| revops-icp-scoring | T9 | PASS | every gap named |
| revops-icp-scoring | T3c | PASS | section under the title |
| revops-icp-scoring | T4c | PASS | findings unchanged |
| revops-icp-scoring | T5c | PASS | 3 lines, all fit |
| revops-icp-scoring | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-icp-scoring | T7c | PASS | found first |
| revops-icp-scoring | T8c | PASS | 1 closest of 8 in the pool |
| revops-icp-scoring | T9c | PASS | every gap named |
| revops-deal-desk | T1 | PASS | untailored |
| revops-deal-desk | T2 | PASS | identical |
| revops-deal-desk | T3 | PASS | section under the title |
| revops-deal-desk | T4 | PASS | findings unchanged |
| revops-deal-desk | T5 | PASS | 4 lines, all fit |
| revops-deal-desk | T6 | PASS | 4 of 17 fitting wiki lines shown |
| revops-deal-desk | T7 | PASS | found first |
| revops-deal-desk | T8 | PASS | 2 closest of 5 in the pool |
| revops-deal-desk | T9 | PASS | every gap named |
| revops-deal-desk | T3c | PASS | section under the title |
| revops-deal-desk | T4c | PASS | findings unchanged |
| revops-deal-desk | T5c | PASS | 4 lines, all fit |
| revops-deal-desk | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-deal-desk | T7c | PASS | found first |
| revops-deal-desk | T8c | PASS | 1 closest of 5 in the pool |
| revops-deal-desk | T9c | PASS | every gap named |
| revops-territories | T1 | PASS | untailored |
| revops-territories | T2 | PASS | identical |
| revops-territories | T3 | PASS | section under the title |
| revops-territories | T4 | PASS | findings unchanged |
| revops-territories | T5 | PASS | 3 lines, all fit |
| revops-territories | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-territories | T7 | PASS | found first |
| revops-territories | T8 | PASS | 0 closest of 11 in the pool |
| revops-territories | T9 | PASS | every gap named |
| revops-territories | T3c | PASS | section under the title |
| revops-territories | T4c | PASS | findings unchanged |
| revops-territories | T5c | PASS | 4 lines, all fit |
| revops-territories | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-territories | T7c | PASS | found first |
| revops-territories | T8c | PASS | 1 closest of 11 in the pool |
| revops-territories | T9c | PASS | every gap named |
| revops-win-loss | T1 | PASS | untailored |
| revops-win-loss | T2 | PASS | identical |
| revops-win-loss | T3 | PASS | section under the title |
| revops-win-loss | T4 | PASS | findings unchanged |
| revops-win-loss | T5 | PASS | 2 lines, all fit |
| revops-win-loss | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-win-loss | T7 | PASS | found first |
| revops-win-loss | T8 | PASS | 0 closest of 4 in the pool |
| revops-win-loss | T9 | PASS | every gap named |
| revops-win-loss | T3c | PASS | section under the title |
| revops-win-loss | T4c | PASS | findings unchanged |
| revops-win-loss | T5c | PASS | 4 lines, all fit |
| revops-win-loss | T6c | PASS | 4 of 7 fitting wiki lines shown |
| revops-win-loss | T7c | PASS | found first |
| revops-win-loss | T8c | PASS | 0 closest of 4 in the pool |
| revops-win-loss | T9c | PASS | every gap named |
| revops-stage-conversion | T1 | PASS | untailored |
| revops-stage-conversion | T2 | PASS | identical |
| revops-stage-conversion | T3 | PASS | section under the title |
| revops-stage-conversion | T4 | PASS | findings unchanged |
| revops-stage-conversion | T5 | PASS | 3 lines, all fit |
| revops-stage-conversion | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-stage-conversion | T7 | PASS | found first |
| revops-stage-conversion | T8 | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9 | PASS | every gap named |
| revops-stage-conversion | T3c | PASS | section under the title |
| revops-stage-conversion | T4c | PASS | findings unchanged |
| revops-stage-conversion | T5c | PASS | 4 lines, all fit |
| revops-stage-conversion | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-stage-conversion | T7c | PASS | found first |
| revops-stage-conversion | T8c | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9c | PASS | every gap named |
| revops-quota-capacity | T1 | PASS | untailored |
| revops-quota-capacity | T2 | PASS | identical |
| revops-quota-capacity | T3 | PASS | section under the title |
| revops-quota-capacity | T4 | PASS | findings unchanged |
| revops-quota-capacity | T5 | PASS | 4 lines, all fit |
| revops-quota-capacity | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-quota-capacity | T7 | PASS | found first |
| revops-quota-capacity | T8 | PASS | 0 closest of 2 in the pool |
| revops-quota-capacity | T9 | PASS | every gap named |
| revops-quota-capacity | T3c | PASS | section under the title |
| revops-quota-capacity | T4c | PASS | findings unchanged |
| revops-quota-capacity | T5c | PASS | 4 lines, all fit |
| revops-quota-capacity | T6c | PASS | 4 of 8 fitting wiki lines shown |
| revops-quota-capacity | T7c | PASS | found first |
| revops-quota-capacity | T8c | PASS | 0 closest of 2 in the pool |
| revops-quota-capacity | T9c | PASS | every gap named |
| revops-account-plays | T1 | PASS | untailored |
| revops-account-plays | T2 | PASS | identical |
| revops-account-plays | T3 | PASS | section under the title |
| revops-account-plays | T4 | PASS | findings unchanged |
| revops-account-plays | T5 | PASS | 4 lines, all fit |
| revops-account-plays | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-account-plays | T7 | PASS | found first |
| revops-account-plays | T8 | PASS | 1 closest of 11 in the pool |
| revops-account-plays | T9 | PASS | every gap named |
| revops-account-plays | T3c | PASS | section under the title |
| revops-account-plays | T4c | PASS | findings unchanged |
| revops-account-plays | T5c | PASS | 4 lines, all fit |
| revops-account-plays | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-account-plays | T7c | PASS | found first |
| revops-account-plays | T8c | PASS | 1 closest of 11 in the pool |
| revops-account-plays | T9c | PASS | every gap named |
| revops-feedback-themes | T1 | PASS | untailored |
| revops-feedback-themes | T2 | PASS | identical |
| revops-feedback-themes | T3 | PASS | section under the title |
| revops-feedback-themes | T4 | PASS | findings unchanged |
| revops-feedback-themes | T5 | PASS | 3 lines, all fit |
| revops-feedback-themes | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-feedback-themes | T7 | PASS | found first |
| revops-feedback-themes | T8 | PASS | 2 closest of 5 in the pool |
| revops-feedback-themes | T9 | PASS | every gap named |
| revops-feedback-themes | T3c | PASS | section under the title |
| revops-feedback-themes | T4c | PASS | findings unchanged |
| revops-feedback-themes | T5c | PASS | 3 lines, all fit |
| revops-feedback-themes | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-feedback-themes | T7c | PASS | found first |
| revops-feedback-themes | T8c | PASS | 0 closest of 5 in the pool |
| revops-feedback-themes | T9c | PASS | every gap named |
| revops-partner-deals | T1 | PASS | untailored |
| revops-partner-deals | T2 | PASS | identical |
| revops-partner-deals | T3 | PASS | section under the title |
| revops-partner-deals | T4 | PASS | findings unchanged |
| revops-partner-deals | T5 | PASS | 4 lines, all fit |
| revops-partner-deals | T6 | PASS | 4 of 13 fitting wiki lines shown |
| revops-partner-deals | T7 | PASS | found first |
| revops-partner-deals | T8 | PASS | 2 closest of 11 in the pool |
| revops-partner-deals | T9 | PASS | every gap named |
| revops-partner-deals | T3c | PASS | section under the title |
| revops-partner-deals | T4c | PASS | findings unchanged |
| revops-partner-deals | T5c | PASS | 4 lines, all fit |
| revops-partner-deals | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-partner-deals | T7c | PASS | found first |
| revops-partner-deals | T8c | PASS | 0 closest of 11 in the pool |
| revops-partner-deals | T9c | PASS | every gap named |
| revops-deal-inspection | T1 | PASS | untailored |
| revops-deal-inspection | T2 | PASS | identical |
| revops-deal-inspection | T3 | PASS | section under the title |
| revops-deal-inspection | T4 | PASS | findings unchanged |
| revops-deal-inspection | T5 | PASS | 4 lines, all fit |
| revops-deal-inspection | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-deal-inspection | T7 | PASS | found first |
| revops-deal-inspection | T8 | PASS | 2 closest of 9 in the pool |
| revops-deal-inspection | T9 | PASS | every gap named |
| revops-deal-inspection | T3c | PASS | section under the title |
| revops-deal-inspection | T4c | PASS | findings unchanged |
| revops-deal-inspection | T5c | PASS | 4 lines, all fit |
| revops-deal-inspection | T6c | PASS | 4 of 11 fitting wiki lines shown |
| revops-deal-inspection | T7c | PASS | found first |
| revops-deal-inspection | T8c | PASS | 0 closest of 9 in the pool |
| revops-deal-inspection | T9c | PASS | every gap named |
| revops-billing-collections | T1 | PASS | untailored |
| revops-billing-collections | T2 | PASS | identical |
| revops-billing-collections | T3 | PASS | section under the title |
| revops-billing-collections | T4 | PASS | findings unchanged |
| revops-billing-collections | T5 | PASS | 4 lines, all fit |
| revops-billing-collections | T6 | PASS | 4 of 7 fitting wiki lines shown |
| revops-billing-collections | T7 | PASS | found first |
| revops-billing-collections | T8 | PASS | 2 closest of 6 in the pool |
| revops-billing-collections | T9 | PASS | every gap named |
| revops-billing-collections | T3c | PASS | section under the title |
| revops-billing-collections | T4c | PASS | findings unchanged |
| revops-billing-collections | T5c | PASS | 4 lines, all fit |
| revops-billing-collections | T6c | PASS | 4 of 11 fitting wiki lines shown |
| revops-billing-collections | T7c | PASS | found first |
| revops-billing-collections | T8c | PASS | 1 closest of 6 in the pool |
| revops-billing-collections | T9c | PASS | every gap named |
| revops-renewals | T1 | PASS | untailored |
| revops-renewals | T2 | PASS | identical |
| revops-renewals | T3 | PASS | section under the title |
| revops-renewals | T4 | PASS | findings unchanged |
| revops-renewals | T5 | PASS | 4 lines, all fit |
| revops-renewals | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-renewals | T7 | PASS | found first |
| revops-renewals | T8 | PASS | 1 closest of 4 in the pool |
| revops-renewals | T9 | PASS | every gap named |
| revops-renewals | T3c | PASS | section under the title |
| revops-renewals | T4c | PASS | findings unchanged |
| revops-renewals | T5c | PASS | 4 lines, all fit |
| revops-renewals | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-renewals | T7c | PASS | found first |
| revops-renewals | T8c | PASS | 0 closest of 4 in the pool |
| revops-renewals | T9c | PASS | every gap named |
| revops-lead-lifecycle | T1 | PASS | untailored |
| revops-lead-lifecycle | T2 | PASS | identical |
| revops-lead-lifecycle | T3 | PASS | section under the title |
| revops-lead-lifecycle | T4 | PASS | findings unchanged |
| revops-lead-lifecycle | T5 | PASS | 4 lines, all fit |
| revops-lead-lifecycle | T6 | PASS | 4 of 9 fitting wiki lines shown |
| revops-lead-lifecycle | T7 | PASS | found first |
| revops-lead-lifecycle | T8 | PASS | 2 closest of 10 in the pool |
| revops-lead-lifecycle | T9 | PASS | every gap named |
| revops-lead-lifecycle | T3c | PASS | section under the title |
| revops-lead-lifecycle | T4c | PASS | findings unchanged |
| revops-lead-lifecycle | T5c | PASS | 3 lines, all fit |
| revops-lead-lifecycle | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-lead-lifecycle | T7c | PASS | found first |
| revops-lead-lifecycle | T8c | PASS | 0 closest of 10 in the pool |
| revops-lead-lifecycle | T9c | PASS | every gap named |
| revops-marketing-performance | T1 | PASS | untailored |
| revops-marketing-performance | T2 | PASS | identical |
| revops-marketing-performance | T3 | PASS | section under the title |
| revops-marketing-performance | T4 | PASS | findings unchanged |
| revops-marketing-performance | T5 | PASS | 4 lines, all fit |
| revops-marketing-performance | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-marketing-performance | T7 | PASS | found first |
| revops-marketing-performance | T8 | PASS | 1 closest of 5 in the pool |
| revops-marketing-performance | T9 | PASS | every gap named |
| revops-marketing-performance | T3c | PASS | section under the title |
| revops-marketing-performance | T4c | PASS | findings unchanged |
| revops-marketing-performance | T5c | PASS | 4 lines, all fit |
| revops-marketing-performance | T6c | PASS | 4 of 8 fitting wiki lines shown |
| revops-marketing-performance | T7c | PASS | found first |
| revops-marketing-performance | T8c | PASS | 0 closest of 5 in the pool |
| revops-marketing-performance | T9c | PASS | every gap named |
| revops-onboarding-support | T1 | PASS | untailored |
| revops-onboarding-support | T2 | PASS | identical |
| revops-onboarding-support | T3 | PASS | section under the title |
| revops-onboarding-support | T4 | PASS | findings unchanged |
| revops-onboarding-support | T5 | PASS | 4 lines, all fit |
| revops-onboarding-support | T6 | PASS | 4 of 14 fitting wiki lines shown |
| revops-onboarding-support | T7 | PASS | found first |
| revops-onboarding-support | T8 | PASS | 2 closest of 12 in the pool |
| revops-onboarding-support | T9 | PASS | every gap named |
| revops-onboarding-support | T3c | PASS | section under the title |
| revops-onboarding-support | T4c | PASS | findings unchanged |
| revops-onboarding-support | T5c | PASS | 4 lines, all fit |
| revops-onboarding-support | T6c | PASS | 4 of 16 fitting wiki lines shown |
| revops-onboarding-support | T7c | PASS | found first |
| revops-onboarding-support | T8c | PASS | 0 closest of 12 in the pool |
| revops-onboarding-support | T9c | PASS | every gap named |

## Pebbleward (`pebbleward`)

Profile: Pebbleward: size Mid-market; motion Inside sales / Product-led growth (PLG); pricing model Seat subscription; offering Software platform; deal complexity Simple deals; data sensitivity Sensitive data; market focus Horizontal SaaS. Contrast: Pebbleward (contrast): size Enterprise; motion Field sales; pricing model Usage-based; deal complexity Complex deals.

| Skill | Check | Result | Evidence |
|---|---|---|---|
| revops-pipeline-health-forecast | T1 | PASS | untailored |
| revops-pipeline-health-forecast | T2 | PASS | identical |
| revops-pipeline-health-forecast | T3 | PASS | section under the title |
| revops-pipeline-health-forecast | T4 | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5 | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7 | PASS | found first |
| revops-pipeline-health-forecast | T8 | PASS | 0 closest of 2 in the pool |
| revops-pipeline-health-forecast | T9 | PASS | every gap named |
| revops-pipeline-health-forecast | T3c | PASS | section under the title |
| revops-pipeline-health-forecast | T4c | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5c | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6c | PASS | 4 of 20 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7c | PASS | found first |
| revops-pipeline-health-forecast | T8c | PASS | 1 closest of 2 in the pool |
| revops-pipeline-health-forecast | T9c | PASS | every gap named |
| revops-crm-data-audit | T1 | PASS | untailored |
| revops-crm-data-audit | T2 | PASS | identical |
| revops-crm-data-audit | T3 | PASS | section under the title |
| revops-crm-data-audit | T4 | PASS | findings unchanged |
| revops-crm-data-audit | T5 | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-crm-data-audit | T7 | PASS | found first |
| revops-crm-data-audit | T8 | PASS | 0 closest of 2 in the pool |
| revops-crm-data-audit | T9 | PASS | every gap named |
| revops-crm-data-audit | T3c | PASS | section under the title |
| revops-crm-data-audit | T4c | PASS | findings unchanged |
| revops-crm-data-audit | T5c | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6c | PASS | 4 of 13 fitting wiki lines shown |
| revops-crm-data-audit | T7c | PASS | found first |
| revops-crm-data-audit | T8c | PASS | 0 closest of 2 in the pool |
| revops-crm-data-audit | T9c | PASS | every gap named |
| revops-icp-scoring | T1 | PASS | untailored |
| revops-icp-scoring | T2 | PASS | identical |
| revops-icp-scoring | T3 | PASS | section under the title |
| revops-icp-scoring | T4 | PASS | findings unchanged |
| revops-icp-scoring | T5 | PASS | 2 lines, all fit |
| revops-icp-scoring | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-icp-scoring | T7 | PASS | found first |
| revops-icp-scoring | T8 | PASS | 0 closest of 7 in the pool |
| revops-icp-scoring | T9 | PASS | every gap named |
| revops-icp-scoring | T3c | PASS | section under the title |
| revops-icp-scoring | T4c | PASS | findings unchanged |
| revops-icp-scoring | T5c | PASS | 4 lines, all fit |
| revops-icp-scoring | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-icp-scoring | T7c | PASS | found first |
| revops-icp-scoring | T8c | PASS | 2 closest of 7 in the pool |
| revops-icp-scoring | T9c | PASS | every gap named |
| revops-deal-desk | T1 | PASS | untailored |
| revops-deal-desk | T2 | PASS | identical |
| revops-deal-desk | T3 | PASS | section under the title |
| revops-deal-desk | T4 | PASS | findings unchanged |
| revops-deal-desk | T5 | PASS | 4 lines, all fit |
| revops-deal-desk | T6 | PASS | 4 of 20 fitting wiki lines shown |
| revops-deal-desk | T7 | PASS | found first |
| revops-deal-desk | T8 | PASS | 2 closest of 4 in the pool |
| revops-deal-desk | T9 | PASS | every gap named |
| revops-deal-desk | T3c | PASS | section under the title |
| revops-deal-desk | T4c | PASS | findings unchanged |
| revops-deal-desk | T5c | PASS | 4 lines, all fit |
| revops-deal-desk | T6c | PASS | 4 of 17 fitting wiki lines shown |
| revops-deal-desk | T7c | PASS | found first |
| revops-deal-desk | T8c | PASS | 0 closest of 4 in the pool |
| revops-deal-desk | T9c | PASS | every gap named |
| revops-territories | T1 | PASS | untailored |
| revops-territories | T2 | PASS | identical |
| revops-territories | T3 | PASS | section under the title |
| revops-territories | T4 | PASS | findings unchanged |
| revops-territories | T5 | PASS | 4 lines, all fit |
| revops-territories | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-territories | T7 | PASS | found first |
| revops-territories | T8 | PASS | 0 closest of 2 in the pool |
| revops-territories | T9 | PASS | every gap named |
| revops-territories | T3c | PASS | section under the title |
| revops-territories | T4c | PASS | findings unchanged |
| revops-territories | T5c | PASS | 4 lines, all fit |
| revops-territories | T6c | PASS | 4 of 6 fitting wiki lines shown |
| revops-territories | T7c | PASS | found first |
| revops-territories | T8c | PASS | 0 closest of 2 in the pool |
| revops-territories | T9c | PASS | every gap named |
| revops-win-loss | T1 | PASS | untailored |
| revops-win-loss | T2 | PASS | identical |
| revops-win-loss | T3 | PASS | section under the title |
| revops-win-loss | T4 | PASS | findings unchanged |
| revops-win-loss | T5 | PASS | 4 lines, all fit |
| revops-win-loss | T6 | PASS | 4 of 6 fitting wiki lines shown |
| revops-win-loss | T7 | PASS | found first |
| revops-win-loss | T8 | PASS | 0 closest of 3 in the pool |
| revops-win-loss | T9 | PASS | every gap named |
| revops-win-loss | T3c | PASS | section under the title |
| revops-win-loss | T4c | PASS | findings unchanged |
| revops-win-loss | T5c | PASS | 4 lines, all fit |
| revops-win-loss | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-win-loss | T7c | PASS | found first |
| revops-win-loss | T8c | PASS | 0 closest of 3 in the pool |
| revops-win-loss | T9c | PASS | every gap named |
| revops-stage-conversion | T1 | PASS | untailored |
| revops-stage-conversion | T2 | PASS | identical |
| revops-stage-conversion | T3 | PASS | section under the title |
| revops-stage-conversion | T4 | PASS | findings unchanged |
| revops-stage-conversion | T5 | PASS | 4 lines, all fit |
| revops-stage-conversion | T6 | PASS | 4 of 4 fitting wiki lines shown |
| revops-stage-conversion | T7 | PASS | found first |
| revops-stage-conversion | T8 | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9 | PASS | every gap named |
| revops-stage-conversion | T3c | PASS | section under the title |
| revops-stage-conversion | T4c | PASS | findings unchanged |
| revops-stage-conversion | T5c | PASS | 4 lines, all fit |
| revops-stage-conversion | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-stage-conversion | T7c | PASS | found first |
| revops-stage-conversion | T8c | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9c | PASS | every gap named |
| revops-quota-capacity | T1 | PASS | untailored |
| revops-quota-capacity | T2 | PASS | identical |
| revops-quota-capacity | T3 | PASS | section under the title |
| revops-quota-capacity | T4 | PASS | findings unchanged |
| revops-quota-capacity | T5 | PASS | 4 lines, all fit |
| revops-quota-capacity | T6 | PASS | 4 of 6 fitting wiki lines shown |
| revops-quota-capacity | T7 | PASS | found first |
| revops-quota-capacity | T8 | PASS | 0 closest of 6 in the pool |
| revops-quota-capacity | T9 | PASS | every gap named |
| revops-quota-capacity | T3c | PASS | section under the title |
| revops-quota-capacity | T4c | PASS | findings unchanged |
| revops-quota-capacity | T5c | PASS | 4 lines, all fit |
| revops-quota-capacity | T6c | PASS | 4 of 10 fitting wiki lines shown |
| revops-quota-capacity | T7c | PASS | found first |
| revops-quota-capacity | T8c | PASS | 2 closest of 6 in the pool |
| revops-quota-capacity | T9c | PASS | every gap named |
| revops-account-plays | T1 | PASS | untailored |
| revops-account-plays | T2 | PASS | identical |
| revops-account-plays | T3 | PASS | section under the title |
| revops-account-plays | T4 | PASS | findings unchanged |
| revops-account-plays | T5 | PASS | 4 lines, all fit |
| revops-account-plays | T6 | PASS | 4 of 14 fitting wiki lines shown |
| revops-account-plays | T7 | PASS | found first |
| revops-account-plays | T8 | PASS | 0 closest of 11 in the pool |
| revops-account-plays | T9 | PASS | every gap named |
| revops-account-plays | T3c | PASS | section under the title |
| revops-account-plays | T4c | PASS | findings unchanged |
| revops-account-plays | T5c | PASS | 4 lines, all fit |
| revops-account-plays | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-account-plays | T7c | PASS | found first |
| revops-account-plays | T8c | PASS | 2 closest of 11 in the pool |
| revops-account-plays | T9c | PASS | every gap named |
| revops-feedback-themes | T1 | PASS | untailored |
| revops-feedback-themes | T2 | PASS | identical |
| revops-feedback-themes | T3 | PASS | section under the title |
| revops-feedback-themes | T4 | PASS | findings unchanged |
| revops-feedback-themes | T5 | PASS | 3 lines, all fit |
| revops-feedback-themes | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-feedback-themes | T7 | PASS | found first |
| revops-feedback-themes | T8 | PASS | 2 closest of 5 in the pool |
| revops-feedback-themes | T9 | PASS | every gap named |
| revops-feedback-themes | T3c | PASS | section under the title |
| revops-feedback-themes | T4c | PASS | findings unchanged |
| revops-feedback-themes | T5c | PASS | 4 lines, all fit |
| revops-feedback-themes | T6c | PASS | 4 of 4 fitting wiki lines shown |
| revops-feedback-themes | T7c | PASS | found first |
| revops-feedback-themes | T8c | PASS | 0 closest of 5 in the pool |
| revops-feedback-themes | T9c | PASS | every gap named |
| revops-partner-deals | T1 | PASS | untailored |
| revops-partner-deals | T2 | PASS | identical |
| revops-partner-deals | T3 | PASS | section under the title |
| revops-partner-deals | T4 | PASS | findings unchanged |
| revops-partner-deals | T5 | PASS | 4 lines, all fit |
| revops-partner-deals | T6 | PASS | 4 of 11 fitting wiki lines shown |
| revops-partner-deals | T7 | PASS | found first |
| revops-partner-deals | T8 | PASS | 0 closest of 9 in the pool |
| revops-partner-deals | T9 | PASS | every gap named |
| revops-partner-deals | T3c | PASS | section under the title |
| revops-partner-deals | T4c | PASS | findings unchanged |
| revops-partner-deals | T5c | PASS | 4 lines, all fit |
| revops-partner-deals | T6c | PASS | 4 of 13 fitting wiki lines shown |
| revops-partner-deals | T7c | PASS | found first |
| revops-partner-deals | T8c | PASS | 2 closest of 9 in the pool |
| revops-partner-deals | T9c | PASS | every gap named |
| revops-deal-inspection | T1 | PASS | untailored |
| revops-deal-inspection | T2 | PASS | identical |
| revops-deal-inspection | T3 | PASS | section under the title |
| revops-deal-inspection | T4 | PASS | findings unchanged |
| revops-deal-inspection | T5 | PASS | 4 lines, all fit |
| revops-deal-inspection | T6 | PASS | 4 of 11 fitting wiki lines shown |
| revops-deal-inspection | T7 | PASS | found first |
| revops-deal-inspection | T8 | PASS | 2 closest of 9 in the pool |
| revops-deal-inspection | T9 | PASS | every gap named |
| revops-deal-inspection | T3c | PASS | section under the title |
| revops-deal-inspection | T4c | PASS | findings unchanged |
| revops-deal-inspection | T5c | PASS | 4 lines, all fit |
| revops-deal-inspection | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-deal-inspection | T7c | PASS | found first |
| revops-deal-inspection | T8c | PASS | 2 closest of 9 in the pool |
| revops-deal-inspection | T9c | PASS | every gap named |
| revops-billing-collections | T1 | PASS | untailored |
| revops-billing-collections | T2 | PASS | identical |
| revops-billing-collections | T3 | PASS | section under the title |
| revops-billing-collections | T4 | PASS | findings unchanged |
| revops-billing-collections | T5 | PASS | 4 lines, all fit |
| revops-billing-collections | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-billing-collections | T7 | PASS | found first |
| revops-billing-collections | T8 | PASS | 2 closest of 4 in the pool |
| revops-billing-collections | T9 | PASS | every gap named |
| revops-billing-collections | T3c | PASS | section under the title |
| revops-billing-collections | T4c | PASS | findings unchanged |
| revops-billing-collections | T5c | PASS | 4 lines, all fit |
| revops-billing-collections | T6c | PASS | 4 of 14 fitting wiki lines shown |
| revops-billing-collections | T7c | PASS | found first |
| revops-billing-collections | T8c | PASS | 1 closest of 4 in the pool |
| revops-billing-collections | T9c | PASS | every gap named |
| revops-renewals | T1 | PASS | untailored |
| revops-renewals | T2 | PASS | identical |
| revops-renewals | T3 | PASS | section under the title |
| revops-renewals | T4 | PASS | findings unchanged |
| revops-renewals | T5 | PASS | 4 lines, all fit |
| revops-renewals | T6 | PASS | 4 of 15 fitting wiki lines shown |
| revops-renewals | T7 | PASS | found first |
| revops-renewals | T8 | PASS | 2 closest of 4 in the pool |
| revops-renewals | T9 | PASS | every gap named |
| revops-renewals | T3c | PASS | section under the title |
| revops-renewals | T4c | PASS | findings unchanged |
| revops-renewals | T5c | PASS | 4 lines, all fit |
| revops-renewals | T6c | PASS | 4 of 16 fitting wiki lines shown |
| revops-renewals | T7c | PASS | found first |
| revops-renewals | T8c | PASS | 1 closest of 4 in the pool |
| revops-renewals | T9c | PASS | every gap named |
| revops-lead-lifecycle | T1 | PASS | untailored |
| revops-lead-lifecycle | T2 | PASS | identical |
| revops-lead-lifecycle | T3 | PASS | section under the title |
| revops-lead-lifecycle | T4 | PASS | findings unchanged |
| revops-lead-lifecycle | T5 | PASS | 4 lines, all fit |
| revops-lead-lifecycle | T6 | PASS | 4 of 7 fitting wiki lines shown |
| revops-lead-lifecycle | T7 | PASS | found first |
| revops-lead-lifecycle | T8 | PASS | 1 closest of 8 in the pool |
| revops-lead-lifecycle | T9 | PASS | every gap named |
| revops-lead-lifecycle | T3c | PASS | section under the title |
| revops-lead-lifecycle | T4c | PASS | findings unchanged |
| revops-lead-lifecycle | T5c | PASS | 4 lines, all fit |
| revops-lead-lifecycle | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-lead-lifecycle | T7c | PASS | found first |
| revops-lead-lifecycle | T8c | PASS | 2 closest of 8 in the pool |
| revops-lead-lifecycle | T9c | PASS | every gap named |
| revops-marketing-performance | T1 | PASS | untailored |
| revops-marketing-performance | T2 | PASS | identical |
| revops-marketing-performance | T3 | PASS | section under the title |
| revops-marketing-performance | T4 | PASS | findings unchanged |
| revops-marketing-performance | T5 | PASS | 4 lines, all fit |
| revops-marketing-performance | T6 | PASS | 4 of 9 fitting wiki lines shown |
| revops-marketing-performance | T7 | PASS | found first |
| revops-marketing-performance | T8 | PASS | 1 closest of 10 in the pool |
| revops-marketing-performance | T9 | PASS | every gap named |
| revops-marketing-performance | T3c | PASS | section under the title |
| revops-marketing-performance | T4c | PASS | findings unchanged |
| revops-marketing-performance | T5c | PASS | 4 lines, all fit |
| revops-marketing-performance | T6c | PASS | 4 of 7 fitting wiki lines shown |
| revops-marketing-performance | T7c | PASS | found first |
| revops-marketing-performance | T8c | PASS | 2 closest of 10 in the pool |
| revops-marketing-performance | T9c | PASS | every gap named |
| revops-onboarding-support | T1 | PASS | untailored |
| revops-onboarding-support | T2 | PASS | identical |
| revops-onboarding-support | T3 | PASS | section under the title |
| revops-onboarding-support | T4 | PASS | findings unchanged |
| revops-onboarding-support | T5 | PASS | 4 lines, all fit |
| revops-onboarding-support | T6 | PASS | 4 of 16 fitting wiki lines shown |
| revops-onboarding-support | T7 | PASS | found first |
| revops-onboarding-support | T8 | PASS | 2 closest of 12 in the pool |
| revops-onboarding-support | T9 | PASS | every gap named |
| revops-onboarding-support | T3c | PASS | section under the title |
| revops-onboarding-support | T4c | PASS | findings unchanged |
| revops-onboarding-support | T5c | PASS | 4 lines, all fit |
| revops-onboarding-support | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-onboarding-support | T7c | PASS | found first |
| revops-onboarding-support | T8c | PASS | 2 closest of 12 in the pool |
| revops-onboarding-support | T9c | PASS | every gap named |

## Quillmesh (`quillmesh`)

Profile: Quillmesh: size Mid-market; motion Product-led growth (PLG); pricing model Hybrid pricing; offering Software platform; deal complexity Simple deals; market focus Horizontal SaaS. Contrast: Quillmesh (contrast): size Enterprise; motion Field sales; pricing model Seat subscription; deal complexity Complex deals.

| Skill | Check | Result | Evidence |
|---|---|---|---|
| revops-pipeline-health-forecast | T1 | PASS | untailored |
| revops-pipeline-health-forecast | T2 | PASS | identical |
| revops-pipeline-health-forecast | T3 | PASS | section under the title |
| revops-pipeline-health-forecast | T4 | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5 | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7 | PASS | found first |
| revops-pipeline-health-forecast | T8 | PASS | 0 closest of 2 in the pool |
| revops-pipeline-health-forecast | T9 | PASS | every gap named |
| revops-pipeline-health-forecast | T3c | PASS | section under the title |
| revops-pipeline-health-forecast | T4c | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5c | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6c | PASS | 4 of 14 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7c | PASS | found first |
| revops-pipeline-health-forecast | T8c | PASS | 1 closest of 2 in the pool |
| revops-pipeline-health-forecast | T9c | PASS | every gap named |
| revops-crm-data-audit | T1 | PASS | untailored |
| revops-crm-data-audit | T2 | PASS | identical |
| revops-crm-data-audit | T3 | PASS | section under the title |
| revops-crm-data-audit | T4 | PASS | findings unchanged |
| revops-crm-data-audit | T5 | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-crm-data-audit | T7 | PASS | found first |
| revops-crm-data-audit | T8 | PASS | 1 closest of 3 in the pool |
| revops-crm-data-audit | T9 | PASS | every gap named |
| revops-crm-data-audit | T3c | PASS | section under the title |
| revops-crm-data-audit | T4c | PASS | findings unchanged |
| revops-crm-data-audit | T5c | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-crm-data-audit | T7c | PASS | found first |
| revops-crm-data-audit | T8c | PASS | 1 closest of 3 in the pool |
| revops-crm-data-audit | T9c | PASS | every gap named |
| revops-icp-scoring | T1 | PASS | untailored |
| revops-icp-scoring | T2 | PASS | identical |
| revops-icp-scoring | T3 | PASS | section under the title |
| revops-icp-scoring | T4 | PASS | findings unchanged |
| revops-icp-scoring | T5 | PASS | 2 lines, all fit |
| revops-icp-scoring | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-icp-scoring | T7 | PASS | found first |
| revops-icp-scoring | T8 | PASS | 1 closest of 8 in the pool |
| revops-icp-scoring | T9 | PASS | every gap named |
| revops-icp-scoring | T3c | PASS | section under the title |
| revops-icp-scoring | T4c | PASS | findings unchanged |
| revops-icp-scoring | T5c | PASS | 3 lines, all fit |
| revops-icp-scoring | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-icp-scoring | T7c | PASS | found first |
| revops-icp-scoring | T8c | PASS | 1 closest of 8 in the pool |
| revops-icp-scoring | T9c | PASS | every gap named |
| revops-deal-desk | T1 | PASS | untailored |
| revops-deal-desk | T2 | PASS | identical |
| revops-deal-desk | T3 | PASS | section under the title |
| revops-deal-desk | T4 | PASS | findings unchanged |
| revops-deal-desk | T5 | PASS | 4 lines, all fit |
| revops-deal-desk | T6 | PASS | 4 of 17 fitting wiki lines shown |
| revops-deal-desk | T7 | PASS | found first |
| revops-deal-desk | T8 | PASS | 2 closest of 4 in the pool |
| revops-deal-desk | T9 | PASS | every gap named |
| revops-deal-desk | T3c | PASS | section under the title |
| revops-deal-desk | T4c | PASS | findings unchanged |
| revops-deal-desk | T5c | PASS | 4 lines, all fit |
| revops-deal-desk | T6c | PASS | 4 of 13 fitting wiki lines shown |
| revops-deal-desk | T7c | PASS | found first |
| revops-deal-desk | T8c | PASS | 1 closest of 4 in the pool |
| revops-deal-desk | T9c | PASS | every gap named |
| revops-territories | T1 | PASS | untailored |
| revops-territories | T2 | PASS | identical |
| revops-territories | T3 | PASS | section under the title |
| revops-territories | T4 | PASS | findings unchanged |
| revops-territories | T5 | PASS | 4 lines, all fit |
| revops-territories | T6 | PASS | 4 of 4 fitting wiki lines shown |
| revops-territories | T7 | PASS | found first |
| revops-territories | T8 | PASS | 1 closest of 11 in the pool |
| revops-territories | T9 | PASS | every gap named |
| revops-territories | T3c | PASS | section under the title |
| revops-territories | T4c | PASS | findings unchanged |
| revops-territories | T5c | PASS | 3 lines, all fit |
| revops-territories | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-territories | T7c | PASS | found first |
| revops-territories | T8c | PASS | 2 closest of 11 in the pool |
| revops-territories | T9c | PASS | every gap named |
| revops-win-loss | T1 | PASS | untailored |
| revops-win-loss | T2 | PASS | identical |
| revops-win-loss | T3 | PASS | section under the title |
| revops-win-loss | T4 | PASS | findings unchanged |
| revops-win-loss | T5 | PASS | 4 lines, all fit |
| revops-win-loss | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-win-loss | T7 | PASS | found first |
| revops-win-loss | T8 | PASS | 0 closest of 4 in the pool |
| revops-win-loss | T9 | PASS | every gap named |
| revops-win-loss | T3c | PASS | section under the title |
| revops-win-loss | T4c | PASS | findings unchanged |
| revops-win-loss | T5c | PASS | 3 lines, all fit |
| revops-win-loss | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-win-loss | T7c | PASS | found first |
| revops-win-loss | T8c | PASS | 0 closest of 4 in the pool |
| revops-win-loss | T9c | PASS | every gap named |
| revops-stage-conversion | T1 | PASS | untailored |
| revops-stage-conversion | T2 | PASS | identical |
| revops-stage-conversion | T3 | PASS | section under the title |
| revops-stage-conversion | T4 | PASS | findings unchanged |
| revops-stage-conversion | T5 | PASS | 3 lines, all fit |
| revops-stage-conversion | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-stage-conversion | T7 | PASS | found first |
| revops-stage-conversion | T8 | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9 | PASS | every gap named |
| revops-stage-conversion | T3c | PASS | section under the title |
| revops-stage-conversion | T4c | PASS | findings unchanged |
| revops-stage-conversion | T5c | PASS | 3 lines, all fit |
| revops-stage-conversion | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-stage-conversion | T7c | PASS | found first |
| revops-stage-conversion | T8c | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9c | PASS | every gap named |
| revops-quota-capacity | T1 | PASS | untailored |
| revops-quota-capacity | T2 | PASS | identical |
| revops-quota-capacity | T3 | PASS | section under the title |
| revops-quota-capacity | T4 | PASS | findings unchanged |
| revops-quota-capacity | T5 | PASS | 4 lines, all fit |
| revops-quota-capacity | T6 | PASS | 4 of 6 fitting wiki lines shown |
| revops-quota-capacity | T7 | PASS | found first |
| revops-quota-capacity | T8 | PASS | 1 closest of 5 in the pool |
| revops-quota-capacity | T9 | PASS | every gap named |
| revops-quota-capacity | T3c | PASS | section under the title |
| revops-quota-capacity | T4c | PASS | findings unchanged |
| revops-quota-capacity | T5c | PASS | 4 lines, all fit |
| revops-quota-capacity | T6c | PASS | 4 of 6 fitting wiki lines shown |
| revops-quota-capacity | T7c | PASS | found first |
| revops-quota-capacity | T8c | PASS | 2 closest of 5 in the pool |
| revops-quota-capacity | T9c | PASS | every gap named |
| revops-account-plays | T1 | PASS | untailored |
| revops-account-plays | T2 | PASS | identical |
| revops-account-plays | T3 | PASS | section under the title |
| revops-account-plays | T4 | PASS | findings unchanged |
| revops-account-plays | T5 | PASS | 4 lines, all fit |
| revops-account-plays | T6 | PASS | 4 of 16 fitting wiki lines shown |
| revops-account-plays | T7 | PASS | found first |
| revops-account-plays | T8 | PASS | 1 closest of 11 in the pool |
| revops-account-plays | T9 | PASS | every gap named |
| revops-account-plays | T3c | PASS | section under the title |
| revops-account-plays | T4c | PASS | findings unchanged |
| revops-account-plays | T5c | PASS | 4 lines, all fit |
| revops-account-plays | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-account-plays | T7c | PASS | found first |
| revops-account-plays | T8c | PASS | 2 closest of 11 in the pool |
| revops-account-plays | T9c | PASS | every gap named |
| revops-feedback-themes | T1 | PASS | untailored |
| revops-feedback-themes | T2 | PASS | identical |
| revops-feedback-themes | T3 | PASS | section under the title |
| revops-feedback-themes | T4 | PASS | findings unchanged |
| revops-feedback-themes | T5 | PASS | 4 lines, all fit |
| revops-feedback-themes | T6 | PASS | 4 of 4 fitting wiki lines shown |
| revops-feedback-themes | T7 | PASS | found first |
| revops-feedback-themes | T8 | PASS | 2 closest of 5 in the pool |
| revops-feedback-themes | T9 | PASS | every gap named |
| revops-feedback-themes | T3c | PASS | section under the title |
| revops-feedback-themes | T4c | PASS | findings unchanged |
| revops-feedback-themes | T5c | PASS | 3 lines, all fit |
| revops-feedback-themes | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-feedback-themes | T7c | PASS | found first |
| revops-feedback-themes | T8c | PASS | 0 closest of 5 in the pool |
| revops-feedback-themes | T9c | PASS | every gap named |
| revops-partner-deals | T1 | PASS | untailored |
| revops-partner-deals | T2 | PASS | identical |
| revops-partner-deals | T3 | PASS | section under the title |
| revops-partner-deals | T4 | PASS | findings unchanged |
| revops-partner-deals | T5 | PASS | 4 lines, all fit |
| revops-partner-deals | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-partner-deals | T7 | PASS | found first |
| revops-partner-deals | T8 | PASS | 1 closest of 11 in the pool |
| revops-partner-deals | T9 | PASS | every gap named |
| revops-partner-deals | T3c | PASS | section under the title |
| revops-partner-deals | T4c | PASS | findings unchanged |
| revops-partner-deals | T5c | PASS | 4 lines, all fit |
| revops-partner-deals | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-partner-deals | T7c | PASS | found first |
| revops-partner-deals | T8c | PASS | 2 closest of 11 in the pool |
| revops-partner-deals | T9c | PASS | every gap named |
| revops-deal-inspection | T1 | PASS | untailored |
| revops-deal-inspection | T2 | PASS | identical |
| revops-deal-inspection | T3 | PASS | section under the title |
| revops-deal-inspection | T4 | PASS | findings unchanged |
| revops-deal-inspection | T5 | PASS | 4 lines, all fit |
| revops-deal-inspection | T6 | PASS | 4 of 9 fitting wiki lines shown |
| revops-deal-inspection | T7 | PASS | found first |
| revops-deal-inspection | T8 | PASS | 2 closest of 10 in the pool |
| revops-deal-inspection | T9 | PASS | every gap named |
| revops-deal-inspection | T3c | PASS | section under the title |
| revops-deal-inspection | T4c | PASS | findings unchanged |
| revops-deal-inspection | T5c | PASS | 4 lines, all fit |
| revops-deal-inspection | T6c | PASS | 4 of 12 fitting wiki lines shown |
| revops-deal-inspection | T7c | PASS | found first |
| revops-deal-inspection | T8c | PASS | 2 closest of 10 in the pool |
| revops-deal-inspection | T9c | PASS | every gap named |
| revops-billing-collections | T1 | PASS | untailored |
| revops-billing-collections | T2 | PASS | identical |
| revops-billing-collections | T3 | PASS | section under the title |
| revops-billing-collections | T4 | PASS | findings unchanged |
| revops-billing-collections | T5 | PASS | 4 lines, all fit |
| revops-billing-collections | T6 | PASS | 4 of 11 fitting wiki lines shown |
| revops-billing-collections | T7 | PASS | found first |
| revops-billing-collections | T8 | PASS | 2 closest of 7 in the pool |
| revops-billing-collections | T9 | PASS | every gap named |
| revops-billing-collections | T3c | PASS | section under the title |
| revops-billing-collections | T4c | PASS | findings unchanged |
| revops-billing-collections | T5c | PASS | 4 lines, all fit |
| revops-billing-collections | T6c | PASS | 4 of 10 fitting wiki lines shown |
| revops-billing-collections | T7c | PASS | found first |
| revops-billing-collections | T8c | PASS | 1 closest of 7 in the pool |
| revops-billing-collections | T9c | PASS | every gap named |
| revops-renewals | T1 | PASS | untailored |
| revops-renewals | T2 | PASS | identical |
| revops-renewals | T3 | PASS | section under the title |
| revops-renewals | T4 | PASS | findings unchanged |
| revops-renewals | T5 | PASS | 4 lines, all fit |
| revops-renewals | T6 | PASS | 4 of 17 fitting wiki lines shown |
| revops-renewals | T7 | PASS | found first |
| revops-renewals | T8 | PASS | 2 closest of 7 in the pool |
| revops-renewals | T9 | PASS | every gap named |
| revops-renewals | T3c | PASS | section under the title |
| revops-renewals | T4c | PASS | findings unchanged |
| revops-renewals | T5c | PASS | 4 lines, all fit |
| revops-renewals | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-renewals | T7c | PASS | found first |
| revops-renewals | T8c | PASS | 2 closest of 7 in the pool |
| revops-renewals | T9c | PASS | every gap named |
| revops-lead-lifecycle | T1 | PASS | untailored |
| revops-lead-lifecycle | T2 | PASS | identical |
| revops-lead-lifecycle | T3 | PASS | section under the title |
| revops-lead-lifecycle | T4 | PASS | findings unchanged |
| revops-lead-lifecycle | T5 | PASS | 4 lines, all fit |
| revops-lead-lifecycle | T6 | PASS | 4 of 6 fitting wiki lines shown |
| revops-lead-lifecycle | T7 | PASS | found first |
| revops-lead-lifecycle | T8 | PASS | 0 closest of 7 in the pool |
| revops-lead-lifecycle | T9 | PASS | every gap named |
| revops-lead-lifecycle | T3c | PASS | section under the title |
| revops-lead-lifecycle | T4c | PASS | findings unchanged |
| revops-lead-lifecycle | T5c | PASS | 4 lines, all fit |
| revops-lead-lifecycle | T6c | PASS | 4 of 8 fitting wiki lines shown |
| revops-lead-lifecycle | T7c | PASS | found first |
| revops-lead-lifecycle | T8c | PASS | 2 closest of 7 in the pool |
| revops-lead-lifecycle | T9c | PASS | every gap named |
| revops-marketing-performance | T1 | PASS | untailored |
| revops-marketing-performance | T2 | PASS | identical |
| revops-marketing-performance | T3 | PASS | section under the title |
| revops-marketing-performance | T4 | PASS | findings unchanged |
| revops-marketing-performance | T5 | PASS | 4 lines, all fit |
| revops-marketing-performance | T6 | PASS | 4 of 9 fitting wiki lines shown |
| revops-marketing-performance | T7 | PASS | found first |
| revops-marketing-performance | T8 | PASS | 2 closest of 10 in the pool |
| revops-marketing-performance | T9 | PASS | every gap named |
| revops-marketing-performance | T3c | PASS | section under the title |
| revops-marketing-performance | T4c | PASS | findings unchanged |
| revops-marketing-performance | T5c | PASS | 4 lines, all fit |
| revops-marketing-performance | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-marketing-performance | T7c | PASS | found first |
| revops-marketing-performance | T8c | PASS | 2 closest of 10 in the pool |
| revops-marketing-performance | T9c | PASS | every gap named |
| revops-onboarding-support | T1 | PASS | untailored |
| revops-onboarding-support | T2 | PASS | identical |
| revops-onboarding-support | T3 | PASS | section under the title |
| revops-onboarding-support | T4 | PASS | findings unchanged |
| revops-onboarding-support | T5 | PASS | 4 lines, all fit |
| revops-onboarding-support | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-onboarding-support | T7 | PASS | found first |
| revops-onboarding-support | T8 | PASS | 2 closest of 13 in the pool |
| revops-onboarding-support | T9 | PASS | every gap named |
| revops-onboarding-support | T3c | PASS | section under the title |
| revops-onboarding-support | T4c | PASS | findings unchanged |
| revops-onboarding-support | T5c | PASS | 4 lines, all fit |
| revops-onboarding-support | T6c | PASS | 4 of 11 fitting wiki lines shown |
| revops-onboarding-support | T7c | PASS | found first |
| revops-onboarding-support | T8c | PASS | 2 closest of 13 in the pool |
| revops-onboarding-support | T9c | PASS | every gap named |

## Sorrelhaze Data (`sorrelhaze`)

Profile: Sorrelhaze Data: size Early-stage; pricing model Services-heavy; offering Professional services. Contrast: Sorrelhaze Data (contrast): size Enterprise; motion Product-led growth (PLG); pricing model Usage-based; offering API product.

| Skill | Check | Result | Evidence |
|---|---|---|---|
| revops-pipeline-health-forecast | T1 | PASS | untailored |
| revops-pipeline-health-forecast | T2 | PASS | identical |
| revops-pipeline-health-forecast | T3 | PASS | section under the title |
| revops-pipeline-health-forecast | T4 | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5 | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6 | PASS | 4 of 8 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7 | PASS | found first |
| revops-pipeline-health-forecast | T8 | PASS | 0 closest of 3 in the pool |
| revops-pipeline-health-forecast | T9 | PASS | every gap named |
| revops-pipeline-health-forecast | T3c | PASS | section under the title |
| revops-pipeline-health-forecast | T4c | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5c | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6c | PASS | 4 of 20 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7c | PASS | found first |
| revops-pipeline-health-forecast | T8c | PASS | 1 closest of 3 in the pool |
| revops-pipeline-health-forecast | T9c | PASS | every gap named |
| revops-crm-data-audit | T1 | PASS | untailored |
| revops-crm-data-audit | T2 | PASS | identical |
| revops-crm-data-audit | T3 | PASS | section under the title |
| revops-crm-data-audit | T4 | PASS | findings unchanged |
| revops-crm-data-audit | T5 | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6 | PASS | 4 of 6 fitting wiki lines shown |
| revops-crm-data-audit | T7 | PASS | found first |
| revops-crm-data-audit | T8 | PASS | 0 closest of 3 in the pool |
| revops-crm-data-audit | T9 | PASS | every gap named |
| revops-crm-data-audit | T3c | PASS | section under the title |
| revops-crm-data-audit | T4c | PASS | findings unchanged |
| revops-crm-data-audit | T5c | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6c | PASS | 4 of 19 fitting wiki lines shown |
| revops-crm-data-audit | T7c | PASS | found first |
| revops-crm-data-audit | T8c | PASS | 0 closest of 3 in the pool |
| revops-crm-data-audit | T9c | PASS | every gap named |
| revops-icp-scoring | T1 | PASS | untailored |
| revops-icp-scoring | T2 | PASS | identical |
| revops-icp-scoring | T3 | PASS | section under the title |
| revops-icp-scoring | T4 | PASS | findings unchanged |
| revops-icp-scoring | T5 | PASS | 1 lines, all fit |
| revops-icp-scoring | T6 | PASS | 1 of 1 fitting wiki lines shown |
| revops-icp-scoring | T7 | PASS | found first |
| revops-icp-scoring | T8 | PASS | 0 closest of 7 in the pool |
| revops-icp-scoring | T9 | PASS | every gap named |
| revops-icp-scoring | T3c | PASS | section under the title |
| revops-icp-scoring | T4c | PASS | findings unchanged |
| revops-icp-scoring | T5c | PASS | 4 lines, all fit |
| revops-icp-scoring | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-icp-scoring | T7c | PASS | found first |
| revops-icp-scoring | T8c | PASS | 2 closest of 7 in the pool |
| revops-icp-scoring | T9c | PASS | every gap named |
| revops-deal-desk | T1 | PASS | untailored |
| revops-deal-desk | T2 | PASS | identical |
| revops-deal-desk | T3 | PASS | section under the title |
| revops-deal-desk | T4 | PASS | findings unchanged |
| revops-deal-desk | T5 | PASS | 4 lines, all fit |
| revops-deal-desk | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-deal-desk | T7 | PASS | found first |
| revops-deal-desk | T8 | PASS | 0 closest of 3 in the pool |
| revops-deal-desk | T9 | PASS | every gap named |
| revops-deal-desk | T3c | PASS | section under the title |
| revops-deal-desk | T4c | PASS | findings unchanged |
| revops-deal-desk | T5c | PASS | 4 lines, all fit |
| revops-deal-desk | T6c | PASS | 4 of 23 fitting wiki lines shown |
| revops-deal-desk | T7c | PASS | found first |
| revops-deal-desk | T8c | PASS | 0 closest of 3 in the pool |
| revops-deal-desk | T9c | PASS | every gap named |
| revops-territories | T1 | PASS | untailored |
| revops-territories | T2 | PASS | identical |
| revops-territories | T3 | PASS | section under the title |
| revops-territories | T4 | PASS | findings unchanged |
| revops-territories | T5 | PASS | 2 lines, all fit |
| revops-territories | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-territories | T7 | PASS | found first |
| revops-territories | T8 | PASS | 0 closest of 11 in the pool |
| revops-territories | T9 | PASS | every gap named |
| revops-territories | T3c | PASS | section under the title |
| revops-territories | T4c | PASS | findings unchanged |
| revops-territories | T5c | PASS | 4 lines, all fit |
| revops-territories | T6c | PASS | 4 of 6 fitting wiki lines shown |
| revops-territories | T7c | PASS | found first |
| revops-territories | T8c | PASS | 2 closest of 11 in the pool |
| revops-territories | T9c | PASS | every gap named |
| revops-win-loss | T1 | PASS | untailored |
| revops-win-loss | T2 | PASS | identical |
| revops-win-loss | T3 | PASS | section under the title |
| revops-win-loss | T4 | PASS | findings unchanged |
| revops-win-loss | T5 | PASS | 1 lines, all fit |
| revops-win-loss | T6 | PASS | 1 of 1 fitting wiki lines shown |
| revops-win-loss | T7 | PASS | found first |
| revops-win-loss | T8 | PASS | 0 closest of 3 in the pool |
| revops-win-loss | T9 | PASS | every gap named |
| revops-win-loss | T3c | PASS | section under the title |
| revops-win-loss | T4c | PASS | findings unchanged |
| revops-win-loss | T5c | PASS | 4 lines, all fit |
| revops-win-loss | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-win-loss | T7c | PASS | found first |
| revops-win-loss | T8c | PASS | 0 closest of 3 in the pool |
| revops-win-loss | T9c | PASS | every gap named |
| revops-stage-conversion | T1 | PASS | untailored |
| revops-stage-conversion | T2 | PASS | identical |
| revops-stage-conversion | T3 | PASS | section under the title |
| revops-stage-conversion | T4 | PASS | findings unchanged |
| revops-stage-conversion | T5 | PASS | 2 lines, all fit |
| revops-stage-conversion | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-stage-conversion | T7 | PASS | found first |
| revops-stage-conversion | T8 | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9 | PASS | every gap named |
| revops-stage-conversion | T3c | PASS | section under the title |
| revops-stage-conversion | T4c | PASS | findings unchanged |
| revops-stage-conversion | T5c | PASS | 4 lines, all fit |
| revops-stage-conversion | T6c | PASS | 4 of 6 fitting wiki lines shown |
| revops-stage-conversion | T7c | PASS | found first |
| revops-stage-conversion | T8c | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9c | PASS | every gap named |
| revops-quota-capacity | T1 | PASS | untailored |
| revops-quota-capacity | T2 | PASS | identical |
| revops-quota-capacity | T3 | PASS | section under the title |
| revops-quota-capacity | T4 | PASS | findings unchanged |
| revops-quota-capacity | T5 | PASS | 4 lines, all fit |
| revops-quota-capacity | T6 | PASS | 4 of 4 fitting wiki lines shown |
| revops-quota-capacity | T7 | PASS | found first |
| revops-quota-capacity | T8 | PASS | 0 closest of 10 in the pool |
| revops-quota-capacity | T9 | PASS | every gap named |
| revops-quota-capacity | T3c | PASS | section under the title |
| revops-quota-capacity | T4c | PASS | findings unchanged |
| revops-quota-capacity | T5c | PASS | 4 lines, all fit |
| revops-quota-capacity | T6c | PASS | 4 of 10 fitting wiki lines shown |
| revops-quota-capacity | T7c | PASS | found first |
| revops-quota-capacity | T8c | PASS | 2 closest of 10 in the pool |
| revops-quota-capacity | T9c | PASS | every gap named |
| revops-account-plays | T1 | PASS | untailored |
| revops-account-plays | T2 | PASS | identical |
| revops-account-plays | T3 | PASS | section under the title |
| revops-account-plays | T4 | PASS | findings unchanged |
| revops-account-plays | T5 | PASS | 4 lines, all fit |
| revops-account-plays | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-account-plays | T7 | PASS | found first |
| revops-account-plays | T8 | PASS | 0 closest of 11 in the pool |
| revops-account-plays | T9 | PASS | every gap named |
| revops-account-plays | T3c | PASS | section under the title |
| revops-account-plays | T4c | PASS | findings unchanged |
| revops-account-plays | T5c | PASS | 4 lines, all fit |
| revops-account-plays | T6c | PASS | 4 of 17 fitting wiki lines shown |
| revops-account-plays | T7c | PASS | found first |
| revops-account-plays | T8c | PASS | 2 closest of 11 in the pool |
| revops-account-plays | T9c | PASS | every gap named |
| revops-feedback-themes | T1 | PASS | untailored |
| revops-feedback-themes | T2 | PASS | identical |
| revops-feedback-themes | T3 | PASS | section under the title |
| revops-feedback-themes | T4 | PASS | findings unchanged |
| revops-feedback-themes | T5 | PASS | 1 lines, all fit |
| revops-feedback-themes | T6 | PASS | 1 of 1 fitting wiki lines shown |
| revops-feedback-themes | T7 | PASS | found first |
| revops-feedback-themes | T8 | PASS | 0 closest of 5 in the pool |
| revops-feedback-themes | T9 | PASS | every gap named |
| revops-feedback-themes | T3c | PASS | section under the title |
| revops-feedback-themes | T4c | PASS | findings unchanged |
| revops-feedback-themes | T5c | PASS | 4 lines, all fit |
| revops-feedback-themes | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-feedback-themes | T7c | PASS | found first |
| revops-feedback-themes | T8c | PASS | 0 closest of 5 in the pool |
| revops-feedback-themes | T9c | PASS | every gap named |
| revops-partner-deals | T1 | PASS | untailored |
| revops-partner-deals | T2 | PASS | identical |
| revops-partner-deals | T3 | PASS | section under the title |
| revops-partner-deals | T4 | PASS | findings unchanged |
| revops-partner-deals | T5 | PASS | 4 lines, all fit |
| revops-partner-deals | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-partner-deals | T7 | PASS | found first |
| revops-partner-deals | T8 | PASS | 0 closest of 1 in the pool |
| revops-partner-deals | T9 | PASS | every gap named |
| revops-partner-deals | T3c | PASS | section under the title |
| revops-partner-deals | T4c | PASS | findings unchanged |
| revops-partner-deals | T5c | PASS | 4 lines, all fit |
| revops-partner-deals | T6c | PASS | 4 of 14 fitting wiki lines shown |
| revops-partner-deals | T7c | PASS | found first |
| revops-partner-deals | T8c | PASS | 0 closest of 1 in the pool |
| revops-partner-deals | T9c | PASS | every gap named |
| revops-deal-inspection | T1 | PASS | untailored |
| revops-deal-inspection | T2 | PASS | identical |
| revops-deal-inspection | T3 | PASS | section under the title |
| revops-deal-inspection | T4 | PASS | findings unchanged |
| revops-deal-inspection | T5 | PASS | 4 lines, all fit |
| revops-deal-inspection | T6 | PASS | 4 of 4 fitting wiki lines shown |
| revops-deal-inspection | T7 | PASS | found first |
| revops-deal-inspection | T8 | PASS | 0 closest of 9 in the pool |
| revops-deal-inspection | T9 | PASS | every gap named |
| revops-deal-inspection | T3c | PASS | section under the title |
| revops-deal-inspection | T4c | PASS | findings unchanged |
| revops-deal-inspection | T5c | PASS | 4 lines, all fit |
| revops-deal-inspection | T6c | PASS | 4 of 16 fitting wiki lines shown |
| revops-deal-inspection | T7c | PASS | found first |
| revops-deal-inspection | T8c | PASS | 1 closest of 9 in the pool |
| revops-deal-inspection | T9c | PASS | every gap named |
| revops-billing-collections | T1 | PASS | untailored |
| revops-billing-collections | T2 | PASS | identical |
| revops-billing-collections | T3 | PASS | section under the title |
| revops-billing-collections | T4 | PASS | findings unchanged |
| revops-billing-collections | T5 | PASS | 2 lines, all fit |
| revops-billing-collections | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-billing-collections | T7 | PASS | found first |
| revops-billing-collections | T8 | PASS | 0 closest of 5 in the pool |
| revops-billing-collections | T9 | PASS | every gap named |
| revops-billing-collections | T3c | PASS | section under the title |
| revops-billing-collections | T4c | PASS | findings unchanged |
| revops-billing-collections | T5c | PASS | 4 lines, all fit |
| revops-billing-collections | T6c | PASS | 4 of 17 fitting wiki lines shown |
| revops-billing-collections | T7c | PASS | found first |
| revops-billing-collections | T8c | PASS | 1 closest of 5 in the pool |
| revops-billing-collections | T9c | PASS | every gap named |
| revops-renewals | T1 | PASS | untailored |
| revops-renewals | T2 | PASS | identical |
| revops-renewals | T3 | PASS | section under the title |
| revops-renewals | T4 | PASS | findings unchanged |
| revops-renewals | T5 | PASS | 2 lines, all fit |
| revops-renewals | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-renewals | T7 | PASS | found first |
| revops-renewals | T8 | PASS | 0 closest of 4 in the pool |
| revops-renewals | T9 | PASS | every gap named |
| revops-renewals | T3c | PASS | section under the title |
| revops-renewals | T4c | PASS | findings unchanged |
| revops-renewals | T5c | PASS | 4 lines, all fit |
| revops-renewals | T6c | PASS | 4 of 19 fitting wiki lines shown |
| revops-renewals | T7c | PASS | found first |
| revops-renewals | T8c | PASS | 1 closest of 4 in the pool |
| revops-renewals | T9c | PASS | every gap named |
| revops-lead-lifecycle | T1 | PASS | untailored |
| revops-lead-lifecycle | T2 | PASS | identical |
| revops-lead-lifecycle | T3 | PASS | section under the title |
| revops-lead-lifecycle | T4 | PASS | findings unchanged |
| revops-lead-lifecycle | T5 | PASS | 3 lines, all fit |
| revops-lead-lifecycle | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-lead-lifecycle | T7 | PASS | found first |
| revops-lead-lifecycle | T8 | PASS | 0 closest of 8 in the pool |
| revops-lead-lifecycle | T9 | PASS | every gap named |
| revops-lead-lifecycle | T3c | PASS | section under the title |
| revops-lead-lifecycle | T4c | PASS | findings unchanged |
| revops-lead-lifecycle | T5c | PASS | 4 lines, all fit |
| revops-lead-lifecycle | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-lead-lifecycle | T7c | PASS | found first |
| revops-lead-lifecycle | T8c | PASS | 2 closest of 8 in the pool |
| revops-lead-lifecycle | T9c | PASS | every gap named |
| revops-marketing-performance | T1 | PASS | untailored |
| revops-marketing-performance | T2 | PASS | identical |
| revops-marketing-performance | T3 | PASS | section under the title |
| revops-marketing-performance | T4 | PASS | findings unchanged |
| revops-marketing-performance | T5 | PASS | 2 lines, all fit |
| revops-marketing-performance | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-marketing-performance | T7 | PASS | found first |
| revops-marketing-performance | T8 | PASS | 0 closest of 1 in the pool |
| revops-marketing-performance | T9 | PASS | every gap named |
| revops-marketing-performance | T3c | PASS | section under the title |
| revops-marketing-performance | T4c | PASS | findings unchanged |
| revops-marketing-performance | T5c | PASS | 4 lines, all fit |
| revops-marketing-performance | T6c | PASS | 4 of 11 fitting wiki lines shown |
| revops-marketing-performance | T7c | PASS | found first |
| revops-marketing-performance | T8c | PASS | 0 closest of 1 in the pool |
| revops-marketing-performance | T9c | PASS | every gap named |
| revops-onboarding-support | T1 | PASS | untailored |
| revops-onboarding-support | T2 | PASS | identical |
| revops-onboarding-support | T3 | PASS | section under the title |
| revops-onboarding-support | T4 | PASS | findings unchanged |
| revops-onboarding-support | T5 | PASS | 3 lines, all fit |
| revops-onboarding-support | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-onboarding-support | T7 | PASS | found first |
| revops-onboarding-support | T8 | PASS | 0 closest of 12 in the pool |
| revops-onboarding-support | T9 | PASS | every gap named |
| revops-onboarding-support | T3c | PASS | section under the title |
| revops-onboarding-support | T4c | PASS | findings unchanged |
| revops-onboarding-support | T5c | PASS | 4 lines, all fit |
| revops-onboarding-support | T6c | PASS | 4 of 23 fitting wiki lines shown |
| revops-onboarding-support | T7c | PASS | found first |
| revops-onboarding-support | T8c | PASS | 2 closest of 12 in the pool |
| revops-onboarding-support | T9c | PASS | every gap named |

## Tallowfin (`tallowfin`)

Profile: Tallowfin: size Mid-market; motion Field sales; offering Software platform; deal complexity Complex deals; data sensitivity Sensitive data. Contrast: Tallowfin (contrast): size Small business (SMB); motion Product-led growth (PLG); pricing model Usage-based; deal complexity Simple deals.

| Skill | Check | Result | Evidence |
|---|---|---|---|
| revops-pipeline-health-forecast | T1 | PASS | untailored |
| revops-pipeline-health-forecast | T2 | PASS | identical |
| revops-pipeline-health-forecast | T3 | PASS | section under the title |
| revops-pipeline-health-forecast | T4 | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5 | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7 | PASS | found first |
| revops-pipeline-health-forecast | T8 | PASS | 1 closest of 4 in the pool |
| revops-pipeline-health-forecast | T9 | PASS | every gap named |
| revops-pipeline-health-forecast | T3c | PASS | section under the title |
| revops-pipeline-health-forecast | T4c | PASS | findings unchanged |
| revops-pipeline-health-forecast | T5c | PASS | 4 lines, all fit |
| revops-pipeline-health-forecast | T6c | PASS | 4 of 14 fitting wiki lines shown |
| revops-pipeline-health-forecast | T7c | PASS | found first |
| revops-pipeline-health-forecast | T8c | PASS | 0 closest of 4 in the pool |
| revops-pipeline-health-forecast | T9c | PASS | every gap named |
| revops-crm-data-audit | T1 | PASS | untailored |
| revops-crm-data-audit | T2 | PASS | identical |
| revops-crm-data-audit | T3 | PASS | section under the title |
| revops-crm-data-audit | T4 | PASS | findings unchanged |
| revops-crm-data-audit | T5 | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6 | PASS | 4 of 6 fitting wiki lines shown |
| revops-crm-data-audit | T7 | PASS | found first |
| revops-crm-data-audit | T8 | PASS | 1 closest of 3 in the pool |
| revops-crm-data-audit | T9 | PASS | every gap named |
| revops-crm-data-audit | T3c | PASS | section under the title |
| revops-crm-data-audit | T4c | PASS | findings unchanged |
| revops-crm-data-audit | T5c | PASS | 4 lines, all fit |
| revops-crm-data-audit | T6c | PASS | 4 of 12 fitting wiki lines shown |
| revops-crm-data-audit | T7c | PASS | found first |
| revops-crm-data-audit | T8c | PASS | 0 closest of 3 in the pool |
| revops-crm-data-audit | T9c | PASS | every gap named |
| revops-icp-scoring | T1 | PASS | untailored |
| revops-icp-scoring | T2 | PASS | identical |
| revops-icp-scoring | T3 | PASS | section under the title |
| revops-icp-scoring | T4 | PASS | findings unchanged |
| revops-icp-scoring | T5 | PASS | 2 lines, all fit |
| revops-icp-scoring | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-icp-scoring | T7 | PASS | found first |
| revops-icp-scoring | T8 | PASS | 0 closest of 7 in the pool |
| revops-icp-scoring | T9 | PASS | every gap named |
| revops-icp-scoring | T3c | PASS | section under the title |
| revops-icp-scoring | T4c | PASS | findings unchanged |
| revops-icp-scoring | T5c | PASS | 3 lines, all fit |
| revops-icp-scoring | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-icp-scoring | T7c | PASS | found first |
| revops-icp-scoring | T8c | PASS | 1 closest of 7 in the pool |
| revops-icp-scoring | T9c | PASS | every gap named |
| revops-deal-desk | T1 | PASS | untailored |
| revops-deal-desk | T2 | PASS | identical |
| revops-deal-desk | T3 | PASS | section under the title |
| revops-deal-desk | T4 | PASS | findings unchanged |
| revops-deal-desk | T5 | PASS | 4 lines, all fit |
| revops-deal-desk | T6 | PASS | 4 of 16 fitting wiki lines shown |
| revops-deal-desk | T7 | PASS | found first |
| revops-deal-desk | T8 | PASS | 2 closest of 9 in the pool |
| revops-deal-desk | T9 | PASS | every gap named |
| revops-deal-desk | T3c | PASS | section under the title |
| revops-deal-desk | T4c | PASS | findings unchanged |
| revops-deal-desk | T5c | PASS | 4 lines, all fit |
| revops-deal-desk | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-deal-desk | T7c | PASS | found first |
| revops-deal-desk | T8c | PASS | 1 closest of 9 in the pool |
| revops-deal-desk | T9c | PASS | every gap named |
| revops-territories | T1 | PASS | untailored |
| revops-territories | T2 | PASS | identical |
| revops-territories | T3 | PASS | section under the title |
| revops-territories | T4 | PASS | findings unchanged |
| revops-territories | T5 | PASS | 2 lines, all fit |
| revops-territories | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-territories | T7 | PASS | found first |
| revops-territories | T8 | PASS | 0 closest of 4 in the pool |
| revops-territories | T9 | PASS | every gap named |
| revops-territories | T3c | PASS | section under the title |
| revops-territories | T4c | PASS | findings unchanged |
| revops-territories | T5c | PASS | 4 lines, all fit |
| revops-territories | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-territories | T7c | PASS | found first |
| revops-territories | T8c | PASS | 0 closest of 4 in the pool |
| revops-territories | T9c | PASS | every gap named |
| revops-win-loss | T1 | PASS | untailored |
| revops-win-loss | T2 | PASS | identical |
| revops-win-loss | T3 | PASS | section under the title |
| revops-win-loss | T4 | PASS | findings unchanged |
| revops-win-loss | T5 | PASS | 2 lines, all fit |
| revops-win-loss | T6 | PASS | 2 of 2 fitting wiki lines shown |
| revops-win-loss | T7 | PASS | found first |
| revops-win-loss | T8 | PASS | 0 closest of 3 in the pool |
| revops-win-loss | T9 | PASS | every gap named |
| revops-win-loss | T3c | PASS | section under the title |
| revops-win-loss | T4c | PASS | findings unchanged |
| revops-win-loss | T5c | PASS | 4 lines, all fit |
| revops-win-loss | T6c | PASS | 4 of 7 fitting wiki lines shown |
| revops-win-loss | T7c | PASS | found first |
| revops-win-loss | T8c | PASS | 0 closest of 3 in the pool |
| revops-win-loss | T9c | PASS | every gap named |
| revops-stage-conversion | T1 | PASS | untailored |
| revops-stage-conversion | T2 | PASS | identical |
| revops-stage-conversion | T3 | PASS | section under the title |
| revops-stage-conversion | T4 | PASS | findings unchanged |
| revops-stage-conversion | T5 | PASS | 3 lines, all fit |
| revops-stage-conversion | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-stage-conversion | T7 | PASS | found first |
| revops-stage-conversion | T8 | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9 | PASS | every gap named |
| revops-stage-conversion | T3c | PASS | section under the title |
| revops-stage-conversion | T4c | PASS | findings unchanged |
| revops-stage-conversion | T5c | PASS | 4 lines, all fit |
| revops-stage-conversion | T6c | PASS | 4 of 5 fitting wiki lines shown |
| revops-stage-conversion | T7c | PASS | found first |
| revops-stage-conversion | T8c | PASS | 0 closest of 1 in the pool |
| revops-stage-conversion | T9c | PASS | every gap named |
| revops-quota-capacity | T1 | PASS | untailored |
| revops-quota-capacity | T2 | PASS | identical |
| revops-quota-capacity | T3 | PASS | section under the title |
| revops-quota-capacity | T4 | PASS | findings unchanged |
| revops-quota-capacity | T5 | PASS | 3 lines, all fit |
| revops-quota-capacity | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-quota-capacity | T7 | PASS | found first |
| revops-quota-capacity | T8 | PASS | 0 closest of 3 in the pool |
| revops-quota-capacity | T9 | PASS | every gap named |
| revops-quota-capacity | T3c | PASS | section under the title |
| revops-quota-capacity | T4c | PASS | findings unchanged |
| revops-quota-capacity | T5c | PASS | 4 lines, all fit |
| revops-quota-capacity | T6c | PASS | 4 of 8 fitting wiki lines shown |
| revops-quota-capacity | T7c | PASS | found first |
| revops-quota-capacity | T8c | PASS | 0 closest of 3 in the pool |
| revops-quota-capacity | T9c | PASS | every gap named |
| revops-account-plays | T1 | PASS | untailored |
| revops-account-plays | T2 | PASS | identical |
| revops-account-plays | T3 | PASS | section under the title |
| revops-account-plays | T4 | PASS | findings unchanged |
| revops-account-plays | T5 | PASS | 4 lines, all fit |
| revops-account-plays | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-account-plays | T7 | PASS | found first |
| revops-account-plays | T8 | PASS | 1 closest of 11 in the pool |
| revops-account-plays | T9 | PASS | every gap named |
| revops-account-plays | T3c | PASS | section under the title |
| revops-account-plays | T4c | PASS | findings unchanged |
| revops-account-plays | T5c | PASS | 4 lines, all fit |
| revops-account-plays | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-account-plays | T7c | PASS | found first |
| revops-account-plays | T8c | PASS | 1 closest of 11 in the pool |
| revops-account-plays | T9c | PASS | every gap named |
| revops-feedback-themes | T1 | PASS | untailored |
| revops-feedback-themes | T2 | PASS | identical |
| revops-feedback-themes | T3 | PASS | section under the title |
| revops-feedback-themes | T4 | PASS | findings unchanged |
| revops-feedback-themes | T5 | PASS | 3 lines, all fit |
| revops-feedback-themes | T6 | PASS | 3 of 3 fitting wiki lines shown |
| revops-feedback-themes | T7 | PASS | found first |
| revops-feedback-themes | T8 | PASS | 2 closest of 5 in the pool |
| revops-feedback-themes | T9 | PASS | every gap named |
| revops-feedback-themes | T3c | PASS | section under the title |
| revops-feedback-themes | T4c | PASS | findings unchanged |
| revops-feedback-themes | T5c | PASS | 3 lines, all fit |
| revops-feedback-themes | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-feedback-themes | T7c | PASS | found first |
| revops-feedback-themes | T8c | PASS | 0 closest of 5 in the pool |
| revops-feedback-themes | T9c | PASS | every gap named |
| revops-partner-deals | T1 | PASS | untailored |
| revops-partner-deals | T2 | PASS | identical |
| revops-partner-deals | T3 | PASS | section under the title |
| revops-partner-deals | T4 | PASS | findings unchanged |
| revops-partner-deals | T5 | PASS | 4 lines, all fit |
| revops-partner-deals | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-partner-deals | T7 | PASS | found first |
| revops-partner-deals | T8 | PASS | 2 closest of 12 in the pool |
| revops-partner-deals | T9 | PASS | every gap named |
| revops-partner-deals | T3c | PASS | section under the title |
| revops-partner-deals | T4c | PASS | findings unchanged |
| revops-partner-deals | T5c | PASS | 4 lines, all fit |
| revops-partner-deals | T6c | PASS | 4 of 9 fitting wiki lines shown |
| revops-partner-deals | T7c | PASS | found first |
| revops-partner-deals | T8c | PASS | 0 closest of 12 in the pool |
| revops-partner-deals | T9c | PASS | every gap named |
| revops-deal-inspection | T1 | PASS | untailored |
| revops-deal-inspection | T2 | PASS | identical |
| revops-deal-inspection | T3 | PASS | section under the title |
| revops-deal-inspection | T4 | PASS | findings unchanged |
| revops-deal-inspection | T5 | PASS | 4 lines, all fit |
| revops-deal-inspection | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-deal-inspection | T7 | PASS | found first |
| revops-deal-inspection | T8 | PASS | 2 closest of 10 in the pool |
| revops-deal-inspection | T9 | PASS | every gap named |
| revops-deal-inspection | T3c | PASS | section under the title |
| revops-deal-inspection | T4c | PASS | findings unchanged |
| revops-deal-inspection | T5c | PASS | 4 lines, all fit |
| revops-deal-inspection | T6c | PASS | 4 of 11 fitting wiki lines shown |
| revops-deal-inspection | T7c | PASS | found first |
| revops-deal-inspection | T8c | PASS | 0 closest of 10 in the pool |
| revops-deal-inspection | T9c | PASS | every gap named |
| revops-billing-collections | T1 | PASS | untailored |
| revops-billing-collections | T2 | PASS | identical |
| revops-billing-collections | T3 | PASS | section under the title |
| revops-billing-collections | T4 | PASS | findings unchanged |
| revops-billing-collections | T5 | PASS | 4 lines, all fit |
| revops-billing-collections | T6 | PASS | 4 of 6 fitting wiki lines shown |
| revops-billing-collections | T7 | PASS | found first |
| revops-billing-collections | T8 | PASS | 2 closest of 6 in the pool |
| revops-billing-collections | T9 | PASS | every gap named |
| revops-billing-collections | T3c | PASS | section under the title |
| revops-billing-collections | T4c | PASS | findings unchanged |
| revops-billing-collections | T5c | PASS | 4 lines, all fit |
| revops-billing-collections | T6c | PASS | 4 of 11 fitting wiki lines shown |
| revops-billing-collections | T7c | PASS | found first |
| revops-billing-collections | T8c | PASS | 1 closest of 6 in the pool |
| revops-billing-collections | T9c | PASS | every gap named |
| revops-renewals | T1 | PASS | untailored |
| revops-renewals | T2 | PASS | identical |
| revops-renewals | T3 | PASS | section under the title |
| revops-renewals | T4 | PASS | findings unchanged |
| revops-renewals | T5 | PASS | 4 lines, all fit |
| revops-renewals | T6 | PASS | 4 of 10 fitting wiki lines shown |
| revops-renewals | T7 | PASS | found first |
| revops-renewals | T8 | PASS | 2 closest of 4 in the pool |
| revops-renewals | T9 | PASS | every gap named |
| revops-renewals | T3c | PASS | section under the title |
| revops-renewals | T4c | PASS | findings unchanged |
| revops-renewals | T5c | PASS | 4 lines, all fit |
| revops-renewals | T6c | PASS | 4 of 15 fitting wiki lines shown |
| revops-renewals | T7c | PASS | found first |
| revops-renewals | T8c | PASS | 0 closest of 4 in the pool |
| revops-renewals | T9c | PASS | every gap named |
| revops-lead-lifecycle | T1 | PASS | untailored |
| revops-lead-lifecycle | T2 | PASS | identical |
| revops-lead-lifecycle | T3 | PASS | section under the title |
| revops-lead-lifecycle | T4 | PASS | findings unchanged |
| revops-lead-lifecycle | T5 | PASS | 4 lines, all fit |
| revops-lead-lifecycle | T6 | PASS | 4 of 9 fitting wiki lines shown |
| revops-lead-lifecycle | T7 | PASS | found first |
| revops-lead-lifecycle | T8 | PASS | 2 closest of 9 in the pool |
| revops-lead-lifecycle | T9 | PASS | every gap named |
| revops-lead-lifecycle | T3c | PASS | section under the title |
| revops-lead-lifecycle | T4c | PASS | findings unchanged |
| revops-lead-lifecycle | T5c | PASS | 3 lines, all fit |
| revops-lead-lifecycle | T6c | PASS | 3 of 3 fitting wiki lines shown |
| revops-lead-lifecycle | T7c | PASS | found first |
| revops-lead-lifecycle | T8c | PASS | 0 closest of 9 in the pool |
| revops-lead-lifecycle | T9c | PASS | every gap named |
| revops-marketing-performance | T1 | PASS | untailored |
| revops-marketing-performance | T2 | PASS | identical |
| revops-marketing-performance | T3 | PASS | section under the title |
| revops-marketing-performance | T4 | PASS | findings unchanged |
| revops-marketing-performance | T5 | PASS | 4 lines, all fit |
| revops-marketing-performance | T6 | PASS | 4 of 5 fitting wiki lines shown |
| revops-marketing-performance | T7 | PASS | found first |
| revops-marketing-performance | T8 | PASS | 2 closest of 7 in the pool |
| revops-marketing-performance | T9 | PASS | every gap named |
| revops-marketing-performance | T3c | PASS | section under the title |
| revops-marketing-performance | T4c | PASS | findings unchanged |
| revops-marketing-performance | T5c | PASS | 4 lines, all fit |
| revops-marketing-performance | T6c | PASS | 4 of 8 fitting wiki lines shown |
| revops-marketing-performance | T7c | PASS | found first |
| revops-marketing-performance | T8c | PASS | 0 closest of 7 in the pool |
| revops-marketing-performance | T9c | PASS | every gap named |
| revops-onboarding-support | T1 | PASS | untailored |
| revops-onboarding-support | T2 | PASS | identical |
| revops-onboarding-support | T3 | PASS | section under the title |
| revops-onboarding-support | T4 | PASS | findings unchanged |
| revops-onboarding-support | T5 | PASS | 4 lines, all fit |
| revops-onboarding-support | T6 | PASS | 4 of 12 fitting wiki lines shown |
| revops-onboarding-support | T7 | PASS | found first |
| revops-onboarding-support | T8 | PASS | 2 closest of 12 in the pool |
| revops-onboarding-support | T9 | PASS | every gap named |
| revops-onboarding-support | T3c | PASS | section under the title |
| revops-onboarding-support | T4c | PASS | findings unchanged |
| revops-onboarding-support | T5c | PASS | 4 lines, all fit |
| revops-onboarding-support | T6c | PASS | 4 of 16 fitting wiki lines shown |
| revops-onboarding-support | T7c | PASS | found first |
| revops-onboarding-support | T8c | PASS | 0 closest of 12 in the pool |
| revops-onboarding-support | T9c | PASS | every gap named |

## Worked cases called closest (coverage, not pass or fail)

Runs with the company's own profile: 40 with two closest cases, 16 with one, 46 with none. A case is called closest only when its shared axes outweigh its differing ones, so none means no case in the pool fits, not a fault: brackenfold/crm-data-audit, brackenfold/pipeline-health-forecast, brackenfold/quota-capacity, brackenfold/stage-conversion, brackenfold/win-loss, corvaneth/icp-scoring, corvaneth/pipeline-health-forecast, corvaneth/quota-capacity, corvaneth/stage-conversion, corvaneth/territories, corvaneth/win-loss, pebbleward/account-plays, pebbleward/crm-data-audit, pebbleward/icp-scoring, pebbleward/partner-deals, pebbleward/pipeline-health-forecast, pebbleward/quota-capacity, pebbleward/stage-conversion, pebbleward/territories, pebbleward/win-loss, quillmesh/lead-lifecycle, quillmesh/pipeline-health-forecast, quillmesh/stage-conversion, quillmesh/win-loss, sorrelhaze/account-plays, sorrelhaze/billing-collections, sorrelhaze/crm-data-audit, sorrelhaze/deal-desk, sorrelhaze/deal-inspection, sorrelhaze/feedback-themes, sorrelhaze/icp-scoring, sorrelhaze/lead-lifecycle, sorrelhaze/marketing-performance, sorrelhaze/onboarding-support, sorrelhaze/partner-deals, sorrelhaze/pipeline-health-forecast, sorrelhaze/quota-capacity, sorrelhaze/renewals, sorrelhaze/stage-conversion, sorrelhaze/territories, sorrelhaze/win-loss, tallowfin/icp-scoring, tallowfin/quota-capacity, tallowfin/stage-conversion, tallowfin/territories, tallowfin/win-loss.

## Wiki answers (`wiki_query.py tailor`, every failure-mode page)

| Company | Profile | Pages | W5 lines fit | W8 cases fit |
|---|---|---|---|---|
| brackenfold | profile | 75 | PASS | PASS |
| brackenfold | contrast | 75 | PASS | PASS |
| brackenfold | answered differently | 75 | 75 of 75 pages | |
| corvaneth | profile | 75 | PASS | PASS |
| corvaneth | contrast | 75 | PASS | PASS |
| corvaneth | answered differently | 75 | 75 of 75 pages | |
| pebbleward | profile | 75 | PASS | PASS |
| pebbleward | contrast | 75 | PASS | PASS |
| pebbleward | answered differently | 75 | 75 of 75 pages | |
| quillmesh | profile | 75 | PASS | PASS |
| quillmesh | contrast | 75 | PASS | PASS |
| quillmesh | answered differently | 75 | 75 of 75 pages | |
| sorrelhaze | profile | 75 | PASS | PASS |
| sorrelhaze | contrast | 75 | PASS | PASS |
| sorrelhaze | answered differently | 75 | 75 of 75 pages | |
| tallowfin | profile | 75 | PASS | PASS |
| tallowfin | contrast | 75 | PASS | PASS |
| tallowfin | answered differently | 75 | 75 of 75 pages | |
