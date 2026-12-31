"""edit.near: an Edit whose old text is not in the file, but nearly is, is answered with the file's own text; so is a sed -i that matches nothing.

    PreToolUse hook (Edit|MultiEdit|Bash):  python -S -B .claude/hooks/edit_near.py --hook
    python edit_near.py --near <file> < old_text      the text it would hand back
    python edit_near.py --selftest

Claude Code answers such an Edit with "String to replace not found in file" and the old text again: nothing about what
the file does hold, so the session reads the file once more and tries again. This hook answers first, with the same
refusal (the Edit was going to fail) plus the exact lines, so the next call lands:
    spacing   one place matches once spaces are set aside: tabs for spaces, another indent, trailing blanks, or Read's
              own line numbers copied along. It hands back the file's text, and new_string moved to the same indent.
    wording   no place matches, but one block is clearly the one meant (NEAR alike, line by line, and MARGIN ahead of
              the next best). It hands back that block and where it is; new_string is the session's to redo.
Anything else (no close block, two that are as close, a file over MAX_LINES, more than MOST characters to hand back)
passes, and Claude Code's own error stands. An Edit whose old text is in the file always passes. So the worst case is
the failure there would have been anyway. Curly quotes pass too: Claude Code matches those by itself.

A `sed -i s/old/new/` whose old text is in none of the files it names changes nothing and says nothing: exit 0, no output,
and the session goes on as if it had. It is refused too (sed_misses), with the nearest line when one is near. Only when it
is sure: one plain `s` command that starts the line, with no regular expression in it beyond `.`, `^` and `$`, on files that
are there now. Anything else passes.

Why: Deck's `editfix` brace rewrote the Edit (updatedInput); in a real session on Max's PC, 2026-12-09, Claude
Code ignored that and the Edit failed, so this refuses with the exact text instead. On
2026-12-24 Claude Code 2.1.358 failed both plain cases tried (a two-space slip, spaces for tabs). The `wording` half is
new here. Built 2026-12-24 (workshop/research/2026-12-24_deck-ideas/edits.md has the measurement).
The sed half is from the crime scene wave of 2026-12-26: acted out, no piece noticed it.
Cost: 0 bytes at start; one python -S run per Edit or command; tokens only in place of a failed Edit. Standard library only.
"""

from __future__ import annotations

import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MAX_LINES, MOST, NEAR, MARGIN = 6000, 3000, 0.82, 0.08
NUMBERED = re.compile(r"^\s*\d+(?:\t|\u2192)")
CURLY = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


def lead(line: str) -> str:
    return line[:len(line) - len(line.lstrip(" \t"))]


def width(space: str) -> int:
    return len(space.expandtabs(4))


def bare(line: str) -> str:
    return " ".join(line.split())


def spacing(rows: list, want: list) -> tuple | None:
    """(first row, rows long) of the one place whose lines are the wanted ones, spaces aside. Blank lines count."""
    keys = [bare(x) for x in want]
    if not any(keys):
        return None
    all_keys = [bare(x) for x in rows]
    hits = [i for i in range(len(rows) - len(keys) + 1) if all_keys[i:i + len(keys)] == keys]
    return (hits[0], len(keys)) if len(hits) == 1 else None


def wording(rows: list, want: list) -> tuple | None:
    """(first row, rows long, likeness) of the one block most like the wanted text, or None when none stands out."""
    keys = [bare(x) for x in want]
    solid = [k for k in keys if len(k) > 3]
    if not solid or len("".join(keys)) < 24:
        return None                                   # too little text for likeness to mean anything
    all_keys = [bare(x) for x in rows]
    whole = {k: [] for k in solid}
    for i, key in enumerate(all_keys):
        if key in whole:
            whole[key].append(i)
    n, starts = len(keys), set()
    for at, key in enumerate(keys):                   # only where a line of it is, or nearly is: the rest cannot win
        places = whole.get(key, [])
        starts |= {i - at + d for i in places[:20] for d in (-1, 0, 1)}
    if not starts:
        first = max(solid, key=len)
        shift = keys.index(first)
        close = sorted(((SequenceMatcher(None, first, k, autojunk=False).quick_ratio(), i) for i, k in enumerate(all_keys) if len(k) > 3), reverse=True)[:12]
        starts = {i - shift for ratio, i in close if ratio > 0.7}
    text = "\n".join(keys)
    scored = []
    for i in starts:
        for size in {n, n - 1, n + 1}:
            if 0 <= i and size > 0 and i + size <= len(rows):
                scored.append((SequenceMatcher(None, text, "\n".join(all_keys[i:i + size]), autojunk=False).ratio(), i, size))
    if not scored:
        return None
    best = max(scored)
    rival = max((s for s, i, size in scored if i + size <= best[1] or i >= best[1] + best[2]), default=0)
    return (best[1], best[2], best[0]) if best[0] >= NEAR and best[0] - rival >= MARGIN else None


