---
type: Failure Mode
title: "Tiered and volume pricing confused"
description: "The quote, the price book and the billing system disagree on whether a bracket price applies to every unit (volume) or only to the units inside each bracket (tiered), on which boundary is inclusive, or on which quantity picks the bracket, so quotes and invoices are mispriced and buying more can cost less."
status: draft
tags: [cpq, pricing, billing, quoting]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
sources:
  - { id: stripe, resource: /sources/stripe-tiered-pricing-docs.md }
  - { id: sfcpq, resource: /sources/salesforce-cpq-discount-schedules.md }
  - { id: recurly, resource: /sources/recurly-quantity-based-pricing.md }
  - { id: cb, resource: /sources/chargebee-pricing-models.md }
  - { id: mitx, resource: /sources/mitx-eoq-quantity-discounts.md }
  - { id: plos, resource: /sources/plos-quantity-discounts-2023.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/cpq-quoting.md }
  - { rel: occurs_in, to: /areas/billing-collections.md }
  - { rel: causes, to: /failure-modes/quote-order-mismatch.md }
  - { rel: signalled_by, to: /metrics/quote-data-integrity.md }
  - { rel: fix_verified_by, to: /metrics/quote-data-integrity.md }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/seat-subscription.md }
---

# Tiered and volume pricing confused

## What happens

A price list with brackets ("1–5 units at $7, 6–10 at $6.50, 11 and over at $6") can be read two ways.

- **Volume (all-units):** every unit gets the price of the bracket the total reaches. Under Stripe's example, 25 units cost 25 × $6 = $150.[^stripe]
- **Tiered (graduated):** each unit is priced by the bracket it falls in. The same 25 units cost $157.50.[^stripe]

A third model, stairstep or block, charges one flat price for a whole range: in Recurly's example, 25 seats and 100 seats both cost $150.[^recurly] Each system names these differently, which is itself a trap. Stripe calls both modes "tiered" and sets graduated or volume; Recurly and Chargebee use "tiered" to mean graduated only; Salesforce CPQ calls them Range and Slab.[^stripe][^recurly][^cb][^sfcpq]

When the quote tool, the price book and the billing system don't use the same model, the same deal gets different prices. On Salesforce's own Trailhead example, 250 key cards at $1.00 with 10% off from 100 and 20% off from 200 cost $200.00 as Range and $229.80 as Slab.[^sfcpq]

Three other details go wrong:

- **Volume pricing has cliffs.** Under all-units pricing, total cost jumps down at each break point.[^plos] The cheapest order is often exactly the break point, so buyers are pushed to order up to thresholds.[^mitx] Stripe warns that under volume tiers the total can fall as quantity rises.[^stripe] On Recurly's shirt prices ($10 each to 20, $9 over 20), 20 shirts cost $200 and 21 cost $189 (arithmetic on Recurly's prices).[^recurly]
- **Boundaries differ.** Salesforce CPQ's upper bounds are not inclusive, so a bracket for units 5 to 10 needs an upper bound of 11.[^sfcpq] Stripe's `up_to` is treated as inclusive in its examples.[^stripe] A bracket copied from one system to the other moves by one unit.[^unsourced]
- **The quantity that picks the bracket differs.** It can be one line, the whole quote, past purchases added in, or usage over a billing period.[^sfcpq][^stripe] Metered tiered usage can accumulate without reset or reset each period, and once the price is on a subscription that setting can't change.[^cb]

## Signal

- Quoted totals don't match invoiced totals on deals with bracket pricing (see [Quote data integrity](../metrics/quote-data-integrity.md)).[^unsourced]
- A customer's price per unit falls when they buy one more unit, or customers cluster at bracket edges.[^mitx][^stripe]
- The price book says "tiered" without saying graduated or volume.[^recurly][^stripe]
- Billing disputes about the unit price on usage or seat invoices.[^unsourced]

## How to check

- For each bracket-priced product, write down the model (volume, graduated, stairstep), the boundary rule and the quantity that picks the bracket, as set in the price book, the CPQ tool and the billing system. Compare all three.[^sfcpq][^stripe][^cb]
- Price a test quantity on each side of every boundary (for example 199, 200 and 201 units) in the quote tool and the billing system, and compare the totals.[^unsourced]
- Look for quantities where buying more costs less, and decide whether that is intended.[^stripe][^plos]

## Fix

- **Name the model exactly.** The price book states volume, graduated or stairstep, whether upper bounds are inclusive, and which quantity picks the bracket. Every system is set to match.[^sfcpq][^stripe]
- **One price definition.** Billing reads the price from the same definition the quote used, rather than re-keying it.[^unsourced]
- **Smooth or accept the cliffs.** Under volume pricing, either make each bracket's total at least the previous bracket's top total, or cap the price at the lower total. Otherwise accept that buyers will order to the break point.[^mitx][^unsourced]
- **Test at every boundary** whenever a price changes.[^unsourced]
- Owner: deal desk or pricing for the definition, RevOps and billing operations for the settings. Common snag: a mode can't be changed on live subscriptions, so the fix applies only to new prices; existing customers move at renewal.[^cb]

## How to verify the fix

Boundary tests give the same total in the quote tool and the billing system. Quote and invoice mismatches on bracket-priced products fall to zero ([Quote data integrity](../metrics/quote-data-integrity.md)).[^unsourced]

## What good looks like

- Every bracket price names its model, boundary rule and the quantity that sets the bracket.[^sfcpq][^stripe]
- Quote and billing use one price definition, and boundary tests run on every price change.[^unsourced]
- Where volume pricing creates cliffs, they are intended and documented.[^stripe]
- **By company type:** seat-based companies meet this at seat brackets. [Usage-based](../segments/usage-based.md) companies also have to choose between period and cumulative usage, which matters more.[^cb][^stripe]

## Varies by segment

[Usage-based](../segments/usage-based.md) pricing adds the question of whether usage accumulates or resets each period.[^cb] [Seat subscriptions](../segments/seat-subscription.md) meet it at seat brackets and on amendments that add seats mid-term.[^unsourced]

[^stripe]: Stripe, "Set up tiered pricing" and the Prices API reference (tiers_mode), undated.
[^sfcpq]: Salesforce, "Manage Your Quotes with Salesforce CPQ" help, discount schedules and block pricing, undated; Trailhead, "Override Volume-Based Discounts".
[^recurly]: Recurly, "Quantity-based pricing", modified 2026-06-03.
[^cb]: Chargebee, "What pricing models are available for plans, add-ons, and charges?" and the item price API reference, undated.
[^mitx]: MITx CTL.SC1x, "Key Concepts: EOQ Extensions", 2015.
[^plos]: Wang, "Flexible supplier selection and order allocation in the big data era with various quantity discounts", PLOS ONE, 2023-03-27.
[^unsourced]: The agent's reasoning; needs a source.
