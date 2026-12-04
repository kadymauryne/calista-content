#!/usr/bin/env python3
"""Lecture seule de la galerie Calista. Les prompts premium ne sont jamais affichés (les journaux GitHub sont publics)."""
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_week as pw

base = (f"https://firestore.googleapis.com/v1/projects/{pw.PROJECT}/databases/(default)/documents/{pw.COLLECTION}")
docs, token = [], None
while True:
    q = {"pageSize": "300", "key": pw.API_KEY}
    if token:
        q["pageToken"] = token
    with urllib.request.urlopen(base + "?" + urllib.parse.urlencode(q), timeout=60) as r:
        data = json.loads(r.read().decode())
    docs += data.get("documents", [])
    token = data.get("nextPageToken")
    if not token:
        break
print(len(docs), "documents")
print("champs du 1er document :", sorted(docs[0].get("fields", {}).keys()))
want = os.environ.get("TITLES", "")
if want.strip() == "*titres*":
    for d in sorted(docs, key=lambda d: ((pw.field(d, "category") or ""), (pw.field(d, "title") or ""))):
        if not bool(pw.field(d, "premium")):
            print("T |", pw.field(d, "category"), "|", pw.clean_title(pw.field(d, "title") or ""))
    sys.exit(0)
want = [w.strip().lower() for w in want.split("|") if w.strip()]
for d in docs:
    f = d.get("fields", {})
    title = pw.field(d, "title") or ""
    premium = bool(pw.field(d, "premium"))
    if premium or not any(w == title.lower() or w in title.lower() for w in want):
        continue
    print("=" * 40)
    print(d["name"].rsplit("/", 1)[-1], "|", title, "|", pw.field(d, "category"))
    for k, v in f.items():
        if k in ("title", "category", "premium", "image"):
            continue
        val = next(iter(v.values())) if isinstance(v, dict) else v
        if isinstance(val, str):
            print(f"[{k}]", val[:2500])
print("=" * 40)
print("gratuits / premium :", sum(not bool(pw.field(d, 'premium')) for d in docs), "/", sum(bool(pw.field(d, 'premium')) for d in docs))
