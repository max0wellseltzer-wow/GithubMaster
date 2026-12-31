"""breedGHM.py: the pipeline from bred cards to built pieces, as commands. Turns a wave of cards into batches and a
builder brief, proves what the builders made, and shows which crosses are bred already and which are not.

    python -B workshop/build/breedGHM.py todo [--family F]          every card with no piece yet: its folder, or ? (new family)
    python -B workshop/build/breedGHM.py batch [--size 10] [--out DIR] [--family F]
                                                                     writes batch_NN.txt, BRIEF.md and PROMPTS.md (one
                                                                     prompt a builder) to DIR (default .git/breed/)
    python -B workshop/build/breedGHM.py check [--since REF]         every piece added since REF (default origin/master)
                                                                     and not yet committed: no TODO, selftest OK, installs
                                                                     with only <repo>, names its card, has no twin, no merge() or kit() of its own
    python -B workshop/build/breedGHM.py crosses [--suggest N]       parents crossed most, and N untried crosses of two
                                                                     pieces in one group, from two families
    python -B workshop/build/breedGHM.py --selftest

Why it exists: on 2026-11-30 one session bred 280 cards and built 120 of them as pieces by hand: a shell loop found
the unbuilt cards, batches were cut by hand, a builder brief was written from scratch, and every builder's work was
checked by a dozen commands (recipe waves-of-cards.md says what; this does it). Each step was a place a session
lost time or made the same mistake twice (a TODO left in a docstring, an install.py that needed a second argument,
a card name that a folder already had). Partner of makeGHM.py (makes one piece) and lookGHM.py (reads).
Cost to a session: 0 bytes at start, no hooks. Writes only under --out (never a tracked file). Not measured.
"""

from __future__ import annotations

import datetime
import itertools
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
CARDS = GM / "workshop" / "vaults" / "wayfinder" / "first-whole-preset" / "cards"
TEMPLATES = HERE / "templates"
HEAD = re.compile(r"^### (\d{3}) `([a-z0-9]+)\.([a-z0-9_-]+)`")
CULL_ROW = re.compile(r"^\| `([a-z0-9]+\.[a-z0-9_-]+)` \| ([^|]+)\|")
PARENTS = re.compile(r"`?([a-z0-9][a-z0-9_.-]*)`? x `?([a-z0-9][a-z0-9_.-]*)`?")
NOT_PIECES = {"presets", "stacks"}
OPT_OUT = "breedGHM: TODO is this piece's subject"   # a piece about TODO lines (lift.todo) says so in a comment


# ------------------------------------------------------------------ reading cards and pieces


def cards(folder: Path = CARDS) -> list[dict]:
    """Every card: number, family, name, its wave file, its two parents (if bred) and its lines."""
    out = []
    for wave in sorted(folder.glob("wave-*.md")):
        card = None
        for line in wave.read_text(encoding="utf-8").splitlines():
            head = HEAD.match(line)
            if head:
                card = {"num": head[1], "family": head[2], "name": f"{head[2]}.{head[3]}", "wave": wave.name,
                        "parents": (), "lines": [line]}
                out.append(card)
            elif line.startswith("#"):
                card = None
            elif card is not None:
                card["lines"].append(line)
                bred = PARENTS.search(line) if line.startswith("- bred:") else None
                card["parents"] = (bred[1], bred[2]) if bred else card["parents"]
    return out


def culled(folder: Path = CARDS) -> list[tuple[str, tuple]]:
    """Every row of every cull table: the candidate's name and its two parents."""
    rows = []
    for wave in sorted(folder.glob("wave-*.md")):
        for line in wave.read_text(encoding="utf-8").splitlines():
            row = CULL_ROW.match(line)
            pair = PARENTS.search(row[2]) if row else None
            rows += [(row[1], (pair[1], pair[2]) if pair else ())] if row else []
    return rows


def pieces(loadout: Path) -> dict[str, str]:
    """Every piece folder (`<family>.<name>/install.py`) under loadout/: name -> path relative to loadout/."""
    found = {}
    for install in loadout.rglob("install.py"):
        rel = install.parent.relative_to(loadout)
        if rel.parts[0] not in NOT_PIECES and "." in rel.name:
            found[rel.name] = rel.as_posix()
    return found


