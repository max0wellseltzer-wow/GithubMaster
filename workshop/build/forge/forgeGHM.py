"""forgeGHM: the ramble-forge workflow's helper. Builds its args from a profile and the stranger deck, says which
pieces already sound like the ramble before any agent is spent, and keeps a card for each run.
Reads deck.json; writes only cards/ in this folder. Standard library only; no session, no tokens.

    python -B workshop/build/forge/forgeGHM.py deck                                  profiles and strangers
    python -B workshop/build/forge/forgeGHM.py args "<ramble>" [--profile plan] [--stop <phase>]
                                       [--strangers newcomer,cost] [--notes "<on the last plan>"] [--recipe]
    python -B workshop/build/forge/forgeGHM.py args --blend "<idea A>" "<idea B>" [--profile blend]
    python -B workshop/build/forge/forgeGHM.py record <result.json>                 a card in cards/, a ledger line
    python -B workshop/build/forge/forgeGHM.py ledger                                every run: stage, drift, the one thing
    python -B workshop/build/forge/forgeGHM.py --selftest
"""
import json
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lookGHM  # noqa: E402   piece_rows(): what exists, read from PIECES.md

DECK = HERE / "deck.json"
CARDS = HERE / "cards"
PHASES = ("distill", "scout", "plan", "build", "stranger", "refine")
STOP_WORDS = set("a an the and or of to in on for it is be that this with as by at from i you we my want so if".split())


def words(text: str) -> set[str]:
    """Content words, crudely stemmed so "rebuilding" meets "rebuilds"."""
    return {re.sub(r"(ing|ed|es|s)$", "", w) or w for w in re.findall(r"[a-z][a-z0-9]+", text.lower()) if w not in STOP_WORDS}


def drift(ramble: str, one_thing: str) -> float:
    """How far the distilled one thing moved from the ramble's own words: 0 = same words, 1 = none shared."""
    a, b = words(ramble), words(one_thing)
    return round(1 - len(a & b) / len(b), 2) if b else 1.0


def nearest(text: str, n: int = 3) -> list[tuple[int, str, str]]:
    """The pieces whose PIECES.md line shares the most words with the ramble: find-before-build at zero tokens."""
    mine = words(text)
    hits = [(len(mine & words(path + " " + row["what"])), path, row["what"]) for path, row in lookGHM.piece_rows().items()]
    return sorted((h for h in hits if h[0] >= 2), reverse=True)[:n]


def build_args(ramble, profile="plan", stop=None, strangers=None, notes=None, recipe=False, blend=None, deck=None):
    deck = deck or json.loads(DECK.read_text(encoding="utf-8"))
    if profile not in deck["profiles"]:
        raise SystemExit(f"no profile {profile!r}; there are: {', '.join(deck['profiles'])}")
    prof = deck["profiles"][profile]
    keys = strangers or prof.get("strangers") or ["newcomer", "cost"]
    unknown = [k for k in keys if k not in deck["strangers"]]
    if unknown:
        raise SystemExit(f"no stranger {', '.join(unknown)}; the deck has: {', '.join(deck['strangers'])}")
    out = {"stop_after": stop or prof.get("stop_after", "plan"),
           "strangers": [{"key": k, "prompt": deck["strangers"][k]} for k in keys]}
    if out["stop_after"] not in PHASES:
        raise SystemExit(f"--stop must be one of {', '.join(PHASES)}")
    out.update({k: v for k, v in (("ramble", ramble), ("blend", blend), ("notes", notes), ("effort", prof.get("effort")),
                                   ("recipe", recipe or prof.get("recipe"))) if v})
    return out


