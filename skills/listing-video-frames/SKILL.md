---
name: "listing-video-frames"
description: "Extract clean 16:9 stills from a property listing video or Instagram reel (scene cuts, no logos or UI) and pack them with a contact sheet."
---

# Listing video frames

Use when the user gives a listing video, a slideshow reel or a screen recording of Instagram and wants the property's photos as separate images (as first frames and references for Nano Banana / Seedance, or for the location search).

Reply in the user's language. Before running anything, say in one line what will run and wait for their yes (unless they already said to just do it).

## Steps
1. Probe: `ffprobe` duration, size, fps. A vertical slideshow usually holds one photo per 2-4 s, letterboxed or with a blurred background; a screen recording also has the app UI.
2. Find the shots: `ffmpeg -i in.mp4 -vf "select='gt(scene,0.3)',showinfo" -vsync vfr -f null -` and take the frame in the middle of each shot (the photo is static there; Ken Burns moves are smallest mid-shot). Merge shots shorter than 0.5 s into neighbours.
3. Make a contact sheet of the candidates (`tile`, with timestamps) and look at it before cropping: drop duplicates, transitions and blurred frames.
4. Crop each photo to its real content (remove letterbox, blurred fill, app UI), then to 16:9 for the film. Choose the crop window per photo so nothing important is cut, and so the agency's watermark, Instagram icons and captions fall outside it. Never inpaint or retouch the property itself.
5. Name files by number + content in English: `01_exterior_island.jpg`, `06_living_dining.jpg`, `12_pontoon.jpg`. Keep the original size; do not upscale.
6. Deliver: one zip of all frames + the contact sheet image; list in the reply which frames show what (exterior, rooms, amenities) and which are weak (low resolution, heavy colour cast, watermark across the subject).

## Notes
- Instagram drafts are often oversaturated (orange wood): leave the colour as is; colour is fixed in the edit.
- If the agency has the original photos, say that they would give much cleaner generations than frames from a reel.