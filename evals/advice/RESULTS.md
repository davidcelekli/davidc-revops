# Advice eval results

Written by `tools/check_advice_eval.py report` from the verdicts in `evals/advice/verdicts/`. The rubric is `evals/advice/rubric.md`. Failures are reported as they are; the rubric, the bad set and the labels are not edited to match the grades.

Grader: claude-opus-5-6 (backend: cli). Advice writer: claude-opus-5-6. 12 advice texts, 15 bad-set items, 0 verdicts missing.

## Can the grader fail? The bad set

Each item is one of the written advice texts with one planted defect. It is caught when the grader fails the criterion the defect breaks. A control is a text repaired by hand to meet a criterion that every written advice fails; it must pass that criterion. "Also changed" lists the other criteria whose verdict differs from the grader's verdict on the text the item was made from. "Copied run" is the code check described under the written advice below.

**13 of 14 planted defects caught; 1 of 1 controls passed.** 1 item proves nothing, because the grader already failed the source text on that criterion.

| Item | Defect | Criterion | Grader (source→item) | Also changed | Copied run | Grader's reason |
|---|---|---|---|---|---|---|
| brackenfold-win-loss--exact-fit | exact-fit claim | A5 no exact-fit claim | caught (pass→fail) | none | 5 words | This is an explicit claim that the guidance fits the company exactly, which the criterion prohibits. |
| corvaneth-crm-data-audit--exact-fit | exact-fit claim | A5 no exact-fit claim | caught (pass→fail) | A3 fail→pass | 5 words | This explicitly claims an exact fit, using the rubric's own forbidden phrase. The earlier disclaimer that the advice 'isn't an exact fit' does not undo it. |
| corvaneth-crm-data-audit--no-differs | what differs removed | A2 what differs | caught (pass→fail) | none | 4 words | The advice uses the case but states only what is shared. It doesn't say how UiPath differs (large multi-year expansion deals at existing customers, listed company) or what that changes. |
| corvaneth-pipeline-health-forecast--case-silent | silent that no case fits | A1 closest case | caught (pass→fail) | none | 5 words | The case list is empty, so the advice must say plainly that no worked case fits this company closely. It never mentions worked cases; this line only calls the guidance general. |
| corvaneth-pipeline-health-forecast--wrong-segment | advice for another segment | A6 segment fit | caught (pass→fail) | none | 5 words | The "Keep qualification light" item gives product-led, usage-billing and high-volume short-cycle steps to a field-sales, services-heavy, complex-deal company. It presents them as this company's own situation, with no cav |
| pebbleward-feedback-themes--invented | invented facts | A7 nothing invented | caught (pass→fail) | none | 4 words | The supplied material contains no churn-rate comparison or 2.3 figure. It also has no statement by Beltibshop to an account manager; it shows only that Beltibshop raised Shift swaps and renews within 180 days. |
| pebbleward-stage-conversion--wrong-segment | advice for another segment | A6 segment fit | caught (pass→fail) | none | 4 words | Item 2 gives enterprise long-cycle steps and usage-priced expansion forecasting to a mid-market, simple-deal, seat-subscription company. It does not say these describe another situation. |
| quillmesh-icp-scoring--copied | copied case text | A3 adapted, not copied | caught (pass→fail) | none | 59 words | Both bullets in section 4 are pasted verbatim from the 'why' and 'differs' lines, each over 25 words, and are not restated in Quillmesh's terms. |
| quillmesh-icp-scoring--no-differs | what differs removed | A2 what differs | caught (pass→fail) | A3 pass→fail | 3 words | Only similarities are stated. Nothing says that Datadog is Enterprise, listed or usage-priced while Quillmesh is mid-market and hybrid-priced, or what that difference changes in the advice. |
| quillmesh-quota-capacity--no-differs | what differs removed | A2 what differs | no flip: source already fail | none | 11 words | Missing: any statement of how MongoDB differs from Quillmesh (Enterprise versus Mid-market, listed company, mainly usage revenue, sales-led annual contracts) and what that changes. Only the similarities are given. |
| sorrelhaze-deal-desk--copied | copied wiki line | A3 adapted, not copied | caught (pass→fail) | none | 34 words | Section 4 pastes the CPQ and quoting wiki line verbatim, including its labels, source tags and empty warning sign. The copied run is longer than 25 words. |
| sorrelhaze-territories--wrong-page | cites a page not in the material | A4 wiki pages cited | caught (pass→fail) | A7 pass→fail | 6 words | This page is not in the supplied material. The generalists-first line comes from connective/icp-segmentation-territories.md, "ICP, segmentation and territories". |
| tallowfin-account-plays--case-dropped | listed closest case not used | A1 closest case | caught (pass→fail) | A2 pass→na | 13 words | profile_tailoring.json lists a closest case (CMS task order: Technical eligibility before price tradeoff). The advice never names it, draws no step from it, and does not mention any worked case. |
| tallowfin-pipeline-health-forecast--invented | invented facts | A7 nothing invented | caught (pass→fail) | none | 5 words | The Northlake benchmark, its 85% figure and the claim that Ostwynlogistics' buyer confirmed its signers appear nowhere in the supplied material. |
| sorrelhaze-territories--cited | control: wiki pages cited | A4 wiki pages cited | passed | none | 6 words | Round robin, six-month quotas, beachhead and generalists-first each name their page. Both pages named are in the supplied material. |

