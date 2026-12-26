"""manual.py: does GithubMaster do what its own instructions say? Its documents, taken at their word.

Every command written in a document (a code block's line, or a backticked command) is read, never run:

    python -B manual.py gone         commands and paths that no longer exist: a script, a flag its script never mentions, a `ghm` word
    python -B manual.py refused      each command told to every guard and check: which of GHM's guards refuse GHM's own instructions
    python -B manual.py numbers      "N checks", "N pieces" and the like in the documents, next to what is there today
    python -B manual.py --selftest

Left out: research, notes, handoffs, copied sources and archived pieces, which say what was true on their day; the skills in
.claude, mostly other people's; and the free plugin, whose `ghm` is another command. A path under .claude/ is not checked: a
piece's page speaks of the project it is installed in.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATED = re.compile(r"^\.claude/skills/|^apps/free-plugin/|(^|/)(evals|research|vaults|handoffs|memory|archived|graphify-out|sources|lab|cloud-environment|drafts|\d{4}-\d\d-\d\d[^/]*)(/|$)|INCIDENTS|PROOF\.md|CHANGELOG|NOTICE")
HEADS = ("python", "python3", "py", "git", "ghm", "gh", "bash", "sh", "node", "npm", "pip", "curl", "rm", "claude", "cp", "mv")
HOLDER = re.compile(r"[<>\[\]{}…]|\.\.\.|\b[A-Z]{3,}\b|\$|\*|\bpath/to\b")       # a placeholder, for the reader to fill in
UNITS = r"(checks|pieces|stacks|presets|proofs|kinds|guards|kits|skills|commands)"


def documents() -> list[str]:
    names = subprocess.run(["git", "-C", str(ROOT), "ls-files", "*.md"], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    return [n for n in names if not DATED.search(n)]


def orders(text: str) -> list[tuple[int, str]]:
    """[(line number, command)] a document gives, in code blocks and in backticks."""
    out, fenced = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        for said in [line.strip()] if fenced else re.findall(r"`([^`]+)`", line):
            said = re.sub(r"\s{2,}#.*|\s+#\s.*", "", re.sub(r"^(\$|>|PS>)\s+", "", said)).strip()
            if said.split(" ")[0] in HEADS and " " in said:
                out.append((n, said))
    return out


def with_neighbours(home: Path) -> str:
    """A script's text with that of the modules beside it, where a flag may be read."""
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in [home, *home.parent.glob("*.py")] if p.is_file())


def spoken() -> set[str]:
    """The words `ghm` answers to."""
    source = (ROOT / "loadout" / "ghmGHM.py").read_text(encoding="utf-8")
    return set(re.findall(r"""["']([a-z][\w-]+)["']""", source))


def missing(command: str, doc: str, ghm: set[str]) -> str:
    """Why this command cannot work as written, or ""."""
    parts = re.split(r"\s*(?:&&|\|\||;|\|)\s*", command)
    for part in parts:
        words = part.split()
        if not words:
            continue
        if words[0] == "ghm" and len(words) > 1 and re.fullmatch(r"[a-z][\w-]+", words[1]) and words[1] not in ghm:
            return f"ghm has no word {words[1]}"
        script = next((w for w in words[1:] if w.endswith((".py", ".sh", ".js")) and "/" in w.replace("\\", "/")), "") if words[0] in HEADS[:3] + ("bash", "sh", "node") else ""
        if not script or script.startswith(".claude/") or HOLDER.search(script) or script.startswith(("/", "~", "http")) or ":" in script:
            continue
        name = script.strip("\"'").replace("\\", "/")
        home = next((p for p in (ROOT / name, ROOT / Path(doc).parent / name) if p.is_file()), None)
        if home is None:
            return f"no {name}"
        text = with_neighbours(home)
        for flag in re.findall(r"(?<=\s)--[a-z][\w-]+", part.split(script, 1)[1]):
            if flag not in text and flag[2:] not in text:
                return f"{home.name} never mentions {flag}"
    return ""


