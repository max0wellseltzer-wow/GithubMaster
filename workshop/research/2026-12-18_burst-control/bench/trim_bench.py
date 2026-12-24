"""trim_bench: replays recorded sessions through trim kits, as this repo's switchboard runs them, and counts NET bytes.

    python -B trim_bench.py tournament [--base trim.pointer] [--also KIT,KIT] [--corpus LIST] [--jobs N] [--json OUT]
    python -B trim_bench.py chain KIT,KIT,... [--mode last|pipe] [--corpus LIST] [--json OUT]   one chain, every number
    python -B trim_bench.py --selftest

The measuring stick for the trim kits (loadout/kits/shrink/trim/). It reads every transcript in the corpus (default:
~/.claude/projects/**/*.jsonl over 20 KB, sub-agent transcripts included; --corpus names a file listing them) and
feeds each kit the events Claude Code would have given it, in order: SessionStart at the start, UserPromptSubmit per
typed prompt, PreCompact and SessionStart(compact) at a compaction, PreToolUse before each tool call, and after it
PostToolUse with the recorded tool_response (the transcript's toolUseResult; built from the tool_result text when a
transcript lacks it; a Bash output trim.pointer cut while it was recorded is restored from the file it saved) or
PostToolUseFailure with the error. Which events and tools a kit hooks is read from its own install.py (installed into
a throwaway repo), never typed here. Each kit is loaded from its piece folder and its own reply() (trim.pointer:
answer()) is called in-process; a crash counts as "no change", as hookkit.run makes it. Every transcript gets a fresh
git repo as cwd and CLAUDE_PROJECT_DIR (kit state) and its own session_id; trim.paths, trim.shell and trim.quiet get
the transcript's real cwd, because what they do depends on it.

Two ways to stack: `last` is the switchboard as it is (every PostToolUse slot sees the output as it came; the last
slot in manifest order that answers with updatedToolOutput wins), the default; `pipe` is each slot seeing the output
the one before it rewrote, which the switchboard does not do (only PreToolUse chains, with "chain": true). What the model sees is counted per tool: Bash
stdout+stderr, Read file.content, Grep content or filenames, Glob filenames, MCP text; plus every additionalContext a
kit adds (a cost).

Net of what is installed: a candidate is run appended to the base chain and compared, result by result, with the base
chain alone. Read-backs: a cut output (the model saw fewer bytes than the tool printed) whose content is fetched again
later in the same transcript costs the bytes of that later fetch, at most the bytes the cut saved: a later call naming
a path the cut output named and the tool output did not (the cut's saved file), a later read of the same file (Read,
cat, head, tail, sed -n, nl, Grep on it) with no edit of it in between, or the same command printing the same bytes.
The transcripts were recorded without the candidate, so a read-back here is a re-fetch that happened anyway: the
count is an upper bound on what a cut costs, never a lower one.
Hidden errors: an output where the candidate's version lacks a line matching error|fail|traceback|exception that the
base chain's version had; `unseen` when that line was not in anything the model had already seen in the transcript.
Standard library only.
"""
from __future__ import annotations

import argparse
import contextlib
import functools
import glob
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "loadout").is_dir())
KITS = ROOT / "loadout" / "kits" / "shrink" / "trim"
sys.path[:0] = [str(ROOT / "loadout"), str(ROOT / "loadout" / "kits" / "remember" / "compact" / "compact.drop")]
import physiotherapistGHM  # noqa: E402   hooks_of(repo): every command hook a settings.json holds
from compact_drop import block_text  # noqa: E402   a tool result's content as plain text

