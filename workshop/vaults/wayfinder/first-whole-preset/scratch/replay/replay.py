"""Receipts from real sessions: every transcript on this PC, walked once, through the saver pieces' own code.

    python replay.py <GithubMaster>/loadout [--since 2026-11-01] [--root <folder of .jsonl>] [--json out.json]

No session is started and no token is spent. A transcript stores each tool result as the model saw it, so:
  real    the piece's own note is in the result (trim.pointer names the whole size; read.once replaced a read)
  replay  the piece was not on; its own reply() is given the stored result and says what it would have done
  gap     trim.pointer's reply() would act, but the tool is PowerShell, which its hook does not cover
Bytes are counted exactly. Byte-turns = bytes x the requests that came after in the same context (until a
compaction or the end), because every byte in the context is read back on every later request.
Usage is the API's own count per request (message.usage), one per message id, the largest output count kept.
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

G = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

MEM: dict = {}


class Dry(type(Path())):
    """A path that keeps read.once's small ledger in memory and writes nothing else."""
    def write_text(self, text, *a, **k):
        if self.parent.name == "ro":
            MEM[str(self)] = text
        return len(text)

    def read_text(self, *a, **k):
        if str(self) not in MEM:
            raise OSError("not kept")
        return MEM[str(self)]

    def mkdir(self, *a, **k):
        pass

    def unlink(self, *a, **k):
        MEM.pop(str(self), None)


trim = settings_merge.piece(G / "kits/shrink/trim/trim.pointer/trim_pointer.py")
once = settings_merge.piece(G / "kits/find/reads/reads.once/read_once.py")
trim.Path = Dry
OFF = set(settings_merge.piece(G / "kits/limit/tools/tools.lean/install.py").OFF) | \
      set(settings_merge.piece(G / "kits/limit/deny/deny.tools/install.py").UNUSED)
size = lambda text: len(text.encode("utf-8", "replace"))  # noqa: E731

tools_in = defaultdict(lambda: [0, 0, 0])        # tool -> results, bytes, byte-turns
saved = defaultdict(lambda: [0, 0, 0])           # (piece, how) -> results, bytes, byte-turns
usage = defaultdict(Counter)                     # (main|subagent, model) -> token counts
called, cold, span = Counter(), [0, 0], ["9", "0"]
seen_requests, seen_results, files, compactions = set(), set(), 0, 0


def visible(content) -> int:
    if isinstance(content, str):
        return size(content)
    return sum(size(b.get("text") or "") for b in content or [] if isinstance(b, dict))


