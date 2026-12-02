#!/usr/bin/env python3
"""End-to-end smoke test for all deterministic Sprint 1 CLI tools."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf
import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PYTHON = str(PROJECT_ROOT / ".venv" / "bin" / "python")


def run(cmd: list[str], expect_code: int = 0) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != expect_code:
        raise AssertionError(
            f"Command {cmd} exited {proc.returncode} (expected {expect_code}).\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def main() -> int:
    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    with tempfile.TemporaryDirectory(prefix=".smoke_test_", dir=PROJECT_ROOT) as tmp_dir:
        tmp = Path(tmp_dir)

        # 1. Create a sample PDF and test extract_pdf.py
        sample_pdf = tmp / "sample_science.pdf"
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((72, 72), "Unit 1: Photosynthesis\n- Plants use sunlight, water, and CO2.\n- Chloroplasts make glucose and oxygen.")
        doc.save(sample_pdf)
        doc.close()

        extracted_json = tmp / "extracted_pdfs.json"
        run([PYTHON, str(PROJECT_ROOT / "tools/extract_pdf.py"), "--input", str(sample_pdf), "--output", str(extracted_json)])
        extracted = json.loads(extracted_json.read_text(encoding="utf-8"))
        assert extracted["documents"][0]["page_count"] == 1
        assert "Photosynthesis" in extracted["documents"][0]["pages"][0]["text"]
        print("[PASS] extract_pdf.py")

        # 2. Test validate_topics.py (Review Gate enforcement)
        topics_path = tmp / "topics.json"
        topics_data = {
            "course_name": "Middle School Biology",
            "source_pdfs": ["sample_science.pdf"],
            "approved": False,
            "topics": [
                {
                    "index": 1,
                    "slug": "photosynthesis-basics",
                    "title": "How Plants Make Their Own Food",
                    "summary": "Explore how plants turn sunlight, water, and air into energy.",
                    "key_bullets": [
                        "Plants use sunlight, water, and CO2",
                        "Chloroplasts produce glucose and oxygen"
                    ]
                }
            ]
        }
        topics_path.write_text(json.dumps(topics_data, indent=2), encoding="utf-8")
        run([PYTHON, str(PROJECT_ROOT / "tools/validate_topics.py"), "--input", str(topics_path)], expect_code=0)
        run([PYTHON, str(PROJECT_ROOT / "tools/validate_topics.py"), "--input", str(topics_path), "--require-approved"], expect_code=2)

        topics_data["approved"] = True
        topics_path.write_text(json.dumps(topics_data, indent=2), encoding="utf-8")
        run([PYTHON, str(PROJECT_ROOT / "tools/validate_topics.py"), "--input", str(topics_path), "--require-approved"], expect_code=0)
        print("[PASS] validate_topics.py (schema + Review Gate)")

        # 3. Test render_quiz_pdf.py
        quiz_dir = tmp / "quizzes"
        quiz_dir.mkdir()
        quiz_json = quiz_dir / "quiz_01.json"
        quiz_data = {
            "course_name": "Middle School Biology",
            "chapter_number": 1,
            "chapter_title": "How Plants Make Their Own Food",
            "quiz_number": 1,
            "total_quizzes_in_chapter": 1,
            "quiz_title": "Practice Quiz 1: Photosynthesis Basics",
            "focus_sections": ["Sunlight as Power", "Inside the Chloroplast"],
            "instructions": "Circle the letter of the best answer for each question.",
            "questions": [
                {
                    "number": 1,
                    "prompt": "Which part of a plant cell acts like a tiny solar-powered kitchen?",
                    "choices": {
                        "A": "The chloroplast",
                        "B": "The cell wall",
                        "C": "The root hair",
                        "D": "The stem"
                    },
                    "correct_answer": "A",
                    "explanation": "Chloroplasts capture sunlight and use it to make glucose, just like a solar-powered kitchen."
                },
                {
                    "number": 2,
                    "prompt": "What gas do plants release into the air during photosynthesis?",
                    "choices": {
                        "A": "Nitrogen",
                        "B": "Oxygen",
                        "C": "Helium",
                        "D": "Argon"
                    },
                    "correct_answer": "B",
                    "explanation": "Plants take in carbon dioxide and release oxygen as a byproduct."
                }
            ]
        }
        quiz_json.write_text(json.dumps(quiz_data, indent=2), encoding="utf-8")
        run([PYTHON, str(PROJECT_ROOT / "tools/render_quiz_pdf.py"), "--input", str(quiz_dir)])

        quiz_pdf = quiz_dir / "quiz_01.pdf"
        key_pdf = quiz_dir / "answer_key_01.pdf"
        assert quiz_pdf.is_file() and quiz_pdf.stat().st_size > 5000
        assert key_pdf.is_file() and key_pdf.stat().st_size > 5000
        print(f"[PASS] render_quiz_pdf.py (quiz={quiz_pdf.stat().st_size}B, key={key_pdf.stat().st_size}B)")

        # 4. Test generate_audio.py (Kokoro TTS af_bella on RTX 3090)
        script_path = tmp / "audio_script.txt"
        script_path.write_text(
            "Welcome to Chapter One! Today we are exploring how plants make their own food.\n\n"
            "Think of a leaf like a tiny solar powered kitchen working quietly in the sun.",
            encoding="utf-8",
        )
        audio_mp3 = tmp / "chapter.mp3"
        proc = run([PYTHON, str(PROJECT_ROOT / "tools/generate_audio.py"), "--input", str(script_path), "--output", str(audio_mp3)])
        assert audio_mp3.is_file() and audio_mp3.stat().st_size > 10000
        print(f"[PASS] generate_audio.py ({proc.stdout.strip()}, size={audio_mp3.stat().st_size}B)")

    print("\nALL SMOKE TESTS PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