REAL_CWD = {"trim.paths", "trim.shell", "trim.quiet"}           # stateless kits whose answer depends on the real folder
ERR = re.compile(r"error|fail|traceback|exception", re.I)
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
PRINTS = re.compile(r"^\s*(?:cd\s+\S+\s*&&\s*)?(?:cat|head|tail|nl|bat|less|more|sed\s+-n\s+\S+)\s+(?:-\S+\s+)*([^\s|;&<>]+)")
SAVED = re.compile(r"[\w.~/-]*(?:scratch/out|tool-results|scratch/json|ghm-[\w-]+)/[\w./-]+")
WRITES = ("Edit", "Write", "MultiEdit", "NotebookEdit")
NUMBERED = re.compile(r"^ *\d+\t", re.M)


# ---------------------------------------------------------------- the corpus as events

def corpus(listing: str | None) -> list[Path]:
    if listing:
        return [Path(line.strip()) for line in Path(listing).read_text().splitlines() if line.strip()]
    found = glob.glob(str(Path.home() / ".claude" / "projects" / "**" / "*.jsonl"), recursive=True)
    return sorted(Path(f) for f in found if os.path.getsize(f) > 20_000)


def built(tool: str, ask: dict, text: str):
    """A tool_response for a transcript without toolUseResult, in the shape Claude Code hands hooks."""
    if tool in ("Bash", "PowerShell"):
        return {"stdout": text, "stderr": "", "interrupted": False, "isImage": False}
    if tool == "Read":
        body = NUMBERED.sub("", text)
        n = body.count("\n") + 1
        return {"type": "text", "file": {"filePath": ask.get("file_path", ""), "content": body, "numLines": n,
                                         "startLine": int(ask.get("offset") or 1), "totalLines": n}}
    if tool == "Grep":
        return {"mode": ask.get("output_mode", "files_with_matches"), "content": text, "filenames": [], "numFiles": 0}
    if tool == "Glob":
        names = [x for x in text.splitlines() if x.strip()]
        return {"filenames": names, "numFiles": len(names)}
    if tool.startswith("mcp__"):
        return [{"type": "text", "text": text}]
    return text


def restored(resp, cwd: str):
    """A Bash output trim.pointer cut while the transcript was recorded: the whole text, from the file it saved."""
    if isinstance(resp, dict) and str(resp.get("stdout", "")).startswith("[trim.pointer:"):
        named = re.search(r"the whole text is in (\S+?\.txt)", resp["stdout"])
        if named and "tool-results" not in named.group(1):
            path = Path(named.group(1))
            path = path if path.is_absolute() else Path(cwd or ".") / path
            if path.is_file():
                return {**resp, "stdout": path.read_text(encoding="utf-8", errors="replace")}
    return resp


def stream(transcript: Path) -> list[dict]:
    """The events Claude Code would have fired, in order."""
    out, calls, cwd = [{"kind": "start"}], {}, ""
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if not isinstance(r, dict):
            continue
        cwd = r.get("cwd") or cwd
        if r.get("type") == "system" and r.get("subtype") == "compact_boundary":
            out += [{"kind": "precompact"}, {"kind": "compact"}]
            continue
        content = (r.get("message") or {}).get("content") if isinstance(r.get("message"), dict) else None
        if r.get("type") == "user" and not r.get("isMeta") and not r.get("isCompactSummary"):
            blocks = content if isinstance(content, list) else []
            if isinstance(content, str) or (any(isinstance(b, dict) and b.get("type") == "text" for b in blocks)
                                            and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in blocks)):
                out.append({"kind": "prompt", "prompt": block_text(content)})
        if not isinstance(content, list):
            continue
        for b in content:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                calls[b.get("id")] = (b.get("name", ""), b.get("input") or {})
                out.append({"kind": "pre", "id": b.get("id"), "tool": b.get("name", ""), "input": b.get("input") or {},
                            "cwd": cwd})
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                tool, ask = calls[b["tool_use_id"]]
                text = block_text(b.get("content"))
                if b.get("is_error"):
                    out.append({"kind": "fail", "id": b["tool_use_id"], "tool": tool, "input": ask, "error": text, "cwd": cwd})
                    continue
                resp = r.get("toolUseResult")
                if not (isinstance(resp, dict) and not tool.startswith("mcp__")) and not (tool.startswith("mcp__") and isinstance(resp, list)):
                    resp = built(tool, ask, text)
                out.append({"kind": "post", "id": b["tool_use_id"], "tool": tool, "input": ask,
                            "resp": restored(resp, cwd), "cwd": cwd})
    return out


