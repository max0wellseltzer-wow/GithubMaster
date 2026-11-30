"""usage_hooks - two cheap hooks against the biggest measured token leaks (2026-10-23, Max: "B").

Measured over 488 transcripts (scratchpad usage_mine.py): every API call re-reads the whole context (mean 309K
tokens), 76% of tool-using calls carried ONE tool, and 706 tool results were over 20K characters - screenshots read at
~500K characters, whole scratch files, PLAN.md re-read 109 times.

  read   PreToolUse, matcher Read. Refuses (exit 2, reason on stderr) a Read that would pull a big file whole: an image
         over IMAGE_MAX bytes, or a text file over TEXT_MAX bytes with no `limit`. A text file over LINES_MAX lines with no `limit` is not refused:
         the hook prints updatedInput with limit LINES_MAX (Max 2026-10-31). The reason names the cheap way
         (offset/limit, Grep, `plan_index.py show` for PLAN.md, a downscaled copy for an image).
  shell  PreToolUse, matcher PowerShell|Bash. Refuses a command that prints a text file over LINES_MAX lines whole
         (Get-Content / gc / cat / type as the whole statement); slices, searches, counts and pipes pass.
  batch  PostToolUse, matcher Read|Grep|Glob|WebFetch|WebSearch. When the last STREAK tool-using calls each ran exactly
         one read-only tool, adds one short line of context: send independent lookups together in one message. At most
         once per NUDGE_GAP seconds per session.

Both fail open: any error exits 0 silently. Thresholds are this session's proposal (tag: proposed), not measured
optima; change them here.

    python usage_hooks.py read  < hook-event.json
    python usage_hooks.py batch < hook-event.json
    python usage_hooks.py --selftest
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

IMAGE_MAX = 300_000          # bytes (proposed)
TEXT_MAX = 120_000           # bytes, about 30K tokens (proposed)
LINES_MAX = 300              # lines; a longer text file needs a `limit` too (Max 2026-10-26: yes)
STREAK = 8                   # consecutive one-tool read-only calls before a nudge (proposed)
NUDGE_GAP = 1200             # seconds between nudges in one session (proposed)
TAIL = 120_000               # bytes of transcript tail read by `batch` (8 calls fit with room to spare)
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
READ_ONLY = {"Read", "Grep", "Glob", "WebFetch", "WebSearch"}
STATE = Path(__file__).resolve().parent / "state"


def read_verdict(tool_input: dict) -> str | None:
    """The refusal reason for this Read, or None to let it through."""
    p = Path(str(tool_input.get("file_path") or ""))
    if not p.is_file():
        return None
    size = p.stat().st_size
    if p.suffix.lower() in IMAGES:
        if size > IMAGE_MAX:
            return (f"usage guard: {p.name} is {size // 1000} KB; an image this size costs ~{size // 1000} K characters "
                    f"of context every turn after. Read a downscaled copy (e.g. PIL thumbnail to <=1000 px) instead.")
        return None
    if p.suffix.lower() in {".pdf", ".ipynb"} or tool_input.get("limit"):
        return None
    hint = ("`python plans/plan_index.py show <section>` (48 KB spans) or Grep" if p.name == "PLAN.md"
            else "Grep for the part you need, then Read with offset/limit")
    if size <= TEXT_MAX:
        return None   # a long small file is sliced by read_slice instead of refused
    return f"usage guard: {p.name} is {size // 1000} KB; reading it whole re-sends it on every later call. Use {hint}."


def read_slice(tool_input: dict) -> dict | None:
    """For a text file under TEXT_MAX bytes but over LINES_MAX lines with no `limit`: the hook output that slices the
    Read to its first LINES_MAX lines (updatedInput replaces the arguments, so it carries the whole original input)."""
    p = Path(str(tool_input.get("file_path") or ""))
    if not p.is_file() or p.suffix.lower() in IMAGES | {".pdf", ".ipynb"} or tool_input.get("limit"):
        return None
    if p.stat().st_size > TEXT_MAX:
        return None   # read_verdict refuses this one
    # A file can be small in bytes and still mostly noise (settings.json: 777 lines, 16 needed; Max 2026-10-26).
    with p.open("rb") as fh:
        lines = sum(chunk.count(b"\n") for chunk in iter(lambda: fh.read(65536), b""))
    if lines <= LINES_MAX:
        return None
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "updatedInput": {**tool_input, "limit": LINES_MAX},
        "additionalContext": f"{p.name} has {lines} lines; showing the first {LINES_MAX}. "
                             "Use offset and limit, or Grep, for the rest."}}


DUMPERS = {"get-content", "gc", "cat", "type"}
SLICE_FLAGS = {"-totalcount", "-head", "-tail", "-first", "-last"}   # a slice, not a dump
VALUE_FLAGS = {"-encoding", "-delimiter", "-readcount", "-stream", "-filter", "-include", "-exclude"}


def shell_verdict(tool_input: dict, cwd: str = "") -> str | None:
    """The refusal reason for a shell command that prints a long file whole (Get-Content / gc / cat / type), or None.

    Only a statement that IS the dump is judged: one pipeline stage (Out-String/Out-Host may follow), not assigned,
    not wrapped in parentheses, not redirected. Paths that do not resolve to a file (variables, wildcards) pass.
    """
    import re
    import shlex
    cmd = str(tool_input.get("command") or "")
    # Blank out quoted text first, so a commit message or string that mentions `cat f` is never a statement.
    masked = re.sub(r"'[^']*'|\"[^\"]*\"", lambda m: m.group(0)[0] + "_" * (len(m.group(0)) - 2) + m.group(0)[0], cmd)
    statements, at = [], 0
    for m in re.finditer(r"[;\n]|&&|\|\||$", masked):
        statements.append(cmd[at:m.start()])
        at = m.end()
    for stmt in statements:
        smask = re.sub(r"'[^']*'|\"[^\"]*\"", lambda m: "_" * len(m.group(0)), stmt)
        cuts = [i for i, ch in enumerate(smask) if ch == "|"]
        stages = [stmt[a + 1:b].strip() for a, b in zip([-1] + cuts, cuts + [len(stmt)])]
        if not stages[0] or any(s.lower().split()[:1] not in (["out-string"], ["out-host"]) for s in stages[1:] if s):
            continue
        if ">" in stages[0] or "<" in stages[0]:
            continue
        try:
            words = shlex.split(stages[0], posix=False)
        except ValueError:
            continue
        if not words or words[0].lower() not in DUMPERS:
            continue
        paths, skip = [], False
        for w in words[1:]:
            lw = w.lower()
            if skip:
                skip = False
            elif lw in SLICE_FLAGS:
                paths = []
                break
            elif lw in VALUE_FLAGS:
                skip = True
            elif not w.startswith("-"):
                paths.append(w.strip("'\""))
        for raw in paths:
            if any(c in raw for c in "$*?{("):
                continue
            if re.match(r"^/[a-zA-Z]/", raw) and os.name == "nt":   # Git Bash: /c/Users -> C:/Users
                raw = f"{raw[1]}:{raw[2:]}"
            p = Path(raw.replace("~", str(Path.home()), 1) if raw.startswith("~") else raw)
            if not p.is_absolute() and cwd:
                p = Path(cwd) / p
            try:
                if not p.is_file():
                    continue
                with p.open("rb") as fh:
                    lines = sum(chunk.count(b"\n") for chunk in iter(lambda: fh.read(65536), b""))
            except OSError:
                continue
            if lines > LINES_MAX:
                return (f"usage guard: {p.name} is {lines} lines; printing it whole re-sends it on every later call. "
                        f"Search it (Grep / Select-String), or Read with offset/limit (limit 2000 if you truly need "
                        f"all of it).")
    return None


def tool_counts(transcript: Path) -> list[tuple[int, set[str]]]:
    """(number of tool calls, their names) per assistant API call with tools, oldest first, from the transcript tail."""
    with open(transcript, "rb") as fh:
        fh.seek(max(0, transcript.stat().st_size - TAIL))
        lines = fh.read().decode("utf-8", errors="replace").splitlines()[1:]
    calls: dict[str, set] = {}
    order: list[str] = []
    for ln in lines:
        if '"tool_use"' not in ln:
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        m = r.get("message") or {}
        mid = m.get("id")
        for b in m.get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use" and mid:
                if mid not in calls:
                    calls[mid] = set()
                    order.append(mid)
                calls[mid].add((b.get("id"), b.get("name")))
    return [(len(calls[k]), {n for _, n in calls[k]}) for k in order]


def batch_nudge(event: dict, now: float | None = None) -> str | None:
    now = time.time() if now is None else now
    tr = Path(str(event.get("transcript_path") or ""))
    if not tr.is_file():
        return None
    last = tool_counts(tr)[-STREAK:]
    if len(last) < STREAK or any(n != 1 or not names <= READ_ONLY for n, names in last):
        return None
    STATE.mkdir(parents=True, exist_ok=True)
    stamp = STATE / f"nudge_{str(event.get('session_id') or 'x')[:40]}.txt"
    if stamp.is_file() and now - float(stamp.read_text() or 0) < NUDGE_GAP:
        return None
    stamp.write_text(str(now))
    return (f"usage note: the last {STREAK} calls each ran one lookup. Independent Read/Grep/Glob calls can go "
            "in ONE message; every separate call re-reads the whole context.")


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    try:
        event = json.loads(sys.stdin.read() or "{}")
        if argv[:1] == ["read"]:
            why = read_verdict(event.get("tool_input") or {})
            if why:
                print(why, file=sys.stderr)
                return 2
            sliced = read_slice(event.get("tool_input") or {})
            if sliced:
                print(json.dumps(sliced))
        elif argv[:1] == ["shell"]:
            why = shell_verdict(event.get("tool_input") or {}, str(event.get("cwd") or ""))
            if why:
                print(why, file=sys.stderr)
                return 2
        elif argv[:1] == ["batch"]:
            note = batch_nudge(event)
            if note:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}))
    except Exception:  # noqa: BLE001 - fail open: a usage hook must never block real work by crashing
        return 0
    return 0


def selftest() -> int:
    ok = True

    def eq(a, b, what):
        nonlocal ok
        if a != b:
            ok = False
            print(f"FAIL {what}: {a!r} != {b!r}")

    global STATE
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        saved, STATE = STATE, d / "state"
        try:
            (d / "big.png").write_bytes(b"x" * (IMAGE_MAX + 1))
            (d / "small.png").write_bytes(b"x" * 10)
            (d / "big.txt").write_text("y" * (TEXT_MAX + 1), encoding="utf-8")
            (d / "PLAN.md").write_text("y" * (TEXT_MAX + 1), encoding="utf-8")
            eq(read_verdict({"file_path": str(d / "big.png")}) is not None, True, "big image refused")
            eq(read_verdict({"file_path": str(d / "small.png")}), None, "small image passes")
            eq(read_verdict({"file_path": str(d / "big.txt")}) is not None, True, "big text without limit refused")
            eq(read_verdict({"file_path": str(d / "big.txt"), "limit": 200}), None, "big text with limit passes")
            eq("plan_index" in (read_verdict({"file_path": str(d / "PLAN.md")}) or ""), True, "PLAN.md hint")
            eq(read_verdict({"file_path": str(d / "missing.txt")}), None, "missing file passes")
            (d / "long.json").write_text("{}\n" * (LINES_MAX + 1), encoding="utf-8")
            (d / "short.json").write_text("{}\n" * LINES_MAX, encoding="utf-8")
            sl = read_slice({"file_path": str(d / "long.json"), "offset": 5})
            hso = (sl or {}).get("hookSpecificOutput", {})
            eq(read_verdict({"file_path": str(d / "long.json")}), None, "long small file is not refused")
            eq(hso.get("updatedInput"), {"file_path": str(d / "long.json"), "offset": 5, "limit": LINES_MAX},
               "long small file sliced, input kept whole")
            eq(read_slice({"file_path": str(d / "big.txt")}), None, "big text left to the refusal")
            eq(read_slice({"file_path": str(d / "short.json")}), None, "short file not sliced")
            eq(read_verdict({"file_path": str(d / "long.json"), "limit": 40}), None, "long file with limit passes")
            eq(read_verdict({"file_path": str(d / "short.json")}), None, "file at the line cap passes")
            lj, sj = str(d / "long.json"), str(d / "short.json")
            dumps = [f"Get-Content {lj}", f'gc "{lj}"', f"cat {lj}", f"Get-Content -Path {lj} -Raw",
                     f"cd x; Get-Content {lj} | Out-String", "cat long.json", f"cat -n {lj}"]
            if os.name == "nt":   # the Git Bash spelling of the same path
                dumps.append(f"cat /{lj[0].lower()}{lj[2:].replace(chr(92), '/')}")
            for cmd in dumps:
                eq(shell_verdict({"command": cmd}, str(d)) is not None, True, f"dump refused: {cmd}")
            for cmd in (f"Get-Content {lj} -TotalCount 5", f"Get-Content {lj} | Select-String foo",
                        f"(Get-Content {lj}).Count", f"$x = Get-Content {lj} -Raw", f"Get-Content {lj} -Tail 3",
                        f"cat {lj} | head -5", f"cat {sj}", f"cat > {lj} <<'EOF'", "Get-Content $f", "type python",
                        f"Get-Content {lj} -Encoding Byte -TotalCount 3", f"cat -n {lj} | sed -n 1,5p",
                        f"Copy-Item {lj} y; git status", f'git commit -m "fix; cat {lj}"',
                        f"Write-Output 'a; type {lj}'", f"Select-String -Path {lj} -Pattern 'a|b'"):
                eq(shell_verdict({"command": cmd}, str(d)), None, f"allowed: {cmd}")

            def transcript(calls: list[list[str]]) -> Path:
                rows = [{"type": "assistant", "message": {"id": f"m{i}", "content": [
                    {"type": "tool_use", "id": f"t{i}_{j}", "name": n} for j, n in enumerate(c)]}}
                    for i, c in enumerate(calls)]
                f = d / f"s{len(calls)}_{len(calls[-1])}.jsonl"
                f.write_text("\n" + "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
                return f
            streak = transcript([["Read"]] * STREAK)
            ev = {"transcript_path": str(streak), "session_id": "s1"}
            eq(batch_nudge(ev, now=1000.0) is not None, True, "streak of single lookups nudges")
            eq(batch_nudge(ev, now=1000.0 + 5), None, "second nudge inside the gap is silent")
            eq(batch_nudge(ev, now=1000.0 + NUDGE_GAP + 1) is not None, True, "nudges again after the gap")
            mixed = transcript([["Read"]] * (STREAK - 1) + [["Read", "Grep"]])
            eq(batch_nudge({"transcript_path": str(mixed), "session_id": "s2"}, now=1.0), None, "a batched call breaks it")
            edits = transcript([["Read"]] * (STREAK - 1) + [["Edit"]])
            eq(batch_nudge({"transcript_path": str(edits), "session_id": "s3"}, now=1.0), None, "a write breaks it")
        finally:
            STATE = saved
    print("PASS usage_hooks selftest" if ok else "FAIL usage_hooks selftest")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
