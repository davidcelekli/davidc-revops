---
type: Source
title: "GitLab Handbook: lead lifecycle management"
description: "A public company's lead and contact statuses, lifecycle classification fields and offboarding reassignment rules (live page)."
status: stable
tags: [source, lead-lifecycle]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
resource: https://handbook.gitlab.com/handbook/marketing/marketing-operations/lead-lifecycle/
x-revops-published: "2025-09-18"
x-revops-read: "2026-12-23"
x-revops-evidence: company
x-revops-licence: "Unclear: CC BY-SA 4.0 badge and an All Rights Reserved footer; summarised only, no text copied"
---

# GitLab Handbook: lead lifecycle management

## What it is

A page of GitLab's public handbook, read as its source file; last changed 18 September 2025 according to the repository history.

## What it supports

- One Lead / Contact Status field has nine values: Raw, Inquiry, MQL, Accepted, Qualifying, Qualified, Disqualified, Recycle and Ineligible.
- Disqualified, Ineligible and Recycle require a sub-status (reason), such as No Authority or No Budget.
- Once a record is Qualified, no automation moves it to another status; Disqualified and Ineligible records can re-MQL only on specific requests for contact.
- Separate lifecycle classification fields record where the person stands with GitLab (unknown, user, prospect, customer, former customer, partner managed).
- The stated aim of the offboarding rules is that leads are not owned by inactive Salesforce users: when a lead owner leaves or changes role, each lead is reassigned by its status.
- Raw, Inquiry, Recycle, Disqualified and Ineligible leads go to the matching queue; Qualifying or Qualified leads go to an Inactive User Queue; Accepted leads, and MQLs from before 1 February 2023, are set to Recycle with reason No Response.
- MQLs from 1 February 2023 on go to the assigned BDR if the matched account is being actively worked, and otherwise to the round robin pool for their region.

## Limits and bias

One company's current design, not a history of why it was chosen.
