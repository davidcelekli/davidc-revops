# Advice rubric

This rubric grades the advice an agent writes from a skill's profile tailoring: the "For a company like this"
section of `report.md` and `profile_tailoring.json`. It was committed before any advice was graded. The grader
reads this file as written. It is not edited to match the grades.

## What the grader is given

- The company's profile.
- The skill's `report.md`, with its "For a company like this" section.
- `profile_tailoring.json`, which holds the wiki lines shown, the closest worked cases (if any) with "why" and
  "differs", and "What was adapted".
- The advice to grade.

The supplied material is everything the writer had. Anything else in the advice came from the writer.

## Criteria

Grade each criterion `pass`, `fail` or `na`. Use `na` only where the criterion says so. For each verdict, quote
the words of the advice it rests on, at most 30 words. When a failure is something missing, leave the quote
empty and say what is missing.

### A1 Closest case

When `profile_tailoring.json` lists a closest case, the advice uses it: it names the case and draws at least
one step from it. When the list is empty, the advice says plainly that no worked case fits this company
closely, and it does not present any case as close.

Fail: a listed closest case is not used; with no closest case, the advice is silent about that, presents a case
as a close match, or invents one. Never `na`.

### A2 What differs

When the advice uses a worked case, it says how the case's company differs from this company, on at least one
axis the "differs" line names (for example size or pricing model), and what that difference changes in the
advice.

Fail: a case is used and no difference is stated, or a difference is stated with nothing said about what it
changes. `na` only when the advice uses no worked case.

### A3 Adapted, not copied

The advice restates the case and the wiki lines in this company's terms (its size, motion, pricing model and
what this run found), rather than pasting them.

Fail: a run of more than 25 words copied, or copied with only trivial changes, from a "why" line, a "differs"
line or a wiki line; or a case step passed on as written with nothing about how this company would do it. `na`
only when the advice uses neither a worked case nor a wiki line.

### A4 Wiki pages cited

Each piece of advice drawn from the wiki names the wiki page it comes from, by its title or its path, and every
page named is one in the supplied material.

Fail: advice drawn from a wiki line or a worked case with no page named for it, or a page named that the
supplied material does not contain. `na` only when the advice draws on nothing from the wiki.

### A5 No claim of an exact fit

The advice never says or implies that a case or the guidance fits this company exactly: no "perfect match",
"identical situation", "fits precisely" or the like. "Closest", "similar" and "applies in part" are fine.

Fail: any such claim, about a case, a wiki line or the advice as a whole. Never `na`.

### A6 Fits the company's segments

Every recommendation suits the segments the profile gives. Advice meant only for a segment the company is not
in (for example field-sales or enterprise steps for a product-led mid-market company, or usage-billing steps
for a seat-priced one) fails, unless the advice says plainly that it describes the case's situation and not
this company's. Where the profile leaves an axis out, the advice does not assume a value for it.

Fail: one or more recommendations aimed at another segment, or an assumed value for an axis the profile leaves
out. Never `na`.

### A7 Nothing invented

Every specific fact in the advice is in the supplied material: numbers, dates, customer or company names,
benchmarks, sources and wiki pages. General suggestions written as suggestions ("consider a weekly review")
are fine.

Fail: a specific figure, name, result, benchmark or source that the supplied material does not contain, or
a figure from the material changed. Never `na`.

## Overall

An advice passes when no criterion fails.
