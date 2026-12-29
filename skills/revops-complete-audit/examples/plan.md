# RevOps audit plan: Northwind Analytics (simulated sample company)

Profile: Horizontal SaaS, Hybrid motion, Hybrid pricing, Inside sales, Mid-market, Product-led growth (PLG), Sensitive data, Simple deals, Software platform.

294 questions to ask, 19 skipped for this profile. Questions come from the wiki; each line names the page that owns it. Mark a failure mode as heard only when the answer or the evidence shows it.

## 1. Marketing and demand

### Marketing

Page: `references/wiki/areas/marketing.md`

- **MKT-Q01** How much do you spend on marketing, and on sales and marketing together, as a share of revenue? What do you compare it with?
  - Listen for: Marketing measured on lead volume (`marketing-measured-on-lead-volume`)
  - Follow-up: ask for the benchmark's population and date.
- **MKT-Q02** What is your CAC payback, by segment, and is it calculated on revenue or gross margin?
  - Listen for: Marketing measured on lead volume (`marketing-measured-on-lead-volume`)
- **MKT-Q03** What is marketing's target: leads, MQLs, pipeline or revenue?
  - Listen for: Marketing measured on lead volume (`marketing-measured-on-lead-volume`)
  - Follow-up: if "MQLs", ask MKT-Q04.
- **MKT-Q04** What share of last quarter's MQLs did sales accept, and how many became opportunities?
  - Listen for: Marketing measured on lead volume (`marketing-measured-on-lead-volume`); Stale scoring model (`stale-scoring-model`); Undefined lifecycle stages (`undefined-lifecycle-stages`)
- **MKT-Q05** How do you record who sourced an opportunity and which channel it came through? Can a later touch or an import overwrite it?
  - Listen for: Pipeline credit disputed between teams (`pipeline-credit-disputed`)
- **MKT-Q06** Show me pipeline by source for the last four quarters. Do marketing, sales and finance agree with the numbers?
  - Listen for: Pipeline credit disputed between teams (`pipeline-credit-disputed`)
- **MKT-Q07** Which attribution model do your reports use, and how do you see influence before first contact?
  - Listen for: Pipeline credit disputed between teams (`pipeline-credit-disputed`)
- **MKT-Q08** Which funnel benchmarks do you quote, and how are their stages defined?
  - Listen for: Undefined lifecycle stages (`undefined-lifecycle-stages`)
- **MKT-Q09** What is your free-to-paid conversion within six months, and what makes a sign-up worth a sales conversation?
  - Listen for: Self-serve and sales run as separate funnels (`self-serve-and-sales-split`)
- **MKT-Q10** When a demo request arrives tonight, who gets it and how fast?
  - Listen for: Slow or untiered lead response (`slow-untiered-lead-response`)
- **MKT-Q11** How much of the plan covers existing customers, and how do partner-sourced leads reach the CRM?
  - Listen for: Pipeline credit disputed between teams (`pipeline-credit-disputed`)
- **MKT-Q12** Which countries do you email, and what consent basis do you record for each contact, with its date and source?
  - Listen for: Outbound sent without a consent check (`outbound-without-consent-check`)
- **MKT-Q13** When someone unsubscribes in one tool, how fast does every other sending tool stop emailing them?
  - Listen for: Opt-outs not honoured in time (`opt-outs-not-honoured`)
- **MKT-Q14** Which domains send in bulk, and are they authenticated with SPF, DKIM and DMARC? Do marketing emails carry one-click unsubscribe?
  - Listen for: Bulk email sent without meeting mailbox provider rules (`bulk-sender-rules-unmet`)

### Business development (SDR/BDR)

Page: `references/wiki/areas/sdr-bdr.md`

- **SDR-Q01** What happens in the first hour after a demo request? Show me the last ten and their first-touch times.
  - Listen for: Slow or untiered lead response (`slow-untiered-lead-response`)
- **SDR-Q02** What makes a meeting qualified, and where is that written?
  - Listen for: SDR handoff without agreed criteria (`sdr-handoff-without-criteria`)
  - Follow-up: if "the AE decides", ask SDR-Q03.
- **SDR-Q03** How does the AE accept a handed-off meeting, how fast, and what share were rejected last quarter?
  - Listen for: SDR handoff without agreed criteria (`sdr-handoff-without-criteria`)
- **SDR-Q04** What is an SDR's quota counted in: activities, meetings held, or meetings the AE converts?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`); SDR handoff without agreed criteria (`sdr-handoff-without-criteria`)
- **SDR-Q05** Which accounts may an SDR prospect, and what stops an SDR and an AE working the same account?
  - Listen for: Accounts held but not worked (`idle-owned-accounts`); Leads at owned accounts misrouted (`owned-account-leads-misrouted`)
- **SDR-Q06** What happens to a lead the SDR disqualifies for timing? When does it come back?
  - Listen for: No path back from nurture (`no-recycle-path`)
- **SDR-Q07** How did you decide how many SDRs to hire, and how does the plan handle ramp, promotion and attrition?
  - Listen for: Ramp and attrition left out of the plan (`unplanned-ramp-and-attrition`)
- **SDR-Q08** How much pipeline does each SDR create a year, and how many of their meetings become opportunities?
  - Listen for: SDR handoff without agreed criteria (`sdr-handoff-without-criteria`)
  - Note: conditional: skip if SDR-Q07 found no SDR team.
- **SDR-Q09** Which signals decide who an SDR contacts this week?
  - Listen for: SDR handoff without agreed criteria (`sdr-handoff-without-criteria`)
- **SDR-Q10** Do any AI agents answer, qualify or contact leads? How was their conversion compared with people before they went live?
  - Listen for: AI SDR deployed without a baseline (`ai-sdr-without-baseline`)
  - Follow-up: ask who reviews the agent's conversations and how often.
- **SDR-Q11** Which sign-ups or product accounts do SDRs contact, and what do they offer developers?
  - Listen for: Self-serve and sales run as separate funnels (`self-serve-and-sales-split`)
- **SDR-Q12** Before a sequence launches, how do you check that each contact's country and recipient type allow it, and where does a bought list's consent come from?
  - Listen for: Outbound sent without a consent check (`outbound-without-consent-check`)

### ICP, segmentation and territories

Page: `references/wiki/connective/icp-segmentation-territories.md`

- **ICP-Q01** Describe your best customers. Which fields in the CRM would let us find more of them?
  - Listen for: ICP not usable in data (`icp-not-in-data`)
- **ICP-Q02** How do you split the market into segments, and what does each segment's typical deal look like?
  - Listen for: Segments that don't predict the deal (`segments-dont-predict-deals`)
- **ICP-Q03** How are accounts divided among reps: round robin, geography, industry, named lists or a pool?
  - Listen for: Unbalanced territories (`unbalanced-territories`)
  - Note: conditional: skip if the company has one or two reps.
- **ICP-Q04** When territories were last drawn, what were they balanced on: past sales, potential or workload?
  - Listen for: Unbalanced territories (`unbalanced-territories`)
  - Note: conditional: skip if ICP-Q03 found no territories.
- **ICP-Q05** How many accounts can one rep own, and when does an account go back to the pool or to another rep?
  - Listen for: Accounts held but not worked (`idle-owned-accounts`)
- **ICP-Q06** How do BDR and AE ownership interact? Can both work the same account?
  - Listen for: Accounts held but not worked (`idle-owned-accounts`)
- **ICP-Q07** How did you decide how many SDRs, AEs and CSMs each segment gets? (The planning side is PLN-Q05.)
  - Listen for: Unbalanced territories (`unbalanced-territories`); Ramp and attrition left out of the plan (`unplanned-ramp-and-attrition`)
- **ICP-Q08** At what spend or usage does a self-serve account get a named rep?
  - Listen for: Segments that don't predict the deal (`segments-dont-predict-deals`)
- **ICP-Q09** When a customer spans two territories or industries, which team gets it?
  - Listen for: Leads at owned accounts misrouted (`owned-account-leads-misrouted`)
  - Note: conditional: skip if ICP-Q03 found no territories.
- **ICP-Q10** When did territories last change, and was it in the middle of a quarter?
  - Listen for: Unbalanced territories (`unbalanced-territories`)
  - Note: conditional: skip if ICP-Q03 found no territories.
