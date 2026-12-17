# Quote: Amendment: Harbor Lane Analytics, Core to Pro

Status: **ready**. Template amendment, USD, 8 months from 2027-05-01.

**Before you send it:** the clauses are the starter template's example terms, not legal advice: replace them with your own reviewed wording, or have your lawyer approve them as they are, before the customer gets this document.

## Totals

| Measure | Amount |
| --- | ---: |
| Rest of term net | $16,000.00 |
| List price of recurring lines (as priced) | $32,000.00 |
| Discounts on recurring lines | $0.00 |
| One-time items and credits | -$16,000.00 |
| **TCV** (every line, every year) | **$16,000.00** |
| **ACV** (recurring net × 12 ÷ 8 term months) | **$48,000.00** |
| Recurring lines at catalogue list price, for the months each year covers | $32,000.00 |
| Effective discount vs catalogue list | 0.00% |

TCV and ACV are the engine's sums of rounded lines. ACV is the recurring net per year of the term. The effective discount is the recurring lines' net against the same lines at catalogue list price for the months each year covers, so volume-tier prices, agreed prices and percentage discounts count and an uplift lowers it.

## Rest of term (2027-05-01 to 2027-12-31)

| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAT-PRO | Pro platform, prorated to the end of the term | 1 | $32,000.00 | $32,000.00 | - | - | $32,000.00 |
| PLAT-CORE | Credit for 8 unused months of Core platform (one-time) | 1 | -$16,000.00 | -$16,000.00 | - | - | -$16,000.00 |
| | **Net** | | | | | | **$16,000.00** |

Why each price is what it is:

- PLAT-PRO: price agreed on the line
- PLAT-PRO: upgrade from PLAT-CORE, 8 months credited (Core to Pro upgrade)

## Approvals

No discount is above a discount limit, and there is no special term or custom line.

## Legal wording

The wording is the approved template's (amendment), with nothing added. It needs no approval.

**Free text the customer will see, not checked as terms.** No check proves these harmless: read them before you approve or send the quote.

| Where | Text | Needs legal |
| --- | --- | --- |
| year 1, label | Rest of term | no |
| Rest of term, period | 2027-05-01 to 2027-12-31 | no |
| Rest of term, PLAT-PRO, description | Pro platform, prorated to the end of the term | no |

**Names, addresses and other facts the customer will see, as typed.** They need no approval while they are what the blank asks for; read them all the same.

| Where | Text |
| --- | --- |
| value "agreement\_date" | 2026-11-02 |
| value "customer.name" | Harbor Lane Analytics |
| value "order\_number" | A-2027-0501 |
| value "seller\_address" | 1 Sample Street, Exampleton |
| value "seller\_name" | Example Software Ltd |
| signatory client, name | Dana Rivers |
| signatory client, title | Head of Operations |
| signatory client, email | dana.rivers@example.com |
| signatory provider, name | Sam Okafor |
| signatory provider, title | VP Sales |
| signatory provider, email | sam.okafor@example.org |

Wording hash: `f12c125e7ce89609432740e75a63f074de76d9e4267932a05419cd2b348197c1`. A legal approval is year all, sku legal\_wording, discount_percent 0, with this `wording_hash` and the approver's title as `role`. Any change to the wording changes the hash. The commercial terms have their own: `quote_hash`, or `terms_hash` (`ae5eed462c9061978dda65715e1139e25e62f8f0b2ae10ff9702a6110ddd23ed`), which a new contact, address, tax id or PO number does not change.

## Warnings

- Rest of term: the credit for PLAT-CORE is taken at its list price, for the quantity and months the quote gives; give upgrade\_from.unit\_price when the customer pays less, and check all three against the old order

## Rules not applied

- Autumn promotion (term\_discount): ended 2025-11-30, before the quote's start 2027-05-01.

## Document lint

The essentials (price total, dates, payment terms, party) were not checked: the template amendment is not on the lint's require_for list. Placeholders and claims were checked.

No urgency or unprovable claim found. Placeholders and missing essentials, if any, are listed under Document readiness.

## Document readiness

Every template variable has a value.

Amounts are exact decimals, each line rounded half away from zero to the currency's minor unit; totals are sums of rounded lines. Not tax, legal or accounting advice.
