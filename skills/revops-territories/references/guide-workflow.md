# Territories: full workflow

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What the skill does and does not do, every workflow step with how to read the output critically, and the full anti-patterns, moved verbatim from SKILL.md.

Answer "is each rep's book fair and workable, and if not, what is the smallest set of moves that
fixes it?" The skill first tests which segmentation actually matters in the company's own data,
then balances books within peer groups, then checks there are enough reps for the number.

The skill reads files and public web pages. It never reassigns an account in a CRM and never
contacts a rep or customer: every move comes out as a proposal file the user approves and applies.

## Workflow

1. **Check the files.** Rows, duplicates, parent IDs not in the file, unread values, the day/month
   order of the dates (undecided or assumed: ask, then set `date_order`), field coverage, and which checks will be "not assessed". Ask for the sales target, and
   for expected attainment if there is no history with a rep column.
2. **Fill the soft fields.** If company type or use case is missing for many accounts, read each
   company's website (home page, product and customer pages). Classify company type as AI-native,
   digital-native, traditional or legacy-industrial, and name the main use case. Write the value
   with the label `inferred` and a one-line reason. Never invent firmographics such as headcount or
   revenue.
3. **Run the explorer and a provisional balance:**
   ```bash
   python3 scripts/territories.py --accounts accounts.csv [--reps reps.csv] [--history history.csv] \
     [--locks locks.csv] [--config config.json] [--target 30000000] [--as-of YYYY-MM-DD] \
     [--currency CAD] --out territories-report/
   ```
4. **Have the user confirm the segmentation before balancing.** Show the explorer table and the
   recommended primary and secondary dimensions, with the reason for each in one line ("deal size
   and cycle differ by size; inside Enterprise, Fintech wins 68% vs 19-25%"). Ask:
   - which dimension sets the peer groups;
   - whether to carve out a named tier;
   - whether the size bands fit their pricing.

   Until they answer, label every move "provisional".
5. **Re-run with their choice:** `--segment-by size_band[,industry]` (and `--config` for custom
   bands).
   - The first dimension sets the peer groups.
   - A second dimension splits each group into combined peer groups such as
     `Enterprise / Fintech`, wherever 2 or more reps share the combination. Reps in a combination
     with fewer than 2 reps stay in their primary group. The report lists the combined groups.
   - A dimension the user names that fewer than 80% of companies have is refused, with the coverage
     in the error. Fill it first (step 2).
   - Companies with no value for the chosen dimension are kept out of balancing and listed in
     `moves.csv` as `review` rows for a separate assignment step.

   Then read the output critically:
   - Peer groups under 10 reps are "indicative only". Say so next to every finding from them.
   - A rep far below the mean may be ramping: check the ramp-adjusted column before moving
     accounts to them.
   - If a group stopped on the disruption budget, say what remains unbalanced and offer a second
     round next quarter instead of raising the budget.
   - Potential from the headcount proxy is an estimate. Say how many accounts use it.
   - A rep flagged `house_account = likely` (no quota, no roster segment, the largest book in the
     group, often a CEO or catch-all user) is left out of the peer means and moves by default. Ask
     who really owns that book before treating it as a rep's.
   - A CEO, founder or other leader who owns accounts without a quota is left out
     (`not_a_seller` gives the reason); when the files have no quotas at all, only if the book is small next to the others'. One who carries a quota counts as a rep. Read the user
     the names left out and the "to confirm" names; with no role in the roster, say nobody could be left out.
6. **Write the rules of engagement** from `references/rules-of-engagement.md`, filled with the
   report's numbers. Leave the choices (leaver option, split credit, multinational rule) as
   decisions for the user.
7. **Write the recommendations** (format below) from the report's candidates plus what you found
   in steps 4-5.

## Anti-patterns

- Balancing on account count alone: ten tiny accounts aren't one enterprise account.
- Re-cutting every territory to hit a perfect band. Disruption costs sales; the budget exists for
  a reason.
- Organising reps around a dimension that doesn't change win rate, deal size, cycle or retention.
  Size bands with nothing separating are a convention; present them as one.
- Mid-quarter moves, or moves announced without a handover for large customers.
- Treating Bridge Group's 48% at quota as this company's attainment.
- A fixed pipeline-coverage multiple (3x for everyone). The multiple comes from the team's own win
  rate; without that history coverage is "not assessed".
- Counting SDR meeting quotas, or reps still ramping, as if they carried full bookings quota.
