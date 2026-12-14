---
name: "transcribe-voice-message"
description: "Transcribe and translate voice messages or audio files (WhatsApp .opus, .ogg, .m4a, .mp3, .wav) with offline Whisper; use when the user uploads audio to transcribe or translate."
---

# Transcribing voice messages

In sandboxes where Hugging Face is blocked (as in Claude's workspace), faster-whisper / openai-whisper cannot download models. Use sherpa-onnx (from PyPI) and the Whisper model from the sherpa-onnx GitHub release, which downloads fine.

## 1. Setup (skip any step that is already done)

```bash
mkdir -p /home/claude/models && cd /home/claude/models
[ -d sherpa-onnx-whisper-small ] || { curl -sSL -o w.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.tar.bz2 && tar xjf w.tar.bz2 && rm w.tar.bz2; }
python3 -c "import sherpa_onnx" 2>/dev/null || pip install --break-system-packages -q sherpa-onnx
```

The small model is about 640 MB and handles Spanish, Russian, English and others well. For very short or noisy clips, the same release also has `sherpa-onnx-whisper-medium.tar.bz2` (slower).

## 2. Convert the audio to 16 kHz mono WAV

```bash
ffmpeg -v error -y -i "<input file>" -ar 16000 -ac 1 /home/claude/a.wav
```

## 3. Transcribe

Whisper only takes 30 seconds per pass, so the script cuts the audio at the quietest point between 20 s and 28 s of each chunk. Write it to /home/claude/tr.py (outside any download folder) if it is not already there:

```python
import sys, wave, numpy as np, sherpa_onnx as so
d = "/home/claude/models/sherpa-onnx-whisper-small/"
lang = sys.argv[2] if len(sys.argv) > 2 else ""   # "" = auto-detect
r = so.OfflineRecognizer.from_whisper(
    encoder=d+"small-encoder.int8.onnx", decoder=d+"small-decoder.int8.onnx",
    tokens=d+"small-tokens.txt", language=lang, task="transcribe", num_threads=2)
w = wave.open(sys.argv[1])
x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)/32768
sr = 16000; win = int(0.03*sr); pos = 0
while pos < len(x):
    end = pos + 28*sr
    if end < len(x):
        seg = x[pos+20*sr:end]
        e = [np.abs(seg[i:i+win]).mean() for i in range(0, len(seg)-win, win)]
        end = pos + 20*sr + int(np.argmin(e))*win + win//2
    else:
        end = len(x)
    s = r.create_stream(); s.accept_waveform(sr, x[pos:end]); r.decode_stream(s)
    print(f"[{pos/sr:.0f}s] {s.result.text}", flush=True)
    pos = end
```

Run: `python3 /home/claude/tr.py /home/claude/a.wav es` (pass the language code when it is known, e.g. es, ru or en; leave it out to auto-detect). Use a foreground timeout of about 10 minutes for long messages.

## 4. Reply

- When asked to translate, give a clean, natural translation into the user's language, not a word-for-word one. Smooth over filler and false starts.
- Mark names or terms the model may have misheard ("name sounds like…") instead of guessing silently.
- End with a one or two line summary of what the speaker wants or proposes.
- Show the original transcript only if the user asks for it.