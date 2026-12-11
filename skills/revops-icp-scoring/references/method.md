# Method: how `icp_score.py` scores

## Source labels used in reports

| Label | Meaning |
|---|---|
| [research] | peer-reviewed or academic work |
| [practitioner] | a named operator, adviser or analyst writing from experience |
| [company] | a company describing its own practice (docs, handbook, filings) |
| [vendor] | vendor marketing or a vendor's own guide: a starting point, never a benchmark |
| [convention] | an established technique from another field (here, credit scoring) |
| [pack default] | no source sets a number, so this pack picks one and says so |

The report prints the label next to every threshold it uses.

## 0. Data check

The report opens with rows per file, expected columns that are missing, duplicate IDs and
domains, and a count of values that couldn't be read per column (for example `employees`
"lots"). Unreadable values are left blank; they are never guessed.

- **Employees** may be a number or a band: "51-200" uses the midpoint, "1,000+" the lower bound.
- **Amounts** (ARR, amount, potential ARR) may carry `$` or a prefixed dollar (A$, AU$, C$, CA$, US$, NZ$,
  HK$, S$, SG$, MX$, R$) and `,` thousands; other letters before `$` ("ZZ$5") make the value unreadable.
- **Domains** are normalised before every comparison (duplicates, exclude rules, competitor and
  free-mail checks): lower case, no scheme, no `www.`, no path, query or port, and the part after
  `@` for an email address. `https://www.X.com/about` matches `x.com`.
- **No status column:** every customer is treated as active, the report warns, churn reasons are
  not used, and retention can't be tested.
- **Outcome:** NRR if at least 60% of active customers have it, else ARR (same rule), else lifetime
  revenue (`lifetime_revenue`, `total_revenue`, `ltv`; a bare `revenue` column is not read, as it usually
  means company size; same rule; for project, services and
  one-off sales businesses with no recurring revenue), else, when a status column marks churned
  customers, retention: every active customer is "best" and the
  report says retention was the only outcome. With none of these the script stops with a JSON
  error asking for an outcome field. Customers are never ranked by file order: ties break on ARR,
  then the shorter sales cycle.

## 1. Labelling the training data

| Record | Positive weight | Negative weight | Why |
|---|---|---|---|
| Best customers: top 40% of active customers by outcome | 1.0 | 0 | Fit = lasting value. Forrester [research firm], Roberge, a16z [practitioner]. The 40% and the weight are [pack default]. |
| Other active customers | 0 | 0.3 | They bought and stayed, but aren't the best. A soft contrast so the model learns what makes the best different [pack default]. |
| Lost or churned, `not_fit` | 0 | 1.0 | The company didn't need the product [pack default]. |
| Lost or churned, `partial_fit` | 0 | 0.5 | Fixable gap (feature, integration, security) [pack default]. |
| Lost or churned, `unknown` | 0 | 0.2 | Some signal, mostly noise [pack default]. Unmapped reasons are listed in the report with a line saying to add them to `reason-map.csv`. |
| Lost or churned, `situational` | 0 | 0 | Timing, budget freeze, champion left, acquired, lost on price after evaluating: says nothing about fit (a16z separates real misfit from GTM causes [practitioner]). |
| Lost to a competitor | +0.3 | 0 (situational) | They buy in this category: a mild good-fit signal [pack default]. A loss counts as "to a competitor" when the competitor field is filled, or the reason contains "competitor" or "went with". |

A bare "price" reason stays `partial_fit`: it may mean the product was too expensive for a small
company. "Chose a cheaper", "lost on price after evaluating" and "too expensive after trial" are
`situational`: they evaluated and needed the product.

Every weight is configurable under `weights` and `group_weights`.

## 2. Attribute strength: weight of evidence

For each candidate attribute (industry, sub-industry, NAICS 3-digit, employee band, country,
funding stage, company type, use case, GTM share band, and each tool in at least 5 records'
tech stack), the script compares the weighted share of each value among positives and negatives:

```
p(v) = (positive weight with value v + 0.5) / (total positive weight + 0.5 x number of values)
n(v) = (negative weight with value v + 0.5) / (total negative weight + 0.5 x number of values)
WoE(v) = ln(p(v) / n(v))          # > 0 good-fit value, < 0 poor-fit value
IV     = sum over v of (p(v) - n(v)) x WoE(v)
```

Records with zero weight on both sides (situational losses not to a competitor) are left out of
the table, out of the number of values and out of coverage. A value seen only in those records
is therefore unseen, and an unseen value scores 0: timing losses can't lower fit.

