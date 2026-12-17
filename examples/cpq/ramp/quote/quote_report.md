# Quote: Order form: Harbor Lane Analytics, 18-month ramp

Status: **ready**. Template order\_form, GBP, 18 months from 2027-01-01.

**Before you send it:** the clauses are the starter template's example terms, not legal advice: replace them with your own reviewed wording, or have your lawyer approve them as they are, before the customer gets this document.

## Totals

| Measure | Amount |
| --- | ---: |
| Year 1 net | £62,712.50 |
| Year 2 (6 months) net | £32,169.38 |
| List price of recurring lines (as priced) | £94,612.50 |
| Discounts on recurring lines | £4,730.62 |
| One-time items and credits | £5,000.00 |
| **TCV** (every line, every year) | **£94,881.88** |
| **ACV** (recurring net × 12 ÷ 18 term months) | **£59,921.25** |
| Recurring lines at catalogue list price, for the months each year covers | £96,000.00 |
| Effective discount vs catalogue list | 6.37% |

TCV and ACV are the engine's sums of rounded lines. ACV is the recurring net per year of the term. The effective discount is the recurring lines' net against the same lines at catalogue list price for the months each year covers, so volume-tier prices, agreed prices and percentage discounts count and an uplift lowers it.

## Year 1

| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAT-CORE | Core platform | 1 | £20,000.00 | £20,000.00 | 5% | £1,000.00 | £19,000.00 |
| SEAT | User seat | 100 | £300.00 | £30,000.00 | 5% | £1,500.00 | £28,500.00 |
| SEAT | User seat (from 2027-07-01) | 50 | £135.00 | £6,750.00 | 5% | £337.50 | £6,412.50 |
| SSO | Single sign-on add-on | 1 | £4,000.00 | £4,000.00 | 5% | £200.00 | £3,800.00 |
| ONBOARD | Onboarding (one-time) | 1 | £5,000.00 | £5,000.00 | - | - | £5,000.00 |
| | **Net** | | | | | | **£62,712.50** |

Why each price is what it is:

- PLAT-CORE: spend of 69,000 GBP a year at list, tier from 60,000 (Spend ladder GBP)
- SEAT: volume tier from 1 (Seat volume GBP); spend of 69,000 GBP a year at list, tier from 60,000 (Spend ladder GBP)
- SEAT: volume tier from 150 (Seat volume GBP), reached with 150 in all; priced for 6 of 12 months, from 2027-07-01; spend of 69,000 GBP a year at list, tier from 60,000 (Spend ladder GBP)
- SSO: spend of 69,000 GBP a year at list, tier from 60,000 (Spend ladder GBP)

## Year 2 (6 months)

| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAT-CORE | Core platform | 1 | £10,500.00 | £10,500.00 | 5% | £525.00 | £9,975.00 |
| SEAT | User seat | 150 | £141.75 | £21,262.50 | 5% | £1,063.12 | £20,199.38 |
| SSO | Single sign-on add-on | 1 | £2,100.00 | £2,100.00 | 5% | £105.00 | £1,995.00 |
| | **Net** | | | | | | **£32,169.38** |

Why each price is what it is:

- PLAT-CORE: 5% a year uplift (Yearly uplift); priced for 6 of 12 months; spend of 69,000 GBP a year at list, tier from 60,000 (Spend ladder GBP)
- SEAT: volume tier from 150 (Seat volume GBP); 5% a year uplift (Yearly uplift); priced for 6 of 12 months; spend of 69,000 GBP a year at list, tier from 60,000 (Spend ladder GBP)
- SSO: 5% a year uplift (Yearly uplift); priced for 6 of 12 months; spend of 69,000 GBP a year at list, tier from 60,000 (Spend ladder GBP)

## Invoice schedule

| Invoice | Invoice date | Due date | Covers | Amount |
| ---: | --- | --- | --- | ---: |
| 1 | 2027-01-01 | 2027-02-15 | 2027-01-01 to 2027-03-31 | £17,825.00 |
| 2 | 2027-04-01 | 2027-05-16 | 2027-04-01 to 2027-06-30 | £12,825.00 |
| 3 | 2027-07-01 | 2027-08-15 | 2027-07-01 to 2027-09-30 | £16,031.25 |
| 4 | 2027-10-01 | 2027-11-15 | 2027-10-01 to 2027-12-31 | £16,031.25 |
| 5 | 2028-01-01 | 2028-02-15 | 2028-01-01 to 2028-03-31 | £16,084.69 |
| 6 | 2028-04-01 | 2028-05-16 | 2028-04-01 to 2028-06-30 | £16,084.69 |
| | | | **Total** | **£94,881.88** |

