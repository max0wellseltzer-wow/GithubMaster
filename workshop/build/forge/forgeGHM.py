"""forgeGHM: the ramble-forge workflow's helper, and the cycle around it (cycle.py). Draws a ramble from the well of
Max's own words, reads its heat, builds the workflow's args with the lessons of past runs, keeps a card per run, and
says where every forged idea is now. Reads deck.json and the repo; writes only cards/. Standard library; no tokens.

    python -B workshop/build/forge/forgeGHM.py well                         Max's wishes already said, unanswered first
    python -B workshop/build/forge/forgeGHM.py heat "<ramble>"              where the conviction is, clause by clause
    python -B workshop/build/forge/forgeGHM.py args "<ramble>" | well:<n>  [--profile plan] [--stop <phase>]
                                       [--strangers newcomer,cost] [--notes "<on the last plan>"] [--recipe]
    python -B workshop/build/forge/forgeGHM.py args --blend "<idea A>|well:<n>" "<idea B>|well:<n>"
    python -B workshop/build/forge/forgeGHM.py deck                         profiles and strangers
    python -B workshop/build/forge/forgeGHM.py record <result.json>        a card in cards/, a ledger line
    python -B workshop/build/forge/forgeGHM.py life                         every forged idea: how far it got, what next
    python -B workshop/build/forge/forgeGHM.py lessons                      what strangers sent back in 2+ runs
    python -B workshop/build/forge/forgeGHM.py --selftest
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
GM = HERE.parents[2]
sys.path.insert(0, str(HERE))
import cycle  # noqa: E402   well, heat, life, lessons; imports lookGHM and watch_mood

DECK = HERE / "deck.json"
CARDS = HERE / "cards"
PHASES = ("distill", "scout", "plan", "build", "stranger", "refine")


def drift(ramble: str, one_thing: str) -> float:
    """How far the distilled one thing moved from the ramble's own words: 0 = same words, 1 = none shared."""
    a, b = cycle.words(ramble), cycle.words(one_thing)
    return round(1 - len(a & b) / len(b), 2) if b else 1.0


def nearest(text: str, n: int = 3, answers: dict | None = None) -> list[tuple[int, str, str]]:
    """Pieces, presets and recipes whose line shares the most words with the ramble: find-before-build at zero tokens."""
    mine = cycle.words(text)
    rows = cycle.answerers() if answers is None else answers
    hits = [(len(mine & cycle.words(name + " " + r["what"])), name, r["what"]) for name, r in rows.items()]
    return sorted((h for h in hits if h[0] >= 2), reverse=True)[:n]


def ledger(cards: Path = CARDS) -> list[dict]:
    path = cards / "ledger.jsonl"
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.is_file() else []


def draw(token: str, wishes: list | None = None) -> tuple[str, list, str, list]:
    """`well:<n>` -> (the wish's words, where Max said them, what ASKED.md says is still missing, the functions that
    answer it); else a ramble."""
    found = re.fullmatch(r"well:(\d+)", token.strip())
    wishes = cycle.well(ledger=ledger()) if wishes is None else wishes
    if not found:          # a ramble in Max's words of an ask (most of its words) gets that ask's place, gap and code
        mine = cycle.words(token)
        w = next((w for w in wishes if len(cycle.words(w["text"])) >= 4
                  and len(mine & cycle.words(w["text"])) >= 0.6 * len(cycle.words(w["text"]))), None)
        if w:
            print(f'the ramble says the ask "{w["text"][:70]}": its gap and code go to the forge', file=sys.stderr)
        return (token, w["said"], w.get("gap", ""), w.get("where", [])) if w else (token, [], "", [])
    n = int(found.group(1))
    if not 1 <= n <= len(wishes):
        raise SystemExit(f"the well has {len(wishes)} wishes; `forgeGHM.py well` lists them")
    w = wishes[n - 1]
    return w["text"], w["said"], w.get("gap", ""), w.get("where", [])


