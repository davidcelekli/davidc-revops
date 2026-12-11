# revops bench report: f50c

Pack `3d53019a51dded873b0bede0c4f05ff1febb2f98+dirty-75918cd18be1`; data `529edc63c2d5`; keys `c33d4f9ceaae`; baseline `3d53019a51dded873b0bede0c4f05ff1febb2f98+dirty-a65d655f8f8c` (found).

Runtime: skills 755.401 s, grading 1413.843 s, total 2169.244 s.

Scores exclude known_gap cases (listed at the end). Descriptive supplied-output checks via gradia; not a native task grade.

## Per skill

| Skill | Cases | Recall | Decoy FP | Messy | Numeric | Robust | Crash rate | p50 s | max s |
|---|---|---|---|---|---|---|---|---|---|
| call-notes | 890 | 100.0% (400/400) | 0.0% (0/250) | 100.0% | n/a | n/a | 0.0% | 1.384 | 5.377 |
| claim-check | 1934 | 100.0% (678/678) | 0.0% (0/480) | 100.0% | 100.0% | 100.0% | 0.0% | 1.41 | 3.919 |
| cpq | 600 | 100.0% (350/350) | 0.0% (0/200) | n/a | 100.0% | n/a | 0.0% | 3.526 | 12.256 |
| dashboards | 438 | 100.0% (138/138) | n/a (0/0) | n/a | n/a | 100.0% | 0.0% | 1.478 | 2.558 |
| data-audit | 524 | 100.0% (237/237) | 0.0% (0/148) | 100.0% | n/a | n/a | 0.0% | 3.084 | 12.102 |
| deal-desk | 661 | 100.0% (297/297) | 0.0% (0/198) | 100.0% | n/a | n/a | 0.0% | 2.923 | 13.145 |
| deal-journeys | 4036 | 100.0% (833/833) | 0.0% (0/205) | 100.0% | 100.0% | n/a | 0.0% | 2.987 | 11.851 |
| doc-extract | 2530 | 100.0% (1957/1957) | 0.0% (0/200) | 100.0% | 100.0% | 100.0% | 0.0% | 2.602 | 7.356 |
| icp-scoring | 294 | 100.0% (146/146) | 0.0% (0/100) | 100.0% | n/a | n/a | 0.0% | 3.885 | 31.067 |
| pipeline-forecast | 1262 | 100.0% (735/735) | 0.0% (0/244) | 100.0% | 100.0% | n/a | 0.0% | 3.891 | 20.686 |
| renewals | 599 | 100.0% (301/301) | 0.0% (0/147) | 100.0% | n/a | n/a | 0.0% | 5.3 | 40.358 |
| territories | 461 | 100.0% (192/192) | 0.0% (0/137) | 100.0% | n/a | n/a | 0.0% | 11.578 | 79.045 |
| **overall** | 14229 | 100.0% (6264/6264) | 0.0% (0/2309) | 100.0% | 100.0% | 100.0% | 0.0% | 2.204 | 79.045 |

## Slices (pass rate, recall, decoy FP)

- **motion**: hybrid 100.0% (n=3987, recall 100.0%, FP 0.0%); plg 100.0% (n=3666, recall 100.0%, FP 0.0%); sales_led 100.0% (n=6576, recall 100.0%, FP 0.0%)
- **model**: hardware_service 100.0% (n=560, recall 100.0%, FP 0.0%); hybrid 100.0% (n=1403, recall 100.0%, FP 0.0%); services 100.0% (n=1073, recall 100.0%, FP 0.0%); subscription 100.0% (n=6345, recall 100.0%, FP 0.0%); transactional 100.0% (n=804, recall 100.0%, FP 0.0%); usage 100.0% (n=4044, recall 100.0%, FP 0.0%)
- **era**: ai_native 100.0% (n=3400, recall 100.0%, FP 0.0%); legacy 100.0% (n=3425, recall 100.0%, FP 0.0%); scale_up 100.0% (n=7404, recall 100.0%, FP 0.0%)
- **size_band**: large 100.0% (n=2275, recall 100.0%, FP 0.0%); mega 100.0% (n=1181, recall 100.0%, FP 0.0%); micro 100.0% (n=1420, recall 100.0%, FP 0.0%); mid 100.0% (n=5719, recall 100.0%, FP 0.0%); small 100.0% (n=3634, recall 100.0%, FP 0.0%)
- **crm_style**: HS 100.0% (n=5346, recall 100.0%, FP 0.0%); SF 100.0% (n=5493, recall 100.0%, FP 0.0%); X 100.0% (n=3390, recall 100.0%, FP 0.0%)
- **currency**: multi 100.0% (n=7761, recall 100.0%, FP 0.0%); single 100.0% (n=6468, recall 100.0%, FP 0.0%)

## Baseline comparison

Paired 14229, unpaired 0, improved 0, regressed 0; candidate error 0, missing 0, unscorable 0; decoy FP baseline 0.0% vs candidate 0.0% on 2309 paired decoys; baseline cases missing from this run: 0.

