#!/usr/bin/env python3
"""Validate mock_exam_NN.json against mock_exam.schema.json and render printable
Mock Olympiad Practice Exam + Separate Answer Key PDFs.

Usage:
    python tools/render_mock_exam_pdf.py --input output/water-quality/olympiad_exams/mock_exam_01.json
    python tools/render_mock_exam_pdf.py --input output/water-quality/olympiad_exams/ --chapters-dir output/water-quality/chapters/ --strict-coverage
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from jsonschema import validate
from weasyprint import HTML

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = PROJECT_ROOT / "schemas" / "mock_exam.schema.json"
TEMPLATES_DIR = PROJECT_ROOT / "templates"

# Allow importing sibling module when invoked directly as a script
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory_chapters import build_inventory  # noqa: E402


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def format_points(val: float) -> str:
    return str(int(val)) if float(val).is_integer() else f"{val:.1f}"


def normalize_heading(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def derive_output_names(json_path: Path, exam_data: dict) -> tuple[str, str]:
    """Derive matching mock_exam_NN.pdf and mock_exam_NN_answer_key.pdf filenames."""
    match = re.search(r"(\d+)$", json_path.stem)
    suffix = match.group(1) if match else f"{exam_data['exam_number']:02d}"
    return f"mock_exam_{suffix}.pdf", f"mock_exam_{suffix}_answer_key.pdf"


def validate_exam_integrity(exam_data: dict) -> list[str]:
    """Check sequential question numbering, matching labels, and tiebreaker ordering."""
    errors: list[str] = []
    seen_numbers: list[int] = []
    tb_orders: list[int] = []

    for section in exam_data["sections"]:
        for q in section["questions"]:
            seen_numbers.append(q["number"])
            if q.get("is_tiebreaker"):
                if "tiebreaker_order" not in q:
                    errors.append(
                        f"Question {q['number']} has is_tiebreaker=true but is missing tiebreaker_order."
                    )
                else:
                    tb_orders.append(q["tiebreaker_order"])

    expected_numbers = list(range(1, len(seen_numbers) + 1))
    if seen_numbers != expected_numbers:
        errors.append(
            f"Question numbers must be strictly sequential 1..{len(seen_numbers)}, got {seen_numbers}."
        )

    if tb_orders:
        expected_tb = list(range(1, len(tb_orders) + 1))
        if sorted(tb_orders) != expected_tb:
            errors.append(
                f"tiebreaker_order values must be unique 1..{len(tb_orders)}, got {sorted(tb_orders)}."
            )

    return errors


def check_chapter_coverage(exam_data: dict, chapters_dir: Path) -> dict:
    """Compare questions in exam_data against all chapters and content sections in chapters_dir."""
    inventory = build_inventory(chapters_dir)
    covered_chapters: set[int] = set()
    covered_sections_by_ch: dict[int, set[str]] = defaultdict(set)

    for section in exam_data["sections"]:
        for q in section["questions"]:
            ch = q["chapter_number"]
            covered_chapters.add(ch)
            covered_sections_by_ch[ch].add(normalize_heading(q["source_section"]))

    missing_chapters: list[int] = []
    missing_sections: list[tuple[int, str]] = []

    for ch_info in inventory["chapters"]:
        ch_num = ch_info["chapter_number"]
        if ch_num not in covered_chapters:
            missing_chapters.append(ch_num)
        covered_norms = covered_sections_by_ch.get(ch_num, set())
        for sec in ch_info["content_sections"]:
            sec_norm = normalize_heading(sec["heading"])
            matched = any(
                sec_norm == c or sec_norm in c or c in sec_norm for c in covered_norms
            )
            if not matched:
                missing_sections.append((ch_num, sec["heading"]))

    return {
        "total_chapters": inventory["total_chapters"],
        "covered_chapters": len(covered_chapters),
        "missing_chapters": missing_chapters,
        "total_content_sections": inventory["total_content_sections"],
        "missing_sections": missing_sections,
    }


def enrich_template_context(exam_data: dict) -> dict:
    """Compute totals, section breakdowns, tiebreakers, and chapter coverage matrix."""
    total_points = 0.0
    total_questions = 0
    section_summaries: list[dict] = []
    tiebreakers: list[dict] = []
    coverage_map: dict[int, dict] = {}

    for section in exam_data["sections"]:
        sec_points = sum(float(q["points"]) for q in section["questions"])
        sec_q_count = len(section["questions"])
        total_points += sec_points
        total_questions += sec_q_count
        section_summaries.append(
            {
                "part_label": section["part_label"],
                "title": section["title"],
                "weight_percent": section.get("weight_percent"),
                "question_count": sec_q_count,
                "points": format_points(sec_points),
            }
        )

        for q in section["questions"]:
            if q.get("is_tiebreaker"):
                tiebreakers.append(
                    {
                        "order": q["tiebreaker_order"],
                        "number": q["number"],
                        "part_label": section["part_label"],
                        "type": q["type"],
                        "points": format_points(q["points"]),
                        "correct_answer": q["correct_answer"],
                    }
                )
            ch = q["chapter_number"]
            if ch not in coverage_map:
                coverage_map[ch] = {"chapter_number": ch, "sections": [], "question_numbers": []}
            if q["source_section"] not in coverage_map[ch]["sections"]:
                coverage_map[ch]["sections"].append(q["source_section"])
            coverage_map[ch]["question_numbers"].append(q["number"])

    tiebreakers.sort(key=lambda t: t["order"])
    coverage_rows = [coverage_map[k] for k in sorted(coverage_map)]

    ctx = dict(exam_data)
    ctx["total_points"] = format_points(total_points)
    ctx["total_questions"] = total_questions
    ctx["section_summaries"] = section_summaries
    ctx["tiebreakers"] = tiebreakers
    ctx["coverage_rows"] = coverage_rows
    ctx["format_points"] = format_points
    return ctx


def render_single_exam(
    json_path: Path,
    output_dir: Path | None,
    schema: dict,
    jinja_env: Environment,
    chapters_dir: Path | None = None,
    strict_coverage: bool = False,
) -> tuple[Path, Path]:
    exam_data = json.loads(json_path.read_text(encoding="utf-8"))
    validate(instance=exam_data, schema=schema)

    integrity_errors = validate_exam_integrity(exam_data)
    if integrity_errors:
        raise ValueError(
            f"Integrity errors in {json_path.name}:\n  - " + "\n  - ".join(integrity_errors)
        )

    if chapters_dir is not None:
        cov = check_chapter_coverage(exam_data, chapters_dir)
        print(
            f"Coverage audit ({json_path.name}): "
            f"chapters={cov['covered_chapters']}/{cov['total_chapters']}, "
            f"missing_sections={len(cov['missing_sections'])}/{cov['total_content_sections']}"
        )
        if cov["missing_chapters"]:
            print(f"  Missing chapters: {cov['missing_chapters']}", file=sys.stderr)
        if cov["missing_sections"]:
            for ch_num, sec_name in cov["missing_sections"]:
                print(f"  Missing section: Chapter {ch_num} -> '{sec_name}'", file=sys.stderr)
        if strict_coverage and (cov["missing_chapters"] or cov["missing_sections"]):
            raise SystemExit(2)

    target_dir = output_dir or json_path.parent
    target_dir.mkdir(parents=True, exist_ok=True)

    exam_filename, key_filename = derive_output_names(json_path, exam_data)
    exam_pdf = target_dir / exam_filename
    key_pdf = target_dir / key_filename

    context = enrich_template_context(exam_data)
    exam_html = jinja_env.get_template("mock_exam.html").render(**context)
    key_html = jinja_env.get_template("mock_exam_answer_key.html").render(**context)

    HTML(string=exam_html, base_url=str(TEMPLATES_DIR)).write_pdf(str(exam_pdf))
    HTML(string=key_html, base_url=str(TEMPLATES_DIR)).write_pdf(str(key_pdf))
    return exam_pdf, key_pdf


def collect_exam_jsons(input_path: Path) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    if input_path.is_dir():
        files = sorted(input_path.glob("mock_exam_*.json"))
        if not files:
            raise FileNotFoundError(f"No mock_exam_*.json files found in {input_path}")
        return files
    raise FileNotFoundError(f"Input path does not exist: {input_path}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render printable Mock Olympiad Practice Exam and Separate Answer Key PDFs."
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Path to a mock_exam_NN.json file or directory containing mock_exam_*.json files.",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        help="Optional output directory for PDFs. Defaults to the same directory as each JSON file.",
    )
    parser.add_argument(
        "--chapters-dir",
        "-c",
        help="Optional path to output/<course>/chapters/ to audit chapter & section coverage.",
    )
    parser.add_argument(
        "--strict-coverage",
        action="store_true",
        help="Exit with code 2 if any chapter or content markdown section is missing from the exam.",
    )
    args = parser.parse_args()

    schema = load_schema()
    jinja_env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )

    output_dir = Path(args.output_dir) if args.output_dir else None
    chapters_dir = Path(args.chapters_dir) if args.chapters_dir else None
    json_files = collect_exam_jsons(Path(args.input))

    for json_path in json_files:
        exam_pdf, key_pdf = render_single_exam(
            json_path,
            output_dir,
            schema,
            jinja_env,
            chapters_dir=chapters_dir,
            strict_coverage=args.strict_coverage,
        )
        print(f"Rendered {json_path.name} -> {exam_pdf.name}, {key_pdf.name}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