def record(result: dict, cards: Path = CARDS) -> Path:
    brief = result.get("brief") or {}
    ramble = result.get("ramble") or " / ".join(result.get("blend") or [])
    slug = re.sub(r"[^a-z0-9-]+", "-", (brief.get("slug") or "untitled").lower()).strip("-")
    cards.mkdir(exist_ok=True)
    card = cards / f"{date.today()}_{slug}.md"
    d = drift(ramble, brief.get("one_thing", ""))
    lines = ["---", "type: forge", f"date: {date.today()}", f"stage: {result.get('stage', '?')}", f"kind: {brief.get('kind', '')}",
             f"drift: {d}", f"verdict: {(result.get('settled') or {}).get('verdict', '')}", "verified:", "---",
             f"# {slug}", "", "## Ramble", "", ramble, ""]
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
    if result.get("built"):
        lines += ["## Built", "", f"branch `{result['built'].get('branch', '')}`: " + ", ".join(result["built"].get("files", [])), ""]
    if result.get("taste"):
        lines += ["## Taste notes, left for Max", ""] + [f"- {f['where']}: {f['problem']} ({f.get('by', '')})" for f in result["taste"]] + [""]
    if result.get("recipe"):
        lines += ["## Recipe draft", "", result["recipe"], ""]
    card.write_text("\n".join(lines), encoding="utf-8")
    entry = {"date": str(date.today()), "slug": slug, "stage": result.get("stage"), "kind": brief.get("kind"),
             "drift": d, "one_thing": brief.get("one_thing", ""), "card": card.name}
    with open(cards / "ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return card


def ledger(cards: Path = CARDS) -> list[dict]:
    path = cards / "ledger.jsonl"
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.is_file() else []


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
    if cmd == "args":
        opt = lambda flag, n=1: rest[rest.index(flag) + 1: rest.index(flag) + 1 + n] if flag in rest else None  # noqa: E731
        blend = opt("--blend", 2)
        skip = {i for f, n in (("--profile", 1), ("--stop", 1), ("--strangers", 1), ("--notes", 1), ("--blend", 2)) if f in rest
                for i in range(rest.index(f), rest.index(f) + 1 + n)} | {i for i, a in enumerate(rest) if a == "--recipe"}
        ramble = " ".join(a for i, a in enumerate(rest) if i not in skip) or None
        got = build_args(ramble, (opt("--profile") or ["blend" if blend else "plan"])[0], (opt("--stop") or [None])[0],
                         (opt("--strangers") or [""])[0].split(",") if opt("--strangers") else None,
                         (opt("--notes") or [None])[0], "--recipe" in rest, blend)
        for score, path, what in nearest(ramble or " ".join(blend or [])):
            print(f"already sounds close ({score} words): loadout/{path}  {what[:80]}", file=sys.stderr)
        print(json.dumps(got, indent=1))
        return 0
    if cmd == "record" and rest:
        print(record(json.loads(Path(rest[0]).read_text(encoding="utf-8"))))
        return 0
    if cmd == "ledger":
        rows = ledger()
        for r in rows:
            wait = "  <- waiting on Max's review" if r["stage"] == "plan" else ""
            print(f"{r['date']}  {r['slug']:24} {r['stage'] or '?':9} drift {r['drift']:.2f}  {r['one_thing'][:60]}{wait}")
        print(f"{len(rows)} runs" if rows else "no runs yet: forgeGHM.py record <result.json> keeps one")
        return 0
    print(__doc__)
    return 2


def selftest() -> int:
    bad = []
    deck = json.loads(DECK.read_text(encoding="utf-8"))
    for name, prof in deck["profiles"].items():
        bad += [f"profile {name} stops at an unknown phase"] * (prof.get("stop_after") not in PHASES)
        bad += [f"profile {name} names an unknown stranger"] * any(k not in deck["strangers"] for k in prof.get("strangers", []))
    a = build_args("a guard that stops rebuilds", "gauntlet", deck=deck)
    bad += ["gauntlet lost its strangers or recipe"] * (len(a["strangers"]) != 4 or not a.get("recipe"))
    bad += ["default stop is not plan"] * (build_args("x", deck=deck)["stop_after"] != "plan")
    bad += ["drift of the same words is not 0"] * (drift("stop rebuilds early", "stop rebuilds") != 0)
    bad += ["drift of new words is not 1"] * (drift("stop rebuilds", "count tokens") != 1)
    bad += ["PIECES.md gave no rows to search"] * (not lookGHM.piece_rows())
    with tempfile.TemporaryDirectory() as tmp:
        card = record({"stage": "plan", "ramble": "a check that says what a session spent",
                       "brief": {"slug": "Spend Check", "one_thing": "says what a session spent", "kind": "check",
                                 "open_questions": ["per session or per day?"]}, "plan": "1. bet"}, Path(tmp))
        text = card.read_text(encoding="utf-8")
        bad += ["card misses the ramble or the question"] * ("a check that says" not in text or "per session or per day?" not in text)
        bad += ["ledger did not keep the run"] * (ledger(Path(tmp))[0]["slug"] != "spend-check")
    print("\n".join(bad) or "FORGEGHM OK (deck, args, drift, nearest, record, ledger)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
