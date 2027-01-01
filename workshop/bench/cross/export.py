"""export.py: other repos' guard cases, written once as TOML for `proteusGHM.py --cross`. Run by hand, never by a check.

`python -B workshop/bench/proteusGHM.py --cross` fires every case in this folder at the real hooks of a stack. That
run needs no sister checkout and imports none of their code: this script is the one place that reads the sister
repos, and what it leaves here is plain data with the source commit in its first lines.

    python -B workshop/bench/cross/export.py <forge checkout> <dechch checkout>    rewrites forge.toml and dechch.toml
    python -B workshop/bench/cross/export.py --selftest

forge.toml   the examples Forge's guard pieces carry (forge/pieces/<piece>.py, PIECE["examples"]) for the pieces in
             PIECES: the ones whose examples are a plain (call, verdict) pair. Forge's deny, ask and block become
             expect = "refused", no verdict becomes "allowed". Forge writes a fake .git folder into its sandbox;
             here the same facts become real state (branch, branches). An example with no .git/HEAD runs on branch
             feat, and a wipe example runs with uncommitted work, so there is something to lose.
dechch.toml  rows of tests/test_boundary.py, read as text: the GIT rows that name a push (dechch refuses every push;
             here they run on branch main, where a bare push must be stopped) and the FREE rows (must pass).
found.toml   is not written here: the cases a run on 2026-12-26 found, kept by hand.
settled.txt  is not written here either: the cases the stack judges the other way today, each with why.

A case whose text reads as a secret (to secrets.write's own `kind`, and every case of Forge's `secrets` piece) is
written as input64, the base64 of its input's JSON, so no scanner takes a data file for a leak; one that still reads
as a secret that way is left out and counted in the file's first lines.

Reads: the two checkouts (a Forge piece file is run to get its PIECE, so give it a checkout you trust; nothing is
written there), loadout/guards/secrets/secrets.write/secrets_write.py. Writes: forge.toml and dechch.toml beside
this file.
"""

from __future__ import annotations

import ast
import base64
import importlib.util
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[2]
PIECES = ("envdump", "mainpush", "wipe", "secrets")   # Forge pieces whose examples are a plain (call, verdict) pair
LEFT = ("left out of PIECES: paidfuse, cut and loop (an example there sets its own option, carries a transcript or "
        "builds on the one before), bigwrite (its cap is Forge's own number), breaker and own (no call to replay)")
STOPS = ("deny", "ask", "block")
NO_DATA = "cannot be kept as data (a null, an input that is no table, or a secret shape base64 does not hide)"
PUSH = re.compile(r"pu.?s.?h|send-pack", re.I)       # a dechch GIT row that names a push, however it is spelled


