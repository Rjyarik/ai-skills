# How to make a property promo video from listing photos

This is the process behind our "French chalet" demo: a ~47-second, 16:9 reel for a real-estate agency, built only from the photos and video in the agency's Instagram post. A presenter (AI character) serves a tennis ball on the island's court, catches it on the lawn in front of the house and walks the viewer through the property; drone fly-overs, amenities and rooms are cut in between, and it ends with a "DM ISLAND" offer.

Nothing was shot. Stills came from the listing, missing angles were generated, every scene was animated with a first/last-frame video model, and the edit was assembled with ffmpeg.

The whole process is packaged as the skill [`property-promo-pipeline`](../skills/property-promo-pipeline/SKILL.md) (character sheets and the montage script included).

## Tools

| Step | Tool | Cost |
|---|---|---|
| Stills from the listing video | Claude + ffmpeg, skill [`listing-video-frames`](../skills/listing-video-frames/SKILL.md) | free |
| Real location, satellite and street views, sun direction | Claude + browser, skill [`location-imagery-scout`](../skills/location-imagery-scout/SKILL.md) | free |
| Storyboard, scene table, all prompts | Claude (one shared doc, edited by comments) | - |
| Missing angles, macro details, presenter stills | Nano Banana (image model) | paid credits |
| Video clips from first/last frames, with voice | Seedance (video model) | paid credits |
| Upscale 480p drafts to 1080p/4K | [Real-ESRGAN kit](../real-esrgan-upscale/README.md) | free |
| Edit: speed ramps, cuts, grade, music ducking | Claude + ffmpeg (or DaVinci Resolve via [our MCP bridge](../davinci-resolve-mcp/README.md)) | free |
| Titles (glass text, kinetic captions) | HyperFrames, skills [`glass-text`](../skills/glass-text/SKILL.md), [`real-estate-kinetic-captions`](../skills/real-estate-kinetic-captions/SKILL.md) | - |

## 1. Collect the material

1. Give Claude the listing video or a screen recording of the Instagram post. With `listing-video-frames` it finds the scene cuts, takes the sharpest middle frame of each shot, builds a contact sheet and crops each photo to 16:9 (or 9:16) so the agency logo and app icons fall outside the frame. Nothing is inpainted.
2. Sort the frames: exterior (for drone shots), terrace and garden, amenities (pool, courts, jetty), each room, and in each room a "hero detail" to zoom out from (rattan lamps, a woven lampshade, a rug).
3. Find the real place with `location-imagery-scout`: coordinates, the exact house on aerial imagery (we used the national orthophoto at 20 cm/pixel, which is newer and sharper than global basemaps), what lies on each side, and the sun's azimuth and elevation for the season. This is what makes generated drone views believable.
4. Rule we learned: when an aerial and the agency's photos disagree (solar panels on the roof), the listing photos win. Keep what the property really has.

## 2. Write the script

Ask Claude for a storyboard doc. Ours ended up as 15 scenes in this order:

| # | Scene | Length in the edit | Source |
|---|---|---|---|
| A1 | Hook: on the court she says one line, then serves | ~4 s | Seedance, first + last frame + character sheet |
| A2/A3 | Next cut: she catches the ball on the lawn in front of the house and introduces the island | ~12 s | Seedance, real terrace photo as first frame |
| D1-D3 | Drone: wide -> low over the water -> over the roof -> down to the lawn | ~6 s total | Seedance from generated aerials |
| I1 | Amenities: pool, courts, jetty | 3 x 1.2 s | Seedance from real photos |
| A4 | Living room: she walks in, sits on the sofa, talks about the house | ~15 s, voice continues over the rooms | Seedance from the real living-room photo |
| R1-R4 | Rooms: lamp detail -> wide, living, kitchen, bedroom (left/right camera slides) | 1-1.5 s each | Seedance, real photos as first frames |
| A5 | Offer on the terrace: "DM me ISLAND" | ~8 s + fade | Seedance from the real terrace photo |

Language: English. Format: 16:9 (we only cropped real photos; outpainting to 9:16 would invent objects. For vertical reels, crop and generate vertically from the start.)

## 3. Write the prompts like a director

Every prompt is self-contained, because each one is sent as a separate request. Each one states:

