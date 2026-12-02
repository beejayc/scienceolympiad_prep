# NC Science Olympiad Prep Pipeline (Division B)

An automated, skill-driven study and exam preparation toolkit built for **North Carolina Science Olympiad (NCSO) Division B (Middle School, Grades 6–8)** competitors, coaches, and parents.

Turn raw event rules manuals, coaches' packets, and reference PDFs into an end-to-end tournament prep kit:
- **Middle-School Study Guides (`chapter.md`):** Clear, grades 6–8 explanations enriched with real-world analogies and key vocabulary.
- **Chapter Practice Quizzes & Separate Answer Keys (`quiz_NN.pdf`, `answer_key_NN.pdf`):** Printable multiple-choice drills split along each chapter's natural sections.
- **Narrated Audio Study Chapters (`chapter.mp3`):** Natural US English audio narration synthesized locally with Kokoro TTS (`af_bella`) for listening on the go.
- **Full-Length NC Science Olympiad Mock Practice Exams (`mock_exam_NN.pdf`, `mock_exam_NN_answer_key.pdf`):** Tournament-style 50-minute practice exams modeled on real NCSO Division B section weightings and past-year Q&A patterns—featuring MCQs, True/False, Matching, Fill-in-the-Blank, Short Answer, Field Data Analysis tables, Calculations, and Tiebreakers—with **100% programmatic coverage** of every chapter and markdown section plus a separate Answer Key & Scoring Rubric.

---

## How the Agent Workflow Works

```mermaid
flowchart TD
    PDF["Event Rules & Study PDFs (input/event-slug/)"] --> P1["pdf-topic-extractor"]
    P1 --> TJSON["topics.json"]
    TJSON --> GATE{"Human Review Gate: Approve topics?"}
    GATE -- "Edit / Refine" --> P1
    GATE -- "Approved" --> ORCH["study-pipeline-orchestrator (Parallel /swarm Fan-Out)"]

    subgraph CH ["Phase 2: Per-Chapter Study Kit"]
        direction TB
        W["chapter-research-writer"] --> MD["chapter.md"]
        MD --> Q["mcq-quiz-generator"]
        MD --> A["narrator-audio-generator"]
        Q --> QPDF["quiz_NN.pdf + answer_key_NN.pdf"]
        A --> MP3["audio_script.txt + chapter.mp3"]
    end

    ORCH --> W

    subgraph EX ["Phase 3: NC Science Olympiad Mock Exams"]
        direction TB
        RES["nc-olympiad-pattern-researcher"] --> BP["exam_blueprint.json + chapter_inventory.json"]
        BP --> GEN["olympiad-mock-exam-generator"]
        GEN --> PDFS["mock_exam_NN.pdf + mock_exam_NN_answer_key.pdf"]
    end

    MD --> RES
    MD --> GEN
```

---

## Quick Start

### 1. Setup Environment
Requires Python 3.12 (and optionally a CUDA GPU for fast Kokoro audio synthesis):
```bash
python3.12 -m venv .venv
.venv/bin/pip install -e .
```

### 2. Add Your Event Study PDFs
Drop your NC Science Olympiad event rules, study guides, or training handouts into `input/<event_slug>/` (source PDFs and generated `output/` files are git-ignored by default).

### 3. Run the Prep Pipeline in Antigravity
1. Open this repository as your active workspace.
2. Run **`study-pipeline-orchestrator`** on `input/<event_slug>/`.
3. **Review Gate:** Approve or adjust the extracted chapter outline in `output/<event_slug>/topics.json`.
4. Generate all chapters, chapter quizzes, and audio files (use `/swarm` to fan out across chapters in parallel).
5. Run **`nc-olympiad-pattern-researcher`** + **`olympiad-mock-exam-generator`** to produce printable Regional- and State-level mock practice exams with separate answer keys covering every section of your study guide.

---

## Reusable Skills (`.agents/skills/`)

| Skill | Purpose |
| :--- | :--- |
| `study-pipeline-orchestrator` | Runs the complete end-to-end prep pipeline from PDFs to mock exams. |
| `pdf-topic-extractor` | Extracts structured chapter topics & PDF key bullets into `topics.json` with a Human Review Gate. |
| `chapter-research-writer` | Writes middle-school `chapter.md` guides with real-world analogies and vocabulary. |
| `mcq-quiz-generator` | Generates per-chapter printable MCQ practice quizzes and separate answer keys. |
| `narrator-audio-generator` | Converts `chapter.md` into a clean narrator script and local `chapter.mp3` via Kokoro TTS. |
| `nc-olympiad-pattern-researcher` | Researches NCSO Division B rules, section weightings, and past tournament Q&A patterns into `exam_blueprint.json`. |
| `olympiad-mock-exam-generator` | Authors full-length multi-format mock Olympiad exams and separate Answer Keys & Scoring Rubrics with 100% section coverage. |

---

## Deterministic CLI Tools (`tools/`)

All schemas (`schemas/`), print templates (`templates/`), and CLI validators/renderers are decoupled and runnable directly:

```bash
# Extract raw text & TOC from source PDFs
.venv/bin/python tools/extract_pdf.py --input input/<event>/ --output output/<event>/extracted_pdfs.json

# Validate topics.json (and enforce Human Review Gate approval)
.venv/bin/python tools/validate_topics.py --input output/<event>/topics.json --require-approved

# Render per-chapter MCQ Quiz + Answer Key PDFs
.venv/bin/python tools/render_quiz_pdf.py --input output/<event>/chapters/<NN>_<slug>/quizzes/

# Synthesize local narrated audio (Kokoro TTS, voice: af_bella)
.venv/bin/python tools/generate_audio.py --input .../audio_script.txt --output .../chapter.mp3

# Inventory all chapters & markdown ## sections for Olympiad coverage
.venv/bin/python tools/inventory_chapters.py --chapters-dir output/<event>/chapters/

# Validate NC Science Olympiad exam blueprint
.venv/bin/python tools/validate_blueprint.py --input output/<event>/olympiad_exams/exam_blueprint.json

# Render Mock Olympiad Practice Exam + Separate Answer Key PDFs (enforcing 100% section coverage)
.venv/bin/python tools/render_mock_exam_pdf.py \
  --input output/<event>/olympiad_exams/mock_exam_01.json \
  --chapters-dir output/<event>/chapters/ \
  --strict-coverage
```

---

## Running Tests

```bash
.venv/bin/python tests/test_mock_exam.py
.venv/bin/python tests/smoke_test.py
```
