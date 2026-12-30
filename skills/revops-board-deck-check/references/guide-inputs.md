# Board deck check: inputs, definitions and the prep run

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

This holds the full input table, how metric definitions and windows are judged, the templates, and the prep run with every config key, moved verbatim from SKILL.md.

## Inputs

| Input | Needed? | Notes |
|---|---|---|
| The document | To check | Markdown or plain text. Export a deck, Word file or PDF to text first. |
| `claims.json` | To check | You write it from the document (format below). |
| Data folder | To check | The files the numbers should come from: CSV exports, or the other skills' output folders (`pipeline_summary.json`, `deal_desk_summary.json`, ...). Claim paths are relative to it. |
| Skill outputs | To build | Any of: `revops-pipeline-health-forecast`, `revops-deal-desk`, `revops-crm-data-audit`, `revops-icp-scoring`, `revops-territories` and `revops-renewals` output folders, and a folder with the revenue CSVs (`revenue_retention.csv`, `revenue_arr_bridge.csv`, `revenue_targets.csv`, `revenue_at_risk.csv`). Their quarters are fiscal quarters, with or without FY. |
| `commentary.json` | Optional, to build | The narrative, written with the user: situation, findings, resolution, recommendations, asks. Numbers only as `{{placeholders}}`. |
| Config | Optional | Tolerance, fiscal year start, your column and section names (below). |
| `definitions.json` | Optional | `--definitions` on either script: the company's metric dictionary, `{"definitions": [{"name", "aliases", "formula", "window", "owner", "source", "basis", "caveat"}]}`. Adds metrics or overrides the built-in ones (below); only its entries count toward definition coverage. |

**Definitions and windows.** A number can follow from its file and still not mean what the sentence
says. The checker knows the agreed formula and window of the board metrics (NRR and GRR: cohort,
trailing 12 months; net new ARR, magic number, burn multiple, CAC payback, Rule of 40, quick ratio:
formula stated, any window; runway, ARR per employee, LTV, LTV:CAC and logo churn rate: formula and a
caveat printed with the claim) and their aliases ("NRR", "net dollar retention", "NDR" are one metric).
The window comes from a `window` column in the data rows the claim reads, a `window` key in a JSON
output, or `"window"` in the claim's source. A retention number on another window, or with no
window anywhere, is PARTIAL however exactly it matches, and so is a retention target. Aliases share
one conflict group. `claim_check.md` reports metric-definition coverage as the wiki defines it: of
the distinct metric names shown in the document, how many have an entry in the company's
`definitions.json` with a formula, an owner and a source. The pack's built-in definitions don't
count (they are listed as a starting point); interval bounds and sample sizes (a claim's `"role"`:
`interval_low`, `interval_high`, `sample_size`, or a name ending "interval low/high") and claims
whose quote isn't in the document are not counted. Inclusions and exclusions are not checked
separately: write them into the formula.
If your company really reports NRR on a quarter, say so in `definitions.json`; the pack then says
"for 2026-Q4 alone". LTV and LTV:CAC also need their churn basis stated (a `basis` column or JSON key, or
`"basis"` in the claim's source: "logo churn 1.5% a month, trailing 12 months", or "24-month LTV"); without
one they are PARTIAL however exactly they match. A board metric whose input isn't in the data (no cash
file for runway) is UNVERIFIED, never estimated.

Header-only templates: `templates/claims.json`, `templates/commentary.json`. Pack layouts:
`templates/qbr.json`, `templates/board_pack.json`, `templates/board_deck.json`.

## Your names: the prep run

```bash
python3 scripts/check_claims.py --prep --data data/ --out prep/
python3 scripts/build_pack.py --prep --pipeline pipeline-report/ --revenue revenue/ --out prep/
```

The first lists each data file's columns and label values and the skill outputs' top-level keys, so you
can write claims against real column names. The second lists every number a pack can show, with its
`{{placeholder}}` name, value and source, so commentary can quote them. Both write `prep.md` (for the
person), `prep.json` and `config.proposed.json`. Ask the user about every line under "To confirm" in one
message (which column dates each row, whether an amount is yearly or whole-contract, the fiscal year start,
who owns each recommendation); don't settle them yourself.

One config file serves both scripts; each uses the keys that apply to it.

| Key | What it does |
|---|---|
| `columns` | `{"Close Date (UTC)": "close_date"}`: read your header as that name in claim specs. |
| `names` | Your words in the reports: verdicts (`{"FALSE": "Wrong"}`) in `claim_check.md`, section titles (`{"Risks": "Watch list"}`) in the pack. JSON and CSV keep the standard names. |
| `percent_tolerance_pt` | The most a percent may be off and still be TRUE; the written precision can tighten it. Default 0.5 points [pack default]. |
| `fiscal_year_start_month` | 1 to 12; default 1. A fiscal year is named for the year it ends in. When it isn't 1, a source that writes fiscal quarters without FY needs `"quarters": "fiscal"` (see `references/method.md`). |
| `small_sample_n` | Rates under this many deals are marked "small sample". Default 30 [pack default]. |
| `currency_symbol`, `summary_word_limit` | Builder only: `$`, `€` or `£`; executive summary limit, default 475 words [pack default]. |