def visible(tool: str, resp) -> str:
    """What the model reads of a tool's response."""
    if isinstance(resp, str):
        return resp
    if isinstance(resp, list):
        return block_text(resp)
    if not isinstance(resp, dict):
        return ""
    if tool in ("Bash", "PowerShell"):
        out, err = str(resp.get("stdout") or ""), str(resp.get("stderr") or "")
        return out + ("\n" + err if err else "")
    if tool == "Read":
        file = resp.get("file")
        return str(file.get("content") or "") if isinstance(file, dict) else ""
    if tool == "Grep":
        return str(resp.get("content") or "") or "\n".join(map(str, resp.get("filenames") or []))
    if tool == "Glob":
        return "\n".join(map(str, resp.get("filenames") or []))
    if tool.startswith("mcp__"):
        return block_text(resp.get("content"))
    if tool in WRITES:
        return ""                                   # the model gets a one-line confirmation, not this object
    return json.dumps(resp)


def size(text: str) -> int:
    return len(text.encode("utf-8", "replace"))


# ---------------------------------------------------------------- the kits, as their installers hook them

@functools.lru_cache(maxsize=None)
def kit_hooks(kit: str) -> tuple:
    """(event, matcher) pairs the kit's own install.py registers, read from a throwaway repo it installs into."""
    repo = Path(tempfile.mkdtemp(prefix="trimbench-inst-"))
    try:
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run([sys.executable, "-B", str(piece_dir(kit) / "install.py"), str(repo)], capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=600)
        name = script(kit).name
        return tuple(dict.fromkeys((h["event"], h["matcher"] or "") for h in physiotherapistGHM.hooks_of(repo)
                                   if name in h["command"]))
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def piece_dir(kit: str) -> Path:
    """A trim kit's folder; any other kit (ansi.strip, a rival from another kind) by its name under loadout/kits/."""
    return KITS / kit if (KITS / kit).is_dir() else next((ROOT / "loadout" / "kits").glob(f"*/*/{kit}"))


def script(kit: str) -> Path:
    return next(p for p in sorted(piece_dir(kit).glob("*.py")) if p.name != "install.py")


def hooked_kits() -> list[str]:
    return [k.name for k in sorted(KITS.iterdir()) if k.is_dir() and (k / "install.py").is_file() and kit_hooks(k.name)]


def load(kit: str):
    """The kit's hook function, from a fresh import of its piece (no state carried from another run)."""
    path = script(kit)
    spec = importlib.util.spec_from_file_location(f"trimbench_{kit.replace('.', '_')}_{os.getpid()}", path)
    module = importlib.util.module_from_spec(spec)
    sys.path[:0] = [str(path.parent), str(KITS.parent.parent)]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            spec.loader.exec_module(module)
    finally:
        del sys.path[:2]
    hookkit = sys.modules.get("hookkit")
    if hookkit is not None and not getattr(hookkit, "_bench_cached", False):
        real = hookkit.git                      # same answers, asked once: a repo's root and git folder never change

        @functools.lru_cache(maxsize=4096)
        def cached(top, *args, given=None):
            return real(top, *args) if given is None else real(top, *args, given=given)
        hookkit.git, hookkit._bench_cached = cached, True
    return getattr(module, "answer", None) or module.reply


def matches(matcher: str, name: str) -> bool:
    return not matcher or matcher == "*" or re.fullmatch(matcher, name or "") is not None


# ---------------------------------------------------------------- one chain over one transcript

def ask(fn, ev: dict, errors: dict, kit: str):
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            got = fn(ev)
        return got if isinstance(got, dict) else None
    except Exception:                                           # hookkit.run would swallow it: no change
        errors[kit] = errors.get(kit, 0) + 1
        return None


