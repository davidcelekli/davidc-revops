---
type: Case Study
title: "Public case: Embotelladoras ARCA replaces hand-drawn, unbalanced sales territories with a balancing model (2010)"
description: "A Mexican Coca-Cola bottler's hand-drawn Monterrey territories were up to 25 percent off target on customers and demand; a model held all 50 within 5 percent and cut workload spread by 24 percent."
status: draft
tags: [case, public, territories]
x-revops-case-profile: { offering: physical-product, industry: "soft drink bottling and distribution", era: 2010 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: arca, resource: /sources/lopez-perez-rios-mercado-arca-territory-2013.md }
  - { id: zs, resource: /sources/sellingpower-zs-territory-balance.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/unbalanced-territories.md }
  - { rel: illustrates, to: /connective/icp-segmentation-territories.md }
  - { rel: illustrates, to: /metrics/territory-potential-balance.md, note: "balanced on workload (customers, demand), not potential" }
---

# Public case: Embotelladoras ARCA replaces hand-drawn, unbalanced sales territories with a balancing model (2010)

This is a public case, read in a refereed practice paper written by the team that built the model, with a letter from the company. These are route-sales and delivery territories at a drinks bottler, not B2B account territories, and the results are self-reported.

## Situation

Embotelladoras ARCA bottles and distributes Coca-Cola and other soft drinks from Monterrey, Mexico. It splits its customers into territories, each served by salespeople and delivery trucks.[^arca] Before 2009, planners drew the territories by hand from experience: they picked seed city blocks, gave every other block to the nearest seed, then moved border blocks by eye. Compactness came first.[^arca]

## What was wrong

- The territories were badly out of balance on number of customers and product demand. The authors put it at up to 30 percent off target in one place and 20–25 percent in another, with some territories up to 25 percent off.[^arca]
- Some salesmen and truck drivers finished their shifts very early and others very late, which caused dissatisfaction.[^arca]
- Planners resisted change because they were comfortable with designs they had used for several years.[^arca]

## What changed

- Salespeople with GPS handhelds located about 65,000 customers in Monterrey, grouped into 5,000 city-block units.[^arca]
- A mixed-integer model built 50 territories balanced on both customer count and demand, within 5 percent of target, while keeping compactness and staying close to the existing plan.[^arca]
- The model-based plans were put in place from mid-2010. The near-5 percent result, against 25 percent before, is what persuaded senior management.[^arca]

## Results

As reported by the authors and the company:[^arca]

- The standard deviation of customers per territory, the workload per salesperson, fell by 24 percent on average.
- The company estimates a 3 percent sales increase from the new alignment.
- Planning time fell from two weeks to under an hour (the company's letter says a single day), which let the company refine its capacity each season.
- The authors report an optimisation of 30 delivery routes in Monterrey, a 15 percent reduction from the original number, truck investment deferred by about 8 percent of the fleet, and 5 percent more volume delivered per route per day.
- Territory overlaps were removed, so ownership of a new customer became clear.

## Lessons

- Territories drawn for convenience (here, compactness) came out badly unbalanced on customers and demand, and the people in them ended shifts very early or very late, which caused dissatisfaction.[^arca] The same pattern shows up in sales forces: ZS reported more than half the territories it studied at least 15% off the ideal workload.[^zs]
- Showing the spread, territory by territory, against a stated tolerance is what moved management to accept a redesign.[^arca]
- **Check to apply:** for each team, compute every territory's account count, demand or potential, and workload as a share of the team average, and list those more than 15% above or below; then ask when territories were last re-cut and on what measure.
- **Evidence boundary:** one company's self-reported results, without a control group, in route sales and delivery. It balances on customer count and demand, not on account potential, and the paper is inconsistent on some figures (imbalance, planning time, start date).

## How it transfers

- **What carries over:** Measure each territory's customer count and demand against the team average and a stated tolerance; ARCA's model held all 50 territories within 5 percent of target, where the hand-drawn ones had been up to 25 percent off.[^arca]
- **What was specific to this case:** These were route-sales and delivery territories for a soft-drink bottler in one city, with about 65,000 customers located by GPS and balanced on customer count and demand, not on account potential.[^arca]
- **For a smaller or differently priced company:** Run the same check in a spreadsheet: for a team of five to ten reps, list each rep's account count, open pipeline and potential as a share of the team average and flag anyone more than 15% off; an optimisation model only pays when thousands of accounts must be placed. A usage-priced company should balance on current consumption and expected growth rather than on customer count.

[^arca]: López-Pérez and Ríos-Mercado, "Embotelladoras ARCA Uses Operations Research to Improve Territory Design Plans", Interfaces 43(3), 2013.
[^zs]: Selling Power, "Territorial dominance: perfect balance", 2010-02-02 (quoting ZS Associates).
