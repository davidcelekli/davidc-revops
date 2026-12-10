# Sources behind the rules

Read on 2026-12-10. Labels as in `method.md`. Ideas only: no code or text was copied from the projects
below.

| Topic | What it supports | Source |
|---|---|---|
| Verdict levels | TRUE / PARTIALLY TRUE / FALSE / UNVERIFIED with "state what would settle it"; collect evidence before concluding; trust only reproducible evidence | agentic-qe, `sherlock-review` skill (MIT) |
| A pass is the claim under attack | a passing grade must survive a deeper, independent check before it stands; the builder re-reads its own output instead of trusting how it was made | agentic-qe, `qe-court` skill and ADR-124 (MIT) |
| Confirmed vs needs validation | an unresolved candidate stays a lead with its exact blocker and the step that would resolve it, never a finding; a clean run reports zero findings without inventing any | Cloudflare security-audit-skill, `VALIDATION-AND-REPORTING.md` (MIT) |
| Number trace and cross-file lint | every number in a plan or deck must exist in one of the source files; rounded is fine ($8.5B for 8,520,000,000); flag numbers in text that appear in no file; one offline HTML deck with arrow keys, `#n` and one slide a printed page | seed-skill, `seed-plan` and `seed-deck` (MIT) |
| Executive summary | situation, complication, resolution order; 325-475 words; every finding quantified; each recommendation with owner, timeline and expected result; data gaps flagged | agency-agents, `support-executive-summary-generator` (MIT) |
| Quote checking | a claim passes only if its quote is on the page and its value parses from the quote | `revops-doc-extract` in this pack (method, not code) |
| Wilson interval | 95% score interval for a rate, shown with n | Wilson, E. B. (1927), "Probable inference, the law of succession, and statistical inference", JASA 22(158) [research] |
| Rounding half up | the convention readers apply to displayed figures; Python's built-in `round()` rounds half to even, so the checker uses decimal half-up | Python documentation, `decimal.ROUND_HALF_UP` and built-in `round()` [company docs] |
| Office Open XML | package parts (content types, relationships, presentation, master, layout, theme, slides) | ECMA-376, Office Open XML File Formats [standard] |

Tolerances (half a unit of the written precision, at most ±0.5 points, for percents; half up at written precision otherwise), the 30-deal small-sample line and
the 475-word limit as a hard gate are [pack default].
