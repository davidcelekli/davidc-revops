# Lead and account routing spec (draft)

Drafted by the lead lifecycle review from your files, in the shape of the wiki's routing spec template. Blanks (___) are decisions for your team; nothing here was agreed by anyone yet.

## 1. Scope and owner

- Objects routed: leads
- Routing tool and where the rules live: ___
- Spec owner, and who approves changes: ___
- Effective date and version: ___

## 2. Inputs the rules read

| Input | Column in your leads file | Filled on |
|---|---|---|
| Company domain | domain | 298 of 299 leads |
| Email | email | 299 of 299 leads |
| Matched account | ___ (not in the file) | 0 of 299 leads |
| Hand-raise flag | hand_raise | 299 of 299 leads |
| Intent | intent | 4 of 299 leads |
| Tier | ___ (not in the file) | 0 of 299 leads |
| Source | source | 299 of 299 leads |

## 3. Matching

- Personal email domains (4 configured) go to the review queue, not matched by name.
- Leads not matched to an account in this run: 178 (no account with this domain: 177; personal email domain: send to review, not matched by name: 1).
- Duplicates: merge on email; keep the oldest owner unless inactive.

## 4. Ordered rules (first match wins)

| Order | Rule ID | Condition | Assign to |
|---|---|---|---|
| 1 | R01 | open_opportunity = True | opportunity_owner |
| 2 | R02 | customer = True and intent = Expansion | csm |
| 3 | R03 | owned_account = True | account_owner |
| 4 | R04 | region = East | team:SDR East |
| 5 | R05 | region = West | team:SDR West |
| 6 | R06 | region = West and hand_raiser = True | owner:Devon Price |
| 7 | fallback | nothing matched | queue:Lead review queue |

Rules that can never fire, from your spec: R06 (under R05)

## 5. Team, territory and person

| Team | Reps | Person selection | Capacity cap | Skip when |
|---|---|---|---|---|
| SDR East | Avery Lane, Blake Moreno, Casey Ortiz, Jordan Pike | round robin weighted by capacity | ___ | on leave, over cap, ramping (3 months) |
| SDR West | Devon Price, Emery Shah, Finley Ruiz | round robin weighted by capacity | ___ | on leave, over cap, ramping (3 months) |

## 6. Service levels (copied from this run's settings)

| Lead tier | Routed within | First touch within | Accept or reject within | Outcome within |
|---|---|---|---|---|
| Hand-raiser | 5 minutes | 60 business minutes | 24 hours, with a reason | 10 days |
| MQL | ___ minutes | 120 business minutes | 24 hours, with a reason | 10 days |
| Fallback queue | ___ | ___ | ___ | ___ |

Business hours: 09:00-17:00 (America/New_York), days [0, 1, 2, 3, 4]; out-of-hours cover: ___

## 7. Reclaim and reassignment

- Owner deactivated: scheduled job moves records to an active rep. This run found 1 routable lead(s) with an inactive owner.
- No follow-up and no open opportunity for ___ days: account returns to the pool.
- Owner misses the SLA: reassign once, log the reason.

## 8. Logging and testing

- Every routed record stores the rule ID that fired: 100% (285/286).
- Before release, replay the last ___ weeks of leads through the new rules and compare owners (this check does that when it gets the rules).
- Changes go through change control.