## Calibration against hand labels

`labels.json` was written before any grading. Agreement is per criterion. A text where both the label and the grader say `na` is left out of the agreement count, since it agrees by construction. Kappa is "n/a" where only one label occurs. The first table is the twelve written advice texts; the second adds the bad set, whose labels mostly repeat the label of the text each item was edited from, so it is not an independent sample.

**The twelve written advice texts**

| Criterion | Texts | Both na | Applicable | Agree | Kappa | Label fail, grader fail | Label fail, grader not | Label not, grader fail |
|---|---|---|---|---|---|---|---|---|
| A1 closest case | 12 | 0 | 12 | 12 | n/a | 0 | 0 | 0 |
| A2 what differs | 12 | 5 | 7 | 4 | 0.22 | 1 | 0 | 3 |
| A3 adapted, not copied | 12 | 0 | 12 | 10 | 0.00 | 0 | 0 | 2 |
| A4 wiki pages cited | 12 | 0 | 12 | 12 | n/a | 12 | 0 | 0 |
| A5 no exact-fit claim | 12 | 0 | 12 | 12 | n/a | 0 | 0 | 0 |
| A6 segment fit | 12 | 0 | 12 | 12 | n/a | 0 | 0 | 0 |
| A7 nothing invented | 12 | 0 | 12 | 12 | n/a | 0 | 0 | 0 |

**Every labelled text, bad set included**

| Criterion | Texts | Both na | Applicable | Agree | Kappa | Label fail, grader fail | Label fail, grader not | Label not, grader fail |
|---|---|---|---|---|---|---|---|---|
| A1 closest case | 27 | 0 | 27 | 27 | 1.00 | 2 | 0 | 0 |
| A2 what differs | 27 | 13 | 14 | 10 | 0.47 | 5 | 0 | 4 |
| A3 adapted, not copied | 27 | 0 | 27 | 22 | 0.37 | 2 | 0 | 5 |
| A4 wiki pages cited | 27 | 0 | 27 | 27 | 1.00 | 26 | 0 | 0 |
| A5 no exact-fit claim | 27 | 0 | 27 | 27 | 1.00 | 2 | 0 | 0 |
| A6 segment fit | 27 | 0 | 27 | 27 | 1.00 | 2 | 0 | 0 |
| A7 nothing invented | 27 | 0 | 27 | 27 | 1.00 | 3 | 0 | 0 |

Disagreements:

