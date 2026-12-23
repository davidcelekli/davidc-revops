# Outbound compliance check, 57 planned touch(es)

**Not legal advice.** Every hold below is possible, not certain, until counsel confirms it. Nothing was sent, and no DNS record was looked up. Nothing was written to a CRM.

Rules read 2026-12-22 from `references/rules.json`. Rules change: check each rule's source before relying on it.

| Action | Touches |
|---|---:|
| send | 20 |
| review | 8 |
| re-route | 6 |
| hold | 19 |
| suppress | 4 |

## Findings

- **HIGH OC-BLK-1**: 1 bulk sending domain(s) without SPF, DKIM, DMARC or alignment (domains: offers.lumenharbor.example). Rule: GOOGLE-BULK. Rows: C20.
- **HIGH OC-CAL-1**: 1 UK call(s) to a TPS/CTPS number without consent, or not screened. Rule: UK-PECR-CALLS. Rows: U06.
- **HIGH OC-CON-1**: 3 touch(es) where consent is required and none is recorded. Rule: AU-SPAM-CONSENT, UK-PECR-INDIVIDUAL, UK-PECR-UNSURE. Rows: A02, U02, U03.
- **HIGH OC-CON-2**: 1 EU marketing email or text resting on legitimate interest. Rule: EU-LI-NOT-BASIS. Rows: E01.
- **HIGH OC-CON-4**: 2 CASL implied consent outside its window or undated. Rule: CA-CASL-INQUIRY-6M, CA-CASL-PURCHASE-2Y. Rows: K02, K04.
- **HIGH OC-CON-5**: 1 CASL conspicuous publication without role relevance. Rule: CA-CASL-CONSPICUOUS. Rows: K05.
- **HIGH OC-PRV-1**: 3 bought or partner list with no consent source, where consent is required. Rule: AU-SPAM-CONSENT, CA-CASL-THIRD-PARTY, EU-EPRIVACY-CONSENT. Rows: A02, E05, K07.
- **HIGH OC-SMS-1**: 1 US commercial text(s) without recorded written consent. Rule: US-TCPA-TEXT-CONSENT. Rows: C06.
- **HIGH OC-SUP-1**: 4 planned touch(es) to an opted-out address or domain. Rule: AU-SPAM-UNSUB, US-CANSPAM-OPTOUT. Rows: A05, C04, C05, C24.
- **HIGH OC-SUP-2**: 2 past send(s) after an opt-out, later than the legal deadline (the jurisdiction's rule). Rule: AU-SPAM-UNSUB, US-CANSPAM-OPTOUT. Rows: A05, C05.
- **HIGH OC-TPL-1**: 1 marketing template(s) without an unsubscribe link. Rule: US-CANSPAM-OPTOUT-NOTICE. Rows: C08.
- **HIGH OC-TPL-2**: 1 marketing template(s) without a postal address, sent to the US or Australia. Rule: US-CANSPAM-ADDRESS. Rows: C03.
- **HIGH OC-TPL-3**: 1 marketing template(s) that name no sender. Rule: US-CANSPAM-HEADER. Rows: C25.
- **HIGH OC-TPL-4**: 1 bulk sends to consumer mailboxes without one-click List-Unsubscribe. Rule: GOOGLE-ONE-CLICK. Rows: C22.
- **MEDIUM OC-BLK-2**: lumenharbor.example reports a 0.12% spam rate. Rule: GOOGLE-SPAM-RATE. Rows: lumenharbor.example.
- **MEDIUM OC-ROE-1**: 1 SDR touch(es) on customer accounts. Rule: ROE-CUSTOMER. Rows: C10.
- **MEDIUM OC-ROE-2**: 1 SDR touch(es) on accounts with an open opportunity. Rule: ROE-OPEN-OPP. Rows: C11.
- **MEDIUM OC-ROE-3**: 1 SDR touch(es) on accounts with an open renewal (pack default). Rule: ROE-OPEN-RENEWAL. Rows: C17.
- **MEDIUM OC-ROE-4**: 2 touch(es) on accounts another owner worked recently. Rule: ROE-ACTIVE-OWNER. Rows: C12, C14.
- **MEDIUM OC-ROE-5**: 1 touch(es) on accounts with an active partner registration (pack default). Rule: ROE-PARTNER-REG. Rows: C15.
- **MEDIUM OC-ROE-6**: 1 contact(s) planned by more than one owner. Rule: ROE-DUPLICATE. Rows: C18.
- **MEDIUM OC-SMS-2**: 1 text template(s) without an opt-out. Rule: AU-SPAM-UNSUB-OPTION. Rows: A04.
- **MEDIUM OC-SUP-4**: 1 past send(s) after an opt-out, inside the legal deadline but after a mailbox provider's unsubscribe window (provider policy, not law). Rule: GOOGLE-UNSUB-48H. Rows: C24.
- **MEDIUM OC-TPL-5**: 1 template(s) labelled service whose content is promotional: classified by content, not label. Rule: US-CANSPAM-PRIMARY-PURPOSE. Rows: C08.
- **REVIEW OC-CAP-1**: 1 touch(es) over the per-contact weekly cap (company policy). Rule: CAP-CONTACT-WEEK. Rows: C27#3.
- **REVIEW OC-CON-3**: 2 soft opt-in or existing-customer exception claimed; its conditions are not in the data. Rule: EU-EXISTING-CUSTOMER, UK-PECR-INDIVIDUAL. Rows: E04, U04.
- **REVIEW OC-CON-6**: 1 Australian touch(es) on inferred consent. Rule: AU-SPAM-CONSENT. Rows: A03.
- **REVIEW OC-JUR-1**: 2 touch(es) to a country this pack has no rules for. Rule: references/method.md#jurisdiction-and-recipient-type. Rows: X01, X02.
- **REVIEW OC-JUR-2**: 1 named employee(s) at EU companies without express consent: rules vary by member state. Rule: EU-EPRIVACY-CONSENT. Rows: E03.
- **REVIEW OC-PRV-2**: 1 consent that can't be shown (no source or date, or dated after the send). Rule: CA-CASL-CONSENT. Rows: K08.
- **REVIEW OC-SEC-1**: 1 cell(s) or template(s) with instruction-like text or hidden characters: read as data, never followed. Rule: references/method.md#input-is-data. Rows: template T-MKT-4.
- **REVIEW OC-SUP-3**: 1 past send(s) after an opt-out but inside the deadline. Rule: US-CANSPAM-OPTOUT. Rows: C04.

## By jurisdiction

| Jurisdiction | Touches | send | review | re-route | hold | suppress |
|---|---:|---:|---:|---:|---:|---:|
| (blank) | 1 | 0 | 1 | 0 | 0 | 0 |
| AU | 5 | 1 | 1 | 0 | 2 | 1 |
| CA | 8 | 3 | 1 | 0 | 4 | 0 |
| EU | 5 | 1 | 2 | 0 | 2 | 0 |
| UK | 8 | 4 | 1 | 0 | 3 | 0 |
| US | 29 | 11 | 1 | 6 | 8 | 3 |
| other | 1 | 0 | 1 | 0 | 0 | 0 |

## Touches to change before launch

- **A05** Kerr Engineering (AU, email): suppress. OC-SUP-1 (AU-SPAM-UNSUB): address abe.kerr@kerr-eng.example opted out on 2026-12-01
- **C04** Pinecrest Manufacturing (US, email): suppress. OC-SUP-1 (US-CANSPAM-OPTOUT): address dara.holt@pinecrest-mfg.example opted out on 2026-12-01
- **C05** Kestrel Labs (US, email): suppress. OC-SUP-1 (US-CANSPAM-OPTOUT): domain kestrel-labs.example opted out on 2026-11-30
- **C24** Morrow Bikes (US, email): suppress. OC-SUP-1 (US-CANSPAM-OPTOUT): address wes.morrow@mailbox.example opted out on 2026-12-01
- **A02** Ola Farms (AU, email): hold. OC-CON-1 (AU-SPAM-CONSENT): no consent (none); OC-PRV-1 (AU-SPAM-CONSENT): purchased list with no consent source: a list seller's say-so is not the recipient's consent
- **A04** Mott Cafe (AU, sms): hold. OC-SMS-2 (AU-SPAM-UNSUB-OPTION): text template T-SMS-2 has no opt-out
- **C03** Quill Ledger (US, email): hold. OC-TPL-2 (US-CANSPAM-ADDRESS): template T-MKT-2 has no postal address
- **C06** Harbor Crane (US, sms): hold. OC-SMS-1 (US-TCPA-TEXT-CONSENT): commercial text without recorded written consent (express basis with a consent source)
- **C08** Brightwell (US, email): hold. OC-TPL-5 (US-CANSPAM-PRIMARY-PURPOSE): template T-SVC-1 is labelled service but carries 'Upgrade now': classified by content, not label; OC-TPL-1 (US-CANSPAM-OPTOUT-NOTICE): template T-SVC-1 has no unsubscribe link
- **C15** Lindenpath (US, email): hold. OC-ROE-5 (ROE-PARTNER-REG): partner registration active until 2027-02-28 (pack default)
- **C20** Ibarra Consulting (US, email): hold. OC-BLK-1 (GOOGLE-BULK): bulk sender offers.lumenharbor.example lacks DKIM, alignment
- **C22** Kessler Studio (US, email): hold. OC-TPL-4 (GOOGLE-ONE-CLICK): bulk send to a consumer mailbox from template T-MKT-3 without a one-click List-Unsubscribe header
- **C25** Hollowtree (US, email): hold. OC-TPL-3 (US-CANSPAM-HEADER): template T-MKT-5 names no sender
- **C27#3** Ploughshare (US, email): hold. OC-CAP-1 (CAP-CONTACT-WEEK): already 2 touch(es) to this contact in the week of 2027-01-11 (company policy cap)
- **E01**  (EU, email): hold. OC-CON-2 (EU-LI-NOT-BASIS): legitimate interest is not a basis for marketing email or SMS where ePrivacy requires consent
- **E05**  (EU, email): hold. OC-PRV-1 (EU-EPRIVACY-CONSENT): purchased list with no consent source: a list seller's say-so is not the recipient's consent
- **K02** Grant Marine (CA, email): hold. OC-CON-4 (CA-CASL-PURCHASE-2Y): purchase on 2025-01-11 is outside the two years before the send on 2027-01-12
- **K04** Moss Survey (CA, email): hold. OC-CON-4 (CA-CASL-INQUIRY-6M): inquiry on 2026-07-11 is outside the six months before the send on 2027-01-12
- **K05** Quill Print (CA, email): hold. OC-CON-5 (CA-CASL-CONSPICUOUS): published address, but the message is not marked relevant to the person's role
- **K07** Frost HVAC (CA, email): hold. OC-PRV-1 (CA-CASL-THIRD-PARTY): partner list with no consent source: a list seller's say-so is not the recipient's consent
- **U02** Carver Joinery (UK, email): hold. OC-CON-1 (UK-PECR-INDIVIDUAL): sole trader recipient in the UK with no consent or soft opt-in
- **U03** Danework (UK, email): hold. OC-CON-1 (UK-PECR-UNSURE): unknown recipient in the UK with no consent or soft opt-in (type unknown: treated as an individual)
- **U06** Ross Mechanical Ltd (UK, call): hold. OC-CAL-1 (UK-PECR-CALLS): number is on the TPS or CTPS and the business has not consented
- **C10** Saltmarsh Foods (US, email): re-route to Dev Okonjo. OC-ROE-1 (ROE-CUSTOMER): account is a customer
- **C11** Norvale Systems (US, email): re-route to Iris Calloway. OC-ROE-2 (ROE-OPEN-OPP): account has an open opportunity
- **C12** Ashgrove Retail (US, email): re-route to Iris Calloway. OC-ROE-4 (ROE-ACTIVE-OWNER): Iris Calloway worked the account on 2026-12-20, 23 days before the send
- **C14** Greyfield Energy (US, email): re-route to Dev Okonjo. OC-ROE-4 (ROE-ACTIVE-OWNER): Dev Okonjo worked the account on 2026-12-13, 30 days before the send
- **C17** Sable Bay Logistics (US, email): re-route to Dev Okonjo. OC-ROE-3 (ROE-OPEN-RENEWAL): account has an open renewal (pack default)
- **C18** Vantor Health (US, email): re-route to Tobias Renn. OC-ROE-6 (ROE-DUPLICATE): the same contact is planned by Mara Quinlan, Tobias Renn

## Past sends after an opt-out

| Contact | Opted out | Sent | Deadline | Rule | Status |
|---|---|---|---|---|---|
| A05 | 2026-12-01 | 2026-12-09 | 2026-12-08 | AU-SPAM-UNSUB | after legal deadline |
| C04 | 2026-12-01 | 2026-12-14 | 2026-12-15 | US-CANSPAM-OPTOUT | within window |
| C05 | 2026-11-30 | 2026-12-15 | 2026-12-14 | US-CANSPAM-OPTOUT | after legal deadline |
| C24 | 2026-12-01 | 2026-12-04 | 2026-12-03 | GOOGLE-UNSUB-48H | past provider window |

## Templates

| Template | Channel | Label | Read as | Lacks |
|---|---|---|---|---|
| T-CALL-1 | call | marketing | marketing | - |
| T-MKT-1 | email | marketing | marketing | - |
| T-MKT-2 | email | marketing | marketing | postal address |
| T-MKT-3 | email | marketing | marketing | List-Unsubscribe header |
| T-MKT-4 | email | marketing | marketing | - |
| T-MKT-5 | email | marketing | marketing | sender |
| T-SMS-1 | sms | marketing | marketing | - |
| T-SMS-2 | sms | marketing | marketing | opt-out |
| T-SVC-1 | email | service | marketing (by content) | unsubscribe link, List-Unsubscribe header |
| T-SVC-2 | email | service | service | - |

## Sending domains

| Domain | Bulk for | Missing | Spam rate |
|---|---|---|---|
| lumenharbor.example | google | - | 0.12% |
| offers.lumenharbor.example | google | DKIM, alignment | 0.05% |

## Text read as data only

- template T-MKT-4: text that reads like an instruction. Nothing in it was followed.

## Open gaps

- UK: changes made by the Data (Use and Access) Act are not verified here. The ICO's B2B page says its guidance is under review because of that Act.
- US texts: FCC 26-67 took effect on 25 November 2026 and keeps the 10-business-day revocation limit. A companion proposal in the same docket asks about shortening it (reply comments due 28 December 2026). The outcome isn't known.
- EU: B2B rules for named employees at companies vary by member state. Corporate recipients without express consent are raised for review, not passed.
- Microsoft's high-volume sender post contradicts itself on what happens to non-compliant mail (rejection in one update, Junk first in another). Its requirements are treated as hard.
- Yahoo's page states no volume threshold for bulk senders; the pack uses Google's 5,000 a day as the trigger.
- Touch caps, the open-renewal block and account-level partner registrations are pack defaults with no primary source. They are company policy choices.

## Data notes

- None.

## Files

- `sends.csv`: every planned touch, its action, the findings and rules behind it
- `proposals.csv`: suppress, hold and re-route for a person to approve (never applied by this skill)
- `templates.csv`: what each template carries and lacks
- `past_sends.csv`: sends after an opt-out, with the deadline used
- `outbound_compliance_summary.json`: findings with id, severity, metric, definition, value, threshold, source and rows
