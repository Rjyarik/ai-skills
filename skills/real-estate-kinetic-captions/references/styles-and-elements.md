# Styles and when to use each element

## Styles

| Style | Look | Fonts | Best for |
| --- | --- | --- | --- |
| `costa` | Terracotta accent `#FF6A3D`, sand hero word `#FFF0D6`, white captions in capitals | Anton + Inter | Apartments, city flats, Mediterranean listings, agent tips |
| `luxe` | Champagne gold `#D4B275`, white serif hero word, sentence-case captions | Playfair Display + Inter | Villas, penthouses, hotels, yachts, premium agencies |
| `pulse` | Electric mint `#2EF0B0` for both accent and hero word, capitals | Archivo Black + Inter | New builds, investor numbers, market updates, fast-paced content |

Brand matching: `"style_overrides": {"accent": "#0057FF", "hero": "#FFFFFF"}`. Any Google Fonts family works: set `display` / `body` and the `fonts` query string (`family=Name:wght@700`). Always end a font stack with a generic family (`sans-serif` or `serif`); local fonts are refused by cloud renders.

Picking a hero colour: it must contrast with the room behind the speaker. Light rooms → `luxe` with `"hero": "#1A1410"` or `pulse`; dark rooms → `costa` or white.

## Elements: which word triggers which graphic

| The speaker says... | Use |
| --- | --- |
| A neighbourhood, city, view or the single best feature | `hero_word` (+ `sub` with the city), `map_pin` for a second mention |
| A room name ("the kitchen", "this terrace") | `photo` with that room |
| Several rooms in one breath | `photo_stack` |
| Numbers: m², bedrooms, bathrooms, floor | `specs` |
| A list ("lift, parking, storage room") | `checklist` |
| The price | `price` + `punch` + `light` shake |
| "Only", "just", "brand new", "last one" | `keyword` on the chest |
| "Just listed", "reserved", "sold" | `stamp` |
| "Message me", "book a viewing", "link in bio" | `cta`, then `agent_card` |

## Density

| Reel length | Beats | Hero words | Camera moves |
| --- | --- | --- | --- |
| 8–12 s | 4–5 | 1 | 3–4 |
| 15–20 s | 6–8 | 2 | 5–7 |
| 30 s | 9–12 | 2–3 | 8–10 |

## Filming tips to give the agent
- Phone vertical at chest height, 1–1.5 m away, head in the upper third, room visible behind.
- Plain area behind the head (sky, wall, window) is where the hero word reads best.
- Lavalier or phone close to the mouth; no music while filming.
- One take, one idea, 10–30 s. Say the location in the first sentence and the price clearly.