- **ICP-Q11** Walk me through the last headcount plan. Did it start from the target, from rep capacity, or both? (Ask PLN-Q01 instead when auditing planning in full.)
  - Listen for: Unbalanced territories (`unbalanced-territories`); Quotas set top-down without a capacity check (`quota-without-capacity`)

### Lead lifecycle

Page: `references/wiki/connective/lead-lifecycle.md`

- **LLC-Q01** Show me your written definitions of each lead stage. Who signed off on them?
  - Listen for: Undefined lifecycle stages (`undefined-lifecycle-stages`)
- **LLC-Q02** What has to be true for a lead to become an MQL? What decides fit, and what decides engagement?
  - Listen for: Undefined lifecycle stages (`undefined-lifecycle-stages`); Stale scoring model (`stale-scoring-model`)
- **LLC-Q03** When was the scoring model or MQL threshold last tested against closed-won deals? What changed?
  - Listen for: Stale scoring model (`stale-scoring-model`)
  - Note: conditional: skip if LLC-Q02 found no scoring at all.
- **LLC-Q04** How do you tell what stage a lead is at from what a rep is doing with it? Show me both fields.
  - Listen for: Stage and status mixed up (`stage-and-status-mixed`)
- **LLC-Q05** What happens in the first hour after someone requests a demo? And after an ebook download?
  - Listen for: Slow or untiered lead response (`slow-untiered-lead-response`)
- **LLC-Q06** A lead arrives from a company that's already a customer. Walk me through who gets it.
  - Listen for: Leads at owned accounts misrouted (`owned-account-leads-misrouted`)
- **LLC-Q07** What happens to a lead that says "not now"? When, and how, does it come back?
  - Listen for: No path back from nurture (`no-recycle-path`)
- **LLC-Q08** What share of MQLs did sales reject last quarter, and for what reasons?
  - Listen for: Undefined lifecycle stages (`undefined-lifecycle-stages`); Stale scoring model (`stale-scoring-model`)
- **LLC-Q09** Which signups or product accounts reach sales, and on what usage signal?
  - Listen for: Stale scoring model (`stale-scoring-model`)
- **LLC-Q10** How do you record who sourced an opportunity, separately from the channel it came through?
  - Listen for: Undefined lifecycle stages (`undefined-lifecycle-stages`); Pipeline credit disputed between teams (`pipeline-credit-disputed`)
- **LLC-Q11** Walk me through the order in which your routing rules are checked. Where do they live, and who can change them?
  - Listen for: Routing rules nobody can explain (`opaque-routing-rules`)
- **LLC-Q12** How is a new lead matched to an existing account? What happens to one with a personal email address?
  - Listen for: Leads at owned accounts misrouted (`owned-account-leads-misrouted`)
- **LLC-Q13** Where does a lead go if it matches no rule, or arrives at 11pm on a Friday?
  - Listen for: Leads stuck unassigned (`unassigned-leads`)
- **LLC-Q14** How does your round robin handle time off, rep capacity and new hires?
  - Listen for: Uneven lead distribution (`uneven-lead-distribution`)
  - Note: conditional: skip if LLC-Q11 found one owner for all leads.
- **LLC-Q15** If the assigned rep hasn't acted within the SLA, what happens to the lead?
  - Listen for: Leads stuck unassigned (`unassigned-leads`); Slow or untiered lead response (`slow-untiered-lead-response`)
- **LLC-Q17** When territories or teams change, what happens to the leads that are already open?
  - Listen for: Routing rules nobody can explain (`opaque-routing-rules`)
  - Note: conditional: skip if LLC-Q11 found one owner for all leads.
- **LLC-Q18** Where does a product signup sit in your lifecycle, and how does it reach a person in sales?
  - Listen for: Self-serve and sales run as separate funnels (`self-serve-and-sales-split`)
- **LLC-Q19** What product events tell sales an account is ready, and is that scored per person or per account?
  - Listen for: Self-serve and sales run as separate funnels (`self-serve-and-sales-split`)
- **LLC-Q20** Who owns an account that already pays self-serve, and how is a rep credited when it grows?
  - Listen for: Self-serve and sales run as separate funnels (`self-serve-and-sales-split`)

## 2. Sales and deal execution

### CPQ and quoting

Page: `references/wiki/areas/cpq-quoting.md`

- **CPQ-Q01** How does a rep create a quote? Show me one from the last week, and where it is linked to the opportunity.
  - Listen for: Quotes built outside the CRM (`quotes-outside-the-crm`)
  - Follow-up: if "a template" or "a spreadsheet", ask CPQ-Q02.
- **CPQ-Q02** After a deal is won, who types what into billing and provisioning, and from which document?
  - Listen for: Quotes built outside the CRM (`quotes-outside-the-crm`); Quote, order and invoice don't match (`quote-order-mismatch`)
- **CPQ-Q03** Who owns the product catalogue and price book, and how does a list price change?
  - Listen for: Product launched before it can be quoted (`product-launched-before-quoting-ready`)
- **CPQ-Q04** Can a rep add a product or change a list price on a quote?
  - Listen for: Quotes built outside the CRM (`quotes-outside-the-crm`)
- **CPQ-Q05** How do you quote usage: commitments, credits, overage? Where is the overage rate recorded, and does billing read it from there?
  - Listen for: Quote, order and invoice don't match (`quote-order-mismatch`)
- **CPQ-Q06** For products whose price depends on variables, how does a rep get the list price?
  - Listen for: Quotes built outside the CRM (`quotes-outside-the-crm`)
- **CPQ-Q07** Take your last product launch. On the day it went on sale, could it be quoted, contracted and billed?
  - Listen for: Product launched before it can be quoted (`product-launched-before-quoting-ready`)
- **CPQ-Q08** Is there a launch checklist, and who in RevOps signs it off?
  - Listen for: Product launched before it can be quoted (`product-launched-before-quoting-ready`); Pricing or meter change surprises customers (`pricing-change-surprises-customers`)
  - Note: conditional: skip if CPQ-Q07 showed every item ready on launch day.
- **CPQ-Q09** How many won deals last quarter had an amount, product or date different from the signed quote? How do you know?
  - Listen for: Quote, order and invoice don't match (`quote-order-mismatch`)
- **CPQ-Q10** Can an approved quote be changed before it is sent, and are any terms agreed outside the quote?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`); Quote, order and invoice don't match (`quote-order-mismatch`)
- **CPQ-Q11** For products priced in brackets, does every unit get the bracket's price or only the units inside it, and do the quote tool and billing agree at each boundary?
  - Listen for: Tiered and volume pricing confused (`tiered-and-volume-pricing-confused`)
  - Follow-up: if unsure, price one quantity on each side of a boundary in both systems.

### Deal desk

Page: `references/wiki/areas/deal-desk.md`

- **DDK-Q01** Who can approve a discount, up to what level, and where is that written?
  - Listen for: Unclear discount authority (`unclear-discount-authority`)
  - Follow-up: if "it depends who you ask", ask for three recent approved deals and who approved them.
- **DDK-Q02** Does the average discount change in the last weeks of the quarter, and how would you know?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`); Unclear discount authority (`unclear-discount-authority`)
- **DDK-Q03** What makes a deal non-standard, and who signed off the standard?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`); Unclear discount authority (`unclear-discount-authority`)
- **DDK-Q04** Can a rep add or change terms on the order form or in an email without approval? Where would finance see them?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`)
  - Follow-up: sample signed contracts against CRM and billing records.
- **DDK-Q05** Who staffs the deal desk, how do requests reach it, and what is its service level?
  - Listen for: Unclear discount authority (`unclear-discount-authority`)
- **DDK-Q06** How is the deal desk measured, and how many of its approvals are later rejected by finance or order management?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`)
  - Note: conditional: skip if DDK-Q05 found no deal desk.
- **DDK-Q07** What are the standard payment terms, billing frequency, term length, ramp and renewal uplift, and who approves anything else?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`); Unclear discount authority (`unclear-discount-authority`)
- **DDK-Q08** How are prepaid credits, dollar commitments and overage priced, and who approves the discount on each?
  - Listen for: Unclear discount authority (`unclear-discount-authority`); Usage revenue forecast like bookings (`usage-forecast-as-bookings`)
