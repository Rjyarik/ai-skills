# AI Skills — 10 camera moves for AI video

Ten Claude skills that turn a camera move into a ready video-model prompt: the move, the effect and the action stay fixed, while location, time, light and characters are yours to swap. Built for commercial video for social media and websites, and made to work with [HyperFrames](https://hyperframes.heygen.com) by HeyGen.

Every camera skill follows the same structure: the core of the move (what must not change), what to swap in, a prompt template, a source example, how to use it with HyperFrames (with or without a generated clip), and practical tips.

## Install

```bash
npx skills add Rjyarik/ai-skills
```

Works with Claude Code and other agents that read skills. On claude.ai, download a skill folder and upload it in Settings → Capabilities → Skills.

## The skills

| Skill | Move | Best for |
| --- | --- | --- |
| `camera-crash-zoom` | Locked camera, violent zoom from wide to extreme close-up in a fraction of a second | Punchlines, reactions, a product detail |
| `camera-dolly-zoom` | Dolly back while zooming in: the subject holds size, the background stretches (vertigo) | A moment of realisation, the customer's pain |
| `camera-orbit` | 180° circle around the subject at chest height | Hero shots of a founder, expert or product |
| `camera-crane-down` | Descends from high above the location to eye level | Opening shots, establishing a place |
| `camera-fpv-drone` | One continuous dive, low skim and pull-up onto the subject | Travel, hotels, real estate, events |
| `camera-rack-focus` | Still camera, focus shifts from a foreground object to the person behind it | Linking a product to a person |
| `camera-low-angle-tracking` | Knee-height camera moving backward as subjects walk at it in slow motion | Launches, team reveals, big announcements |
| `camera-top-down` | Straight-down view, slow clockwise rotation and slight descent | Tables, food, unboxing, maps |
| `camera-handheld` | Operator running behind the subject with organic shake | Energy, urgency, behind the scenes |
| `camera-dolly-out` | Fast pull back from a close-up to an extreme wide reveal | Revealing scale: a team, a catalogue, a system |

## More skills

| Skill | What it makes | Best for |
| --- | --- | --- |
| `draw-architecture-building` | CGI: a pencil draws an object from a floor plan and its renders, the lines lift into structure and the finished building matches the renders | Developers, architects, real estate launches |
| `real-estate-kinetic-captions` | A talking-head clip becomes a finished 9:16 reel on HyperFrames: word-timed captions, a giant location word behind the speaker, photo cards, price counter, spec chips, checklist, map pin, chat CTA, camera punches and shakes, sound effects, -14 LUFS | Agent and listing reels for Instagram, TikTok, Shorts |
| `glass-text` | HyperFrames title of see-through gold glass letters that bend and tint the footage under them, with sliding reflections and a light sweep; colors, opacity and font are adjustable | Luxury titles, hotel, yacht and real estate videos, transparent overlays |
| `listing-video-frames` | Clean 16:9 or 9:16 stills from a listing video or Instagram reel: scene cuts, crops without logos or UI, a contact sheet | First frames and references for image/video models |
| `location-imagery-scout` | Pins a property to real coordinates, gathers satellite, aerial and street-level imagery and sun direction, writes a location brief | Realistic drone and exterior prompts |
| `property-promo-pipeline` | End-to-end promo film for a listing: script with our AI presenter, director-style Nano Banana / Seedance prompt packs, then the ffmpeg montage (`montage.py`) with speed ramps, edge blur and music ducking; 16:9 or 9:16 | Agency pitch videos, listing reels |
| `transcribe-voice-message` | Offline Whisper (sherpa-onnx) transcription and translation of voice messages (.opus, .ogg, .m4a, .mp3, .wav) | Client voice notes, briefs |

`real-estate-kinetic-captions` ships Python scripts (transcription, person cutout, composition builder). It needs Node.js 22+, FFmpeg, Python 3.9+ and `pip install faster-whisper "rembg[cpu]" opencv-python numpy pillow`; see its `SKILL.md`.

## Guides

- [How to make a property promo video from listing photos](guides/property-promo-video.md): the full process behind our French chalet demo, from listing frames and satellite scouting to director-style prompts, generation, upscaling and the edit.

## DaVinci Resolve MCP

[`davinci-resolve-mcp/`](davinci-resolve-mcp/) lets Claude drive DaVinci Resolve, Free version included: timelines, clips, markers, color, Fusion, rendering and local AI. It is a patched copy of hiteshK03/davinci-resolve-mcp with a locked-down bridge (secret token, no browser access) and motion tools (speed ramps, Optical Flow, Fusion keyframes, dissolves). Setup for macOS, Windows and Linux plus troubleshooting are in its [README](davinci-resolve-mcp/README.md).

## Real-ESRGAN video upscaling

[`real-esrgan-upscale/`](real-esrgan-upscale/) upscales AI video drafts (480p/720p) to 1080p or 4K for free on your own GPU with the official portable Real-ESRGAN build. One-command installers and an upscale script for macOS, Windows and Linux, plus troubleshooting, are in its [README](real-esrgan-upscale/README.md).

## Credits

Made at ERE JOTA · Generated with HeyGen + Claude
