# Pipeline and forecast report

Data as of 2026-11-30. Fiscal year starts in month 1. Current quarter 2026-Q4 (2026-10-01 to 2026-12-31); next quarter 2027-Q1. A fiscal year is named for the calendar year in which it ends, so with a start month of 1 the quarter starting 2026-10-01 is 2026-Q4.

## Data readiness

- Opportunities: 1629 rows, 1629 unique IDs (137 open, 304 won, 1188 lost).
- Optional files: stage history 6557 rows, snapshots 6892 rows, close-date history 1168 rows, forecast calls 104 rows; targets 25 rows.
- Optional columns missing: contact_role, next_meeting.
- No currency stated (no currency column, no sign on the amounts, and none given): amounts are shown with $.
- Dates run from 2024-10-01 to 2027-08-28.
- Closed history: 8 quarter(s) with closed deals before 2026-Q4; 736 deals closed in the 4-quarter window (2025-Q4 to 2026-Q3).
- Deal type: not assessed (no deal type column). Win rate, coverage and the forecast blend new business, expansion and renewal, which close at very different rates; add a type column to split them.
- Stage values read as open: Contract sent (33), Demo scheduled (22), Discovery (18), Negotiation (25), Proposal sent (22), Qualified (17). If any of these is really closed, say whether it means lost or not a real deal.
- 97 same-day stage changes were put in funnel order (the file can't say which came first).
- CRM probability column read as percentages.
- Stage order: Discovery, Qualified, Demo scheduled, Proposal sent, Security review, Negotiation, Contract sent (inferred from stage history).

Not assessed (input missing):

- No decision-maker contact: no contact role or title column, and no decision-maker column.
- Commit with no next meeting: no next meeting date column.

## Hygiene

- Duplicate IDs: 0 (first row kept). Rows with no ID: 0 (left out).
- Open deals with a close date in the past: 5.
- Deals with zero or missing amount: 0.
- Deals with no close date: 0.
- Deals with no owner: 0.
- Moves back to an earlier stage: 0.

## Win rate

- Narrow (won / won + lost): **26%** by count (95% CI 23%-30%, n=568), 23% by value (150 won, 418 lost).
- Broad (counting 168 no-decisions): **20%** by count (95% CI 18%-23%, n=736), 19% by value.
- Intervals are 95% Wilson intervals on the count; under 30 deals a rate is marked small sample.
- Used below: the **broad** rate. No-decisions use up pipeline, so leaving them out flatters coverage.
- Median won cycle: 57 days from created date to close (n=150); lost deals 25 (n=586).

## Losses by reason

Every deal closed lost from 2024-10-18 to 2026-11-14 (1188 deals, $67,962,500). Full table, with each reason's share by segment, source and owner against the rest: `losses_by_reason.csv`.

| Reason | Lost | Amount | Share |
|---|---|---|---|
| No decision | 353 | $18,553,600 | 353 of 1188 (30%) |
| Lost to competitor | 343 | $19,926,000 | 343 of 1188 (29%) |
| Timing | 180 | $10,668,500 | 180 of 1188 (15%) |
| Price | 159 | $9,627,400 | 159 of 1188 (13%) |
| Missing feature | 153 | $9,187,000 | 153 of 1188 (13%) |

No reason stands out in one segment, source or owner (two-proportion test against everywhere else, tested only where the group and the rest each have 30+ losses and the group has 5+ deals with that reason; Bonferroni correction over the 75 tests run, so a difference counts at p<0.05/75 = 0.00067).

## Stage conversion

From 736 deals closed in the window that have stage history. 'Reached' counts deals that entered the stage or any later one, so a skipped stage doesn't break the funnel. Stages with under 30 closed deals are indicative only. Rates show their 95% Wilson interval; n is the Reached column. Median days uses completed visits of closed deals (the aging cutoffs use it); 'incl. open' is a Kaplan-Meier estimate that also counts deals still in the stage today, so it is longer when deals sit.

| Stage | Reached | Entered | Skipped | To next | Win probability | Median days | Median incl. open | P75 incl. open | Trusted |
|---|---|---|---|---|---|---|---|---|---|
| Discovery | 736 | 736 | 0% | 64% (61%-68%) | 20% (18%-23%) | 14 | 14 | 22 | yes |
| Qualified | 475 | 475 | 0% | 78% (74%-81%) | 32% (28%-36%) | 7 | 8 | 14 | yes |
| Demo scheduled | 369 | 369 | 0% | 73% (68%-77%) | 41% (36%-46%) | 7 | 9 | 16 | yes |
| Proposal sent | 270 | 270 | 0% | 73% (67%-78%) | 56% (50%-61%) | 8 | 9 | 18 | yes |
| Security review | 196 | 27 | 88% | 98% (95%-99%) | 76% (70%-82%) | 10 | 11 | 16 | yes |
| Negotiation | 192 | 192 | 0% | 86% (80%-90%) | 78% (72%-83%) | 7 | 10 | 19 | yes |
| Contract sent | 165 | 165 | - | - | 91% (86%-94%) | 10 | 11 | 19 | yes |

The table above follows deals by when they closed, which leaves out deals still open and favours fast closers; its win probability weights the stage forecast.

**Conversion by entry cohort** (the preferred view): deals that entered each stage (or a later one) from 2025-10-01 to 2026-09-30, followed to today whatever their close date. To next = advanced / entered, by count (95% interval) and by value (amount advanced / amount entered, at today's amounts). A stage where over 20% of the cohort is still open there hasn't run a full cycle yet: read its rate as a floor.

| Stage | Entered | Advanced | Still open there | To next (count) | To next (value) | Full cycle run |
|---|---|---|---|---|---|---|
| Discovery | 780 | 524 | 0 | 67% (64%-70%) | 64% | yes |
| Qualified | 522 | 416 | 5 | 80% (76%-83%) | 79% | yes |
| Demo scheduled | 399 | 298 | 4 | 75% (70%-79%) | 73% | yes |
| Proposal sent | 280 | 205 | 1 | 73% (68%-78%) | 72% | yes |
| Security review | 198 | 194 | 0 | 98% (95%-99%) | 96% | yes |
| Negotiation | 196 | 167 | 2 | 85% (80%-90%) | 81% | yes |
| Contract sent | 166 | - | 0 | - | - | yes |

## Won vs lost stage paths

Deals closed in the window, compared over the same early window: their first 3 stage entries (150 won, 120 lost). Only deals with 4+ entries count, so the stage a deal closed from never enters the window; 466 shorter paths are left out. Share = deals that made the move. Full table: `stage_path_diff.csv`. Associated with winning, not proof it causes it.

Every move in the first 3 stage entries (2 in all, in the CSV) was made by the same share of won and lost deals, so the early path doesn't tell won from lost here.

## Coverage

Target coverage = 1 / your own conversion (week-3 pipeline conversion, mean of 4 quarter(s)) = **3.5x**. The common 3x rule is shown for reference only.

Only deals open in the week-3 snapshot count on both sides. Wins that were not in it are shown apart: they help the quarter, but pipeline you hold at week 3 did not produce them.

| Quarter | Open at week 3 | Won from it | Share | Won, created later | Won, pulled in | Won before week 3 |
|---|---|---|---|---|---|---|
| 2025-Q4 | $4,138,800 | $1,495,400 | 36% | $161,300 | $0 | $571,000 |
| 2026-Q1 | $4,152,600 | $895,500 | 22% | $106,300 | $0 | $513,600 |
| 2026-Q2 | $5,134,600 | $1,666,700 | 32% | $170,800 | $0 | $450,800 |
| 2026-Q3 | $6,658,000 | $1,584,300 | 24% | $24,100 | $0 | $116,600 |

Week-3 pipeline / all bookings of those quarters would give 2.5x: a lower bar that only holds if as much is created and won inside the quarter again.

Open coverage = open pipeline / target. Won + open coverage = (won so far + open pipeline) / target. To-go coverage = open pipeline / (target - won so far).

| Quarter | Target | Won so far | Open pipeline | Open coverage | Won + open coverage | To-go coverage | Your target | Gap |
|---|---|---|---|---|---|---|---|---|
| 2026-Q4 | $2,968,000 | $1,219,100 | $4,996,500 | 1.7x | 2.1x | 2.9x | 3.5x | past week 3: use the forecast |
| 2027-Q1 | $3,265,000 | $0 | $1,247,200 | 0.4x | 0.4x | 0.4x | 3.5x | $10,213,801 |

Target coverage applies to the pipeline at week 3 of a quarter, so the gap is shown for the current quarter only up to day 20. Pipeline created in the first weeks of 2027-Q1 still counts toward its week-3 coverage.

2026-Q4: $577,100 of the open pipeline has had no activity in 30 days. Without it, open coverage is 1.5x.

By rep, open coverage, 2026-Q4: R01 0.3x (met); R02 1.5x; R03 0.7x; R04 2.8x; R05 2.9x; R06 2.7x; R07 0.7x; R08 1.8x.

By rep, open coverage, 2027-Q1: R01 0.6x; R02 0.0x; R03 0.1x; R04 0.3x; R05 0.6x; R06 0.1x; R07 1.3x; R08 0.1x.

## Pipeline by source and segment

Win rate by source (broad rate, deals closed 2025-Q4 to 2026-Q3); sources with under 10 closed deals are shown as too few. Sources differ in deal size, segment and cycle, so a gap here is a question to look into, not proof one source is better.

| Source | Closed n | Win rate (95% CI) | By value |
|---|---|---|---|
| Event | 132 | 28% (21%-36%) | 29% |
| Inbound | 301 | 19% (15%-24%) | 18% |
| Outbound | 146 | 14% (9%-20%) | 12% |
| Partner | 155 | 22% (16%-29%) | 18% |
| Referral | 2 | too few | - |

Open pipeline by source (coverage = that source's open pipeline / the quarter's target, so the rows add up to open coverage):

| Source | 2026-Q4 open | Share | Coverage | 2027-Q1 open | Share | Coverage |
|---|---|---|---|---|---|---|
| Inbound | $3,892,600 | 78% | 1.3x | $1,166,200 | 94% | 0.4x |
| Partner | $1,103,900 | 22% | 0.4x | $81,000 | 6% | 0.0x |

Open pipeline by segment (coverage = that segment's open pipeline / the quarter's target, so the rows add up to open coverage):

| Segment | 2026-Q4 open | Share | Coverage | 2027-Q1 open | Share | Coverage |
|---|---|---|---|---|---|---|
| Enterprise | $1,980,200 | 40% | 0.7x | $657,500 | 53% | 0.2x |
| Mid-market | $2,397,300 | 48% | 0.8x | $453,100 | 36% | 0.1x |
| Startups | $619,000 | 12% | 0.2x | $136,600 | 11% | 0.0x |

- **Inbound holds 83% of all open pipeline** (every close date), above the 60% flag: coverage depends on one source.
- **Inbound holds 78% of 2026-Q4 open pipeline** ($3,892,600), above the 60% flag: that quarter's coverage depends on one source.
- **Inbound holds 94% of 2027-Q1 open pipeline** ($1,166,200), above the 60% flag: that quarter's coverage depends on one source.

## Velocity and pipeline creation

Velocity = qualified open deals (at Qualified or later, read from the stage's name; 18 open deals at an earlier stage, or a stage outside the order, are left out) x average won deal x win rate / median cycle days. Segments and deal types with under 10 closed deals are not scored.

| Segment | Deal type | Open deals | Qualified open | Avg won deal | Win rate (95% CI) | Cycle days | Closed n | Velocity per day |
|---|---|---|---|---|---|---|---|---|
| all | all | 137 | 119 | $52,056 | 20% (18%-23%) | 57 | 736 | $22,149 |
| Enterprise | all | 17 | 12 | $172,070 | 18% (12%-25%) | 119 | 130 | $3,069 |
| Mid-market | all | 68 | 61 | $52,053 | 19% (15%-25%) | 73 | 262 | $8,469 |
| Startups | all | 52 | 46 | $15,738 | 22% (18%-27%) | 47 | 344 | $3,403 |

Net new pipeline (created minus lost in the quarter; wins are conversion, not removal):

| Quarter | Created | Lost | Net |
|---|---|---|---|
| 2025-Q4 | $9,351,500 | $7,408,900 | $1,942,600 |
| 2026-Q1 | $10,293,500 | $7,268,600 | $3,024,900 |
| 2026-Q2 | $11,508,800 | $9,095,100 | $2,413,700 |
| 2026-Q3 | $12,623,100 | $10,422,500 | $2,200,600 |
| 2026-Q4 (to date) | $3,517,900 | $2,214,300 | $1,303,600 |

## Aging and slippage

- Aging (days in current stage vs the stage median from 10+ completed visits, by segment where it has 10+): 23 open deals at 2x the median or more, 9 more at 1.5x.
- Time to win (Kaplan-Meier: 150 won deals closed in the window, plus 137 open deals counted as not won yet at their age today; lost deals left out): median 89 days, P75 136 days (n=287). The won-only median is 57 days. The won-only median runs short, because deals that have waited a long time are not in it; this one runs long to the extent today's open deals will be lost. The aging cutoffs still use completed visits; the stage table shows both.
- Slippage (dated: snapshots and close-date history; push count and first close date for deals without history (approximate)): 8 open deals pushed 30+ days, into a later month or out of the quarter (8 out of the quarter); 8 pushed 3+ times.
- Close-date push rate: 6% of open deals (8 of 137) now close in a later month or quarter than first set; 4% (5) are past their close date; 0.25 pushes per deal. No source gives a healthy rate. By rep and stage: `close_date_push_rate.csv`.
- In your closed history, pushed deals won 20% (95% CI 15%-26%, n=219) vs 21% for the rest (95% CI 17%-24%, n=517): no clear difference in your data (two-proportion test, p=0.90; a difference counts at p<0.05).
- 69% of close-date pushes (811 of 1168) have no reason in the close-date history.

Waterfall for 2026-Q4, 2026-10-05 to 2026-11-30 (deals created and closed inside the period count in New and in Won or Lost):

| Start | New | Pulled in | Increased | Decreased | Won | Lost | Pushed out | End |
|---|---|---|---|---|---|---|---|---|
| $7,552,100 | $1,032,000 | $0 | $28,300 | $49,500 | $1,118,900 | $2,259,200 | $188,300 | $4,996,500 |

## Forecast

### 2026-Q4 (current)

| Method | Amount | Open deals | Basis |
|---|---|---|---|
| closed won to date | $1,219,100 | 0 | won deals closed in the period so far |
| rep roll-up: commit | $4,280,000 | 53 | closed won + open deals marked Commit |
| rep roll-up: best case | $5,645,900 | 81 | closed won + Commit + Best case (cumulative) |
| rep call | $4,191,700 | - | sum of each rep's latest call for the period |
| stage-weighted | $4,652,746 | 92 | closed won + each open deal x its stage's historical win probability (from your stage history) |
| category-weighted | $5,161,379 | 92 | closed won + each open deal x its forecast category's historical close rate |
| historical conversion | $2,313,647 | 92 | closed won + open pipeline x the share of open pipeline at the same point in 4 past quarter(s) that closed won that quarter |
| simulated (P50) | $4,661,900 | 92 | closed won + 10,000 seeded runs (seed 7) in which each open deal wins with its stage's historical win probability; P10 $4,237,900, P90 $5,067,000; not back-tested; not in the point estimate |

- Range: **$4,280,000** (commit) to **$5,645,900** (best case).
- Point estimate: **$4,652,746**, the median of 3 model method(s); they span $2,313,647 to $5,161,379. Rates come from 736 deals closed in 2025-Q4 to 2026-Q3.
- Simulated range: P10 **$4,237,900**, P50 $4,661,900, P90 **$5,067,000** (10,000 runs, seed 7; each open deal wins with its stage's historical win probability). It assumes every open deal either wins in the period or not at all, so it ignores slippage and runs high late in a quarter. The simulation has not been back-tested, so treat P10-P90 as the spread the rates imply, not a calibrated interval. It is not part of the point estimate.
- The rep call is $461,046 below the model point.
- Open deals outside commit that the model still counts on (expected value = amount x stage win probability); the call may leave them out: OP01552 Account 297 $105,584 of $189,900 at Proposal sent (56%); OP01612 Account 683 $101,791 of $250,100 at Demo scheduled (41%); OP01566 Account 417 $92,129 of $165,700 at Proposal sent (56%); OP01551 Account 338 $65,242 of $160,300 at Demo scheduled (41%); OP01517 Account 217 $50,086 of $55,100 at Contract sent (91%).

### 2027-Q1 (next)

| Method | Amount | Open deals | Basis |
|---|---|---|---|
| closed won to date | $0 | 0 | won deals closed in the period so far |
| rep roll-up: commit | $135,400 | 3 | closed won + open deals marked Commit |
| rep roll-up: best case | $559,900 | 10 | closed won + Commit + Best case (cumulative) |
| rep call | not assessed | - | - |
| stage-weighted | $533,812 | 20 | closed won + each open deal x its stage's historical win probability (from your stage history) |
| category-weighted | $541,251 | 20 | closed won + each open deal x its forecast category's historical close rate |
| historical conversion | $273,215 | 20 | closed won + open pipeline x the share of open pipeline at the same point in 4 past quarter(s) that closed won that quarter |
| simulated (P50) | $532,600 | 20 | closed won + 10,000 seeded runs (seed 7) in which each open deal wins with its stage's historical win probability; P10 $273,100, P90 $783,400; not back-tested; not in the point estimate |

- Range: **$135,400** (commit) to **$559,900** (best case).
- Point estimate: **$533,812**, the median of 3 model method(s); they span $273,215 to $541,251. Rates come from 736 deals closed in 2025-Q4 to 2026-Q3.
- Simulated range: P10 **$273,100**, P50 $532,600, P90 **$783,400** (10,000 runs, seed 7; each open deal wins with its stage's historical win probability). It assumes every open deal either wins in the period or not at all, so it ignores slippage and runs high late in a quarter. The simulation has not been back-tested, so treat P10-P90 as the spread the rates imply, not a calibrated interval. It is not part of the point estimate.

## Commit quality

- Commit deals closed at **96%** (95% CI 85%-99%, n=45; commit at the week-3 snapshot of 4 past quarter(s), won by quarter end; 0 pushed past the quarter and 2 lost count as slips). At or above the 90% goal.
- Close rate by category: best case 67% (95% CI 48%-81%, n=27; small sample), commit 96% (95% CI 85%-99%, n=45), pipeline 19% (95% CI 14%-25%, n=208).

## Deal risks

54 open deals ($2,584,000) have at least one risk reason. Full list with a review question per deal: `deal_risks.csv`, ranked by amount x risk points.

- OP01619 (Account 396, R04, Negotiation, $212,300): pushed out of the quarter (124 days later than first set); close date pushed 4 times; 66 days in stage, 6.3x the median of 10.5; commit pushed 4 times and out of the quarter; reconfirm the date with the buyer or move it down a category. Ask: What changed on the buyer's side when the date moved out of the quarter, and who agreed the new date?
- OP01623 (Account 402, R07, Proposal sent, $252,100): pushed out of the quarter (180 days later than first set); close date pushed 4 times; 36 days in stage, 2.1x the median of 17. Ask: What changed on the buyer's side when the date moved out of the quarter, and who agreed the new date?
- OP01612 (Account 683, R05, Demo scheduled, $250,100): 157 days in stage, 11.2x the median of 14; no activity in 88 days. Ask: What does the buyer need to do to move this to the next stage, and by when?
- OP01621 (Account 748, R05, Negotiation, $60,600): pushed out of the quarter (175 days later than first set); close date pushed 5 times; 49 days in stage, 4.9x the median of 10; commit pushed 5 times and out of the quarter; reconfirm the date with the buyer or move it down a category. Ask: What changed on the buyer's side when the date moved out of the quarter, and who agreed the new date?
- OP01618 (Account 877, R06, Negotiation, $46,100): pushed out of the quarter (134 days later than first set); close date pushed 4 times; 37 days in stage, 3.7x the median of 10; commit pushed 4 times and out of the quarter; reconfirm the date with the buyer or move it down a category. Ask: What changed on the buyer's side when the date moved out of the quarter, and who agreed the new date?
- OP01620 (Account 581, R04, Negotiation, $43,100): pushed out of the quarter (145 days later than first set); close date pushed 4 times; 62 days in stage, 6.2x the median of 10; commit pushed 4 times and out of the quarter; reconfirm the date with the buyer or move it down a category. Ask: What changed on the buyer's side when the date moved out of the quarter, and who agreed the new date?
- OP01622 (Account 725, R08, Proposal sent, $49,800): pushed out of the quarter (181 days later than first set); close date pushed 5 times; 42 days in stage, 4.7x the median of 9. Ask: What changed on the buyer's side when the date moved out of the quarter, and who agreed the new date?
- OP01566 (Account 417, R04, Proposal sent, $165,700): close date 2026-11-24 has passed. Ask: Is this deal still alive? If so, what is the real close date, and who on the buyer side confirmed it?
- OP01613 (Account 391, R05, Demo scheduled, $70,500): 159 days in stage, 17.7x the median of 9; no activity in 48 days. Ask: What does the buyer need to do to move this to the next stage, and by when?
- OP01567 (Account 119, R05, Demo scheduled, $69,600): close date 2026-11-14 has passed; commit at a stage that has won 41% of the time. Ask: Is this deal still alive? If so, what is the real close date, and who on the buyer side confirmed it?

## Forecast accuracy and bias

Accuracy = 1 - |actual - forecast| / actual; bias = (forecast - actual) / actual. Completed quarters only (2025-Q4, 2026-Q1, 2026-Q2, 2026-Q3). Goal: within 10% of actual.

Each rep is scored on the call standing on day 21 of the quarter (the week-3 call), not the last call: the last call, made when most deals have closed, flatters accuracy. Scored on the last call instead, team bias would be +2%.

A rep is flagged only with 3+ quarters, a mean bias beyond 10%, and the same direction every quarter or a 95% interval that excludes zero.

Tracking signal = sum of (call - actual) / mean absolute error, over the same quarters; beyond ±4 it is flagged. It can't exceed the number of quarters, so a flag needs 5+ quarters.

| Rep | Quarters | Accuracy | Bias | 95% interval | WAPE | Tracking signal | Verdict |
|---|---|---|---|---|---|---|---|
| R01 | 4 | 94% | 0% | -12% to +11% | 6% | -0.6 | within the bias limit |
| R02 | 4 | 93% | -6% | -14% to +3% | 8% | -3.6 | within the bias limit |
| R03 | 4 | 96% | +2% | -6% to +10% | 5% | +2.3 | within the bias limit |
| R04 | 4 | 97% | -2% | -9% to +5% | 2% | -3.7 | within the bias limit |
| R05 | 4 | 66% | +34% | +26% to +41% | 35% | +4.0 | over-optimistic |
| R06 | 4 | 95% | 0% | -11% to +10% | 6% | -0.7 | within the bias limit |
| R07 | 4 | 95% | -2% | -12% to +9% | 4% | -1.7 | within the bias limit |
| R08 | 4 | 93% | -4% | -14% to +6% | 7% | -3.2 | within the bias limit |

Team bias +2%, team accuracy 98%. Team numbers can look fine while individual reps are far off, so read the rows.

## Forecast calls through the quarter

Each rep's first, middle and latest call against the result, per completed quarter. Swing = largest minus smallest call, over the result; with 3+ calls, a swing above 25% is a late-moving forecast. Accuracy above uses the week-3 call. All 32 rep-quarters are in `call_trajectory.csv`.

| Rep | Quarter | Calls | First | Middle | Latest | Actual | First vs actual | Middle vs actual | Latest vs actual | Swing | Flag |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R01 | 2025-Q4 | 3 | $228,300 | $230,400 | $228,500 | $218,500 | +4% | +5% | +5% | 1% | - |
| R01 | 2026-Q1 | 3 | $24,800 | $26,000 | $25,000 | $23,500 | +6% | +11% | +6% | 5% | - |
| R01 | 2026-Q2 | 3 | $121,400 | $119,000 | $122,200 | $135,300 | -10% | -12% | -10% | 2% | - |
| R01 | 2026-Q3 | 3 | $111,200 | $107,500 | $106,600 | $109,200 | +2% | -2% | -2% | 4% | - |
| R02 | 2025-Q4 | 3 | $180,700 | $181,100 | $180,100 | $175,800 | +3% | +3% | +2% | 1% | - |
| R02 | 2026-Q1 | 3 | $286,600 | $283,500 | $277,000 | $304,200 | -6% | -7% | -9% | 3% | - |
| R02 | 2026-Q2 | 3 | $359,700 | $355,900 | $343,300 | $376,900 | -5% | -6% | -9% | 4% | - |
| R02 | 2026-Q3 | 3 | $178,200 | $173,500 | $172,400 | $186,500 | -4% | -7% | -8% | 3% | - |
| R03 | 2025-Q4 | 3 | $280,700 | $243,200 | $192,100 | $190,500 | +47% | +28% | +1% | 47% | late-moving forecast |
| R03 | 2026-Q1 | 3 | $240,700 | $213,500 | $171,400 | $163,600 | +47% | +30% | +5% | 42% | late-moving forecast |
| R03 | 2026-Q2 | 3 | $664,800 | $548,300 | $437,800 | $411,200 | +62% | +33% | +6% | 55% | late-moving forecast |
| R03 | 2026-Q3 | 3 | $315,800 | $264,600 | $211,700 | $221,400 | +43% | +20% | -4% | 47% | late-moving forecast |
| R04 | 2025-Q4 | 3 | $197,500 | $203,500 | $199,400 | $199,300 | -1% | +2% | 0% | 3% | - |
| R04 | 2026-Q1 | 3 | $48,800 | $47,500 | $47,800 | $52,300 | -7% | -9% | -9% | 2% | - |
| R04 | 2026-Q2 | 3 | $40,400 | $40,200 | $40,900 | $41,200 | -2% | -2% | -1% | 2% | - |
| R04 | 2026-Q3 | 3 | $12,200 | $12,400 | $12,600 | $12,500 | -2% | -1% | +1% | 3% | - |
| R05 | 2025-Q4 | 3 | $381,900 | $391,100 | $393,400 | $286,600 | +33% | +36% | +37% | 4% | - |
| R05 | 2026-Q1 | 3 | $562,600 | $566,500 | $569,500 | $413,800 | +36% | +37% | +38% | 2% | - |
| R05 | 2026-Q2 | 3 | $19,900 | $20,100 | $20,000 | $15,500 | +28% | +30% | +29% | 1% | - |
| R05 | 2026-Q3 | 3 | $405,500 | $411,200 | $410,200 | $314,800 | +29% | +31% | +30% | 2% | - |
| R06 | 2025-Q4 | 3 | $407,900 | $401,600 | $409,200 | $441,800 | -8% | -9% | -7% | 2% | - |
| R06 | 2026-Q1 | 3 | $31,500 | $32,900 | $31,800 | $33,100 | -5% | -1% | -4% | 4% | - |
| R06 | 2026-Q2 | 3 | $247,800 | $260,700 | $254,100 | $235,800 | +5% | +11% | +8% | 5% | - |
| R06 | 2026-Q3 | 3 | $228,600 | $231,700 | $228,700 | $223,000 | +3% | +4% | +3% | 1% | - |
| R07 | 2025-Q4 | 3 | $695,800 | $672,400 | $675,900 | $690,200 | +1% | -3% | -2% | 3% | - |
| R07 | 2026-Q1 | 3 | $300,400 | $302,300 | $301,100 | $309,500 | -3% | -2% | -3% | 1% | - |
| R07 | 2026-Q2 | 3 | $296,100 | $279,700 | $288,000 | $269,100 | +10% | +4% | +7% | 6% | - |
| R07 | 2026-Q3 | 3 | $254,100 | $248,900 | $248,400 | $273,200 | -7% | -9% | -9% | 2% | - |
| R08 | 2025-Q4 | 3 | $66,300 | $67,200 | $64,200 | $69,100 | -4% | -3% | -7% | 4% | - |
| R08 | 2026-Q1 | 3 | $233,000 | $238,600 | $228,100 | $216,900 | +7% | +10% | +5% | 5% | - |
| R08 | 2026-Q2 | 3 | $770,200 | $749,300 | $742,400 | $806,700 | -5% | -7% | -8% | 3% | - |
| R08 | 2026-Q3 | 3 | $359,000 | $364,500 | $360,600 | $387,400 | -7% | -6% | -7% | 1% | - |

Late-moving forecast: R03. Their early calls were far from where they ended; ask what they learned late and whether it could have been known earlier.

## Forecast-call discipline

Is the weekly forecast call run on current data, do the categories follow their rules, and are the actions agreed in the call done? No published benchmark exists for these measures: read them against your own trend.

**CRM update cutoff compliance** (field history): of the Commit and Best case deals open at each cutoff, the share whose close date, amount, stage, category or next step changed (or was marked reviewed) since the previous cutoff. Deals created since the previous cutoff are left out of the share. The cutoff is the calendar's, or 1 day before the call where it gives none [pack default]. Full list: `cutoff_compliance.csv`.

| Call | Cutoff | In scope | New since last cutoff | Updated by the cutoff | Share | Changed after the cutoff, up to the call | Commit past close date |
|---|---|---|---|---|---|---|---|
| 2026-10-06 | 2026-10-05 | 44 | 0 | 36 of 44 | 82% | 11 | 0 |
| 2026-10-13 | 2026-10-12 | 52 | 0 | 40 of 52 | 77% | 13 | 0 |
| 2026-10-20 | 2026-10-19 | 57 | 0 | 50 of 57 | 88% | 13 | 1 |
| 2026-10-27 | 2026-10-26 | 59 | 0 | 56 of 59 | 95% | 7 | 0 |
| 2026-11-03 | 2026-11-02 | 66 | 0 | 57 of 66 | 86% | 20 | 1 |
| 2026-11-10 | 2026-11-09 | 72 | 0 | 59 of 72 | 82% | 11 | 1 |
| 2026-11-17 | 2026-11-16 | 72 | 0 | 58 of 72 | 81% | 16 | 1 |
| 2026-11-24 | 2026-11-23 | 85 | 0 | 74 of 85 | 87% | 10 | 2 |

- Latest call 2026-11-24: 87%; average of the last 4 calls 84%.
- By rep, all assessed calls: R01 83% (48 of 58; 9 changed after the cutoff), R02 85% (29 of 34; 4 changed after the cutoff), R03 95% (35 of 37; 8 changed after the cutoff), R04 87% (80 of 92; 10 changed after the cutoff), R05 97% (57 of 59; 8 changed after the cutoff), R06 92% (58 of 63; 5 changed after the cutoff), R07 55% (34 of 62; 40 changed after the cutoff), R08 87% (89 of 102; 17 changed after the cutoff).
- 152 field-history rows changed other fields (description, owner, automation fields) and were not counted as updates.
- Deals changed after the cutoff and up to the call mean the number moved under the call (101 in all; 39 of them had not been updated before it). A deal also updated before the cutoff is in both counts; the late change counts as an update for the next call.

**Category conversion by quarter:** Commit and Best case at the week-3 snapshot, closed won by quarter end, by value and by count. Deals added to a category after the snapshot aren't counted. `category_conversion.csv`.

| Quarter | Commit | Best case |
|---|---|---|
| 2025-Q4 | 100% by value; 100% by count (9 of 9) | 28% by value; 50% by count (4 of 8) |
| 2026-Q1 | 74% by value; 93% by count (13 of 14) | 75% by value; 83% by count (5 of 6) |
| 2026-Q2 | 98% by value; 91% by count (10 of 11) | 75% by value; 86% by count (6 of 7) |
| 2026-Q3 | 100% by value; 100% by count (11 of 11) | 17% by value; 50% by count (3 of 6) |

- In 2026-Q1 Commit converted no better than Best case by one measure but not the other: ask whether one large deal decided it.

**Commit rules:** an open Commit deal needs a next step and a close date still ahead.
- 7 with no next step: OP01503, OP01521, OP01535, OP01624, OP01625, OP01626, OP01627.
- 2 with a close date already past: OP01565 (2026-11-02), OP01567 (2026-11-14).
- `category_rule_breaks.csv` lists them with owner and amount.

**Actions from forecast calls:**
- 23 actions, 5 open as of the as-of date; 4 carried forward (still open at the next call), of which 2 have no owner and 3 are past their due date. Open with no due date: 1.
- Done by the next call: 75% of 20 (the wiki's suggested completion measure; no source benchmarks it).
- 2026-10-27: Get legal to confirm the Q4 signing calendar (R02; due 2026-11-06): overdue.
- 2026-11-03: Agree a written Commit checklist (no owner; due 2026-11-13): no owner; overdue.
- 2026-11-10: Move OP01565 out of Commit or reconfirm its date (R07; due 2026-11-14): overdue.
- 2026-11-17: Decide who owns the partner-sourced deals (no owner; due none): no owner; no due date.
- Every action: `review_actions.csv`.

## Stage design notes

- CRM probability falls as stages advance: Negotiation (40%) is below Proposal sent (50%). Check the stage order and the exit criteria; a later stage should win at least as often.
- Security review: 88% of deals that got past it never entered it. Drop it, merge it, or make it a checklist item inside another stage.
- Named for seller activity, not a buyer commitment: Demo scheduled, Proposal sent, Contract sent. Redefine each by what the buyer has verified (e.g. 'economic buyer approved the ROI case').

## Weekly review agenda

1. **What changed since 2026-11-23:** 2 deals created ($284,600), 52 stage moves, 1 won and 0 lost.
2. **Swing deals:** OP01612 Account 683 $250,100 (Demo scheduled, best case); OP01509 Account 394 $228,500 (Contract sent, commit); OP01555 Account 630 $227,000 (Proposal sent, commit); OP01619 Account 396 $212,300 (Negotiation, commit); OP01552 Account 297 $189,900 (Proposal sent, best case).
3. **Call vs model:** rep call $4,191,700 vs model $4,652,746. Go through the open deals listed under Forecast.
4. **Aged and pushed deals:** aged 23; pushed 8. Take the top of `deal_risks.csv` and ask each deal's review question.
5. **Next quarter's pipeline:** $1,247,200 closing in 2027-Q1, 0.4x of its target vs your 3.5x; $10,213,801 more needed in 2027-Q1 by week 3.
6. **No next step, no deal:** any deal without a dated next step with the buyer gets one this week or is closed lost.

## Recommendation candidates

- **this week:** Give every open deal a dated next step agreed with the buyer, or close it lost. Why: 15 open deals ($548,700) have no next step. Measure: open deals without a dated next step. Owner: reps and managers. Effort: S.
- **this week:** Fix or close open deals whose close date has passed. Why: 5 open deals have a close date before 2026-11-30. Measure: open deals with a past close date. Owner: reps. Effort: S.
- **this week:** Give each Commit deal a dated next step, and move Commit deals whose close date has passed down a category until the buyer reconfirms the date **(decision for you)**. Why: 7 open Commit deals have no next step and 2 a close date already past, so the category isn't following its rules. Measure: Commit deals breaking a rule at the next call. Owner: sales managers. Effort: S.
- **this quarter:** Have $11,461,001 of pipeline closing in 2027-Q1 by week 3 of 2027-Q1 (day 20); $10,213,801 more than today. Why: 2027-Q1 has $1,247,200 of pipeline against a $3,265,000 target (0.4x); your target coverage is 3.5x, from week-3 pipeline conversion, mean of 4 quarter(s). You created $10,944,225 per quarter on average over the last 4 quarter(s), created per quarter being the pace to compare with. Measure: 2027-Q1 coverage, checked weekly to week 3. Owner: sales leader and marketing. Effort: L.
- **this quarter:** Review forecast calls with R05 and their manager; show the call next to their own history until the bias is inside 10%. Why: R05 called +34% above actual on average over 4 quarters. Measure: per-rep bias each quarter. Owner: sales leader. Effort: S.
- **this quarter:** Drop or merge the Security review stage **(decision for you)**. Why: 88% of deals that passed it skipped it. Measure: number of stages and stage skip rate. Owner: RevOps. Effort: S.
- **this quarter:** Rewrite exit criteria for Demo scheduled, Proposal sent, Contract sent as things the buyer verifies **(decision for you)**. Why: these stages are named for what the seller did, so they move without the buyer moving. Measure: stage-to-stage conversion stability quarter to quarter. Owner: RevOps and sales leader. Effort: M.
- **this quarter:** Scrub aged and pushed deals in weeks 2, 5 and 8 of each quarter. Why: 23 deals are at 2x their stage median or more and 8 were pushed 30+ days, into a later month or out of the quarter. Measure: aged and pushed deal count at each scrub. Owner: RevOps. Effort: S.
- **this quarter:** Replace the CRM's stage probabilities with the calibrated ones in stage_conversion.csv and recalibrate each quarter **(decision for you)**. Why: probabilities should come from many deals, not defaults or rep guesses. Measure: stage-weighted forecast error vs actual. Owner: RevOps. Effort: S.
- **this quarter:** Build a second pipeline source alongside Inbound **(decision for you)**. Why: Inbound holds 83% of all open pipeline (flag above 60%), so a dip in that one source moves every quarter's coverage. Measure: largest source's share of open pipeline. Owner: sales leader and marketing. Effort: M.
- **this quarter:** Make a reason required whenever a close date moves later. Why: 69% of close-date pushes (811 of 1168) have no reason, so slippage can't be traced to a cause. Measure: share of pushes with a reason. Owner: RevOps. Effort: S.
- **this quarter:** Open the next forecast call with the 4 actions carried forward; give each one owner and a due date, or drop it. Why: 2 carried-forward actions have no owner and 3 are past their due date. Measure: share of actions done by the next call. Owner: the call's chair. Effort: S.
- **this quarter:** Hold a written CRM update cutoff before each forecast call and run the call from a snapshot taken at the cutoff; changes after it count next week **(decision for you)**. Why: 101 in-scope deals were changed after the cutoff, up to the call, so the call ran on data that moved under it. Measure: CRM update cutoff compliance per call, by rep. Owner: RevOps (sets it) and sales managers (enforce it). Effort: S.
