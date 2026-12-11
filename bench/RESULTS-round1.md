# Round 1: test, eval and benchmark results (26 companies, 10 December 2026)

> Kept as published. Round 2 (all 50 companies) is in [RESULTS.md](RESULTS.md).

Results for all twelve revops skills as of 10 December 2026. There are three layers:

1. **Unit tests.** Each skill ships its own tests. They cover rules, parsing, edge cases and regressions found earlier.
2. **Benchmark evals.** Every skill runs on 26 simulated companies. Each output is graded against answer keys computed from the simulation, never from a skill's output.
3. **Data checks.** The synthetic data is audited, coverage is checked, a negative control is run and a clean copy is rebuilt, so the benchmark itself can be trusted.

> **Held-out cohort:** 24 tech companies were added and run as a held-out set: 6,433 of 6,433 checks pass after two fixes found on the first pass. See [HELDOUT.md](HELDOUT.md).

## Summary

| Measure | Result |
|---|---|
| Skill unit tests | **1,981 / 1,981 pass** across 12 skills |
| Bench unit tests (generator, keys, grading, gate) | **258 / 258 pass** |
| Benchmark checks | **6,909**, every one passing |
| Recall on planted findings | **100.0%** (2,988 / 2,988) |
| False positives on look-alike decoys | **0.0%** (0 / 1,170) |
| Messy-input, numeric and robustness checks | 100.0% each |
| Crashes | 0 |
| Gate against the frozen baseline | pass: 0 regressed, 0 improved |
| Data audit | pass: 0 hard failures across 26 companies |
| Coverage matrix | pass: 0 short cells of 1,276 |
| Clean-copy rebuild | byte-identical data, keys and fingerprints |

## Unit tests by skill

| Skill | Runner | Tests | Result |
|---|---|---|---|
| revops-call-notes-to-crm (with email intake) | unittest | 192 | pass |
| revops-board-deck-check (with QBR and board pack) | unittest | 116 | pass |
| revops-cpq | node --test | 161 | pass |
| revops-dashboards | unittest | 304 | pass |
| revops-crm-data-audit | unittest | 201 | pass |
| revops-deal-desk | unittest | 168 | pass |
| revops-stage-conversion | unittest | 92 | pass |
| revops-contract-extract | node --test | 271 | pass |
| revops-icp-scoring | unittest | 88 | pass |
| revops-pipeline-health-forecast | unittest | 150 | pass |
| revops-renewals | unittest | 118 | pass |
| revops-territories | unittest | 120 | pass |
| **Total** | | **1,981** | **pass** |

## Benchmark results by skill (run `final1`)

A check is one graded question about one company's output. The columns are:
- **Recall:** the share of planted findings the skill reported.
- **Decoy FP:** the share of look-alikes it wrongly flagged.
- **Messy:** the share of findings still found when the export is malformed.
- **Numeric:** the share of computed figures within tolerance of the key.
- **Robust:** outputs stay valid and stable on hard or empty inputs.

| Skill | Checks | Recall | Decoy FP | Messy | Numeric | Robust | Crashes | p50 s |
|---|---|---|---|---|---|---|---|---|
| call-notes | 454 | 100% (208/208) | 0% (0/130) | 100% | n/a | n/a | 0 | 0.47 |
| claim-check | 1,005 | 100% (354/354) | 0% (0/249) | 100% | 100% | 100% | 0 | 0.40 |
| cpq | 312 | 100% (182/182) | 0% (0/104) | n/a | 100% | n/a | 0 | 2.06 |
| dashboards | 231 | 100% (75/75) | n/a | n/a | n/a | 100% | 0 | 0.39 |
| data-audit | 275 | 100% (125/125) | 0% (0/77) | 100% | n/a | n/a | 0 | 1.05 |
| deal-desk | 336 | 100% (154/154) | 0% (0/102) | 100% | n/a | n/a | 0 | 0.79 |
| deal-journeys | 1,802 | 100% (287/287) | 0% (0/105) | 100% | 100% | n/a | 0 | 0.67 |
| doc-extract | 1,310 | 100% (1,022/1,022) | 0% (0/104) | 100% | 100% | 100% | 0 | 0.89 |
| icp-scoring | 153 | 100% (77/77) | 0% (0/52) | 100% | n/a | n/a | 0 | 1.00 |
| pipeline-forecast | 526 | 100% (285/285) | 0% (0/100) | 100% | 100% | n/a | 0 | 1.06 |
| renewals | 273 | 100% (125/125) | 0% (0/76) | 100% | n/a | n/a | 0 | 0.97 |
| territories | 232 | 100% (94/94) | 0% (0/71) | 100% | n/a | n/a | 0 | 3.12 |
| **Overall** | **6,909** | **100% (2,988/2,988)** | **0% (0/1,170)** | 100% | 100% | 100% | 0 | 0.82 |

