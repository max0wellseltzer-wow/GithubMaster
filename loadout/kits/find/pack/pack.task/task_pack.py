"""One file of context for a change: the files you will change whole, and from the rest of the repo only the blocks
tied to them by name or by past commits, cut to a token budget. No model, no graph build, standard library only.

    python task_pack.py [--repo R] [--tokens N] [FILE ...]     FILE: what will change (default: what differs from HEAD)
    python task_pack.py --selftest

A block is one definition (as read_outline marks it) that uses a name the changed files define, or defines a name they
use. Files are ranked by how rare the shared names are and by how often past commits changed them with yours
(coupling.git's signal); a file that only history ties is given as its outline, an identical copy by name. What did not fit is named
at the end, never dropped in silence. A block or file that holds a secret (secrets.write's kinds) is left out and said.
Bred from repomix (pack a repo into one file within a token budget, MIT; none of its code) and `graphify affected`
(what is tied to a change). Measured 2027-01-01 on 71 commits of six repos not used for tuning, 8,000 tokens: 67% of the
other files a commit changed were in the pack (repomix-style compressed pack 44%, name-affected files 13%, whole files
history ties 14%) and 14% of the changed lines (13% at best for those). The parents were re-made here, not run, and on
some single repos one of them held more of the lines.
"""
from __future__ import annotations

import math
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]                                   # installed: its three helpers sit beside it
if not (HERE / "read_outline.py").is_file():                 # in GithubMaster: where the helpers live
    G = next(p for p in HERE.parents if p.name == "loadout")
    sys.path += [str(G / "kits" / "shrink" / "trim" / "trim.shell"), str(G / "guards" / "secrets" / "secrets.write"), str(G / "kits")]
from read_outline import outline  # noqa: E402
from secrets_write import kind  # noqa: E402

TOKENS = 8000
CODE = {".py", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".cs", ".rb", ".php", ".c", ".h", ".cpp",
        ".hpp", ".swift", ".scala", ".sh", ".ps1"}
DEFINES = re.compile(r"(?:\b(?:def|class|function|func|fn|fun|const|type|interface|struct|enum|trait)\s+(?:\([^)]*\)\s*)?"
                     r"|^(?:async\s+)?(?=\w+\s*\())([A-Za-z_]\w*)|^([A-Z][A-Z0-9_]{3,})\s*=", re.M)
WORD = re.compile(r"[A-Za-z_]\w{3,}")
LONG, NEAR = 60, 8                                          # a block over LONG lines is cut to NEAR lines round each use
FILES = 40                                                  # the most tied files whose blocks are read
PAST, SWEEP = 12, 30                                        # how much past commits weigh; a commit of more files says nothing
OFTEN, WHOLE = 0.25, 0.33                                   # changed with it this often and this small a part of the budget: whole


def cost(text: str) -> int:
    return len(text) // 4 + 1


def numbered(lines: list[str], spans: list[tuple[int, int]]) -> str:
    out, last = [], 0
    for a, b in spans:
        if a > last + 1:
            out.append("   ...")
        out += [f"{i:>5}| {lines[i - 1]}" for i in range(max(a, last + 1), b + 1)]
        last = max(last, b)
    return "\n".join(out)


def blocks(path: str, text: str) -> list[tuple[int, int]]:
    """The file's marked ranges, first line to last, plus its head (imports, constants) before the first mark."""
    total = len(text.splitlines())
    marks = sorted({int(m.split("-", 1)[0]) for m in (s.strip() for s in outline(Path(path), text))})
    if not marks:
        return [(1, total)] if total else []
    return ([(1, marks[0] - 1)] if marks[0] > 1 else []) + [(a, (marks[i + 1] - 1 if i + 1 < len(marks) else total))
                                                          for i, a in enumerate(marks)]


def defined(text: str) -> set[str]:
    return {name for hit in DEFINES.finditer(text) for name in hit.groups() if name and len(name) > 3}


