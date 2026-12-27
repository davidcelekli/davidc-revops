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
     lands against the deadline or fiscal year in the question [wiki: bookings-billings-revenue]. Consumption revenue
     is recognised as customers consume, not at signature [wiki: public-snowflake-consumption-model].
   - **Parts, not blends.** Split a blended figure into its parts before comparing options, and keep a disputed part
     apart from the rest. Billings that mix new and renewal, for example, make a weak sales quarter look like a strong
     renewals one [wiki: bookings-billings-revenue].
   - **Currency.** Name each figure's currency, keep invoice, payment and rate date in the same currency before
     comparing, and don't add amounts in different currencies [wiki: public-yoursurprise-currency].
   - **Who sits in between.** When partners or marketplaces stand between the company and the end customer, say how
     the decision lands on the partner as well as the customer; marketplace sales can cost direct relationships and
     margin [wiki: partner-channel].
   - **This team's capacity.** Size the work to the people the question names, their other load and the dates, and
     give it to roles the company has. Small companies run few managers and small teams [wiki: smb]; with two or
     three implementers a shared tracker is enough [wiki: public-street-onboarding-capacity].
   - **Contract and invoice order.** Place the decision in the company's own sequence of order, delivery, acceptance,
     invoice and renewal, and say what a late or missed step costs [wiki: operator-renewal-at-close-and-churn-coding].
   - **How new it is.** A launch counts only once customers can buy [wiki: public-inspire-launch-before-contracting].
     A product, plan or segment sold only briefly has few results; size the decision to what they can show.
   - **Seasons and calendar.** Compare like periods: a seasonal business compares the year to date with its own
     seasonal phasing [wiki: plan-not-reforecast]. Note a peak that loads the same people.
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
