#!/usr/bin/env python3
"""Build data/subjects/<slug>.json from sources/<slug>/meta.json + sources/<slug>/questions.json.

    python3 tools/build_bank.py <slug>          # one subject
    python3 tools/build_bank.py --all           # every sources/*/ that has questions.json

meta.json
    subject   texts for the page (slug, name, code, intro, examSize, mapTitle, mapNote, kindLabels, ...)
              "{count}" in intro is replaced with the number of live questions.
              years / recentYears are optional: by default they come from the set groups.
    sets      as in the subject schema; each group may carry "year" (int) for the repeat map
    topics    [{key, label, flag?}] - years and tier are computed here
    tierRule  "auto" (default when there are years) or "none"
questions.json
    [{id, set, group, topic, question, options, answer, kind?, why?, source?, num?, twins?, twin?,
      ref?, badge?, retired?}]  - questions with "retired": true go to retired[]

Tiers ("auto"): hot = topic in every recent exam, or in >=5 exams with >=2 recent;
likely = in >=3 exams, or in >=2 recent ones. Topic years come from the groups of its questions.
Run tools/validate.py --write-counts afterwards.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(slug):
    src = os.path.join(ROOT, "sources", slug)
    meta = json.load(open(os.path.join(src, "meta.json"), encoding="utf-8"))
    qs = json.load(open(os.path.join(src, "questions.json"), encoding="utf-8"))
    sub = dict(meta["subject"])
    sets = meta["sets"]

    group_year = {}
    for s in sets:
        for g in s.get("groups", []):
            if g.get("year"):
                group_year[(s["key"], g["key"])] = int(g["year"])
    years = sub.get("years") or sorted(set(group_year.values()))
    recent = sub.get("recentYears") or years[-3:]
    sub["years"], sub["recentYears"] = years, recent

    live = [q for q in qs if not q.get("retired")]
    retired = [q for q in qs if q.get("retired")]
    rule = meta.get("tierRule", "auto" if years else "none")

    topics = []
    for t in meta["topics"]:
        ty = sorted({group_year[(q["set"], q.get("group"))] for q in live
                     if q["topic"] == t["key"] and (q["set"], q.get("group")) in group_year})
        tier = ""
        if rule == "auto" and years:
            nrec = len(set(ty) & set(recent))
            if nrec == len(recent) or (len(ty) >= 5 and nrec >= 2):
                tier = "hot"
            elif len(ty) >= 3 or nrec >= 2:
                tier = "likely"
        topics.append({"key": t["key"], "label": t["label"], "years": ty, "tier": tier,
                       "flag": bool(t.get("flag"))})

    if "{count}" in sub.get("intro", ""):
        sub["intro"] = sub["intro"].replace("{count}", str(len(live)))

    clean_sets = [{k: v for k, v in s.items()} for s in sets]
    doc = {"schema": 1, "subject": sub, "sets": clean_sets, "topics": topics,
           "questions": live, "retired": retired}
    out = os.path.join(ROOT, "data", "subjects", slug + ".json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    hot = sum(t["tier"] == "hot" for t in topics)
    likely = sum(t["tier"] == "likely" for t in topics)
    print(f"{slug}: {len(live)} questions, {len(retired)} retired, {len(topics)} topics "
          f"({hot} very likely, {likely} likely), years {years}")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args == ["--all"]:
        args = sorted(d for d in os.listdir(os.path.join(ROOT, "sources"))
                      if os.path.isfile(os.path.join(ROOT, "sources", d, "questions.json")))
    for slug in args:
        build(slug)


if __name__ == "__main__":
    main()
