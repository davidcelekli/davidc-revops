# Scanned PDFs

How to OCR a scan on the machine or, with the user's yes, through Firecrawl. Paths and commands in it are relative to the skill folder, as in SKILL.md.

## Scanned PDFs

**On a Mac, nothing leaves the machine.** Build the reader once (it uses Apple's Vision framework), then parse its
output:

```bash
swiftc -O scripts/ocr_mac.swift -o ocr_mac
./ocr_mac scan.pdf > scan.ocr.json
node scripts/parse.ts --in scan.ocr.json --out extract/
```

It needs Apple's command line tools. Tables are rebuilt from the position of each word, and small scan tilts are
corrected. **Anywhere,** `tesseract page.png out tsv`, Docling or MinerU run on the machine too; parse the file they
write. Values from OCR are flagged `ocr_source`, and values from Docling or MinerU `converted_source`.

**Through Firecrawl (optional).** The scripts make no network calls. When a scan is "not assessed: needs OCR" and the user wants it read:

1. Ask first. Say the file goes to Firecrawl's servers for OCR, and name what it holds (prices, names, signatures).
   No yes, no upload: report "not assessed" instead.
2. With a yes, the user (or you, with their key from an env var) sends it to Firecrawl's parse endpoint with
   `"zeroDataRetention": true` and the PDF parser set to OCR with per-page text:
   `"parsers": [{"type": "pdf", "mode": "ocr", "pages": true}]`. Zero data retention may need to be enabled on
   the account; if it is refused, ask the user again before sending without it.
3. Save the JSON response as `scan.json` and run `node scripts/parse.ts --in scan.json --out extract/`. Pages come
   from `pageNumber`; page numbers missing from the response are "not assessed".
4. Every value read from OCR text is flagged `ocr_source` and never above `pattern` confidence: OCR misreads digits.
   Say the terms come from OCR and check each reported value against the scan.
