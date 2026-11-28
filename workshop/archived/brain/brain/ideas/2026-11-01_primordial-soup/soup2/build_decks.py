"""build_decks: turn the raw pulls in soup2/raw/ into decks2.json, the decks forge2.decks() adds to the soup.
Every row quotes a real line of a real file with its path (and line where there is one). Reads only.

  python build_decks.py          write decks2.json and print the row count per deck
"""
import json, pathlib, re, sys

STOP = set("a an the of in on to for and or is are does do which what how many each this that it its with by from as at be any one when where there their than".split())

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"
sys.stdout.reconfigure(encoding="utf8", errors="replace")


def load(name):
    p = RAW / name
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else []


def main():
    d = {}
    d["cards"] = [f"{c['id']} (plans/PLANactive.md:{c['line']}): {c['title']}" + (f" Check: {c['check']}" if c["check"] else "") for c in load("cards.json")]
    d["rulings"] = [f"{r['id']} (DECISIONS.md:{r['line']}): {r['text']}" for r in load("rulings.json")]
    d["errata"] = [f"{e['project']} {e['id']} {e['cls']} ({e['file']}:{e['line']}): {e['text']}" for e in load("errata.json")]
    d["graveyard"] = [f"{g['idea']} | {g['verdict']} | {g['evidence']} | died of {g['died']} (GRAVEYARD.md:{g['line']})" for g in load("graveyard.json")]
    d["seeds"] = [f"{s['file']}: {s['title']}. {s['first']}" for s in load("seeds.json")]
    fz = load("fascinations.json")
    d["fascinations"] = (fz.get("fascinations", []) if fz else [])
    lenses, dropped, seen_when, seen_q = [], [], {}, []
    when = {r["file"]: r["when"] for r in load("roles.json")}
    for i in range(1, 7):
        for L in load(f"lenses_chunk_{i}.json"):
            if not L.get("question"):
                continue
            w = when.get(L["file"], "")
            if w and w in seen_when:  # a second or third copy of the same role file (2026-11-05 adversary, #20)
                dropped.append(dict(name=L["name"], file=L["file"], why="same when-line as " + seen_when[w]))
                continue
            toks = set(re.findall(r"[a-z]+", L["question"].lower())) - STOP
            near = next((n for n, s in seen_q if len(toks & s) / max(1, len(toks | s)) >= 0.6), None)
            if near:  # the same question in other words (2026-11-05 adversary, #5)
                dropped.append(dict(name=L["name"], file=L["file"], why="question near " + near))
                continue
            seen_when[w] = L["name"]
            seen_q.append((L["name"], toks))
            lenses.append(f"{L['name']} | {L['notices']} | {L['question']} | {L['file']}")
    d["lenses2"] = lenses
    (RAW / "lenses_dropped.json").write_text(json.dumps(dropped, indent=0), encoding="utf8", newline="\n")
    print("lenses dropped as duplicates:", len(dropped))
    (HERE / "decks2.json").write_text(json.dumps(d, indent=0), encoding="utf8", newline="\n")
    for k, v in d.items():
        print(f"{k:13s} {len(v)}")
    print("total", sum(len(v) for v in d.values()))


if __name__ == "__main__":
    main()
