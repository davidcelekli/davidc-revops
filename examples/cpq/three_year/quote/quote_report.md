# Quote: Order form: Meridian Freight (three years)

Status: **ready**. Template order\_form, USD, 36 months from 2027-02-01.

## Totals

| Measure | Amount |
| --- | ---: |
| Year 1 net | $68,210.00 |
| Year 2 net | $73,466.20 |
| Year 3 net | $78,608.51 |
| List price of recurring lines (as priced) | $241,277.92 |
| Discounts on recurring lines | $20,993.21 |
| One-time items and credits | $0.00 |
| **TCV** (every line, every year) | **$220,284.71** |
| **ACV** (recurring net × 12 ÷ 36 term months) | **$73,428.24** |
| Recurring lines at catalogue list price, for the months each year covers | $243,600.00 |
| Effective discount vs catalogue list | 9.57% |

TCV and ACV are the engine's sums of rounded lines. ACV is the recurring net per year of the term. The effective discount is the recurring lines' net against the same lines at catalogue list price for the months each year covers, so volume-tier prices, agreed prices and percentage discounts count and an uplift lowers it.

## Year 1

| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAT-CORE | Core platform | 1 | $24,000.00 | $24,000.00 | 15% | $3,600.00 | $20,400.00 |
| SUP-PREM | Premium support | 1 | $9,000.00 | $9,000.00 | 15% | $1,350.00 | $7,650.00 |
| SEAT | User seat | 120 | $315.00 | $37,800.00 | 5% | $1,890.00 | $35,910.00 |
| API-CALLS | API calls (1-1,000,000) | 1,000,000 | $0.002 | $2,000.00 | - | - | $2,000.00 |
| API-CALLS | API calls (1,000,001-5,000,000) | 1,500,000 | $0.0015 | $2,250.00 | - | - | $2,250.00 |
| ONBOARD | Onboarding (included with Platform with premium support) (one-time) | 1 | $6,000.00 | $6,000.00 | 100% | $6,000.00 | $0.00 |
| | **Net** | | | | | | **$68,210.00** |

Why each price is what it is:

- Platform with premium support: all of PLAT-CORE, SUP-PREM are on Year 1
- PLAT-CORE: term of 36 months (Three-year term); bundle (Platform with premium support)
- SUP-PREM: bundle (Platform with premium support); discount agreed on the line
- SEAT: volume tier from 100 (Seat volume); term of 36 months (Three-year term)
- API-CALLS: graduated tiers (API bands)

## Year 2

| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAT-CORE | Core platform | 1 | $25,680.00 | $25,680.00 | 15% | $3,852.00 | $21,828.00 |
| SUP-PREM | Premium support | 1 | $9,630.00 | $9,630.00 | 10% | $963.00 | $8,667.00 |
| SEAT | User seat | 120 | $337.05 | $40,446.00 | 5% | $2,022.30 | $38,423.70 |
| API-CALLS | API calls (1-1,000,000) | 1,000,000 | $0.00214 | $2,140.00 | - | - | $2,140.00 |
| API-CALLS | API calls (1,000,001-5,000,000) | 1,500,000 | $0.001605 | $2,407.50 | - | - | $2,407.50 |
| | **Net** | | | | | | **$73,466.20** |

Why each price is what it is:

- Platform with premium support: all of PLAT-CORE, SUP-PREM are on Year 2
- PLAT-CORE: 7% a year uplift (Yearly uplift); term of 36 months (Three-year term); bundle (Platform with premium support)
- SUP-PREM: 7% a year uplift (Yearly uplift); bundle (Platform with premium support)
- SEAT: volume tier from 100 (Seat volume); 7% a year uplift (Yearly uplift); term of 36 months (Three-year term)
- API-CALLS: graduated tiers (API bands); 7% a year uplift (Yearly uplift)

## Year 3

| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAT-CORE | Core platform | 1 | $27,477.60 | $27,477.60 | 15% | $4,121.64 | $23,355.96 |
| SUP-PREM | Premium support | 1 | $10,304.10 | $10,304.10 | 10% | $1,030.41 | $9,273.69 |
| SEAT | User seat | 120 | $360.6435 | $43,277.22 | 5% | $2,163.86 | $41,113.36 |
| API-CALLS | API calls (1-1,000,000) | 1,000,000 | $0.00229 | $2,290.00 | - | - | $2,290.00 |
| API-CALLS | API calls (1,000,001-5,000,000) | 1,500,000 | $0.001717 | $2,575.50 | - | - | $2,575.50 |
| | **Net** | | | | | | **$78,608.51** |

Why each price is what it is:

- Platform with premium support: all of PLAT-CORE, SUP-PREM are on Year 3
- PLAT-CORE: 7% a year uplift (Yearly uplift); term of 36 months (Three-year term); bundle (Platform with premium support)
- SUP-PREM: 7% a year uplift (Yearly uplift); bundle (Platform with premium support)
- SEAT: volume tier from 100 (Seat volume); 7% a year uplift (Yearly uplift); term of 36 months (Three-year term)
- API-CALLS: graduated tiers (API bands); 7% a year uplift (Yearly uplift)

## Approvals

- all, special\_term:14f28305e505: special term "Price hold for added seats" is non-standard (approve as year all, sku special\_term:14f28305e505, discount_percent 0; needs deal desk and finance (legal for a legal clause)): approved by Deal desk (Deal desk) on 2026-10-21 (approval not bound to this quote: it names no quote_hash).

Quote hash: `7ce833d9d206d57714e0943019d9d11eeeb757eae75833232964e2b1acfabba8`. Bind an approval to this exact quote by giving it as `quote_hash`, with `at` (the day it was given) and, if it lapses, `expires_on`. Any change to a priced line, the term, the dates, the customer or the special terms changes the hash, and a bound approval then releases nothing.

## Warnings

None.

## Rules not applied

- Autumn promotion (term\_discount): ended 2025-11-30, before the quote's start 2027-02-01.

## Document lint

No urgency or unprovable claim found. Placeholders and missing essentials, if any, are listed under Document readiness.

## Document readiness

Every template variable has a value.

3 changes were applied before pricing; quote.json is the quote after them.

Amounts are exact decimals, each line rounded half away from zero to the currency's minor unit; totals are sums of rounded lines. Not tax, legal or accounting advice.
