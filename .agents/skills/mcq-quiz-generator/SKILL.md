---
name: mcq-quiz-generator
description: >-
  Generate one or more multiple-choice practice quizzes and matching separate answer keys
  as printable PDFs from a chapter.md file, flexibly splitting longer chapters by content breakdown.
---

# Multiple-Choice Practice Quiz Generator Skill

Use this skill to generate printable **Practice Quiz PDF(s)** and separate **Answer Key PDF(s)** from a finished `chapter.md`.

## Inputs
- `output/<course>/chapters/<NN>_<slug>/chapter.md`
- Course name, chapter number, and chapter title from `topics.json`.

## Outputs
Inside `output/<course>/chapters/<NN>_<slug>/quizzes/`:
- `quiz_01.json`, `quiz_01.pdf`, `answer_key_01.pdf`
- If the chapter covers multiple substantial sub-topics or is longer, generate additional sets (`quiz_02.json` + `quiz_02.pdf` + `answer_key_02.pdf`, etc.) flexibly based on the chapter's natural section breakdown.

## Procedure

1. **Read `chapter.md` and decide the quiz breakdown flexibly:**
   - Short / single-concept chapter → **1 quiz** (8–10 multiple-choice questions).
   - Longer / multi-part chapter → **2 or more quizzes** (each 6–10 questions), grouped along the chapter's natural `##` section breakdown (e.g., *Part 1: Core Concepts*, *Part 2: Applications & Examples*).
   - Set `total_quizzes_in_chapter` accurately on every quiz JSON in the chapter.

2. **Author high-quality middle-school MCQs:**
   - Every question has **4 choices (`A`, `B`, `C`, `D`)** with exactly 1 clearly correct answer.
   - Mix recall, conceptual understanding, and real-world analogy/scenario questions.
   - Avoid trick wording, "All of the above", or "None of the above".
   - Balance correct answer letters across `A`, `B`, `C`, `D`.
   - Write a friendly, clear 1–2 sentence `explanation` for the Answer Key explaining *why* the right answer is correct.

3. **Write `quiz_01.json` (and `quiz_02.json`, etc.)** strictly matching `schemas/quiz.schema.json`.

4. **Render printable PDFs** (both student quiz and separate answer key) via the deterministic CLI tool:
   ```bash
   .venv/bin/python tools/render_quiz_pdf.py \
     --input output/<course>/chapters/<NN>_<slug>/quizzes/
   ```
   This validates every JSON file against `schemas/quiz.schema.json` and renders matching `quiz_NN.pdf` and `answer_key_NN.pdf` files.
