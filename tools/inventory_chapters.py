#!/usr/bin/env python3
"""Scan all chapter.md files in a course directory and extract a structured section inventory.

Used by the olympiad-mock-exam-generator skill to ensure 100% coverage of all chapters
and markdown sections across a course.

Usage:
    python tools/inventory_chapters.py --chapters-dir output/water-quality/chapters/
    python tools/inventory_chapters.py --chapters-dir output/water-quality/chapters/ --output output/water-quality/olympiad_exams/chapter_inventory.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BOILERPLATE_HEADINGS = {
    "what you'll learn",
    "key vocabulary",
    "chapter recap",
    "summary",
    "recap",
}


def parse_chapter_markdown(chapter_path: Path) -> dict:
    """Parse a single chapter.md file into chapter metadata and section headings."""
    text = chapter_path.read_text(encoding="utf-8")
    folder_name = chapter_path.parent.name

    folder_match = re.match(r"^(\d+)_(.+)$", folder_name)
    chapter_number = int(folder_match.group(1)) if folder_match else 0
    slug = folder_match.group(2) if folder_match else folder_name

    title = folder_name
    content_sections: list[dict] = []
    boilerplate_sections: list[str] = []
    current_section: dict | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("# ") and not line.startswith("## "):
            title = line[2:].strip()
            title = re.sub(r"^Chapter\s+\d+\s*:\s*", "", title, flags=re.IGNORECASE)
        elif line.startswith("## "):
            heading = line[3:].strip()
            if heading.lower() in BOILERPLATE_HEADINGS:
                boilerplate_sections.append(heading)
                current_section = None
            else:
                current_section = {"heading": heading, "subsections": []}
                content_sections.append(current_section)
        elif line.startswith("### ") and current_section is not None:
            current_section["subsections"].append(line[4:].strip())

    word_count = len(re.findall(r"\b\w+\b", text))

    return {
        "chapter_number": chapter_number,
        "slug": slug,
        "title": title,
        "file_path": str(chapter_path),
        "word_count": word_count,
        "content_sections": content_sections,
        "boilerplate_sections": boilerplate_sections,
    }


def build_inventory(chapters_dir: Path) -> dict:
    """Scan all <NN>_<slug>/chapter.md files under chapters_dir."""
    if not chapters_dir.is_dir():
        raise FileNotFoundError(f"Chapters directory not found: {chapters_dir}")

    chapter_files = sorted(chapters_dir.glob("*/chapter.md"))
    if not chapter_files:
        raise FileNotFoundError(f"No */chapter.md files found in {chapters_dir}")

    chapters = [parse_chapter_markdown(p) for p in chapter_files]
    chapters.sort(key=lambda c: (c["chapter_number"], c["slug"]))

    total_content_sections = sum(len(c["content_sections"]) for c in chapters)
    return {
        "chapters_dir": str(chapters_dir),
        "total_chapters": len(chapters),
        "total_content_sections": total_content_sections,
        "chapters": chapters,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inventory all chapters and markdown sections for mock Olympiad exam coverage."
    )
    parser.add_argument(
        "--chapters-dir",
        "-c",
        required=True,
        help="Path to output/<course>/chapters/ directory.",
    )
    parser.add_argument(
        "--output",
        "-o",
        help="Optional output JSON path. If omitted, prints formatted JSON to stdout.",
    )
    args = parser.parse_args()

    inventory = build_inventory(Path(args.chapters_dir))
    payload = json.dumps(inventory, indent=2, ensure_ascii=False)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload + "\n", encoding="utf-8")
        print(
            f"Wrote inventory to {out_path} "
            f"(chapters={inventory['total_chapters']}, content_sections={inventory['total_content_sections']})"
        )
    else:
        print(payload)

    return 0


if __name__ == "__main__":
    sys.exit(main())
