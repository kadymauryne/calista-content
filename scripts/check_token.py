#!/usr/bin/env python3
"""Prolonge le jeton Instagram (60 jours de plus) et, si possible, enregistre le nouveau jeton
dans les secrets GitHub, pour qu'il ne soit jamais à régénérer à la main.

Échoue (GitHub t'envoie alors un e-mail) si le jeton ne peut pas être prolongé.
"""
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

token = os.environ.get("IG_TOKEN", "")
if not token:
    sys.exit("IG_TOKEN absent")
url = "https://graph.instagram.com/refresh_access_token?" + urllib.parse.urlencode(
    {"grant_type": "ig_refresh_token", "access_token": token})
try:
    with urllib.request.urlopen(url, timeout=60) as r:
        data = json.loads(r.read().decode())
except Exception as e:
    sys.exit(f"Le jeton n'a pas pu être prolongé (il a peut-être expiré : régénère-le dans l'app Meta) : {e}")

new = data.get("access_token", "")
days = int(data.get("expires_in", 0)) // 86400
if new:
    print(f"::add-mask::{new}")
print(f"Jeton prolongé : valide encore environ {days} jours.")

gh_token = "".join(os.environ.get("GH_TOKEN", "").split())   # retire espaces et retours à la ligne collés par erreur
if gh_token:
    kind = "github_pat_ (clé fine-grained)" if gh_token.startswith("github_pat_") else \
           "ghp_ (clé classique)" if gh_token.startswith("ghp_") else "INCONNU : ce n'est pas une clé GitHub"
    print(f"Diagnostic SECRETS_TOKEN : {len(gh_token)} caractères, type {kind}.")
if new and gh_token:
    env = dict(os.environ, GH_TOKEN=gh_token)
    r = subprocess.run(["gh", "secret", "set", "IG_TOKEN", "--repo", os.environ["GITHUB_REPOSITORY"]],
                       input=new, text=True, capture_output=True, env=env)
    if r.returncode != 0:
        sys.exit("Le nouveau jeton n'a pas pu être enregistré dans GitHub : " + r.stderr[-300:])
    print("Nouveau jeton enregistré dans les secrets GitHub : rien à faire de ton côté.")
elif new and new != token:
    sys.exit("Jeton prolongé mais non enregistré : ajoute le secret SECRETS_TOKEN (voir README).")