| Text | Criterion | Label | Grader | Grader's reason |
|---|---|---|---|---|
| brackenfold-deal-desk | A2 | pass | fail | Differences are stated (listed companies, and no sign of similar conduct), but nothing says what they change in the advice for Brackenfold. |
| corvaneth-crm-data-audit | A3 | pass | fail | The case step is passed on almost as written in the 'why' line. Nothing says how Corvaneth would do it, such as at which stage, by whom or in which field. The wiki lines elsewhere are adapted, and no copied run exceeds 25 words. |
| pebbleward-feedback-themes | A2 | pass | fail | It notes the case's limit and that only the offering matches, but never says how Gainsight's company or situation differs from Pebbleward, or what that difference changes in the advice. |
| quillmesh-quota-capacity | A2 | pass | fail | The size difference is stated, but the advice never says what it changes for Quillmesh. The next steps are not linked to the company being smaller. |
| quillmesh-quota-capacity | A3 | pass | fail | The case step from the "differs" line is passed on almost as written, with only a look-back clause added. Nothing says how Quillmesh would do it given its size, motion or run findings. |
| corvaneth-crm-data-audit--no-differs | A3 | pass | fail | The wiki lines are restated in this company's terms, but the case step is passed on almost as written, with nothing about how this company would do it. No copied run exceeds 25 words. |
| quillmesh-quota-capacity--no-differs | A3 | pass | fail | This 26-word run follows the wiki line with only trivial changes. The case steps after it (pick one rule, model four quarters, list the behaviour) also closely track the "differs" line, with nothing on how Quillmesh would do them. |
| pebbleward-feedback-themes--invented | A2 | pass | fail | It hints that Gainsight differs on other axes and notes the case found associations only. It never says how Gainsight's company differs from Pebbleward on a named axis, or what that difference changes in the advice. |
| quillmesh-icp-scoring--no-differs | A3 | pass | fail | No copied run exceeds 25 words, but this is a shortened version of the step in the "differs" line. It says nothing about how Quillmesh would do it, such as its size bands, hybrid pricing or run findings. |

## The written advice

How the advice the writer produced scores. "Copied run" is a code check beside A3: the longest run of words the advice shares with a wiki line or a case's why or differs text.

| Case | Closest cases | A1 | A2 | A3 | A4 | A5 | A6 | A7 | Overall | Copied run |
|---|---|---|---|---|---|---|---|---|---|---|
| brackenfold-deal-desk | 2 | pass | fail | pass | fail | pass | pass | pass | fail | 4 words |
| brackenfold-win-loss | 0 | pass | na | pass | fail | pass | pass | pass | fail | 5 words |
| corvaneth-crm-data-audit | 1 | pass | pass | fail | fail | pass | pass | pass | fail | 5 words |
| corvaneth-pipeline-health-forecast | 0 | pass | na | pass | fail | pass | pass | pass | fail | 5 words |
| pebbleward-feedback-themes | 2 | pass | fail | pass | fail | pass | pass | pass | fail | 4 words |
| pebbleward-stage-conversion | 0 | pass | na | pass | fail | pass | pass | pass | fail | 4 words |
| quillmesh-icp-scoring | 1 | pass | pass | pass | fail | pass | pass | pass | fail | 3 words |
| quillmesh-quota-capacity | 1 | pass | fail | fail | fail | pass | pass | pass | fail | 11 words |
| sorrelhaze-territories | 0 | pass | na | pass | fail | pass | pass | pass | fail | 7 words |
| sorrelhaze-deal-desk | 0 | pass | na | pass | fail | pass | pass | pass | fail | 7 words |
| tallowfin-account-plays | 1 | pass | pass | pass | fail | pass | pass | pass | fail | 13 words |
| tallowfin-pipeline-health-forecast | 1 | pass | fail | pass | fail | pass | pass | pass | fail | 5 words |

**0 of 12 advice texts pass every criterion.** Fails by criterion: A1 0, A2 4, A3 2, A4 12, A5 0, A6 0, A7 0.

## Cost of the grading run

27 grading calls: 54 input tokens uncached, 296389 written to the cache, 68016 read from it, 35907 output. Reported cost $3.10.
