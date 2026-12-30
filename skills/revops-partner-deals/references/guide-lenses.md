# Lenses, examples and grounding

How programme type, credit type, segment and deal type change the reading, the sample-data example run, and the wiki pages the skill is grounded in. Paths and commands in it are relative to the skill folder, as in SKILL.md; `tools/` is at the repo root.

## Lenses

- **Programme type.** A vendor-run resale programme (term, first to register, discounts) and a cloud marketplace
  co-sell (private offers, co-sell IDs, visibility-only) fail differently. Read the PD-MKT and PD-REC findings first
  for marketplace-heavy partners.
- **Sourced vs co-sell.** Sourced credit is the one worth disputing: it sets the source field and usually the larger
  discount. Co-sell needs fewer checks.
- **Segment.** Small deals often sit under a programme's floor. Set `min_amount` instead of flagging every small
  discount.
- **New business vs renewal.** Renewals raise incumbency questions. In one published programme, flat renewals earn no
  registration discount at all.

## Examples

`examples/` is the output of the sample data, an invented vendor and invented partners. Run from this skill's folder:

```bash
python3 scripts/partner_deals.py --registrations sample-data/registrations.csv \
  --opportunities sample-data/opportunities.csv --bookings sample-data/bookings.csv \
  --config sample-data/config.json --as-of 2026-12-15 --out examples
python3 scripts/partner_deals.py --prep --registrations sample-data/registrations.csv \
  --opportunities sample-data/opportunities.csv --bookings sample-data/bookings.csv --out examples/prep
```

`tools/make_partner_deals_data.py` (repo root) regenerates the sample data and documents each planted finding and
decoy. The tests fail if `examples/` is stale. `bench/partner_deals_ab.py` scores the skill against the planted truth
next to accept-all, refuse-all and an oracle.

## Grounded in

- Pipeline credit disputed: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/pipeline-credit-disputed.md
- Quote, order and invoice don't match: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quote-order-mismatch.md
- Unclear discount authority: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/unclear-discount-authority.md
- SLA breaches not tracked: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/sla-breaches-not-tracked.md
- Booked deal differs from contract: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/booked-deal-differs-from-contract.md
- Sourced pipeline share: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/sourced-pipeline-share.md
- Deal desk: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/deal-desk.md