def context(got) -> int:
    spec = (got or {}).get("hookSpecificOutput") or {}
    return size(str(spec.get("additionalContext") or ""))


def updated(got, tool: str):
    spec = (got or {}).get("hookSpecificOutput") or {}
    if tool.startswith("mcp__") and "updatedMCPToolOutput" in spec:
        return True, spec["updatedMCPToolOutput"]
    if "updatedToolOutput" in spec:
        return True, spec["updatedToolOutput"]
    return False, None


def replay(events: list[dict], chain: list[str], fns: dict, mode: str, tag: str) -> dict:
    work = Path(tempfile.mkdtemp(prefix="trimbench-"))
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    old = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(work)
    session = f"bench-{tag}-{os.getpid()}-{work.name}"
    rows, ctx, errors, limits = [], 0, {}, {}

    def base(kind: str, e: dict, kit: str) -> dict:
        ev = {"hook_event_name": kind, "session_id": session, "transcript_path": str(work / "t.jsonl"),
              "cwd": (e.get("cwd") or str(work)) if kit in REAL_CWD else str(work), "permission_mode": "default"}
        if "tool" in e:
            ev.update(tool_name=e["tool"], tool_input=e["input"], tool_use_id=e["id"])
        return ev

    def hooked(kind: str, name: str) -> list[str]:
        return [k for k in chain if any(ev == kind and matches(m, name) for ev, m in kit_hooks(k))]

    try:
        for e in events:
            kind = e["kind"]
            if kind in ("start", "compact", "prompt", "precompact"):
                event = {"start": "SessionStart", "compact": "SessionStart", "prompt": "UserPromptSubmit",
                         "precompact": "PreCompact"}[kind]
                source = {"start": "startup", "compact": "compact"}.get(kind, "")
                for kit in hooked(event, source if event == "SessionStart" else ""):
                    ev = base(event, e, kit)
                    ev.update({"source": source} if source else {})
                    ev.update({"prompt": e["prompt"]} if kind == "prompt" else {})
                    ev.update({"trigger": "auto"} if kind == "precompact" else {})
                    ctx += context(ask(fns[kit], ev, errors, kit))
            elif kind == "pre":
                for kit in hooked("PreToolUse", e["tool"]):
                    got = ask(fns[kit], base("PreToolUse", e, kit), errors, kit)
                    ctx += context(got)
                    new = ((got or {}).get("hookSpecificOutput") or {}).get("updatedInput")
                    if isinstance(new, dict) and new.get("limit"):
                        limits[e["id"]] = int(new["limit"])
            elif kind == "fail":
                for kit in hooked("PostToolUseFailure", e["tool"]):
                    ev = base("PostToolUseFailure", e, kit)
                    ev.update(error=e["error"], is_interrupt=False)
                    ctx += context(ask(fns[kit], ev, errors, kit))
            elif kind == "post":
                resp = e["resp"]
                if e["id"] in limits and e["tool"] == "Read" and isinstance(resp, dict) and isinstance(resp.get("file"), dict):
                    body = resp["file"].get("content") or ""
                    resp = {**resp, "file": {**resp["file"], "content": "\n".join(body.split("\n")[:limits[e["id"]]])}}
                current, by, added = resp, [], 0
                for kit in hooked("PostToolUse", e["tool"]):
                    ev = base("PostToolUse", e, kit)
                    ev["tool_response"] = current if mode == "pipe" else resp
                    got = ask(fns[kit], ev, errors, kit)
                    added += context(got)
                    did, new = updated(got, e["tool"])
                    if did:
                        current = new
                        by.append(kit)
                ctx += added
                rows.append({"id": e["id"], "tool": e["tool"], "input": e["input"], "cwd": e.get("cwd", ""),
                             "orig": visible(e["tool"], e["resp"]), "final": visible(e["tool"], current), "by": by,
                             "ctx": added})
    finally:
        if old is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old
        shutil.rmtree(work, ignore_errors=True)
        for leftover in glob.glob(os.path.join(tempfile.gettempdir(), "ghm-trim-*", f"*{session}*")):
            shutil.rmtree(leftover, ignore_errors=True) if os.path.isdir(leftover) else os.unlink(leftover)
    return {"rows": rows, "ctx": ctx, "errors": errors}


