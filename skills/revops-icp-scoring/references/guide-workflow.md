# ICP scoring: workflow in full

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The skill's full introduction, every workflow step with its full detail (including the checks for reading the report critically), the operating-example checks and the anti-patterns, moved verbatim from SKILL.md.

## About this skill

Turn "who are our best customers?" into a ranked, explained prospect list. The ICP comes from
outcomes (retention and expansion), not from deal size or opinion. Every score shows its working,
and every number the skill relies on is labelled with where it came from.

The skill reads files and public web pages. It never writes to a CRM, never contacts anyone and
never sends records to a data provider unless the user turns that on.

## Workflow

1. **Read the website and pricing page.** Write a five-line "stated ICP": what the product does,
   who the site says it's for, the pricing unit (seat, usage, flat), entry and top tiers, any
   segments named. Note the pricing unit: seat pricing makes headcount matter, usage pricing makes
   volume signals matter.
2. **Check the files.** The report's "Data check" section lists rows, missing columns, duplicate
   IDs and domains, and values it couldn't read. Also check the share of lost/churn rows with a
   usable reason. If more than 30% have none, say so up front: the model can't tell bad fit from
   bad luck for those rows. With no status column the script treats everyone as active and can't
   test retention; ask for one.
   Then read "Are the ICP's fields in the data?": if size, industry or the domain measure is blank on many accounts,
   say so before the scores, because the model can only use what is filled in. Ask which measure the
   ICP depends on and name it in `extra_attributes`; a `created_date` column shows whether new accounts come in complete.
3. **Review the reason map.** Open `references/reason-map.csv`. Map each distinct lost or churn
   reason in the user's data to `not_fit`, `partial_fit`, `situational` or `unknown`. Add rows for
   reasons the map doesn't know (the report lists unmapped ones), and show the user the mapping in
   one table before scoring. A loss to a competitor or on timing is **situational**: the prospect
   needed the product, so it carries no fit penalty. A loss with a competitor named, or a reason
   like "went with X", counts as a mild good-fit signal. A bare "price" stays partial fit; "lost on
   price after evaluating" is situational.
4. **Ask about hard exclusions.** Only exclude a group (e.g. agencies, under 10 staff) when the
   user confirms a rule. Never exclude on losses alone. Ask for competitors' domains and put them in
   `competitor_domains`; those prospects are marked "Competitor: excluded". Domains match without
   scheme, `www.`, path or case. A prospect on a free-mail domain (gmail, outlook and so on) gets
   "Check record": find the company's own domain before scoring it.
5. **Run the scorer:**
   ```bash
   python3 scripts/icp_score.py --customers customers.csv --prospects prospects.csv \
     --lost lost_deals.csv [--config config.json] [--compare-list rep_ranked.csv] [--currency EUR] --out icp-report/
   ```
6. **Read `report.md` and `icp_model.json` critically before writing anything:**
   - Backtest: it passes only if retention rises and fit failures fall from Tier 3 to Tier 1 by a
     real margin and beat shuffled outcomes. If it says "NOT passed" or "The model is weak", say
     the tiers aren't ready for routing.
   - Attributes with IV above 0.5: ask whether the field could have been filled in *after* the sale
     (look-ahead). If it could, add it to `drop_attributes` in a config file
     (`{"drop_attributes": ["company_type"]}`), pass it with `--config` and re-run.
   - Look-ahead in general: if the export holds today's firmographics rather than the values at
     signing (headcount after years of growth), say so in your summary; it flatters the backtest.
   - "Kept: IV of at least 0.02 (lowered from 0.1 ...)": too few attributes separate well, so the
     score rests on weak ones. Say so even when the backtest passes.
   - Fewer than 30 won deals: everything is "indicative only".
   - Tier 1-2 share outside 15-35%: propose the cutoffs the report suggests.
   - "Enrich first" prospects have too little data to tier; enrich them before routing.
   - Median sales cycle and won deal size per tier are descriptive. They show whether Tier 1 also
     closes faster and bigger; they don't decide the pass.
   - Every rate per tier has its n and a 95% interval; under 30 records is a small sample. "Backtest:
     inconclusive" means one of two things: retention points the right way and beats shuffled outcomes
     but misses the margin by less than the intervals can resolve, or retention passes and fit failures
     can't be tested (often because no loss or churn is recorded as not a fit). It is not a pass: say
     which, and don't route on it.
   - Routing: read the "Routing" table. Rules run in order and the first match wins: open opportunity
     to its owner, existing customer to CSM or AE, owned account to its owner, low fit (Tier 3) to
     nurture or self-serve (never a person), then fit and unowned by engagement. Only unowned accounts
     get SDR outbound. If the prospect file has no owner columns, say every account was treated as
     unowned and ask for an owner export before handing the list to SDRs.
   - Out-of-time check: "drifting" means recent wins no longer look like the model's Tier 1-2; say the
     model needs recalibrating before routing on it. "Not assessed" means no won dates: ask for them.
   - Prospects that are already customers (domain, parent domain or alias) are "Existing customer:
     expansion" and listed in `expansion_list.csv`. Hand them to account owners, not outbound.
   - With `potential_arr`, read "Work first by expected value" next to the fit order. Where they
     disagree, say why (big headroom at a warm stage vs a strong fit with little headroom).
   - "Lost reasons that set a segment apart" shows where one reason is over-represented, in "N of M".
     Small segments are leads to check, not findings.
   - With `--compare-list`, read the rank correlation and the ten biggest disagreements with the rep's
     own reasons; ask the rep about them before changing either list.
7. **Compare stated and found ICP.** Add a short section to the report: where the website and the
   data agree, and where they don't ("the site sells to enterprise; your best retention is at
   200-999 employees").
8. **Enrichment.** For the top gaps in the enrichment plan, say how to fill them. Fields you can
   read from a company's own website (business model, use case, AI-native / digital-native /
   traditional / legacy-industrial) may be filled by visiting the site, labelled `inferred`.
   Suggest paid data by type ("a firmographic data provider"), never by brand, and only run one if
   the user asks.
9. **Write the recommendations** (format below) from the report's candidates plus what you found
   in steps 1, 6 and 7.

## Checks from operating examples

Keep buyer coverage, account fit and engagement as separate inputs. A buying group may have several engaged contacts in one function and still lack an economic buyer or another required role. Treat a strategic nomination as a reviewed override with evidence, owner and expiry rather than inflating the fit score.

Freeze fit features at the point they would have been available to the seller and evaluate on later matured accounts. Compare against a simple segmentation baseline and report coverage, drift and segments where the score does not separate outcomes.


## Anti-patterns

- Blacklisting every lost account. Most losses are competitive or timing, and those companies are
  often the best prospects you have.
- Scoring on activity only (opens, clicks) and calling it fit.
- Twenty attributes "because the data has them": three to five strong ones beat twenty weak ones.
- A black-box model on 40 wins. Below about 120 conversions per segment, transparent points win.
- Shipping tiers whose backtest doesn't separate outcomes.