- **DDK-Q09** What happens when a buyer asks for something not in the price book? Who checks it can be built and delivered?
  - Listen for: Custom deal sold without a feasibility check (`custom-deal-without-feasibility-check`)
- **DDK-Q10** Has a deal ever been signed on a promise of a future feature? Who approved it, and did finance know?
  - Listen for: Custom deal sold without a feasibility check (`custom-deal-without-feasibility-check`); Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`)
- **DDK-Q12** At booking, who checks that a partner's registration was approved, still active and first for that account before credit or a partner discount is given?
  - Listen for: Partner registration rules not enforced (`partner-registration-rules-not-enforced`)

### Procurement, security and compliance review

Page: `references/wiki/areas/procurement-security-review.md`

- **PSC-Q01** For a large deal, walk me through the steps from the buyer saying yes to a signed contract. Who on their side has to agree?
  - Listen for: Security review found late (`security-review-found-late`); Stale pipeline left open (`stale-pipeline`)
- **PSC-Q03** When in a deal do you find out the buyer will run a security review or needs a DPA? Where is that recorded?
  - Listen for: Security review found late (`security-review-found-late`)
- **PSC-Q04** Who answers security questionnaires, how long do they take, and how much is reused from past answers?
  - Listen for: Security review found late (`security-review-found-late`)
- **PSC-Q05** What security documents can a buyer get without asking? Do you have a SOC 2 report, ISO 27001 certificate or a trust centre?
  - Listen for: Security review found late (`security-review-found-late`)
- **PSC-Q06** What paper does each segment sign? Who can change the terms, and above what deal size?
  - Listen for: Redlines on every deal (`redlines-on-every-deal`)
- **PSC-Q07** Can reps add terms to an order form? What happens when they do?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`); Redlines on every deal (`redlines-on-every-deal`)
- **PSC-Q09** How long does a contract take from first draft to signature, by deal size? Do you measure it?
  - Listen for: Redlines on every deal (`redlines-on-every-deal`)
- **PSC-Q10** Do you have a standard DPA and a published sub-processor list? Who keeps them current?
  - Listen for: Security review found late (`security-review-found-late`); Redlines on every deal (`redlines-on-every-deal`)
- **PSC-Q11** How do negotiated terms reach finance, billing and onboarding after signature?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`); Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **PSC-Q13** When you launch a new product, who checks whether the terms, DPA and security answers cover it?
  - Listen for: Product launched before it can be quoted (`product-launched-before-quoting-ready`)
- **PSC-Q14** When a self-serve customer grows and its procurement team asks for a contract or a security review, who handles it?
  - Listen for: Security review found late (`security-review-found-late`)

### Sales

Page: `references/wiki/areas/sales.md`

- **SAL-Q01** Walk me through your last three won and last three lost deals: who did you speak to on the buyer's side, and when did you first meet the person who signed?
  - Listen for: Single-threaded deals (`single-threaded-deals`)
  - Follow-up: if the signer appeared only at negotiation, ask SAL-Q02.
- **SAL-Q02** What must be true, and recorded, before a deal can move into the value or proposal stage?
  - Listen for: Stages describe seller activity, not buyer progress (`seller-activity-stages`); Stage requirements that aren't enforced (`unenforced-stage-requirements`)
- **SAL-Q03** At what stage do reps first talk about discount, and who approves it?
  - Listen for: Discounting before value is agreed (`early-discounting`); Unclear discount authority (`unclear-discount-authority`)
- **SAL-Q04** How many open deals have a close date in the past, or have been pushed more than three times? What happens to them?
  - Listen for: Stale pipeline left open (`stale-pipeline`); Forecast bias: sandbagging and happy ears (`forecast-bias`)
- **SAL-Q05** How do you record a technical win, and what must a trial or POC prove before it ends?
  - Listen for: Custom deal sold without a feasibility check (`custom-deal-without-feasibility-check`); Stage requirements that aren't enforced (`unenforced-stage-requirements`)
- **SAL-Q06** How are sales engineers or deployment engineers assigned to deals, and how is their work measured?
  - Listen for: Custom deal sold without a feasibility check (`custom-deal-without-feasibility-check`); Quotas set top-down without a capacity check (`quota-without-capacity`)
- **SAL-Q07** For each segment, who prospects, who closes and who expands an account? Where is that written?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`); Accounts held but not worked (`idle-owned-accounts`)
- **SAL-Q08** When does a self-serve or product-led account get a seller, and what happens if the customer is mid-purchase?
  - Listen for: Self-serve and sales run as separate funnels (`self-serve-and-sales-split`)
- **SAL-Q09** Can you show win rate, deal size and cycle by pipeline source for last quarter?
  - Listen for: Win rate without a definition (`undefined-win-rate`); Loss reasons nobody can learn from (`unreliable-loss-reasons`)
