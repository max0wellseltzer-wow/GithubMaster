"""Lists tracked code and .md files that no other tracked file names: candidates to delete or to link.

    python -S -B .claude/hooks/orphans_unref.py [repo]
    python orphans_unref.py --selftest

A file counts as named when another tracked text file, of any kind, holds its file name, or (code) its stem: as an
import, as a quoted word in code (a plug-in loaded by name), or as a word in a script or settings file (`python -m
tools.nightly`). A stem in a sentence is no use of it. Files over BIG bytes are not read. Skipped: README.md,
CLAUDE.md and other files a tool knows by name, .claude/ and .github/, entry points (`if __name__ ==`), install.py,
tests, config files and __init__.py.
A hit is a question, not a verdict: a file run by hand or by a tool outside the repo looks the same.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CODE = (".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs")
MARKUP = (".vue", ".svelte", ".astro", ".html", ".htm")                      # they import code too
WIRING = (".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd", ".yml", ".yaml", ".toml", ".cfg", ".ini", ".json", ".jsonc", "")
BIG, WIRED = 2_000_000, 100_000                    # a longer settings file is data: its words say nothing
IMPORT = re.compile(r"^\s*(?:from|import)\s+([^\n#;(]*(?:\([^)]*\))?)|(?:from|require\(|import\()\s*['\"]([^'\"]+)", re.M)
QUOTED = re.compile(r"['\"`]([\w./\\-]+)['\"`]")
NAMES = re.compile(r"[\w.-]+")
SKIP = re.compile(r"(^|/)(\.claude|\.github|(README|CLAUDE|AGENTS|GEMINI|CHANGELOG|CONTRIBUTING|SECURITY|CODE_OF_CONDUCT|SKILL)\.md|"
                  r"install\.py|__init__\.py|__main__\.py|conftest\.py|test_[^/]*|[^/]*_test\.[a-z]+|"
                  r"[^/]*\.test\.[a-z]+|tests?|config)(/|$)")


def orphans(top: Path) -> list:
    named, stems, ask = {}, {}, {}                 # word -> the files (two are enough) that hold it; the files asked about
    read = []
    for f in kit.git(top, "ls-files").splitlines():
        if f.startswith(".claude/moments/"):       # GithubMaster's sleeping pieces name many files that are none of this project's
            continue
        path, kind = top / f, Path(f).suffix.lower()
        try:
            if not path.is_file() or path.stat().st_size > BIG:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if "\0" in text[:4000]:
            continue
        if f.endswith(CODE + (".md",)) and not SKIP.search(f) and "if __name__ ==" not in text:
            ask[f] = Path(f).name
        words = set(NAMES.findall(text))
        words |= {w.strip(".-") for w in words}
        held = set()
        if kind in CODE + MARKUP:
            held = {w for a, b in IMPORT.findall(text) for w in re.split(r"[^\w-]+", a or b)}
            held |= {w for q in QUOTED.findall(text) for w in re.split(r"[./\\]", q)}
        elif kind in WIRING and len(text) <= WIRED:
            held = {w for word in words for w in word.split(".")}
        for table, found in ((named, words), (stems, held)):
            for w in found:
                if len(table.setdefault(w, [])) < 2:
                    table[w].append(f)
        read.append(f)
    lone = []
    for f, name in ask.items():
        stem = Path(f).parent.name if Path(f).stem == "index" else Path(f).stem      # './cart' is cart/index.js
        who = named.get(name, []) + (stems.get(stem, []) if f.endswith(CODE) else [])
        if not NAMES.fullmatch(name):              # a space or a bracket in it: no single word, looked for as it stands
            who = [g for g in read if any(n in (top / g).read_text(encoding="utf-8", errors="replace") for n in (name, name.replace(" ", "%20")))]
        if not set(who) - {f}:
            lone.append(f)
    return sorted(lone)


def selftest() -> int:
    top = kit.sandbox()
    for name, text in {"used.py": "X = 1\n", "main.py": "import used\nprint(used.X)\n", "lonely.py": "Y = 2\n",
                       "notes.md": "see [a](docs/linked.md)\n", "docs/linked.md": "hi\n", "docs/lost.md": "hi\n", "pkg/tool.py": "Z = 3\n", "notes2.md": "run tool.py by hand\n",
                       "run.py": "if __name__ == '__main__':\n    pass\n", "tests/test_x.py": "pass\n"}.items():
        (top / name).parent.mkdir(exist_ok=True)
        (top / name).write_text(text, encoding="utf-8")
    kit.git(top, "add", ".")
    got = orphans(top)
    bad = ["missed lonely.py"] * ("lonely.py" not in got) + ["missed docs/lost.md"] * ("docs/lost.md" not in got)
    bad += [f"false orphan {f}" for f in got if f not in ("lonely.py", "docs/lost.md", "notes.md", "main.py", "notes2.md")]
    bad += ["pkg/tool.py, named by file name in a page, called an orphan"] * ("pkg/tool.py" in got)
    # named by a script, a CI file, a setting, a plug-in loader: each is a use; a word in a sentence or a name's tail is not
    for name, text in {"run.sh": "#!/bin/sh\npython tools/nightly.py\n", "tools/nightly.py": "A = 1\n", "tools/weekly.py": "A = 1\n",
                       ".github/workflows/w.yml": "run: python -m tools.weekly\n", "plugs/plug_a.py": "A = 1\n", "plugs/plug_b.py": "A = 1\n",
                       "loader.py": "import importlib\nif __name__ == '__main__':\n    importlib.import_module('plugs.' + 'plug_a')\n",
                       "setup.cfg": "entry = plugs.plug_b:main\n", "sweep.py": "A = 1\n", "talk.md": "we sweep daily; run.py, notes.md, notes2.md, main.py\n",
                       "CLAUDE.md": "rules\n", ".github/PULL_REQUEST_TEMPLATE.md": "x\n", "my notes.md": "x\n", "x y.md": "x\n", "z.txt": "[n](my%20notes.md)\n",
                       "a.py": "A = 1\n", "data.txt": "extra.py\n", "web/cart/index.js": "x\n", "web/shop.js": "import c from './cart'\nif __name__ == 1\n", "pic.bin": "\0sweep.py\n"}.items():
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_text(text, encoding="utf-8")
    kit.git(top, "add", ".")
    got = orphans(top)
    want = ["a.py", "docs/lost.md", "lonely.py", "sweep.py", "talk.md", "x y.md"]
    bad += [f"named in a script, CI file, setting or loader, or not: {got}, not {want}"] * (got != want)
    return kit.report("ORPHANS UNREF", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("repo", nargs="?", default=".")
    rows = orphans(Path(ask.parse_args().repo).resolve())
    print(f"[orphans] {len(rows)} tracked file(s) no other file names. A question, not a verdict: run by hand, or by a "
          "tool outside the repo, looks the same:")
    print("\n".join("  " + f for f in rows))
