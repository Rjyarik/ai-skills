#!/usr/bin/env python3
"""Word-level transcript with faster-whisper.

Writes <project>/words.json  -> [{"w": "Terraza", "start": 1.23, "end": 1.61}, ...]
       <project>/transcript.txt (plain text, for the plan)

Usage: python3 transcribe.py PROJECT_DIR [--lang es|en|ru|auto] [--model small]
Needs: pip install faster-whisper   (the model downloads on first run)
"""
import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--lang", default="auto")
    ap.add_argument("--model", default="small",
                    help="tiny/base/small/medium/large-v3; small is a good speed/accuracy balance")
    ap.add_argument("--audio", default=None, help="defaults to PROJECT/assets/voice.wav")
    a = ap.parse_args()

    from faster_whisper import WhisperModel  # imported late so --help works without it

    proj = Path(a.project)
    audio = a.audio or str(proj / "assets" / "voice.wav")
    model = WhisperModel(a.model, device="auto", compute_type="int8")
    segments, info = model.transcribe(
        audio,
        language=None if a.lang == "auto" else a.lang,
        word_timestamps=True,
        vad_filter=True,
    )

    words, lines = [], []
    for seg in segments:
        lines.append(seg.text.strip())
        for w in seg.words or []:
            text = w.word.strip()
            if text:
                words.append({"w": text, "start": round(w.start, 3), "end": round(w.end, 3)})

    (proj / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1))
    (proj / "transcript.txt").write_text("\n".join(lines) + "\n")
    print(f"language={info.language} words={len(words)}")
    for w in words:
        print(f'{w["start"]:6.2f}-{w["end"]:6.2f}  {w["w"]}')


if __name__ == "__main__":
    main()
