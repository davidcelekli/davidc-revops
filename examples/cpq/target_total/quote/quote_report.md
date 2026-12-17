# Quote: Order form: Harbor Lane Analytics (agreed total)

Status: **ready**. Template order\_form, USD, 12 months from 2027-01-01.

**Before you send it:** the clauses are the starter template's example terms, not legal advice: replace them with your own reviewed wording, or have your lawyer approve them as they are, before the customer gets this document.

## Totals

| Measure | Amount |
| --- | ---: |
| Year 1 net | $40,800.00 |
| List price of recurring lines (as priced) | $43,200.00 |
| Discounts on recurring lines | $2,400.00 |
| One-time items and credits | $0.00 |
| **TCV** (every line, every year) | **$40,800.00** |
| **ACV** (recurring net × 12 ÷ 12 term months) | **$40,800.00** |
| Recurring lines at catalogue list price, for the months each year covers | $43,200.00 |
| Effective discount vs catalogue list | 5.56% |

TCV and ACV are the engine's sums of rounded lines. ACV is the recurring net per year of the term. The effective discount is the recurring lines' net against the same lines at catalogue list price for the months each year covers, so volume-tier prices, agreed prices and percentage discounts count and an uplift lowers it.

## Year 1

| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAT-CORE | Core platform | 1 | $24,000.00 | $24,000.00 | - | - | $24,000.00 |
| SEAT | User seat | 40 | $360.00 | $14,400.00 | 16.6667% | $2,400.00 | $12,000.00 |
| SSO | Single sign-on add-on | 1 | $4,800.00 | $4,800.00 | - | - | $4,800.00 |
| | **Net** | | | | | | **$40,800.00** |

Why each price is what it is:

- SEAT: volume tier from 1 (Seat volume); discount derived from the agreed total $12,000.00

## Approvals

No discount is above a discount limit, and there is no special term or custom line.

## Legal wording

The wording is the approved template's (order\_form), with nothing added. It needs no approval.

**Free text the customer will see, not checked as terms.** No check proves these harmless: read them before you approve or send the quote.

| Where | Text | Needs legal |
| --- | --- | --- |
| value "data\_region" | United States | no |
| value "entities\_covered" | Harbor Lane Analytics only | no |
| value "permitted\_users" | Up to 40 named users | no |
| value "remittance\_details" | Bank details are printed on each invoice | no |
| value "use\_case" | Operational reporting for the analytics team | no |

**Names, addresses and other facts the customer will see, as typed.** They need no approval while they are what the blank asks for; read them all the same.

| Where | Text |
| --- | --- |
| value "agreement\_date" | 2026-11-02 |
| value "billing\_frequency" | Annually in advance |
| value "customer.billing\_address" | 12 Example Quay, Springfield |
| value "customer.billing\_contact" | Morgan Lee |
| value "customer.billing\_email" | accounts.harborlane@example.com |
| value "customer.company\_number" | HLA-00412 |
| value "customer.name" | Harbor Lane Analytics |
| value "customer.phone" | 555-0142 |
| value "customer.po\_number" | PO-HLA-2027-11 |
| value "customer.registered\_address" | 12 Example Quay, Springfield |
| value "customer.tax\_id" | EX-TAX-104412 |
| value "offer\_expires" | 2026-12-31 |
| value "order\_number" | Q-2027-0102 |
| value "payment\_method" | Bank transfer |
| value "payment\_terms" | Net 30 |
| value "seller\_address" | 1 Sample Street, Exampleton |
| value "seller\_legal\_name" | Example Software Ltd |
| value "seller\_name" | Example Software Ltd |
| signatory client, name | Dana Rivers |
| signatory client, title | Head of Operations |
| signatory client, email | dana.rivers@example.com |
| signatory provider, name | Sam Okafor |
| signatory provider, title | VP Sales |
| signatory provider, email | sam.okafor@example.org |

Wording hash: `2b865e0e56a4984b164ed914089aa483c72d5aa1098ee3018b7c64a2ef0d905c`. A legal approval is year all, sku legal\_wording, discount_percent 0, with this `wording_hash` and the approver's title as `role`. Any change to the wording changes the hash. The commercial terms have their own: `quote_hash`, or `terms_hash` (`90d1095e532836efd81df9a6da6f19595a601e9486a9acf1d9fb52b2c56e64b1`), which a new contact, address, tax id or PO number does not change.

## Warnings

None.

## Rules not applied

- Autumn promotion (term\_discount): ended 2025-11-30, before the quote's start 2027-01-01.

## Document lint

No urgency or unprovable claim found. Placeholders and missing essentials, if any, are listed under Document readiness.

## Document readiness

Every template variable has a value.

Amounts are exact decimals, each line rounded half away from zero to the currency's minor unit; totals are sums of rounded lines. Not tax, legal or accounting advice.
