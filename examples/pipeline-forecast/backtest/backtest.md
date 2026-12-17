# Forecast backtest

As of 2026-11-30. Each of the last 4 completed quarter(s) was replayed as it stood on day 14 (checkpoint) and scored against what it closed by its last day. The forecast's own as-of rebuild sets aside deals, closes, history and calls dated after each checkpoint.

## What the backtest says

- Closest over 4 quarters: rep call, off by 4% on average (over-forecasting by 3% on balance).
- The point estimate (median of the model methods) was off by 18%: rep call beat it here. Worth asking whether it should lead the forecast call.
- rep roll-up: commit leaned low by 36% on average.
- rep roll-up: best case leaned low by 17% on average.
- stage-weighted leaned high by 22% on average.
- simulated (P50) leaned high by 21% on average.
- The simulated P10-P90 band held the actual in 3 of 4 quarter(s) (an honest 80% band holds about 3.2); 95% interval 30%-95%.
- The commit-to-best-case range held the actual in 0 of 4 quarter(s).

## Accuracy by method

| Method | Quarters | Mean abs. error | Bias | Worst miss | Closest in |
|---|---|---|---|---|---|
| rep roll-up: commit | 4 | 36% | -36% | -40% | 0 |
| rep roll-up: best case | 4 | 17% | -17% | -31% | 0 |
| rep call | 4 | 4% | +3% | +9% | 2 |
| stage-weighted | 4 | 23% | +22% | +49% | 1 |
| category-weighted | 4 | 20% | +9% | +35% | 0 |
| historical conversion | 4 | 10% | +3% | +15% | 1 |
| simulated (P50) | 4 | 23% | +21% | +48% | 0 |
| point estimate | 4 | 18% | +11% | +35% |  |

Bias is forecast minus actual, as a share of actual: positive means the method called it high.

## Quarter by quarter

| Quarter | Checkpoint | Actual | Commit-best case | In range | P10-P90 | In band |
|---|---|---|---|---|---|---|
| 2025-Q4 | 2025-10-15 | $2,271,800 | $1,357,500 - $1,563,400 | no | $1,789,200 - $2,673,500 | yes |
| 2026-Q1 | 2026-01-15 | $1,516,900 | $1,098,000 - $1,317,300 | no | $1,435,000 - $2,204,600 | yes |
| 2026-Q2 | 2026-04-15 | $2,291,700 | $1,382,000 - $1,897,500 | no | $2,227,300 - $3,327,800 | yes |
| 2026-Q3 | 2026-07-15 | $1,728,000 | $1,112,800 - $1,625,600 | no | $1,995,300 - $3,145,000 | no |

## How to read it

- A quarter's forecast can only be as good as the files' memory of that quarter. Without weekly snapshots, open deals keep today's amount and forecast category, which flatters every method; the replay notes below say how much was rebuilt.
- 4 quarters is a small sample. A method that was closest twice in four quarters may just have been lucky; look for the same lean (bias) quarter after quarter before changing how the call is made.
- Scores use the forecast's own definitions, so a change to the stage order, the categories or the thresholds changes the backtest too: run it again after one.

## Replay notes

- 2025-Q4 at 2025-10-15: 819 later deals left out, 74 later closes reopened, 8621 later history rows ignored.
- 2026-Q1 at 2026-01-15: 638 later deals left out, 68 later closes reopened, 6992 later history rows ignored.
- 2026-Q2 at 2026-04-15: 454 later deals left out, 79 later closes reopened, 5277 later history rows ignored.
- 2026-Q3 at 2026-07-15: 258 later deals left out, 78 later closes reopened, 3461 later history rows ignored.
