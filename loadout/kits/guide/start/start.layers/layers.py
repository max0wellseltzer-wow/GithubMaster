"""Start layers: a few lines added to a session's start context, one SessionStart hook each.

    python -S -B layers.py atlas|ledger|proof|recap     (as a hook: prints the layer for the session to read)
    python -S -B layers.py --selftest

atlas   the repo's files and their top-level defs (git ls-files *.py), at most 6,000 characters; a big repo gets
        its folders with file counts instead.
ledger  rulings, decisions and corrections go word for word to .claude/LEDGER.md; the file is shown at every start.
proof   reproduce red before an edit, the same command green after.
recap   git log -8 and git status at start.
Measured 2026-12-17 (workshop/research/2026-12-17_start-layers): on lean-bone, atlas+ledger+proof held 9/9 on all
3 runs of a three-session held-out exam (haiku) where lean-bone alone fell to 7/9 once, for 1.5k start tokens.
"""
import ast
import os
import subprocess
import sys
from collections import Counter

CAP = 6000


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def atlas() -> str:
    files = [f for f in git("ls-files", "*.py").split() if "/tests/" not in "/" + f and not f.rsplit("/", 1)[-1].startswith("test")]
    out = []
    for f in files:
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                tree = ast.parse(fh.read())
        except (OSError, SyntaxError, ValueError):
            continue
        names = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))]
        out.append(f + (": " + " ".join(names[:12]) + (" ..." if len(names) > 12 else "") if names else ""))
    text = "\n".join(out)
    if len(text) > CAP:
        counts = Counter("/".join(f.split("/")[:2]) for f in files)
        text = "\n".join(f"{d}/ ({n} py files)" for d, n in sorted(counts.items()))[:CAP]
    return "REPO ATLAS (top-level defs per file; go straight to the right file):\n" + text if text else ""


def ledger() -> str:
    path = os.path.join(".claude", "LEDGER.md")
    said = ("LEDGER: every owner ruling, decision, correction and open item goes word for word into .claude/LEDGER.md the "
            "moment you learn it (a newer correction replaces the old line: was/now). Every later session is shown it.")
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as fh:
            said += "\n--- .claude/LEDGER.md ---\n" + fh.read()[-CAP:]
    return said


def proof() -> str:
    return ("PROOF: before editing, reproduce: find or write the failing test or command and run it (red). After the edit run "
            "the same command (green) and the nearest existing tests. Claim only what a command you ran shows.")


def recap() -> str:
    status = git("status", "--short").splitlines()
    return "RECAP:\n" + git("log", "--oneline", "-8") + ("uncommitted:\n" + "\n".join(status[:30]) if status else "clean tree")


def finish() -> str:
    return ("FINISH: when you resume work a session before you left, finish every open item it left (in .claude/LEDGER.md, "
            "a handoff or a plan) before you stop, and run the tests after the last one. Stop early only where the owner said to.")


LAYERS = {"atlas": atlas, "ledger": ledger, "proof": proof, "recap": recap, "finish": finish}


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        here = os.getcwd()
        os.chdir(tmp)
        try:
            subprocess.run(["git", "init", "-q"], check=True)
            os.makedirs("pkg")
            with open("pkg/mod.py", "w", encoding="utf-8") as fh:
                fh.write("def alpha():\n    pass\n\nclass Beta:\n    pass\n")
            subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "add", "-A"], check=True)
            bad += ["atlas misses a def"] * ("pkg/mod.py: alpha Beta" not in atlas())
            bad += ["ledger shows a file that is not there"] * ("--- .claude/LEDGER.md" in ledger())
            os.makedirs(".claude")
            with open(".claude/LEDGER.md", "w", encoding="utf-8") as fh:
                fh.write("R1: separator is ;")
            bad += ["ledger does not show the file"] * ("R1: separator is ;" not in ledger())
            bad += ["proof is empty"] * ("red" not in proof())
            bad += ["finish is empty"] * ("open item" not in finish())
            bad += ["recap misses the tree"] * ("uncommitted" not in recap() and "clean tree" not in recap())
        finally:
            os.chdir(here)
    for item in bad:
        print("  " + item)
    print("START LAYERS FAILED" if bad else "START LAYERS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if name in LAYERS:
        text = LAYERS[name]()
        if text:
            print(text)