# ---------------------------------------------------------------- read-backs and hidden errors

def source_file(row: dict) -> str | None:
    if row["tool"] == "Read":
        return os.path.normpath(os.path.join(row["cwd"], str(row["input"].get("file_path", ""))))
    if row["tool"] == "Grep" and row["input"].get("path"):
        return os.path.normpath(os.path.join(row["cwd"], str(row["input"]["path"])))
    if row["tool"] in ("Bash", "PowerShell"):
        found = PRINTS.match(str(row["input"].get("command", "")))
        if found and not found.group(1).startswith("-"):
            return os.path.normpath(os.path.join(row["cwd"], found.group(1).strip("'\"")))
    return None


def read_backs(rows: list[dict]) -> tuple[int, int]:
    """(read-backs, bytes they cost): each later fetch charged once, each cut charged at most what it saved."""
    edits, charged, count, cost = {}, set(), 0, 0
    for j, row in enumerate(rows):
        if row["tool"] in WRITES:
            edits.setdefault(os.path.normpath(os.path.join(row["cwd"], str(row["input"].get("file_path", "")))), []).append(j)
    srcs = [source_file(r) for r in rows]
    asks = [json.dumps(r["input"]) for r in rows]
    for i, row in enumerate(rows):
        saved = size(row["orig"]) - size(row["final"])
        if saved <= 0:
            continue
        names = {Path(p).name for p in SAVED.findall(row["final"]) if p not in row["orig"] and "." in Path(p).name}
        command = row["input"].get("command") if row["tool"] in ("Bash", "PowerShell") else None
        budget = saved
        for j in range(i + 1, len(rows)):
            if j in charged or budget <= 0:
                continue
            later = rows[j]
            hit = any(name in asks[j] for name in names)
            if not hit and srcs[i] and srcs[j] == srcs[i]:
                hit = not any(i < k < j for k in edits.get(srcs[i], []))
            if not hit and command and later["input"].get("command") == command and later["orig"] == row["orig"]:
                hit = True
            if hit:
                charge = min(budget, size(later["final"]))
                charged.add(j)
                count, cost, budget = count + 1, cost + charge, budget - charge
    return count, cost


def norm(text: str, cwd: str) -> str:
    text = ANSI.sub("", text)
    if cwd:
        text = text.replace(cwd.rstrip("/") + "/", "")
    return " ".join(text.split())


def hidden(base_rows: list[dict], cand_rows: list[dict]) -> tuple[int, int, list]:
    """(outputs with a hidden error line, of them never seen before, examples)."""
    seen, total, unseen, examples = set(), 0, 0, []
    for b, c in zip(base_rows, cand_rows):
        if b["final"] != c["final"]:
            have = norm(c["final"], b["cwd"])
            lost = [line for line in b["final"].splitlines()
                    if ERR.search(line) and norm(line, b["cwd"]) and norm(line, b["cwd"]) not in have]
            if lost:
                total += 1
                new = [line for line in lost if norm(line, b["cwd"]) not in seen]
                if new:
                    unseen += 1
                    if len(examples) < 4:
                        what = str(b["input"].get("command") or b["input"].get("file_path") or "")[:60]
                        examples.append(f"{b['tool']} {what!r}: {new[0][:120]!r}")
        for line in c["final"].splitlines():
            seen.add(norm(line, b["cwd"]))
    return total, unseen, examples


# ---------------------------------------------------------------- whole-corpus runs

