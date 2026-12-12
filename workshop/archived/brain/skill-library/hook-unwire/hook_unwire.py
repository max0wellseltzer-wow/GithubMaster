"""hook-unwire - take a hook out of a Claude Code settings.json cleanly.

  python hook_unwire.py list [--settings FILE]                  every hook command: event, matcher, command
  python hook_unwire.py remove PATTERN [--settings FILE] [--apply]
        dry run by default: shows each hook whose command contains PATTERN (case-insensitive).
        --apply: backs the file up to %TEMP%\\hook-unwire\\, removes those hooks, drops groups and events left empty,
        re-parses the result, and lists every other mention of PATTERN's stem left in this and sibling settings files.
  python hook_unwire.py --selftest
Default FILE is ~/.claude/settings.json. Exit 0 ok, 1 nothing matched, 2 usage or parse error.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

DEFAULT = Path.home() / ".claude" / "settings.json"


def hooks_of(cfg: dict) -> list[tuple[str, int, int, str, str]]:
    """(event, group index, hook index, matcher, command) for every command hook."""
    out = []
    for ev, groups in (cfg.get("hooks") or {}).items():
        for gi, g in enumerate(groups or []):
            for hi, h in enumerate(g.get("hooks") or []):
                out.append((ev, gi, hi, g.get("matcher", "*"), h.get("command", h.get("type", "?"))))
    return out


def strip(cfg: dict, pattern: str) -> tuple[dict, list[tuple]]:
    """Copy of cfg without hooks whose command contains pattern; empty groups and events dropped."""
    p = pattern.lower()
    gone = [r for r in hooks_of(cfg) if p in r[4].lower()]
    new = json.loads(json.dumps(cfg))
    for ev in list((new.get("hooks") or {})):
        groups = []
        for g in new["hooks"][ev] or []:
            g["hooks"] = [h for h in g.get("hooks") or [] if p not in h.get("command", "").lower()]
            if g["hooks"]:
                groups.append(g)
        if groups:
            new["hooks"][ev] = groups
        else:
            del new["hooks"][ev]
    return new, gone


def stem(pattern: str) -> str:
    """'C:/x/moment-whisper/moment_whisper.py' -> 'whisper'-ish stem: the file name without extension."""
    base = re.split(r"[\\/]", pattern)[-1]
    return re.sub(r"\.\w+$", "", base) or pattern


def leftovers(files: list[Path], word: str) -> list[str]:
    out = []
    w = word.lower()
    for f in files:
        if f.is_file():
            for i, ln in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if w in ln.lower():
                    out.append(f"{f}:{i}: {ln.strip()[:110]}")
    return out


def siblings(path: Path) -> list[Path]:
    """The same file plus settings.local.json beside it."""
    return [path] + [p for p in (path.with_name("settings.local.json"),) if p != path]


def remove(path: Path, pattern: str, apply: bool, backup_dir: Path | None = None) -> tuple[int, list[str]]:
    text = path.read_text(encoding="utf-8")
    cfg = json.loads(text)
    new, gone = strip(cfg, pattern)
    lines = [f"{'REMOVE' if apply else 'would remove'} {ev} [{m}] {c}" for ev, _, _, m, c in gone]
    if not gone:
        return 1, [f"no hook command contains {pattern!r} in {path}"]
    if apply:
        bdir = backup_dir or Path(tempfile.gettempdir()) / "hook-unwire"
        bdir.mkdir(parents=True, exist_ok=True)
        bak = bdir / f"{path.name}.{time.strftime('%Y%m%d-%H%M%S')}.bak"
        shutil.copy2(path, bak)
        indent = 4 if re.search(r'^\{\s*\n {4}"', text) else 2
        path.write_text(json.dumps(new, indent=indent, ensure_ascii=False) + "\n", encoding="utf-8")
        json.loads(path.read_text(encoding="utf-8"))
        lines += [f"backup: {bak}", f"JSON OK; {len(hooks_of(cfg))} -> {len(hooks_of(new))} hooks"]
    word = stem(pattern)
    doomed = {c for *_, c in gone}
    rest = [x for x in leftovers(siblings(path), word) if apply or not any(c in x for c in doomed)]
    lines += [f"left mentioning {word!r} (not hooks; review by hand):"] + (rest or ["  none"])
    return 0, lines


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)
    cfg = {"skillOverrides": {"moment-whisper": "name-only"}, "hooks": {
        "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python a/thrift.py"}]},
                       {"matcher": "Bash", "hooks": [{"type": "command", "command": "python s/moment_whisper.py"}]}],
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python h/whisper_gate.py"}]}],
        "PostToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "python a/x.py"},
                                                      {"type": "command", "command": "python s/moment_whisper.py"}]}]}}
    new, gone = strip(cfg, "moment_whisper.py")
    t("both moment_whisper hooks found", len(gone) == 2)
    t("empty group dropped, sibling group kept", len(new["hooks"]["PreToolUse"]) == 1)
    t("mixed group keeps its other hook", [h["command"] for h in new["hooks"]["PostToolUse"][0]["hooks"]]
      == ["python a/x.py"])
    new2, _ = strip(new, "whisper_gate")
    t("event left empty is dropped", "UserPromptSubmit" not in new2["hooks"])
    t("non-hook keys untouched", new2["skillOverrides"] == cfg["skillOverrides"])
    t("stem of a path", stem("C:/x/moment-whisper/moment_whisper.py") == "moment_whisper")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "settings.json"
        f.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        before = f.read_text(encoding="utf-8")
        rc, _ = remove(f, "moment_whisper.py", apply=False)
        t("dry run writes nothing", rc == 0 and f.read_text(encoding="utf-8") == before)
        rc, out = remove(f, "moment_whisper.py", apply=True, backup_dir=Path(d) / "bak")
        t("apply removes, parses and backs up", rc == 0 and len(hooks_of(json.loads(f.read_text("utf-8")))) == 3
          and any(Path(d, "bak").iterdir()))
        rc, out = remove(f, "whisper", apply=True, backup_dir=Path(d) / "bak")
        t("leftover skillOverrides line is reported", any("moment-whisper" in x for x in out))
        t("no match -> exit 1", remove(f, "nothing_like_this", apply=False)[0] == 1)
        f.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        _, out = remove(f, "whisper", apply=False)
        t("dry run still reports the non-hook mention", any("name-only" in x for x in out)
          and not any("whisper_gate" in x for x in out[3:]))
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    path = Path(argv[argv.index("--settings") + 1]) if "--settings" in argv[:-1] else DEFAULT
    try:
        if argv[0] == "list":
            for ev, _, _, m, c in hooks_of(json.loads(path.read_text(encoding="utf-8"))):
                print(f"{ev:<17} [{m}] {c}")
            return 0
        if argv[0] == "remove" and len(argv) > 1 and not argv[1].startswith("--"):
            rc, lines = remove(path, argv[1], "--apply" in argv)
            print("\n".join(lines))
            return rc
    except (OSError, json.JSONDecodeError) as e:
        print(f"cannot read {path}: {e}")
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
