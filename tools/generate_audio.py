#!/usr/bin/env python3
"""Generate US English narrator audio from an audio_script.txt file using Kokoro TTS on GPU.

Voice is fixed to `af_bella` (US English narrator) by design.
Uses an exclusive file lock around CUDA synthesis so parallel Swarm workers safely share the GPU.

Usage:
    python tools/generate_audio.py --input output/biology/chapters/01_cells/audio/audio_script.txt \
                                   --output output/biology/chapters/01_cells/audio/chapter.mp3
"""

from __future__ import annotations

import argparse
import fcntl
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from kokoro import KPipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Fixed narrator configuration (not user-selectable)
FIXED_REPO_ID = "hexgrad/Kokoro-82M"
FIXED_LANG_CODE = "a"  # American English
FIXED_VOICE = "af_bella"
SAMPLE_RATE = 24000
PARAGRAPH_PAUSE_SECONDS = 0.45
GPU_LOCK_PATH = PROJECT_ROOT / ".kokoro_gpu.lock"


def split_paragraphs(text: str) -> list[str]:
    """Split script into clean, non-empty narration paragraphs."""
    raw_blocks = [block.strip() for block in text.replace("\r\n", "\n").split("\n\n")]
    return [" ".join(line.strip() for line in b.splitlines() if line.strip()) for b in raw_blocks if b.strip()]


def synthesize_paragraphs(paragraphs: list[str], speed: float = 1.0) -> np.ndarray:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[Kokoro] Loading pipeline (voice={FIXED_VOICE}, device={device})...")
    pipeline = KPipeline(lang_code=FIXED_LANG_CODE, repo_id=FIXED_REPO_ID, device=device)

    pause = np.zeros(int(SAMPLE_RATE * PARAGRAPH_PAUSE_SECONDS), dtype=np.float32)
    chunks: list[np.ndarray] = []

    for idx, para in enumerate(paragraphs, start=1):
        generator = pipeline(para, voice=FIXED_VOICE, speed=speed)
        for _gs, _ps, audio in generator:
            if audio is not None and len(audio) > 0:
                chunks.append(np.asarray(audio, dtype=np.float32))
        if idx < len(paragraphs):
            chunks.append(pause)

    if not chunks:
        raise RuntimeError("Kokoro produced no audio output for the provided script.")

    return np.concatenate(chunks)


def encode_mp3(wav_path: Path, mp3_path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to encode .mp3 output, but was not found in PATH.")
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(wav_path),
        "-codec:a",
        "libmp3lame",
        "-b:a",
        "128k",
        "-loglevel",
        "error",
        str(mp3_path),
    ]
    subprocess.run(cmd, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate US English narrator audio (af_bella) using local Kokoro TTS."
    )
    parser.add_argument("--input", "-i", required=True, help="Path to audio_script.txt")
    parser.add_argument("--output", "-o", required=True, help="Output audio path (.mp3 or .wav)")
    parser.add_argument("--speed", type=float, default=1.0, help="Narration speed multiplier (default: 1.0)")
    args = parser.parse_args()

    in_path = Path(args.input)
    out_path = Path(args.output)
    if not in_path.is_file():
        raise FileNotFoundError(f"Audio script not found: {in_path}")

    script_text = in_path.read_text(encoding="utf-8")
    paragraphs = split_paragraphs(script_text)
    if not paragraphs:
        raise ValueError(f"Audio script is empty: {in_path}")

    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Acquire GPU lock so parallel Swarm workers serialize GPU synthesis safely
    GPU_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with GPU_LOCK_PATH.open("w") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            waveform = synthesize_paragraphs(paragraphs, speed=args.speed)
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)

    duration_sec = len(waveform) / SAMPLE_RATE
    if out_path.suffix.lower() == ".wav":
        sf.write(str(out_path), waveform, SAMPLE_RATE)
    else:
        # Write temp WAV inside out_path.parent so Snap-packaged ffmpeg can access it
        with tempfile.NamedTemporaryFile(suffix=".wav", dir=out_path.parent, delete=False) as tmp:
            tmp_wav = Path(tmp.name)
        try:
            sf.write(str(tmp_wav), waveform, SAMPLE_RATE)
            encode_mp3(tmp_wav, out_path)
        finally:
            tmp_wav.unlink(missing_ok=True)

    print(f"[Kokoro] Generated {out_path} ({duration_sec:.1f}s, voice={FIXED_VOICE})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