Each instalment is cut to the minor unit, with the remainder on the last of its contract year, so the invoices add up to the TCV. One-time items are on the first invoice they fall with. Taxes and usage above the commitment are not included.

## Margin (internal, not on the document)

Lines with a known cost: £94,881.88 net, £22,625.00 cost, 76.15% margin.

## Approvals

- Year 1, margin:ONBOARD: the margin is 30.00%, below the 60% floor by 30.00 points (Margin floor); approve as year Year 1, sku margin:ONBOARD, discount_percent 30; needs CFO: approved by Marta Finch (CFO) on 2026-12-08, until 2027-01-31, bound to this quote.
- all, payment\_terms:quarterly-advance-net45: Net 45 is past the standard Net 30 (Standard payment terms); approve as year all, sku payment\_terms:quarterly-advance-net45, discount_percent 0; needs CFO: approved by Marta Finch (CFO) on 2026-12-08, until 2027-01-31, bound to this quote.

Quote hash: `3f6e67bb3681de76d170076412cb678c28d85a64a8a07a97604ed8e621b23593`. Bind an approval to this exact quote by giving it as `quote_hash`, with `at` (the day it was given) and, if it lapses, `expires_on`. Any change to a priced line, the term, the dates, the customer or the special terms changes the hash, and a bound approval then releases nothing.

Where a limit names approvers, give the approver's title as `role` on the approval (or in `by`). The whole title is matched, and one ranked below the one named releases nothing. Ranks: 1 manager, sales manager, director; 2 VP, head of sales, CRO; 3 CFO, CEO.

## Legal wording

The wording is the approved template's (order\_form), with nothing added. It needs no approval.

**Free text the customer will see, not checked as terms.** No check proves these harmless: read them before you approve or send the quote.

| Where | Text | Needs legal |
| --- | --- | --- |
| value "data\_region" | United Kingdom | no |
| value "entities\_covered" | Harbor Lane Analytics only | no |
| value "permitted\_users" | Up to 150 named users | no |
| value "remittance\_details" | Bank details are printed on each invoice | no |
| value "use\_case" | Operational reporting for the analytics team | no |

**Names, addresses and other facts the customer will see, as typed.** They need no approval while they are what the blank asks for; read them all the same.

| Where | Text |
| --- | --- |
| value "agreement\_date" | 2026-11-02 |
| value "customer.billing\_address" | 12 Example Quay, Springfield |
| value "customer.billing\_contact" | Morgan Lee |
| value "customer.billing\_email" | accounts.harborlane@example.com |
| value "customer.company\_number" | HLA-00412 |
| value "customer.name" | Harbor Lane Analytics |
| value "customer.phone" | 555-0142 |
| value "customer.po\_number" | PO-HLA-2027-07 |
| value "customer.registered\_address" | 12 Example Quay, Springfield |
| value "customer.tax\_id" | EX-TAX-104412 |
| value "offer\_expires" | 2026-12-31 |
| value "order\_number" | Q-2027-0107 |
| value "payment\_method" | Bank transfer |
| value "seller\_address" | 1 Sample Street, Exampleton |
| value "seller\_legal\_name" | Example Software Ltd |
| value "seller\_name" | Example Software Ltd |
| signatory client, name | Dana Rivers |
| signatory client, title | Head of Operations |
| signatory client, email | dana.rivers@example.com |
| signatory provider, name | Sam Okafor |
| signatory provider, title | VP Sales |
| signatory provider, email | sam.okafor@example.org |

Wording hash: `2b865e0e56a4984b164ed914089aa4832b1f264653026cc19b146877138ccd21`. A legal approval is year all, sku legal\_wording, discount_percent 0, with this `wording_hash` and the approver's title as `role`. Any change to the wording changes the hash. The commercial terms have their own: `quote_hash`, or `terms_hash` (`9f61632c44aed0b5f100305c80bbf5e42a4a5b99f40e7cd4849c5362a36fff60`), which a new contact, address, tax id or PO number does not change.

## Warnings

None.

## Rules not applied

- Seat volume USD (volume\_tier): is for USD, and the quote is in GBP.
- No discount on monthly billing (discount\_limit): its applies\_when does not match this quote.

## Document lint

No urgency or unprovable claim found. Placeholders and missing essentials, if any, are listed under Document readiness.

## Document readiness

Every template variable has a value.

Amounts are exact decimals, each line rounded half away from zero to the currency's minor unit; totals are sums of rounded lines. Not tax, legal or accounting advice.
