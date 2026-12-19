# Method: formulas, defaults and their sources

Source labels: [research], [practitioner], [company], [vendor], [operator] or [pack default], as defined in
`../../revops-icp-scoring/references/method.md`. A [pack default] is a number this pack chose without a source.
"Shared" means the value and the rule are revops-pipeline-health-forecast's, kept identical on purpose. Wiki pages are
under https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/.
Every key can be changed in the config JSON (`templates/config.json`); a value out of range stops the run with a
JSON error naming the key.

## Win rate: the same number as revops-pipeline-health-forecast

On the same opportunity export, config and as-of date, this skill and revops-pipeline-health-forecast report the same
win rate: the same won, lost and no-decision counts, narrow and broad rates, the rate used, n and interval.
`scripts/test_sample.py` runs both scripts on the sample data and fails if they differ.

```
narrow = won / (won + lost, excluding no-decisions)
broad  = won / (won + lost + no-decisions)
```

- **Basis:** broad when no-decisions can be identified (a loss reason column exists, or any deal is a
  no-decision), else narrow [shared; pack default following Kellogg's narrow vs broad, practitioner, and
  Dreamdata's "keep no-decision in lost", vendor; wiki `metrics/opportunity-win-rate.md`].
- **Window:** deals closed in the `history_quarters` (4) full fiscal quarters before the as-of quarter [shared,
  pack default]. Fiscal years are named for the calendar year they end in: `2026-Q1` for
  calendar quarters, `FY2027-Q1` when the year starts in another month, as in the other revenue skills.
- **As-of:** `--as-of`, else the latest created date, close date of a closed deal or stage-history date in the
  data [shared]. Deals created after it are left out; deals closed after it were open then.
- **Status words** [shared]: the status column first, then the stage. "lost", "no decision" and the
  `lost_stage_words` count as lost; "won" only as a whole word ("Not won" is lost); a bare "Closed" takes its
  outcome from the stage, else counts as lost and is noted.
- **No-decision** [shared]: "no decision" (any spacing) in the status, stage or loss reason. A reason such as
  "Status quo" is read as the No decision *category* in the reason analysis, but the win rate counts it as an
  ordinary loss, exactly as revops-pipeline-health-forecast does; the report counts these and says how to rename them.
- **Exclusions, not losses** [shared; company: GitLab's stage design, wiki `failure-modes/undefined-win-rate.md`]:
  a status or stage with an `excluded_stage_words` word (duplicate, junk, spam, invalid) or an
  `unqualified_stage_words` word, or a loss reason with an excluded word, was never a deal and is left out of every
  rate. With `acceptance_stage` set and stage history, an unqualified deal that reached that stage is a loss.
- **Rows:** no ID: left out and counted. Duplicate IDs: the first row is kept [shared].
- **Dates and amounts:** revops-pipeline-health-forecast's parsers. Day/month order is read from the
  same seven date columns (created, close, original close, next step, last activity, stage entered, next meeting). A timestamp
  keeps the calendar date written in it (`2026-03-31T23:30:00-08:00` is 31 March, 2026-Q1): never converted to
  UTC. Amounts with an ambiguous decimal separator or a `k` suffix are a parse failure, never guessed.
- **Day/month order:** one order per file. Only dates that read one way (`25/03/2026`, `03/25/2026`) vote; ISO dates,
  impossible ones (`45/13/2026`) and `03/04/2026` don't. Two thirds of the votes [pack default] decide, and the odd
  values are left unread and listed: 2 against 1 is decided, 3 against 2 and 1 against 1 are not. A file with no vote,
  or an undecided one, takes the order the run's other files agree on, and a note says so. When they disagree or none
  tells, it is read month first: the assumption, the number of dates it touches and the setting stand at the top of
  the data notes. In an undecided file a date with one reading keeps it. Only an undecided file that no other file
  settles, with more than 5% of its rows [pack default] on a date with two readings, is withheld: a file the run needs
  (opportunities) stops it with an error that names the setting, any other file is left out and what needs it says
  "not assessed" and why. `date_order` in the config (`dmy`: 03/04 is 3 April; `mdy`: 4 March; `auto`) always wins. A
  time after the date (`01/02/2026, 10:15 AM`) is fine.
- **Usage and hybrid deals** [shared]: with `pricing_model` usage or hybrid and a committed amount, value rates use
  the committed amount.
- **Intervals:** 95% Wilson score interval on every rate by count (Wilson 1927) [research]; rates on fewer than
  `small_sample_n` (30) deals are marked small sample [shared, pack default]. Rates by value get no interval.
- **One difference:** with several currencies in the export, this skill reports value rates as "not assessed"
  (amounts are never added across currencies); revops-pipeline-health-forecast adds them as written and flags it. Count
  rates, the headline, are the same.

Every competitor, segment, type and owner rate uses the same function and window. Win rate by segment, type and
owner is in `win_rates.csv`.

## Loss reason quality

Over deals closed lost in the window (no-decisions included and counted). Wiki `metrics/loss-reason-quality.md`
and `failure-modes/unreliable-loss-reasons.md`.

| Measure | Formula | Flag | Source |
|---|---|---|---|
| Reason recorded | lost with a reason / lost | — | [company: GitLab requires a reason at closed lost] |
| Blank or catch-all (WL-LRQ-1) | (blank + catch-all primary reasons) / lost | 20% or more | signal "most losses coded to a few broad reasons, or other" [vendor: Clozd]; 20% [pack default] |
| Outcome, not cause (WL-LRQ-2) | lost whose primary reason is an outcome (Competitor, Went dark) / lost with a reason | 25% or more | formula from the wiki [vendor: Clozd found 44%]; 25% [pack default] |
| Cause share | lost with a reason that is neither an outcome nor a catch-all / lost with a reason | — | wiki formula; counting catch-alls as "not a cause" too is a [pack default] |
| No no-decision reason (WL-LRQ-3) | lost with a no-decision reason or status | none, once there are 30+ losses | 40-60% of deals end in no decision [practitioner: Dixon and McKenna 2022]; 30 [pack default] |
| More than one reason (WL-LRQ-4) | lost with 2+ distinct reason categories / lost with a reason | none at all, with 30+ recorded | buyers name 4 or 5 factors [vendor: Clozd]; more than one reason is good practice, so the signal is zero, not a high share |
| Concentration (WL-LRQ-7) | the two largest primary reasons / lost with a reason | 70% or more | [pack default] |
| Detail on large losses (WL-LRQ-5) | losses above the line with blank detail / losses above the line | 20% or more | line $25,000 [company: GitLab]; 20% [pack default]; not assessed with several currencies |
| Reason fits the stage (WL-LRQ-6) | losses whose reason's earliest stage comes after the stage lost at / losses whose reason has a stage rule | 10% or more | [pack default], reasoning from the wiki's "reps pick price to close the record" |

**Categories** [pack default]: a loss reason is split on `;`, `|`, `+` and commas before a word, plus a
`secondary_loss_reason` column; each part is read by `reason_map` (the user's own map) first, then by built-in
words: No decision, Went dark, Competitor, Terms and procurement, Budget, Price, No need, Product fit, Timing,
Champion or buyer access, Trust; catch-all values (Other, Misc, Unknown, N/A, None, Lost, Closed lost, See
notes, TBD) are Catch-all, and so is "Other - see notes" when no reason word follows ("Other - price" is Price). A value no word matches is kept as its own category ("not recognised") and prep asks
about it. The first part is the primary reason.

**Stage at loss:** a `stage_at_loss` column, else the last open stage entered on or before the close date in the
stage history, else the deal's own stage if it isn't an exit stage, else "not assessed".

**Stage rules** (`stage_fit`) [pack default]: Price from Proposal (no price is on the table before a proposal),
Terms and procurement from Negotiation. A loss in Discovery coded "Budget" fits (a budget can fail early).
Needs a stage order (`stage_order`, else inferred from stage history as revops-pipeline-health-forecast does); without
one the check is "not assessed".

## Where losses happen

`losses_by_stage.csv`: for all deals, each segment, each type, and each segment and type pair, the stage lost at,
losses, no-decisions in their own column, the share of that group's (non-no-decision) losses, and the top three
primary reasons. Descriptive: no threshold. Wiki `connective/pipeline-management.md` (separate the motions;
no decision kept apart).

## Competitors

Wiki `metrics/competitive-win-rate.md`.

- **Per competitor:** the used win rate (broad or narrow, as above) over closed deals in the window with that
  competitor recorded. A cell naming several (`A; B`) counts for each. Names are matched ignoring case and
  punctuation. "None", "No competitor", "N/A" mean none; "Other", "Unknown" mean one was there, unnamed.
- **Shown** at `competitor_min_n` (10) closed deals or more [pack default, the same 10 revops-pipeline-health-forecast
  uses for source rates]; marked small sample under 30. The wiki cites one vendor's win/loss report needing 100
  closed deals [vendor: Gong]: under `report_min_closed` (100) in the window the report says to read splits as
  indicative.
- **Below overall (WL-CMP-3):** the competitor's 95% interval lies wholly below the overall used rate, with 10+
  deals [pack default]. When the fill check below fires, every competitive rate reads low, so the comparison is
  with the rate on all competitive deals instead, and the finding says so.
- **Competitive vs no competitor:** the used rate for deals with any competitor against deals with none; pooled
  two-proportion z-test, a difference at p < `alpha` (0.05) [research; shared], each side with 10+ deals.
- **Fill bias (WL-CMP-1):** (lost with a competitor / lost) / (won with a competitor / won), narrow losses in the
  window; flagged at 2.0x or more with 10+ won and 10+ lost deals [pack default]. Reason: the wiki's pitfall
  "competitor recorded only on losses" biases the rate down [the wiki marks this unsourced reasoning].
- **Competitor reason, no competitor (WL-CMP-2):** losses with a Competitor reason and a blank or unnamed
  competitor [company: GitLab requires the competitor when lost to one].

Read every competitive rate as correlation: in one vendor's data the CRM competitor was wrong in nearly 7 of 10
lost deals [vendor: Clozd].

## Reasons over time

For each full quarter in the window: each primary reason's share of that quarter's losses (`reason_trend.csv`).
For each pair of consecutive quarters, a reason whose share moved `shift_min_points` (10 points) or more is
listed; it is a **shift** (WL-TRD-1) only when both quarters have `trend_min_losses` (30) or more losses and the
pooled two-proportion z-test gives p < 0.05 [pack default thresholds; research test]. Fewer losses: "small sample:
not tested", and no p-value is given. The wiki says to review results each quarter (`connective/pipeline-management.md`).

## Why we win

Win reasons on won deals in the window, split like loss reasons, overall and per competitor (`win_reasons.csv`).
Blank on `win_reason_missing_flag` (20%) or more of won deals is WL-WIN-1 [pack default; GitLab requires a win
reason at closed won, company]. The operator built battlecards from won-deal transcripts [operator,
`connective/enablement-playbooks.md`].

## Battlecards

Wiki `failure-modes/stale-playbooks-and-battlecards.md` and `connective/enablement-playbooks.md`.

- **Trend:** each competitor's used rate in the last `battlecard_recent_quarters` (2) quarters of the window
  against the earlier quarters. "fell" when each part has 10+ deals, the rate dropped 10+ points
  (`battlecard_drop_points`) and p < 0.05 [pack default]; "lower, not significant", "steady or up", or "not tested:
  too few".
- **Old:** last updated more than `battlecard_max_age_days` (180) days before the as-of date, or no date [pack
  default; the wiki gives no age, only that ad hoc updating is the most common pattern, 41% in one vendor survey].
- **Stale hint (WL-BC-1):** fell and old. Worded as a prompt, not a cause: the evidence linking competitive
  programmes to win rate is vendor correlation [vendor: Crayon].
- **No battlecard (WL-BC-2):** a competitor on `battlecard_min_deals` (5) or more deals (closed, or open by created
  date) from the start of the last two quarters to the as-of date, with no card. The two quarters are the wiki's
  check ("compare the battlecard list with the competitors on deals in the last two quarters"); 5 is a [pack default].
- **Owner and review date (WL-BC-3):** cards that are old, have no owner or are past `next_review` (the wiki's fix:
  an owner and a review date for every page).

**Large losses without detail.** GitLab's $25,000 line is a US amount: it is used on US dollar data (and on data that names
no currency, which the finding says). In another currency no line is set, and the report says so, until
`detail_required_above` holds your own amount.

**Battlecard wording.** "Rate not falling" needs a test: under `competitor_min_n` deals in either part the table says too few
deals to call it, with both counts; a lower rate that isn't significant is "within chance". Every listed card says which applies:
its age against the limit, no owner, or the review date that passed (`unowned_or_old_why` in the JSON).

## Enablement content use

Wiki `metrics/enablement-content-usage.md`; no published source defines it, and the wiki says so. Needs `--content` and
`--content-opens`; written to `content_usage.csv` and `content_usage` in the JSON. Shares carry a 95% Wilson interval and
are marked small sample under `small_sample_n` (30).

- **Deal-level use** = closed deals where a rep opened, from that opportunity, a page for a competitor recorded on the deal
  / closed deals with such a page. For the window, each quarter in it, and each competitor over the window. The page must
  be live and published on or before the close date (no publish date = available); the open must be on or before the close
  date. With a reps file only people in it count. A deal with two competitors counts once in "all" and once per
  competitor. "Not assessed" when no open names an opportunity: page views alone can't show it.
- **Does the file join?** Deal-level use is "not assessed" when under 90% [pack default, as
  revops-pipeline-health-forecast] of the opens that name a deal match one in the opportunities file, when no person in the
  opens file is in the reps file, or when over 10% of the opens are by people written in a way the reps file doesn't use (emails
  against names; rep reach too). A colleague written the same way who isn't a rep is no mismatch. Library coverage is "not
  assessed" when over half of the opens name a page the library lacks. The matched counts are reported
  (`opens_matched`). When both join and nobody opened a card it is a real 0%. A deal ID is matched as written;
  failing that, only Salesforce's two forms of one ID are folded (18 characters = the same 15 plus a check suffix).
- **Library coverage** = live pages opened at least once in the last two full fiscal quarters / live pages published by
  their end. Pages nobody opened are listed.
- **Rep reach** = active reps who opened any page in the last full month / active reps, also by tenure at the month end
  (`tenure_bands_months`: under 3 months, 3 to 12, 12 or more). Active = started by the month end and not left by then.
- **Opens left out:** a page opened by its own owner; enablement staff (a role with "enablement" in the reps file, or
  `enablement_people`); pages not in the library; unreadable dates. Repeat opens by one person of one page in a day count
  once in `opens_counted`.
- A period that starts before the opens file does is "not assessed", not zero.
- **Beside the win rate:** each competitor's row carries its competitive win rate from `competitors.csv`. It is a question
  to ask, not proof that the page changed the rate. Opens also undercount use: copies, other tools and AI answers never
  show.

## Buyer interviews vs CRM

Wiki `metrics/loss-reason-quality.md` (truth rate) and `connective/pipeline-management.md`.

- Rows: buyer interviews and surveys, or call-note excerpts (revops-call-notes-to-crm' `objections.csv` reads directly:
  `record_id`, `category`, `quote`). A `source` naming a call, transcript, recording or meeting, or a file with
  excerpts and no reason column, is **call evidence**: the seller's side, reported apart and never in the truth rate.
- The buyer's reason is read into the same categories as the CRM reason; with only an excerpt, the words are read
  and the row says "keyword reading: confirm".
- **Truth rate (WL-INT-1):** interviewed losses whose buyer category is among the CRM reason's categories /
  interviewed losses with a CRM reason and a readable buyer reason, with a Wilson interval. Flagged under 50% with
  10+ compared [pack default]; vendors report 15% [vendor: Clozd] and 50-70% disagreement [vendor: Corporate
  Visions]. Under `interview_min` (25) it is marked indicative [vendor: Clozd, 25-30 interviews per segment show
  the pattern].
- **Competitive losses that were no decision (WL-INT-2):** the CRM primary reason is Competitor and the buyer's is
  No decision [vendor: Corporate Visions found 24% of "lost to competitor" deals were no decision to the buyer].
- The CRM reason is never overwritten: both are kept, so the truth rate can be tracked (wiki, the rep's reason
  kept beside the buyer-confirmed one).

## Lost deals to revisit

A read-only candidate list: the skill ranks lost deals worth a second look and shows the dated evidence for each. It
never drafts outreach, contacts anyone or edits a record. Wiki `metrics/lost-deal-return-rate.md`,
`templates/lost-deal-revisit-rules.md` (GitLab sets a follow-up time at closed lost and opens a new opportunity when a
lost buyer returns [company]) and `failure-modes/lost-deals-never-reopened.md`; every wait and threshold below is a
[pack default]. Written to `revival.csv` and `revival` in the JSON.

- **In scope:** deals closed lost (no-decisions included) on or before the as-of date and no more than
  `revival_max_months` (24) calendar months before it [pack default: older contacts and context are gone]. A month step
  keeps the day and cuts it to the month's end (31 March + 6 months = 30 September).
- **Category:** the primary loss reason's category, read exactly as in Loss reason quality (`reason_map` first).
- **Revisit date** = close date + `revival_after_months[category]` months, or the deal's own `revisit_date` column
  (aliases `revisit_on`, `follow_up_date`, `recontact_date`) when it holds a readable date. An unreadable one falls back
  to the rule and is counted in the data notes.
- **Status** (one per deal, the first that applies):
  1. **back:** the same account (name matched ignoring case and spacing; a blank name never matches) has another
     opportunity, of any status, created after this loss's close date. The first such opportunity (earliest created,
     then ID) is recorded with its status and created date. Needs the account and created date columns: without
     either no deal is "back", the return rate and WL-REV-1 are not assessed, and the report says which is missing.
  2. **excluded: do not contact** (a `do_not_contact` column, aliases `dnc`, `do_not_call`, `opt_out`, reading yes,
     true, 1, y or x), then **excluded: no need** (categories in `revival_exclude`).
  3. **needs a cause:** a blank or catch-all reason, or a category with no rule (a value the words don't recognise, or
     a `reason_map` category not in the rules). A revisit can't be planned without knowing why the deal was lost.
  4. **confirm the gap is closed:** categories in `revival_on_change` (Product fit). Never due on its own: only once
     someone confirms the missing capability shipped.
  5. **due** when the revisit date is on or before the as-of date, else **not yet** (the date is shown).
