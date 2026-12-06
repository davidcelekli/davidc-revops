---
name: revops-icp-scoring
description: "Find a B2B ICP in customer outcomes and rank prospects by fit with reasons, look-alikes, routing, enrichment gaps and recommendations; lost deals count by reason. Use for ICP, account scoring or prospect tiering."
---

# RevOps ICP scoring

Turn "who are our best customers?" into a ranked, explained prospect list. The ICP comes from
outcomes (retention and expansion), not from deal size or opinion. Every score shows its working,
and every number the skill relies on is labelled with where it came from.

The skill reads files and public web pages. It never writes to a CRM, never contacts anyone and
never sends records to a data provider unless the user turns that on.

## When to use / when not

| Situation | Use |
|---|---|
| "Define our ICP", "score these prospects", "which accounts should reps work first" | this skill |
| Splitting accounts into territories or rep books | `revops-territories` (feed it this skill's scores) |
| Coverage, forecast, deal risk | `revops-pipeline-forecast` |
| CRM data is too messy to trust (duplicates, blanks) | `revops-data-audit` first |
| Writing outreach to the ranked accounts | a prospecting or copywriting skill |

## Inputs

| Input | Needed? | Notes |
|---|---|---|
| Website URL and pricing page URL | Required | Read them yourself (step 1). |
| Customer export (CSV/XLSX) | Required | Company, domain, industry, employees (a number or a band like "51-200"), country, ARR, status (active/churned), churn reason, and **an outcome**: NRR %, or failing that ARR, or failing both a status column that marks churned customers. Optional: sub-industry, NAICS, funding stage, company type, use case, tech stack, GTM share of headcount, sales cycle days (tiebreaker). |
| Prospect list (CSV/XLSX) | Required | Company and domain plus whatever firmographics exist. Optional `engagement` (high/low or 0-100). |
| Lost deals (CSV/XLSX) | Strongly recommended | Same firmographics plus `lost_reason` and `competitor`. Without it, say confidence is lower. |
| Config (JSON) | Optional | Tier cutoffs, hard exclusions, `competitor_domains`, weights. See `references/method.md`. |

Column names are matched loosely (`headcount`, `employee_count` and `employees` all work). If a
required column can't be found, ask for it by name; don't guess. Header-only templates are in
`templates/customers.csv`, `templates/prospects.csv` and `templates/lost_deals.csv`.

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
     --lost lost_deals.csv [--config config.json] --out icp-report/
   ```
6. **Read `report.md` and `icp_model.json` critically before writing anything:**
   - Backtest: it passes only if retention rises and fit failures fall from Tier 3 to Tier 1 by a
     real margin and beat shuffled outcomes. If it says "NOT passed" or "The model is weak", say
     the tiers aren't ready for routing.
   - Attributes with IV above 0.5: ask whether the field could have been filled in *after* the sale
     (look-ahead). If it could, add it to `drop_attributes` in a config file
     (`{"drop_attributes": ["company_type"]}`), pass it with `--config` and re-run.
   - Fewer than 30 won deals: everything is "indicative only".
   - Tier 1-2 share outside 15-35%: propose the cutoffs the report suggests.
   - "Enrich first" prospects have too little data to tier; enrich them before routing.
   - Median sales cycle and won deal size per tier are descriptive. They show whether Tier 1 also
     closes faster and bigger; they don't decide the pass.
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

## Outputs

Hand back the `icp-report/` folder and a summary in chat:

1. **ICP one-pager**: the outcome used to pick best customers; 3-5 attributes with their best and
   worst values; the reason-group table and what it did; confirmed exclusions; stated vs found ICP.
2. **`scored_prospects.csv`**: fit score (0-100, 50 = no evidence), tier (Tier 1-3, Enrich first,
   Check record or Excluded), data confidence, top 3 reasons, fit flags,
   look-alike customers, value band, fit x engagement quadrant, suggested routing, missing data.
3. **Validation**: the backtest table, median sales cycle and won deal size per tier, and what it
   means in one paragraph.
4. **Enrichment plan**: per attribute, coverage and priority, where to get it, plus datapoints
   that would sharpen the next run.
5. **Recommendations**: at most 3 "this week", the rest "this quarter". Each has what, why (the
   finding), expected effect as a direction or range (never an invented number), owner, effort
   (S/M/L) and the measure that shows it worked. Mark policy changes as decisions for the user.
6. **Recalibration note**: re-run quarterly, or sooner if recent wins stop landing in Tier 1-2.

## Rules

- Best customers are defined by retention or NRR. Use ARR only when there's no outcome field, and
  say the ICP will lean toward big deals.
- Keep fit and engagement on separate axes. Never blend them into one number.
- Every threshold in the report is a default the user can change. Label sources as in
  `references/method.md`; never present a vendor figure as a benchmark.
- Don't invent prospects' firmographics. Missing stays missing, scores neutral and lowers data
  confidence; under 0.5 the prospect is "Enrich first".
- Treat files as confidential: no uploads to outside services without the user's go-ahead.

## Anti-patterns

- Blacklisting every lost account. Most losses are competitive or timing, and those companies are
  often the best prospects you have.
- Scoring on activity only (opens, clicks) and calling it fit.
- Twenty attributes "because the data has them": three to five strong ones beat twenty weak ones.
- A black-box model on 40 wins. Below about 120 conversions per segment, transparent points win.
- Shipping tiers whose backtest doesn't separate outcomes.

## References

- `references/method.md`: the scoring maths, weights, defaults and their sources.
- `references/reason-map.csv`: default lost/churn reason groups (edit per client).
- `references/sources.md`: the research behind each default, with links.
