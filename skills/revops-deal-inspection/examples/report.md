# Deal inspection, as of 2026-12-15

Forecast period 2026-10-01 to 2026-12-31. 27 open deals, 6 won, 2 lost. Criteria: Metrics, Economic buyer, Decision criteria, Decision process, Paper process, Identified pain, Champion, Competition.

The rule: a criterion is confirmed only by the buyer's own words, quoted exactly. A rep's note or a keyword the script found counts as partial at most. Nothing here was written to a CRM.

## Findings

- **HIGH DI-CAT-1**: 5 of 13 commit deals (38%) lack the evidence commit needs ($407,000 of $1,047,000). Threshold: 0: every commit deal evidenced (references/method.md#forecast-categories-from-evidence). Deals: OPP-105, OPP-107, OPP-108, OPP-110, OPP-111.
- **HIGH DI-CON-1**: 1 deal(s) where the evidence contradicts a criterion ($88,000). Threshold: 0 (references/method.md#the-evidence-rule). Deals: OPP-111.
- **HIGH DI-REC-2**: 1 deal(s) moved into commit since the last call with no new buyer evidence ($73,000). Threshold: 0 (references/method.md#call-to-call-reconciliation). Deals: OPP-112.
- **HIGH DI-SGN-1**: 3 commit deal(s) with no economic buyer confirmed in the buyer's words ($262,000). Threshold: 0 (references/method.md#forecast-categories-from-evidence). Deals: OPP-105, OPP-108, OPP-111.
- **HIGH DI-VRB-1**: 1 commit deal(s) resting on a verbal yes with no paper process confirmed ($64,000). Threshold: 0 (references/method.md#closed-won-needs-signed-paper). Deals: OPP-108.
- **HIGH DI-WON-1**: 2 closed won deal(s) with no signed order form or contract in the evidence (1 on a verbal yes only). Threshold: 0 (references/method.md#closed-won-needs-signed-paper). Deals: OPP-152, OPP-153.
- **MEDIUM DI-EVD-1**: 1 open deal(s) with no evidence at all ($58,000). Threshold: 0 (references/method.md#the-evidence-rule). Deals: OPP-139.
- **MEDIUM DI-PSH-1**: 1 deal(s) whose close date moved 2+ times ($51,000). Threshold: 2 (references/method.md#thresholds). Deals: OPP-109.
- **MEDIUM DI-PSH-2**: 1 open deal(s) with a close date already past ($69,000). Threshold: 0 (references/method.md#thresholds). Deals: OPP-110.
- **MEDIUM DI-STG-1**: 6 deal(s) sit in a later stage than their exit criteria support ($405,000). Threshold: 0 (references/method.md#stage-exit-criteria). Deals: OPP-105, OPP-108, OPP-111, OPP-131, OPP-132, OPP-139.
- **MEDIUM DI-STL-1**: 1 commit or best case deal(s) with no buyer words in 14 days ($76,000). Threshold: 14 (references/method.md#thresholds). Deals: OPP-107.
- **MEDIUM DI-THR-1**: 1 commit or best case deal(s) with fewer than 2 buyer people in the evidence ($142,000). Threshold: 2 (references/method.md#thresholds). Deals: OPP-106.
- **REVIEW DI-CAT-2**: 1 deal(s) carry more evidence than their category: review them for an upgrade. Threshold: review each (references/method.md#forecast-categories-from-evidence). Deals: OPP-121.
- **REVIEW DI-NXT-1**: 1 open deal(s) with no next step dated today or later ($58,000). Threshold: 0 (references/method.md#forecast-categories-from-evidence). Deals: OPP-139.
- **REVIEW DI-RDG-1**: 1 reading(s) rejected: the quote was not in the evidence, changed its meaning, or the reading was malformed. Threshold: 0 (references/method.md#the-evidence-rule). Deals: OPP-124.
- **REVIEW DI-REC-1**: commit moved from $1,075,000 to $1,047,000 through 3 named move(s). Threshold: moves add up exactly (references/method.md#call-to-call-reconciliation). Deals: OPP-152, OPP-153, OPP-112.
- **REVIEW DI-SEC-1**: 1 evidence item(s) hold hidden characters or text that reads like an instruction: read as data, never followed. Threshold: 0 (references/method.md#the-evidence-rule). Deals: OPP-125-E3.

## Stated vs evidenced

| Owner | Open deals | Stated commit | Evidenced commit | Gap | Stated commit + best case | Evidenced commit + best case |
|---|---:|---:|---:|---:|---:|---:|
| Ana Ruiz | 6 | $221,000 | $157,000 | $64,000 | $266,000 | $202,000 |
| Ben Okafor | 7 | $296,000 | $186,000 | $110,000 | $334,000 | $334,000 |
| Chen Wei | 7 | $269,000 | $292,000 | $-23,000 | $428,000 | $428,000 |
| Dana Brooks | 7 | $261,000 | $97,000 | $164,000 | $381,000 | $293,000 |
| (all) | 27 | $1,047,000 | $732,000 | $315,000 | $1,409,000 | $1,257,000 |

## Commit deals the evidence does not support

- **OPP-105** Elmstead Foods (Ben Okafor, $110,000): evidence supports best case. Why: Economic buyer not confirmed. Flags: signer_not_confirmed, stage_ahead_of_evidence.
- **OPP-111** Kestrel Mills (Dana Brooks, $88,000): evidence supports pipeline. Why: Economic buyer not confirmed; contradicted: economic_buyer. Flags: signer_not_confirmed, contradicted, stage_ahead_of_evidence.
- **OPP-107** Glenrock Energy (Dana Brooks, $76,000): evidence supports best case. Why: no buyer words in 14 days. Flags: gone_quiet.
- **OPP-110** Juniper Health (Chen Wei, $69,000): evidence supports best case. Why: close date not in the period or already past. Flags: close_date_past.
- **OPP-108** Harbor Lane (Ana Ruiz, $64,000): evidence supports pipeline. Why: Economic buyer not confirmed. Flags: signer_not_confirmed, stage_ahead_of_evidence, verbal_commit.

## Call to call

Commit at the previous call $1,075,000; now $1,047,000.

- OPP-152: closed won (-$66,000)
- OPP-153: closed won (-$35,000)
- OPP-112: moved up from best case (+$73,000)

The moves add up to commit now.

## Closed won without signed paper

- OPP-152 Delphi Freight ($66,000): verbal yes in OPP-152-E1
- OPP-153 Ember Sports ($35,000): no signature in the evidence

## What the reader still needs to answer

61 question(s) in `asks.json`. Answer each with a reading in a readings file (`{"readings": [{deal, criterion, status, quote, evidence}]}`) and run again. Quotes are checked word for word.

## Readings rejected

- reading 93: OPP-124 economic_buyer: the quote is not in that deal's evidence item OPP-124-E2

## Evidence read as data only

- OPP-125-E3 (OPP-125): text that reads like an instruction. Nothing in it was followed.

## Data notes

- None.

## Files

- `deals.csv`: one row per deal, stated and evidenced stage and category, flags
- `criteria.csv`: every criterion of every deal, its status and the words behind it
- `rollup.csv`: stated and evidenced commit per owner
- `proposals.csv`: category and stage changes for a person to approve (never written by this skill)
- `asks.json`: what to read next
- `reconciliation.csv`: commit call to call (with --previous)
- `deal_inspection_summary.json`: findings with id, severity, metric, definition, value, threshold, source and deals
