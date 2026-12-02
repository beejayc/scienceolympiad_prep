---
name: olympiad-mock-exam-generator
description: >-
  Generate full-length NC Science Olympiad Division B mock practice exams and separate
  printable Answer Keys & Scoring Rubrics covering every chapter and content section across
  a course's markdown study material.
---

# Olympiad Mock Practice Exam Generator Skill

Generate one or more full-length, printable **NC Science Olympiad (Division B) Mock Practice Exams** (`mock_exam_NN.pdf`) and separate **Answer Keys & Scoring Rubrics** (`mock_exam_NN_answer_key.pdf`) covering **100% of chapters and content `##` sections** in `output/<course>/chapters/*/chapter.md`.

## Inputs
- `output/<course>/chapters/<NN>_<slug>/chapter.md` (all generated markdown chapters)
- `output/<course>/olympiad_exams/exam_blueprint.json` and `chapter_inventory.json` (if missing, run **`nc-olympiad-pattern-researcher`** first)

## Outputs
Inside `output/<course>/olympiad_exams/`:
- `mock_exam_01.json` (validated against `schemas/mock_exam.schema.json`)
- `mock_exam_01.pdf` (Student Mock Practice Exam — zero answers included)
- `mock_exam_01_answer_key.pdf` (Separate Answer Key, Tiebreaker Key, Coverage Audit & Scoring Rubrics)
- Additional sets (`mock_exam_02.*`, `mock_exam_03.*`, etc.) for Regional vs. State practice rounds as requested.

## Procedure

### 1. Load Blueprint, Inventory & Chapters
1. If `exam_blueprint.json` or `chapter_inventory.json` is missing, run **`nc-olympiad-pattern-researcher`** first (or refresh `chapter_inventory.json` via `tools/inventory_chapters.py` if chapters were edited).
2. Read `exam_blueprint.json`, `chapter_inventory.json`, and all `chapter.md` files so every question is factually grounded in the study material.

### 2. Plan 100% Section Coverage & Authentic NCSO Mix
- **Mandatory Coverage:** Every chapter and every content `##` section in `chapter_inventory.json` must be covered by at least one question using its exact `chapter_number` and `source_section` heading.
- **Structure & Length:** Mirror `exam_blueprint.json` sections and weights; target **35–55 questions (~80–100 points)** for a full 50-minute Division B exam (adjust only if the user requests a shorter mini-mock).
- **Authentic Formats:** Match `question_type_mix` and `past_exam_patterns`:
  - Include at least **1–2 `scenario_context` data tables** paired with `data_analysis` and `calculation` questions.
  - For hands-on/build event sections, test underlying physics/principles, calibration, rule compliance, and error-margin calculations.
- **Tiebreakers:** Mark **4–6 challenging questions** across sections with `"is_tiebreaker": true` and unique sequential `"tiebreaker_order"` (`1..K`).

### 3. Author Questions & Separate Answer Key Metadata
- Keep language clear for Grades 6–8 while maintaining authentic Olympiad analytical rigor.
- Number all questions strictly sequentially (`1..N`) across the entire exam.
- Format rules by `type`:
  - `mcq`: 4 choices (`A`–`D`), balanced correct letters, no "All/None of the above".
  - `true_false`: `correct_answer` must be `"True"` or `"False"`.
  - `matching`: `matching_items.stems` (`a`, `b`, `c`...) and `options` (`A`, `B`, `C`..., optionally 1–2 distractors); put the full mapping in `correct_answer` (e.g., `"a-C, b-A, c-D"`).
  - `fill_blank`: Renders a single inline answer blank; list valid spelling/unit variants in `accepted_answers`.
  - `short_answer` & `data_analysis`: Set `response_lines` (typically 2–4) and provide `accepted_answers` + partial-credit `grading_rubric`.
  - `calculation`: Renders a work box + final answer line; include formula/units breakdown in `grading_rubric`.
- Write a clear, student-friendly `explanation` for every question so students can self-grade and learn.

### 4. Validate, Enforce 100% Coverage & Render Separate PDFs
Write `output/<course>/olympiad_exams/mock_exam_01.json` and run:
```bash
.venv/bin/python tools/render_mock_exam_pdf.py \
  --input output/<course>/olympiad_exams/mock_exam_01.json \
  --chapters-dir output/<course>/chapters/ \
  --strict-coverage
```
This validates the schema, checks sequential numbering and tiebreaker order, enforces 100% chapter/section coverage (exit code 2 if any section is missing), and renders `mock_exam_01.pdf` and `mock_exam_01_answer_key.pdf`. If any section is reported missing, add questions for it and re-run until coverage is 100%.
