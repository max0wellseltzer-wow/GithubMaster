"""consent - does what I am about to touch match exactly what Max approved?

Reads Max's approval (his words, or his latest message with --last) and the list of targets a delete, archive,
close or rule edit is about to touch, and compares them:

  MATCH  the count he said ("those two", "3", "both", "all four") equals the targets, every item he named is in the
         list, nothing he excluded ("except X", "not X", "keep X") is in it
  OVER   more targets than he said, or a target he excluded         -> HOLD (exit 1)
  UNDER  fewer targets than he said, or an item he named is missing -> HOLD (exit 1)
  ALL    he said "all"/"every": the scope is the list he was shown; print it beside his words and check they agree
  NONE   no count, no names: his words do not scope the action      -> HOLD (exit 1); ask him

    python consent.py "those two, but keep fix-x" -- fix-a fix-b
    python consent.py --last [--project SUBSTR] -- fix-a fix-b fix-c
    python consent.py "QUOTE" --targets-file list.txt
    python consent.py --selftest
Stdlib only. Reads only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
WORDS = {"one": 1, "single": 1, "two": 2, "both": 2, "pair": 2, "three": 3, "four": 4, "five": 5, "six": 6,
         "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
COUNT = re.compile(r"\b(?:the|those|these|that|all|first|last|only|just)?\s*(\d{1,3}|" + "|".join(WORDS) + r")\b", re.I)
ALL = re.compile(r"\b(all|every|each|everything|any of them)\b", re.I)
EXCEPT = re.compile(r"\b(?:except|but not|not|keep|leave|skip|apart from|other than)\s+(?:the\s+)?([\w./:-]+)", re.I)
STOP = {"the", "a", "an", "it", "them", "that", "this", "those", "these", "one", "any", "anything", "all"}
NOT_MAX = ("<", "Caveat:", "This session is being continued")  # hook text and the compaction summary


def scope(quote: str, targets: list) -> dict:
    """What the words allow, against the targets."""
    low = quote.lower()
    excluded = {m.group(1).strip(".,;") for m in EXCEPT.finditer(quote)} - STOP
    named = [t for t in targets if re.search(r"(?<![\w-])" + re.escape(t.lower()) + r"(?![\w-])", low)]
    named = [t for t in named if t not in excluded and not any(t.lower() == e.lower() for e in excluded)]
    counts = []
    for m in COUNT.finditer(quote):
        w = m.group(1).lower()
        n = int(w) if w.isdigit() else WORDS[w]
        if not re.search(r"(?<![\w-])" + re.escape(w) + r"[\w-]", low[m.start(1):m.end(1) + 1]) and n <= 500:
            counts.append(n)
    return {"count": counts[0] if counts else None, "all": bool(ALL.search(quote)), "named": named,
            "excluded": sorted(excluded)}


def verdict(quote: str, targets: list) -> tuple:
    s = scope(quote, targets)
    hit_ex = [t for t in targets if any(t.lower() == e.lower() or t.lower().endswith("/" + e.lower())
                                        for e in s["excluded"])]
    why = []
    if hit_ex:
        return "OVER", [f"he excluded {', '.join(hit_ex)} but it is in the list"], s
    if s["count"] is not None:
        if len(targets) > s["count"]:
            return "OVER", [f"he said {s['count']}, the list has {len(targets)}"], s
        if len(targets) < s["count"]:
            return "UNDER", [f"he said {s['count']}, the list has {len(targets)}"], s
        why.append(f"count {s['count']} = {len(targets)}")
    if s["named"]:
        unnamed = [t for t in targets if t not in s["named"]]
        if unnamed and s["count"] is None and not s["all"]:
            return "OVER", [f"he named {', '.join(s['named'])}; also in the list: {', '.join(unnamed)}"], s
        why.append("named: " + ", ".join(s["named"]))
    if s["count"] is None and not s["named"]:
        if s["all"]:
            return "ALL", ["he said all/every: show him this exact list beside his words"], s
        return "NONE", ["no count and no names in his words: ask him which items"], s
    return "MATCH", why, s


def last_user(project: str, projects: Path = PROJECTS) -> str:
    """Max's latest typed message in the newest transcript (tool results and hook text skipped)."""
    files = sorted((f for f in projects.glob("*/*.jsonl") if project.lower() in str(f).lower()),
                   key=lambda f: f.stat().st_mtime)
    for f in reversed(files[-1:]):
        last = ""
        for line in f.open(encoding="utf-8", errors="replace"):
            flat = line.replace(" ", "")
            if '"type":"user"' not in flat and '"queued_command"' not in flat:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            a = d.get("attachment") if d.get("type") == "attachment" else None
            if isinstance(a, dict):    # a reply typed while Claude worked; missed before 2026-10-28
                o = a.get("origin")
                if (a.get("type") == "queued_command" and a.get("commandMode") == "prompt"
                        and isinstance(a.get("prompt"), str)
                        and (not isinstance(o, dict) or o.get("kind", "human") == "human")):
                    last = a["prompt"]
                continue
            c = (d.get("message") or {}).get("content")
            if d.get("isMeta") or d.get("isCompactSummary"):
                continue
            if isinstance(c, str) and not c.startswith(NOT_MAX):
                last = c
            elif isinstance(c, list):
                txt = [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
                if txt and not txt[0].startswith(NOT_MAX) and not any(b.get("type") == "tool_result" for b in c
                                                                     if isinstance(b, dict)):
                    last = "\n".join(txt)
        return last
    return ""


def _selftest() -> bool:
    ok = {}
    t2 = ["fix-a", "fix-b"]
    ok["'those two' + 2 -> MATCH"] = verdict("delete those two", t2)[0] == "MATCH"
    ok["'those two' + 3 -> OVER"] = verdict("delete those two", t2 + ["fix-c"])[0] == "OVER"
    ok["'three' + 2 -> UNDER"] = verdict("archive the three branches", t2)[0] == "UNDER"
    ok["'both' = 2"] = verdict("yes both", t2)[0] == "MATCH"
    ok["excluded item present -> OVER"] = verdict("all of them except fix-b", t2)[0] == "OVER"
    ok["'keep X' honoured"] = verdict("delete all, keep fix-c", t2)[0] == "ALL"
    ok["named only those -> extra is OVER"] = verdict("delete fix-a", t2)[0] == "OVER"
    ok["named both -> MATCH"] = verdict("delete fix-a and fix-b", t2)[0] == "MATCH"
    ok["vague -> NONE"] = verdict("ok go ahead", t2)[0] == "NONE"
    ok["'all' -> ALL (show list)"] = verdict("archive all", t2)[0] == "ALL"
    ok["digit counts"] = verdict("the 2 old ones", t2)[0] == "MATCH"
    ok["number inside a name is not a count"] = scope("delete d2-x", ["d2-x"])["count"] is None
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "proj").mkdir()
        def q(t, kind="human"): return {"type": "attachment", "attachment": {
            "type": "queued_command", "commandMode": "prompt", "prompt": t, "origin": {"kind": kind}}}
        (Path(td) / "proj" / "s.jsonl").write_text("\n".join(json.dumps(l) for l in [
            {"type": "user", "message": {"content": "delete all of them"}}, q("only those two"),
            q("done", "task-notification")]), encoding="utf-8")
        ok["a reply typed mid-turn (queued) is the latest; a non-human one is not"] = (
            last_user("", Path(td)) == "only those two")
        (Path(td) / "proj" / "s.jsonl").write_text("\n".join(json.dumps(l) for l in [
            {"type": "user", "message": {"content": "only fix-a"}},
            {"type": "user", "message": {"content": "This session is being continued from a previous conversation"}},
            {"type": "user", "isCompactSummary": True, "message": {"content": "Summary: delete everything"}}]),
            encoding="utf-8")
        ok["the compaction summary is not Max's words"] = last_user("", Path(td)) == "only fix-a"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not argv or "--selftest" in argv:
        return 0 if _selftest() else 1
    targets = argv[argv.index("--") + 1:] if "--" in argv else []
    head = argv[:argv.index("--")] if "--" in argv else argv
    if "--targets-file" in head:
        targets += [l.strip() for l in Path(head[head.index("--targets-file") + 1]).read_text(
            encoding="utf-8").splitlines() if l.strip()]
    if "--last" in head:
        quote = last_user(head[head.index("--project") + 1] if "--project" in head else "")
    else:
        flags = {"--targets-file", "--project"}
        quote = next((a for i, a in enumerate(head) if not a.startswith("--") and
                      (i == 0 or head[i - 1] not in flags)), "")
    if not targets:
        print("no targets: pass them after --, or --targets-file FILE")
        return 2
    v, why, s = verdict(quote, targets)
    print(f"{v}  his words: \"{quote[:200]}\"")
    print(f"    targets ({len(targets)}): {', '.join(targets)}")
    print(f"    read as: count={s['count']} all={s['all']} named={s['named']} excluded={s['excluded']}")
    for w in why:
        print("    " + w)
    if v in ("OVER", "UNDER", "NONE"):
        print("    HOLD: do not act. Show Max the list and ask which ones.")
        return 1
    if v == "ALL":
        print("    check: was this exact list the one he was shown? If not, HOLD and show it.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
