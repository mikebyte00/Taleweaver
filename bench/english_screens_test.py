"""No server, no browser: on an English screen nothing of these shows in French: the keys of the screens, the things of the maps (their
names, states and gestures), the equipment lines, the choices of a level, the maneuvers, what the server answers. The real web/l10n.js
is run by node. And in an English table the server understands an English thing. Usage: python bench/english_screens_test.py"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from server.tactical import THINGS_EN, Board  # noqa: E402

read = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
bad = [f"no English text: {k}" for k in read("web/l10n/fr.json").keys() - read("web/l10n/en.json").keys()]

names = set()
def things(o):
    if isinstance(o, dict):
        names.update(x["nom"] for x in o.get("objets") or [] if isinstance(x, dict) and x.get("nom"))
        o = list(o.values())
    for x in o if isinstance(o, list) else []:
        things(x)
tracked = subprocess.run(["git", "ls-files", "data/maps"], cwd=ROOT, capture_output=True, text=True).stdout.split()
for f in [p for p in tracked if p.endswith(".json")] or [f"data/maps/{p.name}" for p in (ROOT / "data/maps").glob("*.json")]:
    things(read(f))
bad += [f"no English name: {n}" for n in sorted(names - THINGS_EN.keys())]

shown = {x for g in read("data/objets_carte.json")["genres"].values() for e, v in g["etats"].items() for x in [e, *v.get("gestes", [])]}
gear = [i for i in read("web/equipment.json")["objets"] if i["genre"] in ("arme", "armure", "bouclier")]
shown |= {i[k] for i in gear for k in ("nom", "cat", "type", "proprietes", "botte", "detail") if i.get(k)}
levels = read("web/class_mechanics.json")
shown |= {x for part in ("classes", "sous_classes") for c in levels[part].values() for ch in c.get("choix") or []
          for x in [ch.get("aide"), *(o for opt in ch.get("options") or [] for o in opt)] if x}
app = (ROOT / "web/app.js").read_text(encoding="utf-8")
shown |= set(re.findall(r'(?:nom|quand|effet): "([^"]+)"', app.split("const MANEUVERS = [", 1)[1].split("\n];", 1)[0]))
shown |= {m for m in re.findall(r'HTTPException\(\d+, (?:\{"key": "[^"]*", "text": )?"([^"]+)"', (ROOT / "server/app.py").read_text(encoding="utf-8")) if not m.startswith("sol_")}
SAME = {"intact", "Riposte", "Expertise", "Acide", "Force", "force", "Poison", "poison", "radiant", "finesse", "Trident", "Protection"}
node = """const fs=require('fs'),vm=require('vm'),w={},root=process.argv[1];
const c=vm.createContext({window:w,document:{documentElement:{dataset:{lang:'en'}},write(){}},localStorage:{getItem:()=>null},console,Intl});
for(const f of ['rules_en.js','creation_en.js'])vm.runInContext(fs.readFileSync(root+'/web/l10n/'+f,'utf8'),c);
vm.runInContext(fs.readFileSync(root+'/web/l10n.js','utf8'),c);
const all=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(all.map(x=>w.rn(x))));"""
order = sorted(shown)
english = json.loads(subprocess.run(["node", "-e", node, str(ROOT)], input=json.dumps(order), capture_output=True, text=True, check=True).stdout)
bad += [f"still French: {fr}" for fr, en in zip(order, english) if fr == en and fr not in SAME]
line = dict(zip(order, english)).get("1d6 tranchant, légère, lancer (6/18 m) ; botte : Ouverture")
if line != "1d6 slashing, light, thrown (20/60 ft); mastery: Vex":
    bad.append(f"equipment line: {line}")

b = object.__new__(Board)          # only the two dictionaries far_things reads
b.tokens = {"ada": {"nom": "Ada", "x": 0, "y": 0}}
fr, en = next((k, v) for k, v in THINGS_EN.items() if len(v) > 8 and v.isascii())
b.objects = {"x": {"nom": fr, "x": 5, "y": 0, "w": 1, "h": 1}}
if [n for n, _ in b.far_things("Ada", f'I open "{en}".')] != [fr] or [n for n, _ in b.far_things("Ada", f"J'ouvre {fr}")] != [fr] or b.far_things("Ada", "I wait"):
    bad.append("far_things: the English name is not understood")

print("\n".join(bad))
print("RESULT", "FAIL" if bad else "PASS")
raise SystemExit(bool(bad))
