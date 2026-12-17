# Deal journeys

As of 2026-12-01. 1372 deals: 355 won, 944 lost, 73 open.
Closed deals counted: closed 2025-10-01 to 2026-09-30 (the 4 full quarters before 2026-Q4, as the pipeline forecast counts them; a run can count every closed deal instead). 240 closed outside it are left out.
Every rate shows n and a 95% Wilson interval; under 30 deals it says "small sample". Everything here is association, not cause.

## Findings

- Type Expansion converts 83% (77%-88%, n=184) at Proposal vs 53% (48%-57%, n=512) for all others; higher than the rest (p=0, Bonferroni over 26 comparisons).
- Type New business converts 49% (43%-54%, n=356) at Proposal vs 73% (68%-78%, n=340) for all others; lower than the rest (p=0, Bonferroni over 26 comparisons).
- In the first 30 days, deals with 4+ contacts engaged won 45% (39%-52%, n=240) vs 27% (21%-34%, n=188) with 1. It holds inside each deal type too. Association, not cause.
- 7 open deals look stalled: 4 past the won-deal P75 in their stage, 3 in a long silence.
- Not a finding: win rates by communications differ when counted over the deal's full life and per week the deal was open, but not in its first 30 days. Those numbers move with how long a deal stays open; on an equal window the gap disappears.
- Not a finding: win rates by meetings differ when counted over the deal's full life, but not in its first 30 days. Those numbers move with how long a deal stays open; on an equal window the gap disappears.
- Not a finding: win rates by touchpoints differ when counted over the deal's full life and per week the deal was open, but not in its first 30 days. Those numbers move with how long a deal stays open; on an equal window the gap disappears.
- Not a finding: type Renewal at Solution looks like high conversion only because most of those deals skip the stage, and a skipped stage counts as passed (see skipped stages).
- Too few deals to judge type: Partner at Proposal (under 30 deals).

## Data

- opportunities: 1612 rows; reads account_id as account, amount as amount, close_date as close, created_date as created, opportunity_id as id, owner as owner, segment as segment, stage as stage, status as status, type as type.
- stage_history: 6765 rows; reads entered_date as entered, opportunity_id as id, stage as stage.
- activities: 18837 rows; reads account_id as account, contact_id as contact, date as date, direction as direction, opportunity_id as id, type as type.
- contact_roles: 2936 rows; reads contact_id as contact, opportunity_id as id, role as role.
- usage: 1396 rows; reads account_id as account, count as count, date as date, event as event.
- Stage order (inferred from stage history): Discovery > Qualified > Solution > Proposal > Negotiation. Check it: a wrong order changes every stage number.
- account-only activity attached to the one deal open on that date (kept): 550
- account-only activity with no single open deal on that date: 173
- activity after the deal closed: 530
- 1 cell(s) read like an instruction to an AI; they are data and were not followed: opportunities row 5 (account_id).

## How deals move

Scope: deals closed 2025-10-01 to 2026-09-30 and deals open on 2026-12-01, with stage history.

Each deal's stage path from Start to its end (Won, Lost, or Open at the as-of date), consecutive repeats counted once. Share = share of moves out of the 'from' stage. Full matrix: `transitions.csv`.

| From | To | Kind | Moves | Share |
|---|---|---|---|---|
| Discovery | Qualified | forward | 1118 | 82% |
| Discovery | Lost | end | 254 | 18% |
| Qualified | Solution | forward | 795 | 71% |
| Qualified | Proposal | skip | 110 | 10% |
| Qualified | Lost | end | 199 | 18% |
| Qualified | Open | end | 14 | 1% |
| Solution | Proposal | forward | 664 | 80% |
| Solution | Lost | end | 150 | 18% |
| Solution | Open | end | 16 | 2% |
| Proposal | Solution | back | 35 | 4% |
| Proposal | Negotiation | forward | 432 | 56% |
| Proposal | Lost | end | 274 | 35% |
| Proposal | Open | end | 33 | 4% |
| Negotiation | Won | end | 355 | 82% |
| Negotiation | Lost | end | 67 | 16% |
| Negotiation | Open | end | 10 | 2% |

**Where deals die** (the last stage before a loss):

