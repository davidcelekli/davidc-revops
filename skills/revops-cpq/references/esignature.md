# The local e-signature record

What `document.ts` and `sign.ts` record, and what `verify.ts` checks. The record shows what
happened to a document on this machine. It does not prove who the signers were.

## Roles, roster and order

The template declares the roles, each with a slug, a name, a kind (`signer` or `cc`) and a
step. The quote's `signatories` name a person for each role.

- `document.ts` refuses a document if a signer role has no signatory or no signature field.
- The **roster** lists each role with its step and the name and email the quote gives it.
- Step 1 signs first. Signers in the same step sign in any order.
- A `cc` role never signs.
- A signer's `--email` must match the roster's email for that role. The roster name, not the
  typed one, fills `{{client.name}}` in the document. The certificate shows both.
- A decline (`--decline --reason "..."`) is an event like a signing, and a declined document
  cannot be signed further.
- When every signer has signed, `sign.ts` adds a `completed` event and writes `signed.pdf`. It
  then adds a `sealed` event holding the PDF's SHA-256.

## What is hashed

**`document.json`**, the manifest, holds:
- the title, template and date;
- the roles with their steps;
- the signatories;
- the SHA-256 of `document.md`, `document.html` and `document.pdf`.

`wording` is the legal wording record: its `hash`, `template_approved`, `approval` (`not_needed` or
`required`) and the `approver` titles that count. When approval was required, the `created` event's
`approvals` hold legal's entry with the same `wording_hash`, and `sign.ts` refuses the folder without it.
A document made before this was recorded has no `wording`: `sign.ts` compares its text with the template instead.

**`document.sha256`** lists the same hashes, plus the manifest's, in the format `sha256sum -c`
reads. It protects the content only. It says nothing about who signed.

**`audit.json`** starts with a `created` event written by `document.ts`. It holds:
- the quote's id (its `order_number` value, or its name);
- the SHA-256 of the quote;
- the roster;
- the document and manifest hashes.

It has no time and no consent, so making a document stays deterministic. Its previous hash is
64 zeros. Each later event records:
- the sequence number and type (`signed`, `declined`, `completed`, `sealed`);
- for a signing or decline, the role, typed name, email and typed signature text. The typed name must read as a name (letters and what
  joins them, up to 9 words) or be the one on the quote, so no condition can be typed into a signature;
- for a signing or decline, the SHA-256 of the consent text shown (the text itself is kept under `consents`);
- the reason, for a decline;
- the UTC time (`--now` or the machine's clock), a real calendar time;
- the SHA-256 of the unsigned PDF and of the manifest;
- the previous event's hash;
- its own hash: the SHA-256 of its canonical JSON (keys sorted, no spaces) without the hash.

`sign.ts` copies the document folder, with its `audit.json`, into an empty `--out` folder. A
folder that holds the document's files but no `audit.json` was already sent for signing, so
`sign.ts` refuses it rather than starting over.

**`signed.pdf`** is the document with each signer's typed name in the signature field and the
signing date, followed by a certificate page. The certificate lists:
- the document title;
- the unsigned PDF and manifest hashes;
- the completion time and the chain head at completion (the `completed` event's hash);
- each signer, with role, step, the name the quote gave, the typed name, email and time;
- every event up to completion, with its hash;
- the scope statement below.

The `sealed` event comes after the PDF is written, so its hash, the folder's final chain head,
cannot be on the certificate. `sign.ts` and `verify.ts` print it as `chain_head`.

## What verify.ts checks

Every check must pass, or it exits 1 and names the failing ones:

- The folder holds only the document files, `audit.json` and `signed.pdf`.
- `document.json` is byte for byte as written.
- `document.md`, `.html` and `.pdf` match the manifest hashes, and the PDF and the page say what `document.md` says: they are
  made from it again, byte for byte. In a folder from before wording was recorded the text is compared instead, and text
  drawn in a way this skill does not draw fails.
- `document.md` reads as its template does, when no approval was needed and that template is at hand.
- `document.sha256` lists exactly those hashes.
- `audit.json` is byte for byte as written: fixed key order and spacing, so even a whitespace
  edit fails.
- Every event:
  - has the next sequence number;
  - points to the event before it;
  - hashes to its own `hash`;
  - names the current PDF and manifest hashes;
  - after `created`, carries a valid UTC time no earlier than the event before it;
  - when signed or declined, names a consent text that matches its hash.
- The wording is the approved template's, or the `created` event holds legal's approval of exactly that
  wording. A folder made before this was recorded is not checked for it: the result adds `wording`,
  "made before wording approval existed: wording not assessed", and stays intact.
- The chain starts with the document's `created` event, whose roster is the manifest's.
- Replayed in order, the events obey the roster and the roles:
  - each signer is at the right step;
  - each signer uses the roster's email;
  - nobody signs twice;
  - no cc role signs;
  - nothing follows a decline;
  - completed and sealed come only after every signer.
- When complete, `signed.pdf` matches the sealed hash and regenerates to the same bytes. A
  folder signed before wording was recorded may have been laid out differently; it is then held against its own
  `document.pdf`, letter for letter, with the names (as the PDF can draw them) and dates where the signature fields were. Another folder
  signed with an older version of these scripts may need that version for this check.
  When not complete, there is no `signed.pdf`.
- With `--expect-head <hash>`, the last event's hash is that one.

It also prints:
- every event (type, role, typed name, time, hash);
- `signing_status` (`waiting`, `declined` or `complete`);
- `declined`, with who declined and why;
- `chain_head`.

## Scope, stated on the certificate too

- No identity verification: anyone can type any name; only the email must match the
  roster. A typed name that is not the one on the quote still signs, and `sign.ts` prints `name_differs`.
- No delivery: you pass the PDF on yourself.
- No timestamp authority: times come from the signer's machine.
- No certificate-based (PAdES) signature in the PDF.
- **What local hashing cannot prove.** The chain uses no secret. Anyone with the folder can:
  - rewrite every file, typed names included;
  - cut events off the end, which undoes a decline;
  - recompute the hashes.

  The folder still verifies. `document.sha256` does not catch a forged signer, because it
  covers only the content. The one anchoring you can claim is a copy kept somewhere the
  folder's holder cannot change: email the `chain_head` (or the signed PDF's SHA-256) to the
  parties when signing completes, then check with `verify.ts --expect-head`.
- Whether a typed-name e-signature binds the parties depends on the jurisdiction (for example
  the US ESIGN Act and the EU eIDAS Regulation) and on the agreement. This is not legal advice.

Use it for drafts, internal approvals and demos. For binding signatures with identity checks,
use a signing service, and send it the PDF `document.ts` made.
