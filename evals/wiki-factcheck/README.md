# Wiki fact-checks

Each file is one sampled check of wiki claims against the original sources they cite. A claim is one sentence with
a figure, a date or a name and at least one footnote to a Source page.

## 2026-12-24

- **Scope:** the 576 numeric, sourced claims added to the wiki after the 2026-12-11 check. That covers the board
  metric pages, the public cases, the case evidence on failure-mode pages, and the policy templates.
- **Sample:** 125 claims, drawn at random (seed 20261224) in proportion to page type: 47 metric, 44 case,
  14 failure mode, 8 template, 5 connective, 3 area, 3 segment and 1 stage page.
- **Method:** six independent checkers each read the claim in its page, then the cited original, and compared every
  figure, date, name and causal statement. The verdicts were:
  - `supported`;
  - `minor`: wording or rounding slightly off, meaning intact;
  - `error`: the source contradicts the claim or does not support it;
  - `unavailable`: the source could not be reached.
- **Result:** 89 supported, 21 minor, 14 errors (11.2%), 1 unavailable. The 2026-12-11 check found 5.7%.
  - Most errors were sentences that add a detail the cited source doesn't give: advice footnoted to a case that
    doesn't contain it, a cause the speaker didn't state, an illustration reported as data. Few were wrong figures.
  - Every error and minor finding was fixed in the same change, using the cited source, another source the page
    already cited, or an `[^unsourced]` mark where none supports the claim. Three related sentences outside the
    sample with the same problem were fixed too.
- **Limits:**
  - Some originals refused automated readers. For those, the checker read an official mirror, a university-hosted
    copy or a publisher abstract, and `checked` names the address used.
  - FC019 (Air Canada) could not be reached at all.
  - Advice sentences footnoted to a case were marked supported when their factual premises hold.

`2026-12-24.json` holds every sampled claim: its page, sources, verdict, the evidence (paraphrased; any quote under
15 words) and the fix.

Because the error rate rose, new pages should be checked the same way before they're accepted as stable.

## 2026-12-24, feedback themes pages

- **Scope:** every sourced claim on the seven pages added with the feedback themes skill: three source pages, two
  failure modes and two metrics. All claims were checked, not a sample.
- **Method:** as above, with three independent checkers, one per source, each reading the live original.
- **Result:** 56 claims: 20 supported, 18 minor, 18 errors, 0 unavailable.
  - The source summaries held up; their findings were wording, a renamed article and missing dates.
  - The errors were almost all advice or measurement steps footnoted to a source that doesn't give them: routing
    gated requests to the account team, when to measure, a top-five check, and a cause for per-plan labels.
  - Every finding was fixed before the pages were merged. Advice no source supports is now marked `[^unsourced]`.
- **Limits:** the Pendo report itself was not read; only its press release, which is the page's source.

`2026-12-24-feedback-themes.json` holds each claim, its verdict, the evidence and the fix.