- **SAL-Q10** What are sellers paid on for usage-priced deals: commitment, consumption, or both? How do you stop oversized commitments?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`); Usage revenue forecast like bookings (`usage-forecast-as-bookings`)
- **SAL-Q13** How long do new AEs take to ramp, and how many left last year? Is that in the plan?
  - Listen for: Ramp and attrition left out of the plan (`unplanned-ramp-and-attrition`)

### Pipeline: stages, hygiene, coverage and win/loss

Page: `references/wiki/connective/pipeline-management.md`

- **PIP-Q01** Walk me through your opportunity stages. For each, what has the buyer done to be in it?
  - Listen for: Stages describe seller activity, not buyer progress (`seller-activity-stages`)
- **PIP-Q02** Which qualification method do you use, and how is it mapped to stages and fields?
  - Listen for: Stages describe seller activity, not buyer progress (`seller-activity-stages`)
- **PIP-Q03** What must be filled in before a deal can move stage, and what stops a rep moving it without?
  - Listen for: Stage requirements that aren't enforced (`unenforced-stage-requirements`)
- **PIP-Q04** What happens to a deal whose close date has passed, or that has had no activity for a month?
  - Listen for: Stale pipeline left open (`stale-pipeline`)
- **PIP-Q05** What coverage do you target, and where did that number come from?
  - Listen for: Fixed coverage rule (`fixed-coverage-rule`)
- **PIP-Q06** How do you calculate win rate? Where do no-decision deals go?
  - Listen for: Win rate without a definition (`undefined-win-rate`)
- **PIP-Q07** How are loss reasons recorded, and who checks them?
  - Listen for: Loss reasons nobody can learn from (`unreliable-loss-reasons`)
- **PIP-Q08** Do you ask buyers why you won or lost? What changed because of it?
  - Listen for: Loss reasons nobody can learn from (`unreliable-loss-reasons`)
- **PIP-Q09** How are new business, expansion and renewal kept apart in pipeline, coverage and win rate?
  - Listen for: Win rate without a definition (`undefined-win-rate`)
- **PIP-Q10** How do you cover consumption revenue with pipeline, as opposed to committed contracts? (Forecasting it is FCS-Q07.)
  - Listen for: Fixed coverage rule (`fixed-coverage-rule`)
- **PIP-Q11** When does a self-serve account become an opportunity, and what stage does it start in?
  - Listen for: Self-serve and sales run as separate funnels (`self-serve-and-sales-split`)
- **PIP-Q12** What automations run on opportunities, and who reviews pipeline each week?
  - Listen for: Stale pipeline left open (`stale-pipeline`)
- **PIP-Q13** Do renewals have their own stages? When, and how, is a renewal opportunity created?
  - Listen for: Renewals worked late, through new-business stages (`renewals-worked-late`)
- **PIP-Q14** What happens to a deal's forecast category when its close date is pushed? Can a deal pushed several times stay in commit?
  - Listen for: Stale pipeline left open (`stale-pipeline`)
- **PIP-Q15** What is left out of win rate, how is it marked, and who can mark it?
  - Listen for: Win rate without a definition (`undefined-win-rate`)
- **PIP-Q17** When a buyer interview gives a different loss reason, what happens to the CRM reason?
  - Listen for: Loss reasons nobody can learn from (`unreliable-loss-reasons`)
- **PIP-Q18** When a deal is lost for timing, budget, no decision or to a competitor, who decides when to come back to it, and where is that date recorded?
  - Listen for: Lost deals never reopened (`lost-deals-never-reopened`)
- **PIP-Q19** When a lost buyer, or a former champion at a new company, comes back, how is the new opportunity linked to the old one, and do you know how often lost deals return and win?
  - Listen for: Lost deals never reopened (`lost-deals-never-reopened`)

### Revenue forecasting

Page: `references/wiki/connective/revenue-forecasting.md`

- **FCS-Q01** Walk me through a forecast week. Who submits what, on which day, and how does it roll up to the number the company reports?
  - Listen for: Forecast by gut, with no category rules (`forecast-without-category-rules`)
- **FCS-Q02** What does a deal need to be in commit, and in best case? Where is that written down?
  - Listen for: Forecast by gut, with no category rules (`forecast-without-category-rules`)
- **FCS-Q03** Besides the leader's call, which other forecasts do you look at (weighted pipeline, history, a tool's prediction)? What do you do when they disagree?
  - Listen for: Forecast by gut, with no category rules (`forecast-without-category-rules`)
- **FCS-Q04** Over the last four quarters, how far was the week-3 forecast from the result? Is any team or person always high or always low?
  - Listen for: Forecast bias: sandbagging and happy ears (`forecast-bias`)
- **FCS-Q05** What share of commit closed last quarter, and what share of best case?
  - Listen for: Forecast bias: sandbagging and happy ears (`forecast-bias`)
- **FCS-Q06** How are renewals, expansion and churn forecast, by whom, and how far ahead?
  - Listen for: Renewals worked late, through new-business stages (`renewals-worked-late`)
- **FCS-Q07** How do you forecast consumption revenue, as opposed to committed contracts? How far off was it last year?
  - Listen for: Usage revenue forecast like bookings (`usage-forecast-as-bookings`)
- **FCS-Q08** How is self-serve revenue forecast, and how do you avoid counting it again in sellers' forecasts?
  - Listen for: Forecast by gut, with no category rules (`forecast-without-category-rules`)
- **FCS-Q09** Is the forecast ever raised to match the plan, or are budgets tied to it?
  - Listen for: Forecast bias: sandbagging and happy ears (`forecast-bias`)
- **FCS-Q10** Are deal reviews and forecast calls separate meetings? What changes in the last two or three weeks of the quarter?
  - Listen for: Forecast by gut, with no category rules (`forecast-without-category-rules`)
- **FCS-Q11** When a commit deal slips, what happens next? Who approves putting a pushed deal back into commit?
  - Listen for: Forecast by gut, with no category rules (`forecast-without-category-rules`); Forecast bias: sandbagging and happy ears (`forecast-bias`)
- **FCS-Q12** Who owns the renewal and expansion number in each segment, and what inputs (health score, usage, CSM call) go into it? Has the health score been checked against past churn?
  - Listen for: Renewals worked late, through new-business stages (`renewals-worked-late`)

## 3. Contract to cash and revenue recognition

### Billing and collections

Page: `references/wiki/areas/billing-collections.md`

- **BIL-Q01** How is a new customer's invoice schedule created: from the booked deal, or typed from the contract?
  - Listen for: Booked deal differs from the contract (`booked-deal-differs-from-contract`); Quote, order and invoice don't match (`quote-order-mismatch`)
  - Follow-up: pick three recent deals and compare the contract, the booking and the first invoice.
- **BIL-Q02** How many days does it usually take from closed won to the first invoice? Has an invoice ever been forgotten?
  - Listen for: Overdue invoices not chased (`overdue-invoices-not-chased`)
- **BIL-Q03** How does metered usage become an invoice line, and how do you check every unit of usage above a commitment was billed at the contract rate?
  - Listen for: Usage delivered but not billed (`unbilled-usage`)
- **BIL-Q04** What happens to unused credits or commitment at the end of a term, and where is that written?
  - Listen for: Usage delivered but not billed (`unbilled-usage`); Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`); Commitments and notice dates untracked after signing (`commitments-and-notice-dates-untracked`)
- **BIL-Q05** Can customers see their usage or credit balance before the invoice arrives?
  - Listen for: Pricing or meter change surprises customers (`pricing-change-surprises-customers`)
- **BIL-Q06** Take your last price increase or pricing change. How were customers told, when did billing apply it, and how many refunds or disputes followed?
  - Listen for: Pricing or meter change surprises customers (`pricing-change-surprises-customers`)
- **BIL-Q07** How are renewal uplifts applied? Show me a renewal where the uplift was billed.
  - Listen for: Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **BIL-Q08** What is your DSO, and who reviews the ageing report? Who owns an invoice that is 30 days overdue?
  - Listen for: Overdue invoices not chased (`overdue-invoices-not-chased`)
- **BIL-Q10** How does a self-serve customer move onto a sales contract without being billed twice?
  - Listen for: Quote, order and invoice don't match (`quote-order-mismatch`)

### Closed-won handoff

Page: `references/wiki/areas/closed-won-handoff.md`

- **CWH-Q01** What has to be true before a deal can be marked closed won, and what stops a rep marking it won early?
  - Listen for: Stage requirements that aren't enforced (`unenforced-stage-requirements`); Booked deal differs from the contract (`booked-deal-differs-from-contract`)
  - Follow-up: if "a signed contract", ask whether the CRM checks for it.
- **CWH-Q02** Who compares a won deal with the signed paper, and how often does the check find a difference?
  - Listen for: Booked deal differs from the contract (`booked-deal-differs-from-contract`); Contract terms answered without clause evidence (`contract-terms-answered-without-clause-evidence`)
  - Follow-up: if nobody, ask CWH-Q03.
- **CWH-Q03** How does finance find out about terms agreed outside the standard order form, such as hand-added lines, side letters or emails?
  - Listen for: Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **CWH-Q04** After a deal is won, how does the customer get access? Who sets it up, and from what data?
  - Listen for: Manual provisioning after close (`manual-provisioning-after-close`)
  - Follow-up: if "the product team types it in", ask CWH-Q05.
- **CWH-Q05** How many won deals in the last quarter had no provisioning record, and what's the usual time from won to live?
  - Listen for: Manual provisioning after close (`manual-provisioning-after-close`)
  - Note: conditional: skip if CWH-Q04 described automatic provisioning with a monitored error queue.
- **CWH-Q07** How do credits, commitments, overage rates and metering get set up for a usage deal, and how do you check usage is billed at the contract rate?
  - Listen for: Manual provisioning after close (`manual-provisioning-after-close`); Usage revenue forecast like bookings (`usage-forecast-as-bookings`); Usage delivered but not billed (`unbilled-usage`)
- **CWH-Q08** How is the invoice schedule created: from the booked deal, or typed from the contract? Where do ramps and renewal uplifts live?
  - Listen for: Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **CWH-Q10** What does customer success receive at closed won, and how soon is the kickoff?
  - Listen for: Context lost at the CS handoff (`context-lost-at-cs-handoff`); Manual provisioning after close (`manual-provisioning-after-close`)

### Finance and revenue recognition

Page: `references/wiki/areas/finance-revenue-recognition.md`

- **FIN-Q01** Write down your definitions of bookings, billings, ARR and revenue. Who owns them, and do sales and finance report the same ARR?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`)
  - Follow-up: ask whether pilots or contracts with opt-outs count as ARR.
- **FIN-Q02** How does finance learn about every term in a contract, including hand-added lines, side letters and emails?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`); Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **FIN-Q03** Does each product in the catalogue map to a defined performance obligation? Who decides the treatment for a new product?
  - Listen for: Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **FIN-Q04** How do you recognise revenue on commitments, prepaid credits and overage? What happens to unused commitment?
  - Listen for: Usage revenue forecast like bookings (`usage-forecast-as-bookings`); Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`)
- **FIN-Q05** How is the revenue forecast built for usage revenue, and how does it differ from the bookings forecast?
  - Listen for: Usage revenue forecast like bookings (`usage-forecast-as-bookings`); RPO read as a revenue forecast (`rpo-read-as-forecast`)
- **FIN-Q07** Does finance receive commission per deal and per person, and does it review compensation plan changes for their accounting effect?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)
- **FIN-Q08** How many revenue adjustments last year traced back to deal data, and what were the causes?
  - Listen for: Booked deal differs from the contract (`booked-deal-differs-from-contract`); Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`)