The full run took 469 s: 181 s running skills and 288 s grading with [Gradia](https://www.gradiahq.com) (see [CREDITS.md](../CREDITS.md)).

### By company type

Every slice scores 100% on pass rate and recall, with 0% decoy false positives. Each slice has its own check count.

| Slice | Values (checks) |
|---|---|
| Motion | sales-led (3,721), product-led (1,590), hybrid (1,598) |
| Revenue model | subscription (3,216), usage (1,369), services (773), hybrid (536), hardware and service (524), transactional (491) |
| Era | scale-up (3,447), legacy (2,382), AI-native (1,080) |
| Size | micro (784), small (1,852), mid (2,685), large (1,043), mega (545) |
| CRM style | Salesforce-like (2,725), HubSpot-like (2,623), other (1,561) |
| Currency | single (3,935), multi (2,974) |

## First run compared with the final run

| | First full run | Final run |
|---|---|---|
| Checks | 4,629 | 6,909 |
| Recall | 95.8% (2,246 / 2,344) | 100% (2,988 / 2,988) |
| Decoy false positives | 0.1% (1 / 1,115) | 0% (0 / 1,170) |
| Messy-input findings | 99.8% | 100% |
| Slowest single run | 86.3 s | 24.3 s |

Most of the 98 first-run misses were real skill bugs. Each was fixed with a unit test:

- **doc-extract:**
  - "annual upfront" payment terms weren't read;
  - two-column PDF layouts were mis-read;
  - PLN amounts weren't recognised;
  - CA$ was read as Australian dollars and MX$ as US dollars.
- **Prefixed dollar amounts** (A$, CA$, MX$, S$, R$) weren't parsed by renewals and other skills.
- **icp-scoring** could not score project and services companies without ARR. It now falls back to lifetime revenue.
- **deal-desk:**
  - missed uplifts on amended contracts, mid-year billing gaps and amendment top-ups invoiced twice;
  - stopped reporting about 1,400 false "no invoice" exceptions. It now reports 12 exception rows on deals with no planted finding.
- **call-notes:** "they quoted us" was missed when a € or A$ sign came before the amount, so a competitor's price was read as our deal amount.

The remaining misses were the benchmark's fault: planted findings that were ambiguous under a skill's own documented method. Those were fixed in the generator, and one planted finding the data couldn't support was removed.

A review of the first benchmark found the checks too shallow. Deal-journeys' stage conversion by deal type and its engagement measures weren't graded at all. The engagement measures are contacts engaged, touchpoints, communications, and days between communications and stage changes. Dashboard figures and the contents of the claim-check pack weren't graded either. Adding all of these took the suite from 4,917 to 6,909 checks.

## The synthetic data

Each of the 26 fictional companies has:
- a backstory, departments and an org chart;
- reps who are hired, ramp up and leave;
- a customer profile;
- a simulated history from 2022 to 30 November 2026.

That history covers accounts, contacts, opportunities with stage history, quotes, contracts and amendments, invoices, ARR, call notes, email threads, contract documents and a QBR draft.

| Company | Industry | Motion | Model | Era | Size | Currencies |
|---|---|---|---|---|---|---|
| Lumenquay | AI-native agent platform | product-led | usage | AI-native | small | USD, GBP, EUR |
| Vexarbor | AI-native legal copilot | hybrid | hybrid | AI-native | small | USD, GBP |
| Oddfathom | Developer tools | product-led | subscription | AI-native | micro | USD, EUR |
| Ashgrove Robotics | Robotics-as-a-service | sales-led | hybrid | AI-native | small | USD |
| Thistlegrid | Cybersecurity | sales-led | subscription | scale-up | mid | USD, EUR, GBP |
| Stroudline Dental | Vertical SaaS (dental) | hybrid | subscription | scale-up | mid | USD |
| Tavishmere Pay | Fintech payments API | hybrid | usage | scale-up | mid | USD, EUR |
| Kestrelane Health | Healthtech EHR integration | sales-led | subscription | scale-up | mid | USD |
| Glasswen Energy Analytics | Climate and energy analytics | sales-led | subscription | scale-up | small | EUR |
| Ivorypike Learning | Edtech | hybrid | subscription | scale-up | small | USD |
| Sablecourt Payroll | HR and payroll | sales-led | subscription | scale-up | mid | USD, MXN |
| Wrenhalt Freight | Logistics marketplace | product-led | transactional | scale-up | mid | EUR, PLN |
| Nettlebank Data | Data infrastructure (open core) | product-led | usage | scale-up | mid | USD |
| Plumeroot Bio | Biotech lab software | sales-led | subscription | scale-up | micro | CHF |
| Brushkettle | Prosumer design and whiteboard tool | product-led | subscription | scale-up | small | EUR |
| Slotmeadow | Scheduling and collaboration app | product-led | subscription | scale-up | mid | USD |
| Fernhollow Studio | Marketing agency | sales-led | services | scale-up | micro | USD |
| Marrowstack Cloud | Mega-tech cloud division | hybrid | usage | legacy | mega | USD, EUR, JPY, GBP |
| Ombrefield Suite | Mega-tech productivity suite | hybrid | subscription | legacy | mega | USD, JPY |
| Harrowgate Maschinen | Industrial machinery | sales-led | hardware and service | legacy | large | EUR |
| Caskwell Provisions | Food distribution | sales-led | transactional | legacy | large | USD |
| Brindlemoor Mutual | Commercial insurance carrier | sales-led | subscription | legacy | large | GBP |
| Dunmarrow Wholesale | Telecom wholesale | sales-led | usage | legacy | large | GBP, EUR |
| Pallisade Build | Commercial construction services | sales-led | services | legacy | mid | AUD |
| Quenby Managed IT | Managed IT services | sales-led | services | legacy | small | CAD |
| Corbelite Systems | Semiconductor equipment | sales-led | hardware and service | legacy | mid | USD, JPY, KRW |

The founding years run from 1949 to 2023, and the companies sell in ten currencies.

Each company carries three kinds of planted test material:
- **Findings:** for example stalled deals, billing gaps, renewal risks and false claims in a board pack.
- **Decoys:** look-alikes that must not be flagged.
- **Messy exports:** between 4 and 12 kinds per company, such as month-first dates, thousands separators, Windows-1252 encoding, byte-order marks, renamed CRM headers and stage names, and currency symbols.

Each expected answer is computed from the simulation when the finding is planted.

## Can the benchmark be trusted?

- **Data audit:** 0 hard failures across 26 companies.
  - It checks schemas, references, date order, snapshots, billing, ARR, pricing, documents, events, privacy, exports and keys.
  - Realism bands for win rate, sales cycle and Q4 bookings share fail only when the whole 80% sampling interval falls outside the band.
  - The 100 warnings are benign: near-edge realism figures and file-name notes.
- **Coverage:** every skill's finding types appear at least 8 times, across at least 6 companies and at least 3 companies for each motion and era. 0 short cells of 1,276. Four cells are exempt for the AI-native era, which has only four companies.
- **Negative control:** with one skill fix reverted (MX$ read as US dollars), the gate fails. It flags the 4 checks that depend on that fix, so a 100% score is not automatic.
- **Reproducibility:** a clean copy of the repo regenerated byte-identical worlds, exports and answer keys. It also passed the audit with its determinism check, and passed the gate.
- **Regression gate after later changes:** two runs passed against the frozen baseline with 0 regressions on all 6,909 checks. Run `cur2` followed the pipeline currency fix, which tightened the dashboard checks to require the run's own currency sign and refroze the baseline. Run `tl1` followed the deal-journeys account timelines and the dashboards journey chart.
- **Frozen baseline:** the gate refuses to compare runs when the data or key fingerprints change, so a score can't move because the test moved.

## Known limits

- Every known gap is fixed, so the benchmark has no headroom left. It works as a regression guard, not as a score that can still rise. New planted findings are the way to add difficulty.
- Judgment-heavy outputs are graded only through their planted findings, not value by value. These are ICP tiers beyond the planted cases, territory moves and forecast methods.
- Rows in the claim-check pack whose figure contains a comma get no verdict check.

## Reproduce

```bash
python3 bench/gen/world.py --all       # generate the 26 worlds (deterministic)
python3 bench/gen/export_all.py        # each skill's inputs and the answer keys
python3 bench/audit_world.py           # check the data before any skill runs
python3 bench/coverage.py              # every finding type across every slice
sh bench/gate.sh <run_id>              # run, grade with gradia, compare with the frozen baseline
```

To run every skill's unit tests:

```bash
for d in skills/*/; do
  if [ -f "$d/package.json" ]; then (cd "$d" && node --test "scripts/**/*.test.ts")
  else (cd "$d/scripts" && python3 -m unittest -q); fi
done
python3 -m unittest discover -s bench/tests -q
```

Grading calls gradia by path. Set `GRADIA_HOME` to its folder; by default the bench looks for a `gradia-main` folder next to this repo.
