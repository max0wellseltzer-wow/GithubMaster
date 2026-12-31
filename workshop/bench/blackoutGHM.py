"""blackoutGHM: switch some pieces off in a throwaway copy, run every selftest, and see who notices.

    python -B workshop/bench/blackoutGHM.py --run               this week's pieces; prints the report, writes nothing
    python -B workshop/bench/blackoutGHM.py --run --week 2026-W52   the same for any week: a week always means the same draw
    python -B workshop/bench/blackoutGHM.py --run --pieces a.b,c.d  these pieces and no draw
    python -B workshop/bench/blackoutGHM.py --run --write [--out F] new scars go to config/scars.d/, the report to F
    python -B workshop/bench/blackoutGHM.py [--draw]            only who would go dark, and why
    python -B workshop/bench/blackoutGHM.py --selftest

It runs by itself every Monday on GitHub's machines (.github/workflows/blackout.yml): no model, no tokens, nobody asked.
Who goes dark: every piece is dealt to one of WEEKS weeks by a hash of its name and the half-year (the seed, printed), so each
goes dark once in a half-year and nothing has to be remembered between runs. Pieces added or changed in the last DAYS days
go first, up to RECENT: what was just built is asked at once who needs it.
Dark means asleep, not deleted: each script of the piece answers nothing, and its installer still runs, so stacks and presets
that name it still go together. (Where only an installer is left, or it cannot do without its script, it installs nothing.) Then
    BROKE    a selftest of something else fails, and fails again with that one piece dark alone. A scar (scarsGHM): `edit:`
             when the broken side names the piece nowhere in its code, else `link:`
    ALONE    it is the only piece that stops one of the past mistakes in incidents.txt (antibodies.py)
    HELD     nothing failed, but a preset in use, a moment, a hook or another piece's code uses it
    ASLEEP   nothing failed, and at most a stack holds it, which somebody has to pick by hand: repair it, give it a moment,
             or cut it. donorsGHM says what it alone holds
News = a scar not on file, or an ASLEEP piece. No news: one line, exit 0, and the workflow says nothing to anyone.
Never on a live workspace: the copy is a clone in the temp folder with no remote and no hooks, removed at the end. Its limit:
it sees only what some selftest looks at, so HELD is not "safe to break". About 8 minutes on 4 CPUs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from queue import Queue

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "workshop" / "research" / "2026-12-23_strange-wave")]
import retireGHM  # noqa: E402
import scarsGHM  # noqa: E402

WEEKS, DAYS, RECENT = 26, 8, 6
# Where being named is being used. Not the workshop, whose tables list every piece (panelGHM's), nor a preset that was only
# ever an experiment: counting such mentions, all 21 pieces of the first blackout looked used
WIRED = ("loadout", ".claude", "install", "cloud-environment")
TALK = re.compile(r"^loadout/presets/(?!use/|experiments/keel/keel\.json|[^/]+\.py$)|/(archive|evals|node_modules)/|/(renames|hear)\.txt$|\.d/|plugin\.json$")
# imported by its own installer or by another piece, every name in it is there and does nothing
ASLEEP = ('"""dark: switched off by blackoutGHM."""\nimport sys\n\n\ndef __getattr__(name):\n    if name.startswith("__"):\n        raise AttributeError(name)\n'
          '    return lambda *_, **__: None\n\n\nif __name__ == "__main__":\n    sys.exit(0)\n')
NOTHING = ('"""dark: switched off by blackoutGHM."""\nimport sys\n\n\ndef install(*_, **__):\n    return None\n\n\nif __name__ == "__main__":\n    sys.exit(0)\n')
ALL = ("import json, sys; sys.dont_write_bytecode = True; sys.path.insert(0, 'workshop/bench'); import benchGHM; "
       "got = benchGHM.selftests(); open(sys.argv[1], 'w', encoding='utf-8').write(json.dumps(got))")


def pieces(repo=ROOT) -> dict[str, str]:
    """{short name: folder} of every living piece."""
    return {p.parent.name: p.parent.relative_to(repo).as_posix() for p in sorted((Path(repo) / "loadout").rglob("install.py"))
            if "." in p.parent.name and not {"evals", "archive"} & set(p.parts)}


def week_of(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def draw(names, week: str, fresh=()) -> tuple[str, list[str]]:
    """(the seed, who goes dark that week)."""
    year, number = int(week[:4]), int(week[6:])
    seed, slot = f"{year}-{'A' if number <= WEEKS else 'B'}", (number - 1) % WEEKS
    dealt = [n for n in sorted(names) if int(hashlib.sha256(f"{seed}:{n}".encode()).hexdigest(), 16) % WEEKS == slot]
    first = sorted((n for n in fresh if n in names), key=lambda n: hashlib.sha256(f"{week}:{n}".encode()).hexdigest())[:RECENT]
    return seed, list(dict.fromkeys([*first, *dealt]))


def fresh_pieces(repo, homes: dict[str, str]) -> list[str]:
    """Pieces a commit of the last DAYS days touched."""
    paths = set(scarsGHM.git(repo, "log", f"--since={DAYS} days ago", "--no-merges", "--name-only", "--format=").splitlines())
    units = {scarsGHM.unit(p) for p in paths}
    return [name for name, home in homes.items() if home in units]


def darken(copy: Path, home: str, hollow: bool = False) -> None:
    scripts = [p for p in (copy / home).rglob("*.py") if p.name != "install.py" and "evals" not in p.parts]
    for path in scripts:
        path.write_text(ASLEEP, encoding="utf-8", newline="\n")
    if hollow or not scripts:
        (copy / home / "install.py").write_text(NOTHING, encoding="utf-8", newline="\n")


def installs(copy: Path, home: str) -> bool:
    """Whether the piece's installer gets through in an empty repo."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True, capture_output=True)
        return subprocess.run([sys.executable, "-B", str(copy / home / "install.py"), tmp], cwd=tmp, capture_output=True, stdin=subprocess.DEVNULL, timeout=120).returncode == 0


