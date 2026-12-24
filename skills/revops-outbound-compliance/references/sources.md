# Sources behind the rules

Read on 2026-12-22. Each rule in `rules.json` carries its own source, retrieval and last-updated date; this page groups
them and adds the public cases. Some regulator sites refuse automated reads. Those were read from a Wayback Machine
snapshot, and the snapshot is named. Every quote was checked word for word against the page as read. Provider pages
(Google, Yahoo, Microsoft) are policies, not law. GitLab's handbook is one company's practice. None of this is legal
advice, and rules change: check the source before relying on a rule.

## Law and regulator guidance

| Rule ids | What it supports | Source | Read |
|---|---|---|---|
| US-CANSPAM-B2B, -HEADER, -PRIMARY-PURPOSE, -OPTOUT, -ADDRESS, -OPTOUT-NOTICE | no B2B exception; header information must identify who initiated the message; primary purpose decides what is commercial; opt-outs within 10 business days; postal address; how to opt out [regulator] | FTC, "CAN-SPAM Act: A Compliance Guide for Business" (updated January 2024): https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business | Wayback snapshot 2026-12-21: https://web.archive.org/web/20261221133705/https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business |
| US-TCPA-TEXT-CONSENT | "Commercial texts require written consent" (framed for autodialed texts to a mobile) [regulator] | FCC, "Stop Unwanted Robocalls and Texts" (last updated 9 December 2026): https://www.fcc.gov/consumers/guides/stop-unwanted-robocalls-and-texts | Wayback snapshot 2026-12-19: https://web.archive.org/web/20261219003135/https://www.fcc.gov/consumers/guides/stop-unwanted-robocalls-and-texts |
| US-TCPA-REVOKE | revocation honoured within 10 business days; adopted 2024, effective 11 April 2025 [primary] | Federal Register 2024-04587, 89 FR 15756 (5 March 2024): https://www.federalregister.gov/documents/2024/03/05/2024-04587/strengthening-the-ability-of-consumers-to-stop-robocalls ; effective date, 2024-23605, 89 FR 82518: https://www.federalregister.gov/documents/2024/10/11/2024-23605/strengthening-the-ability-of-consumers-to-stop-robocalls | live |
| US-TCPA-REVOKE | FCC 26-67 order, effective 25 November 2026, keeps "a reasonable time not to exceed ten business days" [primary] | Federal Register 2026-21821, 91 FR 67214: https://www.federalregister.gov/documents/2026/10/26/2026-21821/enhancing-the-ability-of-consumers-to-control-the-robocalls | live |
| (open gap) | companion proposal: comment on reducing the time to honour revocations; reply comments due 28 December 2026 [primary] | Federal Register 2026-21820, 91 FR 67239: https://www.federalregister.gov/documents/2026/10/26/2026-21820/modernizing-the-ability-of-consumers-to-control-robocalls | live |
| CA-CASL-PURCHASE-2Y, -INQUIRY-6M, -CONSPICUOUS, -UNSUB, -ID, -UNSUB-MECHANISM | s.10(10)(a) two years after a purchase; s.10(10)(e) six months after an inquiry; s.10(9)(b) conspicuous publication relevant to the role; s.11(3) 10 business days; s.6(2) identify the sender and set out an unsubscribe mechanism [primary] | Canada's Anti-Spam Legislation, S.C. 2010, c. 23 (current to 2026-11-12): https://laws-lois.justice.gc.ca/eng/acts/E-1.6/FullText.html | Wayback snapshot 2026-12-10: https://web.archive.org/web/20261210102143/https://laws-lois.justice.gc.ca/eng/acts/E-1.6/FullText.html |
| CA-CASL-CONSENT, -THIRD-PARTY | the sender must prove consent; a third party selling a list of addresses does not create implied consent [regulator] | CRTC, "Frequently Asked Questions about Canada's Anti-Spam Legislation" (modified 2026-02-26): https://crtc.gc.ca/eng/com500/faq500.htm | Wayback snapshot 2026-12-05: https://web.archive.org/web/20261205135821/https://crtc.gc.ca/eng/com500/faq500.htm |
| AU-SPAM-CONSENT, -ID, -UNSUB-OPTION, -UNSUB | consent required, list buyers stay responsible; identify the sender with contact details; an unsubscribe option in every commercial message; requests honoured within 5 working days [regulator] | ACMA, "Avoid sending spam" (last updated 29 November 2024): https://www.acma.gov.au/avoid-sending-spam | Wayback snapshot 2026-12-10: https://web.archive.org/web/20261210134312/https://www.acma.gov.au/avoid-sending-spam |
| UK-PECR-CORPORATE, -IDENTITY, -INDIVIDUAL, -UNSURE, -CORP-OPTOUT, -CALLS | corporate subscribers need no PECR consent, but the sender must not conceal its identity and must give a valid opt-out address; sole traders are individual subscribers; when unsure, treat as an individual; comply with a corporate opt-out; screen TPS, CTPS and your own list before calls [regulator] | ICO, "Business-to-business marketing" (no date stated; banner: under review after the Data (Use and Access) Act): https://ico.org.uk/for-organisations/direct-marketing-and-privacy-and-electronic-communications/business-to-business-marketing/ | Wayback snapshot 2026-12-16: https://web.archive.org/web/20261216062128/https://ico.org.uk/for-organisations/direct-marketing-and-privacy-and-electronic-communications/business-to-business-marketing/ |
| EU-EPRIVACY-CONSENT, EU-LI-NOT-BASIS, EU-EXISTING-CUSTOMER, EU-OBJECTION | para 113: email and SMS direct marketing needs the individual's prior consent, and may not rest on Art. 6(1)(f); para 115: own-customer exception; para 121: the right to object is unconditional [regulator] | EDPB, Guidelines 1/2024 on processing of personal data based on Article 6(1)(f) GDPR, version 2.0 (adopted 10 November 2026): https://www.edpb.europa.eu/system/files/2026-11/edpb_guidelines_202401_legitimateinterest_v2_en.pdf | live |

