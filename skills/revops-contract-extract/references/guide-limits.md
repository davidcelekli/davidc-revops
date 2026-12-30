# Limits and grounding

What the scripts cannot do, their measured scores on test papers, and the wiki pages the skill is grounded in. Paths and commands in it are relative to the skill folder, as in SKILL.md.

## Limits

- `parse.ts` does no OCR: image-only pages are "not assessed: needs OCR" until you give it an OCR file (see "Scanned
  PDFs"). Support for Docling, MinerU and Tesseract files follows their published formats and is tested on files made for
  the tests, not on a range of real output.
- Sentence, relationship and special-term rules are English and miss unusual wording. They are leads; the reading is
  yours. First scores on test papers a separate model wrote without seeing the rules:

  | Test | Scripts alone | An agent following this workflow |
  |---|---|---|
  | 24 whole contracts, half in unusual wording: stated values read | 75 of 153, 5 wrong | 152 of 153, 1 wrong |
  | the same: values the paper does not state, left empty | 32 of 37 | 37 of 37 |
  | the same: special terms listed | 121 of 125 | 125 of 125 |
  | 96 later excerpts, half partial replacements: how the paper stands to an earlier one | 41 of 141, 18 wrong | 141 of 141 |

  The excerpts were read after step 6 gained its rules on partial replacements; before that an agent got 53 of 57, and
  all four misses were partial replacements. On relationships the script is only a pointer. In the last 48 excerpts it
  was wrong 3 times and silent or unsure on most unusual wording, so your own reading in step 6 is what finds them.

  The script's rules have grown since that table, and each time they met new sentences they were wrong on some. In the
  last three rounds, before any fix, 8 of 53 relationships were labelled wrong and 11 of 35 false claims passed
  `verify.ts`. In the round after, 100 new sentences were picked for the kinds of wording the scripts had missed:

  | Read by | Right | Wrong | Listed for a person | Missed with no sign |
  |---|---|---|---|---|
  | the scripts, before any fix for these | 51 | 17 | 22 | 10 |
  | the scripts, on a plain-English rewrite | 62 | 18 | 13 | 7 |
  | an agent reading the original sentence | 97 | 0 | 3 | 0 |

  So read the original yourself, and don't rewrite it first: a rewrite helps the scripts find more but makes new mistakes.
  Where your reading and the script's differ, quote the original and say so. These were single clean sentences, read
  once, and written by the same family of model. The scripts' cases are fixed, but wording nobody has tried yet will
  fail at some such rate. A person must check how each order stands to the earlier ones, and every claim marked as
  proven, before money depends on it.

  The test papers were short (about 350 words at most) and simulated, so expect less on long or scanned paper. The
  agent was not compared with one working without the skill. Never treat "not found" in the scripts' output as "not
  there".
- Encrypted PDFs are "not assessed: encrypted". The skill does not try passwords.
- Word: 2000 entries per package, 100 MB uncompressed (`--max-unzipped-bytes`); unsafe or repeated entry names,
  encrypted and ZIP64 packages refused. Comments, footnotes, text boxes' layout and Word fields are not read as such.
- Default limits for untrusted files: 50 MB, 500 pages, 20 s per page (`--max-bytes`, `--max-pages`,
  `--page-timeout-ms`). The PDF reader runs in a worker thread that is stopped at the deadline.
- Layout heuristics (columns, tables, headings) handle common business documents, not every layout. Rotated text,
  tables without aligned columns and headings without size, weight or numbering cues may be missed.
- English labels and number words by default. Add labels in other languages with a schema.
- `EUR 1.200` (a dot plus three digits) and `03/04/2026` have two readings; they stay weak until you check them.
- `verify.ts` judges a sentence by word lists. A false claim in wording they do not know can still pass (see the
  first-try numbers above), and a true one whose sentence never names its field is refused. Read the sentence behind
  every value that matters.

## Grounded in

- Procurement and contract paper (automatic increases, side terms): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/areas/procurement-security-review.md
- Renewal playbook (the renewal record and its notice period): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/templates/renewal-playbook-and-churn-codes.md
- Commitment burn rate (commitment and rollover on the contract): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/metrics/commitment-burn-rate.md
- Booked deal differs from contract (paper vs CRM): https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/booked-deal-differs-from-contract.md
- Side terms outside deal desk: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/side-terms-outside-deal-desk.md
- Quote, order and invoice don't match: https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/failure-modes/quote-order-mismatch.md