def inside(text: str, old: str) -> str:
    """The one stretch of `text`, not whole lines, that is `old` but for the kind or number of its spaces; else ""."""
    words = old.split()
    if len("".join(words)) < 8:
        return ""
    found = list(re.finditer(r"\s+".join(map(re.escape, words)), text))
    return found[0].group() if len(found) == 1 else ""


def moved(new: str, old: list, real: list) -> str:
    """new_string with the file's indent: each line keeps its own depth against the old text's first line."""
    pair = next(((o, r) for o, r in zip(old, real) if o.strip() and r.strip()), None)
    if not pair:
        return new
    shift = width(lead(pair[1])) - width(lead(pair[0]))
    tabs = any(lead(r).startswith("\t") for r in real if r.strip())
    out = []
    for line in new.split("\n"):
        deep = max(0, width(lead(line)) + shift) if line.strip() else 0
        out.append((("\t" * (deep // 4) + " " * (deep % 4)) if tabs else " " * deep) + line.lstrip(" \t") if line.strip() else "")
    return "\n".join(out)


def near(text: str, old: str, new: str) -> str:
    """What to say for an old text that is not in `text`; "" when there is nothing sure to say."""
    rows = text.split("\n")
    if len(rows) > MAX_LINES:
        return ""
    want = old.strip("\n").split("\n")
    numbered = all(NUMBERED.match(x) for x in want if x.strip()) and any(x.strip() for x in want)
    if numbered:
        want = [NUMBERED.sub("", x) for x in want]
        new = "\n".join(NUMBERED.sub("", x) for x in new.split("\n"))
    found = spacing(rows, want)
    if found:
        real = rows[found[0]:found[0] + found[1]]
        fixed = moved(new.strip("\n"), want, real)
        if len("\n".join(real)) + len(fixed) > MOST:
            return ""
        why = "carries Read's line numbers" if numbered and "\n".join(want) in text else "differs from the file only in spaces or tabs"
        return (f"old_string {why} (line {found[0] + 1}). Nothing was changed. Send the Edit again with exactly:\n"
                f"old_string:\n" + "\n".join(real) + f"\nnew_string:\n{fixed}")
    real = inside(text, "\n".join(want))
    if real:
        odd = sorted({f"U+{ord(ch):04X}" for ch in real if ch.isspace() and ch not in " \t\r\n"})
        return (f"old_string differs from the file only in its spaces{' (the file holds ' + ', '.join(odd) + ')' if odd else ''}. Nothing was changed. "
                f"Send the Edit again with this old_string, copied exactly:\n{real}")
    guess = wording(rows, want)
    if not guess:
        return ""
    real = rows[guess[0]:guess[0] + guess[1]]
    if len("\n".join(real)) > MOST:
        return ""
    return (f"old_string is not in the file. Nothing was changed. The closest text, lines {guess[0] + 1}-{guess[0] + guess[1]}, "
            "is below exactly as the file holds it: if it is the text you meant, send the Edit again with it (no need to read the file).\n"
            + "\n".join(real))


def sed_misses(command: str, cwd: Path) -> str:
    """What to say of a line that opens with a sed -i whose text is in none of its files; "" when that is not sure."""
    if not re.match(r"\s*(?:cd\s+(?:[^\s;&|'\"]+|'[^']*'|\"[^\"]*\")\s*&&\s*)?sed\s", command) or re.search(r"\$[\w({]|`", command):      # a variable: its text is not known here
        return ""
    ran = kit.commands(command)
    if ran and ran[0][:1] == ["cd"] and len(ran[0]) == 2:
        cwd, ran = cwd / ran[0][1], ran[1:]
    argv = ran[0] if ran else []
    flags = [w for w in argv[1:] if w.startswith("-")]
    plain = [w for w in argv[1:] if w and not w.startswith("-")]
    if argv[:1] != ["sed"] or len(plain) < 2 or not any(re.fullmatch(r"-i\S*|--in-place\S*", f) for f in flags) \
            or any(not re.fullmatch(r"-i\S*|--in-place\S*|-e|-E|-r", f) for f in flags):
        return ""
    script, names = plain[0], plain[1:]
    cut = re.fullmatch(r"s([/|#,@])((?:(?!\1)[^\\\n]|\\.)+)\1((?:(?!\1)[^\\\n]|\\.)*)\1([gI0-9]*)", script)
    if not cut or "I" in cut.group(4):
        return ""
    old = re.sub(r"\\([./|#,@&-])", lambda m: "\0" if m.group(1) == "." else m.group(1), cut.group(2))     # \0: a dot meant as a dot
    if re.search(r"[\\*\[\]+?(){}|]", old):
        return ""
    want = "".join({"\0": r"\.", ".": ".", "^": "^", "$": "$"}.get(ch, re.escape(ch)) for ch in old)
    texts = []
    for name in names:
        try:
            if (cwd / name).stat().st_size > 5_000_000:
                return ""
            texts.append((cwd / name).read_text(encoding="utf-8", errors="replace"))
        except (OSError, ValueError):
            return ""
    if any(re.search(want, text, re.M) for text in texts):
        return ""
    word, best = old.replace("\0", ".").strip("^$ "), ""
    lines = [(line, name) for name, text in zip(names, texts) for line in text.split("\n")[:MAX_LINES] if line.strip()]
    if len(word) > 5:
        near_ = [(line, name) for line, name in lines if bare(word).lower() in bare(line).lower()]
        best = f" Nearest, in {near_[0][1]}: {near_[0][0].strip()[:200]}" if near_ else ""
    return f"this sed changes nothing: `{word[:80]}` is not in {', '.join(names[:3])}. sed would say so with silence and exit 0.{best}"


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") == "Bash" and ev.get("hook_event_name") == "PreToolUse":
        said = sed_misses(kit.command(ev), Path(str(ev.get("cwd") or ".")))
        return kit.deny(f"[edit.near] {said}") if said else None
    tool, inp = ev.get("tool_name"), ev.get("tool_input")
    if ev.get("hook_event_name") != "PreToolUse" or tool not in ("Edit", "MultiEdit") or not isinstance(inp, dict):
        return None
    name = str(inp.get("file_path") or "")
    path = Path(name) if Path(name).is_absolute() else Path(str(ev.get("cwd") or ".")) / name
    try:
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    edits = [inp] if tool == "Edit" else [e for e in inp.get("edits") or [] if isinstance(e, dict)]
    for n, edit in enumerate(edits, 1):
        old, new = str(edit.get("old_string") or "").replace("\r\n", "\n"), str(edit.get("new_string") or "").replace("\r\n", "\n")
        if not old:
            return None
        if old in text or old.translate(CURLY) in text.translate(CURLY):
            text = text.replace(old, new, -1 if edit.get("replace_all") else 1)      # a MultiEdit's next edit sees this one
            continue
        said = near(text, old, new)
        return kit.deny(f"[edit.near] {'' if tool == 'Edit' else f'edit {n}: '}{said}") if said else None
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    f = top / "a.py"
    body = ("class A:\n    def f(self, x):\n        total = x + 1\n        return total\n\n"
            "    def g(self, x):\n        total = x + 2\n        return total\n\n\ndef area(width, height):\n    return width * height\n")
    f.write_text(body, encoding="utf-8")

    def edit(old: str, new: str = "z", path=f, **more) -> str:
        out = reply({"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": "s", "tool_name": "Edit",
                     "tool_input": {"file_path": str(path), "old_string": old, "new_string": new, **more}})
        return (out or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")

    def lands(said: str, path=f) -> bool:
        """The old_string it hands back is in the file once."""
        old = said.partition("old_string:\n")[2].partition("\nnew_string:\n")[0]
        return bool(old) and path.read_text(encoding="utf-8").replace("\r\n", "\n").count(old) == 1

    bad += ["spoke on an edit that lands"] * bool(edit("    return width * height"))
    said = edit("total = x + 1\nreturn total", "total = x + 5\nif total:\n    return total")
    bad += [f"another indent not fixed: {said!r}"] * (not lands(said) or not said.endswith("        total = x + 5\n        if total:\n            return total"))
    said = edit("def area(width,  height):\n  return width * height", "def area(w, h):\n  return w * h")
    bad += [f"inner spaces not matched: {said!r}"] * (not lands(said))
    said = edit("    11\tdef area(width, height):\n    12\t    return width * height", "    11\tdef area(w, h):\n    12\t    return w * h")
    bad += [f"Read's line numbers not seen: {said!r}"] * (not lands(said) or "line numbers" not in said or not said.endswith("def area(w, h):\n    return w * h"))
    bad += ["two places, spaces aside: it chose one"] * bool(edit("  return total"))
    said = edit("def area(width, height):\n    return width * heigth  # cm", "x")
    bad += [f"the near block not given: {said!r}"] * ("lines 11-12" not in said or not said.endswith("def area(width, height):\n    return width * height"))
    bad += ["two blocks as close: it chose one"] * bool(edit("    def h(self, x):\n        total = x + 3\n        return total"))
    bad += ["text that is nowhere near was answered"] * bool(edit("import os\nimport sys\nfrom pathlib import Path, PurePath"))
    odd = top / "label.py"
    odd.write_text("def label(price):\n    return '\u20ac\u00a0' + price  # shown on the shelf\n", encoding="utf-8")
    said = edit("return '\u20ac ' + price ", "x", odd)
    bad += [f"a space of another kind in the middle of a line was not seen: {said!r}"] * ("U+00A0" not in said or not said.endswith("return '\u20ac\u00a0' + price"))
    bad += ["a short word was matched to something"] * bool(edit("heigt"))
    bad += ["one short line, one letter off, was matched: too little to be sure of"] * bool(edit("return width * heigth"))
    tabs = top / "t.go"
    tabs.write_text("func f() {\n\tif a {\n\t\treturn 1\n\t}\n}\n", encoding="utf-8")
    said = edit("    if a {\n        return 1\n    }", "    if a {\n        return 2\n    }", tabs)
    bad += [f"tabs not given back: {said!r}"] * (not lands(said, tabs) or not said.endswith("\tif a {\n\t\treturn 2\n\t}"))
    sed = lambda command: (reply({"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "Bash", "tool_input": {"command": command}})  # noqa: E731
                           or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
    for command, word in (("sed -i 's/zzz/yyy/' a.py", "zzz"), ("sed -i -e 's|Return Total|x|g' a.py t.go && pytest", "return total"),
                          (f"cd '{top}' && sed -i 's/heigth/h/' a.py", "heigth"), ("sed -i '' 's/^def f$/x/' a.py", "def f"), ("sed -i 's/a\\.b/x/' a.py", "a.b")):
        bad += [f"a sed that matches nothing passed: {command}: {sed(command)!r}"] * (word not in sed(command))
    for command in ("sed -i 's/total/sum/g' a.py", "sed -i 's/tot.l/sum/' a.py", "sed -i 's/to[tT]al/x/' a.py", "sed -i 's/zz*/y/' a.py", "sed 's/zzz/y/' a.py",
                    "sed -n -i 's/zzz/y/p' a.py", "sed -i 's/zzz/y/' gone.py", "cp a.py b.py; sed -i 's/zzz/y/' b.py", "sed -i '/zzz/d' a.py",
                    "sed -i 's/ZZZ/y/I' a.py", "sed -i 's/^class A:$/class B:/' a.py", "sed -i 's/zzz/y/' a.py t.go *.md", "echo sed -i 's/zzz/y/' a.py",
                    "sed -i \"s/$OLD/$NEW/\" a.py", "sed -i 's/zzz/a/;s/total/b/' a.py"):
        bad += [f"a sed it cannot be sure of was refused: {command}: {sed(command)}"] * bool(sed(command))
    crlf = top / "c.py"
    crlf.write_bytes(b"def f():\r\n    return 1\r\n")
    bad += ["a CRLF file's own text was refused"] * bool(edit("def f():\n    return 1", "x", crlf))
    quotes = top / "q.txt"
    quotes.write_text("say \u201chello\u201d to them all", encoding="utf-8")
    bad += ["curly quotes, which Claude Code matches itself, were refused"] * bool(edit('say "hello" to them all', "x", quotes))
    multi = lambda *pairs: reply({"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "MultiEdit",  # noqa: E731
                                  "tool_input": {"file_path": "a.py", "edits": [{"old_string": a, "new_string": b} for a, b in pairs]}})
    bad += ["a MultiEdit whose second edit builds on the first was refused"] * (multi(("def area(", "def size("), ("def size(width", "def size(w")) is not None)
    out = multi(("def area(", "def size("), ("  return width * height", "  return 0"), ("return  total\n\n\ndef size(width, height):", "x"))
    bad += [f"a MultiEdit's bad edit not named: {out}"] * ("edit 3:" not in str(out))
    for odd in ({}, {"tool_name": "Edit", "hook_event_name": "PreToolUse", "tool_input": {"file_path": str(top / "none.py"), "old_string": "x"}},
                {"tool_name": "Edit", "hook_event_name": "PreToolUse", "tool_input": "x"}, {"tool_name": "MultiEdit", "hook_event_name": "PreToolUse", "tool_input": {"file_path": str(f), "edits": ["x"]}}):
        bad += [f"spoke on {odd}"] * (reply(odd) is not None)
    long = top / "long.py"
    long.write_text("".join(f"value_{i} = compute(alpha={i}, beta={i * 7 % 13})\n" for i in range(5990)), encoding="utf-8")
    import time
    began = time.perf_counter()
    edit("value_9999 = compute(alpha=9999, gamma=1)\nvalue_9998 = compute(alpha=9, gamma=2)", "x", long)
    took = time.perf_counter() - began
    bad += [f"a long file took {took:.1f} s"] * (took > 3)
    return kit.report("EDIT.NEAR", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--near"] and len(sys.argv) == 3:
        print(near(Path(sys.argv[2]).read_text(encoding="utf-8"), sys.stdin.read().rstrip("\n"), "") or "nothing near enough")
        sys.exit(0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
