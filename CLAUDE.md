# BDIGSEC exam drill — instructions for Claude Code

A static GitHub Pages site where BDIGSEC students (NTNU) log in, pick a subject and drill
multiple-choice exam questions. The look and the quiz behaviour come from the IIKG3020 exam drill
(see `tools/reference/iikg3020/`), generalised so one engine serves every subject.

## Hard constraints
- **Static only.** Plain HTML + CSS + vanilla JS, no framework, no bundler, no npm runtime deps.
  GitHub Pages serves the repo root as-is. Python is only used for tooling (`tools/`).
- **Show subject names, never course codes, in the UI.** Codes live in `data/subjects.json` for
  search and tooling only. `tools/test_site.py` fails if a code appears on the front page.
- **Ignore group/team references.** Folders like `Bord13` and group-assignment material are not
  subjects and not question sources. Do not build group or team features.
- **Never reuse a question ID.** Histories reference IDs. A replaced question gets a new ID and the
  old one moves to `retired[]`.
- **Every question Claude writes cites its source** (`source`: lecture + slide, book chapter or
  report) and explains the answer (`why`). The validator enforces `source` for kinds
  `variant`, `new`, `practice`. Mark anything inferred as **[Inference]** in `why`.
- **Do not commit course files.** No PDFs, slides or Canvas exports — only extracted JSON in
  `sources/<slug>/`. `.gitignore` blocks `*.pdf`, `*.pptx`, `*.zip` and `sources/*/raw/`.
- **Keep the design tokens.** Colours, type and components are in `assets/css/theme.css`
  (deep sea `#0a2540`, sky `#8fd3ff` = likely, pink `#ff5c8a` = very likely, Hanken Grotesk).
  Extend with the existing CSS variables; do not add new colours.

## Repo map
```
index.html                 login card + subject selector (grouped by semester)
quiz.html                  quiz shell; loads ?s=<slug>
progress.html              My progress: every subject's progress, suggestions, JSON download/upload
assets/css/theme.css       shared theme
assets/fonts/              self-hosted Hanken Grotesk (woff2 + OFL); the site calls no outside services
assets/js/auth.js          window.Auth — login adapter (local profiles)
assets/js/common.js        window.Common — esc, per-user storage, fetch, shuffle, top bar
assets/js/quiz.js          generic quiz engine (Quiz / Repeat map / Progress tabs; tab id stays #history)
assets/js/analytics.js     window.Analytics — progress report, suggestions, chart, JSON export/import
assets/js/progress.js      progress.html page logic
data/subjects.json         registry: every subject, its semester, its data file (or null)
data/subjects/<slug>.json  one question bank per subject
sources/<slug>/            meta.json + extracted source JSON used to build the bank
tools/validate.py          schema + integrity checks (CI runs it)
tools/test_site.py         Playwright smoke run that saves screenshots (visual check)
tools/import_drill_json.py converts exam-drill-builder output into a subject file
tools/reference/iikg3020/  original IIKG3020 build scripts and page (reference only)
tests/e2e/                 pytest + Playwright end-to-end suite (required in CI)
.claude/skills/exam-drill-builder/  how to build a new subject's question bank
.github/workflows/pages.yml  validate + e2e on every PR; deploy to Pages after merge to main
.github/workflows/pr-rules.yml  linked-issue: every PR must close an issue (Dependabot exempt)
.github/dependabot.yml     weekly grouped updates for tests/requirements.txt and the Actions
.github/ISSUE_TEMPLATE/    issue forms (content, subject, bug, feature, chore)
```

## Commands
```bash
python3 -m http.server 8000            # then open http://localhost:8000 (fetch() needs a server)
python3 tools/validate.py              # must pass before every commit
python3 tools/validate.py --write-counts   # after adding/removing questions
pip install -r tests/requirements.txt && python3 -m playwright install chromium   # once; Python ≥3.10
python3 -m pytest                      # e2e suite; -m "not slow" skips the full-set rounds
python3 tools/test_site.py --shots /tmp/shots   # screenshots for the visual check
```
Definition of done for any change: validator passes, `pytest` passes, and you have looked at the
`test_site.py` screenshots at desktop and 390 px width. A new subject is covered by the e2e suite
automatically (it reads `data/subjects.json`); add tests when you change the engine or pages.