def replay_corpus(args: tuple) -> dict:
    """One chain, in this order, over every transcript of the corpus."""
    chain, mode, paths = args
    fns = {kit: load(kit) for kit in chain}
    out = []
    for path in paths:
        events = stream(Path(path))
        if not any(e["kind"] == "post" for e in events):
            continue
        got = replay(events, list(chain), fns, mode, "-".join(k[5:] for k in chain)[:40])
        out.append({"path": str(path), **got})
    return {"chain": list(chain), "mode": mode, "per": out}


def summary(run: dict) -> dict:
    rows = [r for t in run["per"] for r in t["rows"]]
    rb = [read_backs(t["rows"]) for t in run["per"]]
    errors: dict = {}
    for t in run["per"]:
        for k, v in t["errors"].items():
            errors[k] = errors.get(k, 0) + v
    return {"results": len(rows), "orig": sum(size(r["orig"]) for r in rows), "final": sum(size(r["final"]) for r in rows),
            "ctx": sum(t["ctx"] for t in run["per"]), "touched": sum(1 for r in rows if r["final"] != r["orig"]),
            "backs": sum(n for n, _ in rb), "back_bytes": sum(c for _, c in rb), "errors": errors}


def cost(s: dict) -> int:
    """Bytes the model reads: every tool output as it reached it, every added context, every read-back."""
    return s["final"] + s["ctx"] + s["back_bytes"]


def versus(base: dict, cand: dict, kit: str) -> dict:
    sb, sc = summary(base), summary(cand)
    pairs = [(b, c) for tb, tc in zip(base["per"], cand["per"]) for b, c in zip(tb["rows"], tc["rows"])]
    total = unseen = 0
    examples: list = []
    for tb, tc in zip(base["per"], cand["per"]):
        t, u, ex = hidden(tb["rows"], tc["rows"])
        total, unseen, examples = total + t, unseen + u, examples + ex
    return {"kit": kit, "touched": sum(1 for b, c in pairs if b["final"] != c["final"]),
            "answered": sum(1 for _, c in pairs if kit in c["by"]),
            "kept": sum(1 for _, c in pairs if c["by"] and c["by"][-1] == kit),
            "gross": sb["final"] - sc["final"], "ctx": sc["ctx"] - sb["ctx"], "backs": sc["backs"] - sb["backs"],
            "back_bytes": sc["back_bytes"] - sb["back_bytes"], "net": cost(sb) - cost(sc), "hidden": total,
            "hidden_unseen": unseen, "examples": examples[:4], "crashes": sc["errors"].get(kit, 0)}


# Where a candidate can stand among the installed trims, and how the switchboard stacks them.
PLACES = {"last, after": lambda base, k: (base + [k], "last"), "last, before": lambda base, k: ([k] + base, "last"),
          "pipe, before": lambda base, k: ([k] + base, "pipe"), "pipe, after": lambda base, k: (base + [k], "pipe")}


def tournament(opts) -> dict:
    paths = [str(p) for p in corpus(opts.corpus)]
    base = [k for k in opts.base.split(",") if k]
    kits = [k for k in hooked_kits() + [k for k in opts.also.split(",") if k] if k not in base]   # --also: rivals from other kinds
    jobs = [([], "last", paths), (base, "last", paths), (base, "pipe", paths)]
    jobs += [(*place(base, k), paths) for k in kits for place in PLACES.values()]
    jobs += [([k], "last", paths) for k in base + kits]
    with ProcessPoolExecutor(max_workers=opts.jobs) as pool:
        runs = list(pool.map(replay_corpus, jobs))
    find = {(tuple(r["chain"]), r["mode"]): r for r in runs}
    none = find[((), "last")]
    placed = {k: {name: versus(find[(tuple(base), place(base, k)[1])], find[tuple(place(base, k)[0]), place(base, k)[1]], k)
                  for name, place in PLACES.items()} for k in kits}
    return {"corpus": len(paths), "transcripts": len(none["per"]), "base": base, "nothing": summary(none),
            "base_last": summary(find[(tuple(base), "last")]), "base_pipe": summary(find[(tuple(base), "pipe")]),
            "alone": {k: versus(none, find[((k,), "last")], k) for k in base + kits}, "placed": placed,
            "hooks": {k: kit_hooks(k) for k in base + kits}}


