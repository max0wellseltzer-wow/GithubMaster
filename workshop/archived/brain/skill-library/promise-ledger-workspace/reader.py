"""Streamed line-range reader for a Claude Code transcript (never loads the file whole).

    python -B reader.py <file> N M [--trunc 300] [--grep REGEX]

Prints main-thread records N..M: line, role, and each text / tool_use / tool_result block truncated.
With --grep, prints only blocks matching REGEX (case-insensitive) in that range.
"""
import json
import re
import sys

sys.dont_write_bytecode = True


def blocks(e):
    m = e.get("message") or {}
    c = m.get("content")
    if isinstance(c, str):
        yield "text", c
        return
    if not isinstance(c, list):
        return
    for b in c:
        if not isinstance(b, dict):
            continue
        t = b.get("type")
        if t == "text":
            yield "text", b.get("text", "")
        elif t == "tool_use":
            yield "tool_use:" + str(b.get("name")), json.dumps(b.get("input", {}), ensure_ascii=False)
        elif t == "tool_result":
            cc = b.get("content")
            if isinstance(cc, list):
                cc = " ".join(x.get("text", "") for x in cc if isinstance(x, dict))
            yield "tool_result", str(cc)


def main(a):
    path, n, m = a[0], int(a[1]), int(a[2])
    trunc = int(a[a.index("--trunc") + 1]) if "--trunc" in a else 300
    rx = re.compile(a[a.index("--grep") + 1], re.I) if "--grep" in a else None
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except Exception:
        pass
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln, raw in enumerate(f, 1):
            if ln < n:
                continue
            if ln > m:
                break
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(e, dict) or e.get("isSidechain") or e.get("type") not in ("user", "assistant"):
                continue
            tag = "COMPACT" if e.get("isCompactSummary") else e["type"]
            for k, txt in blocks(e):
                txt = re.sub(r"<system-reminder>.*?</system-reminder>", " ", txt, flags=re.S)
                if rx and not rx.search(txt):
                    continue
                s = " ".join(txt.split())
                if rx:
                    mm = rx.search(s)
                    st = max(0, mm.start() - trunc // 2) if mm else 0
                    s = s[st:st + trunc]
                else:
                    s = s[:trunc]
                print(f"L{ln} {tag} {k}: {s}")


if __name__ == "__main__":
    main(sys.argv[1:])