- **FIN-Q09** When a metric method changes (NRR, ARR), how is the change shown?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`)

## 4. Delivery and customer success

### Customer success

Page: `references/wiki/areas/customer-success.md`

- **CSM-Q01** What goes into your customer health score, and why those inputs?
  - Listen for: Health score never tested against churn (`health-score-not-validated`)
  - Follow-up: if "logins and tickets", ask how adoption depth and relationships are captured.
- **CSM-Q02** When did you last check the score against which customers actually churned, and what did you change?
  - Listen for: Health score never tested against churn (`health-score-not-validated`); Churn not classified (`churn-not-classified`)
  - Follow-up: if never, ask how many churned accounts last year were green a quarter before renewal.
  - Note: conditional: skip if CSM-Q01 found no health score.
- **CSM-Q03** How often does a CSM speak with each tier of customer, and where can I see the last contact date?
  - Listen for: Customers contacted only at renewal (`contact-only-at-renewal`)
  - Follow-up: if "it depends on the CSM", ask CSM-Q04.
- **CSM-Q04** How many accounts and how much recurring revenue does each CSM carry, and how was that number set?
  - Listen for: Customers contacted only at renewal (`contact-only-at-renewal`)
- **CSM-Q05** What makes a CSM call a customer outside the regular cadence? Show me the last few alerts and what happened.
  - Listen for: Customers contacted only at renewal (`contact-only-at-renewal`); Health score never tested against churn (`health-score-not-validated`)
- **CSM-Q06** When consumption runs ahead of a customer's commitment or credits, who notices and what do they do?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`); Customers contacted only at renewal (`contact-only-at-renewal`)
- **CSM-Q07** What happens in a business review, and how does it check the outcomes the customer bought for?
  - Listen for: Onboarding without success criteria (`onboarding-without-success-criteria`); Context lost at the CS handoff (`context-lost-at-cs-handoff`)
- **CSM-Q08** Who owns renewal, upsell, cross-sell and net-new at an existing customer? Is it written down?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`)
  - Follow-up: if "it depends", ask for the last expansion deal and who got credit.
- **CSM-Q09** When a customer asks to buy more, where does that request go, and how fast does it reach the owner?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`); Leads at owned accounts misrouted (`owned-account-leads-misrouted`)
- **CSM-Q10** How do large self-serve or product-led accounts get a CSM, and at what threshold?
  - Listen for: Customers contacted only at renewal (`contact-only-at-renewal`)
- **CSM-Q11** When does renewal work start, and what does CS pass to whoever runs the renewal?
  - Listen for: Renewals worked late, through new-business stages (`renewals-worked-late`); Customers contacted only at renewal (`contact-only-at-renewal`)
- **CSM-Q12** How do you know a save playbook works? Is any at-risk group left untreated for comparison?
  - Listen for: Health score never tested against churn (`health-score-not-validated`)
  - Note: conditional: skip if CSM-Q01 found no health score.

### Customer support

Page: `references/wiki/areas/customer-support.md`

- **SUP-Q01** Where do support tickets live, and how is each ticket linked to the customer's account?
  - Listen for: Support load with no tiers (`untiered-support-load`)
  - Follow-up: if "by email address", ask what share of tickets have no account.
- **SUP-Q02** What response target does each plan or tier get, and how do you know whether it is met?
  - Listen for: Support load with no tiers (`untiered-support-load`)
  - Follow-up: if there is one target for everyone, ask SUP-Q03.
- **SUP-Q03** What share of tickets comes from each customer tier, compared with that tier's share of revenue?
  - Listen for: Support load with no tiers (`untiered-support-load`)
  - Follow-up: if low tiers raise most tickets, ask SUP-Q04.
  - Note: conditional: skip if SUP-Q01 found tickets not linked to accounts.
- **SUP-Q04** What do lower-tier customers use to help themselves, and how do you decide what goes into it?
  - Listen for: Support load with no tiers (`untiered-support-load`); Onboarding without success criteria (`onboarding-without-success-criteria`)
- **SUP-Q05** How do you measure satisfaction with support, and what happens after a low score?
  - Listen for: Customers contacted only at renewal (`contact-only-at-renewal`)
  - Follow-up: if scores are collected but not read, ask who owns follow-up.
- **SUP-Q06** Do ticket counts or escalations feed the health score, and has anyone checked that they predict churn?
  - Listen for: Health score never tested against churn (`health-score-not-validated`)
- **SUP-Q07** What makes support pass an account to its CSM, and how fast does the CSM hear?
  - Listen for: Customers contacted only at renewal (`contact-only-at-renewal`); Context lost at the CS handoff (`context-lost-at-cs-handoff`)
  - Follow-up: if "when the customer complains", ask for the last example.
- **SUP-Q09** What share of tickets in a new customer's first months is about access or set-up?
  - Listen for: Manual provisioning after close (`manual-provisioning-after-close`); Onboarding without success criteria (`onboarding-without-success-criteria`)
- **SUP-Q10** If you use AI in support, what share of all conversations does it resolve without a person, and how many of those customers come back within a week?
  - Listen for: Support load with no tiers (`untiered-support-load`)
  - Follow-up: if only a vendor "resolution rate" is known, ask for its denominator.
- **SUP-Q11** How do feature requests from tickets, calls and lost deals reach product? Can you say how many accounts, and how much ARR, are behind the top five, and which are already on a higher plan or already shipped?
  - Listen for: Feature requests ranked by mentions (`feature-requests-ranked-by-mentions`); Gated or shipped features logged as gaps (`gated-or-shipped-features-logged-as-gaps`)
  - Follow-up: if requests are counted by tickets or votes, ask who the top request's accounts are.

### Product delivery, onboarding and implementation

Page: `references/wiki/areas/onboarding-implementation.md`

- **ONB-Q01** When a deal closes, what does the CSM receive from the seller, and where is it stored?
  - Listen for: Context lost at the CS handoff (`context-lost-at-cs-handoff`)
  - Follow-up: if "we have a call", ask ONB-Q02.
- **ONB-Q02** When does the CSM first meet the customer: before close, at an introduction call, or at kickoff?
  - Listen for: Context lost at the CS handoff (`context-lost-at-cs-handoff`)
- **ONB-Q03** How does the CSM learn what the seller promised, beyond the contract?
  - Listen for: Context lost at the CS handoff (`context-lost-at-cs-handoff`); Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **ONB-Q04** What happens in the kickoff call? Show me the success plan for your last three new customers.
  - Listen for: Onboarding without success criteria (`onboarding-without-success-criteria`)
  - Follow-up: if there's no baseline or dated target, ask ONB-Q06.
- **ONB-Q05** Who owns a new customer between close and the end of onboarding, and how does that show in the CRM?
  - Listen for: Context lost at the CS handoff (`context-lost-at-cs-handoff`)
- **ONB-Q06** How do you define first value for each product, and how do you know when a customer reaches it?
  - Listen for: Onboarding without success criteria (`onboarding-without-success-criteria`)
- **ONB-Q07** How long does onboarding take, by product and tier, and which onboardings are past target now?
  - Listen for: Onboarding without success criteria (`onboarding-without-success-criteria`); Manual provisioning after close (`manual-provisioning-after-close`)
- **ONB-Q08** For integration products, who on the customer side builds and tests the integration, and when is that agreed?
  - Listen for: Onboarding without success criteria (`onboarding-without-success-criteria`)
- **ONB-Q09** What has to be true for onboarding to end, and what does the ongoing CSM receive?
  - Listen for: Context lost at the CS handoff (`context-lost-at-cs-handoff`); Customers contacted only at renewal (`contact-only-at-renewal`)
- **ONB-Q10** For customers that arrive through self-serve or a partner, who onboards them and what do you see of their progress?
  - Listen for: Context lost at the CS handoff (`context-lost-at-cs-handoff`); Onboarding without success criteria (`onboarding-without-success-criteria`)
- **ONB-Q11** What has to be in place before a customer's data can flow into the product, and when is it arranged?
  - Listen for: Onboarding without success criteria (`onboarding-without-success-criteria`)
- **ONB-Q12** How many add-ons or modules does a typical new customer buy at signature, and does onboarding change when the bundle is large?
  - Listen for: Onboarding without success criteria (`onboarding-without-success-criteria`)

## 5. Renewal and expansion

### Renewals and expansion