def best(places: dict) -> str:
    """The placement that saves most while hiding no error line the session had not seen; else the one saving most."""
    safe = [name for name, v in places.items() if not v["hidden_unseen"]]
    return max(safe or list(places), key=lambda name: places[name]["net"])


def table(report: dict) -> str:
    lines = [f"corpus: {report['corpus']} transcripts, {report['transcripts']} with tool results; "
             f"{report['nothing']['results']} results, {report['nothing']['orig']:,} bytes as the tools printed them",
             f"base {'+'.join(report['base'])}: {cost(report['base_last']):,} B read (last-wins), "
             f"{cost(report['base_pipe']):,} B (piped); no trim {cost(report['nothing']):,} B", "",
             "| kit | alone: net B (hid, unseen) | " + " | ".join(f"{name}: net B (hid unseen)" for name in PLACES)
             + " | best place | touched | read-backs (B) | added context B | crashes |",
             "|---|---|" + "---|" * len(PLACES) + "---|---|---|---|---|"]
    for kit, a in report["alone"].items():
        cells = f"| {kit} | {a['net']:,} ({a['hidden']}, {a['hidden_unseen']}) |"
        if kit not in report["placed"]:
            lines.append(cells + " — |" * len(PLACES) + f" base | {a['touched']} | {a['backs']} ({a['back_bytes']:,}) | "
                         f"{a['ctx']:,} | {a['crashes']} |")
            continue
        places = report["placed"][kit]
        top = best(places)
        b = places[top]
        lines.append(cells + "".join(f" {v['net']:,} ({v['hidden_unseen']}) |" for v in places.values())
                     + f" {top} | {b['touched']} | {b['backs']} ({b['back_bytes']:,}) | {b['ctx']:,} | {b['crashes']} |")
    return "\n".join(lines)


def chain_report(opts) -> dict:
    paths = [str(p) for p in corpus(opts.corpus)]
    chain = [k for k in opts.chain.split(",") if k]
    jobs = [([], "last", paths), (chain, opts.mode, paths)] + [(chain[:i] + chain[i + 1:], opts.mode, paths)
                                                              for i in range(len(chain))]
    with ProcessPoolExecutor(max_workers=opts.jobs) as pool:
        runs = list(pool.map(replay_corpus, jobs))
    none, whole = summary(runs[0]), summary(runs[1])
    lost = [hidden(tb["rows"], tc["rows"]) for tb, tc in zip(runs[0]["per"], runs[1]["per"])]
    return {"chain": chain, "mode": opts.mode, "nothing": none, "whole": whole, "saved": cost(none) - cost(whole),
            "hidden": [sum(g[0] for g in lost), sum(g[1] for g in lost), [x for g in lost for x in g[2]][:6]],
            "each": {k: versus(r, runs[1], k) for k, r in zip(chain, runs[2:])}}


# ---------------------------------------------------------------- selftest

