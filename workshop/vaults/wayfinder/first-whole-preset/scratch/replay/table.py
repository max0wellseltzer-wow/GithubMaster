"""One walk over every transcript -> table.pkl: per context, its requests and everything that entered it between them.

    python table.py <GithubMaster>/loadout <out.pkl> [--root <folder>]

A context is one .jsonl (a main session or one subagent). requests: one per API message id, in order.
items: (at, kind, label, bytes, fresh, extra) where `at` = how many requests the file had made when the thing arrived.
"""
import json
import os
import pickle
import re
import sys
from datetime import datetime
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
CONFIGS = [(6000, 40, 40), (4000, 40, 40), (3000, 30, 30), (2000, 20, 20), (6000, 20, 20), (4000, 20, 20)]
size = lambda text: len(text.encode("utf-8", "replace"))  # noqa: E731
seen_req, seen_item = set(), set()


def visible(content) -> int:
    if isinstance(content, str):
        return size(content)
    return sum(size(b.get("text") or "") for b in content or [] if isinstance(b, dict))


def stamp(text):
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def sweep(out: str, told: dict) -> dict:
    gains = {}
    for limit, head, tail in CONFIGS:
        trim.LIMIT, trim.HEAD, trim.TAIL = limit, head, tail
        cut = trim.reply({**told, "tool_name": "Bash"})
        gains[(limit, head, tail)] = size(out) - size(cut["hookSpecificOutput"]["updatedToolOutput"]["stdout"]) if cut else 0
    return gains


def attachment(a: dict):
    kind = a.get("type")
    if kind in ("hook_additional_context", "hook_success"):
        content = a.get("content")
        text = "\n".join(content) if isinstance(content, list) else (content or "")
        if not text.strip():
            return None
        sig = re.sub(r"[^A-Za-z ]", "", text)[:28].strip()
        return f"hook:{a.get('hookEvent')}:{sig}", size(text)
    return f"att:{kind}", size(json.dumps(a))


def walk(path: Path, root: Path) -> dict:
    where = "subagent" if "subagents" in path.parts else "main"
    meta = {}
    if where == "subagent":
        try:
            meta = json.loads(path.with_suffix("").with_suffix(".meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
    ctx = {"file": str(path.relative_to(root)), "where": where, "project": path.relative_to(root).parts[0],
           "agent": meta.get("agentType"), "requests": [], "items": [], "boundaries": []}
    by_id, calls, later_inputs = {}, {}, []
    for line in path.open(encoding="utf-8", errors="replace"):
        if '"type":"api-request' in line or '"type": "api-request' in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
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
            if not mid or m.get("model") == "<synthetic>":
                continue
            if mid not in by_id:
                by_id[mid] = {"mid": mid, "fresh": mid not in seen_req, "model": m.get("model"), "effort": row.get("effort"),
                              "ts": stamp(row.get("timestamp")), "out": 0, "version": row.get("version")}
                ctx["requests"].append(by_id[mid])
            r = by_id[mid]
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
                    res, extra = row.get("toolUseResult"), {}
                    if isinstance(res, dict) and isinstance(res.get("stdout"), str) and name in ("Bash", "PowerShell"):
                        out = res["stdout"]
                        whole = re.search(r"\[trim\.pointer: .*?the whole (\d+) bytes are in (\S+?\.txt)", out, re.S)
                        if whole:
                            extra = {"real": max(0, int(whole[1]) - size(out)), "kept": whole[2].rsplit("/", 1)[-1]}
                        elif size(out) > 2000:
                            extra = {"sweep": sweep(out, {"tool_response": res, "tool_input": asked, "tool_use_id": b.get("tool_use_id"), "cwd": "dry"})}
                    file = res.get("file") if isinstance(res, dict) else None
                    if name == "Read" and isinstance(file, dict) and isinstance(file.get("content"), str):
                        extra = {"read": (os.path.normcase(str(file.get("filePath") or asked.get("file_path"))), asked.get("offset"),
                                          asked.get("limit"), size(file["content"]), file.get("numLines"), file.get("totalLines"))}
                    ctx["items"].append((n, "tool", name, visible(b.get("content")), fresh, extra or None))
    for at, kind, label, n, fresh, extra in ctx["items"]:           # was a kept whole output read back later in the same file?
        if extra and "kept" in extra:
            extra["readback"] = any(seq >= at and extra["kept"] in text for seq, text in later_inputs)
    seen_req.update(r["mid"] for r in ctx["requests"])
    return ctx


def main() -> None:
    root = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else Path.home() / ".claude" / "projects"
    out = [walk(path, root) for path in sorted(root.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)]
    Path(sys.argv[2]).write_bytes(pickle.dumps(out))
    print(len(out), "contexts,", sum(len(c["requests"]) for c in out), "request rows,", sum(len(c["items"]) for c in out), "items")


if __name__ == "__main__":
    main()