def families(found: dict[str, str]) -> dict[str, str]:
    """family -> the folder its pieces live in, read from the pieces themselves (the most common one wins)."""
    seen: dict[str, Counter] = {}
    for name, rel in found.items():
        seen.setdefault(name.split(".")[0], Counter())[rel.rsplit("/", 1)[0]] += 1
    return {family: counts.most_common(1)[0][0] for family, counts in seen.items()}


def where(card: dict, found: dict[str, str], fams: dict[str, str]) -> str:
    """The card's folder under loadout/: the piece if built, its family's folder if the family exists, else ?."""
    if card["name"] in found:
        return found[card["name"]]
    return f"{fams[card['family']]}/{card['name']}" if card["family"] in fams else "?"


def unbuilt(loadout: Path, folder: Path = CARDS, family: str | None = None) -> list[dict]:
    found = pieces(loadout)
    fams = families(found)
    out = []
    for card in cards(folder):
        if card["name"] not in found and family in (None, card["family"]):
            out.append({**card, "folder": where(card, found, fams)})
    return out


# ------------------------------------------------------------------ commands


def todo(loadout: Path, folder: Path = CARDS, family: str | None = None) -> int:
    rest = unbuilt(loadout, folder, family)
    for card in rest:
        print(f"{card['num']} {card['name']} {card['wave']} -> {card['folder']}")
    new = sorted({card["family"] for card in rest if card["folder"] == "?"})
    print(f"{len(rest)} card(s) with no piece; {len(cards(folder))} cards in all."
          + (f" New families ({len(new)}): {', '.join(new)}." if new else ""))
    return 0


def batch(loadout: Path, out: Path, size: int = 10, folder: Path = CARDS, family: str | None = None,
          base: str = "origin/master") -> int:
    rest = unbuilt(loadout, folder, family)
    if not rest:
        print("no card is left to build")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    stale = sorted(out.glob("batch_*.txt"))
    if stale:
        raise SystemExit(f"REFUSED: {out} already holds {len(stale)} batch file(s). Build them, or delete the folder, first.")
    fams = families(pieces(loadout))
    table = "\n".join(f"  - {family}: loadout/{rel}/" for family, rel in sorted(fams.items()))
    text = (TEMPLATES / "builder.md.tmpl").read_text(encoding="utf-8")
    for key, value in {"SIZE": str(size), "DATE": datetime.date.today().isoformat(), "FAMILIES": table,
                       "CARDS": CARDS.relative_to(GM).as_posix(), "BASE": base}.items():
        text = text.replace("{{" + key + "}}", value)
    (out / "BRIEF.md").write_text(text, encoding="utf-8", newline="\n")
    prompts = []
    for n, start in enumerate(range(0, len(rest), size)):
        part = rest[start:start + size]
        name = out / f"batch_{n:02d}.txt"
        name.write_text("".join(f"{c['num']} {c['name']} {c['wave']} -> {c['folder']}\n" for c in part),
                        encoding="utf-8", newline="\n")
        prompts.append(f"## batch {n:02d}: cards {part[0]['num']}-{part[-1]['num']}\n\nRead {out / 'BRIEF.md'} "
                       f"whole, then build the cards in {name}. Your worktree: <give one>.\n")
    (out / "PROMPTS.md").write_text("\n".join(prompts), encoding="utf-8", newline="\n")
    print(f"{len(rest)} card(s) in {len(prompts)} batch(es) of up to {size}: {out}/batch_00.txt .. batch_{len(prompts) - 1:02d}.txt; "
          f"brief {out / 'BRIEF.md'}; one prompt a builder in {out / 'PROMPTS.md'}")
    return 0