This is the weight-of-evidence and information-value technique from credit scorecards
[convention]. The usual reading is: IV under 0.02 useless, 0.02-0.1 weak, 0.1-0.3 medium, over 0.3
strong, and over 0.5 worth checking for look-ahead. The 0.5 smoothing stops one rare value from
dominating.

**Selection:** the strongest attributes with IV of at least 0.1 [convention], present in at least
40% of weighted records [pack default], at most one per family (industry, size, geography and so
on), at most two tools from the tech stack, and 3-5 in total. If fewer than 3 reach 0.1, the floor
drops to 0.02 and the report prints **"The model is weak"**. The 3-5 range follows Lenny's survey
of founders, most of whom settled on about three [practitioner]. Attributes in `drop_attributes`
(for example a field filled in after the sale) are never considered.

## 3. The fit score

```
raw   = sum of WoE for the prospect's values (missing or unseen value -> 0)
score = 50 + 50 x raw / (highest possible raw)    when raw > 0
score = 50 + 50 x raw / -(lowest possible raw)    when raw < 0
score = 50                                        when raw = 0
```

50 means no evidence either way, so a prospect with no data can't land above neutral. The
reasons column shows the three largest contributions as "N x more common among good-fit (or
poor-fit) accounts", where N = e^|WoE|.

**Data confidence** is the share of the model's total IV that the prospect has data for. Under
0.5 [pack default] the prospect gets the tier **"Enrich first"** and the routing "enrich before
routing". Look-alikes and the value band are left blank when no customer shares any of the
prospect's model values.

**Why not a predictive model:** Salesforce's own lead scoring needs at least 1,000 leads and 120
conversions per segment, and Gong shows win/loss insights only above 100 closed deals [company].
Most startups are below both, and a transparent score is easier to trust and correct. The spec's
optional statistical model for large histories is **not built** in this version.

## 4. Tiers, exclusions, routing

- Default cutoffs: Tier 1 at 70 or more, Tier 2 at 50-69, Tier 3 below [pack default].
- When Tier 1-2 holds less than 15% or more than 35% of tiered prospects (MadKudu's healthy range
  for "good" leads [vendor]) and there are at least 20 tiered prospects [pack default], the report
  proposes cutoffs that land Tier 1 near 12% and Tier 1-2 near 30% [pack default]. The first
  recommendation then counts Tier 1 at the proposed cutoff, so the report doesn't contradict itself.
- Exclusions come only from `exclude` rules the user confirms, for example:
  `{"exclude": [{"field": "industry", "in": ["Marketing agency"]}, {"field": "employees", "lt": 10}]}`
  Employee rules work on bands too ("1-9" is under 10). A rule may name a column alias
  (`website`); domain rules compare normalised domains.
- **Competitors:** domains in `competitor_domains` (subdomains included) get tier "Excluded" with
  the reason "Competitor: excluded" and the routing "none: competitor".
- **Free-mail domains** get the tier **"Check record"**: the record is keyed on someone's personal
  address, so it can't be matched to a company. The pack's short list [pack default]: gmail,
  googlemail, yahoo, ymail, hotmail, outlook, live, msn, icloud, aol, proton, protonmail, gmx,
  yandex, qq, 163 (each followed by a short ending such as `.com` or `.co.uk`), plus mail.ru and
  pm.me. The score and reasons are still shown.
- **Existing customers.** A prospect whose domain, or a parent domain of it, matches a current
  customer's domain or one of its `aliases` (separated by `;`, `,` or `|`) gets the status
  **"Existing customer: expansion"** and the routing "account owner: expansion". It is not tiered,
  ranked or enriched as a new prospect, and it is listed in `expansion_list.csv` with the customer
  it matched and how (`domain` or `alias x.com`). Churned customers don't match: they are prospects
  again. Free-mail domains never match. The mechanism follows an internal account-ranking method
  (matching on domains and aliases); no names or numbers were taken from it.
- **Order:** already a customer, then competitor domain, then your exclude rules, then free-mail, then "Enrich first", then
  the fit tiers. Excluded and "Check record" prospects are left out of tier shares, routing and
  enrichment priority. With no domain column in the prospect file, the free-mail and competitor
  checks are "not assessed".
