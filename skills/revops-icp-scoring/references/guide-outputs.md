# ICP scoring: outputs and grounding

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The full description of every output and the wiki pages the skill is grounded in, moved verbatim from SKILL.md.

## Outputs

Hand back the `icp-report/` folder and a summary in chat:

1. **ICP one-pager**: the outcome used to pick best customers; 3-5 attributes with their best and
   worst values; the reason-group table and what it did; confirmed exclusions; stated vs found ICP.
2. **`scored_prospects.csv`**: fit score (0-100, 50 = no evidence), tier (Tier 1-3, Enrich first,
   Check record or Excluded), data confidence, top 3 reasons, fit flags,
   look-alike customers, value band, fit x engagement quadrant, suggested routing, missing data,
   the routing rule that fired (`routing_rule`) and, with an intent column, `intent`;
   with `potential_arr`, also headroom, win chance (and its n), expected ARR and expected rank.
   Also `icp_field_blanks.csv` (blank share of size, industry and the domain measure, per file and for accounts
   created last quarter), `expansion_list.csv` (prospects already customers), `lost_reasons.csv` (with lost deals) and
   `rank_comparison.csv` (with `--compare-list`). Text cells that start with = + - @ or a tab are
   written with a leading `'` so a spreadsheet can't run them as formulas.
3. **Validation**: the backtest table, median sales cycle and won deal size per tier, and what it
   means in one paragraph.
4. **Enrichment plan**: per attribute, coverage and priority, where to get it, plus datapoints
   that would sharpen the next run.
5. **Recommendations**: at most 3 "this week", the rest "this quarter". Each has what, why (the
   finding), expected effect as a direction or range (never an invented number), owner, effort
   (S/M/L) and the measure that shows it worked. Mark policy changes as decisions for the user.
6. **Recalibration note**: `icp_model.json` has `model_tested_on` and `retest_by` (90 days later) and
   the out-of-time result. Re-run by that date, or sooner if recent wins stop landing in Tier 1-2.

## Grounded in

- [Lead lifecycle](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/lead-lifecycle.md): fit, intent and lead score kept apart; intent as tiebreaker.
- [Lead and account routing spec](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/lead-account-routing-spec.md): the rule order and the rule recorded per row.
- [Leads at owned accounts misrouted](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/owned-account-leads-misrouted.md): owner-first routing, CSM vs AE.
- [Stale scoring model](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/stale-scoring-model.md): test against recent wins, retest quarterly.
- [PQA to opportunity rate](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/pqa-to-opportunity-rate.md): product-qualified accounts.
- [ICP, segmentation and territories](https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/icp-segmentation-territories.md): BDRs on unowned accounts, domain measures.
