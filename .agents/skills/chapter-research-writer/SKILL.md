---
name: chapter-research-writer
description: >-
  Research, distill, and format a single approved topic into a middle-school friendly
  Markdown chapter (chapter.md) using PDF key bullet points, web search, and real-world analogies.
---

# Chapter Research & Writer Skill

Use this skill to produce a polished, engaging `chapter.md` for a **single topic** from an approved `topics.json`.

## Inputs
- One topic object from `output/<course>/topics.json` (must have `"approved": true`).
- Relevant excerpts from `output/<course>/extracted_pdfs.json` for that topic's `source_references`.

## Output
- `output/<course>/chapters/<NN>_<slug>/chapter.md` (where `<NN>` is zero-padded `index`, e.g. `01_photosynthesis-basics`).

## Internal 3-Stage Process

### Stage 1 — Web Search & Flexible Grounding
- Review the topic's `key_bullets` and matching PDF excerpts.
- Treat the PDF bullets as the **required checklist** to cover.
- Use `search_web` flexibly based on the chapter's needs:
  - Fill in any gaps where the PDF is terse or overly technical.
  - Find vivid **real-world analogies** and relatable everyday examples for 6th–8th graders.
  - Verify factual accuracy.

### Stage 2 — Distill for Middle School (Grades 6–8)
- Tone: **friendly, curious, encouraging, and crystal clear** — never condescending, never dry textbook jargon.
- Reading level: grades 6–8 (short-to-medium paragraphs, active voice, concrete language).
- **Real-world analogies:** Introduce every major abstract concept with a relatable analogy (sports, video games, cooking, school hallways, smartphones, nature, etc.).
- Define new vocabulary words immediately in plain English when first introduced.
- Make sure **every single bullet** in `key_bullets` is clearly explained.

### Stage 3 — Format Clean `chapter.md`
Structure `chapter.md` cleanly so both students and downstream skills (Quiz & Audio) can consume it easily:

```markdown
# Chapter <N>: <Title>

> **Big Idea:** A 1–2 sentence hook explaining why this topic matters in everyday life.

## What You'll Learn
- Bullet list of 3–5 clear takeaways (mapped to the PDF key bullets)

## <Section 1 Title>
Clear explanation + real-world analogy...

> **Real-World Analogy:** ...

## <Section 2 Title>
...

## Key Vocabulary
- **Term:** Plain-English definition

## Chapter Recap
- 3–5 memorable bullet points summarizing the chapter
```

## Quality Checklist
- [ ] Every `key_bullets` item from `topics.json` is covered accurately.
- [ ] At least 2–3 strong real-world analogies are woven naturally into the chapter.
- [ ] Sections are clearly separated with `##` headings (helps `mcq-quiz-generator` split quizzes naturally if the chapter is long).
- [ ] Written to `output/<course>/chapters/<NN>_<slug>/chapter.md`.
