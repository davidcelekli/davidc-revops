# Quote: Order form: Copperleaf Health

Status: **needs approval**. Template order\_form, USD, 12 months from 2027-01-15.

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

## Warnings

None.

## Rules not applied

- Autumn promotion (term\_discount): ended 2025-11-30, before the quote's start 2027-01-15.

## Document lint

No urgency or unprovable claim found. Placeholders and missing essentials, if any, are listed under Document readiness.

## Document readiness

Every template variable has a value.

Amounts are exact decimals, each line rounded half away from zero to the currency's minor unit; totals are sums of rounded lines. Not tax, legal or accounting advice.