def graph(where: list, top: Path = GM) -> list[str]:
    """The pre-scout, by code at zero tokens: each function ASKED.md says answers the ask, and what the graph says
    depends on it (`graphify affected`, one step back). Empty when graphify or its graph is not here."""
    if not shutil.which("graphify") or not (top / "graphify-out" / "graph.json").is_file():
        return []
    out = []
    for w in where:
        name = w.strip("`")
        try:
            run = subprocess.run(["graphify", "affected", name, "--depth", "1"], cwd=top, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            out.append(f"{name}: the graph did not answer in 30 s")
            continue
        uses = [x[2:] for x in run.stdout.splitlines() if x.startswith("- ") and "workshop/maps/ASKED.md" not in x]
        out.append(f"{name}: " + ("; ".join(uses[:6]) if uses else "nothing else in the graph depends on it"))
    return out


def build_args(ramble, profile="plan", stop=None, strangers=None, notes=None, recipe=False, blend=None,
               deck=None, source=None, past=None, gap=None, graph=None):
    deck = deck or json.loads(DECK.read_text(encoding="utf-8"))
    if profile not in deck["profiles"]:
        raise SystemExit(f"no profile {profile!r}; there are: {', '.join(deck['profiles'])}")
    prof = deck["profiles"][profile]
    keys = strangers or prof.get("strangers") or ["newcomer", "cost"]
    unknown = [k for k in keys if k not in deck["strangers"]]
    if unknown:
        raise SystemExit(f"no stranger {', '.join(unknown)}; the deck has: {', '.join(deck['strangers'])}")
    out = {"stop_after": stop or prof.get("stop_after", "plan"),
           "strangers": [{"key": k, "prompt": deck["strangers"][k]} for k in keys],
           "heat": [h for h in cycle.heat(ramble or " ".join(blend or [])) if h["mark"] != "plain"]}
    if out["stop_after"] not in PHASES:
        raise SystemExit(f"--stop must be one of {', '.join(PHASES)}")
    learned = [f"{g['problem']} (sent back in {g['runs']} runs by {', '.join(g['by'])})" for g in cycle.lessons(past or [])][:5]
    out.update({k: v for k, v in (("ramble", ramble), ("blend", blend), ("notes", notes), ("effort", prof.get("effort")),
                                   ("recipe", recipe or prof.get("recipe")), ("source", source), ("lessons", learned), ("gap", gap),
                                   ("graph", graph)) if v})
    return out


def record(result: dict, cards: Path = CARDS) -> Path:
    brief = result.get("brief") or {}
    ramble = result.get("ramble") or " / ".join(result.get("blend") or [])
    slug = re.sub(r"[^a-z0-9-]+", "-", (brief.get("slug") or "untitled").lower()).strip("-")
    cards.mkdir(exist_ok=True)
    card = cards / f"{date.today()}_{slug}.md"
    d = drift(ramble, brief.get("one_thing", ""))
    built = result.get("built") or {}
    piece = re.sub(r"^loadout/", "", (result.get("scout") or {}).get("make_path", "")).strip("/")
    lines = ["---", "type: forge", f"date: {date.today()}", f"stage: {result.get('stage', '?')}", f"kind: {brief.get('kind', '')}",
             f"drift: {d}", f"verdict: {(result.get('settled') or {}).get('verdict', '')}", "verified:", "---",
             f"# {slug}", "", "## Ramble", "", ramble, ""]
    if result.get("source"):
        lines += ["## Said by Max", ""] + [f"- {s['file']}:{s['line']} ({s.get('date', '')})" for s in result["source"]] + [""]
    if result.get("heat"):
        lines += ["## Heat", ""] + [f"- {h['mark']}: {h['clause']}" for h in result["heat"]] + [""]
    for head, key in (("The one thing", "one_thing"), ("Blend word", "blend_word"), ("Done means", "done"), ("Who", "who")):
        if brief.get(key):
            lines += [f"## {head}", "", brief[key], ""]
    if brief.get("open_questions"):
        lines += ["## Questions for Max", ""] + [f"- {q}" for q in brief["open_questions"]] + [""]
    if result.get("scout"):
        s = result["scout"]
        lines += ["## Where it sits", "", s.get("relation", ""), "", "References: " + ", ".join(s.get("references", [])), ""]
    if result.get("plan"):
        lines += ["## Plan", "", result["plan"], ""]
    if built:
        lines += ["## Built", "", f"branch `{built.get('branch', '')}`: " + ", ".join(built.get("files", [])), ""]
    if result.get("taste"):
        lines += ["## Taste notes, left for Max", ""] + [f"- {f['where']}: {f['problem']} ({f.get('by', '')})" for f in result["taste"]] + [""]
    if result.get("recipe"):
        lines += ["## Recipe draft", "", result["recipe"], ""]
    card.write_text("\n".join(lines), encoding="utf-8")
    entry = {"date": str(date.today()), "slug": slug, "stage": result.get("stage"), "kind": brief.get("kind"),
             "drift": d, "one_thing": brief.get("one_thing", ""), "ramble": ramble, "card": card.name,
             "piece": piece, "files": built.get("files", []),
             "findings": [{k: f.get(k) for k in ("by", "severity", "problem")} for f in result.get("findings") or []]}
    with open(cards / "ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return card


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "--selftest":
        return selftest()
    if cmd == "deck":
        deck = json.loads(DECK.read_text(encoding="utf-8"))
        print("PROFILES"), [print(f"  {k:9} {v['what']}") for k, v in deck["profiles"].items()]
        print("STRANGERS"), [print(f"  {k:13} {v[:90]}") for k, v in deck["strangers"].items()]
        return 0
    if cmd == "well":
        for n, w in enumerate(cycle.well(ledger=ledger()), 1):
            if w["forged"]:
                note = f"forged as {w['forged']}"
            elif w["mapped"]:
                note = f"{w['kind']}, answered: {w['answered']}" + (f" by {w['answered_by'][:60]}" if w["answered_by"] else "")
            else:
                note = f"not in ASKED.md; a word match guesses {w['answered_by']}" if w["answered_by"] else "not in ASKED.md: unanswered?"
            gap = f"\n         gap: {w['gap'][:150]}" if w["gap"] else ""
            print(f"well:{n:<3} said {w['echoes']}x  heat {w['heat']:+d}  {note}\n         \"{w['text'][:110]}\"{gap}")
        return 0
    if cmd == "heat":
        for h in cycle.heat(" ".join(rest)):
            print(f"{h['mark']:9} {h['clause']}")
        return 0
    if cmd == "args":
        opt = lambda flag, n=1: rest[rest.index(flag) + 1: rest.index(flag) + 1 + n] if flag in rest else None  # noqa: E731
        skip = {i for f, n in (("--profile", 1), ("--stop", 1), ("--strangers", 1), ("--notes", 1), ("--blend", 2)) if f in rest
                for i in range(rest.index(f), rest.index(f) + 1 + n)} | {i for i, a in enumerate(rest) if a == "--recipe"}
        source, blend, gap, where = [], None, "", []
        if opt("--blend", 2):
            pairs = [draw(t) for t in opt("--blend", 2)]
            blend, source = [p[0] for p in pairs], pairs[0][1] + pairs[1][1]
        ramble = " ".join(a for i, a in enumerate(rest) if i not in skip) or None
        if ramble:
            ramble, source, gap, where = draw(ramble)
        got = build_args(ramble, (opt("--profile") or ["blend" if blend else "plan"])[0], (opt("--stop") or [None])[0],
                         opt("--strangers")[0].split(",") if opt("--strangers") else None,
                         (opt("--notes") or [None])[0], "--recipe" in rest, blend, source=source, past=ledger(), gap=gap,
                         graph=graph(where))
        for score, name, what in nearest(ramble or " ".join(blend or [])):
            print(f"already sounds close ({score} words): {name}  {what[:80]}", file=sys.stderr)
        print(json.dumps(got, indent=1))
        return 0
    if cmd == "record" and rest:
        print(record(json.loads(Path(rest[0]).read_text(encoding="utf-8"))))
        return 0
    if cmd in ("life", "ledger"):
        rows = ledger()
        for r in rows:
            seen = cycle.life(r)
            flag = f"  STALLED {seen['age']} days" if seen["stalled"] else ""
            print(f"{r['date']}  {r['slug']:22} {cycle.lifeline(seen['reached'])}  drift {r['drift']:.2f}  next: {seen['next']}{flag}")
        print(f"{len(rows)} forged ideas" if rows else "nothing forged yet: forgeGHM.py record <result.json> keeps a run")
        return 0
    if cmd == "lessons":
        got = cycle.lessons(ledger())
        [print(f"{g['runs']} runs  {', '.join(g['by']):20} {g['problem']}") for g in got]
        print(f"{len(got)} lessons" if got else "no finding has come back twice yet")
        return 0
    print(__doc__)
    return 2


def selftest() -> int:
    bad = cycle.selftest()
    deck = json.loads(DECK.read_text(encoding="utf-8"))
    for name, prof in deck["profiles"].items():
        bad += [f"profile {name} stops at an unknown phase"] * (prof.get("stop_after") not in PHASES)
        bad += [f"profile {name} names an unknown stranger"] * any(k not in deck["strangers"] for k in prof.get("strangers", []))
    a = build_args("I really need a guard that stops rebuilds. Maybe a counter too.", "gauntlet", deck=deck)
    bad += ["gauntlet lost its strangers or recipe"] * (len(a["strangers"]) != 4 or not a.get("recipe"))
    bad += [f"args lost the ramble's heat: {a['heat']}"] * ([h["mark"] for h in a["heat"]] != ["hot", "tentative"])
    past = [{"slug": s, "findings": [{"problem": "README row for the piece is missing", "severity": "should", "by": "future"}]} for s in "ab"]
    bad += ["args did not carry a lesson from two runs"] * (len(build_args("x", deck=deck, past=past).get("lessons", [])) != 1)
    bad += ["drift of the same words is not 0"] * (drift("stop rebuilds early", "stop rebuilds") != 0)
    bad += ["drift of new words is not 1"] * (drift("stop rebuilds", "count tokens") != 1)
    bad += ["nearest found nothing for a real preset's own words"] * (not any(n.startswith("preset ") for _, n, _ in
                                                                              nearest("longer and cheaper lean long sessions", 9)))
    wish = [{"text": "make sure all our work is saved", "said": [{"file": "f.md", "line": 3, "date": "2026-11-30"}],
             "gap": "unpushed branches"}]
    bad += ["well:1 did not draw the wish, where it was said and its gap"] * (
        draw("well:1", wish) != (wish[0]["text"], wish[0]["said"], "unpushed branches", []))
    import contextlib
    import io
    with contextlib.redirect_stderr(io.StringIO()):
        gap = draw("please make sure all our work is saved somewhere", wish)[2]
    bad += ["a ramble in an ask's words did not get its gap"] * (gap != "unpushed branches")
    bad += ["a ramble about something else got an ask's gap"] * (draw("count the tokens a hook adds", wish)[2] != "")
    with tempfile.TemporaryDirectory() as tmp:           # a graph of two functions: the repo's own is 36 MB and takes 2 s to load
        bad += ["the graph pre-scout said something with no graph"] * bool(graph(["`f.py::steps`"], Path(tmp)))
        (Path(tmp) / "graphify-out").mkdir()
        (Path(tmp) / "graphify-out" / "graph.json").write_text(json.dumps({
            "nodes": [{"id": name, "label": f"{name}()", "source_file": "f.py", "file_type": "code"} for name in ("run", "steps")],
            "links": [{"source": "run", "target": "steps", "relation": "calls"}]}), encoding="utf-8")
        seen = graph(["`f.py::steps`"], Path(tmp))
        bad += [f"the graph pre-scout did not find steps()'s caller run(): {seen}"] * bool(shutil.which("graphify") and "run()" not in " ".join(seen))
    bad += ["args lost the graph"] * (build_args("x", deck=deck, graph=["f.py::g: h()"]).get("graph") != ["f.py::g: h()"])
    bad += ["args lost the gap"] * (build_args("x", deck=deck, gap="unpushed branches").get("gap") != "unpushed branches")
    with tempfile.TemporaryDirectory() as tmp:
        card = record({"stage": "plan", "ramble": "a check that says what a session spent", "source": wish[0]["said"],
                       "heat": [{"mark": "hot", "clause": "says what a session spent"}],
                       "brief": {"slug": "Spend Check", "one_thing": "says what a session spent", "kind": "check",
                                 "open_questions": ["per session or per day?"]}, "plan": "1. bet",
                       "findings": [{"by": "cost", "severity": "should", "problem": "p", "where": "a:1"}]}, Path(tmp))
        text = card.read_text(encoding="utf-8")
        bad += ["card misses the ramble, the question or where Max said it"] * (
            "a check that says" not in text or "per session or per day?" not in text or "f.md:3" not in text)
        kept = ledger(Path(tmp))[0]
        bad += ["ledger did not keep the run with its findings"] * (kept["slug"] != "spend-check" or kept["findings"][0]["by"] != "cost")
    print("\n".join(bad) or "FORGEGHM OK (cycle: heat, well, life, lessons; deck, args, drift, nearest, draw, record, ledger)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
