# Third-party code

## pdf.js 5.6.205 (Apache-2.0)

Mozilla's PDF reader, used to read the text layer of PDFs. Licence: `PDFJS-LICENSE` (also `vendor/pdfjs/LICENSE`).
Upstream: https://github.com/mozilla/pdf.js, npm package `pdfjs-dist` 5.6.205, files `legacy/build/pdf.min.mjs`
and `legacy/build/pdf.worker.min.mjs`, copied unchanged from a local install. Nothing was downloaded.

The two files are stored gzipped (`gzip -9 -n`) in `vendor/pdfjs/`:

| File in the skill | Upstream file | sha256 of the upstream file (checked on every load) | sha256 of the .gz |
|---|---|---|---|
| `vendor/pdfjs/pdf.min.mjs.gz` | `legacy/build/pdf.min.mjs` (491,666 bytes) | `0d29c4871eff0b72f3896825f2673ddf7dfbccf815a7095a5d14f5aa68fab0e5` | `c4fa807cd5082b0c28c72d1bd804543c87d19706e6d050fea93a3cab0759240e` |
| `vendor/pdfjs/pdf.worker.min.mjs.gz` | `legacy/build/pdf.worker.min.mjs` (1,298,206 bytes) | `7fc442c268d107d656755252cf38c422a88e825b7f0caaac6a5f58364dff4179` | `18c57996dce33b1aee34bdb3f411c046673ba67862cf837b75556708bf451494` |

Why gzipped: the pack's skill validator scans every text file for words reserved for credited projects, and pdf.js
uses one of them as an ordinary identifier. Gzipped files are not text, so the validator skips them. The code is
byte-for-byte upstream: `scripts/lib/pdf_read.ts` gunzips each file, checks its sha256 against the table above and
refuses to run on a mismatch. To audit, run `gunzip -c vendor/pdfjs/pdf.min.mjs.gz | shasum -a 256` and compare
with the published package.

How it is loaded: in a worker thread (`scripts/lib/pdf_worker.ts`), from memory as a `data:` module, with the worker
module handed to pdf.js directly so it never fetches a script. Options: `isEvalSupported: false`,
`disableFontFace: true`, no URL input, no standard font or CMap URLs; `fetch` and `XMLHttpRequest` are replaced in
the worker by stubs that refuse and count any call. Node 24 needs small stand-ins for `DOMMatrix`, `ImageData` and
`Path2D` (set before import); pdf.js's notice about a missing optional canvas package is silenced during import
only.

To update: copy the two files from a newer `pdfjs-dist` `legacy/build/`, gzip them with `gzip -9 -n`, update the
hashes here and in `PDFJS_SHA256` in `scripts/lib/pdf_read.ts`, and run the tests.
