"""One-screen orientation for a newcomer, human or AI, to any repo: languages, folders, entry points, tests, README.

    python -S -B .claude/hooks/firstlook_repo.py [repo]
    python firstlook_repo.py --selftest

Prints at most about 30 lines: languages by line count, top folders with file counts and the first line of their
README, entry points (`if __name__ == "__main__"`, package.json scripts, Makefile targets), the likely test
command, and the first paragraph of README.md. Works on a folder that is not a git repo too.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LANG = {".py": "Python", ".js": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript",
        ".go": "Go", ".rs": "Rust", ".java": "Java", ".rb": "Ruby", ".c": "C", ".h": "C", ".cpp": "C++",
        ".cs": "C#", ".php": "PHP", ".sh": "Shell", ".md": "Markdown", ".kt": "Kotlin", ".swift": "Swift"}


def listing(top: Path) -> list:
    got = kit.git(top, "ls-files").splitlines()
    if got:
        return got
    found = []
    for here, dirs, names in os.walk(top):
        dirs[:] = sorted(d for d in dirs if d not in (".git", "node_modules", "__pycache__", ".venv"))
        found += [os.path.relpath(os.path.join(here, n), top).replace(os.sep, "/") for n in names]
    return found


def first(path: Path, para: bool = False) -> str:
    try:
        blocks = re.split(r"\n\s*\n", path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return ""
    for block in blocks:
        lines = [x.strip() for x in block.splitlines() if x.strip() and not x.lstrip().startswith(("#", "!", "[!", "<", "```"))]
        if lines:
            return " ".join(lines)[:300] if para else lines[0].lstrip("#> ")[:80]
    return ""


def look(top: Path) -> list:
    files, langs, dirs, entry = listing(top), {}, {}, []
    for f in files:
        path = top / f
        dirs[f.split("/")[0] if "/" in f else "."] = dirs.get(f.split("/")[0] if "/" in f else ".", 0) + 1
        lang = LANG.get(path.suffix.lower())
        try:
            text = path.read_text(encoding="utf-8", errors="replace") if lang or path.name in ("Makefile", "package.json") else ""
        except OSError:
            continue
        if lang:
            langs[lang] = langs.get(lang, 0) + text.count("\n")
            if re.search(r"""if\s+__name__\s*==\s*['"]__main__['"]""", text):
                entry.append(f)
    out = ["languages: " + ", ".join(f"{k} {v}" for k, v in sorted(langs.items(), key=lambda kv: -kv[1])[:6])]
    out += ["folders:"]
    for d, n in sorted(dirs.items(), key=lambda kv: -kv[1])[:8]:
        if d != ".":
            out.append(f"  {d}/  {n} files  {first(top / d / 'README.md')}")
    scripts = {}
    try:
        scripts = json.loads((top / "package.json").read_text(encoding="utf-8")).get("scripts", {})
    except (OSError, ValueError, AttributeError):
        pass
    make = re.findall(r"^([A-Za-z][\w-]*):", (top / "Makefile").read_text(encoding="utf-8", errors="replace"), re.M) \
        if (top / "Makefile").is_file() else []
    out.append("entry points: " + (", ".join(entry[:6]) + (" ..." if len(entry) > 6 else "") if entry else "none found"))
    if scripts:
        out.append("  package.json scripts: " + ", ".join(list(scripts)[:8]))
    if make:
        out.append("  make targets: " + ", ".join(make[:8]))
    test = ("npm test" if "test" in scripts else "make test" if "test" in make else "go test ./..." if (top / "go.mod").is_file()
            else "cargo test" if (top / "Cargo.toml").is_file()
            else "python -m pytest" if any(re.search(r"(^|/)(test_[^/]*|[^/]*_test)\.py$", f) for f in files) else "unknown")
    out.append("test: " + test)
    para = first(top / "README.md", para=True)
    return out + (["readme: " + para] if para else [])


def selftest() -> int:
    top = kit.sandbox()
    (top / "README.md").write_text("# Demo\n\nA tiny demo tool.\nSecond line.\n\nMore.\n", encoding="utf-8")
    (top / "src").mkdir()
    (top / "src" / "README.md").write_text("# src\n\nThe code.\n", encoding="utf-8")
    (top / "src" / "app.py").write_text('def f():\n    pass\n\nif __name__ == "__main__":\n    f()\n', encoding="utf-8")
    (top / "tests").mkdir()
    (top / "tests" / "test_app.py").write_text("pass\n", encoding="utf-8")
    (top / "package.json").write_text('{"scripts": {"test": "jest", "build": "tsc"}}', encoding="utf-8")
    kit.git(top, "add", ".")
    text = "\n".join(look(top))
    bad = [f"missing {w}" for w in ("Python 6", "src/  2 files  The code.", "src/app.py", "npm test",
                                   "readme: A tiny demo tool. Second line.") if w not in text]
    bad += ["too long"] * (len(text.splitlines()) > 30)
    bare = Path(__import__("tempfile").mkdtemp())
    (bare / "x.go").write_text("package x\n", encoding="utf-8")
    bad += ["no-git folder not read"] * ("Go 1" not in "\n".join(look(bare)))
    # a folder with no git skips what is not the owner's code; make targets (8 at most); the test command by what is there
    (bare / "node_modules").mkdir()
    (bare / "node_modules" / "dep.go").write_text("package dep\n" * 9, encoding="utf-8")
    (bare / "Makefile").write_text("".join(f"t{n}:\n\techo\n" for n in range(10)) + "test:\n\techo\n", encoding="utf-8")
    plain = "\n".join(look(bare))
    bad += ["a no-git folder's node_modules was counted"] * ("Go 1\n" not in plain + "\n" and "Go 1," not in plain)
    bad += ["make targets were not cut at 8"] * ("  make targets: t0, t1, t2, t3, t4, t5, t6, t7\n" not in plain + "\n")
    bad += ["`make test`, the 11th target, was not the test command"] * ("test: make test" not in plain)
    (bare / "Makefile").unlink()
    (bare / "go.mod").write_text("module x\n", encoding="utf-8")
    bad += ["go.mod did not give `go test ./...`"] * ("test: go test ./..." not in "\n".join(look(bare)))
    (bare / "go.mod").unlink()
    bad += ["no test files gave a command"] * ("test: unknown" not in "\n".join(look(bare)))
    (bare / "x_test.py").write_text("pass\n", encoding="utf-8")
    bad += ["a _test.py file did not give pytest"] * ("test: python -m pytest" not in "\n".join(look(bare)))
    (bare / "README.md").write_text("# T\n\n" + "w" * 120 + "\n", encoding="utf-8")
    (bare / "d").mkdir()
    (bare / "d" / "README.md").write_text("# d\n\n" + "v" * 100 + "\n", encoding="utf-8")
    (bare / "d" / "f.py").write_text("pass\n", encoding="utf-8")
    bad += ["a folder's README line was not cut at 80"] * ("  d/  2 files  " + "v" * 80 + "\n" not in "\n".join(look(bare)) + "\n")
    return kit.report("FIRSTLOOK REPO", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print("\n".join(look(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())))