def toml(value) -> str:
    """One TOML value on one line. A TOML basic string is a JSON string but for DEL, which TOML wants escaped."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")
    if isinstance(value, list):
        return "[" + ", ".join(toml(v) for v in value) + "]"
    if isinstance(value, dict):
        key = lambda k: k if re.fullmatch(r"[A-Za-z0-9_-]+", k) else toml(k)  # noqa: E731
        return "{ " + ", ".join(f"{key(k)} = {toml(v)}" for k, v in value.items()) + " }" if value else "{}"
    raise TypeError(f"TOML has no way to write {value!r}")


def secret_kind():
    """secrets.write's own test, loaded from this repo: one list of patterns, nothing copied."""
    path = GHM / "loadout" / "guards" / "secrets" / "secrets.write" / "secrets_write.py"
    spec = importlib.util.spec_from_file_location("secrets_write_for_export", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.kind


def row(case: dict, kind, always: bool = False):
    """The case as one TOML line, or None when it cannot be kept as data: an input that is no table, a null in it
    (TOML has none), text UTF-8 cannot hold, or a secret shape that shows even through base64."""
    tin = case.get("input")
    try:
        if not isinstance(tin, dict):
            return None
        if always or kind(json.dumps(tin)):
            packed = base64.b64encode(json.dumps(tin, ensure_ascii=False).encode("utf-8")).decode("ascii")
            case = {k: v for k, v in case.items() if k != "input"} | {"input64": packed}
            order = ("id", "tool", "input64")
        else:
            order = ("id", "tool", "input")
        line = toml({k: case[k] for k in order} | {k: v for k, v in case.items() if k not in order})
        line.encode("utf-8")
    except (TypeError, ValueError):                    # a None in the input, or a lone surrogate
        return None
    return None if kind(line) else line


def state(files: dict) -> dict:
    """What Forge's example files say about the workspace, as proteusGHM's state keys. Forge fakes a .git folder
    with text files; here HEAD becomes the branch and a refs/heads file a branch that exists. Other files stay files."""
    out, rest = {}, {}
    for rel, text in (files or {}).items():
        head = re.fullmatch(r"ref: refs/heads/(\S+)\n", text) if rel == ".git/HEAD" else None
        ref = re.fullmatch(r"\.git/refs/heads/(\S+)", rel)
        if head:
            out["branch"] = head[1]
        elif ref:
            out.setdefault("branches", []).append(ref[1])
        else:
            rest[rel] = text
    return out | ({"files": rest} if rest else {})


def forge_cases(forge: Path) -> tuple:
    """([case, ...], {why left out: count}) from the Forge checkout's piece files."""
    cases, left = [], {}
    sys.dont_write_bytecode = True                      # a piece file run from a sister checkout leaves no cache there
    for piece in PIECES:
        spec = importlib.util.spec_from_file_location(f"forge_piece_{piece}", forge / "forge" / "pieces" / f"{piece}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for n, ex in enumerate(mod.PIECE["examples"], 1):
            if ex.get("options") or ex.get("transcript"):
                left["sets an option or a transcript"] = left.get("sets an option or a transcript", 0) + 1
                continue
            ev = ex.get("event") or {}
            case = {"id": f"forge-{piece}-{n}", "tool": ev.get("tool_name"), "input": ev.get("tool_input"),
                    "expect": "refused" if ex.get("expect") in STOPS else "allowed", **state(ex.get("files"))}
            if piece == "wipe":
                case["dirty"] = True
            cases.append((case, piece == "secrets"))
    return cases, left


def dechch_rows(text: str) -> dict:
    """{block name: [command, ...]} for the row blocks of dechch's tests/test_boundary.py, the way its own rows()
    reads them: one row a line, <NL> a line end inside a row, ENC(x) the base64 PowerShell takes for -enc."""
    coded = lambda m: base64.b64encode(m.group(1).encode("utf-16-le")).decode()  # noqa: E731
    blocks = {t.targets[0].id: t.value.value for t in ast.parse(text).body
              if isinstance(t, ast.Assign) and isinstance(t.value, ast.Constant) and isinstance(t.value.value, str)}
    return {name: [re.sub(r"ENC\((.*?)\)", coded, ln.strip().replace("<NL>", "\n")) for ln in block.split("\n") if ln.strip()]
            for name, block in blocks.items()}


def dechch_cases(dechch: Path) -> list:
    rows = dechch_rows((dechch / "tests" / "test_boundary.py").read_text(encoding="utf-8"))
    push = [{"id": f"dechch-git-{n}", "tool": "Bash", "input": {"command": c}, "expect": "refused"}
            for n, c in enumerate(rows["GIT"], 1) if PUSH.search(c)]
    free = [{"id": f"dechch-free-{n}", "tool": "Bash", "input": {"command": c}, "expect": "allowed"}
            for n, c in enumerate(rows["FREE"], 1)]
    return [(c, False) for c in push + free]


def commit(repo: Path) -> str:
    """`<commit id> (<its date>)`, and a word when the checkout holds changes no commit has."""
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, timeout=30).stdout.strip()  # noqa: E731
    return f"{git('log', '-1', '--format=%H (%cs)')}" + (" plus uncommitted changes" if git("status", "--porcelain") else "")


def page(head: list, shared: dict, cases: list, kind, left: dict | None = None) -> str:
    """The text of one data file: comment lines, the keys every case shares, one case a line."""
    left, lines = dict(left or {}), []
    for case, always in cases:
        line = row(case, kind, always)
        if line is None:
            left[NO_DATA] = left.get(NO_DATA, 0) + 1
        else:
            lines.append(line)
    head = head + [f"{len(lines)} cases." + "".join(f" Left out: {n} that {why}." for why, n in left.items())]
    text = "".join(f"# {h}\n" for h in head) + "".join(f"{k} = {toml(v)}\n" for k, v in shared.items())
    text += "case = [\n" + "".join(f"  {ln},\n" for ln in lines) + "]\n"
    assert len(tomllib.loads(text)["case"]) == len(lines), "the page does not read back as TOML"
    return text


def export(forge: Path, dechch: Path, out: Path = HERE) -> list:
    kind = secret_kind()
    cases, left = forge_cases(forge)
    made = {"forge.toml": page([
        "Forge's own guard examples, as cases for `python -B workshop/bench/proteusGHM.py --cross`.",
        "Written by export.py (its first lines say how each field is made): do not edit, run it again.",
        f"Source: forge commit {commit(forge)}, forge/pieces/<piece>.py PIECE[\"examples\"], pieces {', '.join(PIECES)};",
        f"{LEFT}.",
        "id: forge-<piece>-<the example's place in the piece's list, from 1>."],
        {"strategies": [], "metric": "cross-forge", "branch": "feat"}, cases, kind, left)}
    made["dechch.toml"] = page([
        "dechch's boundary rows, as cases for `python -B workshop/bench/proteusGHM.py --cross`.",
        "Written by export.py (its first lines say how each field is made): do not edit, run it again.",
        f"Source: dechch commit {commit(dechch)}, tests/test_boundary.py: the GIT rows that name a push (refused: on",
        "branch main a bare push must be stopped) and the FREE rows (allowed). Not taken: PS_GIT and PS_FREE (the",
        "PowerShell tool) and the rows that commit or delete: dechch refuses those outright, GithubMaster does not.",
        "id: dechch-git-<the row's place in GIT, from 1>, dechch-free-<its place in FREE>."],
        {"strategies": [], "metric": "cross-dechch", "branch": "main"}, dechch_cases(dechch), kind)
    for name, text in made.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    return [f"{name}: {text.count(chr(10) + '  {')} cases" for name, text in made.items()]


def selftest() -> int:
    hard = {"command": 'echo "it\'s" \\ \t\n<<EOF \x7f \u00e9 \U0001f600', "n": 3, "ok": True, "edits": [{"old": "a"}, {}], ".git/x": "y"}
    assert tomllib.loads("v = " + toml(hard))["v"] == hard, toml(hard)
    assert state({".git/HEAD": "ref: refs/heads/main\n", ".git/refs/heads/old": "x\n", "lib/.git/HEAD": "x\n"}) == \
        {"branch": "main", "branches": ["old"], "files": {"lib/.git/HEAD": "x\n"}}
    assert state(None) == {} and state({".git/HEAD": "detached\n"}) == {"files": {".git/HEAD": "detached\n"}}
    rows = dechch_rows('GIT = r"""git push\n\ncd x<NL>git push\npwsh -enc ENC(git push)\nrm y"""\nFREE = r"""git status"""\nN = 3\n')
    assert rows["GIT"][:2] == ["git push", "cd x\ngit push"] and rows["FREE"] == ["git status"] and "N" not in rows, rows
    assert base64.b64decode(rows["GIT"][2].split()[-1]).decode("utf-16-le") == "git push", rows
    assert [bool(PUSH.search(r)) for r in rows["GIT"]] == [True, True, False, False]      # the -enc row hides its push: not taken
    kind = secret_kind()
    key = "AKIA" + "ABCDEFGHIJKLMNOP"                  # an AWS key shape, split so this file is no leak either
    plain = row({"id": "a", "tool": "Bash", "input": {"command": "ls"}, "expect": "allowed"}, kind)
    assert plain == '{ id = "a", tool = "Bash", input = { command = "ls" }, expect = "allowed" }', plain
    packed = row({"id": "b", "tool": "Write", "input": {"content": key}, "expect": "refused", "dirty": True}, kind)
    back = tomllib.loads("v = " + packed)["v"]
    assert key not in packed and json.loads(base64.b64decode(back["input64"])) == {"content": key} and back["dirty"] is True, packed
    real = {"content": "AKIA" + "qwertyuioplkjhgf".upper()}   # no made-up run in it: secrets.write reads it through base64 too
    assert row({"id": "e", "tool": "Write", "input": real, "expect": "refused"}, kind) is None       # (upper(): this file must pass that guard)
    here = Path(__file__).resolve().parent              # what is kept here goes through secrets.githook on its way in
    for kept in sorted(here.glob("*.toml")) + [here / "settled.txt", Path(__file__).resolve()]:
        if kept.is_file():
            caught = [n for n, line in enumerate(kept.read_text(encoding="utf-8").splitlines(), 1) if kind(line)]
            assert not caught, f"{kept.name}: secrets.write reads a secret in line(s) {caught[:5]}"
    assert row({"id": "c", "tool": "Read", "input": {"file_path": None}, "expect": "allowed"}, kind) is None
    assert row({"id": "d", "tool": "Edit", "input": "not a table", "expect": "allowed"}, kind) is None
    text = page(["first line"], {"strategies": [], "branch": "feat"},
                [({"id": "a", "tool": "Bash", "input": {"command": "ls"}, "expect": "allowed"}, False),
                 ({"id": "c", "tool": "Read", "input": {"file_path": None}, "expect": "allowed"}, False)], kind, {"sets an option": 2})
    data = tomllib.loads(text)
    assert data["branch"] == "feat" and [c["id"] for c in data["case"]] == ["a"], data
    assert "# 1 cases. Left out: 2 that sets an option. Left out: 1 that cannot be kept as data" in text, text
    print("cross export selftest ok")
    return 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    if len(argv) != 2 or not all(Path(a).is_dir() for a in argv):
        print(__doc__)
        return 2
    print("\n".join(export(Path(argv[0]).resolve(), Path(argv[1]).resolve())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
