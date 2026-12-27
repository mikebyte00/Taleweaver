"""The session journal (title, summary, where the group stands: shown on the start screen) is asked for in the table's language.

Pure Python: no server, no model (the archivist's answer is scripted)."""
import asyncio
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from server import campaign  # noqa: E402

results, asked = [], []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))


def close(lang, answer):
    """One session closed in `lang`, the archivist answering `answer`; the journal entry written."""
    async def scripted(system_prompt, message, model="sonnet", *a, **k):
        asked.append((system_prompt, message))
        return answer
    campaign.ask = scripted
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "session.jsonl"
        log.write_text("\n".join(json.dumps(m) for m in [{"type": "say", "text": "The lamp is lit. " * 40}, {"type": "player", "text": "I wait."}]), encoding="utf-8")
        camps = campaign.Campaigns(Path(tmp) / "campaigns")
        c = camps.create("Test", "monde-ouvert")
        camps.begin(c, log)
        asyncio.run(camps.close(c, lang=lang))
        return camps.load(c["id"])["seances"][-1]["memoire"]


good = json.dumps({"titre": "T", "resume": "R", "ou_on_en_est": "O"})
entry = close("en", good)
system, message = asked[-1]
check("English table: the archivist is told to write in English", "played at a table, in English" in system and "Write every value in English" in system)
check("English table: the transcript carries no French label", message.startswith("Transcript of the session:") and "GM : " in message and "[Player]" in message, message[:60])
check("the entry is kept", entry["ou_on_en_est"] == "O")
failed = close("en", "no JSON")
check("English table: a failed summary says so in English", failed["titre"] == "Session not summarised" and failed["resume"].startswith("The automatic summary failed"), failed["resume"][:60])

close("fr", good)
system, message = asked[-1]
check("French table: unchanged", "en français" in system and message.startswith("Transcription de la séance :") and "MJ : " in message and "[Joueur]" in message)
check("French table: a failed summary says so in French", close("fr", "")["titre"] == "Séance non résumée")


def keys(lang):
    return re.findall(r'"(\w+)": ', campaign.PROMPT[lang].read_text(encoding="utf-8"))


check("both prompts ask for the same JSON keys", keys("en") == keys("fr"), str(keys("en")))
app = (ROOT / "server" / "app.py").read_text(encoding="utf-8")
calls = [line for line in app.splitlines() if "campaigns.close(" in line]
check("the server passes the table's language each time it closes a session", calls and all("lang=self.lang" in line for line in calls), f"{len(calls)} calls")

print("RESULT " + ("PASS" if all(results) else "FAIL"))
sys.exit(0 if all(results) else 1)
