---
name: glass-text
description: Glass headline for HyperFrames video - see-through, light-gold luxury glass letters that bend and tint the footage under them, with sliding reflections, a color shift and a light sweep. Colors, opacity and font are changeable. Use when the person asks for glass text, a glass title, gold glass, liquid glass letters, luxury title, a transparent text overlay, or «стеклянный текст», «стеклянный эффект», «золотое стекло», «стеклянный титр», «текст как стекло».
---

# Glass text

One script writes the title into a HyperFrames project. Never redraw the effect by hand: `template/glass-text.tpl` holds it. Change only what the options and variables change.

## Make one

1. Run from anywhere (`<SKILL_DIR>` is this folder):

   ```bash
   node "<SKILL_DIR>/scripts/make.mjs" --project "<project folder>" \
     --text "Let’s bring your | *creative* ideas" --start 0 --duration 5
   ```

   In `--text`, `|` starts a new line and `*word*` is italic. Lines without an italic word are set smaller when another line has one.
2. It writes `compositions/<id>.html`, copies the fonts to `assets/fonts/`, and prints three pieces. Put them into `index.html`: the variables into `data-composition-variables`, the host element inside the root, and the root's `data-duration` if it must grow.
3. Run `hyperframes check --json`, then `hyperframes snapshot --at` the start, middle and end of the title, and look at the stills.

## What can change

| Option | Meaning | Default |
| --- | --- | --- |
| `--preset` | `gold` `rose-gold` `ice` `emerald` `violet` `pink` `clear` `smoke` | `gold` |
| `--tint` | Glass color, `#rrggbb`. Alone, the other three are worked out from it | `#fbdc93` |
| `--shimmer` `--light` `--shade` | The color it shifts to, highlights, dark edges | `#ffbd99` `#fff7e1` `#ce882f` |
| `--opacity` | 0 clear (lens and rim only), 0.5 glass, 1 solid | 0.5 |
| `--depth` | 0–1, deeper color for light footage. On white or cream use 0.6–0.8 | 0 |
| `--font` | Newsreader, Playfair Display, EB Garamond, Montserrat, Poppins, Outfit, Oswald, Archivo Black | Newsreader |
| `--font-file` `--font-file-italic` | Any other font: its file, with `--font "Its Name"` | |
| `--weight` `--accent-weight` | 100–900 | 560, 500 |
| `--size` `--y` | Type size in px; height of the text's center, % of the frame | fits the frame, 50 |
| `--start` `--duration` | Seconds on the timeline | 0, 5 |
| `--hold` | Stays to the end of the clip with no exit (for a last shot) | exits |
| `--id` | A name per title; several titles in one film need different ids | `glass-title` |
| `--force` | Replace a title with the same id | |

Afterwards the person can change words, four colors, opacity, depth and font in the Variables panel; every variable starts with the title's id. A new palette there means changing all four colors. To change lines, italics, size, weight or a font file, run the script again with `--force` and replace its variables.

## Two ways to use it

- **Over footage in the same project**: the letters really bend and recolor it. The video or image goes in the root under the title (`z-index` below 100).
- **As a transparent file**: no footage, `html, body { background: transparent }`, export MOV (ProRes 4444) or WebM. MP4 loses the transparency. The glass still tints what is under it, but a file cannot bend footage it has never seen: say so.

## Keep

- Nothing with `filter`, `opacity` below 1, `mask` or `mix-blend-mode` around the title: it would cut the glass off from the footage.
- The title's clip can be stretched or trimmed; the timing follows its length. Give it at least 1.5 s.
- Works in any frame size; long lines shrink to 82% of the width.
