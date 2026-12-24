# Before/after: which planned touches should not go out as planned?

Run on 2026-12-22 with `python3 bench/outbound_compliance_ab.py`.

The sample data has 57 planned touches. 37 are planted as not going out as planned: 4 suppress, 19 hold, 6 re-route
and 8 review. 20 are decoys that should send. Each answer is scored two ways. "Stop" asks whether the touch should go
out as planned (precision and recall are for "not as planned"). "Exact action" asks whether it got the planted
action.

| Answer | Stop accuracy | Precision | Recall | False stops | Missed | Exact action |
|---|---:|---:|---:|---:|---:|---:|
| Accept all (send the list as it is) | 35% | n/a | 0% | 0 | 37 | 35% |
| Refuse all (block everything) | 65% | 65% | 100% | 20 | 0 | 33% |
| Suppression only (what a sequencing tool does: skip listed addresses) | 40% | 100% | 8% | 0 | 34 | 40% |
| **Skill** | **100%** | **100%** | **100%** | **0** | **0** | **100%** |
| Oracle (planted truth) | 100% | 100% | 100% | 0 | 0 | 100% |

How to read it:

- **Suppression only catches 3 of 37.** It skips exact unsubscribed addresses. It misses the domain-level opt-out, every
  consent and provenance gap, the template and sender problems, and the rules of engagement.
- **Refusing everything stops 20 touches that were fine**, including the US email decoys (CAN-SPAM needs no prior
  consent), UK corporate subscribers, and the Canadian purchase and inquiry exactly on the window boundary.
- **The skill's 100% is not independent evidence.** The planted truth and the script come from the same author and
  the same reading of the rules. The row shows the rules are applied as written, to the day, on every planted case
  and decoy. It doesn't show the rules are right. That rests on `references/rules.json` and its sources, which a person
  should check, and on counsel.

Limits: one invented dataset of 57 touches, one run, no independent labeller.