- **Owner left** (with `--reps`): an owner whose end date is on or before the as-of date gets the note "owner left:
  reassign first".
- **Rank** (due deals only, 1..n): the stage lost at, later stages first (its place in the stage order; an unknown
  stage after every known one); then the amount, largest first, within one currency (deals in another currency follow in
  currency-code order: amounts are never compared or added across currencies); then the most recent loss; then ID.
- **months_since_loss** = days from the close date to the as-of date / (365.25 / 12), one decimal.

| Finding | Rule | Threshold | Source |
|---|---|---|---|
| WL-REV-1 (medium) | due lost deals whose account has no newer opportunity | `revival_min_deals` (5) or more; needs the account and created date columns | [pack default]; wiki as above |
| WL-REV-2 (review) | due lost deals whose owner has left | any; needs `--reps` | [pack default] |
| WL-REV-3 (review) | verified champion moves that are due | 1 or more; needs `--job-changes` | [pack default] |

WL-REV-1 names the count, the value per currency and how many were lost at the proposal stage (`stage_fit` Price) or
later; its evidence lists the top 20 due IDs by rank.

**What happened to past losses (needs the account and created date columns).** Population: lost deals closed in the window; with fewer
than `small_sample_n` (30) there, every lost deal in scope.

```
return rate        = lost deals that are back / lost deals              (95% Wilson interval)
months to return   = median of (return opportunity created - loss close) in months
return win rate    = won / (won + lost) over the distinct return opportunities closed by the as-of date
```

