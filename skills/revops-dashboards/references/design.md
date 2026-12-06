# Design direction

## Surface, reader, rut

- **Surface mode: operate, read as a report.** A dashboard someone opens before a forecast call
  or a board meeting, reads top to bottom, filters once or twice and may print. Not a marketing
  page and not a monitoring wall.
- **Reader: a CRO or CFO.** Short on time, fluent in numbers and suspicious of any chart that
  can't show its table. They want the finding, the number behind it and the gap to target.
- **The rut to avoid: the BI-tool default.** Dark panels with glowing lines, a row of KPI cards
  with icons and tiny sparklines, purple-to-blue gradients, a rainbow legend, every chart the same
  height. It looks busy and says little; it also prints badly.

## Direction: the board pack

The page reads like a well-set board pack: a cover line (title, as-of date and source), three
findings in sentences, then the exhibits. Each exhibit leads with its so-what line in body text,
so the reader gets the point before the chart. Ink does the work; colour is reserved for data.

- **Neutrals:** cool-tinted greys from a single blue hue at very low chroma, so the page feels
  calm next to the data colours. Light page `#f3f4f6` with `#fdfdfd` cards; dark page `#111318`
  with `#1a1d23` cards. Dark is its own validated set, not an inversion.
- **One accent:** the slot-1 blue (`#1f5fbf` as text in light, `#7fa7ee` in dark). It marks
  focus, pressed toggles and active filters. Nothing else on the page is decorative colour.
- **Type:** the system UI stack (no web-font download, renders offline and in print). Scale on a
  1.2 ratio from 14 px: 12, 14, 16, 20, 24, 28. Weight 600 for titles, 500 for labels. Tabular
  figures wherever numbers line up.
- **Spacing:** a 4 px scale (4, 8, 12, 16, 24, 32, 48). Cards have 16 px padding and a 1 px
  border, 6 px radius, no shadow. The grid gap is Redash's 15 px so layouts carry over.
- **Chart chrome:** hairline grid in the faintest neutral, no tick marks, no chart frame, axis
  text in muted ink at 12 px. Bars have a 4 px rounded data end and a square baseline.
- **Signature move: the target tick.** A 2 px ink tick marks a target everywhere it appears
  (counter track, bullet, range), so "where should this be" is one shape the reader learns once.
- **States are designed, not default:** loading, empty (with a way out), partial ("not filtered
  by"), error (falls back to the table) and "Not assessed".

## Tokens

All colours are CSS custom properties written per theme: `--page --surface --surface-alt --ink
--ink-2 --grid --axis --border --accent --other --neg --pos --mid --good --warning --critical
--good-text --bad-text`, categorical `--s1`...`--s8`, sequential `--q1`...`--q7` (each with a
`--qN-ink` text colour picked for contrast), and ordinal `--o1`...`--o6` for funnels. Light
applies by default, dark under `prefers-color-scheme: dark`, and `data-theme` on `<html>` pins
either. Print always uses light.

## Responsive

Above 800 px the 12-column grid follows each widget's position. Below 800 px every widget takes
the full width in reading order (row, then column), plots get a fixed 260 px height, and
bullet/range values move under their bars when the card is narrow. Checked at 1440 and 390 px.

## What was rejected

- KPI cards with icons: the icon carries no information and pushes the target off the card.
- Gradient fills under lines: they imply a quantity the area doesn't have (single-series area
  charts keep a flat 10% tint).
- Dark-first design: most of these pages are printed or pasted into decks.
- A brand font: an offline single file can't rely on it, and system fonts set numbers well.