## Mailbox providers

| Rule ids | What it supports | Source | Read |
|---|---|---|---|
| GOOGLE-BULK, GOOGLE-ONE-CLICK, GOOGLE-SPAM-RATE, GOOGLE-SPAM-CEILING | 5,000+ a day to personal Gmail; SPF and DKIM; DMARC policy may be none; From aligned; one-click unsubscribe; spam rate below 0.10%, never 0.30% [provider] | Google Workspace Admin Help, "Email sender guidelines": https://support.google.com/a/answer/81126 | live |
| GOOGLE-BULK, GOOGLE-UNSUB-48H | bulk means close to 5,000 or more to personal Gmail in 24 hours, counted per primary domain, permanently; not Workspace recipients; unsubscribe within 48 hours recommended [provider] | Google Workspace Admin Help, "Email sender guidelines FAQ": https://support.google.com/a/answer/14229414 | live |
| YAHOO-BULK, YAHOO-ONE-CLICK, YAHOO-UNSUB-2D | bulk senders: SPF and DKIM, DMARC at least p=none, alignment, one-click List-Unsubscribe; honour unsubscribes within 2 days; spam rate below 0.3%. No volume number is stated [provider] | Yahoo Sender Hub, "Best practices": https://senders.yahooinc.com/best-practices/ | live |
| MS-OUTLOOK-BULK | over 5,000 a day to Outlook.com consumer addresses (hotmail.com, live.com, outlook.com): SPF and DKIM pass, DMARC at least p=none aligned. The post says non-compliant mail is rejected from 5 May 2025, and also that it goes to Junk first with rejection at a later date [provider] | Microsoft Defender blog, "Strengthening Email Ecosystem: Outlook's New Requirements for High-Volume Senders" (2 April 2025, updated 30 April 2025): https://techcommunity.microsoft.com/blog/microsoftthreatprotectionblog/strengthening-email-ecosystem-outlook%E2%80%99s-new-requirements-for-high%E2%80%90volume-senders/4399730 | live |

## Rules of engagement

