#!/usr/bin/env python3
"""Validate topics.json against schemas/topics.schema.json and optionally enforce Review Gate approval.

Usage:
    python tools/validate_topics.py --input output/biology/topics.json --require-approved
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsonschema import validate

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = PROJECT_ROOT / "schemas" / "topics.schema.json"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate topics.json against topics.schema.json.")
    parser.add_argument("--input", "-i", required=True, help="Path to topics.json")
    parser.add_argument(
        "--require-approved",
        action="store_true",
        help="Fail with exit code 2 if approved is not true (Review Gate check).",
    )
    args = parser.parse_args()

    topics_path = Path(args.input)
    if not topics_path.is_file():
        raise FileNotFoundError(f"topics.json not found: {topics_path}")

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    data = json.loads(topics_path.read_text(encoding="utf-8"))
    validate(instance=data, schema=schema)

    if args.require_approved and not data.get("approved", False):
        print("REVIEW GATE BLOCKED: topics.json has approved=false. Get user approval first.", file=sys.stderr)
        return 2

    print(
        f"Valid topics.json: course='{data['course_name']}', "
        f"topics={len(data['topics'])}, approved={data['approved']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
