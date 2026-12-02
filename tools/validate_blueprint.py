#!/usr/bin/env python3
"""Validate exam_blueprint.json against schemas/exam_blueprint.schema.json.

Usage:
    python tools/validate_blueprint.py --input output/water-quality/olympiad_exams/exam_blueprint.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsonschema import validate

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = PROJECT_ROOT / "schemas" / "exam_blueprint.schema.json"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate exam_blueprint.json against exam_blueprint.schema.json."
    )
    parser.add_argument("--input", "-i", required=True, help="Path to exam_blueprint.json")
    args = parser.parse_args()

    blueprint_path = Path(args.input)
    if not blueprint_path.is_file():
        raise FileNotFoundError(f"exam_blueprint.json not found: {blueprint_path}")

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    data = json.loads(blueprint_path.read_text(encoding="utf-8"))
    validate(instance=data, schema=schema)

    section_weight_sum = sum(s["weight_percent"] for s in data["sections"])
    if abs(section_weight_sum - 100) > 5:
        print(
            f"WARNING: Section weights sum to {section_weight_sum}% (expected ~100%).",
            file=sys.stderr,
        )

    print(
        f"Valid exam_blueprint.json: event='{data['event_name']}' ({data['division']}), "
        f"sections={len(data['sections'])}, patterns={len(data['past_exam_patterns'])}, "
        f"sources={len(data['sources'])}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