| Rule ids | What it supports | Source | Read |
|---|---|---|---|
| ROE-CUSTOMER, ROE-OPEN-OPP, ROE-ACTIVE-OWNER, ROE-DUPLICATE | a customer's lead attaches to the existing account; an open opportunity sends the lead to Recycle; activity by the assigned owner in the last 30 days routes the lead to them; check the current owner before working a possible duplicate [company] | GitLab Handbook, Sales Development (the marketing/sales-development address redirects here): https://handbook.gitlab.com/handbook/sales/sales-development/ | live |
| ROE-PARTNER-REG (context only) | partner registrations are opportunity-based, and partners can't register an account; only one partner can source a deal. The account-level flag in this skill is your own program's [company] | GitLab Handbook, Channel Operations: https://handbook.gitlab.com/handbook/sales/field-operations/channel-operations/ | live |

ROE-OPEN-RENEWAL, ROE-PARTNER-REG, CAP-CONTACT-WEEK, CAP-ACCOUNT-WEEK and US-PACK-SMS-OPTOUT are pack defaults. No
primary source was found for them. Nor for an EU per-message identity or unsubscribe requirement: those template
checks cite `method.md#template-lint` as a pack default.

## Cases

Public examples of the failure each check is built to catch. They are not claims about what the skill would have
changed. Their penalty amounts are left out of the findings on purpose.

| Case | What it shows | Source | Read |
|---|---|---|---|
| Verkada, 2024 (US) | promotional emails without a clear opt-out notice or a valid postal address, and opt-outs not honoured within ten business days; a stipulated order to comply with CAN-SPAM [government release] | US Department of Justice, Office of Public Affairs (4 September 2024): https://www.justice.gov/archives/opa/pr/295m-penalty-and-permanent-injunction-resolves-lawsuit-against-verkada-inc-alleged-unlawful | Wayback snapshot 2026-06-24: https://web.archive.org/web/20260624023511/https://www.justice.gov/archives/opa/pr/295m-penalty-and-permanent-injunction-resolves-lawsuit-against-verkada-inc-alleged-unlawful |
| Compu.Finder, 2017 (Canada) | messages sent without consent; claimed conspicuous publication and relationships rejected; one employee's past purchase did not give consent across the organisation [regulator decision] | CRTC, Compliance and Enforcement Decision 2017-368 (19 October 2017): https://crtc.gc.ca/eng/archive/2017/2017-368.htm | Wayback snapshot 2026-11-29: https://web.archive.org/web/20261129194652/https://crtc.gc.ca/eng/archive/2017/2017-368.htm |
| Allay Claims and ZMLUK, 2026 (UK) | texts called "service updates" were marketing; emails relied on third-party data without due diligence and had no valid consent [regulator] | ICO news, "Fines of £225,000 for nuisance marketing messages" (20 January 2026): https://ico.org.uk/about-the-ico/media-centre/news-and-blogs/2026/01/fines-of-225-000-for-nuisance-marketing-messages/ | Wayback snapshot 2026-02-25: https://web.archive.org/web/20260225012253/https://ico.org.uk/about-the-ico/media-centre/news-and-blogs/2026/01/fines-of-225-000-for-nuisance-marketing-messages/ |
| DoorDash, 2023 (Australia) | promotional emails to customers who had unsubscribed, and texts with no unsubscribe facility [regulator] | ACMA media release (16 August 2023): https://www.acma.gov.au/articles/2023-08/doordash-penalised-2-million-spam-breaches | Wayback snapshot 2026-08-17: https://web.archive.org/web/20260817233111/https://www.acma.gov.au/articles/2023-08/doordash-penalised-2-million-spam-breaches |

## Not verified, so not used

- FCC DA 24-1068 was named in the research notes, but no fetched page carried it. The effective date of the 2024
  consent order is cited from Federal Register 2024-23605 instead.
- The FTC's own Verkada press release failed both live and on the Wayback Machine. The Department of Justice release
  is cited instead.
- A 90-day partner registration term: not found on GitLab's channel operations page.

## Ideas, not code

| Idea | From |
|---|---|
| Rules as dated data the script reads, with a read date in every report | this repo's practice for figures that change |
| CSV formula safety; input text is data | this repo's shared practice (every skill) |
