---
name: study-pipeline-orchestrator
description: >-
  Orchestrate the end-to-end Middle-School Study Material Pipeline: PDF topic extraction,
  Human Review Gate, parallel per-chapter generation (Markdown, printable MCQ quizzes
  & answer keys, and Kokoro GPU audio) via Swarm workers, and full-length NC Science
  Olympiad Division B mock practice exams with separate answer keys.
---

# Study Pipeline Orchestrator Skill

Use this skill to run the complete end-to-end study pipeline for a course folder under `input/<course>/`.

## End-to-End Flow

### Phase 1 — Topic Extraction & Human Review Gate
1. Follow the **`pdf-topic-extractor`** skill on `input/<course>/` to produce `output/<course>/topics.json` (`"approved": false`).
2. **STOP at the Review Gate** and present the extracted topics and key PDF bullets to the user.
3. Apply any user edits, then set `"approved": true` and verify with:
   ```bash
   .venv/bin/python tools/validate_topics.py \
     --input output/<course>/topics.json \
     --require-approved
   ```

### Phase 2 — Parallel Chapter Generation (Swarm Fan-Out)
Once `topics.json` is approved, every topic writes to its own isolated directory `output/<course>/chapters/<NN>_<slug>/`, so all topics can run **in parallel** with zero file conflicts.

- **Recommended (with `/swarm`):** Spawn one worker per topic (or sharded batches using `tasks`), giving each worker:
  1. Its topic entry from `output/<course>/topics.json` and `output/<course>/extracted_pdfs.json`.
  2. Instructions to execute in order:
     - **`chapter-research-writer`** → `chapter.md`
     - **`mcq-quiz-generator`** → `quizzes/quiz_0N.pdf` + `quizzes/answer_key_0N.pdf`
     - **`narrator-audio-generator`** → `audio/audio_script.txt` + `audio/chapter.mp3`
  - Note: Workers share the local workspace (`workspace: "inherit"`) since each writes only to its own `<NN>_<slug>/` subfolder, and `generate_audio.py` safely serializes local GPU access via a file lock.
- **Alternative (single-agent or small course):** Process topics sequentially or with `invoke_subagent` / `run_workflow`.

### Phase 3 — Mock Olympiad Practice Exams (Course-Wide)
Once all `chapter.md` files are generated, produce full-length **NC Science Olympiad (Division B)** mock practice exams covering every chapter and markdown section:
1. Follow **`nc-olympiad-pattern-researcher`** to research official NCSO Division B event rules, section weightings, and past-year tournament Q&A patterns → `output/<course>/olympiad_exams/exam_blueprint.json`.
2. Follow **`olympiad-mock-exam-generator`** to generate one or more full-length mock exams (`mock_exam_01.pdf`, `mock_exam_02.pdf`, ...) and separate Answer Keys & Scoring Rubrics (`mock_exam_01_answer_key.pdf`, ...), enforcing 100% chapter & markdown section coverage with `--strict-coverage`.

### Phase 4 — Final Summary
Report a clean summary table of all generated chapters, quiz/answer-key PDF counts, audio file durations, and mock Olympiad practice exam + answer key PDFs.
