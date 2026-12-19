"""When a prompt uses a word the README defines, the session is told what the owner means by it.

    UserPromptSubmit hook:  python -S -B .claude/hooks/guide_terms.py
    python guide_terms.py --selftest

Reads the checkout's README.md tables whose header is `| Word | Means |` (any case). A prompt that uses one of
the words (whole word, any case) gets "[guide.terms] <word>: <means>", one line each, at most 5. The table is
cached in the git folder (guide-terms.json) by the README's mtime. Silent otherwise.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "guide-terms.json"
MOST = 5


def terms(top: Path) -> dict:
    readme = top / "README.md"
    try:
        stamp = readme.stat().st_mtime_ns
    except OSError:
        return {}
    cached = kit.load(top, STATE)
    if cached.get("mtime") == stamp:
        return cached.get("terms", {})
    found, inside = {}, False
    for line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and len(cells) >= 2:
            if [c.lower() for c in cells[:2]] == ["word", "means"]:
                inside = True
            elif inside and not set("".join(cells[:2])) <= set("-: "):
                found[cells[0].strip("`*_ ")] = cells[1]
        else:
            inside = False
    kit.save(top, STATE, {"mtime": stamp, "terms": found})
    return found


def reply(ev: dict) -> dict | None:
    said = kit.prompt(ev)
    table = terms(kit.root(ev)) if said else {}
    hit = [f"[guide.terms] {w}: {m}" for w, m in table.items() if w and re.search(rf"(?<!\w){re.escape(w)}(?!\w)", said, re.I)]
    return kit.context("UserPromptSubmit", "\n".join(hit[:MOST])) if hit else None


def selftest() -> int:
    top = kit.sandbox()
    (top / "README.md").write_text("# t\n\n| Word | Means |\n|---|---|\n| piece | one thing added |\n"
                                   "| Island | a file nothing uses |\n\n| Other | x |\n|---|---|\n| zed | no |\n", encoding="utf-8")
    ask = lambda p: ((reply({"prompt": p, "cwd": str(top)}) or {}).get("hookSpecificOutput", {})).get("additionalContext", "")
    bad = ["definition missing"] * ("[guide.terms] piece: one thing added" not in ask("Add a PIECE"))
    bad += ["second word missing"] * ("island: " in ask("island and piece").lower() and "Island: a file" not in ask("island"))
    bad += ["partial word matched"] * bool(ask("pieces everywhere"))
    bad += ["other table read"] * bool(ask("zed"))
    bad += ["cache not kept"] * (kit.load(top, STATE).get("terms", {}).get("piece") != "one thing added")
    bad += ["spoke with no word"] * bool(ask("hello"))
    import os
    many = kit.sandbox()
    (many / "README.md").write_text("| Word | Means |\n|---|---|\n" + "".join(f"| w{n} | m{n} |\n" for n in range(8)), encoding="utf-8")
    said = ((reply({"prompt": "w0 w1 w2 w3 w4 w5 w6 w7", "cwd": str(many)}) or {}).get("hookSpecificOutput", {})).get("additionalContext", "")
    bad += [f"{MOST} words at most, got {said.count('[guide.terms]')}"] * (said.count("[guide.terms]") != MOST)
    bad += ["the first five were not the ones given"] * ("w4:" not in said or "w5:" in said)
    stamp = (many / "README.md").stat().st_mtime_ns
    (many / "README.md").write_text("| Word | Means |\n|---|---|\n| fresh | new |\n" + "x" * 30, encoding="utf-8")
    os.utime(many / "README.md", ns=(stamp, stamp))          # same README time: the cached table is used, not re-read
    cached = ((reply({"prompt": "w0 fresh", "cwd": str(many)}) or {}).get("hookSpecificOutput", {})).get("additionalContext", "")
    bad += ["the table was re-read though the README time did not change"] * ("w0:" not in cached or "fresh" in cached)
    os.utime(many / "README.md", ns=(stamp + 5_000_000_000, stamp + 5_000_000_000))
    again = ((reply({"prompt": "w0 fresh", "cwd": str(many)}) or {}).get("hookSpecificOutput", {})).get("additionalContext", "")
    bad += ["a changed README was not re-read"] * ("fresh: new" not in again or "w0" in again)
    bare = kit.sandbox()
    bad += ["spoke with no README, or died"] * (reply({"prompt": "piece", "cwd": str(bare)}) is not None)
    home = HERE / "install.py"       # in GithubMaster: the installer copies the tool and hookkit and wires the hook
    if home.is_file():
        import subprocess, tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("guide_terms.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8") if (repo / ".claude" / "settings.json").is_file() else ""
        bad += ["install did not wire the hook"] * ("guide_terms.py" not in settings)
    return kit.report("GUIDE TERMS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
