# Sources

Read on 2026-12-09. The rules themselves are [pack default]: no source sets these patterns, so the pack picks
them, says so, and tests them (see `method.md`, section 9).

| Topic | What it supports | Source |
|---|---|---|
| Salesforce versions | `GET /services/data` lists every available API version, so the adapter uses the latest unless one is set [company docs] | Salesforce REST API reference: https://developer.salesforce.com/docs/platform/api-rest/guide/resources-list.html |
| Salesforce describe | `GET /services/data/vXX.X/sobjects/{sObject}/describe` returns fields, labels, types and picklist values [company docs] | https://developer.salesforce.com/docs/platform/api-rest/guide/resources-sobject-describe.html |
| Salesforce update | `PATCH /services/data/vXX.X/sobjects/{sObject}/{id}` with a Bearer token updates named fields [company docs] | https://developer.salesforce.com/docs/platform/api-rest/guide/resources-sobject-retrieve-patch.html · example (v68.0): https://developer.salesforce.com/docs/platform/api-rest/guide/dome-update-fields.html |
| HubSpot objects | the date-versioned paths `/crm/objects/{version}/{objectType}/{id}`, with `0-3` for deals; read with `GET` and `?properties=`, update with `PATCH` [company docs] | https://developers.hubspot.com/docs/api-reference/latest/crm/using-object-apis |
| HubSpot pipelines | stages belong to a pipeline and are written by their internal ID; `GET /crm/pipelines/{version}/{objectType}` lists them with their labels [company docs] | https://developers.hubspot.com/docs/api-reference/latest/crm/pipelines/guide |
| HubSpot scopes | `crm.objects.deals.read` to read deals, `crm.objects.deals.write` to change them, `crm.schemas.deals.read` to read deal property settings [company docs] | https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/scopes |
| HubSpot deal properties | default deal properties such as Deal stage and Close date; HubSpot sets the close date itself when a deal moves to a closed stage [company docs] | https://knowledge.hubspot.com/properties/hubspots-default-deal-properties |
| Forecast category meanings | commit, best case, pipeline, omitted, closed; read the same way as `revops-pipeline-forecast` | that skill's `references/sources.md` |
| Instruction-like lines | the same patterns as `revops-doc-extract`: text written to steer an automated reader is kept as content and never used | `skills/revops-doc-extract/scripts/lib/layout.ts` |
| Closed-record hold, unknown write outcome | hold changes to a record whose current state is closed (a baseline check before acting); a write with no answer is a third state, "unknown", reconciled by re-reading and never retried blind. Ideas only, no code copied | ECC, `skills/operator-approval-loop` ("baseline gate", mark_unknown / reconcile), MIT |
| Read-back after write | re-read what was written and compare before calling it done. Ideas only | ECC `email-ops` and bla, write safety, MIT |
| Idempotent re-run | an operation whose target state already holds is a no-op, not an error. Ideas only | pstack, `make-operations-idempotent`, MIT |
| Hidden characters | test text with invisible format characters removed before the prompt-injection checks. Ideas only | ECC agents, prompt-defense baseline, MIT |
| Call outcomes | one disposition code per call from configured criteria, else none. Ideas only; the word lists are [pack default] | dograh, call dispositions, BSD-2-Clause |
| Objection categories | price, timing, authority, competitor/vendor, trust, need. Ideas only; the patterns are [pack default] | whale-skill, `objection-handler`, MIT |
| Email intake | read `.eml` files: decode RFC 2047 headers and the transfer encoding, walk multipart parts collecting the text, HTML and attachment parts (Content-Disposition `attachment`), and never recurse without a limit into attached emails. Ideas only, no code copied | RAGFlow, `internal/parser/parser/email_parser.go`, Apache-2.0 |
| Email format | Message-ID, In-Reply-To and References identify a message and the ones it replies to; the Date header carries the sender's offset [standard] | RFC 5322: https://www.rfc-editor.org/rfc/rfc5322 |
| Encoded headers | `=?utf-8?B?...?=` encoded-words in headers [standard] | RFC 2047: https://www.rfc-editor.org/rfc/rfc2047 · Python `email` package, `policy.default`: https://docs.python.org/3/library/email.policy.html |
| Signature delimiter | `-- ` (dash dash space) on its own line starts a signature [standard] | RFC 3676, section 4.3: https://www.rfc-editor.org/rfc/rfc3676 |
| Attachment filenames | a filename parameter can carry a path; RFC 2231 encodes non-ASCII names. Never use it as a path [standard] | RFC 2183, section 2.3: https://www.rfc-editor.org/rfc/rfc2183 · RFC 2231: https://www.rfc-editor.org/rfc/rfc2231 |
| CSV formula cells | cells starting with `=`, `+`, `-`, `@`, tab, carriage return or line feed (and full-width `＝ ＋ － ＠`) can run as formulas; prepend a single quote [practitioner] | OWASP, CSV Injection: https://community.owasp.org/attacks/CSV_Injection |
| Economic buyer and champion | the MEDDPICC roles the fields are named after [practitioner] | MEDDICC: https://meddicc.com/meddpicc-sales-methodology-and-process |

The extraction rules and the demo notes they were tested on come from the author's own browser demo, "Call notes
to CRM", on the projects page that goes with this pack. Every company, person and amount in them is made up.
