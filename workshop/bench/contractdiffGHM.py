"""contractdiffGHM: diff CONTRACT.md against what `ghm` really does, as the surface snapshots record it. No session, no tokens.

The surface test (surfaceGHM.py) already runs every `ghm` case in a sandbox and pins the output and exit code in
surface/<case>.txt. This tool infers the promise from those snapshots (command, last `[exit N]`, output text) and
compares it with each CONTRACT.md table row. It reports:
  - a row names a case that is not in surface/cases.txt, or whose snapshot is missing;
  - a row's Exit column does not allow the exit code its case really gave;
  - a backticked literal in a row's "You get" cell appears in none of its cases' output and in no program under
    loadout/, apps/ or workshop/ (the row says what the behaviour does not). One a program does hold is only a
    promise no case shows (another outcome of the same command): counted apart, and it does not fail;
  - a pinned case no row cites and no row's command words match (behaviour with no promise);
  - a command listed in ghmGHM.py's usage docstring that no row mentions.

    python -B workshop/bench/contractdiffGHM.py            print the findings; exit 1 if any is a contradiction
    python -B workshop/bench/contractdiffGHM.py --selftest

Two weights. A contradiction (a wrong exit code, a case that is not there, a command or a case with no row) fails, and the
surface proof asks for them. A promise whose words no pinned case shows is only counted: many are true and need a session,
a fault or a network to show, and a proof that calls those wrong teaches people to write less.
(2026-12-24: nothing had run this, and the page had drifted from 0 to 26 findings in six days.)

Reads: CONTRACT.md, workshop/bench/surface/cases.txt and <case>.txt, loadout/ghmGHM.py. Writes: nothing.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

HERE, HERE_FILE = Path(__file__).resolve().parent, Path(__file__).name
ROOT = HERE.parents[1]


def split_cells(line: str) -> list:
    """The cells of one markdown table row (`\\|` stays inside a cell)."""
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def contract_rows(text: str) -> list:
    """Each row as {cmd, get, exit, cases}, using the header of its own table to find the columns."""
    rows, head = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            head = None
            continue
        cells = split_cells(line)
        if cells and cells[0] == "Command":
            head = cells
        elif head and cells and cells[0].startswith("`ghm"):
            col = dict(zip(head, cells))
            rows.append({"cmd": col["Command"].strip("`").replace("\\|", "|"), "get": col.get("You get", ""),
                         "exit": col.get("Exit", ""), "cases": re.findall(r"\d\d-[\w-]+", col.get("Case", ""))})
    return rows


def case_names(cases_text: str) -> dict:
    """{name: arguments} from cases.txt."""
    out = {}
    for line in cases_text.splitlines():
        if line.strip() and not line.lstrip().startswith("#") and "|" in line:
            name, args = line.split("|", 1)
            out[name.strip()] = args.strip()
    return out


def snapshot_of(path: Path):
    """(output text, exit code) of a snapshot, or None when it is missing."""
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    code = re.findall(r"\[exit (\d+)\]\s*$", text)
    return text, int(code[-1]) if code else None


PLACEHOLDERS = ("Label", "Name", "Folder", "Path")      # a word in a contract literal that stands for the real one


def literal_in(lit: str, text: str) -> bool:
    """A literal from the contract: `N` stands for digits, `...` and `[x]` for anything, a PLACEHOLDER word (Label, name)
    for any words; fragments of stray backticks are skipped, and so is a `ghm <word>` named as another command to use
    (`paste into ghm compile` names a command, it is not output)."""
    if not re.match(r"[A-Za-z\[]", lit) or lit.endswith(" ") or re.fullmatch(r"ghm [a-z][\w-]*", lit):
        return True
    pat = re.escape(re.sub(r"\s*\.\.\.", "...", lit)).replace(r"\.\.\.", ".*")
    pat = re.sub(r"\\\[\w+\\\]", r"\\[[^\\]]*\\]", pat)
    pat = re.sub(r"(?<![A-Za-z])(?:" + "|".join(PLACEHOLDERS) + r")(?![A-Za-z])", r"[^\\n]+", pat)
    pat = re.sub(r"(?<![A-Za-z])N(?![A-Za-z])", r"\\d+", pat)
    return re.search(pat, text) is not None


def fixed_parts_in(lit: str, code: str) -> bool:
    """Is every fixed part of the literal (between `N`, `M`, `...`, [x], and a label's colon) in the programs' own text?"""
    parts = [p.strip(" .") for p in re.split(r"\.\.\.|\[\w+\]|(?<![A-Za-z])[NM](?![A-Za-z])|(?<=[a-z]:) ", lit)]
    return all(p in code for p in parts if len(p) > 1)


def programs() -> str:
    """The text of every program a command can print from."""
    files = [f for top in ("loadout", "apps", "workshop/bench", "cloud-environment") for f in sorted((ROOT / top).rglob("*.py"))]
    return "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files if f.name != HERE_FILE)


def allowed_exits(cell: str) -> set:
    return {int(n) for n in re.findall(r"\d+", cell)}


def row_words(cmd: str) -> list:
    """The literal leading words of a row command: `ghm chain on <name>` -> [chain, on]."""
    words = []
    for w in cmd.split()[1:]:
        if not re.fullmatch(r"[a-z][\w-]*", w):
            break
        words.append(w)
    return words


def usage_words(door_text: str) -> list:
    """First words of the `ghm <word>` lines in the door's docstring."""
    doc = door_text.split('"""')[1] if door_text.count('"""') >= 2 else ""
    return sorted({m.group(1) for m in re.finditer(r"^\s+ghm ([a-z][\w-]*)", doc, re.M)})


def findings(contract: str, cases_text: str, surface: Path, door_text: str, code: str = "", unseen: list | None = None) -> list:
    rows, cases, source = contract_rows(contract), case_names(cases_text), code
    out, cited = [], set()
    for r in rows:
        for name in r["cases"]:
            cited.add(name)
            snap = snapshot_of(surface / f"{name}.txt") if name in cases else None
            if name not in cases:
                out.append(f"row `{r['cmd']}` cites case {name}, which is not in cases.txt")
                continue
            if snap is None:
                out.append(f"row `{r['cmd']}` cites case {name}, which has no snapshot")
                continue
            text, code = snap
            if code is not None and allowed_exits(r["exit"]) and code not in allowed_exits(r["exit"]):
                out.append(f"row `{r['cmd']}` says exit {r['exit']}; case {name} exits {code}")
        shots = [snapshot_of(surface / f"{n}.txt") for n in r["cases"]]
        shots = [s[0] for s in shots if s]
        for lit in re.findall(r"`([^`<>{}]{4,})`", r["get"]):
            lit = lit.replace("\\|", "|")        # a table cell escapes its pipes; the output does not
            if shots and not any(literal_in(lit, t) for t in shots):
                line = f"row `{r['cmd']}` says it prints `{lit}`; no output of {', '.join(r['cases'])} holds it"
                (unseen if unseen is not None and fixed_parts_in(lit, source) else out).append(line)
    prefixes = [row_words(r["cmd"]) for r in rows]
    for name, args in cases.items():
        words = args.split()
        got = [w for w in words if re.fullmatch(r"[a-z][\w-]*", w)]
        if name not in cited and not any(p and got[:len(p)] == p for p in prefixes):
            out.append(f"case {name} (ghm {args}) has no contract row")
    mentioned = " ".join(r["cmd"] for r in rows)
    for w in usage_words(door_text):
        if not re.search(rf"\bghm {re.escape(w)}\b", mentioned):
            out.append(f"command `ghm {w}` is in the usage text and has no contract row")
    return out


def selftest() -> int:
    contract = ("| Command | You give | You get | Exit | Case |\n|---|---|---|---|---|\n"
                "| `ghm one` | x | `HELLO there [a\\|b]` | 0 | 01-one |\n"
                "| `ghm two <ws>` | x | `MISSING words` | 0 | 02-two, 09-gone |\n"
                "| `ghm four` | x | plain | 0 | not pinned |\n")
    cases = "01-one | one\n02-two | two {ws}\n03-three | three\n05-four | four --x\n"
    door = '"""door\n\n    ghm one   a\n    ghm five  b\n"""\n'
    with tempfile.TemporaryDirectory() as tmp:
        s = Path(tmp)
        (s / "01-one.txt").write_text("# command: ghm one\nHELLO there [a|b]\n[exit 1]\n", encoding="utf-8")
        (s / "02-two.txt").write_text("# command: ghm two\nok\n[exit 0]\n", encoding="utf-8")
        got = findings(contract, cases, s, door)
    want = ["says exit 0; case 01-one exits 1", "09-gone, which is not in cases.txt", "says it prints `MISSING words`",
            "case 03-three (ghm three) has no contract row", "`ghm five` is in the usage text"]
    for w in want:
        assert any(w in g for g in got), (w, got)
    assert not any("05-four" in g or "HELLO" in g for g in got), got       # four's words match the `ghm four` row
    assert len(got) == len(want), got
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "02-two.txt").write_text("# command: ghm two\nok\n[exit 0]\n", encoding="utf-8")
        seen: list = []
        row = "| Command | You give | You get | Exit | Case |\n|---|---|---|---|---|\n| `ghm two` | x | `MISSING words`, `N lost dogs` | the command's own | 02-two |\n"
        told = findings(row, "02-two | two\n", Path(tmp), '"""d"""', "print('MISSING words')", seen)
    assert len(told) == 1 and "N lost dogs" in told[0] and len(seen) == 1, (told, seen)      # one no program holds, one only not shown
    assert literal_in("[name] Label", "[morning] Morning check\n") and not literal_in("[name] Label", "nothing here")
    assert literal_in("ghm compile", "Friday: check health") and not literal_in("CLINIC CLEAR", "CLINIC FOUND")
    print("contractdiffGHM selftest ok")
    return 0


def here() -> tuple:
    """(the contradictions, the promised words no snapshot shows but a program holds) for this repo as it stands."""
    unseen: list = []
    got = findings((ROOT / "CONTRACT.md").read_text(encoding="utf-8"), (HERE / "surface" / "cases.txt").read_text(encoding="utf-8"),
                   HERE / "surface", (ROOT / "loadout" / "ghmGHM.py").read_text(encoding="utf-8"), programs(), unseen)
    return got, unseen


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    got, unseen = here()
    print("\n".join(got) if got else "CONTRACT MATCHES BEHAVIOUR")
    print(f"{len(got)} contradictions between CONTRACT.md and the surface snapshots; {len(unseen)} promised words no snapshot shows"
          + (" (--unseen lists them)" if unseen and "--unseen" not in argv else ""))
    print("\n".join(unseen) if "--unseen" in argv else "", end="")
    return 1 if got else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
