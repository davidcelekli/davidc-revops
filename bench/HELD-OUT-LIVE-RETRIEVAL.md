# Held-out RevOps live-retrieval evaluation

On December 15, 2026, we evaluated GPT-6.2 Sol at low reasoning effort on 50 new synthetic
business scenarios spanning the six revenue stages. The scenarios used new company contexts,
evidence, and decisions inspired by public case studies and anonymized operating patterns.
Each pair received the same inputs. Both conditions could use public web search. The live
condition could also read the RevOps skills and wiki at runtime. This run used the Markdown
snapshot with the ownership guidance introduced in this release, before the description edits.

[Gradia](https://www.gradiahq.com) verified readiness for all 100 reports. A separate blinded
GPT-6.2 Sol judge used six binary criteria and reviewer-only checks frozen before report
generation. It accepted equivalent role titles when they held the needed authority and
recorded one preference per pair. Practitioner ratings are pending. These are model-judged
results on synthetic cases. The blind reports, answer keys, and detailed verdicts are held
for practitioner review.

## Results

| Criterion | Live retrieval | Baseline |
|---|---:|---:|
| Diagnosis | 48/50 | 50/50 |
| Priority | 50/50 | 42/50 |
| Ownership | 46/50 | 13/50 |
| Verification | 47/50 | 31/50 |
| Uncertainty | 50/50 | 46/50 |
| Business fit | 50/50 | 47/50 |
| Total rubric passes | 291/300 | 229/300 |
| Reports passing all six criteria | 42/50 | 3/50 |
| Judge preference | 49/50 | 1/50 |
| Median report time | 35.6 seconds | 20.4 seconds |

| Revenue stage | Live retrieval | Baseline |
|---|---:|---:|
| Marketing and demand | 47/48 | 37/48 |
| Sales and deal execution | 43/48 | 38/48 |
| Contract to cash | 54/54 | 42/54 |
| Delivery and customer success | 53/54 | 38/54 |
| Renewal and expansion | 48/48 | 37/48 |
| RevOps operating system | 46/48 | 37/48 |

Both conditions searched all 15 scenarios flagged in advance for a coverage gap, current
information, or independent verification. The live condition also searched 5 of the remaining
35 scenarios, and the baseline searched 8. These counts measure search decisions.

Ownership failures still included blocking inputs or approvals left with a department or an
unspecified approver. Verification misses included approved terms reaching a downstream
system, actual site adoption following shipment, and repeat contacts after expanding a support
pilot. Diagnosis misses included an unchecked buyer-facing offer and a citation that did not
substantiate a current-information claim.