- **Place**: the real location and what surrounds the house by compass direction.
- **Time and light**: e.g. "early-October morning, about an hour after sunrise, low warm sun from frame right". Recompute per camera position.
- **Camera**: body, lens, aperture, height, angle, movement ("Sony FX3, 35 mm, f/4, 1.2 m, level, slow push-in").
- **Composition**: what is where in the frame; keep empty space where the presenter or a title will go.
- **Action by seconds** (video): where she walks, how many steps, what her hands do on which words; the dialogue line inside the timing.
- **Sound**: voice, ball bounce, ambience, or silent.
- **Grade and realism**: "warm amber highlights, natural greens, fine grain, slight vignetting; real photograph, no CGI".
- **Don'ts**: "keep the architecture exactly as in the reference, no extra buildings, no text, no logos".

Example (background for the serve, Nano Banana):

```
Horizontal 16:9 photograph, real location. Use the attached court photo as the reference for the
courts: keep the terracotta surfaces, white lines, tall green chain-link fence and proportions exactly.
Location: the shared tennis courts of a private residential island on a river in France; beside them
the shared pool and a low white club building; tall poplars and willows; wooded hills beyond.
Camera: on the court behind the near baseline, looking down the court to the net. Sony FX3, 35 mm,
f/4, ISO 200, height 1.2 m, level. Keep an empty area left of centre where a player will be placed.
Time: early-October morning, an hour after sunrise; low warm sun from frame right, long shadows of the
net posts falling left; light haze over the trees.
Details: clay texture with brushed lines and footprints, a few balls by the fence, fallen leaves.
Grade: warm amber highlights, terracotta not oversaturated, natural greens. Real photograph, fine
grain, slight vignetting. No CGI, no people, no text, no logos, no watermarks.
```

The presenter: one character sheet (face, full body, outfits) attached to every image and video request, so she stays the same person. Two outfits: tennis dress on the court, sweater and jeans at the house.

## 4. Generate

- Images first (Nano Banana): missing drone angles, macro details, presenter stills (serve start/end, catch start/end).
- Then video (Seedance), packed per scene into a zip: numbered images + one `.txt` prompt that names the files. Generate **long and slow** (7-15 s, 24 fps, steady camera): speed is added in the edit, and long takes leave room to cut.
- First/last-frame pairs must have the same light. If a real photo is midday and the generated frame is morning, relight the photo first.
- Upscale the 480p results before editing: `upscale-video clip.mp4 clip_1080.mp4 --height 1080` ([Real-ESRGAN kit](../real-esrgan-upscale/README.md)).

## 5. Edit

Rules that came out of five rounds of feedback on this video:

- Short shots. Use the long takes as raw material: cut in, cut out, never place a whole clip.
- Never cut her speech. Find line starts and ends by audio, keep every word.
- Hook: start on her line, no walk-in. After the racket hits the ball keep only **0.5 s**, then cut straight to the catch (the ball never visibly reaches the net). Serve at normal speed, catch slightly fast (~1.3x).
- Walk-ins (lawn, living room, terrace): speed up 2-3x with a soft edge blur; slow back to 1x before she speaks.
- Drone: slow -> fast (up to 5x in the middle, motion blur) -> slow; three fly-overs in ~6 s total.
- Rooms: 1-1.5 s each, camera sped up, under her voice-over; show the kitchen on "kitchen", the bedroom on "bedroom".
- One light grade over everything (tame orange wood, match morning and daytime shots).
- Music under everything, ducked while she talks. Use a licensed track for anything you send out.
- Fade to black after the offer.

Claude did this edit in its cloud sandbox with ffmpeg from an edit list ([`montage.py`](../skills/property-promo-pipeline/scripts/montage.py)) (clip, in, out, speed, blur), so each revision ("drone too long", "less speed-up on the walk-in") was a one-line change and a re-render. The same timeline can be built in DaVinci Resolve with the MCP bridge (`build_timeline_fcpxml` for speed ramps and dissolves).

Titles come last, in HyperFrames: big semi-transparent glass words in the dress colour flying behind and in front of her, word-timed captions, and the "DM ISLAND" end card.

## 6. Send it

We sent the agency a short email: a hook question in the voice of a buyer ("Can I come and see the French chalet?"), "you'll get more messages like this with content like this", the video link (Drive/Vimeo, not an attachment), one line on what we do, and the offer to make such videos in batch for every listing they have. Mark the video as an AI concept and get the owner's OK before anything is published: the photos belong to the agency.
