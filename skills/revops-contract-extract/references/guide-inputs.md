# Inputs: what the skill reads and what to ask for

What the skill hands back, and the full list of what to ask the user for. Paths and commands in it are relative to the skill folder, as in SKILL.md.

## What it hands back

Read a commercial document and hand back the terms RevOps needs, each with the page and the exact text it came
from, so the other skills can use them:

- deal desk: list vs net price, discount, payment terms, term length, auto-renewal, notice period (days, business
  days or months), price uplift cap (a ceiling) and price escalator (a required increase), free months, non-standard
  clauses (including special terms and side letters);
- usage-based and hybrid pricing: usage commitment, overage rate, whether unused commitment rolls over;
- revenue and renewals: start, end and renewal dates, auto-renewal, notice deadline, annual and monthly fees, how
  often it bills, price schedules (ramps and usage tiers);
- special terms: overages, true-ups, automatic upgrades and updates, acceptance, credits, free periods, exit rights,
  delivery promises and more, each with what it affects and a question to settle, plus a list of commercial sentences
  no rule recognised;
- earlier paper: whether this order replaces an earlier one, replaces part of it, runs beside it or amends it;
- amendments, in the same file or in separate ones: the old and new value side by side;
- data audit: does the CRM's amount and close date match the signed paper?

The scripts do what must be exact (parsing, positions, search, typed values, quote checking). You do the reading.
No model, network or embeddings run inside the scripts. The skill is read-only: it never edits a CRM or a document
you give it (`order_row.ts --csv` writes only the CSV you name). **It isn't legal advice.** It reports what the document says. Whether a clause is enforceable, or
how a notice period is counted, is for the client's lawyer.

## What to ask for

- The document: PDF, Word `.docx` (redlines too), `.txt`, `.md` or `.html`. Export other office files to PDF
  first. Don't upload it anywhere; the one exception is OCR of a scan, with the user's yes (see "Scanned PDFs").
- For a CRM comparison: the CRM's values for this deal (amount, close date, term). The skill reads paper. The
  comparison is yours.
- For a scanned PDF on a Mac: nothing more, OCR can run on the machine. Elsewhere, see "Scanned PDFs".
- Already converted files work too: Docling's JSON, MinerU's `content_list.json` or structured content, and
  Tesseract's TSV go straight into `parse.ts`.
- Fields beyond the defaults (`templates/fields.json`), e.g. "seats" or "SLA credit %": write them as a schema (see
  `references/method.md`).

Needs Node 22.18 or later (TypeScript runs directly) and nothing else: no npm install.