def walk(path: Path, where: str) -> None:
    global compactions
    MEM.clear()
    session, requests, epoch, calls, last, mine, first, local = path.stem, 0, [], {}, {}, {}, True, set()

    def flush():
        for bucket, key, n in epoch:
            bucket[key][2] += n[0] * (requests - n[1])

    for line in path.open(encoding="utf-8", errors="replace"):
        if '"assistant"' not in line and '"toolUseResult"' not in line and "compact_boundary" not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        kind, stamp = row.get("type"), str(row.get("timestamp") or "")
        if stamp:
            span[0], span[1] = min(span[0], stamp), max(span[1], stamp)
        if kind == "system" and row.get("subtype") == "compact_boundary":
            flush()
            compactions += 1
            requests, epoch, last = 0, [], {}
            once.reply({"hook_event_name": "PreCompact", "session_id": session}, Dry("ro"))
        elif kind == "assistant":
            message = row.get("message") or {}
            use, mid = message.get("usage") or {}, message.get("id")
            for block in message.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    if block.get("id") not in calls and block.get("id") not in seen_results:
                        called[block.get("name")] += 1
                    calls[block.get("id")] = (block.get("name"), block.get("input") or {})
            if not mid or message.get("model") == "<synthetic>":
                continue
            if mid not in local:
                local.add(mid)
                requests += 1
                if mid not in seen_requests and not first and not use.get("cache_read_input_tokens") \
                        and (use.get("cache_creation_input_tokens") or 0) >= 10000:
                    cold[0] += 1
                    cold[1] += use["cache_creation_input_tokens"]
                first = False
            if mid not in seen_requests and (use.get("output_tokens") or 0) >= (mine.get(mid) or (0, {}, ""))[0]:
                mine[mid] = (use.get("output_tokens") or 0, use, message.get("model"))
        elif kind == "user" and isinstance(row.get("toolUseResult"), dict):
            blocks = [b for b in (row.get("message") or {}).get("content") or [] if isinstance(b, dict) and b.get("type") == "tool_result"]
            if not blocks:
                continue
            res, tid = row["toolUseResult"], blocks[0].get("tool_use_id")
            name, asked = calls.get(tid, ("?", {}))
            fresh = tid not in seen_results
            seen_results.add(tid)

            def note(bucket, key, n):
                if fresh:
                    bucket[key][0] += 1
                    bucket[key][1] += n
                epoch.append((bucket, key, (n, requests)))

            note(tools_in, name, visible(blocks[0].get("content")))
            told = {"hook_event_name": "PostToolUse", "session_id": session, "tool_input": asked, "tool_response": res,
                    "tool_use_id": tid, "cwd": "dry"}
            if isinstance(res.get("stdout"), str) and name in ("Bash", "PowerShell"):
                out = res["stdout"]
                whole = re.search(r"\[trim\.pointer: .*?the whole (\d+) bytes", out, re.S)
                if whole:
                    note(saved, ("trim.pointer", "real"), max(0, int(whole[1]) - size(out)))
                else:
                    cut = trim.reply({**told, "tool_name": "Bash"})
                    if cut:
                        gain = size(out) - size(cut["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
                        note(saved, ("trim.pointer", "replay" if name == "Bash" else "gap: PowerShell"), gain)
            file = res.get("file")
            if name == "Read" and res.get("type") == "text" and isinstance(file, dict) and isinstance(file.get("content"), str):
                key = (os.path.normcase(str(file.get("filePath") or asked.get("file_path"))), asked.get("offset"), asked.get("limit"))
                if file["content"].startswith("[read.once:"):
                    note(saved, ("reads.once", "real" if key in last else "real, size not in transcript"),
                         max(0, last.get(key, 0) - size(file["content"])))
                else:
                    again = once.reply({**told, "tool_name": "Read"}, Dry("ro"))
                    if again:
                        gain = size(file["content"]) - size(again["hookSpecificOutput"]["updatedToolOutput"]["file"]["content"])
                        note(saved, ("reads.once", "replay"), gain)
                    last[key] = size(file["content"])
    flush()
    for mid, (_, use, model) in mine.items():
        seen_requests.add(mid)
        made = use.get("cache_creation") or {}
        usage[(where, model)].update({"requests": 1, "input": use.get("input_tokens") or 0,
                                      "cache_write": use.get("cache_creation_input_tokens") or 0,
                                      "cache_write_1h": made.get("ephemeral_1h_input_tokens") or 0,
                                      "cache_read": use.get("cache_read_input_tokens") or 0, "output": use.get("output_tokens") or 0})


def main() -> None:
    global files
    arg = lambda flag, default: sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default  # noqa: E731
    root, since = Path(arg("--root", Path.home() / ".claude" / "projects")), arg("--since", "")
    for path in sorted(root.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime):
        if since and path.stat().st_mtime < __import__("datetime").datetime.fromisoformat(since).timestamp():
            continue
        files += 1
        walk(path, "subagent" if "subagents" in path.parts else "main")
    total = Counter()
    for counts in usage.values():
        total.update(counts)
    out = {"files": files, "span": span, "compactions": compactions, "requests": total["requests"], "usage_total": dict(total),
           "usage": {" | ".join(map(str, k)): dict(v) for k, v in sorted(usage.items(), key=lambda kv: -kv[1]["cache_read"])},
           "cold_requests_after_first": {"n": cold[0], "cache_write_tokens": cold[1]},
           "tool_calls": sum(called.values()), "denied_tools_called": {n: called[n] for n in sorted(OFF) if called[n]},
           "saved": {" | ".join(k): v for k, v in sorted(saved.items())},
           "results_in": {k: v for k, v in sorted(tools_in.items(), key=lambda kv: -kv[1][2])[:14]},
           "results_in_all": [sum(v[i] for v in tools_in.values()) for i in range(3)]}
    text = json.dumps(out, indent=1)
    if "--json" in sys.argv:
        Path(arg("--json", "")).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
