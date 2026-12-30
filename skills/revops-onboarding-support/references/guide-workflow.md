# Onboarding and support: scope and full workflow

Paths in backticks are relative to the skill folder (the one holding SKILL.md), not to this file.

What the skill covers, the full workflow with every check definition read in step 3, the lenses and the wiki pages it is grounded in, moved verbatim from SKILL.md.

## What the skill answers

Answer one question from a company's own exports: do won customers get provisioned, onboarded to first value
and supported at the service level their tier was promised? It covers the handoff at closed won (the package,
the CSM, provisioning), onboarding (kickoff, success plan, first value, exit) and support (tickets per account
by tier, first response against target, AI resolution). Every finding names its metric and definition, the
threshold with its source, and the file rows behind it. A section without its input file says "not assessed".

The skill reads files only. It never provisions anything, never changes a CRM, help-desk or billing record,
and never contacts a customer or a team.

## Workflow

1. **Check the files.** Tell the user which sections will be "not assessed" and what unlocks them (no
   provisioning file: no time to provision, and onboarding starts at the contract start; no tickets: no support).
2. **Run:**
   ```bash
   python3 scripts/onboarding_support.py --deals deals.csv [--provisioning provisioning.csv] \
     [--onboarding onboarding.csv] [--handoff handoff.csv] [--tickets tickets.csv] [--accounts accounts.csv] \
     [--as-of YYYY-MM-DD] [--config config.json] --out onboarding-support-report/
   ```
   On the invented sample (from this skill's folder):
   ```bash
   python3 scripts/onboarding_support.py --deals examples/data/deals.csv \
     --provisioning examples/data/provisioning.csv --onboarding examples/data/onboarding.csv \
     --handoff examples/data/handoff.csv --tickets examples/data/tickets.csv --accounts examples/data/accounts.csv \
     --config examples/data/config.json --as-of 2026-12-01 --out examples/output
   ```
   The same command (and `--prep --deals ... --tickets ... --accounts ... --out examples/prep`) regenerates
   `examples/`; a test fails when they are stale. `tools/make_onboarding_support_data.py` (pack root) rebuilds
   `examples/data/`.
3. **Read the report critically before writing anything.** `## Findings` counts each check by severity, then
   one section per area, then every finding with its value, threshold, source and rows.
   - **Won without provisioning** (high): won in the last 90 days, past its provisioning service level (the same
     business day for standard products [operator]; 10 business days for custom ones [pack default]), and no
     completed record. A failed automatic record is not a completion. Future starts, self-serve, renewals and
     reversed bookings are left out. Quote the list with owners, not only the rate.
   - **Time to provision** counts business days from the later of close and contract start; provisioned before
     the start is 0, and a start on a weekend or holiday counts from the next business day. Medians and p90 are split standard vs custom and automatic vs manual.
   - **Onboarding** starts at the later of contract start and provisioning. Time to value and duration are by
     product type and tier, with the share that reached first value by its target date. A first value recorded
     on the go-live date with a go-live event is a **Check**: confirm it is a use-based event. When one target
     covers every product type the report says so: integration products need their own.
   - **Handoff:** placeholders (TBD, see notes, -) are missing; "None" and "n/a" are answers. Usage terms,
     approvals for non-standard terms and the technical environment are required only where they apply;
     expansions carry Part A only.
   - **Support:** a first response is the first human reply. An automatic acknowledgement never stops the clock;
     an AI reply does only if the config says so. Breaches are counted on the tier's clock (weekdays by default:
     a Friday-night ticket answered early Monday can be inside an 8-hour target). An unanswered ticket past due
     is a breach; one not yet due is pending. Compliance is judged against 95% only with 20 or more tickets due.
   - **AI:** quote the automation rate (resolved without a person over all conversations), never the vendor's
     resolution rate alone; read the repeat-contact share next to it.
   - **Currencies:** revenue share needs one currency; mixed accounts make it "not assessed".
4. **Write the deliverables** from the report and the CSVs. Every target here is one company's own or a pack
   default; no published benchmark exists for time to provision, won without provisioning, time to value or
   onboarding duration. Say which one a number is measured against.

## Lenses

| Lens | Detected from | What changes |
|---|---|---|
| Product type (seat, workflow, API, data) | `product_type` | first-value and onboarding targets per type; the technical environment is required for API and data handoffs |
| Standard vs custom delivery | `custom` | provisioning service level (same day vs 10 business days) |
| Seat vs usage pricing | `pricing_model` | usage, hybrid and credit deals must have metering live by the start date; usage terms join the handoff |
| PLG, sales-led, hybrid | `motion` | self-serve deals leave provisioning and handoff checks (the product provisions them); support still counts their tickets, which is where a hybrid book's low tiers flood the queue |
| Customer tier and company size | `tier` | response target and clock per tier; CSM before close for the tiers in `csm_before_close_tiers`; ticket share vs revenue share per tier |
| Region and contract clock | config `timezone`, `holidays`, `support_clock` | business, weekday or calendar hours; one zone per run |

## Grounded in

- Closed-won handoff (provisioning, kickoff, CWH questions): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/closed-won-handoff.md
- Onboarding and implementation (success plan, first value, targets by product): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/onboarding-implementation.md
- Customer support (tiers, ticket share, AI automation rate): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/customer-support.md
- Handoffs (service levels between teams, breaches): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/connective/handoffs.md
- Closed-won handoff package (the template): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/closed-won-handoff-package.md
- Won without provisioning (metric): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/won-without-provisioning.md
