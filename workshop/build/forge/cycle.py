"""cycle: an idea's whole life around the forge, read by code at zero tokens. GithubMaster guards space; this
guards the time of ideas, so a wish Max said does not evaporate and a forged piece does not stall unseen.

    well     Max's wishes already in the repo (practices, handoffs, wayfinder): quoted, with where and when said,
             how often echoed, and whether something already answers them. Inflow.
    heat     the feeling in a ramble, clause by clause: pain, hot, plain or tentative. watch.mood's signs of a
             stuck owner, read here as where the conviction is. Steers Distill.
    life     where each forged idea is now: rambled, planned, built, merged, reachable, measured; stalled if it waits.
             The market's answer, read from git, lookGHM and the bench. Outflow.
    lessons  what strangers sent back in more than one run. Fed into the next run's Plan and Build.
"""
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
GM = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(GM / "loadout" / "kits" / "watch" / "watch" / "watch.mood")]
import lookGHM  # noqa: E402   piece_rows(), users(), recipes(): what exists and who uses it
import presetGHM  # noqa: E402  presets(): a wish can be answered by a whole preset, not only a piece
import watch_mood  # noqa: E402  SIGNS, SHOUT: how the owner sounds when stuck

STOP = set(("a an the and or of to in on for it is be that this with as by at from i you we my me our all any "
            "so if not no do don are was can just like").split())
SOURCES = ("loadout/practices/README.md", "workshop/vaults/perm handoffs", "workshop/vaults/wayfinder",
           "handoffs", "workshop/vaults/must-do")     # the last two since 2026-12-26: 12 notes of Max's words were read by nothing
QUOTE = re.compile(r'"([^"\n]{20,400})"')
TYPED = re.compile(r'^\d+\. "([^"\n]{401,})')        # one item of a handoff's "Everything Max typed", too long for QUOTE
WISH = re.compile(r"\b(i want|i wish|i need|needs? to|if (?:there|their) is a way|make sure|i would like|i'?d like|"
                  r"would be (?:cool|nice|great)|let'?s|we need)\b", re.I)
SOFT_WISH = re.compile(r"\b(must|should|have to)\b", re.I)      # a wish only when someone says it of themselves
FIRST_PERSON = re.compile(r"\b(i|i'm|my|me|we|our|us)\b", re.I)
HOT = re.compile(r"\b(need|must|really|always|never|essential|above all|obviously|for sure|literally|only thing|"
                 r"make sure|i want|i wish|most|every|whatever you do)\b|!", re.I)
PAIN = re.compile(r"\b(i don'?t like|hate|annoying|distracting|stuck|lose|lost|broke|wall|slow|mess|slop|waste)\b", re.I)
COOL = re.compile(r"\b(maybe|sort of|kind of|something like|or something|i guess|probably|might|perhaps|or whatever|"
                  r"i think|could|some sort)\b", re.I)
STAGES = ("rambled", "planned", "built", "merged", "reachable", "measured")
STALL_DAYS = 7


def words(text: str) -> set[str]:
    """Content words, crudely stemmed so "rebuilding" meets "rebuilds"."""
    return {re.sub(r"(ing|ed|es|s)$", "", w) or w for w in re.findall(r"[a-z][a-z0-9']+", text.lower()) if w not in STOP}


def close(a: str, b: str, need: int = 3) -> bool:
    x, y = words(a), words(b)
    return len(x & y) >= min(need, len(x), len(y)) and len(x & y) >= 2


