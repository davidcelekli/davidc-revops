---
type: Case Study
title: "Public case: Air Canada held liable for its website chatbot's wrong fare advice (2024)"
description: "A Canadian tribunal found in February 2024 that Air Canada had not taken reasonable care over its support chatbot's accuracy and rejected its argument that it was not liable for what the chatbot said."
status: draft
tags: [case, public, ai, customer-support]
x-revops-case-profile: { industry: "airline", era: 2024 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: crt, resource: /sources/bccrt-moffatt-v-air-canada-2024.md }
  - { id: forr26, resource: /sources/forrester-revops-challenges-2026.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/agent-workflows-without-an-owner.md }
  - { rel: illustrates, to: /connective/systems.md }
  - { rel: illustrates, to: /areas/customer-support.md }
---

# Public case: Air Canada held liable for its website chatbot's wrong fare advice (2024)

This is a public case, read from the tribunal's own written decision. The facts are the tribunal's findings on the written evidence in a small claims dispute, not an account of how Air Canada ran its chatbot internally.

## Situation

Air Canada ran a support chatbot on its website. On 11 November 2022 a customer whose grandmother had just died asked it about bereavement fares before booking flights between Vancouver and Toronto.[^crt]

## What was wrong

- The chatbot said a reduced bereavement rate could be claimed within 90 days of the ticket being issued. Air Canada's own "Bereavement travel" page, which the chatbot linked to, said the policy did not apply after travel.[^crt]
- The customer relied on the chatbot, booked at full fare and applied for the reduction within the 90 days. Air Canada refused it.[^crt]
- In the dispute, Air Canada gave no information about the nature of its chatbot.[^crt]
- Air Canada argued it could not be held liable for information from its agents or representatives, including a chatbot. The tribunal described this as, in effect, treating the chatbot as a separate legal entity, called it a remarkable submission and rejected it.[^crt]
- The tribunal found Air Canada had not taken reasonable care to ensure its chatbot was accurate, and had not explained why customers should double-check one part of its website against another.[^crt]

## What changed

The decision does not describe a change to how the chatbot was owned or reviewed. It records only that, on 8 February 2023, an Air Canada representative admitted the chatbot had used "misleading words" and said the issue had been noted so the chatbot could be updated.[^crt]

## Results

The tribunal found negligent misrepresentation and ordered Air Canada to pay $812.02: $650.88 in damages, $36.14 in pre-judgment interest and $125 in tribunal fees. It refused to set off a $200 goodwill coupon the customer had not accepted.[^crt]

## Lessons

- A company answers for what its AI tools tell customers in the same way as for its own web pages. The tribunal said it makes no difference whether the information comes from a static page or a chatbot.[^crt]
- The bot and the policy page it linked to gave different answers, and the customer acted on the bot's. Each AI workflow that talks to customers or prospects needs a named owner for wrong output.[^forr26]
- **Check to apply:** for every AI agent that answers buyers or customers (chat, email replies, SDR agents), name the owner, find the written source of truth it must match (price list, policy, terms), and test a sample of its answers on those topics against that source each month.
- **Evidence boundary:** the decision shows a wrong answer, a contradicting policy page, a liability defence that the tribunal rejected and a finding of no reasonable care. It does not show whether Air Canada had an owner, review rule or change control for the chatbot, or whether the chatbot was ever corrected.

## How it transfers

- **What carries over:** A company is held to what its customer-facing AI tells people, the same as its own web pages, so each such tool needs an owner and a written source of truth its answers are checked against.[^crt][^forr26]
- **What was specific to this case:** This was an airline's support chatbot giving fare-policy advice to a consumer, decided by a small claims tribunal in British Columbia on written evidence, which ordered Air Canada to pay $812.02.[^crt]
- **For a smaller or differently priced company:** Apply the same check to any AI reply tool, even one bot on a pricing page or an SDR agent at a small company: list the ten topics it is most asked about (price, refunds, contract terms), and compare a monthly sample of answers with the price list or terms page.

[^crt]: British Columbia Civil Resolution Tribunal, "Moffatt v. Air Canada, 2024 BCCRT 149", 2024-02-14.
[^forr26]: Forrester, "One year at Forrester, three familiar RevOps challenges", 2026-12-03.
