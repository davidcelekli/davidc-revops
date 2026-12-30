# Win/loss: the five questions, workflow, lenses and anti-patterns in full

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The skill's full introduction (the five questions it answers), every workflow step with its full detail (including the sample-data command and every check for reading the report), the lenses and the anti-patterns, moved verbatim from SKILL.md.

## About this skill

Answer five questions from a company's own closed deals:

1. **Can we learn from our loss reasons?** How many are blank, "Other" or an outcome ("lost to competitor", "went
   dark") rather than a cause. Whether no decision has its own reason, whether losses carry more than one reason, and whether
   large losses have written detail. Reasons that can't apply at the stage the deal was lost at ("price" in
   Discovery). With interviews: how often buyers confirm the CRM reason (the truth rate).
2. **Where do we lose, and to whom?** Losses by the stage lost at, per segment and deal type, with no-decisions
   kept apart. Win rate per competitor with n and a 95% interval, and competitive deals against deals with no
   competitor.
3. **What is changing?** Reason shares quarter on quarter, tested only on enough losses. Competitors whose win
   rate fell while their battlecard is old.
4. **Why do we win?** Win reasons on won deals, overall and per competitor.
5. **Which lost deals should we revisit?** Each loss of the last 24 months gets one status from its reason's wait (Timing
   3 months, Competitor 11 ...), and the due ones are ranked, with what happened to past losses beside them. With
   `--job-changes`, former champions who moved to a new account.

The win rate is revops-pipeline-health-forecast's, rule for rule (statuses, exclusions, no-decisions, window, narrow and
broad, intervals). On the same export and as-of date the two skills report the same number; a test checks it.

Every finding carries its metric, the definition used, the value, the threshold with its source, and the deals
behind it. A value the files can't support says "not assessed", never a guess.

The skill reads files only. It never changes a CRM field (not even a loss reason a buyer contradicted), never
contacts a buyer, never drafts outreach, and never edits a battlecard. The lost deals to revisit are a candidate list
for a person to work.

## Workflow

1. **Check the files.** Which inputs exist, and which sections will be "not assessed". No loss reason column means
   no reason quality and no broad win rate. No competitor column means no competitive rates. No stage history and no
   stage_at_loss means no stage view. No interviews means no truth rate. No battlecards means no staleness check.
2. **Run:**
   ```bash
   python3 scripts/win_loss.py --opportunities opportunities.csv [--stage-history stage_history.csv] \
     [--interviews interviews.csv] [--battlecards battlecards.csv] \
     [--content content.csv --content-opens content_opens.csv] [--reps reps.csv] [--job-changes job_changes.csv] \
     [--config config.json] [--as-of YYYY-MM-DD] --out win-loss-report/
   ```
   On the skill's sample data (from the pack root):
   ```bash
   python3 skills/revops-win-loss/scripts/win_loss.py \
     --opportunities skills/revops-win-loss/sample-data/opportunities.csv \
     --stage-history skills/revops-win-loss/sample-data/stage_history.csv \
     --interviews skills/revops-win-loss/sample-data/interviews.csv \
     --battlecards skills/revops-win-loss/sample-data/battlecards.csv \
     --config skills/revops-win-loss/sample-data/config.json --as-of 2026-12-15 \
     --job-changes skills/revops-win-loss/sample-data/job_changes.csv \
     --out skills/revops-win-loss/examples
   ```
   The same command (and `--prep --opportunities ... --interviews ... --out .../examples/prep`) regenerates
   `examples/`; a test fails when they are stale. With `--content`, `--content-opens` and `--reps` from
   `examples/enablement/data/` added, the run also writes `content_usage.csv`, kept in `examples/enablement/`. `tools/make_win_loss_data.py` rebuilds the sample data.
3. **Read the report critically before writing anything.** It opens with `## Findings` (high, medium, review).
   - **Window.** Every section reads deals closed in the 4 full fiscal quarters before the as-of quarter, as
     revops-pipeline-health-forecast does. Interviews are matched to any closed deal up to the as-of date.
   - **Win rate.** Broad (no-decisions count as losses) when no-decisions can be told apart, else narrow. Both are
     shown, with n and a 95% interval. Quote the definition line with the number.
   - **Loss reasons** are read into categories: cause, outcome, catch-all or blank. A reason the words don't know
     keeps its own name ("not recognised"): map it, don't guess.
   - **Stage fit.** Price can't be the reason before a proposal; terms can't be before negotiation. Budget in
     Discovery is fine.
   - **Competitors.** Rates show from 10 deals. Under 100 closed deals the report says every split is indicative.
     If the competitor is filled mainly on losses, every competitive rate reads low: say so before quoting one (the below-overall check then compares with all competitive deals).
   - **Trend.** A 10-point move is tested only when both quarters have 30+ losses. "small sample: not tested" is not a finding.
   - **Battlecards.** "Stale: rate fell, card old" is a prompt to refresh the card from recent deals, not proof the
     card caused the fall.
   - **Lost deals to revisit.** A deal is due when its reason's wait has passed and its account has no newer
     opportunity. Blank and "Other" reasons need a cause first, Product fit waits for someone to confirm the gap closed,
     No need is never revisited. Without account and created-date columns, "back" can't be seen, so there is no due-deal
     finding. The
     return rate and the return opportunities' win rate are what happened, not proof that a revisit works; under 10
     closed returns the rate is "too few to compare". Champion moves count only when verified: a name match is not proof.
   - **Interviews.** The truth rate counts buyer interviews and surveys only; call excerpts are the seller's side
     and are reported apart. Excerpt-only rows are read by keyword and say "confirm".
4. **Write the deliverables** from the report and the CSVs. Never propose overwriting a CRM reason with a buyer's:
   recommend adding the buyer-confirmed reason beside it.

## Lenses (detected from the data, or set in the config)

| Lens | How it is detected | What changes |
|---|---|---|
| Early stage or low volume | under 100 closed deals in the window | per-competitor and per-quarter splits mostly "too few"; lean on 25-30 buyer interviews per segment |
| Enterprise | an enterprise or strategic segment | interview most strategic losses; human interviews there, surveys or AI-led ones elsewhere |
| New business and expansion | both types present | read by-type rates, not the blended headline (19% vs 45% in one vendor dataset) |
| Product-led or hybrid | self-serve or trial deal types | keep them out of the sales win rate; cancellation reasons come from the product |
| Usage-based pricing | `pricing_model` usage or hybrid | value rates use the committed amount, as revops-pipeline-health-forecast does |
| Seat or subscription | none of the above | no change |

## Anti-patterns

- "We lose on price" from a picklist where a fifth of losses are "Other" and price is coded in Discovery.
- A competitor win rate on 4 deals.
- Reading a low competitive win rate as real when reps record the competitor only when they lose.
- Calling a 25-point swing a trend when the quarter had 20 losses.
- Overwriting the CRM reason after an interview: the truth rate can't be tracked again.
- Re-contacting a deal lost for no need, or one marked do not contact.
- Reopening a lost deal whose account already has a new opportunity: two reps on one buyer.
- Treating an unverified job change as a move: enrichment lags, and a name match alone is not proof.
