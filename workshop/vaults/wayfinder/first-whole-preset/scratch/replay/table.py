"""One walk over every transcript -> table.pkl: per context, its requests and everything that entered it between them.

    python table.py <GithubMaster>/loadout <out.pkl> [--root <folder>] [--project <glob>]... [--skip <glob>|none]...

A context is one .jsonl (a main session or one subagent). requests: one per API message id, in order.
items: (at, kind, label, bytes, fresh, extra) where `at` = how many requests the file had made when the thing arrived.
Projects (the first folder under --root) whose name matches a --skip glob are left out; by default the probe, bench
and live-proof folders (SKIP), which are runs made to test a piece, not work. `--skip none` keeps them all; --project
keeps only the projects matching one of its globs. Only attachment types in COUNTED are taken as context; every other
type is tallied and printed as 'not counted' (prompt_snapshot is a record of the system prompt, structured_output the
reply a workflow read back: neither is a thing added to the conversation).
"""
import json
import os
import pickle
import re
import sys
from collections import Counter
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path

G = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


class Dry(type(Path())):
    def write_text(self, text, *a, **k):
        return len(text)

    def mkdir(self, *a, **k):
        pass


trim = settings_merge.piece(G / "kits/shrink/trim/trim.pointer/trim_pointer.py")
trim.Path = Dry
KNOBS = ("LIMIT", "KEEP")                      # trim.pointer's byte knobs: acts over LIMIT bytes, keeps KEEP bytes
for knob in KNOBS:                             # a sweep of knobs the piece no longer has would report its own numbers
    assert hasattr(trim, knob), f"trim_pointer.py has no {knob}: the sweep below is out of date"
CONFIGS = [(6000, 4000), (4000, 3000), (3000, 2000), (2000, 1500), (8000, 4000), (6000, 2000)]
SKIP = ("*probe-*", "*-tmp-exam-*", "*-tmp-tmp*", "*-scratchpad-*")      # probes, bench exams, live proofs
COUNTED = {"hook_additional_context", "hook_success", "hook_blocking_error", "hook_non_blocking_error", "hook_system_message",
           "hook_stopped_continuation", "nested_memory", "file", "edited_text_file", "compact_file_reference",
           "read_truncation_notice", "skill_listing", "deferred_tools_delta", "agent_listing_delta", "mcp_instructions_delta",
           "output_style", "output_style_instructions", "queued_command", "task_reminder", "total_tokens_reminder",
           "silent_turn_reminder", "date", "model", "environment", "session_context", "tool_hosts_notice",
           "remote_session_change", "max_turns_reached", "ultra_effort_enter", "workflow_keyword_request", "todo",
           "plan_mode", "critical_system_reminder", "diagnostics", "selected_lines_in_ide", "opened_file_in_ide"}
# trim.pointer's notes: the head-and-tail and long-lines forms open a line (the first of an output); the pytest form
# is an output's last line. Anchored so that a command which prints an old note (a grep of a log) is not a cut.
NOTE_LINES = re.compile(r"(?m)^\[trim\.pointer: \d+ lines, (\d+) bytes \(~\d+ tokens\); (?:the middle is left out|long lines cut); "
                        r"the whole text is in (\S+?\.txt)")
NOTE_WHOLE = re.compile(r"\[trim\.pointer: [^\]\n]*?the whole (\d+) bytes are in (\S+?\.txt)\]?\s*$")
size = lambda text: len(text.encode("utf-8", "replace"))  # noqa: E731
seen_req, seen_item = set(), set()
not_counted = Counter()


def visible(content) -> int:
    if isinstance(content, str):
        return size(content)
    return sum(size(b.get("text") or "") for b in content or [] if isinstance(b, dict))


