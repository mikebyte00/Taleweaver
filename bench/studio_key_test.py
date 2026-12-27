"""The portrait studio when the fal.ai key is missing or refused: the job says which, the screens have the text for it, and nothing
is sent without a key. No network: urlopen is replaced. Usage: python bench/studio_key_test.py"""
import io, json, sys, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import gen_art
from server import studio

failed = []


def check(name, ok):
    print("PASS" if ok else "FAIL", name)
    if not ok:
        failed.append(name)


def outcome(key, status):
    """What a job says after asking fal.ai with this key, when fal.ai answers this HTTP status; and how many requests left."""
    sent = []

    def urlopen(req, timeout=None):
        sent.append(req)
        raise urllib.error.HTTPError(req.full_url, status, "refused", {}, io.BytesIO())
    gen_art.cred = lambda name: key
    studio.urllib.request.urlopen = urlopen
    job = {"id": "test"}
    studio._run(job, lambda: studio._fal("fal-ai/flux/dev", {}))
    return job, len(sent)


job, sent = outcome(None, 401)
check("no key: the job says so", job == {"id": "test", "etat": "erreur", "erreur": "no_key"})
check("no key: nothing is sent", sent == 0)
job, sent = outcome("a-key", 401)
check("refused key: the job says so", job["erreur"] == "key_refused" and sent == 1)
job, _ = outcome("a-key", 500)
check("another failure keeps its reason", job["erreur"].startswith("HTTPError: HTTP Error 500"))
for lang in ("en", "fr"):
    texts = json.loads((ROOT / "web" / "l10n" / f"{lang}.json").read_text(encoding="utf-8"))
    check(f"{lang}: both texts name FAL_KEY", all("FAL_KEY" in texts.get(k, "") for k in ("sheet.portrait_no_key", "sheet.portrait_key_refused")))

print("RESULT", "FAIL" if failed else "PASS")
sys.exit(bool(failed))
