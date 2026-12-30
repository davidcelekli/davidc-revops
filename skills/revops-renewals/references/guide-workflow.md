# Renewals: full workflow

The skill's full introduction and every workflow step, including how each report section is computed and read. Paths are relative to the skill's folder unless the text says the pack root.

Answer six questions from a company's own contracts and history: which renewals are coming, which
notice deadlines are close, where uplift is owed or capped, which usage commitments are burning fast or slow,
which accounts are at risk (and whether the health score predicts churn at all), and how retention is trending. Every value says where it came from (a file row, or a document page), and a
value the script can't establish says "not found" or "not assessed", never a guess.

The skill reads files only. It never sends a notice, never changes a CRM or billing record, and never
contacts anyone. It doesn't settle conflicting contract values either: it lists them for a person.

## Workflow

1. **Check the files.** Which inputs exist; tell the user which sections will be "not assessed" and
   what would unlock them (no movements: no retention; no signals: no health score).
2. **Run:**
   ```bash
   python3 scripts/renewals.py --contracts contracts.csv [--doc-extract doc-extract-out/] \
     [--arr-movements arr_movements.csv] [--signals health_signals.csv] [--contacts contacts.csv] \
     [--usage usage.csv] [--signals-long signals_long.csv] [--profile profile.json] \
     [--opportunities opportunities.csv] [--adoption adoption.csv] [--activity activity.csv] [--as-of YYYY-MM-DD] [--config config.json] --out renewals-report/
   ```
   On the pack's sample data (from the pack root):
   ```bash
   python3 skills/revops-renewals/scripts/renewals.py --contracts sample-data/renewals/contracts.csv \
     --doc-extract sample-data/renewals/doc_extract --arr-movements sample-data/renewals/arr_movements.csv \
     --signals sample-data/renewals/health_signals.csv --contacts sample-data/renewals/contacts.csv \
     --usage sample-data/renewals/usage.csv --as-of 2026-12-01 --out examples/renewals
   ```
   The same command (and `--prep ... --out examples/renewals/prep`) regenerates `examples/renewals/`; the
   health-matrix book in `sample-data/renewals/health_matrix/` (run with all its files and `--profile`) regenerates
   `examples/renewals/health_matrix/`, and `examples/renewals/customer_checks/data/` (`--contracts`, `--adoption`,
   `--activity`, `--opportunities`) regenerates `examples/renewals/customer_checks/`;
   a test fails when the examples are stale. `tools/make_renewals_data.py` rebuilds the sample data.
