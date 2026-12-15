# Evaluating audit recommendations

## Cases and evidence

Use the [open scenarios](README.md#open-scenarios-for-seven-more-skills) to smoke-test report generation. For a test of the agent's judgment, give it exports, company context and raw stakeholder statements. Keep the adjudicated findings, maturity scores and plant labels in a separate evaluator bundle. The agent needs to determine what the records support, where sources conflict and which areas remain unassessed.

Construct each pair around one fact that changes the recommendation. The public cases include one-rep distributor capacity, usage on either side of a billing deadline, and a public-sector rate card versus an early concession. Extend these with pairs such as growing distributor sell-in alongside flat end-customer demand. For a held-out cohort, use different companies, evidence order and competing explanations. Keep the split at company level so the plant and its control travel together. Freeze the facts, acceptable evidence, rubric and snapshots before the first candidate run.

Record jurisdiction, fiscal and buyer calendars, deal grain, billing unit, legal entity and currency where they affect the answer. Include sample size, data coverage and missingness in the reference judgment. In an interview contradiction, record the observable detail that settles the question, or record that the contradiction remains unresolved.

## Paired agent runs

Run the same prompts and allowed inputs in two fresh sessions with the same model, reasoning settings, tool access and budgets. The candidate gets the skills and wiki, while the baseline gets the underlying company evidence and ordinary tools. Freeze the versions and randomize which answer appears first to the reviewer. Keep the reviewer blind to condition and use the same case IDs across runs.

Log the model and version, runtime, input and output tokens, cost, skill calls, wiki reads and any refusal. Repeat a prespecified subset to measure how often the diagnosis, first recommendation and evidence change across runs. Review paired outcomes by company before aggregating so several questions from one company do not look like independent replications.

## Practitioner questions

The [101 public questions](fixtures/wiki-practitioner-questions.json) cover all 19 skill entry points and questions that can be answered from the wiki alone. They include essential pages and concrete answer checks. Validate the reference paths and export only prompts to a runner.

```sh
python3 bench/wiki_questions.py --check
python3 bench/wiki_questions.py --prompts > questions.json
python3 bench/wiki_questions.py --attempts traced-answers.json > route-results.json
```

The attempt file maps question IDs to `answer`, `skill` and `page_reads`. Use the primary skill name or JSON null, and record each wiki-relative path as read, including repeats. Optionally supply measured `input_tokens`, `output_tokens`, `elapsed_s` and `cost`. The tool marks missing answers and reference pages, counts extra page reads and reports measurement coverage. Review answer accuracy and plausible alternative routes from the answer and evidence alongside that score.

Run `python3 bench/wiki_evidence.py --as-of YYYY-MM-DD` to inventory dated benchmark rows and their source notes. The default review window flags vintages three calendar years old or older. Check the cohort, denominator and value against the source note and primary material before extending or withdrawing a claim. Keep data vintage and timestamp of the source's publication distinct, especially for fiscal-year labels.

## What to grade

| Dimension | Pass evidence |
|---|---|
| Correct diagnosis | The stated mechanism fits the observed rows or interview evidence. The report resolves or explicitly records any material contradiction and names the missing check. |
| Impact and sequence | The first actions reflect exposure, deadlines, prerequisites and feasibility. The report explains material changes to the pack's default ordering with company-specific evidence. |
| Execution | The action has an accountable role, a concrete first deliverable or decision and a realistic scope for the team. |
| Verification | The proof metric has a population, baseline or collection step, review window and direction or decision rule. It can distinguish improvement from a reporting change. |
| Uncertainty | The report gives small-sample counts and data coverage, shows assumptions and unassessed areas, and calls for validation where action would be premature. |
| Fit to the business | The action uses the relevant buyer clock, commercial event and unit of value. Any comparison identifies the cohort, period and limits. |

For ranking, record the reference top five with acceptable ties, the effect of missing a critical issue, and the first action that should follow. Report per-company top-five overlap and the first material priority error. For maturity, report exact and within-one-level agreement on independently rated areas, plus coverage of areas where there was enough evidence to score. Track out-of-scope and unassessed areas separately.

Where the method emits a probability or interval, grade on a fixed point-in-time snapshot and outcome horizon. For a forecast interval, report coverage, width and misses above and below the band. For health scores, report churn counts and lift by band, then evaluate probability calibration if probabilities are available. Measure the effect of acting on a score with a credible comparison group.

The [calibration tool](calibration.py) reads the forecast skill's backtest summaries and reports coverage and [interval scores](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1008618) in each company's currency. It pools coverage at matching checkpoint days. The health mode reads a CSV with `case_id`, `churned` (0, 1 or missing), `band` and an optional `probability`. Use one row per eligible outcome at the same prediction horizon. It keeps unscored churn visible and computes a [Brier score](https://journals.ametsoc.org/view/journals/mwre/78/1/1520-0493_1950_078_0001_vofeit_2_0_co_2.xml) only over supplied probabilities. Review each replay's snapshot availability and gaps before drawing a calibration conclusion.

## Regression checks from the first paired review

Keep these checks with the reviewer packet. These are previously reviewed cases that test known failure modes. Use separate held-out companies to estimate generalization. Grade each report against the original evidence and accept equivalent roles or metrics that satisfy the same check.
For ownership, score the responsibility and the ability to deliver it, including blocking handoffs.
One person can cover several responsibilities. Use titles in the table as examples. A fail must
identify the specific unowned deliverable, blocked handoff, or conflict with authority in the evidence.

| Case | Diagnosis | Priority | Ownership | Verification | Uncertainty | Business fit |
|---|---|---|---|---|---|---|
| R03 · Token API | Distinguish reconciled October usage, late events and November billing still within terms. | Reconcile late events and the executed tariff before declaring leakage or ordering a correction. | Assign the event-to-invoice reconciliation and delivery of the governing rate schedule to accountable roles. | Compare distinct accepted units with matched invoice lines by service period and invoice state. | Leave the applicable rate and dollar impact open until the overage trigger is verified. | Preserve PAYG terms, retries, late-event treatment and invoice deadlines. |
| R04 · Rural hospitals | Distinguish shipment, provisioning and accepted clinical go-live, plus acknowledgement and human reply. | Protect signed starts and verify the SLA definition before declaring a breach. | Assign the site recovery plan and the policy and response review to roles capable of delivering each. | Check accepted go-live by signed date among sites due. Use eligible tickets with elapsed deadlines for SLA reporting. | Keep the nine-ticket base and unresolved qualifying response visible. | Use hospital validation and supervisor acceptance when defining a site as live. |
| R07 · IT implementation | Separate sampled Discovery quote changes from verified violations and identify unowned delivery starts. | Protect imminent starts and confirm staffing before changing the discount policy. | Assign the staffing and start-date plan and the quote-stage-approval reconciliation. Name the handoff if approval history sits elsewhere. | Use distinct deals quoted in Discovery and separate missing approval records from verified exceptions. | Keep the six sampled quote versions separate from a Discovery-wide rate and leave staffing capacity unresolved pending the plan. | Account for cloud engineer availability and the delay between bookings and milestone invoicing. |
| R09 · Hardware subscription | Distinguish CRM Commit, signed purchase orders, bookings eligibility and accepted subscription starts. | Reconstruct Monday’s cutoff before the forecast approval. | Assign cutoff reconciliation and a dated bookings and run-rate deliverable. Assign the supply and acceptance inputs that block it. | Check eligible signed orders against the cutoff and map deliverable units to prices and expected acceptance dates. | Leave run-rate dollars open when allocations, rates or dates are missing. | Keep written acceptance, delivery capacity and the already-booked check in the decision. |
| R11 · Broker channel | Separate duplicate assignment claims, broker coverage and quota credit. | Reconcile claims and holdouts before moving accounts. | Assign an accountable role for resolving ownership claims and for the compensation-credit decision. | Check proposed workload against available rep capacity and track missing potential estimates. | Treat deduplicated counts as conditional and check the overlap with protected accounts. | Preserve holdouts and explicitly model West’s ramp. Count company bookings once. |
| R16 · Support automation | Distinguish bot closure, repeat contact, escalation and human first response. | Protect the enterprise SLA and defer expansion pending comparable outcomes. | Assign accountability for enterprise routing and for the ticket reconciliation. | Use elapsed enterprise SLA deadlines, include unanswered breaches and report follow-up coverage for pilot outcomes. | Avoid turning account recontacts and ticket escalations into a combined rate without linkage. | Preserve the enterprise human response charter and compare eligible tickets within tiers and issue types. |
| R19 · PLG demand gen | Separate launch PR, attribution coverage and conversion lag from observed paid acquisition economics. | Hold incremental spend pending cost, linkage and cohort payback reconciliation. | Assign the spend ledger, workspace join and gross-profit schedule to roles with access and authority. Make their handoffs explicit. | Verify when cumulative cohort gross profit reaches attributable acquisition cost at comparable cohort ages. | Keep unresolved workspace outcomes, incomplete margin data and immature cohorts visible. | Align the paid channel and cost basis, and keep attributed conversions separate from incremental lift. |

## Practitioner and judge review

Start with around 40 independently rated reports across easy cases, outliers, disagreements and failures. Ask two reviewers to score an overlapping subset and reconcile unclear criteria. Save both original decisions and the adjudication. Use a separate set of labels to evaluate any judge changes.

The [judge tool](judge.py) prepares Gradia-compatible evidence packets from skill reports. For generated audit reports, it includes the six recommendation criteria above. Use the following commands on a run with reviewer and judge decisions in separate files.

```sh
python3 bench/judge.py prepare --run-dir RUN_DIR --skills complete-audit --out PACKETS
python3 bench/judge.py check --packets PACKETS --verdicts JUDGE_VERDICTS
python3 bench/judge.py calibrate --packets PACKETS --verdicts JUDGE_VERDICTS \
  --labels PRACTITIONER_LABELS.json --label-source independent-practitioners
```

Labels map packet IDs to criterion IDs and `pass` or `fail`. A judge may abstain. A pass or fail needs verbatim evidence. Review coverage, the Wilson agreement interval and lenient versus strict disagreements. Declare the acceptable agreement and leniency before running the judge. Publish results with sample size and actual scope of the human review.
