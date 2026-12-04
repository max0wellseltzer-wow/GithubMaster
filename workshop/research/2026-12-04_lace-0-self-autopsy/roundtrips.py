"""roundtrips - what each model round trip cost in a Claude Code transcript, and how many look mergeable.

    python -I -B roundtrips.py <session>.jsonl [--read-weight 0.05]

Every model call re-reads the whole context from cache. So a turn that makes ONE small read-only tool call still
pays for the whole context again. This prints, per main-thread model call: context tokens, cache-read tokens,
output tokens, the tools it called, and whether the call looks MERGEABLE with the one before: both made only
read-only calls (Read, Grep, Glob, or a Bash command made only of read verbs) and nothing in this call's input
quotes the previous result (no shared 8+ character name, paths split at /). That is a heuristic, so the saving is an UPPER bound.

Saving bound = the cache-read tokens of each mergeable call, times --read-weight (0.1 = API list price of a cache
read relative to fresh input; GithubMaster's usageGHM.py uses 0.05 for 5.5 models). Standard library only.
"""
from __future__ import annotations
import json, re, sys

READ_TOOLS = {"Read", "Grep", "Glob"}
READ_VERBS = {"ls", "cat", "head", "tail", "wc", "grep", "find", "sed", "du", "git", "which", "echo", "cd", "for",
              "do", "done", "python3", "awk", "sort", "uniq", "tr", "cut", "stat", "file", "test", "[", "true", "timeout", "xargs", "tr", "printf"}


def readonly(tool: dict) -> bool:
    if tool.get("name") in READ_TOOLS:
        return True
    if tool.get("name") != "Bash":
        return False
    cmd = str(tool.get("input", {}).get("command", ""))
    cmd = re.sub(r"\"(?:\\.|[^\"\\])*\"|'[^']*'", "Q", cmd)   # quoted text is data, not commands
    cmd = re.sub(r"<<'?(\w+)'?.*?^\1$", "", cmd, flags=re.S | re.M)  # heredoc bodies too
    cmd = re.sub(r"\d*>&\d|&&", ";", cmd)   # 2>&1 and && are not commands
    if re.search(r"(^|[^2&])>\s*[^&]|\brm\b|\bmv\b|\bcp\b|\btee\b|\bsed\s+-i|\bgit (commit|push|add|checkout|reset)", cmd):
        return False
    cmd = re.sub(r"\b[A-Z_][A-Z0-9_]*=\S+\s*;?", "", cmd)
    words = {w.split("/")[-1] for w in re.findall(r"(?:^|[|;&]\s*|\$\(|\bdo\s+)([\w./\[-]+)", cmd)}
    return bool(words) and words <= READ_VERBS


def main(argv: list[str]) -> int:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    weight = float(argv[argv.index("--read-weight") + 1]) if "--read-weight" in argv else 0.1
    calls: dict[str, dict] = {}
    results: dict[str, str] = {}
    for line in open(argv[0], encoding="utf-8"):
        d = json.loads(line)
        if d.get("isSidechain"):
            continue
        m = d.get("message") if isinstance(d.get("message"), dict) else {}
        if d.get("type") == "assistant":
            c = calls.setdefault(m["id"], {"usage": m.get("usage", {}), "tools": []})
            c["tools"] += [x for x in m.get("content", []) if x.get("type") == "tool_use"]
        elif d.get("type") == "user" and isinstance(m.get("content"), list):
            for x in m["content"]:
                if x.get("type") == "tool_result":
                    cont = x.get("content")
                    results[x["tool_use_id"]] = cont if isinstance(cont, str) else json.dumps(cont)
    rows, prev, total_read, bound = [], None, 0, 0.0
    for i, c in enumerate(calls.values(), 1):
        u = c["usage"]
        read = int(u.get("cache_read_input_tokens") or 0)
        ctx = read + int(u.get("cache_creation_input_tokens") or 0) + int(u.get("input_tokens") or 0)
        ro = bool(c["tools"]) and all(readonly(t) for t in c["tools"])
        mergeable = False
        if ro and prev and prev["ro"]:
            mine = json.dumps([t.get("input") for t in c["tools"]])
            before = " ".join(results.get(t.get("id"), "") for t in prev["tools"])
            quoted = any(s in before for s in re.findall(r"[^\s\"',;|/]{8,}", mine))
            mergeable = not quoted
        if mergeable:
            bound += weight * read
        total_read += read
        rows.append((i, ctx, read, int(u.get("output_tokens") or 0), ",".join(t["name"] for t in c["tools"]) or "-",
                     "MERGEABLE" if mergeable else ""))
        prev = {"ro": ro, "tools": c["tools"]}
    print("call  context  cache_read  output  tools  note")
    for r in rows:
        print("%4d %8d %11d %7d  %s  %s" % r)
    n = sum(1 for r in rows if r[5])
    print(f"\n{len(rows)} model calls, {total_read} cache-read tokens, {n} look mergeable with the call before.")
    print(f"Upper-bound saving from merging them: {bound:.0f} input-equivalent tokens at read weight {weight}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