- **Fit x engagement.** Fit and engagement stay separate, as Clay, HubSpot and Common Room do
  [company/vendor]:

  | | High engagement | Low or no engagement |
  |---|---|---|
  | **Tier 1** | AE now | SDR outbound |
  | **Tier 2** | SDR follow-up | nurture |
  | **Tier 3** | qualification check | self-serve or deprioritise |
  | **Enrich first** | enrich before routing | enrich before routing |

- "Qualify harder" recommendations name values with WoE below -0.7 [pack default].

## 5. Look-alikes and value band

- **Look-alikes:** similarity = sum of IV over the model attributes where the prospect and a
  customer share a value. The three most similar best customers are listed.
- **Value band:** the 25th-75th percentile ARR of the five most similar active customers
  [pack default], inspired by Clay, which takes the 90th-percentile ARR of the 25 most similar
  closed-won customers as predicted contract value [company]. A band from five neighbours is
  wider and more honest for small customer bases.
- **Fit flag:** shown when at least 3 records share most of the prospect's values and at least 40%
  of those were lost or churned for fit reasons [pack default].

## 6. Backtest

5-fold cross-validation. Inside each fold the attributes are **chosen and weighted** on the other
four folds only, then the held-out records are scored. Per tier the report shows raw win rate,
win rate leaving out situational losses (competitor, timing; unclassified losses still count), retention among customers, and the share lost or
churned for fit reasons.

The backtest passes only when [pack default]:
- tiers with fewer than 20 records are ignored;
- retention in the top tier is at least 10 points above the bottom tier;
- that gap is larger than the largest gap from 5 runs of the same procedure on shuffled outcomes
  (fixed seeds), so noise can't pass;
- fit failures are at least 5 points lower in the top tier than the bottom tier.

The report also shows, per tier, the median sales cycle and the median deal size of won deals
(ARR, else amount), when the customer file has them; otherwise "not assessed". They are
descriptive only and don't affect the pass, prompted by the idea that Tier 1 should also close
faster and bigger.

**Intervals.** Every rate per tier (win rate, retention, fit failures) is shown with its n and a
95% Wilson score interval [convention]; under 30 records [pack default] (`small_sample`) is marked
"small sample". Wilson rather than the plain normal interval because it stays inside 0-100% and
behaves at small n and at rates near 0 or 1.

**Verdict: passed, inconclusive or NOT passed.** `passed` is unchanged. The report says
"inconclusive" instead of "NOT passed" only when all of these hold: retention is the only failing
check, Tier 1 retention is above Tier 3, the gap beats the shuffled outcomes, the 95% intervals
of Tier 1 and Tier 3 retention overlap, and they still allow a gap of the full margin (Tier 1's upper
bound minus Tier 3's lower bound is at least `retention_margin`). Then the shortfall against the margin is smaller than the
sample can resolve, so "failed" would claim more than the data shows; "passed" would too. A gap that
points the wrong way, a noise-level gap, or rising fit failures stay "NOT passed". Inconclusive is
not a pass: the tiers are still not for routing, and `backtest.passed` stays false. When the test
passes but the intervals overlap, the report says the pass rests on the point estimates. The
thresholds were not changed for this.

The report prints the real gap, the five shuffled gaps and the verdict. When the backtest fails,
or the IV floor was lowered, it prints "The model is weak" and recommends not routing on the
tiers yet. Without lost deals, win-rate checks are "not assessed". Best customers landing in
Tier 1-2 are flagged under 60% [pack default], after MadKudu's recall scale [vendor].

Clay's guide backtests on 30-50 wins plus as many losses [vendor]; under 30 won deals the report
says "indicative only". Pedowitz checks that conversion steps up by tier using only the data known
at scoring time [practitioner]. Firmographics in an export are usually today's values, not the
values at signing. Say so when that applies.

## 7. Expected value (optional)

On when the prospect file has `potential_arr`; without it the outputs are unchanged.

```
headroom     = max(0, potential_arr - current_arr)        # current blank: 0, or the matched customer's ARR
win_chance   = (wins at stage + m x p) / (closed at stage + m)
expected_arr = headroom x win_chance
```

Wins are customers (active or churned) with that `relationship_stage`; closed adds lost deals with
it; p is the overall win rate across every staged deal; m = 10 deals [pack default]
(`win_chance_prior`). The pull toward p keeps a stage with three deals from claiming 100%. A
prospect with no stage, or a stage not in the history, takes its tier's win rate from the backtest;
an "Enrich first" prospect takes the overall win rate. `win_chance_n` is the number of closed deals
behind the chance. The stage on customers should be the stage when the deal was signed, not today's:
a stage set after the sale inflates its win chance (the same look-ahead as with firmographics). Without lost deals there is no win rate, so only headroom is filled in.
Existing customers get headroom only: new-logo history says nothing about expansion odds.

`expected_rank` orders Tier 1-3 and "Enrich first" prospects by expected ARR (ties: fit score, then
ID). The report shows the top 10 by expected value next to the top 10 by fit, and the stage table
with raw rates and their 95% intervals. Fit and expected value stay separate lists, like fit and
engagement.

## 8. Lost reasons that set a segment apart

With a lost-deals file, `lost_reasons.csv` lists, per competitor, industry and employee band, each
reason's share of the segment's lost deals minus its share of all other lost deals (the pooled rest),
shown as "N of M" both ways. A reason needs at least 2 deals and 5% [pack default]
(`lost_reason_min_share`) of the segment's losses. Within a competitor, a reason that only says
"competitor" or "went with" is left out, as it is true by definition. Rows are sorted by the
difference; the report shows the top 10 positive ones and marks segments with under 30 lost deals
as a small sample. The idea is seed-scout's "weak point" (a theme's share of one app's low reviews
minus the pooled share of the others) [practitioner, MIT].

