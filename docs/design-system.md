# Design system: spec-distill results page

Built from the ui-audit skill's template. The page follows this file, and audits check against it.

## Tokens
File: the `:root` block at the top of `docs/page/template.html`.
- **Type:** 12 / 14 / 16 / 28 / page title.
- **Space:** 4 / 8 / 12 / 16 / 24 / 32 / 48.
- **Radius:** 6 / 12.
- **Colour:** background, card, line, ink, dim, accent, reference grey, track, chart grid.

Check with `node ~/.claude/skills/ui-audit/scripts/values.mjs --dir docs/page --tokens docs/page/template.html --strict`.

## Grid
Max width 1200 px, gutter 24 px, two columns from 900 px, one column below that. Cards in a row share their height.

## Components
| Content | Component |
|---|---|
| Title, summary, key figures | Hero (title, lede, key-figure tiles) |
| Any section | Card: title at 16/600, body, caption pinned to the bottom at 12 |
| Model comparison | Table (14, tabular figures) or bar list |
| Charts | Chart card with a text alternative |
| Notes on numbers | Superscript marker, plus a numbered list at the end (12) |

## Voice and data
- **Words:** plain, sentence case, no AI-writing tells (G6).
- **Comparisons:** every model on the same terms: 50 test calls, first attempt. No retry-versus-first-try.
- **Footnotes:** anything a reader might ask about gets one.

## Core tasks (G11)
1. In under a minute, learn how much better fine-tuning made the model, and what it costs against Claude and DeepSeek.
2. Find out how Claude was used and why the data stays in-house.

## Project rules
Near-black background, one glowing accent (#3cf0c5), minimal charts.
