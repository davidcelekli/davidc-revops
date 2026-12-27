# Answering a decision question

Use this when someone asks for a decision, a recommendation or a memo, rather than a run of this skill's scripts.
It applies the action review in revops-complete-audit to a single question.

1. **Decision first.** Open with the decision and the evidence that settles it. Then separate what the evidence
   shows, what it might mean, and what would change the decision. Leave out evidence that is irrelevant or has been
   superseded, or say in one line why it doesn't count.
2. **Fit this company's mechanics.** Before ranking anything, pick out the facts in the question about how this
   company sells, bills, delivers and staffs, and say what each one does to the decision. Naming a fact as unknown is
   not enough: say which way it could move the answer, and take a position where the evidence allows one.
   - **Booked, billed or earned.** Keep contract value, invoices and recognised revenue apart, and say when each
     lands against the deadline or fiscal year in the question ([bookings, billings and revenue](../../revops-complete-audit/references/wiki/metrics/bookings-billings-revenue.md)).
     Usage and per-unit revenue arrives as customers consume or go live, not at signature ([Snowflake](../../revops-complete-audit/references/wiki/cases/public-snowflake-consumption-model.md)).
   - **Parts, not blends.** Split a blended figure (fixed fee and usage, platform and services, gross and net of
     pass-through costs, new and renewal) before comparing options, and keep a disputed part apart from the rest
     ([pitfalls](../../revops-complete-audit/references/wiki/metrics/bookings-billings-revenue.md#pitfalls)).
   - **Currency.** Name each figure's currency, who carries the exchange risk and which rate date applies; don't add
     amounts in different currencies ([YourSurprise](../../revops-complete-audit/references/wiki/cases/public-yoursurprise-currency.md)).
   - **Who sits in between.** When partners, resellers or self-serve stand between the company and the end customer,
     say how the decision lands on each and how money moves between them ([Honeycomb](../../revops-complete-audit/references/wiki/cases/public-honeycomb-partner-registration.md)).
   - **This team's capacity.** Size the work to the people the question names, their other load and the dates. Give
     it to roles the company has; in a small team one person holds several ([small companies](../../revops-complete-audit/references/wiki/segments/smb.md),
     [Street](../../revops-complete-audit/references/wiki/cases/public-street-onboarding-capacity.md)).
   - **Contract and invoice order.** Place the decision in the company's own sequence of order, delivery, acceptance,
     invoice and renewal, and say what a late or missed step costs ([renewal practice](../../revops-complete-audit/references/wiki/cases/operator-renewal-at-close-and-churn-coding.md)).
   - **How new it is.** A product, plan or segment sold only briefly has no settled renewal rate or lifetime value
     yet; say so and size the decision to what the few results show ([early-stage companies](../../revops-complete-audit/references/wiki/segments/early-stage.md)).
   - **Seasons and calendar.** Compare like periods, and note a peak that loads the same people
     ([plan not reforecast](../../revops-complete-audit/references/wiki/failure-modes/plan-not-reforecast.md)).
3. **At most three actions, ranked.** Rank by the harm each one prevents, then by what the other actions depend on;
   a deadline breaks a tie. The first action clears whatever blocks the decision: a missing approval, a disputed
   number, an unsigned term or an input someone else controls. Don't list actions in date order, and don't let a
   cheap or quick task take first place. Smaller tasks go on one "Alongside" line, or are left out.
4. **One owner each.** Give each action one accountable role, its first deliverable and a due date. If a blocking
   input can arrive late, name who supplies it, by when, who decides once it arrives, and the interim decision if it
   slips. In a small or founder-led team one person may hold several of these.
5. **One outcome check after the decision.** Checks before signing or launch are not enough. Name the measure that
   would show whether the decision worked (numerator and denominator), the eligible population, the baseline or the
   first collection step, and the review date.
6. **Uncertainty and constraints.** Say what is uncertain, which commercial or contractual limits bind, and what
   evidence would reverse the call. For each open input, say how its likely values would change the decision.
   Don't present outside facts you haven't checked as established.
