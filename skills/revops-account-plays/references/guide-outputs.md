# Account plays: outputs

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

Every output file and the format of the week's sheet, moved verbatim from SKILL.md.

## Outputs

Hand back the `account-plays/` folder and a summary in chat:

1. **`report.md`**: the findings, this week's plays by rep (with drivers, contact and why), deferred plays, held
   accounts and why, no-play reasons, headroom by axis, capacity per rep and the holdout proposal.
2. **`plays.csv`**: one row per account: rank, play (protect, expand, new-logo, none), priority, points, drivers,
   contact, title, role and why, contact flags, status (this week or deferred), holdout group, headroom, and the
   reason for no play.
3. **`headroom.csv`**: per account, products not owned, seat use, over-use and unused seats, the edition gap, each
   valued separately, and the total.
4. **`held.csv`**: held accounts, the reason, until when, and the play each would have taken.
5. **`capacity.csv`**: per rep, accounts, median customer ARR, ACV band and range, plays this week and deferred.
6. **`holdout.csv`**: the proposed control and treatment split of expand and new-logo plays, within each rep's book.
7. **`proposals.csv`**: this week's plays for a person to approve. Never written to a CRM.
8. **`account_plays_summary.json`**: findings with id, severity, metric, definition, value, threshold, source and
   the accounts behind each; and a `metrics` block.

**The week's sheet**, per rep: at most their weekly cap of plays, protect first, then by priority: the account, the
play, the top drivers in plain words, the contact and why that person, and the first action. Then the held accounts
that carry a risk signal, with who holds them. Close with what repeats across reps (for example "no economic buyer
on file at most expansion accounts", or "PQA threshold not set"), each with an owner and the measure that shows it
worked. If the user adopts the holdout, say the result takes a full sales cycle to read.

