---
name: nc-olympiad-pattern-researcher
description: >-
  Research North Carolina Science Olympiad (NCSO) Division B (middle school) event rules,
  past tournament question papers, section weightings, and Q&A patterns to build a
  validated exam_blueprint.json for mock Olympiad exam generation.
---

# NC Science Olympiad Pattern Researcher Skill

Research **North Carolina Science Olympiad (NCSO) Division B (Grades 6–8)** event rules, section weightings, and past tournament Q&A patterns for any Science Olympiad event, producing a validated `exam_blueprint.json` and `chapter_inventory.json`.

## Inputs
- `output/<course>/topics.json` (course name, event focus, and chapter list)
- `output/<course>/chapters/` (generated `chapter.md` files)

## Outputs
Inside `output/<course>/olympiad_exams/`:
- `chapter_inventory.json` (structured index of all chapters and content `##` sections)
- `exam_blueprint.json` (validated against `schemas/exam_blueprint.schema.json`)

## Procedure

### 1. Inventory Course Chapters
Scan all generated chapters so blueprint sections map cleanly to every chapter:
```bash
.venv/bin/python tools/inventory_chapters.py \
  --chapters-dir output/<course>/chapters/ \
  --output output/<course>/olympiad_exams/chapter_inventory.json
```

### 2. Research NCSO Division B Rules & Past Tournament Patterns
Use `search_web` to gather authentic **NC Science Olympiad Division B** patterns for the target event:
- **Official Rules & Weightings** (`ncscienceolympiad.ncsu.edu`, `soinc.org`):
  - Time limit (typically 50 minutes), team size (usually 2), allowed materials (cheat sheets/binders, calculator class, safety gear, or build devices).
  - Official section breakdown and percentage weights (e.g., Part I / II / III / IV).
- **Past Tournament Q&A Patterns** (`scioly.org` Test Exchange, `scio.ly`, NCSO Regional/State sample tests):
  - Supported question types in `schemas/mock_exam.schema.json`:
    - `mcq` — conceptual application, cause-and-effect, or scenario reasoning (not bare recall).
    - `true_false` — high-precision statements testing common misconceptions.
    - `matching` — pairing terms, specimens, parameters, or instruments to roles/categories.
    - `fill_blank` — exact terminology, zones, formulas, or indicator names.
    - `short_answer` — specimen/organism identification from clues or concise causal explanations.
    - `data_analysis` — multi-column mock field/lab tables requiring diagnosis and evidence-based reasoning.
    - `calculation` — quantitative formula, unit-conversion, or error-margin problems.
  - Standard **tiebreaker protocol** (pre-selected high-difficulty questions `TB #1`, `TB #2`, ... evaluated in order).
- **Originality Rule:** Never copy verbatim copyrighted exam questions. Extract *structure, stem patterns, rigor, and scoring style* so downstream mock exams are 100% original and grounded in the course's markdown chapters.

### 3. Map Chapters & Validate `exam_blueprint.json`
- Assign **every** chapter from `chapter_inventory.json` to at least one entry in `sections[].mapped_chapters` (zero orphaned chapters) and ensure `sections[].weight_percent` sums to ~100%.
- Include concrete `past_exam_patterns` with reusable `example_stem_template` strings and cite all reference URLs in `sources`.
- Write `output/<course>/olympiad_exams/exam_blueprint.json` matching `schemas/exam_blueprint.schema.json` and validate:
  ```bash
  .venv/bin/python tools/validate_blueprint.py \
    --input output/<course>/olympiad_exams/exam_blueprint.json
  ```
