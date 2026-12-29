---
type: Failure Mode
title: "53-week year compared as if it were 52"
description: "A company on a 52/53-week fiscal calendar compares a 53-week year or 14-week quarter with a 13-week one, or sets calendar-month targets against 4- and 5-week fiscal months, so growth, pace to plan and pay look better or worse than they are."
status: draft
tags: [reporting, planning, fiscal-calendar, retail]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
sources:
  - { id: nrf, resource: /sources/nrf-4-5-4-calendar.md }
  - { id: cfr, resource: /sources/ecfr-26-cfr-1-441-2.md }
  - { id: hd, resource: /sources/homedepot-q4-fy2024-results.md }
  - { id: tgt, resource: /sources/target-10k-fy2023.md }
  - { id: kr, resource: /sources/kroger-10k-fy2023.md }
  - { id: cost, resource: /sources/costco-10k-fy2024.md }
  - { id: cpaj, resource: /sources/cpa-journal-52-53-week-2022.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /connective/reporting-dashboards.md }
  - { rel: occurs_in, to: /connective/gtm-planning-quotas.md }
  - { rel: signalled_by, to: /metrics/bookings-pace-to-plan.md }
  - { rel: fix_verified_by, to: /metrics/bookings-pace-to-plan.md }
  - { rel: applies_to, to: /segments/physical-product.md }
---

# 53-week year compared as if it were 52

## What happens

Many retailers and restaurants use a 52/53-week fiscal year that always ends on the same weekday, split into months of 4, 5 and 4 weeks, so holidays line up and like days are compared with like.[^nrf][^cfr] In 2017 more than half of retail (58.2%) and restaurant and hotel (60.5%) companies used one.[^cpaj] Because 52 weeks are 364 days, a 53rd week is added every five to six years.[^nrf] Reports that don't allow for it go wrong three ways.

- **Growth is inflated in the long year.** Home Depot's 14-week fourth quarter of fiscal 2024 showed sales up 14.1% while comparable sales rose 0.8%; the extra week alone added about $2.5 billion.[^hd] Kroger's reported 2023 sales rose 1.2%, but without the extra week they fell 0.6%.[^kr] Target's extra week added $1.7 billion to a year in which sales fell 1.7%.[^tgt]
- **The next year looks weak.** Costco's 52-week fiscal 2024 growth was held back by one less week of sales,[^cost] and Home Depot guided 2.8% total growth but 1.0% comparable growth for the year after its 53-week year.[^hd]
- **Months don't compare.** Fiscal months of 4 and 5 weeks break month-to-month comparison,[^cpaj] so a target phased by calendar month against fiscal-month actuals shows false misses and false wins.[^unsourced]

Analysts in one study didn't build the extra week into forecasts and underestimated revenue and earnings in 14-week quarters, with the opposite error a year later.[^cpaj] Pay goes wrong too: cited work found CEO pay rose in 53-week years, and one company added a 53rd week without raising its profit targets, inflating bonuses.[^cpaj]

## Signal

- A quarter or year with an unusual jump or drop in growth, which disappears on a comparable-weeks basis.[^hd][^kr]
- Reports and plans that don't state how many weeks each period has.[^kr]
- [Bookings pace to plan](../metrics/bookings-pace-to-plan.md) swings in the 5-week months or in the 14-week quarter.[^unsourced]
- Quotas or bonus targets unchanged in a year with an extra week.[^cpaj]

## How to check

- Find the company's fiscal calendar and which years have 53 weeks; NRF's calendar marks fiscal 2028 as the next on its numbering, but companies can place the extra week in a different year (Home Depot's was fiscal 2024, Target's and Kroger's 2023).[^nrf][^hd][^tgt][^kr]
- Check whether period reports label the number of weeks, as Kroger's statements do.[^kr]
- Check whether plan phasing, quotas and bonus targets use the same calendar as actuals, and whether they were adjusted for the extra week.[^cpaj]

## Fix

- **Label the weeks.** Every period in a report carries its week count, as Kroger labels 53 weeks against 52.[^kr]
- **Compare like with like.** Report growth on a comparable-weeks basis alongside the reported figure: leave the extra week out of comparable sales, as Home Depot and Target do, or show figures excluding it, as Kroger does.[^hd][^tgt][^kr]
- **Normalise long-run tables** for 53-week years, as Costco does.[^cost]
- **Plan on the fiscal calendar.** Phase targets by fiscal week or fiscal month, not calendar month, and set quotas and bonus targets for the extra week explicitly.[^cpaj][^unsourced]
- Owner: finance for the calendar, RevOps for reports and quota phasing. Common snag: the extra week is handled in the board deck but not in the CRM's fiscal periods, so dashboards still mix them.[^unsourced]

## How to verify the fix

Growth in the 53-week year and the year after reads the same on reported and comparable-weeks bases once the extra week is shown separately, and pace to plan no longer swings with 5-week months.[^hd][^unsourced]

## What good looks like

- The fiscal calendar is documented, with its 53-week years listed ahead.[^nrf]
- Reports show the week count and a comparable-weeks growth figure.[^kr][^hd]
- Targets and quotas are phased on the same calendar as actuals and reset for the extra week.[^cpaj]
- **By company type:** a SaaS company on calendar months rarely meets this; retailers, restaurants and companies selling to them on a 4-5-4 calendar meet it every five to six years.[^nrf][^cpaj]

## Varies by segment

Most common in retail, restaurants and hotels, and in businesses selling [physical products](../segments/physical-product.md) through them.[^cpaj] A seller whose customers report on a 4-5-4 calendar may also need to translate their periods when comparing usage or sell-through.[^unsourced]

[^nrf]: National Retail Federation, "4-5-4 Calendar", with the 2026-2028 Retail Sales Reporting and 4-5-4 Merchandising Calendar, undated.
[^cfr]: 26 CFR 1.441-2, "Election of taxable year consisting of 52-53 weeks", eCFR text current to 2026-12-23.
[^hd]: The Home Depot, "Fourth Quarter and Fiscal 2024 Results", 2025-02-25.
[^tgt]: Target Corporation, Form 10-K for fiscal 2023, filed 2024-03-13.
[^kr]: The Kroger Co., Form 10-K for fiscal 2023, filed 2024-04-02.
[^cost]: Costco Wholesale, Form 10-K for fiscal 2024, filed 2024-10-09.
[^cpaj]: Filzen, Hartt and Hyatt, "How Long is a Year? A Deeper Look at 52/53-Week Reporting Conventions", The CPA Journal, 2022-03-16.
[^unsourced]: The agent's reasoning; needs a source.
