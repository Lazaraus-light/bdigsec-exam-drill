#!/usr/bin/env python3
"""Convert an exam-drill-builder questions.json (the single-artifact format) into a
site subject file, using a meta.json for the subject texts and set definitions.

    python3 tools/import_drill_json.py sources/<slug>/meta.json sources/<slug>/questions.legacy.json \
        data/subjects/<slug>.json

Legacy format: {questions, kahoot, older, predicted, retired, topics}, each question with an
`exam` field. Site format: one flat `questions` list where each item has `set` and `group`.
Question IDs are kept unchanged so logged histories keep resolving.
"""
import json
import sys


def main(meta_path, legacy_path, out_path):
    meta = json.load(open(meta_path, encoding="utf-8"))
    legacy = json.load(open(legacy_path, encoding="utf-8"))
    set_kind = {s["key"]: s["kind"] for s in meta["sets"]}

    out_q, retired = [], []
    for legacy_key, set_key in meta["legacyMap"].items():
        for q in legacy.get(legacy_key, []):
            q = dict(q)
            q["set"] = set_key
            q["group"] = q.pop("exam", None)
            if set_kind[set_key] != "predicted":
                q.setdefault("kind", set_kind[set_key])
            if legacy_key == "retired":
                q["retired"] = True
                retired.append(q)
            else:
                q.pop("retired", None)
                out_q.append(q)

    topics = []
    for t in legacy["topics"]:
        t = dict(t)
        t["flag"] = bool(t.pop("l13", False))
        topics.append(t)

    doc = {
        "schema": 1,
        "subject": meta["subject"],
        "sets": meta["sets"],
        "topics": topics,
        "questions": out_q,
        "retired": retired,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"wrote {out_path}: {len(out_q)} questions, {len(retired)} retired, {len(topics)} topics")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