## Workflow (enforced on GitHub)
`main` is protected by a ruleset: no direct pushes, no force pushes, no deletion. Every change goes
issue → branch → pull request → squash merge:
1. **Issue:** Issues → New issue → pick a form (content, subject, bug, feature, chore). The form
   sets the `type: …` label (personal repos have no GitHub issue types, so labels stand in).
2. **Branch from the issue:** issue sidebar → Development → *Create a branch*, or
   `gh issue develop <n> --checkout`. Branch names start with the issue number (`12-add-databaser`).
3. **Pull request:** the template starts with `Closes #<n>`. Required checks: `validate`, `e2e`,
   `linked-issue`; the branch must be up to date with `main`.
4. **Merge:** squash merge only; the branch is deleted and the issue closes. The merge deploys.
Exception: Dependabot's grouped dependency PRs need no issue (`linked-issue` passes them), but
`validate` and `e2e` still apply. Keep versions pinned exactly in `tests/requirements.txt`.
Claude: never push to `main`, never merge a pull request, and never bypass or edit the ruleset
unless the owner asks in this session.

## Data schema
### `data/subjects.json`
```jsonc
{ "schema": 1, "programme": "...",
  "semesters": [{ "n": 1, "label": "1. semester" }, ...],
  "subjects": [{
    "slug": "hendelseshandtering",      // URL id, lowercase a-z0-9 and hyphens, derived from the name
    "name": "Hendelseshåndtering",      // what students see
    "code": "IIKG3020",                 // hidden; used for search and tooling
    "semester": 5,
    "file": "data/subjects/hendelseshandtering.json",   // null = "Coming soon" card
    "questions": 153,                   // maintained by validate.py --write-counts
    "nameVerified": false               // true once checked against ntnu.no/studier/emner/<CODE>
  }]}
```
### `data/subjects/<slug>.json`
```jsonc
{ "schema": 1,
  "subject": { "slug", "name", "code", "intro",
    "examSize": 25,                     // questions per exam-mode round
    "years": [2018, ...], "recentYears": [2023, 2024, 2025],   // repeat map columns; [] hides the tab
    "flagLabel": "In 2026 wrap-up lecture", "flagShort": "2026 L13",  // optional per-topic flag
    "mapTitle", "mapNote", "kindLabels": { "official": "Past exam 2023–25", ... }, "updated" },
  "sets": [{ "key": "official", "label": "Past exams 2023–25", "kind": "official",
    "answerLabel": "The official answer", "defaultMode": "practice",
    "filters": true,                    // the main bank: year chips, focus filters, topic drills, repeat map
    "groups": [{ "key": "H25", "label": "2025" }],   // year chips; question.group must match
    "short": "Kahoot", "info": "shown above the quiz", "highlight": true }],
    // set kinds: official | kahoot | older | predicted | practice
  "topics": [{ "key", "label", "years": [..], "tier": "hot" | "likely" | "", "flag": bool }],
  "questions": [{ "id": "H25-1", "set": "official", "group": "H25", "num": 1, "topic": "lifecycle",
    "question": "...", "options": ["..", "..", "..", ".."],      // 2–6 options
    "answer": 1,                        // or [0, 2] for several correct options
    "kind": "official",                 // official|kahoot|older|practice|repeat|variant|new
    "why"?, "source"?, "twin"?: "note", "twins"?: ["H24-1"], "ref"?: "id it repeats",
    "seen"?, "conf"?: "kahoot"|"official"|"slide", "year"?, "badge"?,
    "format"?: "choice" | "order" | "written" }],                // default "choice"
  "retired": [ ...replaced questions, same shape, "retired": true ] }
```
Question formats (the Quiz tab shows a "Question type" chip per format the subject has):
- `choice` (default): `options` + `answer` as above.
- `order`: drag-and-drop ordering like Inspera. `options` are the steps (2–12, shown shuffled);
  `answer` lists step indices slot by slot, so its length is the number of slots. Steps not in
  `answer` are distractors. Scored as correct only when every slot is right; feedback shows the
  number of steps in place and the correct step for each wrong slot.
