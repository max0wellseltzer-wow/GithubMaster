"""Start layers: a few lines added to a session's start context, one SessionStart hook each.

    python -S -B layers.py atlas|ledger|proof|recap|finish|steps|shelf     (as a hook: prints the layer for the session to read)
    python -S -B layers.py --selftest

atlas   the repo's files and their top-level defs (git ls-files *.py), at most 6,000 characters; a big repo gets
        its folders with file counts instead.
ledger  rulings, decisions and corrections go word for word to .claude/LEDGER.md; the file is shown at every start.
proof   reproduce red before an edit, the same command green after.
recap   git log -8 and git status at start.
steps   the preset's own steps (.claude/preset.md), at every start. Without it, and without fractal.base, only the
        session that installs a preset is shown them (found 2027-01-01 on keel).
shelf   which of SHELF's skills are on this machine, and where: read from disk when one fits, so the Skill tool
        and its listing can stay off. A skill that is not here is not named, only counted (a cloud container
        without the brain repo beside it lacks most). Beside means beside the main checkout too, for a worktree.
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
        if os.path.exists(f) and os.path.samefile(f, __file__):    # this hook's own copy is setup, not the repo's code
            continue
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


def steps() -> str:
    path = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR") or ".", ".claude", "preset.md")
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()[:CAP].strip()


SHELF = {"Work": ("systematic-debugging test-driven-development writing-plans code-review verification-before-completion "
                  "webapp-testing frontend-design deep-research humanizer merge-queue already-done bet-first "
                  "beginner-steps librarian").split(),
         "Odd angles, when stuck or asked": ("steelman what-if-oracle dream-recombination chaos-sensitivity-check "
                                             "attention-residue mycologist audiologist primordial-soup-other-side").split()}


MISSING = "Most come with the brain repo, the rest with GithubMaster, checked out beside this one."


def shelf_roots() -> list:
    here = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    roots = [os.path.join(here, ".claude", "skills"), os.path.join(here, "skill-library")]
    try:
        common = git("-C", here, "rev-parse", "--git-common-dir").strip()   # may be relative to here
    except OSError:                                    # no git on this machine: only the folders beside this one
        common = ""
    for repo in dict.fromkeys([here] + ([os.path.dirname(os.path.normpath(os.path.join(here, common)))] if common else [])):
        beside = os.path.dirname(repo)
        roots += [os.path.join(beside, "brain", "skill-library"), os.path.join(beside, "GithubMaster", ".claude", "skills")]
    roots.append(os.path.join(os.path.expanduser("~"), ".claude", "skills"))
    return roots + (["C:/brain/skill-library", "C:/GithubMaster/.claude/skills"] if os.name == "nt" else [])


def shelf(roots=None) -> str:
    used, out, gone = [], [], 0
    roots = shelf_roots() if roots is None else roots
    for group, names in SHELF.items():
        found = []
        for name in names:
            root = next((r for r in roots if os.path.isfile(os.path.join(r, name, "SKILL.md"))), None)
            gone += root is None
            if root:
                if root not in used:
                    used.append(root)
                found.append(f"{name}[{chr(65 + used.index(root))}]")
        if found:
            out.append(f"{group}: " + ", ".join(found))
    if not out:
        return f"SHELF: none of its {gone} skills are on this machine. {MISSING}"
    where = "; ".join(f"{chr(65 + i)} = {r.replace(os.sep, '/')}" for i, r in enumerate(used))
    if gone:
        out.append(f"{gone} more are not on this machine. {MISSING}")
    return f"SHELF: when a skill fits the task, Read <folder>/<name>/SKILL.md and follow it. {where}\n" + "\n".join(out)


LAYERS = {"atlas": atlas, "ledger": ledger, "proof": proof, "recap": recap, "finish": finish, "steps": steps,
          "shelf": shelf}


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        here, project = os.getcwd(), os.environ.pop("CLAUDE_PROJECT_DIR", None)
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
            bad += ["steps speaks with no preset"] * (steps() != "")
            with open(".claude/preset.md", "w", encoding="utf-8") as fh:
                fh.write("PRESET x\nlast step\n")
            bad += ["steps does not show the preset"] * (steps() != "PRESET x\nlast step")
            bad += ["an empty shelf does not say so"] * ("none of its 22 skills" not in shelf(["none"]))
            os.makedirs("lib/steelman")
            with open("lib/steelman/SKILL.md", "w", encoding="utf-8") as fh:
                fh.write("x")
            bad += ["shelf does not name just the one that is here"] * (
                "steelman[A]" not in shelf(["none", "lib"]) or "A = lib" not in shelf(["none", "lib"]) or "librarian" in shelf(["lib"]))
            bad += ["shelf does not count what is missing"] * ("21 more are not" not in shelf(["lib"]))
            os.makedirs("lib2/librarian")
            with open("lib2/librarian/SKILL.md", "w", encoding="utf-8") as fh:
                fh.write("x")
            two = shelf(["lib2", "lib"])
            bad += ["a second folder gets the wrong letter"] * ("librarian[A]" not in two or "steelman[B]" not in two or "B = lib" not in two)
            os.makedirs("all/repo")
            as_user = ["git", "-C", "all/repo", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.hooksPath="]
            subprocess.run(["git", "init", "-q", "all/repo"], check=True)
            subprocess.run([*as_user, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
            subprocess.run([*as_user, "worktree", "add", "-q", "deep/er/tree"], check=True, capture_output=True)
            os.environ["CLAUDE_PROJECT_DIR"] = os.path.abspath("all/repo/deep/er/tree")
            near = {os.path.realpath(r) for r in shelf_roots()}
            bad += ["a worktree misses the repos beside its main checkout"] * (
                os.path.realpath("all/brain/skill-library") not in near)
            bad += ["steps reads the folder it runs in, not the project"] * (steps() != "")
            del os.environ["CLAUDE_PROJECT_DIR"]
            real = git
            try:
                globals()["git"] = lambda *a: (_ for _ in ()).throw(FileNotFoundError("git"))
                beside = os.path.join(os.path.dirname(os.path.abspath(".")), "brain", "skill-library")
                bad += ["no git: the shelf misses the repos beside this one"] * (beside not in shelf_roots())
            except OSError:
                bad.append("no git on the machine stops the shelf")
            finally:
                globals()["git"] = real
            bad += ["the shelf is not 22 skills"] * (len({n for g in SHELF.values() for n in g}) != 22)
            bad += ["recap misses the tree"] * ("uncommitted" not in recap() and "clean tree" not in recap())
        finally:
            os.chdir(here)
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
            if project is not None:
                os.environ["CLAUDE_PROJECT_DIR"] = project
    for item in bad:
        print("  " + item)
    print("START LAYERS FAILED" if bad else "START LAYERS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if name in LAYERS:
        sys.stdout.reconfigure(encoding="utf-8")       # a Windows pipe is cp1252: one odd letter would lose the layer
        text = LAYERS[name]()
        if text:
            print(text)