def shown(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text") or "" for b in content or [] if isinstance(b, dict))


def stamp(text):
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def sweep(out: str, told: dict) -> dict:
    gains, before = {}, {k: getattr(trim, k) for k in KNOBS}
    try:
        for limit, keep in CONFIGS:
            trim.LIMIT, trim.KEEP = limit, keep
            cut = trim.reply({**told, "tool_name": "Bash"})
            gains[(limit, keep)] = size(out) - size(cut["hookSpecificOutput"]["updatedToolOutput"]["stdout"]) if cut else 0
    finally:
        for k, v in before.items():
            setattr(trim, k, v)
    return gains


def notes(*texts) -> dict:
    """Every trim.pointer note in what the session saw: {kept file: whole bytes}, in all three of its forms."""
    found = {}
    for text in texts:
        text = (text or "").split("Preview (first 2KB):\n", 1)[-1]          # a persisted output: its preview
        for whole, where in [*NOTE_LINES.findall(text), *NOTE_WHOLE.findall(text)]:
            found[where.rsplit("/", 1)[-1]] = int(whole)
    return found


def attachment(a: dict):
    kind = a.get("type")
    if kind not in COUNTED:
        not_counted[kind] += 1
        return None
    if kind in ("hook_additional_context", "hook_success"):
        content = a.get("content")
        text = "\n".join(content) if isinstance(content, list) else (content or "")
        if not text.strip():
            return None
        sig = re.sub(r"[^A-Za-z ]", "", text)[:28].strip()
        return f"hook:{a.get('hookEvent')}:{sig}", size(text)
    return f"att:{kind}", size(json.dumps(a))


def edits(m: dict) -> tuple:
    """Tool uses and input tokens the API cleared for this reply (context_management.applied_edits)."""
    cm = m.get("context_management") or (m.get("usage") or {}).get("context_management") or {}
    done = [e for e in cm.get("applied_edits") or [] if isinstance(e, dict)]
    return sum(e.get("cleared_tool_uses") or 0 for e in done), sum(e.get("cleared_input_tokens") or 0 for e in done)


def walk(path: Path, root: Path) -> dict:
    where = "subagent" if "subagents" in path.parts else "main"
    meta = {}
    if where == "subagent":
        try:
            meta = json.loads(path.with_suffix("").with_suffix(".meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
    ctx = {"file": str(path.relative_to(root)), "where": where, "project": path.relative_to(root).parts[0],
           "agent": meta.get("agentType"), "cwd": None, "requests": [], "items": [], "boundaries": [], "sub": None}
    by_id, calls, later_inputs, last_text = {}, {}, [], ""
    for line in path.open(encoding="utf-8", errors="replace"):
        if '"type":"api-request' in line or '"type": "api-request' in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        ctx["cwd"] = ctx["cwd"] or row.get("cwd")
        kind, n = row.get("type"), len(ctx["requests"])
        if kind == "system" and row.get("subtype") == "compact_boundary":
            ctx["boundaries"].append((n, json.dumps(row.get("compactMetadata") or {k: v for k, v in row.items() if k in ("trigger", "content", "preTokens")})[:300]))
        elif kind == "assistant":
            m = row.get("message") or {}
            u, mid = m.get("usage") or {}, m.get("id")
            for b in m.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    calls[b.get("id")] = (b.get("name"), b.get("input") or {})
                    later_inputs.append((n, json.dumps(b.get("input") or {})))
            said = "\n".join(b.get("text") or "" if b.get("type") == "text" else json.dumps(b.get("input") or {})
                             for b in m.get("content") or [] if isinstance(b, dict) and (b.get("type") == "text" or
                                                                                          b.get("name") == "StructuredOutput"))
            last_text = said if said.strip() else last_text
            if not mid or m.get("model") == "<synthetic>":
                continue
            if mid not in by_id:
                by_id[mid] = {"mid": mid, "fresh": mid not in seen_req, "model": m.get("model"), "effort": row.get("effort"),
                              "ts": stamp(row.get("timestamp")), "out": 0, "version": row.get("version"), "cleared": (0, 0)}
                ctx["requests"].append(by_id[mid])
            r = by_id[mid]
            r["cleared"] = max(r["cleared"], edits(m))
            if (u.get("output_tokens") or 0) >= r["out"]:
                made = u.get("cache_creation") or {}
                r.update(out=u.get("output_tokens") or 0, think=(u.get("output_tokens_details") or {}).get("thinking_tokens") or 0,
                         inp=u.get("input_tokens") or 0, cr=u.get("cache_read_input_tokens") or 0,
                         cw=u.get("cache_creation_input_tokens") or 0, cw1h=made.get("ephemeral_1h_input_tokens") or 0)
        elif kind == "attachment":
            got = attachment(row.get("attachment") or {})
            if got:
                fresh = row.get("uuid") not in seen_item
                seen_item.add(row.get("uuid"))
                ctx["items"].append((n, "att", got[0], got[1], fresh, None))
        elif kind == "user":
            content = (row.get("message") or {}).get("content")
            fresh = row.get("uuid") not in seen_item
            seen_item.add(row.get("uuid"))
            if isinstance(content, str):
                ctx["items"].append((n, "user", "text", size(content), fresh, None))
                continue
            for b in content or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text":
                    ctx["items"].append((n, "user", "text", size(b.get("text") or ""), fresh, None))
                elif b.get("type") == "image":
                    ctx["items"].append((n, "user", "image", 1, fresh, None))
                elif b.get("type") == "tool_result":
                    name, asked = calls.get(b.get("tool_use_id"), ("?", {}))
                    res, extra, seen = row.get("toolUseResult"), {}, shown(b.get("content"))
                    persisted = "<persisted-output>" in seen or (isinstance(res, dict) and bool(res.get("persistedOutputPath")))
                    if name in ("Bash", "PowerShell") and (isinstance(res, dict) and isinstance(res.get("stdout"), str) or res is None):
                        if res is None:                                # a subagent's transcript keeps only what was shown
                            res = {"stdout": seen, "stderr": "", "interrupted": False, "isImage": False}
                        out = res["stdout"]
                        cuts = notes(out, res.get("stderr") if isinstance(res.get("stderr"), str) else "", seen)
                        # Cut, then the CLI put the cut text in a file anyway: the model saw a 2 KB preview, as it would
                        # have of the whole output, so the cut saved nothing in context. Not a real cut (E6).
                        if cuts and persisted:
                            extra = {"persisted": True, "kept": sorted(cuts)[0], "cuts": cuts}
                        elif cuts:                                     # bytes saved: the whole outputs less what was shown
                            extra = {"real": max(0, sum(cuts.values()) - size(seen)), "kept": sorted(cuts)[0], "cuts": cuts}
                        elif b.get("is_error"):
                            extra = {"error": True}                    # PostToolUse does not fire for a failing command
                        elif persisted:
                            extra = {"persisted": True}                # the CLI already put it in a file; the model saw a preview
                        elif size(out) > 2000:
                            extra = {"sweep": sweep(out, {"tool_response": res, "tool_input": asked, "tool_use_id": b.get("tool_use_id"), "cwd": "dry"})}
                    file = res.get("file") if isinstance(res, dict) else None
                    if name == "Read" and isinstance(file, dict) and isinstance(file.get("content"), str):
                        extra = {"read": (os.path.normcase(str(file.get("filePath") or asked.get("file_path"))), asked.get("offset"),
                                          asked.get("limit"), size(file["content"]), file.get("numLines"), file.get("totalLines"))}
                    ctx["items"].append((n, "tool", name, visible(b.get("content")), fresh, extra or None))
    for at, kind, label, n, fresh, extra in ctx["items"]:           # was a kept whole output read back later in the same file?
        if extra and "kept" in extra:
            extra["readback"] = any(seq >= at and any(k in text for k in extra["cuts"]) for seq, text in later_inputs)
    rs = [r for r in ctx["requests"] if "inp" in r]
    if where == "subagent" and rs:                                   # the subagent column: what one subagent cost and gave back
        ctx["sub"] = {"model": rs[0]["model"], "base": rs[0]["inp"] + rs[0]["cr"] + rs[0]["cw"], "requests": len(rs),
                      "return_bytes": size(last_text)}
    seen_req.update(r["mid"] for r in ctx["requests"])
    return ctx


def flags(name: str) -> list:
    return [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == name]


def chosen(project: str, keep: list, skip: list) -> bool:
    return (not keep or any(fnmatch(project, g) for g in keep)) and not any(fnmatch(project, g) for g in skip)


def main() -> None:
    root = Path(flags("--root")[-1]) if "--root" in sys.argv else Path.home() / ".claude" / "projects"
    keep, skip = flags("--project"), flags("--skip")
    skip = [] if "none" in skip else (skip or list(SKIP))
    paths = sorted(root.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    left = Counter(p.relative_to(root).parts[0] for p in paths if not chosen(p.relative_to(root).parts[0], keep, skip))
    out = [walk(path, root) for path in paths if chosen(path.relative_to(root).parts[0], keep, skip)]
    Path(sys.argv[2]).write_bytes(pickle.dumps(out))
    print(len(out), "contexts,", sum(len(c["requests"]) for c in out), "request rows,", sum(len(c["items"]) for c in out), "items,",
          sum(len(c["boundaries"]) for c in out), "compactions")
    print("skipped:", len(left), "projects,", sum(left.values()), "files (globs:", ", ".join(skip) or "none", ")")
    print("attachments not counted as context:", dict(not_counted.most_common()))


if __name__ == "__main__":
    main()