- `written`: free text, **not scored and never logged**. No `options`/`answer`. Optional `points`,
  `context` (case text; blank lines split paragraphs), `code: [{name, text}]`, and `guide`: a
  paraphrased list of what the official grading guide looks for (needs `source`). The student's
  draft is kept per question in localStorage; "Copy for AI feedback" copies the task, case, code,
  guide and their answer as one prompt. Written tasks don't count towards mastery.

Tiers: `hot` (very likely) = topic in all recent exams, or in ≥5 exams with ≥2 recent.
`likely` = in ≥3 exams, or in 2 of the recent ones. A subject with no exam history can use one
`practice` set, `years: []` and empty tiers — the engine hides what it has no data for.

## Progress analytics and export
`Analytics.report(bank, rounds)` is the single source for everything shown about a student's
progress: totals, per-topic right/wrong and mastery (a question is *mastered* when its latest answer
was right; predicted `repeat` questions count as the question they `ref`), accuracy per round, the
questions missed, and up to 6 **suggestions**. Suggestion rules, highest priority first, with a cap
per type: questions missed ≥2× and still wrong → weak topics (≥3 answers, <70%, weighted by tier) →
slipping topics (last 5 answers ≥25 points below the topic average) → hot/likely topics not
practised yet → low coverage (<50% seen) → exam mode. "Read" lists the `source` fields of that
topic's questions (missed ones first), so better `source` fields give better reading advice.

The JSON export (`format: "bdigsec-exam-drill/analytics"`, `version: 2`; version 1 files still import) is for re-upload *and*
for an AI assistant: `howToUse` explains the fields; each subject has `summary`, `topics`,
`suggestions`, `wrongAnswers` (question, options, picked, correct, source, why; for an ordering
question picked and correct are step sequences joined with →), `recentRounds`
and the raw `rounds` used for import. In round v2 an event's `c` is the chosen option index, or for
an ordering question the list of step indices per slot (`null` = empty slot). It never contains the PIN hash or salt. Upload merges rounds
by id into the logged-in profile (newer `updatedAt` wins, 300 rounds per subject at most) and
sanitises every field. If you change the round or export shape, bump `version`, keep importing
older versions, and update `tests/e2e/test_progress.py`.

## Adding a subject
Use the project skill: `.claude/skills/exam-drill-builder/SKILL.md`. Short version:
1. Put the course export somewhere **outside** the repo (or in `sources/<slug>/raw/`, git-ignored).
2. Extract questions → `sources/<slug>/` JSON, write `sources/<slug>/meta.json`.
3. Build `data/subjects/<slug>.json` (directly, or with `tools/import_drill_json.py`).
4. Set `file` in `data/subjects.json`, run `validate.py --write-counts`, run the test, commit.
One subject per branch/PR. Commit message: `Add <name> question bank (<n> questions)`.

## Login
`assets/js/auth.js` is a **per-browser profile system** (name + 4–8 digit PIN, SHA-256 with a salt,
stored in localStorage). It separates histories on shared machines. It is **not** access control:
GitHub Pages is public and `data/subjects/*.json` can be fetched by anyone. Say so if asked to
"secure" the site. Pages and the engine only use `Auth.current / login / logout / require /
profiles`, so a real backend is a drop-in adapter. Options, if the owner asks:
- Supabase or Firebase auth (email magic link, restrict to `@stud.ntnu.no`) + store rounds server-side.
- Cloudflare Pages + Cloudflare Access in front (real gate on the data files too).
- Feide (NTNU login) requires an approved service registration — not a quick task.
Never ask students for their NTNU password.

## Backlog (in order)
1. Verify every subject with `"nameVerified": false` against `https://www.ntnu.no/studier/emner/<CODE>`
   and fix the name/slug (changing a slug orphans local histories — only do it before launch).
2. Enable Pages: repo Settings → Pages → Source: GitHub Actions. Push to `main` deploys.
3. Add question banks, one subject at a time (skill above). Ask the owner for course exports.
4. ~~History export/import as JSON~~ — done: My progress page (`progress.html`).
5. Optional: Norwegian UI strings (`lang` toggle; keep question text as written).
6. Optional: real auth adapter (see Login).

## Content and copyright
Past exam questions and lecturer quizzes belong to the course staff. Before publishing a bank,
check that the owner is fine with it being public (or keep the repo private and deploy elsewhere).
Do not paste long passages from slides or books into `why`/`source`; paraphrase and cite.