| Stage | Lost here | Share of losses | Died there, of closed deals that entered it |
|---|---|---|---|
| Discovery | 254 | 27% | 20% (17%-22%, n=1299) |
| Qualified | 199 | 21% | 19% (17%-22%, n=1045) |
| Solution | 150 | 16% | 20% (17%-23%, n=748) |
| Proposal | 274 | 29% | 39% (36%-43%, n=696) |
| Negotiation | 67 | 7% | 16% (13%-20%, n=422) |

**Loops** (dropped back a stage and returned): Proposal -> Solution -> Proposal: 35 deals (33 won, 2 lost, 0 open).

**Skipped stages**: Solution: 110 deals (44 won, 58 lost, 8 open).

## Stage conversion

Scope: deals closed 2025-10-01 to 2026-09-30, with stage history (open deals are left out).

Closed deals with stage history. Reached = entered the stage or any later one; advanced = reached the next stage. The pipeline report counts stage conversion the same way. Each group is tested against all other deals at each stage (two-proportion test, Bonferroni over 26 comparisons where both sides have 30+ deals).

| Group | Stage | Reached | Advanced | Conversion | Verdict |
|---|---|---|---|---|---|
| All | Discovery | 1299 | 1045 | 80% (78%-83%, n=1299) |  |
| All | Qualified | 1045 | 846 | 81% (78%-83%, n=1045) |  |
| All | Solution | 846 | 696 | 82% (80%-85%, n=846) |  |
| All | Proposal | 696 | 422 | 61% (57%-64%, n=696) |  |
| type: Expansion | Discovery | 340 | 286 | 84% (80%-88%, n=340) | no clear difference |
| type: Expansion | Qualified | 286 | 231 | 81% (76%-85%, n=286) | no clear difference |
| type: Expansion | Solution | 231 | 184 | 80% (74%-84%, n=231) | no clear difference |
| type: Expansion | Proposal | 184 | 153 | 83% (77%-88%, n=184) | higher than the rest |
| type: New business | Discovery | 714 | 563 | 79% (76%-82%, n=714) | no clear difference |
| type: New business | Qualified | 563 | 448 | 80% (76%-83%, n=563) | no clear difference |
| type: New business | Solution | 448 | 356 | 79% (75%-83%, n=448) | no clear difference |
| type: New business | Proposal | 356 | 173 | 49% (43%-54%, n=356) | lower than the rest |
| type: Partner | Discovery | 45 | 38 | 84% (71%-92%, n=45) | no clear difference |
| type: Partner | Qualified | 38 | 36 | 95% (83%-99%, n=38) | no clear difference |
| type: Partner | Solution | 36 | 28 | 78% (62%-88%, n=36) | no clear difference |
| type: Partner | Proposal | 28 | 28 | 100% (88%-100%, n=28); small sample | small sample |
| type: Renewal | Discovery | 200 | 158 | 79% (73%-84%, n=200) | no clear difference |
| type: Renewal | Qualified | 158 | 131 | 83% (76%-88%, n=158) | no clear difference |
| type: Renewal | Solution | 131 | 128 | 98% (93%-99%, n=131) | mostly skipped |
| type: Renewal | Proposal | 128 | 68 | 53% (45%-62%, n=128) | no clear difference |
| segment: Enterprise | Discovery | 278 | 223 | 80% (75%-84%, n=278) | no clear difference |
| segment: Enterprise | Qualified | 223 | 168 | 75% (69%-81%, n=223) | no clear difference |
| segment: Enterprise | Solution | 168 | 139 | 83% (76%-88%, n=168) | no clear difference |
| segment: Enterprise | Proposal | 139 | 76 | 55% (46%-63%, n=139) | no clear difference |
| segment: Mid-market | Discovery | 492 | 394 | 80% (76%-83%, n=492) | no clear difference |
| segment: Mid-market | Qualified | 394 | 323 | 82% (78%-85%, n=394) | no clear difference |
| segment: Mid-market | Solution | 323 | 271 | 84% (80%-88%, n=323) | no clear difference |
| segment: Mid-market | Proposal | 271 | 161 | 59% (53%-65%, n=271) | no clear difference |
| segment: SMB | Discovery | 529 | 428 | 81% (77%-84%, n=529) | no clear difference |
| segment: SMB | Qualified | 428 | 355 | 83% (79%-86%, n=428) | no clear difference |
| segment: SMB | Solution | 355 | 286 | 81% (76%-84%, n=355) | no clear difference |
| segment: SMB | Proposal | 286 | 185 | 65% (59%-70%, n=286) | no clear difference |