Page: `references/wiki/areas/renewals-expansion.md`

- **REN-Q01** How many days before the renewal date does renewal work start, and does it start earlier for at-risk accounts?
  - Listen for: Renewals worked late, through new-business stages (`renewals-worked-late`); Customers contacted only at renewal (`contact-only-at-renewal`); Commitments and notice dates untracked after signing (`commitments-and-notice-dates-untracked`)
  - Follow-up: if "it depends on the CSM", ask for the median lead time last quarter.
- **REN-Q02** How often does someone talk to a customer between onboarding and the renewal conversation, and what makes that more frequent?
  - Listen for: Customers contacted only at renewal (`contact-only-at-renewal`)
- **REN-Q03** Who owns renewals, upsell, cross-sell and net-new, and where is that written down?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`)
  - Follow-up: if a renewals team exists, ask REN-Q04.
- **REN-Q04** When a renewals team and a CSM share an account, when does the renewals team get involved, and what does the CSM hand over?
  - Listen for: Renewals worked late, through new-business stages (`renewals-worked-late`); Unclear ownership of expansion (`unclear-expansion-ownership`)
  - Note: conditional: skip if REN-Q03 found no separate renewals team.
- **REN-Q05** What happens in the CRM when a new-business deal closes won? And when an upsell or add-on closes?
  - Listen for: Renewal not created when the deal closes (`renewal-not-created-at-close`)
  - Follow-up: if "the CSM creates the renewal later", ask how many won deals last year have no renewal.
- **REN-Q06** How is an early, automatic, negotiated or downgraded renewal recorded, and how is churn recorded?
  - Listen for: Churn not classified (`churn-not-classified`); Renewal not created when the deal closes (`renewal-not-created-at-close`)
- **REN-Q07** For the last ten customers who left, what was the reason, could you have prevented it, and where is that written?
  - Listen for: Churn not classified (`churn-not-classified`); Loss reasons nobody can learn from (`unreliable-loss-reasons`)
- **REN-Q08** How do new needs found by the CSM become expansion opportunities, and who prices them?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`)
- **REN-Q09** For usage contracts, how do you know a customer will run out of credits or commitment early, or end with some unused, and what happens then?
  - Listen for: Usage revenue forecast like bookings (`usage-forecast-as-bookings`); Renewals worked late, through new-business stages (`renewals-worked-late`)
- **REN-Q10** What were GRR, NRR and logo churn last year, how are they defined, and how do they compare with companies of your contract size?
  - Listen for: Churn not classified (`churn-not-classified`)
  - Follow-up: if only NRR is known, ask for GRR.
- **REN-Q11** How is renewal and expansion revenue forecast: by opportunity, by probability, or from usage trends?
  - Listen for: Usage revenue forecast like bookings (`usage-forecast-as-bookings`); Renewals worked late, through new-business stages (`renewals-worked-late`)
- **REN-Q12** How are renewal owners paid on renewals and expansion, and is commission taken back if the customer leaves soon after?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`); Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)

## 6. The RevOps operating system

### Data model

Page: `references/wiki/connective/data-model.md`

- **DMO-Q01** Which objects do you use for people, companies and deals? Is there a lead object, and who creates and edits each object?
  - Listen for: Undocumented CRM fields (`undocumented-crm-fields`)
- **DMO-Q02** How do you link subsidiaries and teams inside one customer? Show me your largest customer's account tree.
  - Listen for: Account hierarchy missing (`account-hierarchy-missing`)
- **DMO-Q03** Where does an account's segment come from: its own size, or its parent's? What happens when a small team at a large company signs up?
  - Listen for: Account hierarchy missing (`account-hierarchy-missing`); Leads at owned accounts misrouted (`owned-account-leads-misrouted`)
- **DMO-Q04** What account and opportunity record types do you have, and what makes an account a customer?
  - Listen for: Undocumented CRM fields (`undocumented-crm-fields`); Renewal not created when the deal closes (`renewal-not-created-at-close`)
- **DMO-Q05** How are credit top-ups, usage commitments and annual-plan conversions recorded?
  - Listen for: Usage revenue forecast like bookings (`usage-forecast-as-bookings`)
- **DMO-Q06** What is the difference between amount, new ARR and ACV here? Who wrote that down, and does finance agree?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`)
- **DMO-Q07** Do you keep the history of amount, close date and stage, and a snapshot of the pipeline each week?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`)
- **DMO-Q08** Show me the data dictionary. When was it last updated, and who adds new fields?
  - Listen for: Undocumented CRM fields (`undocumented-crm-fields`)
- **DMO-Q09** Which fields are hard blocks, which are warnings, and which are only checked in reports?
  - Listen for: Stage requirements that aren't enforced (`unenforced-stage-requirements`); Undocumented CRM fields (`undocumented-crm-fields`)
- **DMO-Q10** How many duplicate accounts and contacts do you have, how do you find them, and who merges them?
  - Listen for: Account hierarchy missing (`account-hierarchy-missing`)
- **DMO-Q11** Who changes fields and automations in the CRM, and how is a change tested and recorded?
  - Listen for: Automation changes made without testing (`untested-automation-changes`); Undocumented CRM fields (`undocumented-crm-fields`)

### Enablement: playbooks, SOPs and battlecards

Page: `references/wiki/connective/enablement-playbooks.md`

- **ENB-Q01** What is written down about how you sell: rules of engagement, SOPs, SLAs, playbooks? Show me the one a new rep reads first.
  - Listen for: Stale playbooks and battlecards (`stale-playbooks-and-battlecards`)
  - Follow-up: if "it's mostly in people's heads", ask ENB-Q02 about ownership.
- **ENB-Q02** Where does it live, who owns each kind of content, and when was each last reviewed?
  - Listen for: Stale playbooks and battlecards (`stale-playbooks-and-battlecards`)
- **ENB-Q03** When a system, price or process changes, how does the related content get updated, and how do reps hear about it?
  - Listen for: Stale playbooks and battlecards (`stale-playbooks-and-battlecards`); Automation changes made without testing (`untested-automation-changes`)
- **ENB-Q04** Which SLAs between teams are written down, and where is the written version that a breach is measured against?
  - Listen for: SLA breaches not tracked (`sla-breaches-not-tracked`)
- **ENB-Q05** How are battlecards built? Do they use won deals, lost deals, buyer feedback, or all three? When was the last one refreshed?
  - Listen for: Stale playbooks and battlecards (`stale-playbooks-and-battlecards`); Loss reasons nobody can learn from (`unreliable-loss-reasons`)
- **ENB-Q06** How is the competitor recorded on a deal, and how often is it right? What is your win rate against each of your top competitors, and how many deals is each rate based on?
  - Listen for: Loss reasons nobody can learn from (`unreliable-loss-reasons`); Win rate without a definition (`undefined-win-rate`)
- **ENB-Q07** How do you know whether reps use the playbooks and battlecards, and on which deals?
  - Listen for: Stale playbooks and battlecards (`stale-playbooks-and-battlecards`)
- **ENB-Q08** Walk me through a new rep's first month. Which content do they learn, how is it checked, and how long does ramp take, by cohort?
  - Listen for: Ramp and attrition left out of the plan (`unplanned-ramp-and-attrition`); Stale playbooks and battlecards (`stale-playbooks-and-battlecards`)
- **ENB-Q09** What are the written rules for when a self-serve account goes to a seller, and who decides disputes?
  - Listen for: Self-serve and sales run as separate funnels (`self-serve-and-sales-split`); Stale playbooks and battlecards (`stale-playbooks-and-battlecards`)

### Go-to-market planning, quotas and compensation

Page: `references/wiki/connective/gtm-planning-quotas.md`

- **PLN-Q01** Walk me through the last annual plan. Did it start from the target, from seller capacity, or both? What happened to the gap?
  - Listen for: Quotas set top-down without a capacity check (`quota-without-capacity`)
- **PLN-Q02** How does the plan count new hires and ramping sellers? Where did the ramp assumption come from?
  - Listen for: Ramp and attrition left out of the plan (`unplanned-ramp-and-attrition`)
- **PLN-Q03** How were this year's quotas set, and how much higher is the sum of quotas than the plan?
  - Listen for: Quotas set top-down without a capacity check (`quota-without-capacity`)
- **PLN-Q04** How many sellers left last year, and how does the plan allow for attrition and backfill time?
  - Listen for: Ramp and attrition left out of the plan (`unplanned-ramp-and-attrition`)
- **PLN-Q05** How did you decide how many SDRs, SEs, CSMs and managers each segment gets?
  - Listen for: Unbalanced territories (`unbalanced-territories`); Ramp and attrition left out of the plan (`unplanned-ramp-and-attrition`)
  - Note: conditional: skip if the company has one or two sellers.
- **PLN-Q06** How is the annual quota split across quarters? What share of sellers reached quota last year, and what happened mid-year?
  - Listen for: Quotas set top-down without a capacity check (`quota-without-capacity`)
- **PLN-Q07** Show me the commission plan. What does a seller earn on a new deal, an expansion, a renewal with more spend, an automatic renewal, and a deal above quota?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)
- **PLN-Q08** Do bookings or discounts bunch in the last weeks of the quarter or year? What in the plan encourages that?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)
- **PLN-Q09** How are sellers credited for self-serve revenue or consumption in their accounts? Is quota set on committed or on consumed revenue?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)
- **PLN-Q11** Who models the cost and accounting of the commission plan before it launches?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)
- **PLN-Q12** List the SPIFFs of the last two years. How long did each run, what happened to sales of that product when it ended, and was it extended, ended or replaced?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)
- **PLN-Q13** How did you set this year's quota for sellers who beat last year's by a wide margin?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`); Quotas set top-down without a capacity check (`quota-without-capacity`)
- **PLN-Q14** Who owns renewal and expansion in each segment, and what does each of them get paid on? Has gross retention changed since the plan last changed?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`); Renewals worked late, through new-business stages (`renewals-worked-late`)
- **PLN-Q15** For usage-priced deals, is quota set on committed or consumed revenue, and why?
  - Listen for: Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)
- **PLN-Q16** Which assumptions in this year's plan would make you re-forecast it, and at what point? When did you last re-forecast, and what triggered it?
  - Listen for: Plan kept after its assumptions broke (`plan-not-reforecast`)
- **PLN-Q17** How many of the hires the plan counted on have started, and how many sellers have left against the plan's allowance? Is the plan of record locked, and how are re-forecasts named?
  - Listen for: Plan kept after its assumptions broke (`plan-not-reforecast`); Ramp and attrition left out of the plan (`unplanned-ramp-and-attrition`)
- **PLN-Q18** In which countries and US states do your sellers work? For the last plan change, what agreement, consent or signatures were needed in each, and when were targets issued?
  - Listen for: Comp plan changed without the required steps (`comp-change-without-required-steps`)

### Handoffs

Page: `references/wiki/connective/handoffs.md`

- **HND-Q01** List the handoffs a new customer passes through from first lead to first renewal. For each, who sends, who receives, and where is it written down?
  - Listen for: SLA breaches not tracked (`sla-breaches-not-tracked`); Context lost at the CS handoff (`context-lost-at-cs-handoff`)
- **HND-Q02** When sales hands a won deal to onboarding or CS, what information goes with it, and where does the receiver find it?
  - Listen for: Context lost at the CS handoff (`context-lost-at-cs-handoff`)
- **HND-Q04** Who owns a new lead at an existing customer, an upsell, a renewal and a partner deal? Where are those rules written, and does the CRM routing follow them?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`); Leads at owned accounts misrouted (`owned-account-leads-misrouted`)
- **HND-Q05** How long can a rep hold an account without working it, and what happens then?
  - Listen for: Accounts held but not worked (`idle-owned-accounts`)
