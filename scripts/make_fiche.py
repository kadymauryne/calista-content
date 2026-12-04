#!/usr/bin/env python3
"""Génère une fiche de prompt (page web) dans docs/fiches/ à partir de la galerie Calista.

Variables : KEYWORD (ex. PORTRAIT), HEADING (titre), TITLES (titres des prompts gratuits, séparés par |),
CATEGORY (catégorie des aperçus premium), TEASERS (nombre d'aperçus premium, défaut 2).
Les prompts premium ne sont JAMAIS écrits dans la page : seulement leur image et un lien vers Calista.
"""
import html
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_week as pw

SITE = "https://calista-app.netlify.app/"
ROOT = pw.ROOT


def fetch_docs():
    base = f"https://firestore.googleapis.com/v1/projects/{pw.PROJECT}/databases/(default)/documents/{pw.COLLECTION}"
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
            return docs


def slug(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def main():
    kw = os.environ["KEYWORD"].strip()
    heading = os.environ.get("HEADING") or f"Prompts {kw.title()}"
    titles = [t.strip().lower() for t in os.environ.get("TITLES", "").split("|") if t.strip()]
    category = os.environ.get("CATEGORY", "portraits")
    teasers = int(os.environ.get("TEASERS") or 2)
    docs = fetch_docs()
    free, prem = [], []
    for d in docs:
        item = {"title": pw.field(d, "title") or "", "image": pw.field(d, "image") or "",
                "premium": bool(pw.field(d, "premium")), "category": pw.field(d, "category") or "",
                "prompt": pw.field(d, "prompt") or "", "created": pw.field(d, "createdAt") or ""}
        if item["premium"]:
            if item["image"].startswith("http"):
                prem.append(item)
        elif pw.clean_title(item["title"]).lower() in titles and item["prompt"].strip():
            free.append(item)
    free.sort(key=lambda i: titles.index(pw.clean_title(i["title"]).lower()))
    if not free:
        sys.exit("Aucun prompt gratuit trouvé pour ces titres.")
    # aperçus premium : d'abord la catégorie demandée, puis les plus récents
    prem.sort(key=lambda i: (i["category"] != category, ""), reverse=False)
    prem.sort(key=lambda i: i["created"], reverse=True)
    prem.sort(key=lambda i: i["category"] != category)
    prem = prem[:teasers]

    cards = []
    for i, p in enumerate(free, 1):
        cards.append(f'''<section class="card">
  <img src="{html.escape(p['image'])}" alt="{html.escape(p['title'])}" loading="lazy">
  <h2>{html.escape(pw.clean_title(p['title']))} <span>· prompt gratuit</span></h2>
  <pre id="p{i}">{html.escape(p['prompt'].strip())}</pre>
  <button onclick="copier('p{i}', this)">Copier le prompt</button>
</section>''')
    for p in prem:
        cards.append(f'''<section class="card premium">
  <img src="{html.escape(p['image'])}" alt="Prompt premium" loading="lazy">
  <h2>Prompt premium <span>· à découvrir</span></h2>
  <p>Ce rendu est disponible à l'achat sur Calista.</p>
  <a class="btn" href="{SITE}">Voir sur Calista</a>
</section>''')
    page = f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(heading)} - Calista</title>
<link rel="icon" href="../assets/logo-calista.png">
<style>
body{{margin:0;background:#0e0e12;color:#fff;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.5}}
main{{max-width:640px;margin:0 auto;padding:24px 16px 48px}}
.logo{{text-align:center;margin:4px 0 12px}} .logo img{{height:110px;width:auto;display:inline-block}}
h1{{font-size:26px;margin:8px 0}} .gold{{color:#d4af37}} .intro{{color:#ddd}}
.card{{background:#18181f;border-radius:16px;padding:16px;margin:20px 0}}
.card img{{width:100%;border-radius:12px;display:block}}
.card h2{{font-size:18px;margin:12px 0 8px}} .card h2 span{{color:#d4af37;font-weight:400;font-size:14px}}
pre{{white-space:pre-wrap;word-wrap:break-word;background:#0e0e12;border-radius:10px;padding:12px;font:14px/1.5 system-ui,sans-serif;max-height:260px;overflow:auto}}
button,.btn{{display:inline-block;background:#d4af37;color:#111;border:0;border-radius:999px;padding:12px 22px;font-weight:700;font-size:15px;text-decoration:none;cursor:pointer}}
.tip{{background:#18181f;border-radius:12px;padding:12px 14px;color:#ddd;font-size:14px}}
footer{{text-align:center;margin-top:32px}}
</style></head><body><main>
<div class="logo"><img src="../assets/logo-calista.png" alt="Calista"></div>
<h1>{html.escape(heading)}</h1>
<p class="intro">Bienvenue sur Calista ! ✨ Voici le prompt que tu as demandé. Copie-le, colle-le dans ton outil de génération d'images et découvre le résultat.</p>
<p class="tip">Astuce : certains prompts demandent ta photo de référence. Les rendus dépendent de l'outil et des instructions utilisées.</p>
{chr(10).join(cards)}
<footer><p>Tu veux d'autres prompts ?</p><a class="btn" href="{SITE}">Découvrir la bibliothèque Calista</a></footer>
</main>
<script>
function copier(id, b){{var t=document.getElementById(id).innerText;
(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){{b.textContent='Copié ✓'}}).catch(function(){{var r=document.createRange();r.selectNodeContents(document.getElementById(id));var s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Sélectionné : copie-le'}});
setTimeout(function(){{b.textContent='Copier le prompt'}},2500)}}
</script></body></html>'''
    out = os.path.join(ROOT, "docs", "fiches")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f"{slug(kw)}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    print("Fiche écrite :", path, "|", len(free), "prompt(s) gratuit(s),", len(prem), "aperçu(s) premium")


main()
