# Stage conversion: full workflow

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every workflow step, the sample-data command, the closed-deal window and how to read each report section critically, moved verbatim from SKILL.md.

## Workflow

1. **Prep** as above, and confirm the guesses.
2. **Run:**
   ```bash
   python3 scripts/deal_journeys.py --opportunities opps.csv --stage-history stage_history.csv \
     --activities activities.csv --contact-roles contact_roles.csv [--config config.json] \
     [--as-of YYYY-MM-DD] --out deal-journeys/
   ```
   On the pack's sample data (from the pack root):
   ```bash
   python3 skills/revops-stage-conversion/scripts/deal_journeys.py \
     --opportunities sample-data/deal-journeys/opportunities.csv \
     --stage-history sample-data/deal-journeys/stage_history.csv \
     --activities sample-data/deal-journeys/activities.csv \
     --contact-roles sample-data/deal-journeys/contact_roles.csv \
     --usage sample-data/deal-journeys/usage.csv --as-of 2026-12-01 --out examples/deal-journeys
   ```
   Everything is rebuilt as it stood on the as-of date (default: the latest event in the files). Closed
   deals count by default only when they closed in the 4 full quarters before the as-of quarter, the same
   window as `revops-pipeline-health-forecast`, so both give the same stage conversion on the same export. The
   report states the window on its first lines. Add `--closed-window all` (or config `closed_window: "all"`)
   to count every closed deal; `closed_from` / `closed_to` set it by date.
3. **Read the report critically before writing anything:**
   - Data: dropped rows (activity or stage entries after close, account-only activity with no single open
     deal, unknown deals), statuses read as open, the date order read for each file, and the stage order. A wrong order corrupts every stage number.
   - Transitions: share of moves out of each stage, including to Won, Lost and Open. "Where deals die" is
     the last stage before a loss. Loops are drops back a stage and a return; skips jump over stages.
   - Conversion: reached = entered the stage or any later one (the same definition as
     `revops-pipeline-health-forecast`, which a test pins). Each type and segment is tested against all other
     deals per stage; only "higher/lower than the rest" is a finding. "Mostly skipped" means the rate
     comes from skipping (the report says "looks like high conversion" only when it is above the others), and "small sample" is never a finding.
     That table picks deals by close date; quote the entry cohort (deals that entered the stage in the window,
     open ones included, followed to today) as the stage conversion, by count and by value. A row marked
     still maturing has too many deals still open at the stage: its rate is a floor.
   - Stakeholders: engaged contacts (met or replied) per open deal by current stage and deal type. Without
     activities it falls back to contacts with roles and says it runs high.
   - Exclusions: Duplicate, junk, spam and invalid records, and Unqualified or Disqualified ones, are left out
     as not deals: neither wins nor losses, the same rule as `revops-pipeline-health-forecast` (a parity test pins
     it). With an acceptance stage set, a deal disqualified after reaching it counts as lost. The Data section
     counts both.
   - Engagement: only the early-window comparison (first 30 days, deals still open on day 30) can give a
     finding. With more than one deal type it must also hold inside the types (a Mantel-Haenszel test across
     types). Expansion deals have fewer contacts and win more often, so a pooled gap can be type mix; the
     report then says "Not a finding: explained by deal-type mix", and that variable's verdict on every basis
     reads `explained by deal-type mix`, not `differs`. Repeat that, don't act on the pooled gap. Full-life and per-week rows are shown for contrast: they move with deal length. When they
     differ and the window doesn't, the report says "Not a finding"; repeat that, don't promote it. Say
     "association, not cause" with every engagement result.
   - Paths: the first 3 stage entries of won and lost deals with 4+ entries. Skip moves are marked; read
     them with care.
   - Single-threaded: open deals at a late stage with one engaged contact or fewer, or no engaged
     decision-maker (needs contact roles). The early decision-maker rate is the share of deals that reached
     stage 2 with a decision-maker engaged before stage 3, with win rates with and without one. Engaged
     means the contact attended a meeting or replied (inbound), as the wiki counts stakeholders; one we only
     emailed or called is "touched" (`contacts_touched`). If the export gives a
     direction for half of its emails and calls or fewer, any activity counts and the report says it can run high.
     If it gives most directions but hardly any replies, meetings count and the deals a reply could change are
     listed as not assessed, as are deals whose emails and calls have no direction. Activity types the script
     doesn't know are listed: ask whether they are meetings and add them to `comm_types`.
   - Cycle length: the Deal journeys table gives won and lost apart by type from the created date. With an
     acceptance stage set, a line under it gives the same from first entry to that stage or a later one; deals with no
     such entry are left out and counted.
   - Stalls: days in stage past the won-deal P75 for that stage and type, or no communication for longer
     than the won deals' P75 longest silence. Age alone is not a stall.
   - Account timelines: one lane per channel (email, phone, meeting, event, note, product usage, deal
     update, other) and a vertical line per milestone: first touch, first reply (the first inbound touch
     after an outbound first touch), deal opened, closed won or lost (the first new-business deal), and
     every expansion and renewal won. Unlike the engagement numbers, a timeline keeps touches before a
     deal opens and after it closes. The three richest journeys are drawn by default;
     `--timeline-account ID` (repeatable) picks accounts, `--timeline-accounts N` sets how many.
     Check the lane each activity type landed in (the report counts them): an unknown type goes to Other.
     A timeline can span several deals (a lost first deal, then a later win). Under each drawn account the
     report lists its deals with their own days from opening to close, and the SVG has a Deals lane with
     one bar per deal. Quote a cycle length from those, never from milestones of two different deals.
   - Deal journeys: cycle length per deal type and outcome (medians with n), each deal on its own.
   - Scope: each section says under its heading which deals it reads. The closed-window sections and the
     timelines (every deal up to as-of) count different populations; don't compare their counts.
4. **Write the deliverables** from the report and CSVs.
