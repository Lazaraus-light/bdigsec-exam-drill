---
name: exam-drill-builder
description: Build or extend a subject's multiple-choice question bank for the BDIGSEC exam drill site (data/subjects/<slug>.json) from past exams, lecturer quizzes, slides and course books. Use when asked to "add a subject", "add questions for <subject>", "build a question bank", or to predict an upcoming exam.
---

# Exam drill builder

Turns a course folder (past exams, answer keys, Kahoot/quiz exports, slides, books) into
`data/subjects/<slug>.json` for the generic quiz engine. Read `CLAUDE.md` first: its hard
constraints (no course files in git, no codes in the UI, never reuse IDs, cite sources) apply here.
The IIKG3020 build in `tools/reference/iikg3020/` is the worked example.

Course material for this programme lives **outside** the repo, usually in a course folder laid out
as `<course root>/<n>. semester/<CODE> - <name>/`. Ask the owner where the course root is on their
machine; never write a local path into the repo. Ignore `Bord13`, `Gruppe NN` and other group folders.

## 0. Survey and plan (before writing anything)
1. Find the subject in `data/subjects.json` (slug, name, code, semester). If `nameVerified` is
   false, check `https://www.ntnu.no/studier/emner/<CODE>` first — renaming a slug after launch
   orphans student histories.
