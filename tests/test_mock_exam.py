#!/usr/bin/env python3
"""End-to-end test for NC Science Olympiad mock exam tools, schemas, coverage audit, and PDF rendering."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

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


def extract_pdf_text(pdf_path: Path) -> str:
    doc = pymupdf.open(pdf_path)
    try:
        return "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()


def main() -> int:
    with tempfile.TemporaryDirectory(prefix=".mock_exam_test_", dir=PROJECT_ROOT) as tmp_dir:
        tmp = Path(tmp_dir)

        # 1. Create two sample chapters with multiple ## content sections + boilerplate headings
        chapters_dir = tmp / "chapters"
        ch1_dir = chapters_dir / "01_estuaries"
        ch2_dir = chapters_dir / "02_monitoring"
        ch1_dir.mkdir(parents=True)
        ch2_dir.mkdir(parents=True)

        (ch1_dir / "chapter.md").write_text(
            "# Chapter 1: Estuaries & Watersheds\n\n"
            "## What You'll Learn\n- Estuaries\n\n"
            "## Estuaries: Where Rivers Meet the Sea\nBrackish water mixes fresh and salt water.\n\n"
            "## Nutrient Cycling & Eutrophication\nExcess nutrients trigger algal blooms and hypoxia.\n\n"
            "## Key Vocabulary\n- Estuary: coastal mixing zone.\n\n"
            "## Chapter Recap\n- Summary.\n",
            encoding="utf-8",
        )
        (ch2_dir / "chapter.md").write_text(
            "# Chapter 2: Water Monitoring & Salinometers\n\n"
            "## Physical & Chemical Parameters\nSalinity, pH, turbidity, and DO measure water quality.\n\n"
            "## Salinometer Calibration\nSaltier water is denser so a hydrometer floats higher.\n",
            encoding="utf-8",
        )

        # 2. Test inventory_chapters.py
        inv_path = tmp / "chapter_inventory.json"
        run([
            PYTHON,
            str(PROJECT_ROOT / "tools/inventory_chapters.py"),
            "--chapters-dir",
            str(chapters_dir),
            "--output",
            str(inv_path),
        ])
        inv = json.loads(inv_path.read_text(encoding="utf-8"))
        assert inv["total_chapters"] == 2
        assert inv["total_content_sections"] == 4
        print("[PASS] inventory_chapters.py (synthetic chapters)")

        # Also test inventory_chapters.py against the real water-quality chapters if present
        real_chapters = PROJECT_ROOT / "output" / "water-quality" / "chapters"
        if real_chapters.is_dir():
            proc = run([
                PYTHON,
                str(PROJECT_ROOT / "tools/inventory_chapters.py"),
                "--chapters-dir",
                str(real_chapters),
            ])
            real_inv = json.loads(proc.stdout)
            assert real_inv["total_chapters"] == 10
            assert real_inv["total_content_sections"] >= 20
            print(
                f"[PASS] inventory_chapters.py (water-quality: {real_inv['total_chapters']} chapters, "
                f"{real_inv['total_content_sections']} content sections)"
            )

        # 3. Test validate_blueprint.py
        blueprint_path = tmp / "exam_blueprint.json"
        blueprint = {
            "course_name": "Water Quality (2027 Marine & Estuary Edition)",
            "event_name": "Water Quality",
            "division": "Division B",
            "organization": "North Carolina Science Olympiad",
            "season_year": "2027",
            "time_limit_minutes": 50,
            "team_size": 2,
            "allowed_materials": [
                "One 8.5x11 inch double-sided note sheet",
                "Two non-graphing Class II calculators",
                "Student-built salinometer/hydrometer",
            ],
            "tiebreaker_protocol": "Ties are broken by highest score on pre-selected questions TB #1 through TB #2 in order.",
            "target_question_count": {"min": 35, "max": 50},
            "sections": [
                {
                    "part_label": "Part I",
                    "title": "Marine & Estuary Ecology",
                    "weight_percent": 50,
                    "mapped_chapters": [1],
                    "typical_question_types": ["mcq", "true_false", "matching"],
                    "focus_notes": "Estuary circulation, watersheds, and eutrophication.",
                },
                {
                    "part_label": "Part II",
                    "title": "Water Monitoring & Salinometer Analysis",
                    "weight_percent": 50,
                    "mapped_chapters": [2],
                    "typical_question_types": ["fill_blank", "short_answer", "data_analysis", "calculation"],
                    "focus_notes": "Field data tables, parameter diagnostics, and hydrometer calculations.",
                },
            ],
            "question_type_mix": [
                {"question_type": "mcq", "target_percent": 35, "ncso_style_notes": "Scenario and cause-effect MCQs."},
                {"question_type": "data_analysis", "target_percent": 25, "ncso_style_notes": "Multi-site water table diagnostics."},
                {"question_type": "short_answer", "target_percent": 20, "ncso_style_notes": "Concise conceptual explanations."},
                {"question_type": "calculation", "target_percent": 20, "ncso_style_notes": "Salinity and accuracy math."},
            ],
            "past_exam_patterns": [
                {
                    "pattern_name": "Upstream vs Downstream Data Table",
                    "tournament_level": "NC Regional / State",
                    "description": "Compare two sites across DO, nitrates, and turbidity to diagnose pollution.",
                    "example_stem_template": "Using Table 1, explain why Site B has lower dissolved oxygen than Site A.",
                }
            ],
            "sources": [
                {
                    "title": "North Carolina Science Olympiad — Division B Water Quality",
                    "url": "https://ncscienceolympiad.ncsu.edu/",
                }
            ],
        }
        blueprint_path.write_text(json.dumps(blueprint, indent=2), encoding="utf-8")
        run([PYTHON, str(PROJECT_ROOT / "tools/validate_blueprint.py"), "--input", str(blueprint_path)])
        print("[PASS] validate_blueprint.py")

        # 4. Test render_mock_exam_pdf.py with all 7 question types + strict coverage
        exam_dir = tmp / "olympiad_exams"
        exam_dir.mkdir()
        exam_json = exam_dir / "mock_exam_01.json"

        secret_explanation_token = "UNIQUE_ANSWER_KEY_EXPLANATION_SENTINEL_991"
        exam_data = {
            "course_name": "Water Quality (2027 Marine & Estuary Edition)",
            "event_name": "Water Quality",
            "division": "Division B",
            "organization": "North Carolina Science Olympiad",
            "exam_number": 1,
            "exam_title": "NC Science Olympiad Division B Mock Exam #1: Water Quality",
            "tournament_level": "Regional",
            "time_limit_minutes": 50,
            "allowed_materials": [
                "One 8.5\" x 11\" double-sided cheat sheet",
                "Up to two Class II non-graphing calculators",
            ],
            "general_instructions": "Work with your partner. Show all work and units on calculation problems.",
            "tiebreaker_protocol": "Ties are broken by highest score on designated tiebreaker questions TB #1 then TB #2.",
            "sections": [
                {
                    "part_label": "Part I",
                    "title": "Marine & Estuary Ecology",
                    "weight_percent": 50,
                    "instructions": "Answer each question clearly using the bubbles or blanks provided.",
                    "questions": [
                        {
                            "number": 1,
                            "type": "mcq",
                            "points": 2,
                            "chapter_number": 1,
                            "source_section": "Estuaries: Where Rivers Meet the Sea",
                            "prompt": "Which term describes the mixture of freshwater and seawater found in an estuary?",
                            "choices": {
                                "A": "Distilled water",
                                "B": "Brackish water",
                                "C": "Hypersaline brine",
                                "D": "Groundwater",
                            },
                            "correct_answer": "B",
                            "explanation": f"Estuaries mix fresh river water and salty ocean water into brackish water. {secret_explanation_token}",
                        },
                        {
                            "number": 2,
                            "type": "true_false",
                            "points": 1,
                            "chapter_number": 1,
                            "source_section": "Nutrient Cycling & Eutrophication",
                            "prompt": "Algal blooms increase bottom dissolved oxygen when the algae die and decay.",
                            "correct_answer": "False",
                            "explanation": "Decomposing bacteria consume dissolved oxygen as they break down dead algae, causing hypoxia.",
                        },
                        {
                            "number": 3,
                            "type": "matching",
                            "points": 3,
                            "chapter_number": 1,
                            "source_section": "Estuaries: Where Rivers Meet the Sea",
                            "prompt": "Match each estuary role to its description.",
                            "matching_items": {
                                "stems": [
                                    {"label": "a", "text": "Nursery habitat"},
                                    {"label": "b", "text": "Natural filtration"},
                                    {"label": "c", "text": "Storm buffering"},
                                ],
                                "options": [
                                    {"letter": "A", "text": "Wetlands absorb wave energy and floodwaters"},
                                    {"letter": "B", "text": "Calm shallows shelter juvenile crabs and fish"},
                                    {"letter": "C", "text": "Marsh grasses trap upstream sediment and nutrients"},
                                ],
                            },
                            "correct_answer": "a-B, b-C, c-A",
                            "grading_rubric": "1 pt per correct match.",
                            "explanation": "Estuaries shelter young marine life, filter runoff, and buffer coastal storms.",
                        },
                    ],
                },
                {
                    "part_label": "Part II",
                    "title": "Water Monitoring & Salinometer Analysis",
                    "weight_percent": 50,
                    "instructions": "Use the field data table below to answer questions 4–7.",
                    "scenario_context": {
                        "title": "Coastal Estuary Sampling Survey",
                        "description": "Students sampled two sites along a North Carolina estuary after a heavy summer rainstorm.",
                        "data_table": {
                            "caption": "Table 1: Estuary Monitoring Data",
                            "headers": ["Site", "Salinity (%)", "DO (ppm)", "Turbidity (NTU)"],
                            "rows": [
                                ["Site A (Upstream)", "0.5%", "8.2", "5"],
                                ["Site B (Downstream)", "2.8%", "2.1", "42"],
                            ],
                        },
                    },
                    "questions": [
                        {
                            "number": 4,
                            "type": "fill_blank",
                            "points": 1,
                            "chapter_number": 2,
                            "source_section": "Physical & Chemical Parameters",
                            "prompt": "Water cloudiness measured in NTUs is called _______________.",
                            "correct_answer": "turbidity",
                            "accepted_answers": ["Turbidity"],
                            "explanation": "Turbidity measures how cloudy water is due to suspended particles.",
                        },
                        {
                            "number": 5,
                            "type": "data_analysis",
                            "points": 3,
                            "is_tiebreaker": True,
                            "tiebreaker_order": 1,
                            "chapter_number": 2,
                            "source_section": "Physical & Chemical Parameters",
                            "prompt": "Based on Table 1, explain why Site B poses a severe stress risk to fish compared to Site A.",
                            "response_lines": 3,
                            "correct_answer": "Site B has dangerously low DO (2.1 ppm, well below the 5 ppm stress threshold) and high turbidity (42 NTU) that can clog fish gills and block sunlight.",
                            "grading_rubric": "1.5 pts for citing low DO (2.1 ppm); 1.5 pts for citing high turbidity (42 NTU) or biological impact.",
                            "explanation": "DO below 5 ppm stresses aquatic life, and high turbidity reduces light penetration and irritates gills.",
                        },
                        {
                            "number": 6,
                            "type": "short_answer",
                            "points": 2,
                            "chapter_number": 2,
                            "source_section": "Salinometer Calibration",
                            "prompt": "Why does a floating hydrometer ride higher in 8% NaCl solution than in 2% NaCl solution?",
                            "response_lines": 2,
                            "correct_answer": "Higher salinity makes the water denser, increasing the buoyant force so less of the hydrometer needs to be submerged.",
                            "explanation": "Saltier water has greater density, pushing the sealed tube higher out of the liquid.",
                        },
                        {
                            "number": 7,
                            "type": "calculation",
                            "points": 3,
                            "is_tiebreaker": True,
                            "tiebreaker_order": 2,
                            "chapter_number": 2,
                            "source_section": "Salinometer Calibration",
                            "prompt": "A team measures an unknown NaCl solution as 4.3%, and the true concentration is 4.0%. Calculate the absolute error and state whether it earns full accuracy credit at a Regional tournament (±1.0%).",
                            "correct_answer": "0.3% error; Yes, earns full credit (within ±1.0%)",
                            "accepted_answers": ["0.3%; Yes", "+0.3% error, full credit"],
                            "grading_rubric": "1 pt for |4.3 - 4.0| = 0.3%; 1 pt for units (%); 1 pt for concluding full credit.",
                            "explanation": "|4.3% - 4.0%| = 0.3%, which is well within the ±1.0% Regional tolerance.",
                        },
                    ],
                },
            ],
        }
        exam_json.write_text(json.dumps(exam_data, indent=2), encoding="utf-8")

        run([
            PYTHON,
            str(PROJECT_ROOT / "tools/render_mock_exam_pdf.py"),
            "--input",
            str(exam_json),
            "--chapters-dir",
            str(chapters_dir),
            "--strict-coverage",
        ])

        exam_pdf = exam_dir / "mock_exam_01.pdf"
        key_pdf = exam_dir / "mock_exam_01_answer_key.pdf"
        assert exam_pdf.is_file() and exam_pdf.stat().st_size > 10000
        assert key_pdf.is_file() and key_pdf.stat().st_size > 10000

        # Verify zero answer-key leakage into the student exam PDF
        exam_text = extract_pdf_text(exam_pdf)
        key_text = extract_pdf_text(key_pdf)
        assert secret_explanation_token not in exam_text, "Answer key explanation leaked into student exam PDF!"
        assert secret_explanation_token in key_text, "Expected explanation missing from answer key PDF!"
        assert "TB #1" in exam_text and "TB #2" in exam_text
        assert "Coverage Audit" in key_text
        print(
            f"[PASS] render_mock_exam_pdf.py (exam={exam_pdf.stat().st_size}B, "
            f"key={key_pdf.stat().st_size}B, zero answer leakage verified)"
        )

        # 5. Verify --strict-coverage fails with exit code 2 when a section is missing
        exam_data["sections"][1]["questions"] = [
            q for q in exam_data["sections"][1]["questions"] if q["source_section"] != "Salinometer Calibration"
        ]
        # Re-number remaining questions sequentially
        for idx, q in enumerate(
            [q for s in exam_data["sections"] for q in s["questions"]], start=1
        ):
            q["number"] = idx
        exam_missing = exam_dir / "mock_exam_02.json"
        exam_missing.write_text(json.dumps(exam_data, indent=2), encoding="utf-8")
        run(
            [
                PYTHON,
                str(PROJECT_ROOT / "tools/render_mock_exam_pdf.py"),
                "--input",
                str(exam_missing),
                "--chapters-dir",
                str(chapters_dir),
                "--strict-coverage",
            ],
            expect_code=2,
        )
        print("[PASS] render_mock_exam_pdf.py (--strict-coverage rejects missing markdown section)")

    print("\nALL MOCK EXAM TESTS PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
