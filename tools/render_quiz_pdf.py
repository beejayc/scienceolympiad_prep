#!/usr/bin/env python3
"""Validate quiz JSON against quiz.schema.json and render printable Quiz + Answer Key PDFs.

Usage:
    python tools/render_quiz_pdf.py --input output/biology/chapters/01_cells/quizzes/quiz_01.json
    python tools/render_quiz_pdf.py --input output/biology/chapters/01_cells/quizzes/
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from jsonschema import validate
from weasyprint import HTML

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = PROJECT_ROOT / "schemas" / "quiz.schema.json"
TEMPLATES_DIR = PROJECT_ROOT / "templates"


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def derive_output_names(json_path: Path, quiz_data: dict) -> tuple[str, str]:
    """Derive matching quiz_NN.pdf and answer_key_NN.pdf filenames."""
    match = re.search(r"(\d+)$", json_path.stem)
    suffix = match.group(1) if match else f"{quiz_data['quiz_number']:02d}"
    return f"quiz_{suffix}.pdf", f"answer_key_{suffix}.pdf"


def render_single_quiz(
    json_path: Path,
    output_dir: Path | None,
    schema: dict,
    jinja_env: Environment,
) -> tuple[Path, Path]:
    quiz_data = json.loads(json_path.read_text(encoding="utf-8"))
    validate(instance=quiz_data, schema=schema)

    target_dir = output_dir or json_path.parent
    target_dir.mkdir(parents=True, exist_ok=True)

    quiz_filename, key_filename = derive_output_names(json_path, quiz_data)
    quiz_pdf = target_dir / quiz_filename
    key_pdf = target_dir / key_filename

    quiz_html = jinja_env.get_template("quiz.html").render(**quiz_data)
    key_html = jinja_env.get_template("answer_key.html").render(**quiz_data)

    HTML(string=quiz_html, base_url=str(TEMPLATES_DIR)).write_pdf(str(quiz_pdf))
    HTML(string=key_html, base_url=str(TEMPLATES_DIR)).write_pdf(str(key_pdf))
    return quiz_pdf, key_pdf


def collect_quiz_jsons(input_path: Path) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    if input_path.is_dir():
        files = sorted(input_path.glob("quiz_*.json"))
        if not files:
            raise FileNotFoundError(f"No quiz_*.json files found in {input_path}")
        return files
    raise FileNotFoundError(f"Input path does not exist: {input_path}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render printable Practice Quiz and Answer Key PDFs from quiz JSON files."
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Path to a quiz JSON file or a directory containing quiz_*.json files.",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        help="Optional output directory for PDFs. Defaults to the same directory as each JSON file.",
    )
    args = parser.parse_args()

    schema = load_schema()
    jinja_env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )

    output_dir = Path(args.output_dir) if args.output_dir else None
    json_files = collect_quiz_jsons(Path(args.input))

    for json_path in json_files:
        quiz_pdf, key_pdf = render_single_quiz(json_path, output_dir, schema, jinja_env)
        print(f"Rendered {json_path.name} -> {quiz_pdf.name}, {key_pdf.name}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