| Shard | Cases | Candidate pass/fail/err | Baseline pass/fail | Improved | Regressed |
|---|---|---|---|---|---|
| call-notes__decoy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| call-notes__decoy__02 | 100 | 100/0/0 | 100/0 | 0 | 0 |
| call-notes__messy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| call-notes__messy__02 | 90 | 90/0/0 | 90/0 | 0 | 0 |
| call-notes__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| call-notes__recall__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| call-notes__recall__03 | 100 | 100/0/0 | 100/0 | 0 | 0 |
| claim-check__decoy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__decoy__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__decoy__03 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__decoy__04 | 30 | 30/0/0 | 30/0 | 0 | 0 |
| claim-check__messy__01 | 25 | 25/0/0 | 25/0 | 0 | 0 |
| claim-check__numeric__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__numeric__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__numeric__03 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__numeric__04 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__numeric__05 | 101 | 101/0/0 | 101/0 | 0 | 0 |
| claim-check__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__recall__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__recall__03 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__recall__04 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| claim-check__recall__05 | 78 | 78/0/0 | 78/0 | 0 | 0 |
| claim-check__robust__01 | 50 | 50/0/0 | 50/0 | 0 | 0 |
| cpq__decoy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| cpq__decoy__02 | 50 | 50/0/0 | 50/0 | 0 | 0 |
| cpq__numeric__01 | 50 | 50/0/0 | 50/0 | 0 | 0 |
| cpq__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| cpq__recall__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| cpq__recall__03 | 50 | 50/0/0 | 50/0 | 0 | 0 |
| dashboards__recall__01 | 138 | 138/0/0 | 138/0 | 0 | 0 |
| dashboards__robust__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| dashboards__robust__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| data-audit__decoy__01 | 148 | 148/0/0 | 148/0 | 0 | 0 |
| data-audit__messy__01 | 139 | 139/0/0 | 139/0 | 0 | 0 |
| data-audit__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| data-audit__recall__02 | 87 | 87/0/0 | 87/0 | 0 | 0 |
| deal-desk__decoy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-desk__decoy__02 | 48 | 48/0/0 | 48/0 | 0 | 0 |
| deal-desk__messy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-desk__messy__02 | 16 | 16/0/0 | 16/0 | 0 | 0 |
| deal-desk__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-desk__recall__02 | 147 | 147/0/0 | 147/0 | 0 | 0 |
| deal-journeys__decoy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__decoy__02 | 55 | 55/0/0 | 55/0 | 0 | 0 |
| deal-journeys__messy__01 | 110 | 110/0/0 | 110/0 | 0 | 0 |
| deal-journeys__numeric__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__03 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__04 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__05 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__06 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__07 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__08 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__09 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__10 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__11 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__12 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__13 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__14 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__15 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__16 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__17 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__18 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__19 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__numeric__20 | 38 | 38/0/0 | 38/0 | 0 | 0 |
| deal-journeys__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__recall__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__recall__03 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__recall__04 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__recall__05 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| deal-journeys__recall__06 | 83 | 83/0/0 | 83/0 | 0 | 0 |
| doc-extract__decoy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__decoy__02 | 50 | 50/0/0 | 50/0 | 0 | 0 |
| doc-extract__messy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__messy__02 | 73 | 73/0/0 | 73/0 | 0 | 0 |
| doc-extract__numeric__01 | 50 | 50/0/0 | 50/0 | 0 | 0 |
| doc-extract__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__03 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__04 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__05 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__06 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__07 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__08 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__09 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__10 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__11 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__12 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__13 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| doc-extract__recall__14 | 7 | 7/0/0 | 7/0 | 0 | 0 |
| doc-extract__robust__01 | 100 | 100/0/0 | 100/0 | 0 | 0 |
| icp-scoring__decoy__01 | 100 | 100/0/0 | 100/0 | 0 | 0 |
| icp-scoring__messy__01 | 48 | 48/0/0 | 48/0 | 0 | 0 |
| icp-scoring__recall__01 | 146 | 146/0/0 | 146/0 | 0 | 0 |
| pipeline-forecast__decoy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| pipeline-forecast__decoy__02 | 94 | 94/0/0 | 94/0 | 0 | 0 |
| pipeline-forecast__messy__01 | 133 | 133/0/0 | 133/0 | 0 | 0 |
| pipeline-forecast__numeric__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| pipeline-forecast__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| pipeline-forecast__recall__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| pipeline-forecast__recall__03 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| pipeline-forecast__recall__04 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| pipeline-forecast__recall__05 | 135 | 135/0/0 | 135/0 | 0 | 0 |
| renewals__decoy__01 | 147 | 147/0/0 | 147/0 | 0 | 0 |
| renewals__messy__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| renewals__messy__02 | 1 | 1/0/0 | 1/0 | 0 | 0 |
| renewals__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| renewals__recall__02 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| renewals__recall__03 | 1 | 1/0/0 | 1/0 | 0 | 0 |
| territories__decoy__01 | 137 | 137/0/0 | 137/0 | 0 | 0 |
| territories__messy__01 | 132 | 132/0/0 | 132/0 | 0 | 0 |
| territories__recall__01 | 150 | 150/0/0 | 150/0 | 0 | 0 |
| territories__recall__02 | 42 | 42/0/0 | 42/0 | 0 | 0 |

## Failing cases (candidate)

None.

## Known gaps

None.
