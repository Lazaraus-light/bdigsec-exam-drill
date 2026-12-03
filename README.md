# BDIGSEC exam drill

Multiple-choice exam practice for the BDIGSEC bachelor at NTNU Trondheim. Students log in with a
name and PIN, pick a subject, and drill past exam questions in practice mode (instant feedback) or
exam mode (graded at the end). Every answer is logged in the browser so the History tab can show
weak topics, and a "Copy summary for Claude" button turns that into a study plan.

**Subjects with questions:** Hendelseshåndtering (153 questions). The other 19 subjects in the
programme are listed as "Coming soon" until a question bank is added.

## Run locally
```bash
python3 -m http.server 8000      # open http://localhost:8000
```
Opening `index.html` straight from disk will not work: the pages load JSON with `fetch()`.

## Deploy
Push to GitHub, then Settings → Pages → Source: **GitHub Actions**. Every push to `main` runs the
validator and publishes `index.html`, `quiz.html`, `assets/` and `data/` (nothing else).

## Add a subject
See `CLAUDE.md` and `.claude/skills/exam-drill-builder/SKILL.md`. With Claude Code, open the repo
and say e.g. *"Add a question bank for Datakommunikasjon og nettverk from ~/Downloads/dcst1006.zip"*.

## About the login
Profiles live in each browser's localStorage. The PIN separates people who share a computer; it is
not access control, and everything on GitHub Pages is public. See `CLAUDE.md` → Login for real
authentication options.
