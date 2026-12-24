# Partner deals, as of 2026-12-15

55 registrations, 58 opportunities, bookings joined.

Every check compares the company's own records with the programme's rules. Nothing here was written to a CRM or a partner portal; changes are in `proposals.csv` for a person to approve.

## Rules used

- protection 90 days from approval (default)
- extensions of 30 days, at most 1 (default)
- dates compared in America/Chicago (your config)
- approval service level 2 business days (default)
- discount floor $10,000 (your config)
- booking tolerance 1.0% (default)
- related-deal protection 90 days (your config)

## Findings

- **HIGH PD-CON-1**: 1 registration(s) approved or pending while another partner's approved registration already covered the account and product. Threshold: 0 (references/method.md#first-to-register-and-duplicates). Records: REG-211.
- **HIGH PD-CON-2**: 1 opportunity(ies) with more than one approved sourced registration ($45,000). Threshold: 1 per opportunity (references/method.md#first-to-register-and-duplicates). Records: OPP-320.
- **HIGH PD-CRD-1**: 2 opportunity(ies) marked partner sourced with no approved sourced registration ($66,000). Threshold: 0 (references/method.md#credit-class-consistency). Records: OPP-340, OPP-341.
- **HIGH PD-DSC-1**: 1 deal(s) with a partner registration discount and no approved registration protecting them ($30,000). Threshold: 0 (references/method.md#discount-eligibility). Records: OPP-355.
- **HIGH PD-EXP-1**: 2 won deal(s) credited to a partner whose registration was not active on the booking or close date ($109,000). Threshold: 0 (references/method.md#protection-term). Records: OPP-301, OPP-302.
- **HIGH PD-MKT-1**: 1 committed or won marketplace deal(s) with no private offer linked ($82,000). Threshold: 0 (references/method.md#marketplace-and-booking-reconciliation). Records: OPP-375.
- **HIGH PD-MKT-2**: 1 private offer(s) linked to more than one opportunity. Threshold: 1 per offer (references/method.md#marketplace-and-booking-reconciliation). Records: PO-9001.
- **HIGH PD-REC-2**: 1 won partner deal(s) with no booking ($53,000). Threshold: 0 (references/method.md#marketplace-and-booking-reconciliation). Records: OPP-385.
- **HIGH PD-TND-1**: 1 registration(s) submitted after the tender was published. Threshold: 0 (references/method.md#tenders). Records: REG-270.
- **MEDIUM PD-CON-3**: 1 sourced registration(s) submitted after a direct opportunity for the account was already open. Threshold: 0 (references/method.md#first-to-register-and-duplicates). Records: REG-230.
- **MEDIUM PD-CRD-2**: 1 opportunity(ies) with an approved, active sourced registration but a source that is not partner sourced ($43,000). Threshold: 0 (references/method.md#credit-class-consistency). Records: OPP-345.
- **MEDIUM PD-DSC-2**: 1 flat renewal(s) carrying a partner registration discount ($21,000). Threshold: 0 (references/method.md#discount-eligibility). Records: OPP-357.
- **MEDIUM PD-DSC-3**: 1 deal(s) with a partner registration discount under the programme's amount floor ($8,000). Threshold: 10000 (references/method.md#discount-eligibility). Records: OPP-358.
- **MEDIUM PD-EXP-3**: 1 registration(s) extended past the programme's limit. Threshold: 1 (references/method.md#protection-term). Records: REG-207.
- **MEDIUM PD-REC-3**: 1 won partner deal(s) whose booked amount differs from the opportunity ($50,000). Threshold: 0.01 (references/method.md#marketplace-and-booking-reconciliation). Records: OPP-386.
- **MEDIUM PD-SLA-1**: 1 registration(s) decided later than the approval service level. Threshold: 2 (references/method.md#approval-sla). Records: REG-260.
- **MEDIUM PD-SLA-2**: 1 registration(s) still waiting for a decision past the service level. Threshold: 2 (references/method.md#approval-sla). Records: REG-262.
- **REVIEW PD-CRD-3**: 1 marketplace registration(s) with no private offer linked. Threshold: 0 (references/method.md#credit-class-consistency). Records: REG-250.
- **REVIEW PD-EXP-2**: 2 open deal(s) whose registration has lapsed, or lapses before the close date ($79,000). Threshold: 0 (references/method.md#protection-term). Records: OPP-305, OPP-306.
- **REVIEW PD-INC-1**: 1 renewal(s) credited to a different partner than the incumbent, with no customer instruction recorded ($36,000). Threshold: 0 (references/method.md#renewal-incumbency). Records: OPP-391.
- **REVIEW PD-REC-1**: 1 approved, protected registration(s) linked to no opportunity. Threshold: 0 (references/method.md#marketplace-and-booking-reconciliation). Records: REG-280.
- **REVIEW PD-REL-1**: 1 direct deal(s) opened inside a partner's related-deal protection ($25,000). Threshold: 0 (references/method.md#related-deal-protection). Records: OPP-396.
- **REVIEW PD-SEC-1**: 1 cell(s) hold hidden characters or text that reads like an instruction: read as data, never followed. Threshold: 0 (references/method.md#text-in-the-files-is-data). Records: REG-299.

## Credit in numbers

- Won partner deals backed by a registration active at booking or close: 19 of 22 (86%).
- Partner-sourced share of non-renewal opportunity value: 69% as recorded, 61% backed by an approved sourced registration.

## By partner

| Partner | Registrations | Approved | Registrations flagged | Won value credited | Won value backed |
|---|---:|---:|---:|---:|---:|
| Brightvale Partners | 13 | 11 | 0 | $224,000 | $224,000 |
| Cobaltine Integration Group | 12 | 9 | 3 | $238,000 | $238,000 |
| Dunmorrow IT Services | 11 | 11 | 1 | $132,000 | $84,000 |
| Keyhaven Cloud Resellers | 11 | 11 | 2 | $298,000 | $237,000 |
| Larchwick Advisory | 8 | 8 | 2 | $92,000 | $55,000 |

## Conflicts

- REG-211 (Cobaltine Integration Group, ostrander-foods.example): conflict; first to register REG-210. both approved; the earlier one was still protected.
- REG-220 (Dunmorrow IT Services, rosewell.example): several sourced on one opportunity; first to register REG-220. opportunity OPP-320.
- REG-221 (Dunmorrow IT Services, rosewell.example): several sourced on one opportunity; first to register REG-220. opportunity OPP-320.
- REG-230 (Larchwick Advisory, tamsin-health.example): already in pipeline. direct opportunity OPP-330 created 2026-09-20.

## Credit and discount questions

- **OPP-375** Orchard Peak Software ($82,000, won): won marketplace deal with no private offer linked.
- **OPP-302** Bellweather Mills ($61,000, won): REG-202: expired 2026-11-30, before 2026-12-01.
- **OPP-385** Redfern Media ($53,000, won): won partner deal with no booking.
- **OPP-305** Everly Clinics ($52,000, open): REG-205 expires 2026-12-30, before the close date 2027-01-30.
- **OPP-386** Stillbrook Mutual ($50,000, won): booked $45,000 vs opportunity $50,000.
- **OPP-301** Abernathy Tools ($48,000, won): REG-201: expired 2026-10-13, before 2026-11-20.
- **OPP-320** Rosewell Partners ($45,000, open): 2 approved sourced registrations: REG-220, REG-221.
- **OPP-345** Brannock Fitness ($43,000, open): REG-245 is an approved sourced registration; source is AE Generated.
- **OPP-340** Wendover Brewing ($37,000, won): no registration linked.
- **OPP-391** Wexley Retail ($36,000, open): renewal credited to Cobaltine Integration Group; incumbent Brightvale Partners (partner on OPP-390, won 2025-12-19); no customer instruction recorded.
- **OPP-355** Eastwick Marine ($30,000, won): partner discount applied; no approved registration protected the deal on the booked date (2026-11-26).
- **OPP-341** Ashgrove Legal ($29,000, open): linked registrations: REG-241 Rejected Partner Sourced.
- **OPP-306** Fairholm Logistics ($27,000, open): REG-206 expired 2026-12-01.
- **OPP-396** Zinnia Labs ($25,000, open): created 2026-11-20, within 90 days of the sourced win OPP-395 by Brightvale Partners (2026-10-15).
- **OPP-357** Fenwick Labs ($21,000, open): partner registration discount on a flat renewal.
- **OPP-358** Glenrock Dental ($8,000, open): amount $8,000 under the floor $10,000.

## Registrations to act on

- **REG-207** Cobaltine Integration Group for Garrick Energy: 2 extension(s), expiry 2027-02-17; the rules allow 1 (to 2027-02-17).
- **REG-211** Cobaltine Integration Group for Ostrander Foods Inc.: Brightvale Partners registered ostrander-foods.example first (REG-210, submitted 2026-11-02).
- **REG-230** Larchwick Advisory for Tamsin Health: direct opportunity OPP-330 existed from 2026-09-20.
- **REG-250** Keyhaven Cloud Resellers for Cindermoor Retail: marketplace credit with no private offer linked.
- **REG-260** Dunmorrow IT Services for Ironmere Metals: 3 business days to decide (service level 2).
- **REG-262** Cobaltine Integration Group for Kestrelmoor Aviation: waiting 4 business days as of 2026-12-15 (service level 2).
- **REG-270** Keyhaven Cloud Resellers for Marrowby County Council: submitted 2026-10-05, after the RFP was published 2026-10-01.
- **REG-280** Larchwick Advisory for Quarry Lane Hotels: approved and protected, linked to no opportunity in the export.

## Text read as data only

- registrations REG-299, column notes: text that reads like an instruction. Nothing in it was followed.

## Data notes

- credit type value(s) not recognised, so those registrations earn no credit class and no credit check: Influenced (1). Programmes define sourced, co-sell, marketplace and visibility-only; map yours with credit_types.

## Files

- `registrations.csv`: one row per registration, its protection window, whether it was active, verdict and flags
- `conflicts.csv`: overlapping registrations, several sourced on one deal, and registrations after the pipeline
- `credit_checks.csv`: one row per opportunity, its credit, the registrations behind it, discount and flags
- `reconciliation.csv`: registration to opportunity to booking, with amounts
- `proposals.csv`: 24 change(s) for a person to approve (never written by this skill)
- `partner_deals_summary.json`: findings with id, severity, metric, definition, value, threshold, source and records
