# BDIGSEC exam drill

[![Validate and deploy](https://github.com/Lazaraus-light/bdigsec-exam-drill/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/Lazaraus-light/bdigsec-exam-drill/actions/workflows/pages.yml)
[![Site](https://img.shields.io/website?url=https%3A%2F%2Flazaraus-light.github.io%2Fbdigsec-exam-drill%2F&label=site&up_message=online&down_message=offline)](https://lazaraus-light.github.io/bdigsec-exam-drill/)
[![Last commit](https://img.shields.io/github/last-commit/Lazaraus-light/bdigsec-exam-drill)](https://github.com/Lazaraus-light/bdigsec-exam-drill/commits/main)
[![Stack](https://img.shields.io/badge/stack-HTML%20%2B%20CSS%20%2B%20vanilla%20JS-0a2540)](CLAUDE.md)
[![Programme](https://img.shields.io/badge/NTNU-BDIGSEC-0a2540)](https://www.ntnu.no/studier/bdigsec)
[![Contributions welcome](https://img.shields.io/badge/contributions-welcome-ff5c8a)](COLLABORATORS.md)

Multiple-choice exam practice for the BDIGSEC bachelor at NTNU Trondheim. Students log in with a
name and PIN, pick a subject, and drill past exam questions in practice mode (instant feedback) or
exam mode (graded at the end). Every answer is logged in the browser. The Progress tab shows accuracy per round, right and wrong
per topic, how many questions you have mastered, and a box of suggestions for what to practise and
read next. **My progress** brings every subject together and lets you download all of it as JSON,
to upload on another device or to hand to an AI assistant for a study plan.

**Subjects with questions:** Hendelseshåndtering (153 questions). The other 19 subjects in the
programme are listed as "Coming soon" until a question bank is added.

## Run locally
```bash
python3 -m http.server 8000      # open http://localhost:8000
```
Opening `index.html` straight from disk will not work: the pages load JSON with `fetch()`.

## Test
```bash
pip install -r tests/requirements.txt && python3 -m playwright install chromium   # once; needs Python 3.10+
python3 tools/validate.py     # schema and integrity of every question bank
python3 -m pytest             # end-to-end tests (login, subject list, every question set, history, phone width)
```

## Deploy
Pages builds from GitHub Actions. `main` is protected, so changes arrive through pull requests
that must pass `validate`, `e2e` and `linked-issue`. Each merge to `main` publishes `index.html`,
`quiz.html`, `assets/` and `data/`, and nothing else.

## Contribute
Start with an issue: **Issues → New issue**, then pick a form. Create a branch from the issue and
open a pull request that closes it. See [COLLABORATORS.md](COLLABORATORS.md).

## Add a subject
See `CLAUDE.md` and `.claude/skills/exam-drill-builder/SKILL.md`. With Claude Code, open the repo
and say e.g. *"Add a question bank for Datakommunikasjon og nettverk from ~/Downloads/dcst1006.zip"*.

## About the login
Profiles live in each browser's localStorage. The PIN separates people who share a computer; it is
not access control, and everything on GitHub Pages is public. See `CLAUDE.md` → Login for real
authentication options.
