# Sources

The Redash and d3 sources were read in their own repositories; books and papers are cited at title
level. Tags: [research] peer-reviewed or standards work, [practitioner] published
practice, [convention] common usage, [vendor] product documentation, [pack default] our choice.

## Code and data this skill builds on

| What | How it is used | Licence | Source |
|---|---|---|---|
| Redash | Grid constants (12 columns, 50 px rows, 15 px margins, 800 px breakpoint, per-type default sizes), auto-placement rule, visualization option names and the API request bodies the export and its tests follow. Re-implemented; no Redash code is copied. Licence text in `third_party/REDASH-LICENSE`. [vendor] | BSD-2-Clause, (c) Arik Fraimovich | https://github.com/getredash/redash (`client/app/config/dashboard-grid-options.js`, `client/app/services/widget.js`, `tests/handlers/`) |
| d3 v7.9.0 | Scales, axes, shapes and stacks, inlined in each page; SHA-256 checked at build time. Licence text in `third_party/D3-LICENSE`. | ISC, (c) Mike Bostock | https://d3js.org, https://github.com/d3/d3 |
| Redash alerts and parameters | Alert fields (`column`, `op`, `value`, `selector`), the operators and evaluation order, the POST /api/alerts body, and the typed parameter definitions (`enum` with `enumOptions` and `multiValuesOptions`, `date-range`). Re-implemented; payloads not tested against a live Redash. [vendor] | BSD-2-Clause, (c) Arik Fraimovich | `redash/models/__init__.py` (Alert, `next_state`), `redash/models/parameterized_query.py`, `redash/handlers/alerts.py` |
| retentioneering (gotchas) | The idea that every rate shown carries its n and an interval, and small samples are marked. Ideas only, no code. | Apache-2.0 | retentioneering (repository name as given; URL not checked) |
| ECC skills, `quality-nonconformance` | XmR limits and Western Electric run rules to separate signal from noise on line charts. Ideas only, no code. | MIT | ECC skills (as given; URL not checked) |
| seed-skill, `seed-plan` | Warn when a tool's output is older than its input. Ideas only, no code. | MIT | seed-skill (as given; URL not checked) |
| numeral.js | The format-string syntax, so specs carry over to Redash. Re-implemented subset. [convention] | MIT | http://numeraljs.com |

## Colour and accessibility

| Topic | What it supports | Source |
|---|---|---|
| Colour-vision simulation | The protan, deutan and tritan matrices at severity 1.0 used by `palette_check.py` [research] | Machado, Oliveira, Fernandes (2009), "A Physiologically-based Model for Simulation of Color Vision Deficiency", IEEE TVCG 15(6): 1291-1298, doi:10.1109/TVCG.2009.113 |
| OKLab / OKLCH | Perceptual colour space for distances, lightness bands and chroma floors [research] | Ottosson (2020), "A perceptual color space for image processing": https://bottosson.github.io/posts/oklab/ ; CSS Color 4: https://www.w3.org/TR/css-color-4/#ok-lab |
| Contrast | Relative luminance and contrast ratio; 4.5:1 text (1.4.3), 3:1 graphics (1.4.11) [research] | WCAG 2.2: https://www.w3.org/TR/WCAG22/ |
| Not by colour alone | Delta direction carried by a triangle and words, not only red/green (1.4.1) [research] | WCAG 2.2 SC 1.4.1 |
| Keyboard and names | Focusable charts, `aria-pressed`, `aria-sort`, live region [research] | WAI-ARIA Authoring Practices: https://www.w3.org/WAI/ARIA/apg/ |
| How many categorical colours | Distinguishable nominal colours run out around 8-10 [research] | Ware, *Information Visualization: Perception for Design*, chapter on colour |

## Chart practice

| Topic | What it supports | Source |
|---|---|---|
| Position and length beat area and angle | Bars and dots first; pies rarely [research] | Cleveland and McGill (1984), "Graphical Perception", JASA 79(387): 531-554 |
| Zero baselines for bars | Length encodes value [research] | Cleveland and McGill (1984); Tufte, *The Visual Display of Quantitative Information* (2nd ed., 2001) |
| Data ink, recessive chrome | Hairline grid, no frames, no decoration [practitioner] | Tufte (2001) |
| No dual axes | Two scales invite false comparisons [practitioner] | Few (2008), "Dual-Scaled Axes in Graphs": https://www.perceptualedge.com/articles/visual_business_intelligence/dual-scaled_axes.pdf |
| Bullet graph | Value, target tick and qualitative bands in one bar [practitioner] | Few, "Bullet Graph Design Specification" (Perceptual Edge): https://www.perceptualedge.com/articles/misc/Bullet_Graph_Design_Spec.pdf |
| Dashboard layout | One screen of findings, context before detail, no gauges [practitioner] | Few, *Information Dashboard Design* (2nd ed., 2013) |
| Headline findings | Action titles: the title or lead line states the point [practitioner] | Knaflic, *Storytelling with Data* (2015) |
| Direct labelling | Label lines at their ends instead of a legend when few [practitioner] | Knaflic (2015); Schwabish, *Better Data Visualizations* (2021) |

## Design guidance

The chart, palette and page guidance in `method.md` and `design.md` re-expresses, in this pack's
own words, general practice also covered by the `dataviz` and `frontend-design` skills (form
chosen by question, validated palettes, light and dark as separate sets, tokens, states, a named
visual direction). No text or code from those skills is copied here.

## Statistics

| Topic | What it supports | Source |
|---|---|---|
| Wilson score interval | The pooled 95% interval when rate rows merge [research] | Wilson (1927), "Probable inference, the law of succession, and statistical inference", JASA 22(158): 209-212 |
| XmR chart | Limits at mean ± 2.66 × mean moving range (3 / d2, d2 = 1.128) [pack default] | Wheeler, *Understanding Variation* (2nd ed., 2000); Western Electric, *Statistical Quality Control Handbook* (1956) for run rules |
