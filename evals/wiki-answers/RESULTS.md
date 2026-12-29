# Wiki answers eval: results

Written by `python3 tools/check_wiki_answers.py report`. 20 questions sampled at random from the practitioner set (seed 7), 5 facts each, model `claude-opus-5-6`, answers at most 300 words.

## Facts covered

| Facts | wiki arm | bare arm | difference (95% CI, paired by question) |
|---|---|---|---|
| from the wiki pages (3 per question) | 76% | 57% | +19 points (+11 to +28) |
| any good answer needs (2) | 75% | 70% | +5 points (+1 to +10) |
| all five | 76% | 62% | +14 points (+7 to +20) |

Questions where the wiki arm covered more facts: 13; fewer: 1; the same: 6 (sign test p = 0.002).

## Errors

| | wiki arm | bare arm |
|---|---|---|
| facts contradicted | 0 | 1 |
| clear errors the grader listed | 0 | 1 |

## How the wiki arm searched

21 distinct `wiki.py ask` calls; rewrites per call: none 0, one 0, two 3, three or more 18. Other commands tried, which the permission rule (wiki.py only) does not allow: 43.

## Can the grader fail an answer?

| Planted defect | caught |
|---|---|
| fact contradicted | 6 of 6 |
| fact deleted | 4 of 4 |
| fact deleted, checked by hand: The answer states the fact again in another sentence ("checking the last five onboarded customers for a baseline, dated target and first-value milestone"), which the deletion left in: present is right. | not counted |
| fact deleted, checked by hand: The answer states the fact again in another sentence ("to the engineer's first customer-visible reply"), which the deletion left in: present is right. | not counted |

Quotes that are not in the answer they quote: 0.

## Length and cost per answer

| | wiki arm | bare arm |
|---|---|---|
| words (limit 300) | 325 | 299 |
| seconds | 21 | 6 |
| turns | 4 | 0 |
| output tokens | 1377 | 660 |
| cost (USD, as the CLI reports it) | 0.12 | 0.01 |

## Per question

| Question | wiki arm (wiki facts, general) | bare arm |
|---|---|---|
| amendment-comparison | 1.0 of 3, 2.0 of 2 | 1.0 of 3, 2.0 of 2 |
| audit-lower-maturity | 1.5 of 3, 1.5 of 2 | 0.5 of 3, 1.0 of 2 |
| audit-resource-priority | 1.5 of 3, 1.5 of 2 | 0.0 of 3, 1.5 of 2 |
| auto-support-ack | 3.0 of 3, 1.0 of 2 | 2.5 of 3, 1.0 of 2 |
| battlecard-stale | 3.0 of 3, 1.5 of 2 | 1.5 of 3, 1.0 of 2 |
| burn-with-contraction | 2.5 of 3, 2.0 of 2 | 2.5 of 3, 2.0 of 2 |
| buyer-loss | 2.0 of 3, 1.5 of 2 | 2.0 of 3, 1.5 of 2 |
| commit-below-won | 3.0 of 3, 2.0 of 2 | 2.5 of 3, 2.0 of 2 |
| customer-value-baseline | 2.0 of 3, 1.0 of 2 | 2.0 of 3, 1.0 of 2 |
| data-fields-unused | 2.5 of 3, 2.0 of 2 | 2.0 of 3, 2.0 of 2 |
| hardware-first-value | 2.0 of 3, 1.0 of 2 | 1.5 of 3, 0.5 of 2 |
| late-renewal-contract | 2.0 of 3, 1.5 of 2 | 2.5 of 3, 1.5 of 2 |
| marketplace-fee-yield | 3.0 of 3, 1.5 of 2 | 2.5 of 3, 1.5 of 2 |
| mixed-currency-aging | 1.5 of 3, 2.0 of 2 | 1.0 of 3, 2.0 of 2 |
| new-billing-rollout | 3.0 of 3, 1.5 of 2 | 3.0 of 3, 1.5 of 2 |
| payback-without-margin | 3.0 of 3, 2.0 of 2 | 2.0 of 3, 2.0 of 2 |
| quota-vs-ote | 1.5 of 3, 1.0 of 2 | 0.0 of 3, 0.5 of 2 |
| rep-hire | 3.0 of 3, 1.5 of 2 | 2.0 of 3, 1.5 of 2 |
| seasonal-capacity | 2.0 of 3, 1.0 of 2 | 2.0 of 3, 1.0 of 2 |
| which-accounts-this-week | 2.5 of 3, 1.0 of 2 | 1.0 of 3, 1.0 of 2 |