def selftest() -> int:
    bad, tmp = [], Path(tempfile.mkdtemp())
    long = "\n".join(f"row {i} " + "x" * 60 for i in range(400))
    recs = [{"type": "user", "message": {"content": "go"}, "cwd": str(tmp)}]
    for n, (command, out) in enumerate([("make", long), ("make", long), ("echo hi", "hi"),
                                        ("cat a.txt", "ERROR: boom\n" + long)]):
        recs.append({"type": "assistant", "cwd": str(tmp), "message": {"content": [
            {"type": "tool_use", "id": f"toolu_0{n}", "name": "Bash", "input": {"command": command}}]}})
        recs.append({"type": "user", "cwd": str(tmp), "toolUseResult": {"stdout": out, "stderr": "", "interrupted": False,
                                                                        "isImage": False},
                     "message": {"content": [{"type": "tool_result", "tool_use_id": f"toolu_0{n}", "content": out}]}})
    recs.append({"type": "assistant", "cwd": str(tmp), "message": {"content": [
        {"type": "tool_use", "id": "toolu_09", "name": "Read", "input": {"file_path": str(tmp / "scratch/out/toolu_00.txt")}}]}})
    recs.append({"type": "user", "cwd": str(tmp), "message": {"content": [{"type": "tool_result", "tool_use_id": "toolu_09",
                                                                             "content": "     1\trow 0"}]}})
    t = tmp / "t.jsonl"
    t.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    events = stream(t)
    kinds = [e["kind"] for e in events]
    bad += ["the stream lost a result or the prompt"] * (kinds.count("post") != 5 or kinds.count("prompt") != 1)
    bad += ["a Read result was not shaped as Claude Code shapes it"] * (events[-1]["resp"]["file"]["content"] != "row 0")
    bad += ["trim.pointer's hooks were not read from its installer"] * (("PostToolUse", "Bash|PowerShell") not in kit_hooks("trim.pointer"))
    nothing = replay_corpus(([], "last", [str(t)]))
    pointer = replay_corpus((["trim.pointer"], "last", [str(t)]))
    both = replay_corpus((["trim.same", "trim.pointer"], "pipe", [str(t)]))     # piped: trim.same sees the output first
    s0, s1, s2 = summary(nothing), summary(pointer), summary(both)
    bad += ["nothing installed changed an output"] * (s0["touched"] != 0 or s0["orig"] != s0["final"])
    bad += [f"trim.pointer cut {s1['touched']} outputs, not 3"] * (s1["touched"] != 3)
    bad += ["the Read of trim.pointer's own file was not a read-back"] * (s1["backs"] < 1)
    bad += ["piped, trim.same did not answer the repeat after trim.pointer"] * ("trim.same" not in both["per"][0]["rows"][1]["by"])
    bad += ["two trims together read more than one alone"] * (cost(s2) > cost(s1))
    bad += ["trim.pointer keeping an output's first line was taken for hiding it"] * (versus(nothing, pointer, "trim.pointer")["hidden"] != 0)
    row = {"tool": "Bash", "input": {"command": "x"}, "cwd": "", "final": "ERROR: boom\nok", "orig": "", "by": []}
    bad += ["a dropped error line was not counted"] * (hidden([row], [{**row, "final": "ok"}])[:2] != (1, 1))
    bad += ["an error line shown before was called unseen"] * (hidden([row, row], [row, {**row, "final": "ok"}])[:2] != (1, 0))
    for item in bad:
        print("  " + item)
    print("TRIM BENCH FAILED" if bad else f"TRIM BENCH OK (no trim {cost(s0)} B, pointer {cost(s1)} B, pointer+same piped {cost(s2)} B)")
    shutil.rmtree(tmp, ignore_errors=True)
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:2] == ["--selftest"]:
        return selftest()
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=["tournament", "chain"])
    parser.add_argument("chain", nargs="?", default="")
    parser.add_argument("--base", default="trim.pointer")
    parser.add_argument("--also", default="")
    parser.add_argument("--corpus")
    parser.add_argument("--mode", default="last", choices=["last", "pipe"])
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--json")
    opts = parser.parse_args()
    report = tournament(opts) if opts.what == "tournament" else chain_report(opts)
    if opts.json:
        Path(opts.json).write_text(json.dumps(report, indent=1, default=list), encoding="utf-8")
    if opts.what == "tournament":
        print(table(report))
    else:
        brief = {k: report[k] for k in ("chain", "mode", "saved", "hidden")}
        brief["nothing"], brief["whole"] = cost(report["nothing"]), cost(report["whole"])
        brief["each"] = {k: {x: v[x] for x in ("net", "touched", "hidden", "hidden_unseen")} for k, v in report["each"].items()}
        print(json.dumps(brief, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