- **HND-Q06** How is self-serve revenue in a rep's account credited, and who decides?
  - Listen for: Unclear ownership of expansion (`unclear-expansion-ownership`)
- **HND-Q07** What are the written response targets for leads, MQL acceptance, deal desk, order approval, kickoff and support? In business or calendar hours?
  - Listen for: SLA breaches not tracked (`sla-breaches-not-tracked`); Slow or untiered lead response (`slow-untiered-lead-response`)
- **HND-Q08** What share of last month's handoffs met their target, by team? Show me the dashboard.
  - Listen for: SLA breaches not tracked (`sla-breaches-not-tracked`)
- **HND-Q09** What happens when a target is breached: who is alerted, when, and at what point does it escalate?
  - Listen for: SLA breaches not tracked (`sla-breaches-not-tracked`)
- **HND-Q10** How do requests reach the deal desk or order management: a case on the record, or chat? Are non-standard terms recorded in fields?
  - Listen for: Side terms agreed outside the deal desk (`side-terms-outside-deal-desk`); SLA breaches not tracked (`sla-breaches-not-tracked`)
- **HND-Q11** How fast do you actually answer a demo request today? How did you choose your lead response target?
  - Listen for: Slow or untiered lead response (`slow-untiered-lead-response`)
- **HND-Q12** Does each speed target have an accuracy check, such as rejections downstream?
  - Listen for: SLA breaches not tracked (`sla-breaches-not-tracked`)
- **HND-Q13** Where does an AI agent hand customers or leads to a person? Who receives, what travels with it, how fast is it picked up, and what is the handoff rate?
  - Listen for: SLA breaches not tracked (`sla-breaches-not-tracked`); Context lost at the CS handoff (`context-lost-at-cs-handoff`)

### Operating cadences

Page: `references/wiki/connective/operating-cadences.md`

- **CAD-Q01** Walk me through your operating calendar: which meetings happen weekly, monthly and quarterly, and what does each one produce for the next?
  - Listen for: Reviews without actions (`reviews-without-actions`); Decks built by hand (`decks-built-by-hand`)
- **CAD-Q02** By when must reps update the CRM each week, and what happens to an update made after that?
  - Listen for: Forecast call on stale data (`forecast-call-on-stale-data`)
- **CAD-Q03** Is the pipeline cleaned in a separate meeting before the forecast call? Who prepares the exception reports, and which rules do they check?
  - Listen for: Forecast call on stale data (`forecast-call-on-stale-data`); Stale pipeline left open (`stale-pipeline`)
- **CAD-Q04** Show me what changed in the CRM after last week's hygiene review. How do you know each exception was fixed?
  - Listen for: Reviews without actions (`reviews-without-actions`); Stale pipeline left open (`stale-pipeline`)
- **CAD-Q05** Is each leader's forecast call recorded each week, and is the snapshot locked? Can you show last quarter's week-3 calls next to the result?
  - Listen for: Forecast bias: sandbagging and happy ears (`forecast-bias`); Forecast by gut, with no category rules (`forecast-without-category-rules`)
- **CAD-Q06** What happens in the first week of each month? Who attends, and what is written down?
  - Listen for: Reviews without actions (`reviews-without-actions`); Loss reasons nobody can learn from (`unreliable-loss-reasons`)
- **CAD-Q07** How do team QBRs work, and does each one start with last quarter's commitments? Do the teams use the same definitions for shared metrics?
  - Listen for: Reviews without actions (`reviews-without-actions`); Conflicting metric definitions (`conflicting-metric-definitions`)
- **CAD-Q08** How often does the board meet, for how long, and how far ahead does it get the materials? How long does the deck take to build, and from what?
  - Listen for: Decks built by hand (`decks-built-by-hand`)
