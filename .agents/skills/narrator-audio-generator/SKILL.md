---
name: narrator-audio-generator
description: >-
  Convert a chapter.md into a natural US English narrator script (audio_script.txt) and
  synthesize an MP3 audio file locally using Kokoro TTS (fixed voice: af_bella) on GPU.
---

# Narrator Audio Generator Skill

Use this skill to transform a finished `chapter.md` into a warm, natural-sounding US English narrated audio file (`chapter.mp3`) using the local Kokoro TTS model on GPU.

## Inputs
- `output/<course>/chapters/<NN>_<slug>/chapter.md`

## Outputs
Inside `output/<course>/chapters/<NN>_<slug>/audio/`:
- `audio_script.txt` (clean spoken narrator prose)
- `chapter.mp3` (synthesized with Kokoro TTS, fixed voice `af_bella`)

## Procedure

1. **Convert `chapter.md` to `audio_script.txt` (Narrator Style, US English):**
   - Write as an engaging, friendly US English audiobook narrator speaking directly to a middle-school listener.
   - **Remove all Markdown syntax:** no `#`, `*`, `_`, backticks, URLs, or raw tables.
   - Convert bullet lists and vocabulary sections into smooth spoken sentences with natural verbal transitions (e.g., *"First up..."*, *"Here is a quick real-world way to picture this..."*, *"Before we wrap up, let's recap the big ideas..."*).
   - Spell out symbols and abbreviations so TTS pronounces them cleanly (e.g., write `"carbon dioxide"` instead of `"CO2"` if clearer, `"percent"` instead of `"%"`, `"versus"` instead of `"vs."`).
   - Separate logical sections with blank lines (`\n\n`) — `generate_audio.py` inserts a natural 0.45s narrator pause between paragraphs.
   - Save to `output/<course>/chapters/<NN>_<slug>/audio/audio_script.txt`.

2. **Synthesize Audio Locally with Kokoro (Fixed Voice: `af_bella`):**
   ```bash
   .venv/bin/python tools/generate_audio.py \
     --input output/<course>/chapters/<NN>_<slug>/audio/audio_script.txt \
     --output output/<course>/chapters/<NN>_<slug>/audio/chapter.mp3
   ```
   - Voice is fixed to `af_bella` (US English narrator) inside `generate_audio.py`.
   - `generate_audio.py` automatically uses CUDA when a local GPU is available and coordinates via a GPU file lock so parallel Swarm workers run safely.
