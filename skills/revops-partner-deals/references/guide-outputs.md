# Outputs and the review sheet

Every output file and the format of the review sheet. Paths and commands in it are relative to the skill folder, as in SKILL.md.

## Outputs

Hand back the `partner-deals/` folder and a summary in chat:

1. **`report.md`**: the rules used (yours or default), findings, partner credit in numbers, a per-partner table,
   conflicts, credit and discount questions, registrations to act on, and data notes.
2. **`registrations.csv`**: per registration, its protection window and how it was worked out, the reference date,
   whether it was active, business days to decision, verdict and flags.
3. **`conflicts.csv`**: overlapping registrations with the first to register, several sourced on one opportunity, and
   registrations after the pipeline.
4. **`credit_checks.csv`**: per opportunity, its source and credit class, the registrations behind it, which were
   active, discount, private offers, bookings and flags.
5. **`reconciliation.csv`**: registration to opportunity to booking, with amounts and differences.
6. **`proposals.csv`**: suggested changes for a person to approve. Never written to a CRM or a portal.
7. **`partner_deals_summary.json`**: findings with id, severity, metric, definition, value, threshold, source and the
   records behind each, plus a `metrics` block.

**The review sheet:** at most 10 items, largest amount first. For each:
- the record;
- what the records say and what the rule says;
- the one question that settles it;
- who answers it (channel manager, deal desk, finance).

Then the conflicts in one table. Close with process fixes that repeat across items, each with an owner and the measure
that shows it worked. Examples: "registration ID required on partner-sourced opportunities", or "expiry alert 14 days
before close".
