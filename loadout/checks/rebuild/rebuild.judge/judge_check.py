"""Check: a small model says whether a new code file redoes a job an existing file already does. Installed by
rebuild.judge as .claude/hooks/judge_check.py and run by the gate (config/checks.txt). Standard library only.
The one piece in the loadout that spends tokens, so it is not in any start: install it where rebuilds hurt.

Names, copied bodies and islands are checked for free by the other pieces. What none of them can see is the
same job written again under new names and joined to the old code. No free check sees it either: measured
2026-11-16 on a real rebuild, a score of what code touches (imports, calls, strings) gave the rebuild 0.12 and
unrelated code 0.11. Only reading tells them apart.

Kept cheap on purpose:
    when   once, as a session ends, and only if a new code file of MIN_LINES or more has not been judged.
           A file is judged once per content: the verdict is kept in the git folder.
    what   never a whole file: each new file's docstring and names, and one line per existing file,
           the ones that share its words first. MAP_CHARS caps it.
    who    the small model (MODEL), one call, with no tools, hooks, plugins, skills or project settings.
           Measured: about 2,000 tokens of fixed cost and 2 seconds.
If the `claude` command is missing or the call fails, nothing is judged and the check passes: a check that
cannot run must not block.

A REDOES verdict fails the check until the new file is gone, changed, or Max allows it (one line in
config/twins-allowed.txt). The model can be wrong: the verdict names the existing file so a reader can see.

    --selftest   the logic, with the model replaced by a fixed answer; no call is made
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + ([] if HERE.parent.name == ".claude" else [str(HERE.parents[2] / "guards" / "dupes" / "dupes.graph")])   # installed: beside it, and no folder above is asked. In GithubMaster: its piece
import dupes_guard as guard  # noqa: E402

sys.path[1:1] = [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # hookkit: beside, or in GithubMaster
from hookkit import ask as _ask  # noqa: E402

MODEL = "haiku"
MIN_LINES = 40        # a smaller new file is not worth a call
MAX_FILES = 6         # new files per call; the rest wait for the next one
MAP_CHARS = 6000      # the existing-files list, cut here
VERDICTS = "judge-verdicts.json"
SYSTEM = ("You compare source files by the job they do. Answer with exactly one line for each NEW file and nothing "
          "else. Either  REDOES new-path = existing-path: why, in under 15 words   or  NEW new-path  . REDOES means "
          "a reader could delete the new file and call the existing one for the same job. Sharing a library, a "
          "file format or a helper is not the same job. When unsure, answer NEW.")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=guard.ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def about(rel: str) -> tuple[str, list]:
    """(what a file says it is, the names it defines): its docstring or leading comment, and its top names."""
    text = guard.read(guard.ROOT / rel)
    said = ""
    if rel.endswith(".py"):
        try:
            said = ast.get_docstring(ast.parse(text)) or ""
        except (SyntaxError, ValueError):
            pass
    if not said:
        lead = [line.strip(" /*#\t") for line in text.splitlines()[:12] if line.strip().startswith(("#", "//", "/*", "*"))]
        said = " ".join(line for line in lead if line and not line.startswith("!"))
    return " ".join(said.split()), list(dict.fromkeys(guard.TOP.findall(text)))


def new_files() -> list[str]:
    out = []
    for line in git("status", "--porcelain", "--untracked-files=all").splitlines():
        rel = line[3:].strip().strip('"').split(" -> ")[-1]
        parts = rel.split("/")
        if (line[:2] == "??" or line[0] == "A") and Path(rel).suffix in guard.CODE and not set(parts) & guard.SKIP \
                and not any(p.startswith(".") for p in parts) and (guard.ROOT / rel).is_file() \
                and not guard.allowed(rel, Path(rel).name, Path(rel).stem) \
                and not any(guard.allowed(parent.as_posix()) for parent in Path(rel).parents) \
                and sum(1 for row in guard.read(guard.ROOT / rel).splitlines() if row.strip()) >= MIN_LINES:
            out.append(rel)
    return sorted(out)


def prompt(pending: list[str], old: list[str]) -> str:
    """The new files in outline, and the existing files one line each, the ones sharing their words first."""
    outlines, want = [], set()
    for rel in pending:
        said, names = about(rel)
        outlines.append(f"### {rel}\nsays: {said[:400] or '(nothing)'}\ndefines: {', '.join(names[:25]) or '(nothing)'}")
        want |= {w for name in [Path(rel).stem, *names, *said.split()[:60]] for w in guard.sequence(name) if len(w) > 3}
    rows = []
    for rel in old:
        said, names = about(rel)
        have = {w for name in [Path(rel).stem, *names] for w in guard.sequence(name)}
        rows.append((-len(want & have), rel, f"{rel}: {said[:110]} [{', '.join(names[:6])}]"))
    listed, used = [], 0
    for _, _, row in sorted(rows):
        if used + len(row) > MAP_CHARS:
            break
        listed.append(row)
        used += len(row)
    return "EXISTING FILES\n" + "\n".join(listed) + "\n\nNEW FILES\n" + "\n\n".join(outlines) + "\n"


def ask(text: str, system: str = SYSTEM) -> str | None:
    """One call to the small model with nothing loaded but `system` (hookkit.ask, the shape measured here first:
    ~2,000 tokens fixed, 2 s; 270 s timeout, Max 2026-11-17: three times 90). None if it could not be made."""
    return _ask(text, system=system, model=MODEL, timeout=270)


def check() -> int:
    new = new_files()
    if not new:
        return 0
    store = Path(git("rev-parse", "--absolute-git-dir").strip() or guard.ROOT) / VERDICTS
    kept = json.loads(guard.read(store) or "{}")
    marks = {rel: hashlib.sha1((guard.ROOT / rel).read_bytes()).hexdigest() for rel in new}
    pending = [rel for rel in new if marks[rel] not in kept][:MAX_FILES]
    if pending:
        old = sorted(p.relative_to(guard.ROOT).as_posix() for p in guard.live() if p.suffix in guard.CODE)
        old = [rel for rel in old if rel not in new]
        answer = ask(prompt(pending, old)) if old else ""
        if answer is None:
            print("judge_check: the small model could not be reached, so nothing was judged.")
        else:
            judged = {} if old else dict.fromkeys(pending, "NEW")     # nothing here yet to redo
            for line in answer.replace("*", "").replace("`", "").splitlines():
                head, _, why = line.partition(":")
                parts = head.split()
                if len(parts) == 4 and parts[0] == "REDOES" and parts[2] == "=" and parts[1] in pending and parts[3] in old:
                    judged[parts[1]] = f"{parts[3]}:{why}"
                elif len(parts) > 1 and parts[0] == "NEW" and parts[1].rstrip(".,") in pending:
                    judged.setdefault(parts[1].rstrip(".,"), "NEW")
            kept.update({marks[rel]: verdict for rel, verdict in judged.items()})
            unread = [rel for rel in pending if rel not in judged]      # no verdict kept: asked again next time
            if unread:
                print("judge_check: no clear answer, so not judged: " + ", ".join(unread))
            if store.parent.is_dir():
                store.write_text(json.dumps(kept), encoding="utf-8")
    found = [(rel, kept[marks[rel]]) for rel in new if kept.get(marks[rel], "NEW") != "NEW"]
    found = [(rel, verdict) for rel, verdict in found if (guard.ROOT / verdict.split(":")[0]).is_file()]
    if not found:
        return 0
    for rel, verdict in found:
        existing, _, why = verdict.partition(":")
        print(f"REDOES: {rel} does the job {existing} already does:{why}")
    print("A small model read the outlines and can be wrong, so read the existing file yourself. If it does the job, "
          "use or extend it and delete the new one. If the new file really does something else, say what in its "
          f"docstring and it will be read again. A deliberate second build is {guard.OWNER}'s decision: one line in {guard.ALLOWED}.")
    return 1


def selftest() -> int:
    import contextlib
    import io
    global ask
    filler = "".join(f"    step_{i} = value + {i}\n" for i in range(45))
    real, calls = ask, []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = guard.ROOT = Path(tmp).resolve()
        (root / "src").mkdir()
        (root / "config").mkdir()
        (root / "src/price_store.py").write_text('"""Load prices."""\ndef load_prices(value):\n' + filler + "    return value\n", encoding="utf-8")
        # 2026-12-04: a fixture repo must not take the machine's signing, hooks, template or line-end config
        for args in (["init", "-q", "--template="], ["add", "."], ["commit", "-qm", "x"]):
            subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
                            "-c", "core.safecrlf=false", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, capture_output=True)

        def run(answer):
            def fake(text):
                calls.append(text)
                return answer
            globals()["ask"] = fake
            with contextlib.redirect_stdout(io.StringIO()):
                return check()

        (root / "src/quote_cache.py").write_text('"""Fetch quotes."""\ndef fetch_quotes(value):\n' + filler + "    return value\n", encoding="utf-8")
        cases = [("the model cannot be reached", run(None), 0),
                 ("a verdict naming a file that does not exist", run("REDOES src/quote_cache.py = src/nothing.py: same"), 0)]
        (root / "src/quote_cache.py").write_text('"""Fetch quotes again."""\ndef fetch_quotes(value):\n' + filler + "    return value\n", encoding="utf-8")
        cases.append(("a new file the model says redoes an old one", run("REDOES src/quote_cache.py = src/price_store.py: both load prices"), 1))
        asked = len(calls)
        cases += [("the same file again fails", run("NEW src/quote_cache.py"), 1),
                  ("and is not sent to the model twice", len(calls), asked)]
        (root / "src/quote_cache.py").write_text('"""Fetch quotes, a third time."""\ndef fetch_quotes(value):\n' + filler + "    return value\n", encoding="utf-8")
        cases += [("an answer that cannot be read", run("Sorry, I cannot tell. It may REDOES something."), 0),
                  ("is not kept as NEW: the file is asked about again", run("**REDOES** src/quote_cache.py = `src/price_store.py`: both load prices"), 1)]
        (root / "src/quote_cache.py").write_text('"""Something new."""\ndef fetch_news(value):\n' + filler + "    return value\n", encoding="utf-8")
        asked = len(calls)
        cases += [("a new file the model says is new", run("NEW src/quote_cache.py."), 0), ("stays judged", run("no answer"), 0),
                  ("with one call", len(calls), asked + 1)]
        (root / guard.ALLOWED).write_text("quote_cache\n", encoding="utf-8")
        cases.append(("a second build the owner allowed", run("REDOES src/quote_cache.py = src/price_store.py: same"), 0))
        (root / guard.ALLOWED).unlink()
        (root / "src/quote_cache.py").write_text("def tiny(value):\n    return value\n", encoding="utf-8")
        asked = len(calls)
        cases += [("a small new file", run("REDOES src/quote_cache.py = src/price_store.py: same"), 0),
                  ("is never sent to the model", len(calls), asked),
                  ("the outline sent holds the docstring, not the body", "step_3" in "".join(calls), False)]
        problems = [f"{label}: wanted {want}, got {got}" for label, got, want in cases if got != want]
    ask = real
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("JUDGE CHECK " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if "--selftest" in sys.argv else check())
