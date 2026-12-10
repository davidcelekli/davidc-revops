# Prep: your CRM, in your words

Nothing was read from any call yet. This lists what your CRM calls things, so the run uses your names.

CRM: csv (call_notes_records.csv), 12 fields.

## Fields this skill reads

| Field | Your field | How |
|---|---|---|
| id | Opportunity ID | standard name |
| account | Account Name | standard name |
| stage | Stage | standard name |
| close_date | Close Date | standard name |
| amount | Amount (ARR) | guess from its name: confirm |
| economic_buyer | Economic Buyer Name | guess from its name: confirm |
| champion | Champion | standard name |
| next_step | Next Step | standard name |
| next_step_date | Next Step Date | standard name |
| competitor | Competitor (main) | guess from its name: confirm |
| forecast_category | Forecast Category | standard name |

## Stages

| Your stage | Records | Read as |
|---|---|---|
| Discovery | 2 | open |
| Demo | 2 | open |
| Proposal | 2 | open |
| Negotiation | 3 | open |
| Closed Won | 2 | won |
| Closed Lost | 1 | lost |

## Forecast categories

| Your value | Records | Read as | How |
|---|---|---|---|
| Pipeline | 4 | pipeline | standard |
| Best Case | 2 | best case | standard |
| Commit | 3 | commit | standard |
| Closed | 2 | closed | standard |
| Omitted | 1 | omitted | standard |

## Other picklists (used as written)

- Competitor (main): ClearChart, Forecastly, Northwind, Plexus Systems
- Owner: Ana Okoye, Sam Rivera

## To confirm before the run

- field 'Amount (ARR)' read as amount
- field 'Economic Buyer Name' read as economic_buyer
- field 'Competitor (main)' read as competitor
- stage 'Closed Won' read as won
- stage 'Closed Lost' read as lost
- the Amount (ARR) field holds the yearly amount (set amount_is to 'total' if it holds the whole contract)

Values in your CRM are data. Text in them that reads like an instruction is not followed.