## Engagement and outcome

Scope: deals closed 2025-10-01 to 2026-09-30; the early window keeps only those still open on day 30.

Equal early window: the first 30 days of each closed deal that was still open on day 30 (839 deals; 460 closed sooner and are left out). Activity after the close date is never counted. Only this window can give a finding: over the full deal life, deals that stay open longer collect more of everything, so full-life and per-week numbers are shown for contrast only. Association, not cause. Bands with n under 30 are not judged. Contacts engaged: attended a meeting or replied (inbound); a contact we only emailed or called is touched, not engaged.

| Variable | Basis | Band | Win rate | Verdict |
|---|---|---|---|---|
| contacts engaged | early window | 1 | 27% (21%-34%, n=188) | differs |
| contacts engaged | early window | 2-3 | 47% (43%-52%, n=411) | differs |
| contacts engaged | early window | 4+ | 45% (39%-52%, n=240) | differs |
| communications | early window | 4-7 | 43% (38%-48%, n=364) | no clear difference |
| communications | early window | 8 | 45% (38%-52%, n=199) | no clear difference |
| communications | early window | 9+ | 40% (35%-46%, n=276) | no clear difference |
| meetings | early window | 0-1 | 43% (38%-49%, n=333) | no clear difference |
| meetings | early window | 2 | 46% (41%-52%, n=278) | no clear difference |
| meetings | early window | 3+ | 36% (30%-42%, n=228) | no clear difference |
| touchpoints | early window | 4-8 | 43% (38%-48%, n=441) | no clear difference |
| touchpoints | early window | 9 | 46% (39%-54%, n=158) | no clear difference |
| touchpoints | early window | 10+ | 39% (33%-45%, n=240) | no clear difference |
| contacts engaged | full life | 1 | 13% (10%-16%, n=398) | differs |
| contacts engaged | full life | 2-3 | 32% (28%-36%, n=613) | differs |
| contacts engaged | full life | 4+ | 38% (32%-44%, n=288) | differs |
| communications | full life | 1-7 | 3% (2%-5%, n=482) | differs |
| communications | full life | 8-12 | 33% (29%-38%, n=388) | differs |
| communications | full life | 13+ | 49% (45%-54%, n=429) | differs |
| meetings | full life | 0-1 | 10% (8%-13%, n=479) | differs |
| meetings | full life | 2-3 | 31% (27%-36%, n=444) | differs |
| meetings | full life | 4+ | 45% (40%-50%, n=376) | differs |
| touchpoints | full life | 1-7 | 2% (1%-3%, n=447) | differs |
| touchpoints | full life | 8-14 | 34% (29%-38%, n=464) | differs |
| touchpoints | full life | 15+ | 49% (45%-54%, n=388) | differs |
| communications | per week | 0.8-1.5 | 35% (31%-39%, n=479) | differs |
| communications | per week | 1.6-1.8 | 29% (24%-33%, n=391) | differs |
| communications | per week | 1.9+ | 18% (15%-22%, n=429) | differs |
| touchpoints | per week | 0.8-1.6 | 33% (29%-38%, n=459) | differs |
| touchpoints | per week | 1.7-2 | 29% (25%-33%, n=479) | differs |
| touchpoints | per week | 2.1+ | 18% (14%-22%, n=361) | differs |

Won vs lost medians:

| Variable | Basis | Won | Lost |
|---|---|---|---|
| contacts engaged | early window | 3 (n=355) | 2 (n=484) |
| communications | early window | 8 (n=355) | 8 (n=484) |
| meetings | early window | 2 (n=355) | 2 (n=484) |
| touchpoints | early window | 8 (n=355) | 8 (n=484) |
| contacts engaged | full life | 3 (n=355) | 2 (n=944) |
| communications | full life | 14 (n=355) | 8 (n=944) |
| meetings | full life | 3 (n=355) | 2 (n=944) |
| touchpoints | full life | 15 (n=355) | 8 (n=944) |
| communications | per week | 1.6 (n=355) | 1.8 (n=944) |
| touchpoints | per week | 1.7 (n=355) | 1.9 (n=944) |
| contacts with roles | whole deal (roles carry no dates) | 2 (n=355) | 2 (n=944) |