def git(top: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=top, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout if done.returncode == 0 else ""


def new_pieces(top: Path, since: str) -> list[Path]:
    """Piece folders whose install.py was added since `since`, committed or not."""
    added = git(top, "diff", "--name-only", "--diff-filter=A", f"{since}...HEAD").split()
    added += git(top, "ls-files", "--others", "--exclude-standard").split()
    added += git(top, "diff", "--name-only", "--diff-filter=A", "--cached").split()
    folders = {top / Path(p).parent for p in added if p.startswith("loadout/") and p.endswith("/install.py")}
    return sorted(f for f in folders if "." in f.name and f.parts[-2] not in NOT_PIECES)


def proof(piece: Path, card_nums: dict[str, str]) -> list[str]:
    """What is wrong with one new piece; [] when nothing is."""
    bad = []
    todo_lines = [f"{p.name}:{i}" for p in sorted(piece.glob("*.py"))
                  for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1) if "TODO" in line]
    subject = any(OPT_OUT in p.read_text(encoding="utf-8", errors="replace") for p in piece.glob("*.py"))
    bad += [f"TODO left at {', '.join(todo_lines[:3])}"] if todo_lines and not subject else []
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}   # as benchGHM --selftests runs them
    texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in sorted(piece.glob("*.py"))}
    tests = [p for p, text in texts.items() if "def selftest(" in text]
    bad += ["no selftest(): nothing proves it"] * (not tests)
    for test in tests:
        try:
            ran = subprocess.run([sys.executable, "-B", test.name, "--selftest"], cwd=piece, capture_output=True,
                                 text=True, encoding="utf-8", errors="replace", timeout=180, env=env)
            tail = (ran.stdout + ran.stderr).strip().splitlines()[-1:] or ["no output"]
            bad += [f"{test.name} --selftest failed: {tail[0][:160]}"] if ran.returncode else []
        except subprocess.TimeoutExpired:
            bad.append(f"{test.name} --selftest ran past 180 s")
    with tempfile.TemporaryDirectory() as repo:
        subprocess.run(["git", "init", "-q", repo], capture_output=True)
        ran = subprocess.run([sys.executable, "-B", str(piece / "install.py"), repo], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=180, env=env)
        said = (ran.stdout + ran.stderr).strip()
        refused = "REFUSED" in said or "needs" in said.lower()
        bad += [f"install with only <repo> failed: {said.splitlines()[-1][:160] if said else 'no output'}"] * (
            ran.returncode != 0 and not refused)
    num = card_nums.get(piece.name)
    said = "\n".join(texts.values())
    bad += [f"no file of it names card {num}"] * bool(num and not re.search(rf"\b[Cc]ards? {int(num):03d}\b|\b[Cc]ards? {int(num)}\b", said))
    return bad