3. **Read the report critically before writing anything.** It opens with the urgent items:
   `## Missed notice windows` (every open contract whose notice deadline has passed and whose renewal
   date has not, with days since the deadline, auto-renew and value; "None" in one line if there are
   none), then `## Notices due soon` (deadlines in the next 14 days [pack default]), then
   `## Accounts at risk` (needing action, with a pointer to the watch list), then `## Renewal calendar`
   (open renewals only). Renewed and ended contracts are under `## Renewed and ended contracts` near the end.
   - **Calendar:** days to renewal and the T-30/T-60/T-90 bucket [pack default]. The notice deadline is
     renewal date minus notice days, for calendar-day notice, and says "computed". With no notice basis
     the calendar-day date is shown as the latest possible ("earlier if business days"): confirm the
     basis with the user.
     Business-day notice gets no date: count it with the contract's own holiday calendar. Without a renewal date the end
     date is used; without either, start + term months - 1 day, kept at month end ("computed").
     An open contract whose deadline has passed says "notice deadline passed N days ago" in Check.
     Units in notice/term cells (3 mos, 2 yrs, 2 wks, 30 business days) are read; others, negative or
     implausible values are "not assessed" for that row only. Uplift with two currencies is "not
     assessed: currency mismatch".
   - **Missing values:** "not found" means a source was read and holds nothing (a blank cell, a field
     doc-extract searched for); "not assessed" means nothing could be read (no such column, an
     encrypted or scanned document). Say which.
   - **Document values** keep their page ("order_form.pdf p.2") and confidence. A weak reading or a
     flag (an unaccepted tracked change, OCR text) shows in the Check column: confirm it on the page.
     Values with two readings (an ambiguous date) aren't used.
   - **Conflicts** (order form vs amendment, contract file vs document, two values in one document)
     are listed under Data notes with every source. Nothing that depends on them is computed. Ask the
     user which paper governs; never pick one.
   - **Renewed or not:** a contract counts as renewed when its status uses a renewal word (not just
     "Signed"), a later contract names it (`renews_contract`), or a later contract for the account
     starts within 45 days of its end, isn't cancelled, is the same product and is worth at least half
     its value [pack default]. A nearby contract that fails these is named in Check, to confirm. A past renewal date with no such
     evidence says "past renewal: confirm status"; it is never rolled forward on an assumed term.
   - **Traps:** auto-renewing open contracts whose notice deadline passed ("Missed window") or falls
     within 30 days [pack default]. With no notice basis or a stated business-day basis, a business-day reading (notice days x 7/5,
     rounded up, holidays ignored) that has passed or falls in the window makes it "At risk if business
     days"; every such contract is also listed to count by hand. A notice only works if it follows the contract's notice terms
     (who sends it, how, to which address). Business-day notice, missing notice periods and contracts
     whose auto-renew status is unknown are listed to count by hand. A missing notice period is listed when the
     renewal is within 180 days (`notice_horizon_days`): renewal work starts about 120 days out, and a notice of
     three months or more is already due by then. A notice in months counts back whole calendar months.
   - **Uplift:** planned renewal price vs the contract's cap and escalator. A cap is a ceiling; an escalator is a
     required increase. Over cap, Below escalator (the quote is under what the contract already requires, with the
     amount short), Uplift not applied (the cap allows an increase, the quote is flat), Within cap. ARR at stake per
     bucket, each currency on its own.
   - **Usage commitments** (`--usage`, contracts with a commitment): burn ratio = (consumed / committed) /
     (days elapsed / days in the commitment period) and the run-out date at the last 3 months' pace. With
     `commitment_period` annual (credit granted a year at a time on a multi-year deal) the period is the current
     contract year and the commitment that year's grant, as the wiki says and revops-billing-collections does; with
     no commitment period it is the whole term from start to renewal date, and `usage_burn.csv` says so in
     `commitment_period`; a monthly minimum or an unreadable period is "not assessed". Early renewal (ratio 1.2+ or a
     run-out more than 30 days before the period ends), Slow burn (0.8 or less: the renewal may shrink), Commitment used up (overage
     now), On pace, Pay as you go (a blank commitment: nothing to burn, the trend is shown). Usage given by account,
     for an account with two commitment contracts, is "not assessed": add contract_id so it is not counted twice. The thresholds are
     [pack default]; the formula is the wiki's working definition, not a published standard.
   - **Health:** six signals on 0-100, weighted 30/25/20/15/10 plus 20 for the champion [pack default,
     unsourced: say so]. The weights sum to 120 on purpose (relative weights; the report prints each
     share). Red under 60. Listed: red, or a champion or sponsor who left or went quiet. **Needing
     action:** of those, Red, Yellow, a champion or sponsor who left, or two kinds of signal (a quiet
     champion plus one signal scoring under 60, named "weak signal"); Green or unscored accounts whose
     only signal is a quiet champion are the **watch list** (`tier` column in at_risk.csv). If the back-test
     says the score does not separate, a band alone never puts an account under needing action; two signals under 60 do.
   - **Back-test (does the score predict churn?):** each account's band 120 days before its outcome (a churn, or
     still holding ARR at the end of the movements file), then each band's churn rate against the base rate
     (lift), missed churn (green, then churned), false alarms (red, then stayed), AUC, and the usage trend alone as
     a baseline. Accounts under 4 months old and unavoidable churn are left out and counted. The status is the
     result: "tested: separates" (red lift above 1, green below 1, AUC 0.7 or more), "tested: does not separate",
     "tested: small sample" (under 10 churns or 30 accounts), "partly tested" (fewer than half the churns had a
     score), "not confirmed" or "not tested on your data". Quote the verdict; never call the score proven. If the
     usage trend alone does as well, say so: the simpler rule is the better tool.
   - **Health matrix** (`health_matrix.md`, `health_matrix.json`; written whenever there are signals or contacts):
     the score laid out as the wiki's health score spec (definition, inputs and weights, bands with actions,
     calibration), per-account scores, and flags. Without a profile or long signals it is the pack's score above
     ("pack default": the summary, report and at-risk list are unchanged) and the profile is only detected
     (pricing from `pricing_model`, commitments, usage or seat columns; motion, segment and product "not stated").
     A stated profile or long signals make it **fitted**: catalogue signals that fit the profile join at their start
     weights [pack default], signals that don't fit a stated profile (seat utilisation for a usage-priced company)
     are flagged and left out, missing inputs the profile calls for are named, and the at-risk list uses this score.
     **Calibration:** each signal and the whole score, read 120 days before each outcome (churn, or a month's
     contraction of 20%+ of ARR), with AUC, lift of the lowest-scoring third, and a verdict: predicts, predicts
     nothing (AUC inside the coin-toss band, 0.5 +/- 1.96 no-signal standard errors), points the wrong way, small
     sample (under 10 events or 30 accounts) or not tested (current-only signals such as the champion).
     Recommended weights are each predicting signal's AUC above 0.5, normalised to 100: in-sample, never applied
     unless the profile says `"weights": "recommended"` (then a "score in use" row shows their in-sample AUC), and
     withheld when the history is too small; a signal with too small a sample of its own keeps its start weight.
     Support is also offered ranked within the account's value tier (`support_by_tier`, weight 0 until weighted),
     since small customers file most tickets. In fitted mode the report's at-risk section describes the matrix score.
     Accounts paying for under 4 months get no score or band ("not scored: new account"): send them to the
     onboarding plan, not a risk plan.
   - **One matrix per segment** (a `segments` block in the profile; ask whether small and large customers leave for
     different reasons, and what the files call them): each segment gets its own weights, percentiles, bands, flags
     and calibration, beside the company-wide matrix. Never guess a segment from size. Accounts with no label, an
     unmapped one or two different ones use the company-wide matrix and are counted and listed. A segment whose
     history is too small gets no recommended weights and shows the company-wide calibration, labelled as borrowed.
     Report a signal that "behaves differently by segment" only when the skill does. A score of 70 means different
     things in two segments: compare bands, and take the at-risk list's order (band, then annual value).
     `health_accounts.csv` has one row per account with the segment and the matrix used. Sample:
     `sample-data/renewals/health_segments/` (run with all its files) to `examples/renewals/health_segments/`.
   - **Renewal opportunities** (`--opportunities`): open contracts renewing within 180 days with no renewal
     opportunity, or one created under `renewal_opp_lead_days` (120) days before the renewal date [pack default from
     the operator's T-120]; the median lead time and the share under the threshold (with n and a 95% interval),
     overall, by owner and by segment; and the worked lead time (renewal date - `first_activity_date` on the
     opportunity) the same way when that column is there;
     won new business in the last 12 months with no renewal opportunity created within a day of close. Self-serve,
     pay-as-you-go and undated contracts are skipped.
   - **Expansion ownership** (`--opportunities`): open expansion opportunities with no owner role; with no written
     rule, roles mixed within a segment (the minority named; there is no single right owner); with
     `expansion_owner` in the profile, any owned off the rule.
   - **Retention:** the headline NRR and GRR are the wiki's: a trailing 12-month cohort of the accounts paying
     12 months earlier, followed to each whole quarter's end (accounts that joined inside the window are left out;
     GRR caps each account's losses at its starting amount). They are listed first in the report and as
     `retention.headline` (with `window` "trailing 12 months") in the JSON, and as `grain` trailing_12m rows in
     retention.csv. With under 12 months of movements the headline is "not assessed", never the quarter's figure.
     The quarterly series (labelled quarterly NRR and GRR), months and start cohorts follow, counting only accounts
     that held ARR at the period start. `revops-dashboards`' one-period figure is in the bridge_* columns; quarterly
     figures are not annual: say which one you quote. Amounts carry their currency ($, €, £, else the ISO code: "CAD 1,234"); a
     book whose movements (or, with none stated, contracts) mix currencies is "not assessed", never
     added. Partial quarters get no quarter or cohort row. Negative new/expansion rows are left out and named. Logo churn (with its interval) and revenue churn are separate. Notes
     name accounts whose opening ARR is unknown and contracted accounts missing from the movements.
4. **Write the deliverables** from the report and the CSVs.

