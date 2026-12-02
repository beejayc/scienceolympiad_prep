---
name: pdf-topic-extractor
description: >-
  Extract structured topics and key PDF bullet points from source PDF materials into
  output/<course>/topics.json, then pause at the Human Review Gate for user approval.
---

# PDF Topic Extractor Skill

Use this skill to turn raw source PDFs in `input/<course>/` into a clean, structured `topics.json` blueprint ready for user review.

## Inputs
- `input/<course>/` containing one or more `.pdf` files.

## Outputs
- `output/<course>/extracted_pdfs.json` (intermediate raw page text + TOC)
- `output/<course>/topics.json` (validated against `schemas/topics.schema.json`, initially with `"approved": false`)

## Procedure

1. **Extract raw PDF text** using the deterministic CLI tool:
   ```bash
   .venv/bin/python tools/extract_pdf.py \
     --input input/<course>/ \
     --output output/<course>/extracted_pdfs.json
   ```
2. **Analyze the extracted PDFs** and group the material into logical, ordered **middle-school chapters (topics)**:
   - Treat the PDF content as **key bullet points / learning objectives** to cover.
   - For each topic, populate:
     - `index` (1, 2, 3...)
     - `slug` (lowercase kebab-case, e.g. `photosynthesis-basics`)
     - `title` (clear, student-friendly chapter title)
     - `summary` (1–2 sentence overview)
     - `key_bullets` (concrete bullet points from the PDF that MUST be covered in this chapter)
     - `source_references` (e.g., `["unit1.pdf:p1-4"]`)
     - `suggested_web_queries` (2–3 helpful queries for middle-school analogies and real-world examples)
   - Set `"approved": false`.
3. **Write `output/<course>/topics.json`** and validate it:
   ```bash
   .venv/bin/python tools/validate_topics.py --input output/<course>/topics.json
   ```
4. **Human Review Gate (STOP HERE):**
   - Present a concise numbered table of the extracted topics and their key bullets to the user.
   - Ask the user to approve, edit, reorder, split, or remove topics.
   - Do **NOT** set `"approved": true` or generate chapters until the user explicitly approves.
   - Once approved, update `"approved": true` in `output/<course>/topics.json` and re-run `validate_topics.py --require-approved`.