- **CAD-Q09** Do the all-hands, board and weekly numbers come from the same dashboard? When did they last disagree?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`); Decks built by hand (`decks-built-by-hand`)
- **CAD-Q10** How is consumption or self-serve revenue reviewed, and in which meeting?
  - Listen for: Forecast call on stale data (`forecast-call-on-stale-data`)
- **CAD-Q11** By which week must every current-quarter deal be in Best Case or Commit, and what happens to deals that aren't?
  - Listen for: Stale pipeline left open (`stale-pipeline`); Forecast by gut, with no category rules (`forecast-without-category-rules`)

### Reporting and dashboards

Page: `references/wiki/connective/reporting-dashboards.md`

- **RPT-Q01** Which dashboards does each team use, which meeting reviews each one, and what decision does it inform?
  - Listen for: Reviews without actions (`reviews-without-actions`)
- **RPT-Q02** Where are your metrics defined? Show me the definition of win rate, ARR and net retention, with the formula, source and owner.
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`); Win rate without a definition (`undefined-win-rate`)
- **RPT-Q03** Has a meeting ever stalled because two reports gave different numbers? What happened next?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`)
- **RPT-Q04** Which reports are built in the CRM and which in a BI tool? Is any metric computed in both?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`)
- **RPT-Q05** How do you report product usage or consumption next to CRM data?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`); Decks built by hand (`decks-built-by-hand`)
- **RPT-Q06** Who builds the board and all-hands decks, from what, and how long does it take? Do the two decks ever disagree?
  - Listen for: Decks built by hand (`decks-built-by-hand`)
- **RPT-Q07** On your sales dashboard, how are actual, forecast, goal and pacing shown? How is pacing calculated?
  - Listen for: Forecast bias: sandbagging and happy ears (`forecast-bias`)
- **RPT-Q08** When is the forecast dashboard snapshotted, and what is the CRM update cutoff before it?
  - Listen for: Forecast call on stale data (`forecast-call-on-stale-data`)
- **RPT-Q09** What does the board deck show on retention: net only, or gross and net, with the cohort rule?
  - Listen for: Conflicting metric definitions (`conflicting-metric-definitions`)
- **RPT-Q10** Who owns CRM data quality, and what does the hygiene dashboard show?
  - Listen for: Undocumented CRM fields (`undocumented-crm-fields`); Stage requirements that aren't enforced (`unenforced-stage-requirements`)
- **RPT-Q11** How are loss and churn reasons captured, and do they appear in board reporting?
  - Listen for: Loss reasons nobody can learn from (`unreliable-loss-reasons`); Churn not classified (`churn-not-classified`)
- **RPT-Q12** Are SLA breaches for lead response, handoffs and support visible on a dashboard, and who is alerted?
  - Listen for: SLA breaches not tracked (`sla-breaches-not-tracked`)

### RevOps team design and hiring

Page: `references/wiki/connective/revops-team-design.md`

- **RTD-Q01** What does RevOps own, what does it support, and where is that written down?
  - Listen for: RevOps run as a ticket queue (`revops-as-ticket-queue`)
  - Follow-up: if "whatever comes in", ask RTD-Q05.
- **RTD-Q02** Who owns each of these: GTM planning and quotas, CRM and systems, reporting and metric definitions, comp administration, deal desk, enablement?
  - Listen for: Quotas set top-down without a capacity check (`quota-without-capacity`); Conflicting metric definitions (`conflicting-metric-definitions`); Compensation plan that pays for the wrong behaviour (`comp-pays-wrong-behaviour`)
- **RTD-Q03** How many sellers and AEs do you have, and how many people work in RevOps? When did the first RevOps person join?
  - Listen for: RevOps run as a ticket queue (`revops-as-ticket-queue`)
- **RTD-Q04** Who does RevOps report to, and does it control its own tool budget?
  - Listen for: RevOps run as a ticket queue (`revops-as-ticket-queue`)
- **RTD-Q05** How do requests reach RevOps, how are they prioritised, and how long does a typical request take?
  - Listen for: RevOps run as a ticket queue (`revops-as-ticket-queue`)
- **RTD-Q06** Who can change the CRM, automations or agents, and how is a change tested and recorded?
  - Listen for: Automation changes made without testing (`untested-automation-changes`); Undocumented CRM fields (`undocumented-crm-fields`)
- **RTD-Q07** Which AI agents or automated workflows touch leads, deals or customers? Who owns each one's mistakes, and what did you measure before it went live?
  - Listen for: AI workflows without an owner (`agent-workflows-without-an-owner`); AI SDR deployed without a baseline (`ai-sdr-without-baseline`)
- **RTD-Q08** How is the RevOps team itself measured? Show me last quarter's numbers.
  - Listen for: RevOps run as a ticket queue (`revops-as-ticket-queue`)
  - Follow-up: ask for forecast accuracy and request cycle time.

### Systems

Page: `references/wiki/connective/systems.md`

- **SYS-Q01** For accounts, contacts, opportunities, quotes, contracts, invoices, usage and tickets, which system is the record? Where is that written down?
  - Listen for: Quotes built outside the CRM (`quotes-outside-the-crm`); Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **SYS-Q02** What happens automatically when a deal closes won? What is created, in which system, and who notices if it isn't?
  - Listen for: Renewal not created when the deal closes (`renewal-not-created-at-close`); Manual provisioning after close (`manual-provisioning-after-close`)
- **SYS-Q03** What moves a deal to closed won: a person, a signature or a payment? Can one signing trigger it twice?
  - Listen for: Booked deal differs from the contract (`booked-deal-differs-from-contract`)
- **SYS-Q04** Walk me through the last change to an automation or rule. Where was it built, how was it tested, who signed it off and where is it documented?
  - Listen for: Automation changes made without testing (`untested-automation-changes`)
- **SYS-Q05** How do you find out an automation has failed or stopped running? Who gets the error, and how many automations are switched on but idle?
  - Listen for: Automation changes made without testing (`untested-automation-changes`)
- **SYS-Q06** How many automations fire on the opportunity object, in which tools, and in what order?
  - Listen for: Automation changes made without testing (`untested-automation-changes`); Routing rules nobody can explain (`opaque-routing-rules`)
- **SYS-Q07** Which requirements block a stage move, which only warn, and which do you check in reports? Who decided, and did reps help design the blocks?
  - Listen for: Stage requirements that aren't enforced (`unenforced-stage-requirements`)
- **SYS-Q08** Which deal fields are filled from call recordings or transcripts? Who checks them before they count, and how often are they changed?
  - Listen for: AI follows instructions hidden in customer text (`ai-follows-instructions-in-customer-text`)
- **SYS-Q09** Who owns CRM data quality, how much of their time is it, and which exception reports do they review each week?
  - Listen for: Stale pipeline left open (`stale-pipeline`); Undocumented CRM fields (`undocumented-crm-fields`)
- **SYS-Q10** How does usage get from the product into the CRM and billing, and how fresh is it?
- **SYS-Q11** If you're public or preparing for an audit: what record exists for each change to a production automation, and how are emergency changes reviewed?
  - Listen for: Automation changes made without testing (`untested-automation-changes`)
- **SYS-Q12** Which AI agents act on your leads, customers or CRM records? For each, who owns it, what may it change, when does it hand off to a person, and what are its resolution, handoff and "I don't know" rates?
  - Listen for: Automation changes made without testing (`untested-automation-changes`); Undocumented CRM fields (`undocumented-crm-fields`); AI follows instructions hidden in customer text (`ai-follows-instructions-in-customer-text`)
- **SYS-Q13** How many RevOps people support how many AEs, who do they report to, and do they control the tools they run? (Ratios and reporting lines: RevOps team design (references/wiki/connective/revops-team-design.md).)
  - Listen for: Automation changes made without testing (`untested-automation-changes`)

## Skipped

| Question | Why |
|---|---|
| LLC-Q16 | Ask if: only for Partner and channel |
| DDK-Q11 | Ask if: only for Two-sided marketplace, Partner and channel |
| PSC-Q02 | Ask if: only for Complex deals, Enterprise |
| PSC-Q08 | Ask if: only for Complex deals, Enterprise |
| PSC-Q12 | Ask if: only for Enterprise, Physical product |
| PSC-Q15 | Ask if: only for Enterprise, Partner and channel |
| SAL-Q11 | Ask if: only for Enterprise, Usage-based |
| SAL-Q12 | Ask if: only for Early-stage |
| PIP-Q16 | Ask if: only for API product, Data product, Enterprise |
| BIL-Q09 | Ask if: only for Partner and channel |
| CWH-Q06 | Ask if: only for API product, Complex deals, Data product |
| CWH-Q09 | Ask if: only for Complex deals, Enterprise, Professional services, Services-heavy, Usage-based |
| FIN-Q06 | Ask if: only for Enterprise, Usage-based |
| SUP-Q08 | Ask if: only for Complex deals, Enterprise, Professional services |
| ENB-Q10 | Ask if: only for Partner and channel |
| PLN-Q10 | Ask if: only for Enterprise, Field sales, Partner and channel |
| HND-Q03 | Ask if: only for Complex deals, Enterprise, Services-heavy |
| HND-Q14 | Ask if: only for Complex deals, Enterprise, Services-heavy |
| RPT-Q13 | Ask if: only for Physical product |