def coupled(log: list[str], seeds: list[str]) -> dict[str, float]:
    """For each file, the part (0 to 1) of the seeds' past commits that changed it too; a big commit counts for less.
    `log`: the lines of `git log --name-only --format=%x01`."""
    got: dict[str, float] = {}
    total = 0.0
    for commit in "\n".join(log).split("\x01"):
        names = set(commit.split("\n")) - {""}
        if not names & set(seeds) or len(names) > SWEEP:
            continue
        weight = 1 / math.log2(1 + len(names))
        total += weight
        for name in names - set(seeds):
            got[name] = got.get(name, 0.0) + weight
    return {name: w / total for name, w in got.items()}


def ranked(files: dict[str, str], seeds: list[str], together: dict[str, float]) -> list[tuple[str, int, int]]:
    """(path, first line, last line) of the blocks outside the seeds that a name or past commits tie to them: files
    best first, the best block of each, then the rest. A file tied by commits alone gives (path, 0, 0): its outline."""
    words = {path: set(WORD.findall(text)) for path, text in files.items()}
    spread: dict[str, int] = {}
    for found in words.values():
        for name in found:
            spread[name] = spread.get(name, 0) + 1
    theirs = set().union(*(defined(files[s]) for s in seeds))
    used = set().union(*(words[s] for s in seeds))
    stems = {Path(s).stem for s in seeds if len(Path(s).stem) > 3}
    common = max(8, len(files) // 5)                        # a name in a fifth of the files ties nothing
    seen, tied = {files[s] for s in seeds}, {}
    for path, text in files.items():
        if path in seeds or text in seen:                   # an installed copy says nothing twice
            continue
        ties = (theirs & words[path]) | (stems & words[path])
        if words[path] & used:
            ties |= defined(text) & used
        weight = {n: math.log(1 + len(files) / spread[n]) for n in ties if spread.get(n, 0) <= common}
        about = sum(weight.values())
        about *= 2 if any(stem in Path(path).stem for stem in stems) else 1
        if about or together.get(path):
            seen.add(text)
            tied[path] = (about, weight)
    most = max((about for about, _ in tied.values()), default=0) or 1
    order = sorted(tied, key=lambda p: (-(tied[p][0] / most + PAST * together.get(p, 0)), p))[:FILES]
    first, later = [], []
    for path in order:
        weight = tied[path][1]
        lines = files[path].splitlines()
        got = []
        for a, b in blocks(path, files[path]):
            here = weight.keys() & set(WORD.findall("\n".join(lines[a - 1:b])))
            if here:
                got.append((-sum(weight[n] for n in here), a, b))
        got.sort()
        first.append((path, *(got[0][1:] if got else (0, 0))))
        later += [(path, a, b) for _, a, b in got[1:]]
    return first + later


def near(lines: list[str], a: int, b: int, names: set[str]) -> list[tuple[int, int]]:
    if b - a < LONG:
        return [(a, b)]
    spans = [(a, a + 2)]
    for i in range(a, b + 1):
        if names & set(WORD.findall(lines[i - 1])):
            spans.append((max(a, i - NEAR), min(b, i + NEAR)))
    return sorted(spans)


def pack(files: dict[str, str], seeds: list[str], tokens: int = TOKENS,
         together: dict[str, float] | None = None) -> tuple[str, dict[str, set[int]]]:
    """The pack's text, and the line numbers of each file it shows. Pure: `files` is path -> text."""
    seeds = [s for s in seeds if s in files]
    if not seeds:
        return "task-pack: none of the named files is a code file of this repo.", {}
    together = together or {}
    shown: dict[str, set[int]] = {}
    parts, left, withheld, dropped = [], tokens - 100, [], {}

    def put(path: str, label: str, body: str, raw: str, lines: set[int]) -> bool:
        """The only way a file's text gets into the pack: scanned first. False: over the budget."""
        nonlocal left
        part = f"## {path}  {label}\n{body}\n"
        if cost(part) > left:
            return False
        found = kind(raw)
        if found:
            withheld.append(f"{path} ({found})")
        else:
            left -= cost(part)
            parts.append(part)
            shown.setdefault(path, set()).update(lines)
        return True

    def add(path: str, spans: list[tuple[int, int]], label: str) -> None:
        lines = files[path].splitlines()
        raw = "\n".join("\n".join(lines[a - 1:b]) for a, b in spans)
        if not put(path, label, numbered(lines, spans), raw, {i for a, b in spans for i in range(a, b + 1)}):
            dropped.setdefault(path, f":{spans[0][0]}")

    def add_outline(path: str, label: str) -> None:
        marks = outline(Path(path), files[path])
        text = "\n".join(marks)
        if marks and not put(path, label, text, text, {int(m.split("-", 1)[0]) for m in map(str.strip, marks)}):
            dropped.setdefault(path, "")

    share = tokens * 2 // 3 // len(seeds)
    names = set().union(*(defined(files[s]) for s in seeds))
    for seed in seeds:
        if cost(files[seed]) <= share:
            add(seed, [(1, len(files[seed].splitlines()))], "(to change: whole)")
        else:
            add_outline(seed, "(to change: too big for the budget, its outline)")
    for seed in seeds:
        names |= set(WORD.findall(files[seed]))
    for path in sorted(files):
        same = next((s for s in seeds if path not in seeds and len(files[s]) > 200 and files[path] == files[s]), None)
        if same:
            line = f"## {path}  (the same text as {same}: a copy, change it too)\n"
            left -= cost(line)
            parts.append(line)
            shown[path] = shown.get(same, set())
    for path, a, b in ranked(files, seeds, together):
        often = together.get(path, 0) >= OFTEN
        if often and path not in shown and cost(files[path]) <= tokens * WHOLE:
            add(path, [(1, len(files[path].splitlines()))], "(usually changed with it: whole)")
        if path in shown and (not a or often and a in shown[path]):
            continue
        if a:
            add(path, near(files[path].splitlines(), a, b, names), f"lines {a}-{b}")
        else:
            add_outline(path, "(changed with it before; outline)")
    rest = [path + at for path, at in sorted(dropped.items()) if path not in shown]
    if rest:
        parts.append(f"Tied but not shown ({len(rest)} files; ask for more with --tokens): " + ", ".join(rest[:15]))
    if withheld:
        parts.append("Left out, holds a secret: " + ", ".join(sorted(set(withheld))))
    return "\n".join(parts), shown


def git(repo: Path, *words: str) -> list[str]:
    try:
        done = subprocess.run(["git", "-C", str(repo), "-c", "core.fsmonitor=", "-c", "core.quotepath=off", *words],
                              capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return done.stdout.splitlines() if done.returncode == 0 else []


def read_repo(repo: Path) -> dict[str, str]:
    files = {}
    for name in git(repo, "ls-files", "-c", "-o", "--exclude-standard"):
        path = repo / name
        if path.suffix in CODE and not path.is_symlink() and path.is_file() and path.stat().st_size < 500_000:
            files[name] = path.read_text(encoding="utf-8", errors="replace")
    return files


def main(argv: list[str]) -> int:
    repo, tokens, named = Path("."), TOKENS, []
    words = iter(argv)
    for word in words:
        if word == "--repo":
            repo = Path(next(words, "."))
        elif word == "--tokens":
            value = next(words, "")
            if not value.isdigit():
                print("task-pack: --tokens takes a number", file=sys.stderr)
                return 2
            tokens = int(value)
        elif word.startswith("-"):
            print(__doc__)
            return 2
        else:
            named.append(word)
    top = git(repo, "rev-parse", "--show-toplevel")
    if not top:
        print(f"task-pack: {repo} is not in a git repository", file=sys.stderr)
        return 2
    root = Path(top[0]).resolve()
    files = read_repo(root)
    seeds = []
    for name in named:
        here = (repo / name).resolve()
        seeds.append(here.relative_to(root).as_posix() if here.is_file() and root in here.parents else name)
    if not named:
        seeds = git(root, "diff", "--name-only", "HEAD") + git(root, "ls-files", "-o", "--exclude-standard")
    together = coupled(git(root, "log", "--no-merges", "-n", "1000", "--name-only", "--format=%x01"), seeds)
    text, shown = pack(files, seeds, tokens, together)
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    missing = [s for s in seeds if named and s not in files]
    if missing:
        print("task-pack: not a code file here: " + ", ".join(missing), file=sys.stderr)
    return 0 if shown else 1


def selftest() -> int:
    import tempfile
    bad = []
    filler = "".join(f"def other{i}():\n    return {i}\n\n" for i in range(200))
    key = "ghp_" + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo"
    files = {"app/price.py": "RATE_TABLE = {}\n\ndef quote_total(cart):\n    return sum(cart) * apply_tax()\n",
             "app/checkout.py": filler + "def pay(cart):\n    amount = quote_total(cart)\n    return amount\n\n" + filler,
             "app/tax.py": "def apply_tax():\n    return 1.2\n\ndef unrelated_thing():\n    return 0\n",
             "tests/test_price.py": "from price import quote_total\n\ndef test_quote():\n    assert quote_total([1])\n",
             "app/keys.py": f"def send(cart):\n    token = '{key}'\n    return quote_total(cart), token\n",
             "app/noise.py": filler}
    text, shown = pack(files, ["app/price.py"], 1500)
    lines = files["app/checkout.py"].splitlines()
    bad += ["the changed file is not whole"] * (shown.get("app/price.py") != {1, 2, 3, 4})
    bad += ["the caller deep in a big file is missing"] * (lines.index("    amount = quote_total(cart)") + 1 not in shown.get("app/checkout.py", ()))
    bad += ["the used definition is missing"] * ("def apply_tax" not in text)
    bad += ["the test that calls it is missing"] * ("tests/test_price.py" not in shown)
    bad += ["an unrelated block or file was packed"] * ("unrelated_thing" in text or "app/noise.py" in shown)
    bad += ["a secret reached the pack"] * (key in text) + ["a withheld file was not said"] * ("app/keys.py (GitHub token)" not in text)
    bad += ["the budget was passed"] * (cost(text) > 1500)
    small, less = pack(files, ["app/price.py"], 200)
    bad += ["a file left for the budget was not named"] * ("Tied but not shown" not in small or cost(small) > 260)
    log = ["\x01", "app/price.py", "app/noise.py", "", "\x01", "app/price.py", "", "\x01", "app/tax.py"]
    past = coupled(log, ["app/price.py"])
    bad += [f"past commits were counted wrong: {past}"] * (list(past) != ["app/noise.py"] or not 0 < past["app/noise.py"] < 1)
    bad += ["a file that only past commits tie is missing"] * ("app/noise.py  (usually changed with it: whole)" not in pack(files, ["app/price.py"], 8000, past)[0])
    copy = dict(files, **{"hooks/price.py": files["app/price.py"] + "#" * 200, "app/price.py": files["app/price.py"] + "#" * 200})
    bad += ["an identical copy was not named"] * ("hooks/price.py  (the same text as app/price.py" not in pack(copy, ["app/price.py"])[0])
    signed = f"export function login(token = '{key}') {{\n}}\n"
    for name, extra, seed in (("its own outline", {"app/big.ts": signed + "x = 1\n" * 900}, "app/big.ts"),
                              ("a history outline", {"app/old.ts": signed}, "app/price.py")):
        got = pack(dict(files, **extra), [seed], 600, {"app/old.ts": 0.1})[0]
        bad += [f"a secret reached the pack through {name}"] * (key in got)
        bad += [f"{name} withheld for a secret was not said"] * (f"{next(iter(extra))} (GitHub token)" not in got)
    bad += ["a file that is not code got a pack"] * bool(pack(files, ["notes.md"])[1])
    top = Path(tempfile.mkdtemp())
    for name, body in files.items():
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_text(body, encoding="utf-8", newline="\n")
    for words in (("init", "-q"), ("add", "-A"), ("-c", "user.email=a@b", "-c", "user.name=a", "commit", "-qm", "x")):
        subprocess.run(["git", "-C", str(top), "-c", "core.hooksPath=/dev/null", *words], capture_output=True)
    (top / "app" / "price.py").write_text(files["app/price.py"] + "# changed\n", encoding="utf-8")
    ran = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--repo", str(top)], capture_output=True, encoding="utf-8")
    bad += [f"the command gave {ran.returncode}: {ran.stderr[-200:]}"] * (ran.returncode != 0 or "## app/checkout.py" not in ran.stdout)
    for item in bad:
        print("  " + item)
    print("TASK PACK FAILED" if bad else "TASK PACK OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
