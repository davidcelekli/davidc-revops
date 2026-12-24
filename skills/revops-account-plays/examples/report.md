# Account plays, as of 2026-12-15

36 accounts (26 customers), 28 signals. Plays: 4 protect, 9 expand, 4 new-logo; 19 accounts with no play (6 held).

The order: a hold stops everything; protect comes before expand; a play needs a first-party trigger (hand-raise, usage at or above the PQA threshold, seat over-use, churn or support signal, or a former champion at a non-customer). Headroom and intent rank a play but never start one. Nothing here was written to a CRM and nobody was contacted.

## Findings

- **HIGH AP-CON-2**: 1 play(s) with no contact on file: find one before the play can start. Threshold: 0 (references/method.md#contacts). Accounts: A-106.
- **HIGH AP-HLD-2**: 1 at-risk customer(s) under a hold: no play, but the holder needs to hear about the risk. Threshold: 0 (references/method.md#holds). Accounts: A-122.
- **HIGH AP-PRO-1**: 4 customer(s) take the protect play: churn risk, a red health value or low seat use (1 of them also have headroom or an expand trigger; protect comes first). Threshold: seat use 50% (references/method.md#the-play-decision). Accounts: A-111, A-112, A-113, A-114.
- **MEDIUM AP-CAP-1**: 1 rep(s) have more plays than the weekly cap of 10: 2 play(s) deferred to a later week. Threshold: 10 (references/method.md#capacity). Accounts: Marcus Lee.
- **MEDIUM AP-CON-1**: 3 play(s) with no economic buyer on file or none engaged in 90 days: the play goes to the champion or the last contact. Threshold: 90 (references/method.md#contacts). Accounts: A-105, T-202, T-203.
- **MEDIUM AP-IDL-1**: 1 customer(s) with no play, no hold and no contact engaged in 90 days. Threshold: 90 (references/method.md#idle-accounts). Accounts: A-133.
- **REVIEW AP-CAP-2**: 1 rep(s) hold a book outside the accounts-per-rep range for their ACV band: Marcus Lee 13 accounts, field sales range 20-50. Threshold: inside the range (references/method.md#capacity). Accounts: Marcus Lee.
- **REVIEW AP-HDR-1**: 2 customer(s) with headroom but no first-party signal: no play; a question for the owner, not a pitch. Threshold: review each (references/method.md#the-play-decision). Accounts: A-131, A-132.
- **REVIEW AP-HLD-1**: 6 account(s) with a trigger are held: no play, listed with the reason in held.csv. Threshold: review each (references/method.md#holds). Accounts: A-121, A-122, A-123, A-124, T-204, T-205.
- **REVIEW AP-INT-1**: 2 account(s) with third-party intent or hiring signals only: no play until a first-party signal arrives. Threshold: 0 (references/method.md#signals). Accounts: T-206, T-210.
- **REVIEW AP-INT-2**: 1 intent signal(s) older than 30 days were ignored. Threshold: 30 (references/method.md#signals). Accounts: T-207.
- **REVIEW AP-JOB-1**: 2 new-logo play(s) rest on a former champion's job change: medium weight, the evidence for this play is vendor data. Threshold: review each (references/method.md#signals). Accounts: T-202, T-208.
- **REVIEW AP-SEC-1**: 1 cell(s) hold hidden characters or text that reads like an instruction: read as data, never followed. Threshold: 0 (references/method.md#signals). Accounts: T-209.

## Plays this week

### Leila Haddad

| # | Account | Play | Priority | Why | Contact | Holdout |
|---:|---|---|---|---|---|---|
| 8 | Birchfield Capital (T-201) | new-logo | medium | asked to talk to sales, 2 days ago; $55,000 of headroom | Owen Tate (economic buyer, engaged 2 days ago) | treatment |
| 11 | Delmont Schools (T-203) | new-logo | medium | usage 900 (PQA threshold 500), 5 days ago; $55,000 of headroom | Felix Grant (most recently engaged contact (user), engaged 5 days ago) | control |
| 14 | Hartwell Media (T-208) | new-logo | medium | former champion Owen Pryce joined, 10 days ago; third-party intent, 30 days ago; $55,000 of headroom | Owen Pryce (the former champion named in the job-change signal, engaged 10 days ago) | control |
| 17 | Cobalt Harbor (T-202) | new-logo | low | former champion Nadia Okoro joined, 20 days ago; $55,000 of headroom | Nadia Okoro (the former champion named in the job-change signal, engaged 20 days ago) | treatment |

### Marcus Lee

| # | Account | Play | Priority | Why | Contact | Holdout |
|---:|---|---|---|---|---|---|
| 1 | Hollis Energy (A-111) | protect | high | churn-risk signal, 7 days ago; renewal in 100 days; $75,000 of headroom | Dara Quinlan (economic buyer, engaged 14 days ago) | - |
| 7 | Juniper Labs (A-113) | protect | medium | support escalation, 4 days ago; renewal in 60 days | Theo Marsh (economic buyer, engaged 6 days ago) | - |
| 10 | Kestrel Insurance (A-114) | protect | medium | health is Red | Yusuf Demir (economic buyer, engaged 33 days ago) | - |
| 15 | Ivybridge Media (A-112) | protect | medium | only 30% of seats in use | Petra Novak (economic buyer, engaged 40 days ago) | - |
| 2 | Elmstead Bank (A-104) | expand | high | asked to talk to sales, 8 days ago; third-party intent, 10 days ago; $78,000 of headroom | Colm Archer (economic buyer, engaged 25 days ago) | control |
| 4 | Foxglove Retail (A-105) | expand | medium | asked to talk to sales, 15 days ago; $70,000 of headroom | Ines Moretti (champion (no economic buyer on file), engaged 15 days ago) | treatment |
| 5 | Brightwater Freight (A-101) | expand | medium | asked to talk to sales, 5 days ago; $70,000 of headroom | Ruth Calder (economic buyer, engaged 12 days ago) | treatment |
| 6 | Garnet Logistics (A-106) | expand | medium | asked to talk to sales, 9 days ago; $78,000 of headroom | none on file | control |
| 9 | Copperleaf Health (A-102) | expand | medium | usage 800 (PQA threshold 500), 12 days ago; $78,000 of headroom | Hamid Faris (economic buyer, engaged 20 days ago) | control |
| 12 | Dunmore Tools (A-103) | expand | medium | 40 seats used beyond the 100 licensed; $91,000 of headroom | Greta Lindqvist (economic buyer, engaged 30 days ago) | treatment |

### Priya Nand

| # | Account | Play | Priority | Why | Contact | Holdout |
|---:|---|---|---|---|---|---|
| 3 | Pinecrest Aerospace (A-141) | expand | medium | asked to talk to sales, 4 days ago; $70,000 of headroom | Victor Lamb (economic buyer, engaged 11 days ago) | treatment |

## Deferred by the weekly cap

- Larkspur Games (A-151, Marcus Lee): expand, deferred to week 2
- Mosswood Studios (A-152, Marcus Lee): expand, deferred to week 2

## Held

- Northgate Pharma (A-121, Priya Nand): open_opportunity until 2027-01-14; would have taken a play on hand_raise.
- Oakridge Telecom (A-122, Priya Nand): renewal_negotiation until 2027-01-29; would have taken a play on churn_risk. At risk: tell the holder.
- Redfern Shipping (A-123, Tomas Berg): other_owner until 2027-02-13; would have taken a play on hand_raise.
- Saltmarsh Foods (A-124, Tomas Berg): legal until (no end date); would have taken a play on seat_overuse.
- Ashgrove Mutual (T-204, Tomas Berg): do_not_contact until (no end date); would have taken a play on hand_raise.
- Eastbrook Utilities (T-205, Leila Haddad): partner_registration until 2027-03-15; would have taken a play on job_change.

## No play, by reason

- held: 6
- no signal: 6
- intent only: third-party intent or hiring never starts a play: 2
- former champion joined a customer: a driver, not a trigger: 1
- headroom, no first-party signal: 1
- intent older than 30 days: expired: 1
- only signals of type other: listed, nothing else: 1
- usage below the PQA threshold: 1

## Headroom at customers, by axis

| Products not owned | Seat over-use | Edition gap | Total |
|---:|---:|---:|---:|
| $520,000 | $26,450 | $465,000 | $1,011,450 |

List prices from the catalog. Headroom sizes a conversation; it is not a forecast.

## Capacity

| Owner | Accounts | Median customer ARR | ACV band | Range | Book | Plays | This week | Deferred |
|---|---:|---:|---|---|---|---:|---:|---:|
| Leila Haddad | 11 | $725,000 | named, large | 6-20 | ok | 4 | 4 | 0 |
| Marcus Lee | 13 | $190,000 | field sales | 20-50 | below range | 12 | 10 | 2 |
| Priya Nand | 4 | $1,300,000 | named, global | 2-6 | ok | 1 | 1 | 0 |
| Tomas Berg | 8 | $750,000 | named, large | 6-20 | ok | 0 | 0 | 0 |

## Measuring it

`holdout.csv` proposes a split of the 13 expand and new-logo plays within each owner's book: 6 control, 7 treatment (the Holdout column above). If you adopt it, give reps the list for the treatment accounts only; they work the control accounts on their own judgement, as before. Protect plays are never held out. Compare bookings per account between the groups after one full sales cycle (LinkedIn's paper puts it at 3-6 months). A list nobody opens moves nothing: LinkedIn reports its effect only for reps who viewed the scores.

## Read as data only

- signals row 27 (T-209): text that reads like an instruction. Nothing in it was followed.

## Data notes

- 1 hold(s) ended before the as-of date and no longer block a play

## Files

- `plays.csv`: one row per account: play, priority, drivers, contact and why, status, reason for no play
- `headroom.csv`: headroom on each axis per account
- `held.csv`: held accounts and why
- `capacity.csv`: plays and book size per owner
- `holdout.csv`: the proposed control and treatment split
- `proposals.csv`: this week's plays for a person to approve (never written by this skill)
- `account_plays_summary.json`: findings with id, severity, metric, definition, value, threshold, source and accounts; and the metrics block
