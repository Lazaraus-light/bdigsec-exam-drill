#!/usr/bin/env python3
"""Validate data/subjects.json and every subject file it points to.

    python3 tools/validate.py                 # check only (CI runs this)
    python3 tools/validate.py --write-counts  # also refresh "questions" counts in subjects.json

Exit code 1 on any error. Warnings do not fail the build.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SET_KINDS = {"official", "kahoot", "older", "predicted", "practice"}
Q_KINDS = {"official", "kahoot", "older", "practice", "repeat", "variant", "new"}
TIERS = {"hot", "likely", ""}
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
STEP = re.compile(r"(?:^|[\s.?:;])([A-H]) = ")   # "A = ..." steps in an ordering question

FORMATS = {"choice", "order", "written"}

errors, warnings = [], []


def err(where, msg):
    errors.append(f"{where}: {msg}")


def warn(where, msg):
    warnings.append(f"{where}: {msg}")


def check_written(w, q):
    """A written task: free text, no options or answer. Optional points, case text, code files and a grading guide."""
    if "options" in q or "answer" in q:
        err(w, "written questions have no options or answer")
    pts = q.get("points")
    if pts is not None and (isinstance(pts, bool) or not isinstance(pts, (int, float)) or pts <= 0):
        err(w, "points must be a positive number")
    if "context" in q and not (isinstance(q["context"], str) and q["context"].strip()):
        err(w, "context must be non-empty text")
    code = q.get("code", [])
    if not isinstance(code, list) or not all(isinstance(c, dict) and isinstance(c.get("name"), str) and isinstance(c.get("text"), str) and c["text"].strip() for c in code):
        err(w, "code must be a list of {name, text}")
    guide = q.get("guide", [])
    if not isinstance(guide, list) or not all(isinstance(g, str) and g.strip() for g in guide):
        err(w, "guide must be a list of non-empty strings")
    if guide and not q.get("source"):
        err(w, "a grading guide needs a source")
    if not guide:
        warn(w, "written task has no grading guide (feedback prompts will rely on the textbook)")


def load(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return json.load(f)


def check_subject(entry):
    path = entry["file"]
    where = path
    if not os.path.isfile(os.path.join(ROOT, path)):
        err(where, "file does not exist")
        return 0
    try:
        d = load(path)
    except json.JSONDecodeError as e:
        err(where, f"invalid JSON: {e}")
        return 0

    if d.get("schema") != 1:
        err(where, "schema must be 1")
    sub = d.get("subject", {})
    for k in ("slug", "name", "intro"):
        if not sub.get(k):
            err(where, f"subject.{k} is required")
    if sub.get("slug") != entry["slug"]:
        err(where, f"subject.slug {sub.get('slug')!r} does not match registry slug {entry['slug']!r}")
    if sub.get("name") != entry["name"]:
        warn(where, f"subject.name {sub.get('name')!r} differs from registry name {entry['name']!r}")
    years = sub.get("years", [])
    if not set(sub.get("recentYears", [])) <= set(years):
        err(where, "recentYears must be a subset of years")

    sets = d.get("sets", [])
    if not sets:
        err(where, "at least one set is required")
    set_by = {}
    for s in sets:
        w = f"{where} set {s.get('key')!r}"
        if not s.get("key") or not s.get("label"):
            err(w, "key and label are required")
        if s.get("key") in set_by:
            err(w, "duplicate set key")
        if s.get("kind") not in SET_KINDS:
            err(w, f"kind must be one of {sorted(SET_KINDS)}")
        if s.get("defaultMode", "practice") not in ("practice", "exam"):
            err(w, "defaultMode must be practice or exam")
        set_by[s.get("key")] = s

    topics = {}
    for t in d.get("topics", []):
        w = f"{where} topic {t.get('key')!r}"
        if not t.get("key") or not t.get("label"):
            err(w, "key and label are required")
        if t.get("key") in topics:
            err(w, "duplicate topic key")
        if t.get("tier", "") not in TIERS:
            err(w, f"tier must be one of {sorted(TIERS)}")
        if not set(t.get("years", [])) <= set(years):
            err(w, f"years {t.get('years')} not all in subject.years")
        topics[t.get("key")] = t

    qs = d.get("questions", [])
    retired = d.get("retired", [])
    ids = {}
    for q in qs + retired:
        qid = q.get("id")
        if not qid:
            err(where, f"question without id: {str(q)[:80]}")
            continue
        if qid in ids:
            err(where, f"duplicate question id {qid!r} (never reuse IDs, move replaced ones to retired[])")
        ids[qid] = q

    for q in qs + retired:
        w = f"{where} {q.get('id')}"
        s = set_by.get(q.get("set"))
        if not s:
            err(w, f"unknown set {q.get('set')!r}")
            continue
        if s.get("groups") and q.get("group") not in {g["key"] for g in s["groups"]}:
            err(w, f"group {q.get('group')!r} not in set {s['key']!r} groups")
        if q.get("topic") not in topics:
            err(w, f"unknown topic {q.get('topic')!r}")
        if not str(q.get("question", "")).strip():
            err(w, "empty question text")
        fmt = q.get("format", "choice")
        if fmt not in FORMATS:
            err(w, f"format {fmt!r} must be one of {sorted(FORMATS)}")
            continue
        if fmt == "written":
            check_written(w, q)
        else:
            opts = q.get("options")
            most = 12 if fmt == "order" else 6
            if not isinstance(opts, list) or not 2 <= len(opts) <= most or not all(isinstance(o, str) and o.strip() for o in opts):
                err(w, f"options must be 2–{most} non-empty strings")
                continue
            if len({o.strip().lower() for o in opts}) != len(opts):
                err(w, "duplicate options")
            a = q.get("answer")
            idx = lambda i: isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(opts)
            if fmt == "order":
                if not (isinstance(a, list) and len(a) >= 2 and all(idx(i) for i in a) and len(set(a)) == len(a)):
                    err(w, f"answer {a!r} must list at least 2 different step indices, slot by slot")
            elif isinstance(a, bool) or not (idx(a) or (isinstance(a, list) and a and all(idx(i) for i in a) and len(set(a)) == len(a))):
                err(w, f"answer {a!r} must be an option index or a non-empty list of indices")
            elif isinstance(a, int):
                steps = STEP.findall(q["question"])
                if len(steps) >= 3 and steps != sorted(steps) and steps == re.findall(r"\b[A-H]\b", opts[a]):
                    err(w, f"steps are listed in the answer's order ({', '.join(steps)}), which gives the answer away; "
                           "list them A, B, C … one per line")
        kind = q.get("kind") or s["kind"]
        if kind not in Q_KINDS:
            err(w, f"kind {kind!r} must be one of {sorted(Q_KINDS)}")
        if s["kind"] == "predicted" and q.get("kind") not in ("repeat", "variant", "new"):
            err(w, "questions in a predicted set need kind repeat, variant or new")
        if kind in ("variant", "new", "practice") and not q.get("source"):
            err(w, "questions Claude wrote (variant/new/practice) must cite a source")
        if kind in ("variant", "new", "practice") and not q.get("why"):
            warn(w, "self-written question has no 'why' explanation")
        if q.get("ref") and q["ref"] not in ids:
            err(w, f"ref {q['ref']!r} does not exist")
        for tw in q.get("twins", []) or []:
            if tw not in ids:
                err(w, f"twin {tw!r} does not exist")
        if q.get("twins") and not q.get("twin"):
            warn(w, "twins listed without a 'twin' note")

    for k in topics:
        if not any(q.get("topic") == k for q in qs):
            warn(where, f"topic {k!r} has no live questions")
    return len(qs)


def main():
    write = "--write-counts" in sys.argv
    reg = load("data/subjects.json")
    sems = {s["n"] for s in reg.get("semesters", [])}
    seen = set()
    for e in reg.get("subjects", []):
        w = f"subjects.json {e.get('slug')!r}"
        for k in ("slug", "name", "code", "semester"):
            if e.get(k) in (None, ""):
                err(w, f"{k} is required")
        if not SLUG.match(e.get("slug", "")):
            err(w, "slug must be lowercase a-z, 0-9 and single hyphens")
        if e.get("slug") in seen:
            err(w, "duplicate slug")
        seen.add(e.get("slug"))
        if e.get("semester") not in sems:
            err(w, f"semester {e.get('semester')} not in semesters")
        if e.get("file"):
            n = check_subject(e)
            if e.get("questions") != n:
                (warn if write else err)(w, f"questions count is {e.get('questions')}, file has {n} (run with --write-counts)")
                e["questions"] = n
        elif e.get("questions"):
            err(w, "questions > 0 but no file")

    if write and not errors:
        with open(os.path.join(ROOT, "data/subjects.json"), "w", encoding="utf-8") as f:
            json.dump(reg, f, ensure_ascii=False, indent=2)
            f.write("\n")

    for m in warnings:
        print("warning:", m)
    for m in errors:
        print("ERROR:", m)
    ready = sum(1 for e in reg["subjects"] if e.get("file"))
    print(f"{len(reg['subjects'])} subjects, {ready} with questions, {len(errors)} errors, {len(warnings)} warnings")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