def commit(copy: Path) -> None:
    for args in (("add", "-A"), ("commit", "-qm", "dark", "--allow-empty")):
        subprocess.run(["git", "-C", str(copy), *args], check=True, capture_output=True)


def every(copy: Path) -> dict[str, bool]:
    """Every selftest the gate runs, in that copy."""
    out = copy.parent / f"{copy.name}.json"
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR" and not k.startswith("GIT_")}
    done = subprocess.run([sys.executable, "-B", "-c", ALL, str(out)], cwd=copy, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not out.is_file():
        raise SystemExit("the selftests did not run in the copy: " + scarsGHM.last_words(done.stderr))
    return dict(json.loads(out.read_text(encoding="utf-8")))


def alone(repo, head: str, homes: dict[str, str], hollow: set, tests: list[str], tmp: Path, jobs: int) -> tuple[dict, list[str]]:
    """({(dark piece, script): its last words} for each piece that breaks a test all by itself, the tests no single one breaks)."""
    copies: Queue = Queue()
    for n in range(jobs):
        copies.put(scarsGHM.clone(repo, tmp / f"alone{n}", head))

    def tried(ask):
        name, script = ask
        copy = copies.get()
        try:
            if name:
                darken(copy, homes[name], name in hollow)
            ok, said = scarsGHM.passes(copy, script, 300)
            return ask, None if ok else scarsGHM.last_words(said)
        finally:
            subprocess.run(["git", "-C", str(copy), "reset", "-q", "--hard", head], capture_output=True)
            subprocess.run(["git", "-C", str(copy), "clean", "-fdq"], capture_output=True)
            copies.put(copy)
    scripts = {t: scarsGHM.selftest_script(repo, t) for t in tests}
    with ThreadPoolExecutor(jobs) as pool:
        lit = dict(pool.map(tried, [("", s) for s in scripts.values()]))
        steady = [s for (_, s), why in lit.items() if why is None]                 # red with nothing dark: not the dark's doing
        found = {ask: why for ask, why in pool.map(tried, [(n, s) for s in steady for n in homes]) if why is not None}
    blamed = {s for _, s in found}
    return found, [t for t, s in scripts.items() if s not in blamed and s in steady]


def users(repo, homes: dict[str, str]) -> dict[str, list[str]]:
    """{piece: where code outside it names it or a script of its own}: stacks, presets, moments, hooks, other pieces."""
    wanted = {name: re.compile(rf"(?<![\w.+-])(?:{'|'.join(map(re.escape, [name, *(p.name for p in (Path(repo) / home).glob('*.py') if p.name != 'install.py')]))})(?![\w+-]|\.\w)")
              for name, home in homes.items()}
    out: dict[str, list[str]] = {name: [] for name in homes}
    kinds = {".py", ".json", ".jsonl", ".txt", ".sh", ".ps1", ".js"}
    for top in WIRED:
        for path in sorted((Path(repo) / top).rglob("*")):
            rel = path.relative_to(repo).as_posix()
            if path.suffix not in kinds or TALK.search(rel) or not path.is_file():
                continue
            text = retireGHM.idle_code(path, path.read_text(encoding="utf-8", errors="ignore"))
            for name, words in wanted.items():
                if not rel.startswith(homes[name] + "/") and words.search(text):
                    out[name].append(rel)
    return out


def sole_stops(copy: Path, names) -> dict[str, list[str]]:
    """{piece: the past mistakes that only it stops}, asked of every guard in the copy."""
    done = subprocess.run([sys.executable, "-B", "workshop/research/2026-12-23_strange-wave/antibodies.py", "--json"], cwd=copy, capture_output=True, text=True, encoding="utf-8")
    try:
        stops = json.loads(done.stdout)["stops"]
    except (ValueError, KeyError):
        return {}
    return {n: got for n in names if (got := [what for what, by in stops.items() if by == [n]])}


def blackout(repo, names: list[str], jobs: int = 4) -> dict:
    homes = {n: h for n, h in pieces(repo).items() if n in names}
    head = scarsGHM.git(repo, "rev-parse", "HEAD")
    with tempfile.TemporaryDirectory(prefix="ghm-blackout-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp).resolve()
        lit = every(scarsGHM.clone(repo, tmp / "lit", head))
        dark = scarsGHM.clone(repo, tmp / "dark", head)
        for home in homes.values():
            darken(dark, home)
        # an installer that dies for want of its own script would be a fault of the switch, told as a scar (2 of the first 3 were)
        hollow = {n for n, home in homes.items() if not installs(dark, home) and installs(tmp / "lit", home)}
        for n in hollow:
            darken(dark, homes[n], True)
        commit(dark)
        got = every(dark)
        own = lambda test: any(f"loadout/{test}".startswith(h + "/") for h in homes.values())  # noqa: E731
        fell = [t for t, ok in got.items() if not ok and lit.get(t) and not own(t)]
        found, together = alone(repo, head, homes, hollow, fell, tmp, jobs)
        stops = sole_stops(tmp / "lit", homes)
    held = users(repo, homes)
    broke = [{"piece": n, "home": homes[n], "broke": s, "what": why, "hidden": not scarsGHM.named(repo, s, homes[n])} for (n, s), why in found.items()]
    kind = {n: "BROKE" if any(b["piece"] == n for b in broke) else "ALONE" if n in stops else "HELD" if any(not u.startswith("loadout/stacks/") for u in held[n]) else "ASLEEP" for n in homes}
    return {"head": head, "ran": len(lit), "red": [t for t, ok in lit.items() if not ok], "broke": broke, "together": together, "stops": stops, "held": held, "kind": kind}


def news(repo, got: dict) -> tuple[list[dict], list[str]]:
    """(the scars not on file, the pieces asleep)."""
    known = {(s["touched"].removesuffix("/*"), s["broke"]) for s in scarsGHM.scars(repo)}
    return [b for b in got["broke"] if (b["home"], b["broke"]) not in known], [n for n, k in got["kind"].items() if k == "ASLEEP"]


def holds(name: str) -> str:
    """What a piece alone holds, in one clause: the donor check's word on it."""
    try:
        import donorsGHM
        return donorsGHM.in_short(name)
    except (ImportError, SystemExit):
        return ""


def report(repo, week: str, seed: str, got: dict) -> str:
    scars, asleep = news(repo, got)
    if not scars and not asleep:
        return f"blackout {week}: {len(got['kind'])} pieces dark, no news"
    kinds = {k: sum(v == k for v in got["kind"].values()) for k in ("BROKE", "ALONE", "HELD", "ASLEEP")}
    out = [f"Blackout {week} (seed {seed}, commit {got['head'][:9]}): {len(got['kind'])} pieces dark, {got['ran']} selftests run twice.",
           "", ", ".join(f"{n} {k}" for k, n in kinds.items()) + ".", ""]
    if scars:
        out += ["**New scars** (piece switched off -> what broke):", ""]
        out += [f"- `{b['piece']}` -> `{b['broke']}`{', a hidden link' if b['hidden'] else ''}: {b['what']}" for b in scars] + [""]
    if asleep:
        out += ["**Nobody missed these**, and nothing wakes them. Repair, give a moment, or cut:", ""]
        stacks = {n: ", ".join(Path(u).stem for u in got["held"][n]) for n in asleep}
        out += [f"- `{n}` ({'only in the stack ' + stacks[n] if stacks[n] else 'in no stack'}){holds(n)}" for n in asleep] + [""]
    if got["stops"]:
        out += ["**The only stop** for a past mistake, never cut: " + ", ".join(f"`{n}` ({len(w)})" for n, w in got["stops"].items()), ""]
    if got["together"]:
        out += ["Fell only with several dark at once: " + ", ".join(f"`{t}`" for t in got["together"]), ""]
    if got["red"]:
        out += ["Red before anything went dark, so not asked: " + ", ".join(f"`{t}`" for t in got["red"]), ""]
    out += ["Dark this time: " + ", ".join(f"{n} {k}" for n, k in got["kind"].items()),
            f"Again: `python -B workshop/bench/blackoutGHM.py --run --pieces {','.join(got['kind'])}`"]
    return "\n".join(out)


def selftest() -> int:
    bad = []
    names = [f"k{i}.x" for i in range(300)]
    weeks = [draw(names, f"2027-W{w:02d}")[1] for w in range(1, 27)]
    bad += ["a half-year does not take each piece once"] * (sorted(n for w in weeks for n in w) != sorted(names))
    bad += ["the same week drew twice differently"] * (draw(names, "2027-W03") != draw(list(reversed(names)), "2027-W03"))
    bad += ["the next half-year has the same draw"] * (draw(names, "2027-W01")[1] == draw(names, "2027-W27")[1])
    bad += ["what is new does not go first, or without end"] * (draw(names, "2027-W01", names[:20])[1][:RECENT] != [n for n in draw(names, "2027-W01", names[:20])[1] if n in names[:20]][:RECENT])
    bad += ["week 53 has no draw"] * (not isinstance(draw(names, "2026-W53")[1], list))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"

        def put(rel, text):
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text, encoding="utf-8", newline="\n")
        test = "import sys\ndef selftest(): return {}\nif __name__ == '__main__': sys.exit(selftest())\n"
        for piece, script in (("a.words", "words = 3\n"), ("b.idle", "x = 1\n"), ("d.used", "y = 1\n"), ("f.stack", "y = 2\n"),
                              ("c.reader", "import sys\nfrom pathlib import Path\ndef selftest():\n    ok = any('words = 3' in p.read_text() for p in Path(__file__).parents[1].rglob('a*/*.py'))\n"
                               "    print('fine' if ok else 'the words are gone')\n    return not ok\nif __name__ == '__main__': sys.exit(selftest())\n")):
            put(f"loadout/kits/k/{piece}/{piece[2:]}.py", script)
            put(f"loadout/kits/k/{piece}/install.py", "def install(repo): pass\n")
        put("loadout/kits/k/e.only/install.py", "def install(repo): raise SystemExit('ran')\n")
        put("loadout/stacks/s.txt", "k/d.used\nk/f.stack\n")
        put("loadout/presets/use/p.json", '{"pieces": ["k/d.used"]}\n')
        put("loadout/presets/experiments/old/q.json", '{"pieces": ["k/b.idle"]}\n')
        put("loadout/bad.py", test.format(1))
        put("workshop/bench/benchGHM.py", "import subprocess, sys\nfrom pathlib import Path\ndef selftests():\n    return [(p.relative_to('loadout').as_posix(), not subprocess.run([sys.executable, '-B', str(p)]).returncode)\n"
            "            for p in sorted(Path('loadout').rglob('*.py')) if 'def selftest(' in p.read_text()]\n")
        put("config/scars.d/.gitkeep", "")
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        for args in (("config", "user.name", "t"), ("config", "user.email", "t@example.invalid"), ("config", "core.autocrlf", "false"), ("config", "core.safecrlf", "false"), ("config", "commit.gpgsign", "false"),
                     ("config", "core.hooksPath", os.devnull), ("add", "-A"), ("commit", "-qm", "one")):
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
        got = blackout(repo, ["a.words", "b.idle", "d.used", "e.only", "f.stack"], jobs=2)
        bad += [f"wrong kinds: {got['kind']}"] * (got["kind"] != {"a.words": "BROKE", "b.idle": "ASLEEP", "d.used": "HELD", "e.only": "ASLEEP", "f.stack": "ASLEEP"})
        bad += [f"wrong scar: {got['broke']}"] * ([(b["piece"], b["broke"], b["what"], b["hidden"]) for b in got["broke"]] != [("a.words", "loadout/kits/k/c.reader/reader.py", "the words are gone", True)])
        bad += ["a test red in the light was blamed on the dark"] * (got["red"] != ["bad.py"] or bool(got["together"]))
        bad += ["the real folder was touched"] * bool(scarsGHM.git(repo, "status", "--porcelain"))
        bad += ["news not told"] * ("the words are gone" not in report(repo, "2027-W01", "s", got) or "`b.idle` (in no stack)" not in report(repo, "2027-W01", "s", got) or "`f.stack` (only in the stack s)" not in report(repo, "2027-W01", "s", got))
        for b in got["broke"]:
            scarsGHM.add(repo, b["home"], b["broke"], b["what"], "p", "blackout", b["hidden"])
        got["kind"] = {k: v for k, v in got["kind"].items() if v != "ASLEEP"}
        bad += ["an old scar was told as news"] * (not report(repo, "2027-W01", "s", got).endswith("no news"))
        put("loadout/kits/k/a.words/install.py", "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).parent))\nimport words\nif __name__ == '__main__': sys.exit(words.COUNT + 1 > 9)\n")
        darken(repo, "loadout/kits/k/a.words")
        bad += ["an installer that cannot do without its script was not seen"] * installs(repo, "loadout/kits/k/a.words")
        darken(repo, "loadout/kits/k/a.words", True)
        bad += ["a hollow piece does not install"] * (not installs(repo, "loadout/kits/k/a.words"))
        darken(repo, "loadout/kits/k/e.only")
        bad += ["an installer-only piece still installs"] * ("raise" in (repo / "loadout/kits/k/e.only/install.py").read_text(encoding="utf-8"))
    print("\n".join("  " + b for b in bad) + "\nBLACKOUT FAILED" if bad else "BLACKOUT OK")
    return 1 if bad else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")       # bare, it only says who is next: a run takes all processors for minutes
    ap.add_argument("--week", default=week_of(date.today()))
    ap.add_argument("--pieces", default="")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--draw", action="store_true")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not re.fullmatch(r"\d{4}-W(0[1-9]|[1-4]\d|5[0-3])", a.week):
        ap.error("--week is like 2026-W52")
    homes = pieces()
    seed, names = draw(homes, a.week, fresh_pieces(ROOT, homes))
    if a.pieces:
        seed, names = "by name", [n.strip() for n in a.pieces.split(",") if n.strip()]
        if lost := [n for n in names if n not in homes]:
            ap.error("no such piece: " + ", ".join(lost))
    if a.draw or not a.run:
        print(f"{a.week}, seed {seed}: " + ", ".join(names) + ("" if a.draw else "\nSwitch them off in a copy and look, about 8 minutes: --run"))
        return 0
    started = time.monotonic()
    got = blackout(ROOT, names, a.jobs)
    text = report(ROOT, a.week, seed, got)
    scars, asleep = news(ROOT, got)
    if a.write:
        for b in scars:
            scarsGHM.add(ROOT, b["home"], b["broke"], b["what"], f"python -B workshop/bench/blackoutGHM.py --run --pieces {b['piece']}", "blackout", b["hidden"])
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"news={'yes' if scars or asleep else 'no'}\nscars={len(scars)}\nasleep={len(asleep)}\nweek={a.week}\n")
    print(text)
    print(f"({time.monotonic() - started:.0f} s, no model, no tokens)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
