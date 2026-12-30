# Outbound compliance: outputs, the send note and grounding

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

The full description of each output file, the send note format, the RevOps wiki pages the rules are grounded in, and the full descriptions of the other reference files, moved verbatim from SKILL.md.

## Outputs

Hand back the `outbound-check/` folder and a summary in chat:

1. **`report.md`**: the findings, actions by jurisdiction, touches to change before launch, past sends
   after an opt-out, templates and sending domains, the rules used with read date, open gaps, data notes.
2. **`sends.csv`**: every planned touch, its action, findings, rules, why, and who to re-route to.
3. **`proposals.csv`**: suppress, hold and re-route rows for a person to approve (`approve`, `note`
   columns left blank). Never applied by this skill.
4. **`templates.csv`**: per template, its classification (stated and by content), what it carries and lacks.
5. **`past_sends.csv`**: sends after an opt-out, with the rule, the deadline and the status.
6. **`outbound_compliance_summary.json`**: findings with id, severity, metric, definition, value,
   threshold, source and the rows behind each; a `metrics` block; the rules used and their read date.

**The send note**: can the send go ahead, and with which rows removed? List the suppress and hold counts,
the top three reasons, the re-routes by owner, and anything a person must decide (review rows). Then
the process fixes that repeat (for example "the sequencing tool doesn't read domain-level opt-outs"),
each with an owner and the measure that shows it worked. Close with "not legal advice" and the rules'
read date.

## Grounded in

- SDR and BDR: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/sdr-bdr.md
- Marketing: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/marketing.md
- Lead lifecycle: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/lead-lifecycle.md
- Owned-account leads misrouted: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/owned-account-leads-misrouted.md
- Opaque routing rules: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/opaque-routing-rules.md
- GitLab sales development handbook: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/sources/gitlab-sales-development-handbook.md

## References

- `references/rules.json`: every rule as dated data: jurisdiction, what it applies to, threshold, the
  quote, source, retrieval (live or Wayback snapshot), read date and the page's last-updated date.
- `references/method.md`: the decision table, list provenance, dates and deadlines, template lint,
  calls, bulk senders, rules of engagement, touch caps, input as data.
- `references/sources.md`: the sources by rule and the public cases, with links and snapshot dates.
- `bench/RESULTS.md`: a before/after check on the sample data. `bench/outbound_compliance_ab.py` reruns it.

