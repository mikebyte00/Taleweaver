"""The assistants of the character sheet (its story, a background of one's own) are asked to answer in the table's language.

Pure Python: no server, no model (the assistant's answer is scripted)."""
import asyncio
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from server import app  # noqa: E402

results, asked = [], []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))


async def scripted(prompt, text, **kw):
    asked.append(prompt)
    return json.dumps({"dire": "Where do you come from?", "propositions": ["The coast"], "histoire": None,
                       "nom": "Quarry Hand", "resume": "You cut slate.", "caracteristiques": ["FOR", "CON", "SAG"], "don": "Doué",
                       "competences": ["Athlétisme", "Survie"], "outil": "Outils de bricolage"})


def prompts(lang):
    """(story prompt, background prompt, background answer) of a table that plays in `lang`."""
    os.environ["DND_LANGUAGE"] = lang
    asyncio.run(app.story_help({"fiche": {"nom": "Test"}, "messages": []}))
    got = asyncio.run(app.own_background({"texte": "I cut slate", "classe": "Guerrier", "listes": {"dons": ["Doué"], "outils": ["Outils de bricolage"]}}))
    return asked[-2], asked[-1], got


app.brain_ask = scripted
story, background, got = prompts("en")
check("English table: the story assistant speaks English", "You speak English" in story)
check("English table: the background's name and summary are asked for in English", '"resume" (second person, "You...") and "autres" in English' in background)
check("the table's own names still come back", got["don"] == "Doué" and got["competences"] == ["Athlétisme", "Survie"] and got["outil"] == "Outils de bricolage", str(got))
story, background, _ = prompts("fr")
check("French table: both unchanged", "Tu parles français" in story and "in English" not in background)
keys = [set(re.findall(r'"(\w+)": ', (ROOT / "prompts" / f).read_text(encoding="utf-8"))) for f in ("histoire.md", "histoire_en.md")]
check("both story prompts ask for the same JSON keys", keys[0] == keys[1] and keys[0], str(keys))

print("RESULT " + ("PASS" if all(results) else "FAIL"))
sys.exit(0 if all(results) else 1)