def echo(a: str, b: str) -> bool:
    """The same wish said again: the shared words are at least half of the shorter quote (and 3 or more). Stricter than
    close(): two long quotes sharing "make", "sure" and "first" are not one wish, and Distill is told Max said it there."""
    x, y = words(a), words(b)
    return len(x & y) >= max(3, (min(len(x), len(y)) + 1) // 2)


# ------------------------------------------------------------------ heat: where the conviction is


def heat(text: str) -> list[dict]:
    """Each clause marked pain, hot, plain or tentative. A word said in two clauses warms both: repetition is salience."""
    clauses = [c.strip() for c in re.split(r"(?<=[.!?;])\s+|\s+but\s+|\s+-\s+|\n+", text) if len(c.strip()) > 3]
    seen = {}
    for c in clauses:
        for w in words(c):
            seen[w] = seen.get(w, 0) + 1
    out = []
    for c in clauses:
        hot = len(HOT.findall(c)) + len(watch_mood.SHOUT.findall(c)) + sum(seen[w] > 1 for w in words(c)) // 2
        cool = len(COOL.findall(c))
        pain = bool(PAIN.search(c) or watch_mood.SIGNS.search(c))
        mark = "pain" if pain else "hot" if hot > cool else "tentative" if cool > hot else "plain"
        out.append({"clause": c, "mark": mark})
    return out


def heat_score(text: str) -> int:
    return sum({"pain": 2, "hot": 2, "plain": 0, "tentative": -1}[h["mark"]] for h in heat(text))


# ------------------------------------------------------------------ well: wishes already said


def answerers() -> dict[str, dict]:
    """Everything that could already answer a wish, as {name: {"what": ...}}: pieces, presets and recipes."""
    out = {f"loadout/{p}": r for p, r in lookGHM.piece_rows().items()}
    for name, preset in presetGHM.presets().items():
        out[f"preset {name}"] = {"what": f"{name} " + str(preset.get("for", ""))}
    for name, r in lookGHM.recipes().items():
        out[f"recipe {name}"] = {"what": f"{r['title']} {r['use']}"}
    return out


def _said_on(path: Path) -> str:
    found = re.search(r"(20\d\d-\d\d-\d\d)", str(path))
    return found.group(1) if found else ""


def well(root: Path = GM, pieces: dict | None = None, ledger: list | None = None, mapped: list | None = None) -> list[dict]:
    """Quoted wishes, merged when they echo each other, ranked: echoed, felt, not yet answered, first. An ask in
    ASKED.md (the demand map) is known exactly: its kind, whether it is answered, by what, and its gap. Only an ask
    not mapped yet falls back to a word match, shown as a guess."""
    files = []
    for src in SOURCES:
        p = root / src
        files += [p] if p.is_file() else sorted(p.rglob("*.md")) if p.is_dir() else []
    wishes: list[dict] = []
    for path in files:
        for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            long = TYPED.match(line)
            for q in QUOTE.findall(line) if not long else [x.strip() for x in re.split(r"(?<=[.!?])\s+", long.group(1))
                                                           if 20 <= len(x.strip()) <= 400 and FIRST_PERSON.search(x)]:
                if q.rstrip().endswith("?") or q.startswith(")") or not (WISH.search(q) or (SOFT_WISH.search(q) and FIRST_PERSON.search(q))):
                    continue
                where = {"file": str(path.relative_to(root)), "line": n, "date": _said_on(path)}
                twin = next((w for w in wishes if echo(w["text"], q)), None)
                if twin is None:
                    wishes.append({"text": q, "said": [where], "texts": [q]})
                    continue
                twin["texts"].append(q)
                if all(s["file"] != where["file"] for s in twin["said"]):
                    twin["said"].append(where)
    answers = answerers() if pieces is None else pieces
    mapped = lookGHM.asked() if mapped is None else mapped
    for w in wishes:
        said = {" ".join(t.split()) for t in w.pop("texts")}         # an echo that came first must not hide the mapped words
        ask = next((a for a in mapped if " ".join(a["quote"].split()) in said), None)
        if ask:
            w.update(mapped=True, kind=ask["kind"], answered=ask["answered"], answered_by="; ".join(ask["by"]), gap=ask["gap"],
                     where=ask.get("where", []))
        else:
            best = max(((len(words(w["text"]) & words(p + " " + r["what"])), p) for p, r in answers.items()), default=(0, ""))
            w.update(mapped=False, kind="", answered="guess" if best[0] >= 4 else "", answered_by=best[1] if best[0] >= 4 else "", gap="", where=[])
        w["forged"] = next((e["slug"] for e in ledger or [] if close(e.get("ramble", ""), w["text"])), "")
        w["echoes"], w["heat"] = len(w["said"]), heat_score(w["text"])
        open_ask = w["kind"] in ("", "wish") and w["answered"] in ("", "no", "partly", "guess")
        w["rank"] = (w["echoes"] * 3 + w["heat"] + 4 * (w["answered"] == "partly") - 6 * (w["answered"] == "guess")
                     - 20 * (not open_ask) - 9 * bool(w["forged"]))
    return sorted(wishes, key=lambda w: -w["rank"])


# ------------------------------------------------------------------ life: what the market did with it


def _git(root: Path, *args) -> str:
    run = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return run.stdout if run.returncode == 0 else ""


def life(entry: dict, root: Path = GM, today: date | None = None, stacks_md: str | None = None) -> dict:
    """The furthest stage an idea reached, read from the repo now, and whether it has stalled."""
    reached = ["rambled"]
    if entry.get("stage") in ("plan", "build", "stranger", "refine"):
        reached.append("planned")
    branch = f"forge-{entry.get('slug', '')}"
    if entry.get("stage") in ("build", "stranger", "refine") or _git(root, "branch", "-a", "--list", f"*{branch}").strip():
        reached.append("built")
    files = entry.get("files") or []
    if files and all(subprocess.run(["git", "-C", str(root), "cat-file", "-e", f"HEAD:{f}"],
                                    capture_output=True).returncode == 0 for f in files):
        reached.append("merged")
        piece = (entry.get("piece") or "").strip("/")
        if piece and any(lookGHM.users(piece)):
            reached.append("reachable")
            text = stacks_md if stacks_md is not None else (root / "workshop" / "bench" / "STACKS.md").read_text(encoding="utf-8")
            if piece.rsplit("/", 1)[-1] in text:
                reached.append("measured")
    age = ((today or date.today()) - date.fromisoformat(entry["date"])).days if entry.get("date") else 0
    waiting = reached[-1] in ("rambled", "planned", "built")
    return {"reached": reached, "age": age, "stalled": waiting and age >= STALL_DAYS,
            "next": {"rambled": "plan it", "planned": "Max reviews the plan", "built": "read and merge the branch",
                     "merged": "put it in a stack", "reachable": "bench it", "measured": "done"}[reached[-1]]}


def lifeline(reached: list[str]) -> str:
    return " ".join(("●" if s in reached else "○") + s[:4] for s in STAGES)


# ------------------------------------------------------------------ lessons: what strangers keep sending back


def lessons(ledger: list[dict], least: int = 2) -> list[dict]:
    """Findings that came back in `least` or more runs, merged by shared words; most runs first."""
    groups: list[dict] = []
    for entry in ledger:
        for f in entry.get("findings") or []:
            if f.get("severity") == "taste":
                continue
            g = next((g for g in groups if close(g["problem"], f["problem"])), None)
            if g is None:
                groups.append({"problem": f["problem"], "by": {f.get("by", "")}, "runs": {entry.get("slug")}})
            else:
                g["by"].add(f.get("by", ""))
                g["runs"].add(entry.get("slug"))
    found = [{"problem": g["problem"], "by": sorted(g["by"]), "runs": len(g["runs"])} for g in groups if len(g["runs"]) >= least]
    return sorted(found, key=lambda g: -g["runs"])


def selftest() -> int:
    import tempfile
    bad = []
    marks = {h["clause"][:12]: h["mark"] for h in heat(
        "I need you to research the audience. Maybe some sort of 3D animation. I don't like that the glow follows my mouse.")}
    bad += [f"heat misread the video's own ramble: {marks}"] * (list(marks.values()) != ["hot", "tentative", "pain"])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "loadout" / "practices").mkdir(parents=True)
        (root / "loadout" / "practices" / "README.md").write_text('| x | "make sure we never lose our saved work again" |\n')
        hand = root / "workshop" / "vaults" / "perm handoffs"
        hand.mkdir(parents=True)
        (hand / "2026-11-30_a.md").write_text('Max: "okay make sure we don\'t lose any of our saved work"\nand "the sky is blue today"\n')
        (hand / "2026-11-24_b.md").write_text('He said "it would be cool if a glossary showed coined words"\n')
        (hand / "2026-12-01_c.md").write_text('"make sure you read the whole session first, after we have done everything, and never skip a step"\n')
        got = well(root, pieces={}, ledger=[], mapped=[])
        bad += [f"well did not merge the echoed wish first: {got}"] * (not got or got[0]["echoes"] != 2 or len(got) != 3)
        bad += ["well merged a different quote that shares only a few words"] * any(
            s["file"].endswith("_c.md") for s in got[0]["said"])
        bad += ["well kept a quote that wishes nothing"] * any("sky" in w["text"] for w in got)
        (root / "handoffs").mkdir()
        (root / "handoffs" / "2026-12-18_d.md").write_text('1. "' + "Some long story about the day. " * 14 +
                                                           'I want a tool that sorts my mail by colour. The end."\n')
        long = [w["text"] for w in well(root, pieces={}, ledger=[], mapped=[]) if w["said"][0]["file"].startswith("handoffs")]
        bad += [f"a wish inside a long typed message in handoffs/ was not drawn alone: {long}"] * (
            long != ["I want a tool that sorts my mail by colour."])
        (root / "handoffs" / "2026-12-18_d.md").unlink()
        forged = well(root, pieces={}, ledger=[{"slug": "s", "ramble": "make sure we never lose saved work"}], mapped=[])
        bad += ["a forged wish still ranks first"] * (forged[0]["forged"] == "s")
        (hand / "2026-11-25_c.md").write_text('"is this even a wish we should keep?"\n')
        bad += ["well kept a question as a wish"] * any(w["text"].endswith("?") for w in well(root, pieces={}, ledger=[], mapped=[]))
        ask = [{"quote": "it would be cool if a glossary showed coined words", "kind": "wish", "answered": "yes",
                "by": ["kits/guide/guide/guide.terms"], "gap": ""}]
        ranked = well(root, pieces={}, ledger=[], mapped=ask)
        bad += ["a wish ASKED.md says is answered did not sink below an open one"] * (ranked[-1]["answered"] != "yes")
    old = {"slug": "nothing-here", "stage": "plan", "date": "2026-01-01"}
    seen = life(old, today=date(2026, 12, 2))
    bad += [f"a plan left 11 months is not stalled at planned: {seen}"] * (seen["reached"][-1] != "planned" or not seen["stalled"])
    real = next(p for p in lookGHM.all_pieces() if any(lookGHM.users(p))          # in a commit: life() reads HEAD, and a merge
                and _git(GM, "ls-tree", "--name-only", "HEAD", f"loadout/{p}/install.py").strip())  # brings in pieces HEAD lacks
    install = f"loadout/{real}/install.py"
    run = life({"slug": "x", "stage": "refine", "date": str(date.today()), "files": [install], "piece": real}, stacks_md="")
    bad += [f"a real piece in a stack did not reach reachable: {run}"] * (run["reached"][-1] != "reachable")
    runs = [{"slug": "a", "findings": [{"problem": "the README row for the new piece is missing", "severity": "should", "by": "newcomer"}]},
            {"slug": "b", "findings": [{"problem": "no README row names the piece", "severity": "blocks", "by": "future"},
                                       {"problem": "colour is dull", "severity": "taste", "by": "plain"}]}]
    got = lessons(runs)
    bad += [f"lessons missed a finding seen in two runs: {got}"] * (len(got) != 1 or got[0]["runs"] != 2)
    return bad
