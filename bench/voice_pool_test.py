"""Voices of passing NPCs, with and without an ElevenLabs key (Reddit feedback, 2 Dec 2026: on the free voices an adult guard spoke
with a little girl's voice, and "Hm" was spelt out as the letters H, M).

- without the key the table speaks Edge, and the GM's casting list is Edge's own (names it can really be given);
- every voice of each pool has a name, a gender, an age and a tone, so the GM can match a character;
- a child's voice is never drawn by chance, only given when the GM asks for it by name;
- "Hm" reaches the voice as "Hmm"; words that contain "hm" are left alone.
No network, no key, no model."""
import asyncio
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import tts  # noqa: E402

fails = []


def check(ok: bool, what: str) -> None:
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


real = tts.credential
try:
    tts.credential = lambda name: None          # a table without the ElevenLabs key
    for lang in ("en", "fr"):
        voices = tts.load_voices(lang)
        check(tts.engine_in_use(voices) == "edge", f"{lang}: no key, the table speaks Edge")
        pool = voices["edge"]["pool"]
        check(all(v.get("name") and v.get("genre") and v.get("age") and v.get("ton") for v in pool), f"{lang}: every Edge voice is labelled")
        section = tts.casting_section(lang)
        check(all(f"- {v['name']} :" in section for v in pool), f"{lang}: the GM's casting list is the Edge pool")
        names = [v["name"] for v in pool]
        check(len(names) == len(set(names)), f"{lang}: no two Edge voices share a name")
        men = [v for v in pool if v["genre"] in ("man", "homme") and not v.get("sur_demande")]
        women = [v for v in pool if v["genre"] in ("woman", "femme") and not v.get("sur_demande")]
        check(len(men) >= 4 and len(women) >= 4, f"{lang}: enough men and women to cast a scene ({len(men)} / {len(women)})")
        children = [v for v in pool if v["age"] in ("child", "enfant")]
        check(all(v.get("sur_demande") for v in children), f"{lang}: a child's voice is only given on demand")
        drawn = {tts.voice_for(f"Guard {i}", voices)["voice"] for i in range(400)}
        check(not drawn & {v["voice"] for v in children}, f"{lang}: 400 unnamed speakers, none gets a child's voice")
        for v in pool:
            got = tts.voice_for("Somebody", voices, v["name"])
            if got["voice"] != v["voice"]:
                check(False, f"{lang}: the GM's choice {v['name']} is the voice given")
                break
        else:
            check(True, f"{lang}: each voice the GM names is the one it gets")
    # the table's choices (Settings → Voices): the narrator given a pool voice, voices turned off, never all of them
    mine = {"en": {"edge": {"speakers": {"MJ": "Andrew"}, "off": ["Brian", "Eric"]}}}
    v = tts.load_voices("en", mine)
    names = [p["name"] for p in v["edge"]["pool"]]
    check(tts.voice_for("MJ", v)["voice"] == "en-US-AndrewNeural", "the narrator speaks with the voice the table chose for it")
    check(not {"Andrew", "Brian", "Eric"} & set(names), "that voice and the voices turned off leave the pool")
    section = tts.casting_section("en", mine)
    check("- Andrew :" not in section and "- Brian :" not in section and "- Jenny :" in section, "the GM's list follows the table's choices")
    told = tts.casting_section("en", {"en": {"edge": {"desc": {"Jenny": "a sharp-tongued innkeeper"}}}})
    check("- Jenny : a sharp-tongued innkeeper" in told and "- Aria : woman, adult, confident, crisp" in told,
          "the GM casts by the table's own words when it wrote some, by the platform's otherwise")
    every = [p["name"] for p in tts.load_voices("en")["edge"]["pool"]]
    check(tts.load_voices("en", {"en": {"edge": {"off": every}}})["edge"]["pool"], "turning every voice off leaves the pool as it was")
    shown = tts.setup("en", mine)
    check(shown["engine"] == "edge" and not shown["eleven_key"] and shown["roles"][0]["voice"] == "Andrew"
          and next(p for p in shown["pool"] if p["name"] == "Andrew")["role"] == "MJ"
          and not next(p for p in shown["pool"] if p["name"] == "Brian")["on"], "the panel shows the engine, the narrator's voice and the voices off")
    check([r["role"] for r in shown["roles"]] == ["MJ"] and tts.setup_voice("en", "edge", "Maëlle") is None,
          "the panel never names the adventure's characters, nor plays their voices")
    check(tts.load_voices("en", {"engine": "eleven"})["engine"] == "eleven" and tts.engine_in_use(tts.load_voices("en", {"engine": "eleven"})) == "edge",
          "ElevenLabs chosen without its key still speaks Edge")
    tts.credential = lambda name: "key" if name == "ELEVENLABS_API_KEY" else None
    check(tts.engine_in_use(tts.load_voices("en")) == "eleven", "with the key, the table speaks ElevenLabs")
    check(tts.engine_in_use(tts.load_voices("en", {"engine": "edge"})) == "edge", "with the key, the table may still choose the free voices")
    # Kokoro, on this machine: chosen only where it is installed and speaks the table's language, else Edge
    ready = tts.kokoro_ready
    try:
        for there, lang, want in ((True, "en", "kokoro"), (False, "en", "edge"), (True, "fr", "edge")):
            tts.kokoro_ready = lambda there=there: there
            check(tts.engine_in_use(tts.load_voices(lang, {"engine": "kokoro"})) == want, f"Kokoro chosen, installed {there}, {lang}: the table speaks {want}")
        tts.kokoro_ready = lambda: True
        table = tts.load_voices("en")["kokoro"]
        every = [*table["speakers"].values(), *table["pool"]]
        check(len({v["voice"] for v in every}) == len({v["name"] for v in every}) == len(every), "every Kokoro voice is used once, under its own name")
        check(set(table["speakers"]) == set(tts.load_voices("en")["edge"]["speakers"]), "Kokoro voices the same named characters as Edge")

        def broken(*_):
            raise RuntimeError("no model")

        said = []

        async def edge(text, voice, out):
            said.append(voice)
            out.write_bytes(b"x")

        kept = tts._kokoro_say, tts._edge, tts.CACHE, tts.level
        with tempfile.TemporaryDirectory() as tmp:
            tts._kokoro_say, tts._edge, tts.CACHE, tts.level = broken, edge, Path(tmp), lambda p: False
            try:
                for v in table["pool"]:
                    asyncio.run(tts.synth(f"Halt, {v['name']}!", "Guard " + v["name"], chosen=v["name"], lang="en", choices={"engine": "kokoro"}))
            finally:
                tts._kokoro_say, tts._edge, tts.CACHE, tts.level = kept
        check([v["genre"] for v in said] == [v["genre"] for v in table["pool"]], "Kokoro fails: Edge says the line, with a voice of the same gender")
    finally:
        tts.kokoro_ready = ready
finally:
    tts.credential = real

check(tts.clean("Hm, hm. The gate.") == "Hmm, hmm. The gate.", "'Hm' becomes 'Hmm' for the voice")
check(tts.clean("Them? Hmm. Ohm.") == "Them? Hmm. Ohm.", "words containing 'hm' are left alone")

print("RESULT", "FAIL" if fails else "PASS")
sys.exit(1 if fails else 0)
