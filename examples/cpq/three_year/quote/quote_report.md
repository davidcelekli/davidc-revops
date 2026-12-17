# Quote: Order form: Meridian Freight (three years)

Status: **ready**. Template order\_form, USD, 36 months from 2027-02-01.

**Before you send it:** the clauses are the starter template's example terms, not legal advice: replace them with your own reviewed wording, or have your lawyer approve them as they are, before the customer gets this document.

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

## Legal wording

1 difference from the approved template order\_form: approved by Lee Park (General Counsel).

| Change | Where | Before | After | Why |
| --- | --- | --- | --- | --- |
| filled | special term 1 | - | Price hold for added seats: Seats added during the term are priced at the seat unit price of the year they are added in. | a clause the template does not have |

**Free text the customer will see, not checked as terms.** No check proves these harmless: read them before you approve or send the quote.

| Where | Text | Needs legal |
| --- | --- | --- |
| value "data\_region" | European Union | no |
| value "entities\_covered" | Meridian Freight and its wholly owned subsidiaries | no |
| value "permitted\_users" | Named users up to the seats on this order | no |
| value "remittance\_details" | Bank details are printed on each invoice | no |
| value "use\_case" | Fleet and shipment reporting across regions | no |

**Names, addresses and other facts the customer will see, as typed.** They need no approval while they are what the blank asks for; read them all the same.

| Where | Text |
| --- | --- |
| value "agreement\_date" | 2026-10-20 |
| value "billing\_frequency" | Annually in advance |
| value "customer.billing\_address" | 400 Example Avenue, Port Sample |
| value "customer.billing\_contact" | Jonas Weller |
| value "customer.billing\_email" | ap.meridian@example.com |
| value "customer.company\_number" | MF-778120 |
| value "customer.name" | Meridian Freight |
| value "customer.phone" | 555-0123 |
| value "customer.po\_number" | PO-MF-2027-001 |
| value "customer.registered\_address" | 400 Example Avenue, Port Sample |
| value "customer.tax\_id" | EX-TAX-778120 |
| value "offer\_expires" | 2027-01-15 |
| value "order\_number" | Q-2027-0207-B |
| value "payment\_method" | Bank transfer |
| value "payment\_terms" | Net 45 |
| value "seller\_address" | 1 Sample Street, Exampleton |
| value "seller\_legal\_name" | Example Software Ltd |
| value "seller\_name" | Example Software Ltd |
| signatory client, name | Priya Natarajan |
| signatory client, title | CFO |
| signatory client, email | priya.n@example.com |
| signatory provider, name | Sam Okafor |
| signatory provider, title | VP Sales |
| signatory provider, email | sam.okafor@example.org |
| Year 1, API-CALLS, unused commitment | expires at the end of each contract year |
| Year 2, API-CALLS, unused commitment | expires at the end of each contract year |
| Year 3, API-CALLS, unused commitment | expires at the end of each contract year |

Wording hash: `a7ef1a5848131ed3b2610e4718a887ebd650917fe7ccafcf3ff3e9ce51c5cb2f`. A legal approval is year all, sku legal\_wording, discount_percent 0, with this `wording_hash` and the approver's title as `role`. Any change to the wording changes the hash. The commercial terms have their own: `quote_hash`, or `terms_hash` (`42c92feaf934dc79720b7ebfa025aec22a942fd04cdda4adca4c015bf430847b`), which a new contact, address, tax id or PO number does not change.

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
