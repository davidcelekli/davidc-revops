Written 2026-12-19, before any set-3 plan was written.

Set 3: 98 scenarios, frozen.json sha256 78edc04641a23672fad632f31d411511daa2a332c1014eda693bbceb2a5a5f39.
Arms: without skills; with main's skills (55c0acc1, "old"); with the edited rules ("new").
Both with-arms are graded against the same without plans, normal and swapped.

Noise floor: the without plans are graded twice per with-arm (4 gradings). Noise = the largest
spread of the without-arm total across those gradings, and at least 10 checks (round 3's figure).

Ship the rule edit only if all hold:
1. New beats old on the total checks, averaged over normal and swapped grading, by more than the noise floor.
2. New beats old on plans passing all six, averaged over both gradings.
3. No single check drops by more than 3 (averaged over both gradings), new against old.
4. Skill tests, shared-copy, consistency, audit-kit and privacy checks pass.
Otherwise: publish set 3 as a fresh-scenario result for the current skills and leave the edit unmerged.