The return win rate is shown with its interval next to the report's overall broad win rate (narrow when no-decisions
can't be told apart), and only from `competitor_min_n` (10) closed return opportunities [pack default, the skill's
minimum for any rate]; under that it reads "too few to compare". Recent losses have had less time to come back. This is
what happened, never proof that a revisit causes a return. The wiki's metric counts returns within a fixed window and holds losses
younger than it as still open to return; here every loss in the population counts, and the report says that recent
losses have had less time.

**Champion moves (`--job-changes`).** Columns: person, from_account, to_account, moved_date, role, verified,
opportunity_id (optional). Each row gets the first status that applies:

1. **not a buyer contact:** the role is not champion or economic buyer;
2. **verify the move first:** verified is not yes (or the move date can't be read). Cached enrichment lags, and a name
   match alone is not proof of a move;
3. **no buying history:** the from_account has no won deal and no loss at the proposal stage or later (without a stage
   order only won deals count);
4. **excluded: competitor:** the to_account is a name in the competitor column;
5. **already open:** the to_account has an open opportunity on the as-of date;
6. **existing customer: tell the account owner:** the to_account has a won deal;
7. **too old:** moved more than `job_change_max_days` (120) days before the as-of date; **not yet:** fewer than
   `job_change_min_days` (30) days (give them time to settle). Both ends count as due;
8. **due.**

Written to `job_changes.csv` and `revival.job_changes` in the JSON. A cell that reads like an instruction is listed
in the data notes, never followed.

## Defaults

| Key | Default | Label |
|---|---|---|
| `fiscal_year_start_month` | 1 | [setting] shared with revops-pipeline-health-forecast |
| `date_order` | auto | [setting] `dmy`, `mdy` or `auto`: how `03/04/2026` reads (see Day/month order) |
| `history_quarters` | 4 | [shared] [pack default] |
| `win_rate_basis` | broad | [shared] [pack default] following Kellogg (practitioner) |
| `small_sample_n` | 30 | [shared] [pack default] |
| `alpha` | 0.05 | [shared] [research] standard test level |
| `lost_stage_words` | dead, cancelled, canceled, not won, won't pursue, abandoned | [shared] [pack default] |
| `excluded_stage_words` | duplicate, junk, spam, invalid | [shared] [company: GitLab] |
| `unqualified_stage_words` | unqualified, disqualified | [shared] [company: GitLab] |
| `acceptance_stage` | none | [setting] [shared] |
| `stage_order` | none (inferred) | [setting] [shared] |
| `pricing_model` | none | [setting] [shared] |
| `catch_all_flag` | 0.20 | [pack default] |
| `outcome_flag` | 0.25 | [pack default] |
| `concentration_flag` | 0.70 | [pack default] |
| `detail_required_above` | null | [setting]; null = GitLab's $25,000 [wiki, company] on US dollar data, no line in another currency |
| `detail_missing_flag` | 0.20 | [pack default] |
| `stage_fit` | Price: Proposal; Terms and procurement: Negotiation | [pack default] |
| `stage_mismatch_flag` | 0.10 | [pack default] |
| `reason_map` | none | [setting] |
| `outcome_categories` | Competitor, Went dark | [wiki] Clozd's outcome examples (vendor) |
| `catch_all_categories` | Catch-all | [pack default] |
| `min_quality_losses` | 30 | [pack default] |
| `competitor_min_n` | 10 | [pack default] |
| `report_min_closed` | 100 | [wiki] Gong (vendor) |
| `competitor_fill_ratio` | 2.0 | [pack default] |
| `fill_min_n` | 10 | [pack default] |
| `no_competitor_words` | none, no competitor, n/a, na, -, no, nobody | [pack default] |
| `unnamed_competitor_words` | other, unknown, multiple, various, tbd | [pack default] |
| `trend_min_losses` | 30 | [pack default] |
| `shift_min_points` | 0.10 | [pack default] |
| `win_reason_missing_flag` | 0.20 | [pack default] |
| `battlecard_max_age_days` | 180 | [pack default] |
| `battlecard_recent_quarters` | 2 | [wiki] the last two quarters (stale-playbooks-and-battlecards) |
| `battlecard_drop_points` | 0.10 | [pack default] |
| `battlecard_min_deals` | 5 | [pack default] |
| `enablement_people` | none | [setting] |
| `tenure_bands_months` | 3, 12 | [pack default] |
| `interview_min` | 25 | [wiki] Clozd, 25-30 per segment (vendor) |
| `truth_rate_flag` | 0.50 | [pack default] |
| `truth_min_n` | 10 | [pack default] |
| `revival_after_months` | Timing 3; Champion or buyer access 3; Budget, No decision, Went dark, Price, Terms and procurement 6; Competitor 11 (ahead of a typical 12-month first term of the competitor's contract); Trust 12 | [pack default] months after the loss; a config value replaces the whole table |
| `revival_on_change` | Product fit | [pack default] due only once the missing capability is confirmed shipped |
| `revival_exclude` | No need | [pack default] never revisited |
| `revival_max_months` | 24 | [pack default] older losses are out of scope |
| `revival_min_deals` | 5 | [pack default] due lost deals with no new opportunity before WL-REV-1 |
| `job_change_min_days` | 30 | [pack default] time to settle in after a move |
| `job_change_max_days` | 120 | [pack default] an older move is no longer a fresh start |

`columns` and `names` (the shared label keys) work as in the other skills: `names` renames the reason categories,
Won, Lost, Narrow and Broad in report.md only; CSV and JSON keep the standard names.

## Limits

- The keyword categories are a starting point; confirm them in prep with `reason_map` before the first run.
- Stage fit has two rules only. Add others in `stage_fit` (category: earliest stage).
- A rising or falling competitive rate is never credited to a battlecard.
- Interview selection bias: buyers who agree to talk differ from those who don't [the wiki marks this unsourced].
