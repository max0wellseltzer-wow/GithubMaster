"""The contract: the Deck commands every repo's CLAUDE.md tells sessions to type (docs/CONTRACT.md), proved here.

Taken from GithubMaster (CONTRACT.md + surfaceGHM.py; its constitution's holders). tests/test_contract.py proves the
page in CI; `deck contract` proves it on the machine a session is on, whose Deck checkout may lag the repo (Max's
C:\\deck is pulled by hand), and says whether the repos next to Deck still carry one version of the Deck block.
Reads only: every case runs in a throwaway DECK_HOME with the live link off.
"""
import hashlib
import os
import re
import shutil
import subprocess
import tempfile

from deck import own

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, "docs", "CONTRACT.md")
TICK = re.compile(r"`([^`]*)`")
FIXTURE = "def alpha():\n    return 1\n\n\ndef beta():\n    return alpha()\n"
BLOCK = re.compile(r"^## Deck:.*?(?=^## |\Z)", re.M | re.S)


def rows(page: str = PAGE) -> list:
    """(typed, case, pattern, holder file, holder name) for each row of the page's table. A pipe in a pattern is
    written backslash-pipe (the table needs it escaped) and stays so: a literal pipe in the regex."""
    out = []
    with open(page, encoding="utf-8") as f:
        for line in f:
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))] if line.startswith("| `") else []
            if len(cells) != 4:
                continue
            typed, case, pattern = (TICK.findall(c)[0] for c in cells[:3])
            held = TICK.findall(cells[3])
            out.append((typed, case, pattern, held[0], held[1]))  # `\|` stays: the table's escape is the regex's
    return out


def head(command: str) -> str:
    """`deck x find WORDS` -> "x find"; `deck brief` -> "brief"."""
    w = command.split()[1:]
    return " ".join(w[:2]) if w and w[0] in ("x", "lace") else (w[0] if w else "")


def claude_mds(root: str = ROOT) -> list:
    """(path, Deck block text) for Deck's own CLAUDE.md (all of it) and each sibling's that has a Deck block."""
    out, up = [], os.path.dirname(root)
    for name in sorted(os.listdir(up)):
        p = os.path.join(up, name, "CLAUDE.md")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read()
        own = os.path.abspath(os.path.join(up, name)) == os.path.abspath(root)
        m = None if own else BLOCK.search(text)
        if own or m:
            out.append((p, text if own else m.group(0).strip()))
    return out


def named(mds: list) -> list:
    """(path, command) for each `deck ...` written in those blocks."""
    return [(p, c) for p, t in mds for c in TICK.findall(t) if c.startswith("deck ") and not c.startswith("deck/")]


def holder_ok(path: str, name: str) -> bool:
    f = os.path.join(ROOT, path)
    try:
        with open(f, encoding="utf-8") as h:
            return bool(re.search(rf"(?m)^def {re.escape(name)}\(", h.read()))
    except OSError:
        return False


def run_cases(rs: list | None = None) -> list:
    """Each row run in order in one throwaway DECK_HOME: (typed, ok, why)."""
    top = tempfile.mkdtemp(prefix="deck-contract-")
    try:
        return _run_cases(rows() if rs is None else rs, top)
    finally:
        shutil.rmtree(top, ignore_errors=True)


def _run_cases(rs: list, top: str) -> list:
    home, fix, conf = (os.path.join(top, d) for d in ("home", "fix", "claude"))
    for d in (home, fix, conf):
        os.makedirs(d)
    with open(os.path.join(fix, "mod.py"), "w", encoding="utf-8") as f:
        f.write(FIXTURE)
    env = dict(os.environ, DECK_HOME=home, DECK_LIVE_URL="http://127.0.0.1:9", DECK_NO_AUTOSTART="1",
               DECK_NO_LAUNCH="1", CLAUDECODE="", CLAUDE_CODE_REMOTE="", CLAUDE_CONFIG_DIR=conf)
    out = []
    for typed, case, pattern, _, _ in rs:
        argv = [a.replace("{dir}", fix) for a in case.split()]
        try:
            p = subprocess.run(own("deck", *argv), cwd=ROOT, env=env, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=120)
        except (OSError, subprocess.SubprocessError) as e:
            out.append((typed, False, f"did not run: {e}"))
            continue
        if p.returncode:
            out.append((typed, False, f"exit {p.returncode}: {(p.stdout + p.stderr).strip()[-160:]}"))
        elif not re.search(pattern, p.stdout, re.M):
            out.append((typed, False, f"printed {p.stdout.strip()[:120]!r}, expected /{pattern}/"))
        else:
            out.append((typed, True, ""))
    return out


def check() -> dict:
    rs = rows()
    pinned = {head(r[0]) for r in rs}
    mds = claude_mds()
    blocks = {}
    for p, t in mds:
        if os.path.dirname(p) != ROOT:
            blocks.setdefault(hashlib.sha1(t.encode()).hexdigest()[:8], []).append(os.path.basename(os.path.dirname(p)))
    return {"cases": run_cases(rs),
            "holders": [(t, path, name) for t, _, _, path, name in rs if not holder_ok(path, name)],
            "unpinned": sorted({(os.path.basename(os.path.dirname(p)), c) for p, c in named(mds)
                                if head(c) not in pinned}),
            "blocks": blocks}


def text(r: dict) -> str:
    out = [f"contract: {len(r['cases'])} commands pinned in docs/CONTRACT.md"]
    out += [f"  {'ok  ' if ok else 'FAIL'} {t}" + (f"  ({why})" if why else "") for t, ok, why in r["cases"]]
    out += [f"  FAIL {t}: holder {p} no longer defines {n}" for t, p, n in r["holders"]]
    out += [f"  FAIL {repo}/CLAUDE.md tells sessions to run `{c}`, which the contract does not pin" for repo, c in r["unpinned"]]
    b = r["blocks"]
    if b:
        n = sum(len(v) for v in b.values())
        out.append(f"Deck block: {n} repos here, " + ("one version" if len(b) == 1 else
                   f"{len(b)} versions: " + "; ".join(f"{', '.join(v)}" for v in sorted(b.values(), key=len))))
    out.append("CONTRACT HOLDS" if ok(r) else "CONTRACT BROKEN")
    return "\n".join(out)


def ok(r: dict) -> bool:
    return all(c[1] for c in r["cases"]) and not r["holders"] and not r["unpinned"]
