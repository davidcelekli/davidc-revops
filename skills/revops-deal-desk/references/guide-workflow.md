# Deal desk: the full workflow

Every workflow step in full: the data check, the policy, the run command, how to read each finding critically, and how to design the fix, moved verbatim from SKILL.md. Paths are relative to the skill folder.

## Workflow

1. **Check the files.** The report's "Data check" section lists rows, deals, date range, missing
   columns, unreadable values, the currencies found and the date order. Day-first or month-first is
   decided once per file from all its date columns; a file that can't tell follows the run's
   other files. A line that says "assumed" means no file showed the order: ask the user and set `date_order`. A deals file
   with both orders (25/03 in one row, 03/25 in another, and many like 03/04) stops with an error that names the setting;
   another such file is set aside as not assessed. Also check products not in the price
   book and whether status covers lost deals. Say which analyses are "not assessed" (no approver
   column, no lost deals, no invoice deal ID). Under 30 won deals everything is "indicative only".
2. **Confirm the policy.** If the user has one, write it to `policy.json` (see
   `references/method.md`). If not, run with defaults and treat the approval matrix as a proposal.
   Ask for the fiscal year start month if it isn't January.
3. **Run the checks:**
   ```bash
   python3 scripts/deal_check.py --deals deals.csv --price-book price_book.csv \
     [--invoices invoices.csv] [--amendments amendments.csv] [--policy policy.json] \
     [--as-of YYYY-MM-DD] [--date-order dmy|mdy] \
     [--deal-events deal_events.csv] [--quotes quotes.csv] [--orders signed_orders.csv] \
     [--approval-requests approval_requests.csv] [--discount-bands] --out deal-desk-report/
   ```
4. **Read the report critically before writing anything:**
   - Non-standard terms and custom lines: every one needs a recorded approval, whatever the discount
     ("non-standard terms or custom lines with no approval recorded"). A product missing from the
     price book is read as a custom line: confirm whether it was custom work (needs a feasibility
     sign-off) or a gap in the book.
   - "Approved after close": the approval can't have governed what was signed. Check whether the CRM
     stamps `approved_at` on a later edit before calling it a breach.
   - Usage rows: "not assessed: usage billed in arrears" is normal consumption above a commitment,
     not an error and not leakage. Name the accounts with steady overage as expansion candidates.
   - Under-approved deals: confirm the approver field means what you think it does. Some CRMs
     store who *requested* approval. "Approver not recognised" means a name or title the script
     can't rank: add it to `approver_rank` in the policy and re-run.
   - Rep outliers: compare against their segment and deal size before calling it a behaviour
     problem. Enterprise reps discount more for real reasons.
   - Discounts clustered just under an approval line: look at those deals before calling it
     gaming. A published price point can sit there for a good reason.
   - Effective discount: free months count as months with no revenue. When that rate reaches a
     higher tier than the headline discount, it sets the approver, and the finding names both rates.
   - Exceptions granted again and again: a term on a fifth or more of won deals is policy in
     practice. Ask whether to make it a standard option with rules, or stop granting it.
   - Win rate by discount band is confounded: bigger and more competitive deals get bigger
     discounts. Never present it as "discounts win deals" or "discounts don't work".
   - Rates from counts (win rates, shares of deals) carry n and a 95% interval. Under 30 deals
     the report says "small sample": read the range, not the point.
   - One-time fees (implementation, onboarding) are billed once, so reconciliation compares them
     with one-time billing, not with each contract year. Check the products the Data check reads
     as one-time or "assumed recurring"; a wrong guess shows up as a first-year overbill or a
     later underbill. A `charge_type` column settles it.
   - Security reviews found late (the wiki's rule: asked for in commit or the contract stage; the pack's second
     rate adds within 30 days of close) are a planning gap, not a security problem: the fix is a qualification
     question and a close plan. Check the stage names the report could not place. Security review cycle time
     ends at the buyer's approval when the file logs it; if it logs one completion event only, the seller and
     buyer split is "not assessed": ask for both events.
   - Early discounts are correlational: hard deals draw both an early discount and a loss. Never
     present the win-rate gap as the discount's effect.
   - "Won with no CRM quote" can be a quote kept in another tool: ask where it lives before calling
     it a control gap. A quote vs order mismatch is "possible" until both documents are read; a
     one-year net on the order form against a multi-year quote total is not one. When the order's `flags` say
     the value is a price per year, the script lists it as "not comparable"; when they don't, read `source_field`.
   - Quote turnaround ends when the quote is approved, if it needed approval, and ready to send, not when
     it was sent. Quote the approval wait apart: only that part is the deal desk's.
   - Booking accuracy needs order management's own log. Don't offer the quote vs order match as a stand-in.
   - Non-standard share: give it by count and by value, and read the types, not the total. A high share with the
     default policy may only mean the policy isn't the company's.
   - Turnaround counts business hours from the complete request, less time waiting on the rep when the file
     shows it; a desk that is fast but sent back by finance is not fast. Public holidays are not known to the
     script. SLA compliance counts an open request past its due time as a miss as of `--as-of`: pass the date
     the export was taken, or a request that is overdue today reads as pending.
   - "Possible double billing" means two invoices bill the same period for the same amount. Check
     the invoice numbers before calling it an error; a credit note may sit outside the export.
   - Reconciliation: "possible leakage" can still be a legitimate amendment or a credit note
     that isn't in the export. Ask for amendments (and pass them with `--amendments`) and credit
     notes before totalling anything for leadership. A late billing start of 90 days or less is a
     timing difference until the service start date is checked.
5. **Design the fix**, using `references/method.md`:
   - an approval matrix (discount tiers plus terms that always escalate);
   - a give-get list and reason codes;
   - an end-of-quarter guardrail if discounts spike late;
   - deal desk scope, intake checklist and service levels (same-day response, standard decisions
     within 1 business day, complex within 2; report median and 90th percentile; GitLab's public
     target is a first response within 6 business hours, escalating at 24, measured with a 95%
     first-time approval rate);
   - for usage deals: commitment sized to expected use, an overage rate set by rule, and what happens
     to unused commitment written on the order form.
   If the company has very little negotiation, offer Atlassian's model too: public prices and no
   one-off discounts.
6. **Write the recommendations** (format below) from the report's candidates plus what you found
   in step 4.