def dupes(top: Path, folders: list[Path]) -> list[str]:
    """The gate's dupes check, cut to its lines that name a new piece: a builder sees a twin before the commit does."""
    tool = top / "loadout" / "checks" / "dupes" / "dupes.clones" / "dupes_check.py"
    if not tool.is_file() or not folders:
        return []
    ran = subprocess.run([sys.executable, "-S", "-B", str(tool), "--all"], cwd=top, capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    names = [f.relative_to(top).as_posix() for f in folders]
    return [line.strip() for line in ran.stdout.splitlines() if any(name in line for name in names)]


LEADERS = ("merge", "kit")   # index.defs' selftest needs these two to lead settings_merge.py's references


def shadows(top: Path, folders: list[Path]) -> list[str]:
    """A new piece that defines merge() or kit(): it splits settings_merge's references, and index.defs' selftest
    (merge and kit lead settings_merge.py) fails in the gate. Seen with lab.lex and index.merge. Other shared names
    (check, load, report) are common and harmless, so only these two are refused."""
    shared = set(LEADERS)
    out = []
    for piece in folders:
        for py in sorted(piece.glob("*.py")):
            for name in re.findall(r"^def (\w+)\(", py.read_text(encoding="utf-8", errors="replace"), re.M):
                if name in shared and name not in ("install", "selftest", "main"):
                    out.append(f"{py.relative_to(top).as_posix()} defines {name}(), which settings_merge's ranking needs to itself: rename it")
    return out


def check(top: Path, since: str = "origin/master") -> int:
    folders = new_pieces(top, since)
    card_nums = {c["name"]: c["num"] for c in cards(top / CARDS.relative_to(GM))} if (top / CARDS.relative_to(GM)).is_dir() else {}
    failed = 0
    for piece in folders:
        bad = proof(piece, card_nums)
        failed += bool(bad)
        rel = piece.relative_to(top).as_posix()
        print(f"OK      {rel}" if not bad else f"FAILED  {rel}\n" + "".join(f"          {b}\n" for b in bad), end="\n" if not bad else "")
    extra = [f"twin    {line}" for line in dupes(top, folders)] + [f"shadow  {line}" for line in shadows(top, folders)]
    for line in extra:
        print(f"FAILED  {line}")
    print(f"{len(folders)} new piece(s) since {since}: {len(folders) - failed} OK, {failed} FAILED"
          + (f"; {len(extra)} twin or shadow line(s) naming them (the gate refuses a commit with one)" if extra else "")
          + (". Then: python -B workshop/bench/benchGHM.py --map, and commit (the gate runs)." if folders and not failed and not extra else ""))
    return 1 if failed or extra else 0


def crosses(loadout: Path, folder: Path = CARDS, suggest: int = 0) -> int:
    tried = {frozenset(c["parents"]) for c in cards(folder) if c["parents"]}
    tried |= {frozenset(p) for _, p in culled(folder) if p}
    uses = Counter(name for pair in tried for name in pair)
    print(f"{len(tried)} crosses bred or culled so far. Parents used most: "
          + ", ".join(f"{name} ({n})" for name, n in uses.most_common(8)))
    if suggest:
        found = pieces(loadout)
        group = {name: rel.split("/")[1] if rel.startswith("kits/") else rel.split("/")[0] for name, rel in found.items()}
        pairs = [(a, b) for a, b in itertools.combinations(sorted(found), 2)
                 if group[a] == group[b] and a.split(".")[0] != b.split(".")[0] and frozenset((a, b)) not in tried]
        pairs.sort(key=lambda p: (uses[p[0]] + uses[p[1]], p))   # parents bred least first: new ground
        picked, used = [], set()
        for a, b in pairs:                                          # each parent once: spread over the repo
            if len(picked) < suggest and not {a, b} & used:
                picked.append((a, b))
                used |= {a, b}
        print(f"{len(pairs)} untried crosses of two families in one group. {len(picked)} on the least-bred parents, each parent once:")
        for a, b in picked:
            print(f"  {a} x {b}   ({group[a]})")
    return 0


# ------------------------------------------------------------------ selftest


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-24)
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        deck = top / CARDS.relative_to(GM)
        deck.mkdir(parents=True)
        (deck / "wave-01.md").write_text(
            "# Wave 1\n\n### 001 `cache.gap`\n- bred: `cache.keep` x `timebox.minutes`, heterosis\n- asks: x\n\n"
            "### 002 `cache.keep`\n- asks: y\n\n### 003 `page.fold`\n- bred: `trim.lines` x `cache.keep`, graft\n\n"
            "## Culled in wave 1\n| candidate | parents x operator | why |\n|---|---|---|\n"
            "| `cache.mirror` | cache.freeze x content-store, graft | sterile |\n", encoding="utf-8")
        lo = top / "loadout"
        for rel in ("kits/limit/cache/cache.keep", "kits/limit/cache/cache.freeze", "kits/shrink/trim/trim.lines",
                    "kits/shrink/tail/tail.cut", "stacks/x.y"):
            (lo / rel).mkdir(parents=True)
            (lo / rel / "install.py").write_text("", encoding="utf-8")
        deck_cards = cards(deck)
        bad += [f"cards read wrong: {[c['name'] for c in deck_cards]}"] * ([c["name"] for c in deck_cards] != ["cache.gap", "cache.keep", "page.fold"])
        bad += [f"parents read wrong: {deck_cards[0]['parents']}"] * (deck_cards[0]["parents"] != ("cache.keep", "timebox.minutes"))
        bad += ["a card's lines ran past the cull heading"] * any("mirror" in line for line in deck_cards[2]["lines"])
        bad += [f"cull table read wrong: {culled(deck)}"] * (culled(deck) != [("cache.mirror", ("cache.freeze", "content-store"))])
        found = pieces(lo)
        bad += [f"a stack was taken for a piece: {sorted(found)}"] * ("x.y" in found)
        rest = unbuilt(lo, deck)
        bad += [f"unbuilt wrong: {[(c['name'], c['folder']) for c in rest]}"] * (
            [(c["name"], c["folder"]) for c in rest] != [("cache.gap", "kits/limit/cache/cache.gap"), ("page.fold", "?")])
        out = top / "breed"
        batch(lo, out, size=1, folder=deck)
        brief = (out / "BRIEF.md").read_text(encoding="utf-8")
        bad += ["batch did not write one file a card"] * (sorted(p.name for p in out.glob("batch_*.txt")) != ["batch_00.txt", "batch_01.txt"])
        bad += ["the brief kept a {{placeholder}} or lost the family table"] * ("{{" in brief or "cache: loadout/kits/limit/cache/" not in brief)
        try:
            batch(lo, out, size=1, folder=deck)
            bad.append("a second batch over old batch files was not refused")
        except SystemExit:
            pass
        # check: a git repo with one good piece and one with a TODO and no card number
        subprocess.run(["git", "init", "-q", str(top)], capture_output=True)
        git(top, "add", "-A")
        git(top, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "base")
        good, poor = lo / "kits/limit/cache/cache.gap", lo / "kits/shrink/page/page.fold"
        for piece, body in ((good, '"""cache.gap: card 001."""\nimport sys\ndef selftest(): pass\nprint("OK") if sys.argv[1:] == ["--selftest"] else None\n'),
                            (poor, '"""page.fold. TODO: say why."""\nimport sys\ndef selftest(): pass\nsys.exit(1 if sys.argv[1:] == ["--selftest"] else 0)\n')):
            piece.mkdir(parents=True)
            (piece / "install.py").write_text(body, encoding="utf-8")
        nums = {c["name"]: c["num"] for c in deck_cards}
        got = {p.name: proof(p, nums) for p in new_pieces(top, "HEAD")}
        bad += [f"new pieces found wrong: {sorted(got)}"] * (sorted(got) != ["cache.gap", "page.fold"])
        bad += [f"a good piece was faulted: {got.get('cache.gap')}"] * bool(got.get("cache.gap"))
        poor_said = " ".join(got.get("page.fold", []))
        (poor / "page_fold.py").write_text("def kit():\n    pass\n", encoding="utf-8")
        shadowed = shadows(top, [good, poor])
        bad += [f"a shared name redefined was missed or a clean piece blamed: {shadowed}"] * (
            len(shadowed) != 1 or "page_fold.py defines kit()" not in shadowed[0])
        bad += [f"a poor piece's faults were missed: {poor_said}"] * not_all(poor_said, "TODO", "--selftest failed", "card 003")
        tried = {frozenset(c["parents"]) for c in deck_cards if c["parents"]}
        bad += ["a bred pair was not counted as tried"] * (frozenset(("trim.lines", "cache.keep")) not in tried)
    for item in bad:
        print("  " + item)
    print("BREEDGHM FAILED" if bad else "BREEDGHM OK (cards, culls, unbuilt and their folders, batches + brief, new-piece proof, tried crosses)")
    return 1 if bad else 0


def not_all(text: str, *words: str) -> bool:
    return not all(word in text for word in words)


def option(args: list[str], flag: str, default=None):
    if flag in args:
        i = args.index(flag)
        if i + 1 >= len(args):
            raise SystemExit(f"{flag} needs a value")
        value = args[i + 1]
        del args[i:i + 2]
        return value
    return default


def main(args: list[str]) -> int:
    args = list(args)
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "--selftest":
        return selftest()
    family = option(args, "--family")
    lo = GM / "loadout"
    if args[0] == "todo":
        return todo(lo, family=family)
    if args[0] == "batch":
        size = int(option(args, "--size", "10"))
        out = Path(option(args, "--out", str(GM / ".git" / "breed")))
        return batch(lo, out, size=size, family=family, base=option(args, "--since", "origin/master"))
    if args[0] == "check":
        return check(GM, option(args, "--since", "origin/master"))
    if args[0] == "crosses":
        return crosses(lo, suggest=int(option(args, "--suggest", "0")))
    raise SystemExit(f"unknown command {args[0]!r}; run with -h")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