## 9. A rep's ranking vs the fit ranking

`--compare-list rep_ranked.csv` reads a list with a prospect ID, domain or company, and optionally a
rank (`rank`, `priority`, `position`; else file order) and a reason (`reason`, `notes`, `why`,
`comment`). Rows match on ID, then domain, then company name; unmatched rows are counted. Over the
accounts on both lists the report gives Spearman's rank correlation (Pearson on average ranks, so ties
are fair; under 3 accounts "not assessed") [convention] and the 10 biggest disagreements, with the fit
reasons and the rep's reason side by side. Ranks are positions among the accounts on both lists.
Everything is in `rank_comparison.csv`, sorted by the size of the gap.

## 10. CSV formula safety

In every CSV the skill writes, a text cell that starts with `=`, `+`, `-`, `@`, a tab or a carriage
return gets a leading `'`, so a spreadsheet shows it rather than running it (an account named
`=HYPERLINK("x")` stays text). Numbers, and text that is only a number such as `-12%`, are left as
they are.

## 11. Enrichment priority

`priority = attribute IV x share of prospects missing it`, counting only prospects that can be
routed (not Excluded, not "Check record"). The highest-priority gaps come first,
each with where to get the data by type. Fields readable from a company's own website (business
model, use case, company type) may be inferred by the agent and labelled `inferred`.

## Config keys (all optional)

Unknown keys stop the run with a JSON error, so a typo can't be silently ignored.

| Key | Default | Label |
|---|---|---|
| `best_share` | 0.4 | [pack default] |
| `weights` | best 1.0, other_active 0.3, competitor_loss_positive 0.3 | [pack default] |
| `group_weights` | not_fit 1.0, partial_fit 0.5, unknown 0.2, situational 0 | [pack default] |
| `tiers` | tier1 70, tier2 50 | [pack default] |
| `iv_keep`, `iv_floor` | 0.10, 0.02 | [convention] |
| `min_attrs`, `max_attrs` | 3, 5 | [practitioner] |
| `min_coverage` | 0.4 | [pack default] |
| `min_wins` | 30 | [vendor] |
| `unknown_reason_flag` | 0.30 | [pack default] |
| `min_confidence` | 0.5 | [pack default] |
| `exclude` | none | user rule |
| `competitor_domains` | none | user rule: domains, matched after normalising, subdomains included |
| `drop_attributes` | none | user rule: attribute names (`size_band`, `tech:Stripe`) or labels (`employees`) |
| `backtest` | min_tier_records 20, retention_margin 0.10, fit_failure_margin 0.05, shuffles 5, capture_flag 0.60 | [pack default] |
| `tier_share_range` | 0.15-0.35 | [vendor] |
| `cutoff_targets` | tier1 0.12, tier12 0.30 | [pack default] |
| `cutoff_min_prospects` | 20 | [pack default] |
| `worst_value_woe` | -0.7 | [pack default] |
| `small_sample` | 30 records | [pack default] |
| `win_chance_prior` | 10 deals | [pack default] |
| `lost_reason_min_share` | 0.05 | [pack default] |
| `currency` | none | user rule: ISO code of the amounts when the files state none (`--currency` wins). Shown as $, € or £, else the code before the figure; no sign when the files mix currencies; $ when none is stated, and the report says so |
