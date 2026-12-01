# plan.json reference

All times are seconds on the reel timeline (same clock as `words.json`). Positions `y` are fractions of the 1920 px frame height (0 = top, 1 = bottom).

## Top level

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `duration` | number | required | Reel length; take it from `clip.json` |
| `style` | `costa` \| `luxe` \| `pulse` | `costa` | Look preset |
| `style_overrides` | object | `{}` | Override any style key: `accent`, `hero`, `text`, `ink`, `card`, `muted`, `display`, `body`, `fonts`, `caption_case` |
| `video` | path | `assets/clip.mp4` | Picture plate |
| `foreground` | path | none | `assets/fg.webm` from `cutout.py`; enables hero words behind the person |
| `voice` | path | `assets/voice.wav` | Speech track |
| `music` | `{src, volume}` | none | Music bed, volume 0.08–0.15 under speech |
| `locale` | string | `es-ES` | Number format for the price (`en-GB`, `ru-RU`...) |
| `brand` | `{agent, phone, logo}` | `{}` | Defaults for `agent_card` |
| `focus` | `{face:{x,y,h}, chest:{x,y}}` | from `focus.json` | Override detected face / chest |
| `camera_base_scale` | number | 1.06 | Resting zoom; leaves room for shakes and whips |
| `captions` | object | see below | Caption settings |
| `beats` | array | `[]` | Graphics, see below |
| `camera` | array | `[]` | Camera moves, see below |
| `sfx` | array | `[]` | Extra effects: `{name, at, volume}`; `name` = file in `assets/sfx/` without `.wav` |
| `sfx_enabled` | bool | true | Turn all effects off |
| `seed` | int | 11 | Randomness for shakes and photo tilts (same seed = same render) |

## captions

| Field | Default | Meaning |
| --- | --- | --- |
| `mode` | `karaoke` | `karaoke` (spoken word lights up), `pop` (chunks only), `off` |
| `y` | 0.80 | Vertical position of the caption line |
| `max_words` | 3 | Words per chunk (chunks also break on punctuation and pauses) |
| `hide_during` | `["hero_word", "cta"]` | Beat types during which captions are hidden |

## beats

Every beat has `type`, `start`, `end`. Optional on all: `sfx` (false to mute its effect), `sfx_name`, `sfx_volume`, `y`.

| type | Fields | Notes |
| --- | --- | --- |
| `hero_word` | `word`, `sub`, `outline`, `color`, `y` | Giant word behind the person (in front if no cutout). `sub` = small spaced line under it, e.g. the city |
| `keyword` | `text`, `anchor` (`chest` \| `y`), `outline` (true) | Hollow word on the body that blinks to the accent colour |
| `photo` | `src`, `caption`, `slot` (`top`/`bottom`/`left`/`right`), `from`, `rotate` | One framed photo card sliding in |
| `photo_stack` | `srcs[]`, `captions[]`, `slot` | Cards land one after another, alternating sides, slight random tilt |
| `price` | `value`, `currency`, `label`, `from` | Counter rolls from `from` (default 60% of value) up to `value` |
| `specs` | `items[]` | Pill chips: `"120 m²"`, `"3 bed"`, `"2 bath"`, `"Pool"` |
| `checklist` | `items[]`, `title`, `at[]` | Card with rows that tick one by one; `at` = exact tick times (else spread evenly) |
| `map_pin` | `label`, `sub` | Pin drops and bounces, neighbourhood name under it |
| `stamp` | `text` | Rubber-stamp slam with an automatic medium shake |
| `cta` | `text`, `message` | Typing dots, then `message` in a chat bubble, then a button with `text` that gets pressed |
| `agent_card` | `name`, `line2`, `logo` | Lower-third pill; falls back to `brand` |

## camera

| move | Fields | Notes |
| --- | --- | --- |
| `push_in` | `start`, `end`, `amount` (1.18) | Slow zoom towards the face |
| `pull_out` | `start`, `end`, `amount` (base) | Back out, usually to `camera_base_scale` |
| `punch` | `at`, `amount` (×1.22), `hold` (0.6) | Snap zoom and return |
| `shake` | `at`, `strength` (`light`/`medium`/`heavy`), `duration` (0.3) | Decaying jitter |
| `whip` | `at`, `direction` (`left`/`right`), `duration` (0.28) | Fast slide-in with motion blur + whoosh |

All zooms scale around the detected face, so the face stays in place.