Timing, closed deals (medians, won / lost): longest silence 13 / 9 days; days between stage changes 11.5 / 11.5; last communication to stage change 2.5 / 2. Per deal: `deal_engagement.csv`.

## Decision-makers and single-threaded deals

Scope: open deals at a late stage at the as-of date; the decision-maker rate over deals in scope that reached stage 2. Engaged: attended a meeting or replied (inbound); a contact we only emailed or called is touched, not engaged.

- 38 of 59 open late-stage deals are single-threaded (one engaged contact or fewer, or no engaged decision-maker): OPP-0102, OPP-0245, OPP-0254, OPP-0295, OPP-0327, OPP-0359, OPP-0383, OPP-0432, OPP-0503, OPP-0528 and more (see the deal engagement file). Ask who signs and when they last met us or replied.
- A decision-maker was engaged by the end of stage 2 on 35% of 999 deals that reached it. Closed deals won 41% (36%-46%, n=326) with one and 33% (29%-36%, n=606) without. Association, not cause.

## Won vs lost paths, same early window

Scope: deals closed 2025-10-01 to 2026-09-30 with 4+ stage entries.

Each closed deal's first 3 stage entries (355 won, 296 lost). Only deals with 4+ entries count, so the stage a deal closed from never enters the window; 648 shorter paths are left out. Associated with winning, not proof.

| Move | Won | Lost | Difference |
|---|---|---|---|
| Qualified -> Proposal (skip) | 12% (9%-16%, n=355) | 4% (3%-7%, n=296) | +8% |
| Qualified -> Solution | 88% (84%-91%, n=355) | 96% (93%-97%, n=296) | -8% |

1 move with no difference between won and lost (under half a percentage point) is left out; all of them are in `path_diff.csv`.

Read skips with care (Qualified -> Proposal): a deal that skips a stage needs to get further to have 4 entries, so the skippers left in the comparison are the ones that went on. That favours won deals by construction.

## Stalled open deals

Scope: deals open on 2026-12-01; the benchmarks come from won deals among deals closed 2025-10-01 to 2026-09-30.

