# Win/loss: the worked example and grounding

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What the sample run in `examples/` shows (findings and decoys) and the wiki pages the skill is grounded in, moved verbatim from SKILL.md.

## Examples

`examples/` is a full run on the invented sample data in `sample-data/` (built by `tools/make_win_loss_data.py`;
every company, person and competitor is simulated). It shows:
- a 33% broad win rate (n=356), the same as revops-pipeline-health-forecast on the same file
- 23% of losses blank or "Other"
- 12 price losses in Discovery
- a third of large losses with no detail
- the competitor filled on 78% of losses but 34% of wins
- Mornix at 8% (3-19%)
- price jumping from 11% to 32% of losses in 2026-Q3
- Corvane's win rate falling from 46% to 8% under a 13-month-old battlecard
- Vantrel with no card
- buyers confirming the CRM reason on 9 of 30 losses, and 5 "lost to competitor" deals that were no decision
- 41 of 318 lost deals in the last 24 months due a revisit with no newer opportunity ($2,041,000; 32 lost at Proposal or
  later), 170 already back, 33 needing a cause, 12 waiting for a product gap to close
- 115 of 238 losses in the window coming back (48%, a median 2.0 months later), and 23 of 88 closed return
  opportunities won (26%) against the 33% overall
- 3 verified champion moves that are due (one exactly 30 days old)

Decoys that are not flagged:
- budget losses in Discovery
- small losses with no detail
- Brightlark's low rate on 12 deals
- Tessaro's fall under a fresh card
- Quillon's old card with a steady rate
- Pellwick on 3 deals
- a 2025-Q4 timing swing on 24 losses
- champion moves that are unverified (2), to a competitor, 225 or 10 days old, by a user, to an existing customer,
  to an account with an open deal, or from an account that never bought

`examples/prep/` is the prep run on the same files.

## Grounded in

- Pipeline management (win rate, won and lost reasons): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/pipeline-management.md
- Loss reason quality: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/loss-reason-quality.md
- Competitive win rate: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/competitive-win-rate.md
- Loss reasons nobody can learn from: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unreliable-loss-reasons.md
- Stale playbooks and battlecards: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-playbooks-and-battlecards.md
- Enablement, playbooks and battlecards: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/enablement-playbooks.md
- Lost-deal return rate: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/lost-deal-return-rate.md
- Lost deals never reopened: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/lost-deals-never-reopened.md
- Lost-deal revisit rules: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/lost-deal-revisit-rules.md
