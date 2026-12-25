"""Every text the guided creation shows from web/creation_srd.json (species, choices, backgrounds, equipment) has its English."""
import json
import re
import unicodedata
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"


def fold(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.replace("’", "'")).lower().strip()


creation = (WEB / "l10n" / "creation_en.js").read_text(encoding="utf-8")
own = {json.loads(f'"{k}"') for k in re.findall(r'"((?:[^"\\]|\\.)*)": "', creation)}
rules = json.loads((WEB / "l10n" / "rules_en.js").read_text(encoding="utf-8").split("window.L10N_RULES = ", 1)[1].rstrip().rstrip(";"))
shared = {fold(k) for part in ("spells", "data", "names") for k in rules[part]}
d = json.loads((WEB / "creation_srd.json").read_text(encoding="utf-8"))

shown = {f"{x} (langue)" for x in d["langues"]["standard"] + d["langues"]["rares"]}
for owner in [*d["especes"].values(), *(c["niveau1"] for c in d["classes"].values())]:
    for c in owner.get("choix") or []:
        shown.add(c.get("nom") or "")
        shown.update((c.get("details") or {}).values())
        if isinstance(c.get("options"), list):
            shown.update(o[0] if isinstance(o, list) else o for o in c["options"])
for c in d["classes"].values():
    shown.update(x for e in (c.get("equipement") or {}).values() for x in e.get("objets") or [])
for s in d["origines"]["especes"].values():
    shown.update([s["resume"], s["taille"], *(x for trait in s["traits"] for x in trait)])
for b in d["origines"]["historiques"].values():
    shown.update([b["resume"], b["don"], b["don_effet"], b["outil"], b["equipement"], *b["caracteristiques"], *b["competences"]])

SAME = {"Thaumaturge", "Expertise", "Interception", "Protection"}          # the same word in both languages
missing = sorted(x for x in shown if x and x not in own | SAME and fold(x) not in shared)
for x in missing:
    print("no English:", x)
print("RESULT", "FAIL" if missing else "PASS")
raise SystemExit(bool(missing))
