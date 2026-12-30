# Feedback themes: inputs and the prep run

Every input with its columns, how accounts are matched, and the prep run that maps your names. Paths are relative to the skill's folder.

## Inputs

| Input | Required | What it holds |
|---|---|---|
| Feedback | Yes | `--feedback`: one row per item. `id`, `date`, `text`, and `account` or `account_domain`. Used when present: `source` (ticket, call, survey…), `label` (your tag), `product_area`, `severity`. |
| Accounts | Optional | `--accounts`: `account` or `account_domain`, `arr`, `currency`, `segment`, `plan`, `renewal_date`. Without it, themes are ranked by accounts and revenue is not assessed. |
| Lost deals | Optional | `--lost-deals`: `deal_id`, `loss_reason`, and when present `account`, `amount`, `currency`, `loss_detail`, `close_date`. |
| Entitlements | Optional | `--entitlements`: `feature`, `plans` (the plans that include it, separated by `;`). Without it, gap or gated is not assessed. |
| Releases | Optional | `--releases`: `feature`, `release_date`. |
| Theme map | Recommended | `--themes`: each theme's labels, keywords and the feature name it maps to. Without it, each label is a theme. |
| Objections | Optional | `--objections`: revops-call-notes-to-crm's `objections.csv`. No dates, so it counts in themes but not trends. |
| Config | Optional | `--config`: home currency and rates, renewal window, plan order, which loss reasons mean product fit, your source names. `templates/config.json` lists every key. |
| Company profile (`--profile`, JSON) | Optional | The audit's `profile.json` (`segments`: size, motion, pricing model, offering, deal complexity, data sensitivity, market focus; an axis left out is not guessed). `report.md` then opens with "For a company like this": the wiki's lines for those segments on what this run found, the closest worked case with why it applies and what differs, and what was adapted (also in `profile_tailoring.json`). It picks and orders wiki text: adapt the wording to the company yourself and never call it an exact fit. |

Accounts are matched by domain, then by name (case and punctuation ignored). A feedback row that gives both links
them, so an account file with names only still matches.

## Your names: the prep run

```bash
python3 scripts/feedback_themes.py --prep --feedback feedback.csv [--accounts accounts.csv] \
  [--lost-deals lost_deals.csv] --out prep/
```

It reads the headers and label values and analyses nothing. `prep.md` lists the columns it matched, your labels with
counts, your source names, plans and loss reasons. `themes.proposed.json` turns each label into a theme. Merge
labels that mean the same thing, add keywords for items with no label, and set `feature` where the entitlement file
names the feature differently. Confirm the plan order and which loss reasons mean product fit in the config.

