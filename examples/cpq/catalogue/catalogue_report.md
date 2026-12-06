# Catalogue and pricing rule check

10 products and 13 rules, checked as of 2026-12-01. 6 findings.

## Findings

| Severity | Check | Subject | Detail |
| --- | --- | --- | --- |
| high | rule_names_unknown_sku | Partner add-on bundle | names PARTNER-AUDIT, not in the catalogue |
| medium | no_list_price | DATA-EXPORT | active, with no list price: every quote line needs an agreed unit price |
| medium | expired_rule | Autumn promotion | ended 2025-11-30 but is still marked active; quotes starting after that date skip it |
| medium | inactive_in_bundle | Reporting pack | package holds the inactive product LEGACY-RPT |
| medium | tier_over_limit | SEAT | a tier price of 270 against a list price of 360, with term 5% + package 3%, 31.00% off list, above the 20% limit (Rep discount limit): every quote that reaches it waits for approval, though no one agreed a discount; raise the limit for it or the tier price |
| low | tier_over_limit | API-CALLS | units in the top graduated band are priced at 0.001 against a list price of 0.002, 50.00% off list, above the 20% limit (Rep discount limit): every quote that reaches it waits for approval, though no one agreed a discount; raise the limit for it or the tier price |

## Recommendation candidates

The agent turns these into the final recommendations (see SKILL.md).

- **this week:** Make the volume tier prices and the discount limits agree **(decision for you)**. Why: 2 products (SEAT, API-CALLS) have tier prices further below list than their limit, so every quote at that volume waits for approval though nobody agreed a discount. Measure: quotes waiting for approval only because of a tier price. Owner: RevOps and finance. Effort: S.
- **this week:** Point each rule at products that exist. Why: rules name SKUs or families that are not in the catalogue (Partner add-on bundle); those parts of the rule never apply. Measure: rules naming unknown SKUs or families. Owner: RevOps. Effort: S.
- **this quarter:** Set a list price on every active product, or mark it inactive. Why: 1 active product (DATA-EXPORT) has no list price, so every quote line for them is a hand-typed price no limit compares with list. Measure: active products with no list price. Owner: RevOps and product. Effort: S.
- **this quarter:** Take inactive products out of bundles and packages, or bring them back. Why: bundles or packages hold inactive products (Reporting pack), so quotes built from them carry warnings or retired items. Measure: bundles and packages holding inactive products. Owner: RevOps. Effort: S.
- **this quarter:** Retire expired rules, and align automatic discounts with the approval limit. Why: 1 rule has ended (Autumn promotion). Measure: expired rules still listed; quotes waiting for approval on automatic discounts only. Owner: RevOps. Effort: S.
