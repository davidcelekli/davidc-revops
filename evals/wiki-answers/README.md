# Wiki answers eval

The search bench (`bench/wiki_search_recall.py`) shows whether a question finds the right wiki pages. This eval shows
what an agent then writes. It asks whether answers that use the wiki are more complete and more correct than
answers from the same model without it.

```
python3 tools/check_wiki_answers.py sample             # 20 questions at random from the practitioner set (seed 7)
python3 tools/check_wiki_answers.py facts              # each question's facts, written before any answer
python3 tools/check_wiki_answers.py write --arm wiki   # answers that follow the skills' wiki lookup
python3 tools/check_wiki_answers.py write --arm bare   # answers with no tools
python3 tools/check_wiki_answers.py grade              # grade every answer, then the planted defects
python3 tools/check_wiki_answers.py report             # RESULTS.md
```

Model calls run `claude -p`, as `tools/check_advice_eval.py --backend cli` does, with no settings or project files in
reach. The model is `claude-opus-5-6` at medium effort; `WIKI_ANSWERS_MODEL` and `WIKI_ANSWERS_EFFORT` change it. A
round is 13 calls. Files already on disk are reused unless `--force` is given, and `report` makes no calls. The eval is
not part of CI.

## How it works

1. **Facts first.** Each sampled question gets 5 facts, frozen in `facts/` and committed before any answer was
   written:
   - 3 of kind `wiki`: specific claims from the question's labelled pages, each with a verbatim quote of a sourced
     claim. `[^unsourced]` claims are removed before the model sees the pages.
   - 2 of kind `general`: what the question's review notes require, which a model may know without the wiki.

   `check-facts` confirms every quote is in its page or the review notes.
2. **Two arms, same limit.** Both are told to answer in at most 300 words.
   - The `wiki` arm gets the skills' "Look it up in the wiki first" section and may run only
     `python3 scripts/wiki.py`, in a copy of the complete audit holding no bench files. Its commands are logged.
   - The `bare` arm has no tools.
3. **Blind grading.** The grader sees opaque item names in a shuffled order, the question, the facts and the answer.
   Page paths, links and citation blocks are removed from the answer, and "wiki" becomes "the guidance". For each fact
   it marks present (1), partial (½), absent or contradicted (0), quoting the answer, then lists clear errors. The
   report checks every quote is in the answer it quotes. `item_key.json` maps items to arms; the grader never sees it.
4. **The grader must be able to fail.** Planted defects in graded wiki answers:
   - a sentence holding a present fact is deleted, so the mark must drop;
   - a sentence contradicting a present fact is added, so the mark must be contradicted.

   A deletion that leaves the fact stated elsewhere in the answer is checked by hand and recorded in `planted.json`.

## Reading the result

The facts come from the wiki's pages, so the `wiki` facts favour the wiki arm by design. The `general` facts are the
check against that: on them the two arms should differ little unless the wiki also improves the basics. Read the
difference on each kind, not only the total.

The wiki arm's answers ran about 9% longer than the limit allows (325 words against 299 for the bare arm), which helps
it cover more facts. With 20 paired questions the eval can detect a difference of about 11 points or more.

In this round the answer files keep only commands that were a plain `wiki.py` call, so they hold 21 distinct `ask`
calls. Counted from the full command log during the run there were 28: 18 with three or more rewrites, 7 with two, 3
with one and none without. The 7 left out were inside compound commands. `write` now keeps the `wiki.py` part of a
compound command, so a new round stores every call.

## Files

| File | What it is |
|---|---|
| `questions.json` | The sampled question IDs and seed. |
| `facts/<id>.json` | The question's 5 facts, with their page and supporting quote. |
| `answers/<arm>/<id>.json` | The answer, the `wiki.py` commands the call ran, the questions it shared a call with, and the call's usage. |
| `item_key.json` | The arm behind each opaque item name. |
| `verdicts/<item>.json` | The grader's marks, quotes and errors for one answer or planted defect. |
| `planted.json` | The planted defects, with the mark each should get. |
| `RESULTS.md` | Written by `report`. |
