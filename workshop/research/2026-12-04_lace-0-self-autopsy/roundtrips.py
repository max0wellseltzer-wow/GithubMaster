"""roundtrips - what each model round trip cost in a Claude Code transcript, and what share went on finding things.

    python -I -B roundtrips.py <session>.jsonl                  # one row per model call
    python -I -B roundtrips.py --tax <file-or-folder>...        # one row per transcript: the discovery tax
    python -I -B roundtrips.py --selftest

Every model call re-reads the whole context from cache, so a turn that makes ONE small read-only tool call still pays
for the whole context again. Each model call is one of:
    find   every tool it called only reads (Read, Grep, Glob, or a Bash command made only of read verbs)
    act    it called a tool that writes, runs or spawns something
    wait   it only waited (Monitor, or a Bash sleep/until loop)
    talk   it called no tool, or only StructuredOutput (the answer)
A find call is CHAINED when its input names something the previous call's results showed (an 8+ character name,
paths split at /): it could not have been asked earlier. It is FREE when the call before was also a find call and
nothing chains them: it could have gone in the same turn. FREE is a regex verdict, so its saving is an UPPER bound;
a hand check of one session found 1 truly free call of 3 marked (README.md here).

Discovery tax = the priced cost of the find calls / the priced cost of all calls. Price of one call, in fresh-input
tokens: input + cache write x (2.0 at the 1-hour cache, 1.25 at 5 minutes; usageGHM's WRITE_1H, WRITE_5M) + cache read
x read weight (0.05 for 5.5 models, else 0.1, as usageGHM prices it) + output x --out-weight (default 5, the API's
output/input price ratio for Opus-class models; an assumption, not a measured usage-limit weight).

A file whose every line is a side chain (a helper agent's own transcript) is read whole; otherwise side chains are
skipped and the main thread is scored. Standard library only; reads transcripts with usageGHM.read_jsonl.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "loadout"))
from usageGHM import WRITE_1H, WRITE_5M, read_jsonl  # noqa: E402

READ_TOOLS = {"Read", "Grep", "Glob", "ToolSearch"}
WAIT_TOOLS = {"Monitor", "TaskOutput"}
ANSWER_TOOLS = {"StructuredOutput"}
READ_VERBS = {"ls", "cat", "head", "tail", "wc", "grep", "rg", "find", "sed", "du", "git", "which", "echo", "cd", "for",
              "do", "done", "python3", "awk", "sort", "uniq", "tr", "cut", "stat", "file", "test", "[", "true",
              "timeout", "xargs", "printf", "jq", "diff", "tree", "pwd", "realpath", "basename", "dirname", "nl",
              "set", "pgrep", "ps", "env", "date", "readlink", "type", "command", "column", "fold", "md5sum", "sha256sum"}
WRITE_MARK = re.compile(r"(^|[^2&])>\s*[^&]|\brm\b|\bmv\b|\bcp\b|\btee\b|\bsed\s+-i|\bmkdir\b|\btouch\b|"
                        r"\bgit (commit|push|add|checkout|reset|merge|stash)")
NAME = re.compile(r"[^\s\"',;|/]{8,}")


def readonly(tool: dict) -> bool:
    """True when this tool call only reads."""
    if tool.get("name") in READ_TOOLS:
        return True
    if tool.get("name") != "Bash":
        return False
    cmd = str(tool.get("input", {}).get("command", ""))
    cmd = re.sub(r"<<'?(\w+)'?.*?^\1$", "<<H", cmd, flags=re.S | re.M)   # a heredoc body is data
    cmd = re.sub(r"\"(?:\\.|[^\"\\])*\"|'[^']*'", "Q", cmd)               # so is quoted text
    cmd = re.sub(r"\d*>&\d|&&|\|\|", ";", cmd)                            # 2>&1, && and || are not commands
    if "<<H" in cmd or WRITE_MARK.search(cmd):
        return False
    cmd = re.sub(r"\b[A-Z_][A-Z0-9_]*=\S+\s*;?", "", cmd)                 # VAR=value
    words = {w.split("/")[-1] for w in re.findall(r"(?:^|[|;&]\s*|\$\(|\bdo\s+)([\w./\[-]+)", cmd)}
    return bool(words) and words <= READ_VERBS


def load(path: Path) -> list[dict]:
    """One dict per model call: usage, model, tools; plus 'results' (tool_use_id -> text) on the first."""
    lines, _ = read_jsonl(path)
    whole = all(item.get("isSidechain") for item in lines if item.get("type") in ("assistant", "user"))
    calls: dict[str, dict] = {}
    results: dict[str, str] = {}
    for item in lines:
        if item.get("isSidechain") and not whole:
            continue
        m = item.get("message") if isinstance(item.get("message"), dict) else {}
        if item.get("type") == "assistant" and isinstance(m.get("usage"), dict):
            c = calls.setdefault(str(m.get("id") or len(calls)), {"usage": {}, "model": str(m.get("model", "")), "tools": []})
            c["usage"] = m["usage"]
            c["tools"] += [x for x in m.get("content", []) if isinstance(x, dict) and x.get("type") == "tool_use"]
        elif item.get("type") == "user" and isinstance(m.get("content"), list):
            for x in m["content"]:
                if isinstance(x, dict) and x.get("type") == "tool_result":
                    cont = x.get("content")
                    results[str(x.get("tool_use_id"))] = cont if isinstance(cont, str) else json.dumps(cont)
    out = list(calls.values())
    for c in out:
        c["results"] = results
    return out


def price(c: dict, out_weight: float) -> float:
    u = c["usage"]
    get = lambda key: int(u.get(key) or 0)  # noqa: E731
    wrote = get("cache_creation_input_tokens")
    split = u.get("cache_creation") if isinstance(u.get("cache_creation"), dict) else {}
    hour = int(split.get("ephemeral_1h_input_tokens") or 0)
    read_w = 0.05 if "5-5" in c["model"] else 0.1
    return (get("input_tokens") + WRITE_1H * hour + WRITE_5M * (wrote - hour)
            + read_w * get("cache_read_input_tokens") + out_weight * get("output_tokens"))


def classify(calls: list[dict]) -> list[dict]:
    """Add kind (find/act/talk) and link (chained/free/'') to each call."""
    prev = None
    for c in calls:
        tools = [t for t in c["tools"] if t.get("name") not in ANSWER_TOOLS]
        waits = [t for t in tools if t.get("name") in WAIT_TOOLS or (t.get("name") == "Bash" and
                 re.match(r"\s*(sleep|until)\b", str(t.get("input", {}).get("command", ""))))]
        c["kind"] = ("talk" if not tools else "wait" if len(waits) == len(tools)
                     else "find" if all(readonly(t) for t in tools) else "act")
        c["link"] = ""
        if c["kind"] == "find" and prev is not None:
            mine = json.dumps([t.get("input") for t in c["tools"]])
            before = " ".join(c["results"].get(str(t.get("id")), "") for t in prev["tools"])
            if any(s in before for s in NAME.findall(mine)):
                c["link"] = "chained"
            elif prev["kind"] == "find":
                c["link"] = "free"
        prev = c
    return calls


def tax_row(path: Path, out_weight: float) -> dict | None:
    calls = classify(load(path))
    if not calls:
        return None
    priced = [price(c, out_weight) for c in calls]
    total = sum(priced) or 1.0
    find = sum(p for p, c in zip(priced, calls) if c["kind"] == "find")
    free = sum(p for p, c in zip(priced, calls) if c["link"] == "free")
    first_act = next((i for i, c in enumerate(calls, 1) if c["kind"] == "act"), 0)
    return {"session": path.stem[:14], "calls": len(calls), "find": sum(c["kind"] == "find" for c in calls),
            "chained": sum(c["link"] == "chained" for c in calls), "free": sum(c["link"] == "free" for c in calls),
            "first_act": first_act, "priced": round(total), "tax": find / total, "free_share": free / total}


def files(args: list[str]) -> list[Path]:
    out: list[Path] = []
    for a in args:
        p = Path(a)
        out += sorted(p.rglob("*.jsonl")) if p.is_dir() else [p]
    return [p for p in out if p.name != "journal.jsonl"]


def selftest() -> int:
    bash = lambda cmd: {"name": "Bash", "input": {"command": cmd}}  # noqa: E731
    cases = [(bash("cd x; ls; grep -rn \"a|b\" . 2>&1 | head"), True), (bash("echo hi > f"), False),
             (bash("python3 - <<'EOF'\nopen('f','w')\nEOF"), False), (bash("T=/a/b; wc -l $T"), True),
             (bash("git commit -m x"), False), ({"name": "Read", "input": {}}, True), ({"name": "Edit"}, False),
             (bash("claude -p hi"), False), (bash("mkdir -p d || true"), False),
             (bash("set -u; ps aux | head; pgrep -fa x"), True)]
    bad = [cmd for cmd, want in cases if readonly(cmd) != want]
    calls = classify([
        {"usage": {"output_tokens": 1}, "model": "m", "tools": [{"id": "1", **bash("ls")}],
         "results": {"1": "found_this_file.py", "2": "x"}},
        {"usage": {}, "model": "m", "tools": [{"id": "2", **bash("cat found_this_file.py")}], "results": {}},
        {"usage": {}, "model": "m", "tools": [{"id": "3", **bash("wc -l other_unrelated.txt")}], "results": {}},
        {"usage": {}, "model": "m", "tools": [], "results": {}}])
    calls[1]["results"] = calls[2]["results"] = calls[0]["results"]
    calls = classify(calls)
    got = [(c["kind"], c["link"]) for c in calls]
    want = [("find", ""), ("find", "chained"), ("find", "free"), ("talk", "")]
    waited = classify([{"usage": {}, "model": "m", "tools": [{"name": "Monitor"}], "results": {}},
                       {"usage": {}, "model": "m", "tools": [{"name": "StructuredOutput"}], "results": {}}])
    bad += [f"wait/answer {[c['kind'] for c in waited]}"] if [c["kind"] for c in waited] != ["wait", "talk"] else []
    bad += [f"classify {got}"] if got != want else []
    one = {"usage": {"input_tokens": 1, "cache_creation_input_tokens": 10, "cache_read_input_tokens": 100,
                     "output_tokens": 2, "cache_creation": {"ephemeral_1h_input_tokens": 10}}, "model": "claude-x-5-5"}
    bad += [f"price {price(one, 5)}"] if abs(price(one, 5) - (1 + 20 + 5 + 10)) > 1e-9 else []
    print("roundtrips selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return selftest()
    out_weight = float(argv[argv.index("--out-weight") + 1]) if "--out-weight" in argv else 5.0
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--out-weight")]
    if argv[0] == "--tax":
        rows = [r for r in (tax_row(p, out_weight) for p in files(args)) if r]
        print("session         calls  find  chained  free  first_act    priced    tax  free_share")
        for r in sorted(rows, key=lambda r: -r["priced"]):
            print(f"{r['session']:<14} {r['calls']:>6} {r['find']:>5} {r['chained']:>8} {r['free']:>5} {r['first_act']:>10}"
                  f" {r['priced']:>9} {100 * r['tax']:>5.0f}% {100 * r['free_share']:>10.1f}%")
        total = sum(r["priced"] for r in rows) or 1
        print(f"\n{len(rows)} transcripts. Priced-weighted discovery tax: "
              f"{100 * sum(r['tax'] * r['priced'] for r in rows) / total:.0f}%; free (batchable, upper bound): "
              f"{100 * sum(r['free_share'] * r['priced'] for r in rows) / total:.1f}%.")
        return 0
    calls = classify(load(Path(args[0])))
    print("call  context  cache_read  output   priced  kind  link   tools")
    for i, c in enumerate(calls, 1):
        u = c["usage"]
        read = int(u.get("cache_read_input_tokens") or 0)
        ctx = read + int(u.get("cache_creation_input_tokens") or 0) + int(u.get("input_tokens") or 0)
        print(f"{i:4d} {ctx:8d} {read:11d} {int(u.get('output_tokens') or 0):7d} {price(c, out_weight):8.0f}  {c['kind']:<5} "
              f"{c['link']:<7} {','.join(t.get('name', '?') for t in c['tools']) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