An open deal is stalled when its days in the current stage pass the won-deal P75 for that stage and deal type (stage alone when the type has fewer than 10 won visits), or when it has had no communication for longer than 17 days (P75 of won deals' longest silence). Age alone is not a stall. 7 of 73 open deals flagged; they are in `stalled_open_deals.csv`.

| Deal | Type | Stage | Days in stage | Days quiet | Why |
|---|---|---|---|---|---|
| OPP-0102 | Expansion | Proposal | 5 | 21 | no communication for 21 days (threshold 17) |
| OPP-9001 | Expansion | Proposal | 120 | 4 | 120 days in Proposal, won-deal P75 is 12 (Proposal, Expansion) |
| OPP-0700 | New business | Qualified | 19 | 1 | 19 days in Qualified, won-deal P75 is 17 (Qualified, New business) |
| OPP-9002 | New business | Qualified | 8 | 70 | no communication for 70 days (threshold 17) |
| OPP-0936 | New business | Proposal | 8 | 18 | no communication for 18 days (threshold 17) |
| OPP-1372 | New business | Negotiation | 20 | 1 | 20 days in Negotiation, won-deal P75 is 19 (Negotiation, New business) |
| OPP-0908 | Expansion | Solution | 16 | 6 | 16 days in Solution, won-deal P75 is 15 (Solution, Expansion) |

## Deal journeys

Scope: deals closed 2025-10-01 to 2026-09-30 and deals open on 2026-12-01. `timeline_deals.csv` keeps every deal up to the as-of date and marks the ones in this scope (in_closed_window).

Each deal measured on its own, from its opening to its close, so a lost first deal and a later won deal on one account read as two journeys. First touch = the first touchpoint linked to that deal (an activity carrying its opportunity ID). Medians, with n. Per deal: `timeline_deals.csv`.

| Type | Outcome | Deals | Median days created to close | Median days first touch to close |
|---|---|---|---|---|
| Expansion | won | 139 | 51 | 48 (n=139) |
| Expansion | lost | 201 | 22 | 20 (n=201) |
| Expansion | open | 8 | still open: median 29 days so far | - |
| New business | won | 137 | 87 | 85 (n=137) |
| New business | lost | 577 | 39 | 34 (n=577) |
| New business | open | 52 | still open: median 41.5 days so far | - |
| Partner | won | 26 | 78 | 75.5 (n=26) |
| Partner | lost | 19 | 36 | 27 (n=19) |
| Partner | open | 5 | still open: median 38 days so far | - |
| Renewal | won | 53 | 41 | 39 (n=53) |
| Renewal | lost | 147 | 24 | 22 (n=147) |
| Renewal | open | 8 | still open: median 28 days so far | - |

## Account timelines

Scope: every deal up to the as-of date (2026-12-01), whenever it closed, and every touch up to then. The milestone counts here are not limited to the closed window the other sections use.

Every touchpoint, product-usage week and deal update on one time axis per account: 27,007 touchpoints across 968 accounts (8,850 email, 6,774 deal update, 4,345 phone, 4,244 meeting, 1,398 event, 1,396 product usage). Accounts reaching each milestone: 966 first touch, 12 first reply, 967 deal opened, 190 new business won, 707 first deal lost and no new business won, 132 expansion won, 61 renewal won. Unlike the engagement numbers, a timeline keeps touches before a deal opens and after it closes. All of it is in `timeline_touchpoints.csv` and `timeline_milestones.csv`, with one row per deal in `timeline_deals.csv`. Each drawn account's first line dates its milestones; under it, its deals in order, each with its own days from opening to close. The drawing marks each deal's span on its Deals lane.

Drawn (the richest journeys, unless accounts were named for this run):

- ACC-Story-Halvard: first touch 2023-08-07, first reply 2023-08-13, deal opened 2023-09-10 (OPP-9501), closed won 2023-11-21, expansion 2024-05-29 (OPP-9502), renewal 2024-11-20 (OPP-9503). 247 touchpoints (32 email, 18 phone, 26 meeting, 157 product usage, 14 deal update). [Timeline](timelines/ACC-Story-Halvard.svg)
  - OPP-9501 (New business): opened 2023-09-10, closed won 2023-11-21 after 72 days.
  - OPP-9502 (Expansion): opened 2024-04-19, closed won 2024-05-29 after 40 days.
  - OPP-9503 (Renewal): opened 2024-10-06, closed won 2024-11-20 after 45 days.
- ACC-Story-Ornelle: first touch 2023-10-02, first reply 2023-10-13, deal opened 2023-11-23 (OPP-9511), closed won 2024-02-26, expansion 2024-10-23 (OPP-9512), renewal 2025-02-25 (OPP-9513). 240 touchpoints (32 email, 27 phone, 23 meeting, 144 product usage, 14 deal update). [Timeline](timelines/ACC-Story-Ornelle.svg)
  - OPP-9511 (New business): opened 2023-11-23, closed won 2024-02-26 after 95 days.
  - OPP-9512 (Expansion): opened 2024-09-13, closed won 2024-10-23 after 40 days.
  - OPP-9513 (Renewal): opened 2025-01-11, closed won 2025-02-25 after 45 days.
- ACC-Story-Quillan: first touch 2024-01-15, first reply 2024-01-18, deal opened 2024-02-05 (OPP-9521), closed won 2024-03-24, expansion 2024-08-21 (OPP-9522), renewal 2025-03-24 (OPP-9523). 216 touchpoints (19 email, 20 phone, 23 meeting, 140 product usage, 14 deal update). [Timeline](timelines/ACC-Story-Quillan.svg)
  - OPP-9521 (New business): opened 2024-02-05, closed won 2024-03-24 after 48 days.
  - OPP-9522 (Expansion): opened 2024-07-12, closed won 2024-08-21 after 40 days.
  - OPP-9523 (Renewal): opened 2025-02-07, closed won 2025-03-24 after 45 days.

Read-only: nothing in the CRM was changed. Questions for the deal review, not verdicts on the deals.
