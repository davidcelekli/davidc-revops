---
type: Failure Mode
title: "Contract terms answered without clause evidence"
description: "Questions about what a customer signed are answered from memory, a CRM field or an AI summary instead of the clause itself, so scan errors, later amendments and conflicting documents go unseen."
status: draft
tags: [closed-won, deal-desk, contracts, order-management, ai]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
sources:
  - { id: far, resource: /sources/far-52-215-8-order-of-precedence.md }
  - { id: kohler, resource: /sources/kohler-msa-vs-sow-2026.md }
  - { id: melton, resource: /sources/melton-contract-amendments-2026.md }
  - { id: pwcmod, resource: /sources/pwc-viewpoint-contract-modifications-2026.md }
  - { id: textract, resource: /sources/aws-textract-best-practices.md }
  - { id: docai, resource: /sources/google-document-ai-evaluate.md }
  - { id: ocr, resource: /sources/van-strien-ocr-quality-2020.md }
  - { id: cuad, resource: /sources/cuad-hendrycks-2021.md }
  - { id: swift, resource: /sources/swiftwater-contract-intelligence-2026.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/closed-won-handoff.md }
  - { rel: occurs_in, to: /areas/deal-desk.md }
  - { rel: causes, to: /failure-modes/booked-deal-differs-from-contract.md }
  - { rel: signalled_by, to: /metrics/booking-accuracy.md }
  - { rel: fix_verified_by, to: /metrics/booking-accuracy.md }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
---

# Contract terms answered without clause evidence

## What happens

Someone asks what the customer signed: the renewal notice period, the price cap, the minimum, the termination right. The answer comes from a CRM field, a colleague's memory or an AI summary, with no clause, page or document named.[^unsourced] Three things then go wrong unseen.

- **The text was read wrongly.** Scanned contracts pass through OCR, whose errors run from single characters to whole words and sentences. In one study they cut the recognition of person names sharply, though they hurt name recognition less than they hurt sentence splitting.[^ocr] Extraction services give each value a confidence score and advise sending values below a threshold to a person; one notes that financial decisions might need a threshold of 90% or higher.[^textract] Raising the threshold trades wrong values for missed ones; it doesn't remove errors.[^docai] Poor scans, handwritten changes, missing pages and dates set by formula all lower accuracy.[^swift]
- **The wrong document was read.** A master agreement, order forms, statements of work and amendments can each say something different, and the order-of-precedence clause decides which wins. There is no single standard ranking, and many master agreements win unless an order names the section it changes.[^kohler] The US federal rule, for example, ranks the schedule first and specifications last.[^far] Purchase-order and online terms can also claim to apply.[^kohler]
- **A later amendment was missed.** A later amendment is presumed to replace earlier terms on the same subject, but the presumption can be rebutted, and a price change doesn't update a pricing exhibit unless the exhibit is replaced.[^melton] For revenue, a change to scope or price is a contract modification once approved, even if it isn't labelled one.[^pwcmod]

The result is a wrong booking, invoice or renewal date, or a customer quoted a term it never signed ([Booked deal differs from the contract](booked-deal-differs-from-contract.md)).[^unsourced]

## Signal

- Answers about contract terms cite no document, section or page.[^unsourced]
- CRM contract fields disagree with the signed PDF in a sample, or [Booking accuracy](../metrics/booking-accuracy.md) is below target.[^unsourced]
- Amendments and order forms are stored apart from the master agreement they change, with no link between them.[^swift]
- Extracted values have no confidence score or review record.[^textract][^swift]

## How to check

- Take 10 to 20 contracts with amendments and ask for five terms each (notice period, price uplift, minimum, term end, termination right). For each answer, check that it names the document, section and page, and that it is the latest governing text under the precedence clause.[^kohler][^melton]
- For scanned contracts, compare the extracted values with the page image for every field that drives money or alerts.[^swift][^textract]
- Check whether the contract record links each amendment and order form to its parent agreement.[^swift]

## Fix

- **Every answer quotes its evidence:** the document, section and page, with the clause text or a short quote. Extraction tools that give page and text anchors make this a lookup.[^docai][^cuad]
- **A document stack per customer:** master agreement, orders, amendments in number order, each linked to its parent, with the precedence clause recorded on the record.[^swift][^melton]
- **Human review for money fields:** values that drive invoices, renewals or alerts are checked against the source by a person when extraction confidence is below a set threshold, and the record shows who confirmed them.[^textract][^swift]
- **Say when the paper is unclear.** When a scan is unreadable, documents conflict and the precedence clause doesn't settle it, or an amendment is ambiguous, the answer says so and goes to legal, instead of choosing a reading.[^melton][^unsourced]
- Owner: deal desk or order management for the record, legal for conflicts. Common snag: a conformed copy gets treated as the contract, but it doesn't replace the originals.[^melton]

## How to verify the fix

A repeat sample shows every answer citing document, section and page, no differences between the contract record and the governing text, and [Booking accuracy](../metrics/booking-accuracy.md) at target.[^unsourced]

## What good looks like

- Every contract term in the CRM links to the document and section it came from.[^docai][^swift]
- Amendments and orders are linked to their parent agreement and numbered.[^melton]
- Money and date fields extracted from scans have a recorded human check.[^textract]
- Answers name the governing document under the precedence clause and flag conflicts and unreadable text.[^kohler]
- **By company type:** a company on standard click-through terms rarely needs this; enterprise and complex deals with redlines, amendments and scanned signatures need the full document stack.[^unsourced]

## Varies by segment

Most acute in [enterprise](../segments/enterprise.md) and [complex deals](../segments/complex-deal.md), where negotiated master agreements, several orders and amendments are normal; public-sector contracts follow published precedence rules such as the US federal one.[^far][^unsourced]

[^far]: US Federal Acquisition Regulation, 52.215-8 "Order of Precedence – Uniform Contract Format", October 1997.
[^kohler]: Kohler Law, "MSA vs. SOW: How Master Services Agreements and Statements of Work Fit Together", 2026-10-14.
[^melton]: Rob Melton, "Contract Amendment Best Practices", 2026-07-17.
[^pwcmod]: PwC Viewpoint, Revenue from contracts with customers, section 2.9 "Contract modifications", 2026-11-17.
[^textract]: Amazon Web Services, Amazon Textract Developer Guide, "Best practices", undated.
[^docai]: Google Cloud, Document AI, "Evaluate performance" and the Document REST reference, undated.
[^ocr]: van Strien et al., "Assessing the Impact of OCR Quality on Downstream NLP Tasks", ICAART 2020.
[^cuad]: Hendrycks et al., "CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review", arXiv 2103.06268, 2021.
[^swift]: Swiftwater & Company, "Contract Intelligence: Extraction, Metadata, and Reporting", 2026-11-13.
[^unsourced]: The agent's reasoning; needs a source.