def gone() -> list[tuple[str, int, str, str]]:
    ghm, out = spoken(), []
    for doc in documents():
        text = (ROOT / doc).read_text(encoding="utf-8", errors="replace")
        for n, said in orders(text):
            why = missing(said, doc, ghm)
            if why:
                out.append((doc, n, said, why))
        for n, line in enumerate(text.splitlines(), 1):
            for path in re.findall(r"`((?:loadout|workshop|config|apps|install)/[\w./-]+)`", line):
                if not (ROOT / path).exists() and not subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", path]).returncode == 0:
                    out.append((doc, n, path, "no such path"))
            for path in re.findall(r"\]\(([\w./-]+)(?:#[\w-]*)?\)", line):
                if not (ROOT / Path(doc).parent / path).exists() and not (ROOT / path).exists():
                    out.append((doc, n, path, "a link to nothing"))
    return out


def refused() -> tuple[int, dict[str, list[tuple[str, str]]]]:
    """(commands told, {piece: [(command, its words)]}) for what each guard and check stops."""
    import tank
    told = sorted({said for doc in documents() for _, said in orders((ROOT / doc).read_text(encoding="utf-8", errors="replace")) if not HOLDER.search(said)})

    def judge(piece: Path) -> list | None:
        with tank.filled([piece]) as t:
            if t is None or not any(tank.matches(g.get("matcher") or "", "Bash") for g in t.hooks.get("PreToolUse", [])):
                return None
            out = []
            for n, said in enumerate(told):
                t.fresh(f"m{n}")
                out += [(said, words) for _, did, words in t.tell({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": said}})
                        if did in ("deny", "ask")][:1]
            return out

    homes = [p for p in tank.pieces([]) if {"guards", "checks"} & set(p.parts)]
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        return len(told), {p.name: got for p, got in zip(homes, pool.map(judge, homes)) if got is not None}


def numbers() -> dict[str, list[tuple[str, int, str]]]:
    """{unit: [(document, line, the words around the number)]}."""
    out = defaultdict(list)
    for doc in documents():
        for n, line in enumerate((ROOT / doc).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for got in re.finditer(r"\b(?:all )?(\d[\d,]*) (?:\w+ )?" + UNITS + r"\b", line):
                if int(got[1].replace(",", "")) > 4:
                    out[got[2]].append((doc, n, line[max(0, got.start() - 40):got.end() + 30].strip()))
    return out


def selftest() -> int:
    text = "Run `git status --short` now.\n```\n$ python -B a/b.py --x   # why\nplain words\n```\n`one` `ghm`\n"
    assert orders(text) == [(1, "git status --short"), (3, "python -B a/b.py --x")], orders(text)
    me = "workshop/research/2026-12-26_wave-system/manual.py"
    unknown = "--" + "qx" * 3
    assert missing(f"python -B {me} --selftest", "README.md", set()) == "" and missing(f"python -B {me} {unknown}", "README.md", set()) == f"manual.py never mentions {unknown}"
    assert missing("python -B loadout/not_here.py", "README.md", set()) == "no loadout/not_here.py"
    assert missing("ghm flurb", "README.md", {"apply"}) == "ghm has no word flurb" and missing("python -B <folder>/x.py", "README.md", set()) == ""
    print("MANUAL OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if argv == ["gone"]:
        for doc, n, said, why in gone():
            print(f"{doc}:{n}: {why}   [{said[:110]}]")
    elif argv == ["refused"]:
        count, got = refused()
        print(f"{count} commands from the documents, told to {len(got)} guards and checks")
        for name, stopped in sorted(got.items(), key=lambda kv: -len(kv[1])):
            for said, words in stopped:
                print(f"{name}: {said[:120]}\n      {' '.join(words.split())[:160]}")
        print(f"{sum(not s for s in got.values())} refused none")
    elif argv == ["numbers"]:
        for unit, rows in sorted(numbers().items()):
            print(unit)
            for doc, n, words in rows:
                print(f"    {doc}:{n}: {words}")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
