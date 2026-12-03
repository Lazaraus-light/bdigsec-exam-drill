# Collaborators

BDIGSEC exam drill is a student project for the BDIGSEC bachelor at NTNU Trondheim. It is not
run by NTNU or by the course staff.

## People

| GitHub | Role | Areas |
|---|---|---|
| [@Lazaraus-light](https://github.com/Lazaraus-light) | Owner, maintainer | Everything; reviews and merges all pull requests |

Contributors who have had a pull request merged are added below.

### Contributors
- *None yet. Yours could be the first.*

## Roles
- **Owner:** decides what gets published, merges to `main` (which deploys the site), and talks to
  course staff about whether their questions may be public.
- **Subject maintainer:** looks after one subject's question bank. That means fixing reported
  errors, adding new exam years, and keeping `sources/<slug>/` up to date. Ask the owner if you
  want to look after a subject.
- **Contributor:** anyone who opens an issue or a pull request.

## How to contribute
1. **Report a wrong answer or a typo:** open an issue with the subject, the question text (or
   its ID, shown in the History tab), what's wrong and your source (slide, book page or answer key).
2. **Add or extend a subject:** read [CLAUDE.md](CLAUDE.md) and the exam-drill-builder skill
   (`.claude/skills/exam-drill-builder/SKILL.md`). Work on a branch named `add-<slug>`, one
   subject per pull request.
3. **Fix the site:** the site is plain HTML, CSS and JS, with no build step. Use the existing
   colours and CSS variables in `assets/css/theme.css`.

Before you open a pull request:
```bash
python3 tools/validate.py          # must print 0 errors
python3 tools/test_site.py --shots /tmp/shots   # must print OK; look at the screenshots
```
CI runs the validator on every pull request. Only the owner merges.

## Rules every collaborator follows
- **Never commit course files** (PDFs, slides, Canvas exports, zip files). Only commit JSON
  extracted into `sources/<slug>/`. `.gitignore` and CI block the usual file types.
- **Every question you write cites a source** (lecture and slide, book chapter or report) and
  explains the answer in `why`. Mark anything you inferred as **[Inference]**.
- **Never reuse a question ID.** If you replace a question, give the new one a new ID and move
  the old one to `retired[]`.
- **Show subject names, not course codes, in the UI.**
- **No group or team material.** Group assignments and folders like `Bord13` are not sources.
- **Past exams and lecturer quizzes belong to the course staff.** Don't add a new subject's past
  exams until the owner has confirmed the course staff are fine with them being public. Paraphrase
  slides and books; don't paste long passages.
- **Don't collect personal data.** Never ask students for their NTNU password. Profiles stay in
  each student's browser.

## Getting write access
Open an issue saying which subject or part of the site you'd like to work on. The owner can add
you as a collaborator. Until then, fork the repo and open pull requests from your fork.
