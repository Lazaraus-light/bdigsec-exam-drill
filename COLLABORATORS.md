# Collaborators

BDIGSEC exam drill is a student project for the BDIGSEC bachelor at NTNU Trondheim. It is not
run by NTNU or by the course staff.

## People

| GitHub | Role | Areas |
|---|---|---|
| [@Lazaraus-light](https://github.com/Lazaraus-light) | Owner, maintainer | Everything; reviews and merges all pull requests |

The table lists people with a role. Everyone who has had a pull request merged shows up on
GitHub's [contributors page](https://github.com/Lazaraus-light/bdigsec-exam-drill/graphs/contributors),
which updates itself, so there is no list to maintain here.

## Roles
- **Owner:** decides what gets published, merges to `main` (which deploys the site), and talks to
  course staff about whether their questions may be public.
- **Subject maintainer:** looks after one subject's question bank. That means fixing reported
  errors, adding new exam years, and keeping `sources/<slug>/` up to date. Ask the owner if you
  want to look after a subject.
- **Contributor:** anyone who opens an issue or a pull request.

## Workflow
Every change starts as an issue. Nobody, the owner included, can push straight to `main`.

1. **Open an issue:** go to **Issues → New issue** and pick the form that fits. The form adds a
   `type:` label and a `triage` label.

   | Form | Label | Use it for |
   |---|---|---|
   | Wrong answer or typo in a question | `type: content` | A question has the wrong answer, a typo, or a bad source or explanation |
   | Add or extend a subject | `type: subject` | A new question bank, or a new exam year for an existing one |
   | Site bug | `type: bug` | Something on the site is broken |
   | Feature request | `type: feature` | An idea for the site or the quiz engine |
   | Docs, CI or tooling | `type: chore` | Documentation, workflows, tests, the validator |

2. **Wait for triage:** the owner removes `triage` and assigns the issue. Check the issue is
   assigned to you before you start, so two people don't do the same work.
3. **Create a branch from the issue:** in the issue's sidebar, go to **Development → Create a
   branch** and choose *Checkout locally*. You can also run `gh issue develop <number> --checkout`.
   The branch name starts with the issue number, for example `12-add-databaser`.
4. **Make the change:** keep it to one subject or one fix per branch. Run the checks below.
5. **Open a pull request:** the template starts with `Closes #<number>`, so fill in the number.
   These checks must pass before you can merge:
   - `validate`: the question banks pass the validator, and no course files are committed.
   - `e2e`: the end-to-end tests pass in Chromium.
   - `linked-issue`: the pull request closes an issue.

   The branch must also be up to date with `main`. Use **Update branch** if GitHub asks.
6. **Merge:** the owner squash-merges. The branch is deleted, the issue closes, and the site
   redeploys.

**Dependency updates** are the one exception: Dependabot opens a grouped pull request each Monday
for the test tooling (`tests/requirements.txt`) and the GitHub Actions. It needs no issue, but
`validate` and `e2e` must still pass before the owner merges it.

Before you open a pull request:
```bash
pip install -r tests/requirements.txt && python3 -m playwright install chromium   # once
python3 tools/validate.py                         # must print 0 errors
python3 -m pytest                                 # end-to-end tests, must pass
python3 tools/test_site.py --shots /tmp/shots     # look at the screenshots, desktop and phone
```

## What to contribute
- **Report a wrong answer or a typo:** use the content form. Include the question ID (shown in
  the Progress tab's summary) and your source (slide, book page or answer key).
- **Add or extend a subject:** read [CLAUDE.md](CLAUDE.md) and the exam-drill-builder skill
  (`.claude/skills/exam-drill-builder/SKILL.md`). One subject per pull request. The end-to-end
  tests pick up a new subject automatically.
- **Fix the site:** the site is plain HTML, CSS and JS, with no build step. Use the existing
  colours and CSS variables in `assets/css/theme.css`. If you change the quiz engine or the
  pages, add tests in `tests/e2e/`.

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
