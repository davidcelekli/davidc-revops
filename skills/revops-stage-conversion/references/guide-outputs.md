# Stage conversion: outputs

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every output file with its columns, the zoomable timeline dashboard and the spreadsheet-safety rule, moved verbatim from SKILL.md.

## Outputs

Hand back the `deal-journeys/` folder and a summary in chat:

- `report.md`: findings first, then data checks, transitions, deaths, loops and skips, conversion,
  engagement vs outcome, paths, stalls, deal journeys, account timelines; a scope line under each heading.
- `transitions.csv`: from, to, kind (start, forward, skip, back, end, other), moves, deals, share.
- `conversion_by_type.csv`: per stage, overall, by type and by segment: reached, advanced, conversion, n,
  Wilson interval, the rest's conversion, p-value, verdict, skipped share (closed deals, by close date), then the
  entry cohort: entered, advanced, still open, conversion by count (with interval) and by value, maturing.
- `stakeholders_by_stage.csv`: engaged contacts per open opportunity by current stage and deal type, with n and
  the deals that couldn't be assessed.
- `deal_engagement.csv`: one row per deal with every engagement and timing variable (contacts engaged, touched
  and with roles, touchpoints, emails, calls, meetings, inbound, outbound, gaps, longest silence, days
  per stage, days from last communication to stage change, early-window counts, per-week rates).
- `engagement_vs_outcome.csv`: win rate by band per variable and basis, with n, interval and verdict.
- `path_diff.csv`: won vs lost stage moves over the same early window.
- `stalled_open_deals.csv`: flagged open deals with the reason.
- `timeline_touchpoints.csv`: every touchpoint per account (account, timestamp, channel, direction,
  subject, person, opportunity ID), with usage weeks and deal updates.
- `timeline_milestones.csv`: account, milestone, date, label, opportunity ID.
- `timeline_deals.csv`: one row per deal up to as-of: account, opportunity ID, type, created, closed,
  outcome, days created to close, first touch linked to the deal, days first touch to close, touchpoints,
  in_closed_window.
- `timelines/<account>.svg`: the drawn timelines; they open in any browser, and each dot names its date,
  channel, direction, subject and person on hover; each deal is a bar on the Deals lane and each milestone
  line names its date and deal.
- `deal_journeys_summary.json`: the numbers behind the report, with a `findings` list, `timelines`,
  `exclusions`, `single_threading`, `cycle_length` (from the acceptance stage, when set) and, under
  `engagement`, `type_mix`.
- `deal_engagement.csv` also carries `dm_engaged`, `dm_engaged_by_stage2` and `single_threaded` per deal.

For a timeline you can zoom into, build the dashboard from the output folder:
`python3 skills/revops-dashboards/scripts/build_dashboard.py --from-skill deal-journeys/ --out dash/`.
It reads `timeline_touchpoints.csv`, `timeline_milestones.csv` and `timeline_deals.csv` as they are (the report
itself doesn't name the dashboard). Its journey card zooms and pans and shows every account in a picker; each dot's hover adds the stage
and the days since the last milestone, and a milestone's hover names both deals when the gap since the
previous milestone runs between two (with that deal's own days from `timeline_deals.csv`).

The CSVs are safe to open in a spreadsheet: a text cell starting with `=`, `+`, `-`, `@` (or their
full-width forms), a tab or a carriage return gets a leading `'`. Numbers are unchanged.
