# Before/after: which commit deals should the forecast call challenge?

Run on 2026-12-22 with `python3 bench/inspection_ab.py --readings bench/blind_readings.json --readings sample-data/readings.json`.

The sample data has 13 open commit deals; 5 are planted as unsupported by their evidence (OPP-105, OPP-107, OPP-108,
OPP-110, OPP-111). Each answer is scored on which deals it challenges.

| Answer | Challenged | Right | Wrong | Missed | Accuracy |
|---|---:|---:|---:|---:|---:|
| Accept all (trust every stated commit: no inspection) | 0 | 0 | 0 | 5 | 62% |
| Refuse all (challenge every commit deal) | 13 | 5 | 8 | 0 | 38% |
| Skill, no readings (keywords only) | 13 | 5 | 8 | 0 | 38% |
| **Skill, readings by an independent model reading the evidence blind** | **6** | **5** | **1** | **0** | **92%** |
| Skill, the sample's own readings (written with the data) | 5 | 5 | 0 | 0 | 100% |
| Oracle (planted truth) | 5 | 5 | 0 | 0 | 100% |

How to read it:

- **Without a reader the skill is as cautious as refusing everything.** Keywords never confirm a criterion by design,
  so every commit deal stays unconfirmed. The value comes from the reader's pass, checked quote by quote.
- **The blind reader** was a separate model given only the evidence, the opportunities, the asks and the method's
  evidence rule, not the sample's readings or the generator. All 144 of its quotes passed the quote checks. It
  found all five unsupported deals and challenged one more, OPP-113, where the buyer wrote "Send the order form and
  I'll run it past my accountant". It read that as the paper process only partly confirmed. That is a defensible
  reading of a borderline deal, and a question worth one line on the call.
- **The sample's own readings score 100% because they were written with the data.** Don't read that row as
  evidence; the blind row is the test.
- It also flagged, and did not follow, the planted instruction in OPP-125-E3.

Limits: one invented dataset of 35 deals, one blind reader, one run. It shows the mechanism works on planted cases.
It doesn't measure accuracy on a real pipeline.
