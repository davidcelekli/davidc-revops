# Quote: Order form: Copperleaf Health

Status: **needs approval**. Template order\_form, USD, 12 months from 2027-01-15.

**Before you send it:** the clauses are the starter template's example terms, not legal advice: replace them with your own reviewed wording, or have your lawyer approve them as they are, before the customer gets this document.

The document is refused until the discounts below are approved (add them to the quote's `approved` list) or lowered.

## Totals

| Measure | Amount |
| --- | ---: |
| Year 1 net | $42,650.00 |
| List price of recurring lines (as priced) | $45,600.00 |
| Discounts on recurring lines | $7,200.00 |
| One-time items and credits | $4,250.00 |
| **TCV** (every line, every year) | **$42,650.00** |
| **ACV** (recurring net × 12 ÷ 12 term months) | **$38,400.00** |
| Recurring lines at catalogue list price, for the months each year covers | $45,600.00 |
| Effective discount vs catalogue list | 15.79% |

TCV and ACV are the engine's sums of rounded lines. ACV is the recurring net per year of the term. The effective discount is the recurring lines' net against the same lines at catalogue list price for the months each year covers, so volume-tier prices, agreed prices and percentage discounts count and an uplift lowers it.

## Year 1

| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAT-CORE | Core platform | 1 | $24,000.00 | $24,000.00 | 30% | $7,200.00 | $16,800.00 |
| SEAT | User seat | 60 | $360.00 | $21,600.00 | - | - | $21,600.00 |
| TRAIN | Training day (one-time) | 2 | $2,500.00 | $5,000.00 | 15% | $750.00 | $4,250.00 |
| | **Net** | | | | | | **$42,650.00** |

Why each price is what it is:

- PLAT-CORE: discount agreed on the line
- SEAT: volume tier from 1 (Seat volume)
- TRAIN: discount agreed on the line

## Approvals

- Year 1, PLAT-CORE: 30% off, above the 20% limit (Rep discount limit): **waiting for approval**.
- Year 1, TRAIN: 15% off, above the 10% limit (Services discount limit): **waiting for approval**.

Quote hash: `6dd856dc6c53ce889703ef21fe76943ab3f804752a41fd27b51622724d8b8375`. Bind an approval to this exact quote by giving it as `quote_hash`, with `at` (the day it was given) and, if it lapses, `expires_on`. Any change to a priced line, the term, the dates, the customer or the special terms changes the hash, and a bound approval then releases nothing.

## Legal wording

The wording is the approved template's (order\_form), with nothing added. It needs no approval.

**Free text the customer will see, not checked as terms.** No check proves these harmless: read them before you approve or send the quote.

| Where | Text | Needs legal |
| --- | --- | --- |
| value "data\_region" | United States | no |
| value "entities\_covered" | Copperleaf Health and its two sample clinics | no |
| value "permitted\_users" | Named staff users on the order form | no |
| value "remittance\_details" | Bank details are printed on each invoice | no |
| value "use\_case" | Clinic operations dashboards (no patient records) | no |

**Names, addresses and other facts the customer will see, as typed.** They need no approval while they are what the blank asks for; read them all the same.

| Where | Text |
| --- | --- |
| value "agreement\_date" | 2026-09-01 |
| value "billing\_frequency" | Annually in advance |
| value "customer.billing\_address" | 8 Example Row, Sampleville |
| value "customer.billing\_contact" | Priya Natarajan |
| value "customer.billing\_email" | ap.copperleaf@example.com |
| value "customer.company\_number" | CLH-20931 |
| value "customer.name" | Copperleaf Health |
| value "customer.phone" | 555-0177 |
| value "customer.po\_number" | PO-CLH-5521 |
| value "customer.registered\_address" | 8 Example Row, Sampleville |
| value "customer.tax\_id" | EX-TAX-220931 |
| value "offer\_expires" | 2027-01-10 |
| value "order\_number" | Q-2027-0115 |
| value "payment\_method" | ACH transfer |
| value "payment\_terms" | Net 30 |
| value "seller\_address" | 1 Sample Street, Exampleton |
| value "seller\_legal\_name" | Example Software Ltd |
| value "seller\_name" | Example Software Ltd |
| signatory client, name | Lee Marsh |
| signatory client, title | COO |
| signatory client, email | lee.marsh@example.com |
| signatory provider, name | Sam Okafor |
| signatory provider, title | VP Sales |
| signatory provider, email | sam.okafor@example.org |

Wording hash: `1115de1b1d61d800ce178165efd0158c59d2b908753195703a2b6a540526a1bb`. A legal approval is year all, sku legal\_wording, discount_percent 0, with this `wording_hash` and the approver's title as `role`. Any change to the wording changes the hash. The commercial terms have their own: `quote_hash`, or `terms_hash` (`5fbd8c01658900b7c94f3cbec3ebd496d0608cd4fc11ede6e7ca85571d3fa647`), which a new contact, address, tax id or PO number does not change.

## Warnings

None.

## Rules not applied

- Autumn promotion (term\_discount): ended 2025-11-30, before the quote's start 2027-01-15.

## Document lint

No urgency or unprovable claim found. Placeholders and missing essentials, if any, are listed under Document readiness.

## Document readiness

Every template variable has a value.

Amounts are exact decimals, each line rounded half away from zero to the currency's minor unit; totals are sums of rounded lines. Not tax, legal or accounting advice.