2. List the course folder. Classify every candidate source:
   - **official**: past exams *with* an answer key / sensor guide (Inspera "med løsningsforslag").
   - **kahoot**: lecturer quizzes with the lecturer's marked answers.
   - **older**: past exams without a key. Only usable where the answer is *confirmed* (identical
     later official question, the lecturer's quiz, or a slide that states it explicitly).
   - **material**: slides, notes, books, exercises — basis for `practice` / `predicted` questions.

   | Input | Typical location | Used for |
   |---|---|---|
   | Past exams with answer keys (often green ticks) | `Modules/<past exams>/` | Main bank (`official`) |
   | Older exams without keys | same folder | Topic frequency; confirmed subset only (`older`) |
   | Lecture slides | `Modules/<lectures>/` | Answer checks, `source` citations, predicted questions |
   | Wrap-up / exam-info lecture | usually the last lecture | `examSize`, recapped topics (`flag`) |
   | Lecturer quiz (Kahoot etc.) | often linked only in slides | Ask the owner for a PDF export (`kahoot`) |

   Take stock with `pdfinfo` and `pdftotext <f> - | wc -c` per PDF. No extractable text → render
   the pages and read them as images.
3. Check the exam *format*. Multiple-choice, true/false and matching tasks become `choice`
   questions. Ordering (drag-and-drop) tasks become `format: "order"`. Written tasks become
   `format: "written"` with the task text verbatim, any case or code, `points`, and a `guide`
   paraphrasing the sensor guide / solution (CLAUDE.md → Question formats). Don't turn written
   tasks into multiple choice: Claude-written distractors make the correct option the longest one
   (39 of 40 in the first Infrastruktur som kode conversion), so the question tests nothing.
4. Tell the owner what you found and the planned sets before building. Ask for missing exports
   rather than guessing answers.

## 1. Extract → `sources/<slug>/`
Work in a scratch dir or `sources/<slug>/raw/` (git-ignored). Never commit PDFs/slides.
- Text PDFs: `pdftotext -layout`, or `pdftotext -bbox-layout` when you need positions
  (see `reference/iikg3020/parse.py`, which also reads green answer marks from `pdftoppm` PNGs).
- Markdown/plain notes: parse directly.
- Scanned PDFs: OCR, then check every question by eye.
- After extraction, **print every question with its options and answer and read them**. Flag
  questions with 0 or >1 marked answers, merged options, page-break artefacts, hyphenation
  ("need- to-know"), or options that reference images you cannot reproduce (drop those, or keep
  them only if the text stands alone).
- **Keyed exams** (Appendix A): `pdftotext -bbox-layout` plus pages rendered at 72 dpi
  (1 px = 1 pt). A question is a line starting with its number at the left margin; options follow
  the "select one alternative" line. Green-tick clusters on the right map to the nearest option
  line. Check: exactly one tick and 2–6 options per question, no orphan ticks, 2–3 pages eyeballed.
- **Older exams** (Appendix B): plain-text parse. Frequency only until confirmed (§2b).
- **Lecturer quiz**: same tick detection with the Kahoot thresholds in Appendix A. Several correct
  answers are allowed (`answer: [..]`); `seen` = which earlier exams had the question.

Write `sources/<slug>/meta.json` (subject block + sets, same shape as the subject file without
questions — copy `sources/hendelseshandtering/meta.json`) and the extracted question JSON.

## 2. Topics and frequency
- Define 15–40 topic keys (`snake_case`), each a concept the course examines. Assign **every**
  question exactly one topic (`reference/iikg3020/topics.py` asserts this).
- For each topic, list the exam years it appears in (including essay exams / older exams that
  only count towards frequency). `years` must be a subset of `subject.years`.
- Tiers (exactly as CLAUDE.md): `hot` = in all recent exams, or ≥5 exams with ≥2 recent;
  `likely` = ≥3 exams, or 2 of the recent ones; else `""`. Recent = the last 3 exam years.
- Mark near-identical questions across years: `twin` (one-line note for students — say when the
  stem is the same but the answer differs) and `twins` (the other IDs).
- `flag: true` on topics in a specific recent source (e.g. a wrap-up lecture), with
  `flagLabel`/`flagShort` in the subject block. Omit if there is no such source.
- Course signals: wrap-up lecture slide titles → `flag` on the recapped topics; an exam-format
  slide → `examSize`; references dated after last year's exam = new material to weight up.

## 2b. Confirming older answers
An `older` question goes in only if its answer is confirmed:
- the same question is keyed elsewhere (stem similarity ≥ 0.85 **and** that answer is among its
  options), or a slide states the answer explicitly;
- reject matches that ask the opposite ("is" vs "is NOT", first vs last);
- drop exact duplicates of lecturer-quiz questions;
- set `conf` to what confirmed it (`official`, `kahoot`, `slide`).
Unconfirmed questions stay out — they still count towards topic frequency.

## 3. Sets
| set kind | when | question `kind` |
|---|---|---|
| `official` | past exams with key; `filters: true`, `groups` = one chip per exam (`H25`, `V24`…) | `official` |
| `kahoot` | lecturer quizzes | `kahoot` |
| `older` | keyless exams, confirmed answers only | `older` |
| `predicted` | a mock of the next exam; `defaultMode: "exam"`, `highlight: true` | `repeat` (+`ref`), `variant`, `new` |
| `practice` | subject without (MC) exam history; `years: []`, tiers empty | `practice` |

Any set can mix formats; ordering and written tasks from an exam go in the same set and group as
that exam's multiple-choice questions, so year chips and topic drills include them.

A subject without exam history gets one `practice` set with `filters: true` and `groups: []`.
`examSize` ≈ the real exam's question count (default 25, never more than the set size).

## 4. Writing questions (variant / new / practice)
- Every one cites `source`: `"Lecture 7, slide 23"`, `"<Book>, ch. 4.2"`, `"<Report> 2025, p. 12"`.
  Check the answer against that source before saving. No source → don't write the question.
- `why`: 1–3 sentences on why the answer is right **and** why the tempting distractors are wrong.
  Paraphrase; never paste long passages. Mark anything not stated in the source as **[Inference]**.
- 4 options, one unambiguous answer, distractors from the same course (real terms that are wrong
  here), similar length – check that the correct option is not usually the longest – and no
  "all of the above" unless the course does it. Shuffle the answer
  position — check the final distribution is roughly even across A–D.
- Write questions in the language of the real exam (English or Norwegian); keep consistent within a set.
- Predicted set: mirror the latest exam's mix of repeats / new-on-a-known-topic / brand-new, and
  weight by tier (most questions from `hot`, then `likely`). Repeats copy official questions
  verbatim with `ref`. New questions come **only** from slides, slide images or course reports.
  Include material the lecturer emphasised but has not examined yet, and say so in the set's `info`.

## 5. IDs (never reuse)
- Official: `<group>-<num>` (`H25-3`, `V24-12`). Kahoot: `K<yy>-<n>`. Older: `<year>-<n>`.
  Predicted: `P<yy>-<n>`. Practice: `<PREFIX>-<n>` with a short prefix per subject.
- Replacing a question: give the new one a new ID (e.g. suffix `b`) and move the old one to
  `retired[]` with `"retired": true`. Never edit an existing question so it means something else.

## 6. Build, validate, test
```bash
# legacy single-file format (questions/kahoot/older/predicted/retired/topics + `exam` field):
python3 tools/import_drill_json.py sources/<slug>/meta.json sources/<slug>/questions.legacy.json data/subjects/<slug>.json
# or write data/subjects/<slug>.json directly in the site schema (CLAUDE.md → Data schema)
```
1. Set `"file": "data/subjects/<slug>.json"` in `data/subjects.json`.
2. `python3 tools/validate.py --write-counts` then `python3 tools/validate.py` → 0 errors.
   Treat warnings (topic without questions, missing `why`) as to-dos.
3. `python3 tools/test_site.py --shots <scratch>/shots` → prints OK. Open the screenshots at
   desktop and 390 px: intro text, repeat map (if `years`), every set in practice and exam mode.
4. Make sure no course code appears in `name`, `intro`, set labels or `info`.
5. `git status` — only `data/`, `sources/<slug>/*.json` (no `raw/`), and docs should change.
6. Report to the owner: counts per set, topics marked hot/likely, answers you could not confirm
   (left out, not guessed), and which questions you wrote yourself.

## 7. Ship
Follow CLAUDE.md → Workflow: an issue from the "Add or extend a subject" form, then a branch
created from it (`gh issue develop <n> --checkout`, name starts with the issue number). One subject
per branch. Run `python3 -m pytest` as well as the validator. Commit message
`Add <name> question bank (<n> questions)`. Update the README "Subjects with questions" line.
Before publishing, confirm with the owner that the course staff are fine with the questions
being public (CLAUDE.md → Content and copyright). Open a PR with `Closes #<n>`; the owner merges,
which deploys. Never push to `main` or merge yourself.

## Analysing a student's progress
Students paste the Progress tab's "Copy summary for Claude", or upload the JSON from
"Download progress" / the My progress page (`howToUse` explains its fields). Report: accuracy on
first attempts by question type; slow-but-correct (> 8 s vs a typical 2–4 s) = shaky; fast wrong
answers repeated after correction = entrenched misconception; errors that share one `source`;
projected score on the likely mix → NTNU grade (A 89, B 77, C 65, D 53, E 41 %). Then tutor one
gap at a time.

## Pitfalls
- Grouping wrapped option lines by the gap from the *bottom* of the previous line merges options;
  use the gap between line *starts*.
- Course pages and file-name dates can be stale; trust slide content.
- Quiz links often live only in slides. Quiz questions can have several right answers.
- New exam questions often come from the required book, not the slides.

## Appendix A: green-tick detection
```python
LINE_RE = re.compile(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', re.S)
def green_marks(png):                     # page rendered at 72 dpi
    im = Image.open(png).convert('RGB'); px = im.load(); w, h = im.size; rows = []
    for y in range(h):
        if any((lambda c: c[1] > c[0]+50 and c[1] > c[2]+50)(px[x, y]) for x in range(int(w*.6), w)): rows.append(y)
    clusters, cur = [], []
    for y in rows:
        if cur and y - cur[-1] > 3: clusters.append(cur); cur = []
        cur.append(y)
    if cur: clusters.append(cur)
    return [(c[0]+c[-1])/2 for c in clusters if len(c) >= 4]
# options: after the "select one alternative" line; new option if (y0 - last_y0) >= 22 else append
# assign each mark to the option line on the same page whose [y0-4, y1+4] contains it (nearest otherwise, <10pt)
```
Kahoot PDFs: right 20 % of the page, `g > r+40 and g > b+30`, minimum cluster 3, nearest line centre.

## Appendix B: older-exam text parse
```python
t = re.sub(r'\n(?!\s*\d+\)\s|\s*[a-d]\)\s)', ' ', text)   # join wrapped lines
# r'^(\d+)\)\s*(.*)' starts a question, r'^[a-d]\) ' adds an option
```
