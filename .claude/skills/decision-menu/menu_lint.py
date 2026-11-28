"""decision-menu: lint a list of things Max must decide or do, so each one can be acted on from the message alone.

    python menu_lint.py DRAFT.md                        # lint a draft; exit 1 on any FAIL
    python menu_lint.py --transcript FILE.jsonl --line N  # lint one assistant message of a session transcript
    python menu_lint.py template 3                      # print an empty 3-item menu to fill in
    python menu_lint.py --selftest

An item starts at a numbered heading or line ("## 1. Title", "**1. Title**", "1. Title"). Each item needs:
  Meaning:  one plain sentence on what the item is            (NO_MEANING; MEANING_LONG if over 2 sentences)
  You do:   the click or the reply, and WHERE                  (NO_ACTION; NO_PLACE when it says run/type/paste
                                                                a command with no PowerShell/Explorer/browser/...)
  When:     NOW, LATER (when and why) or DONE (evidence)      (NO_WHEN; LATER_NO_REASON; DONE_NO_EVIDENCE)
  Default:  the recommended choice (not needed when DONE)     (NO_DEFAULT)
and the menu ends with one reply line covering everything doable now, e.g. Reply now: "A, no Coinbase, 2.5.4"
(NO_REPLY_LINE when an item is NOW and its action is a reply). Pure stdlib, read-only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ITEM = re.compile(r"^\s{0,1}(?:#{1,4}\s*|\*\*\s*)?(\d{1,2})[.)]\s+(.*)$")
LABELS = {
    "meaning": re.compile(r"^[\s\-*_]*(?:what it means|meaning|what this is)\b[\s*_]*:", re.I),
    "action": re.compile(r"^[\s\-*_]*(?:what you (?:actually )?do|you do|your action|action|how)\b[\s*_]*:", re.I),
    "when": re.compile(r"^[\s\-*_]*(?:when|can you do it(?: now)?|status)\b[\s*_]*:", re.I),
    "default": re.compile(r"^[\s\-*_]*(?:default|recommended|my recommendation|recommendation|how to decide|if you "
                          r"have no preference)\b[\s*_]*[:,]", re.I),
}
INLINE_DEFAULT = re.compile(r"my recommendation|i recommend|i'd recommend|if you have no preference|i'd leave it|"
                            r"recommended\)", re.I)
TAG = re.compile(r"\b(NOW|LATER|DONE)\b")
PLACE = re.compile(r"powershell|file explorer|explorer|start menu|browser|terminal|command prompt|website|web page|"
                   r"settings|reply|chat|github|tradingview|desktop|double-click|this window|task scheduler|"
                   r"notepad|app\b|phone|paper", re.I)
COMMANDISH = re.compile(r"\b(run|type|paste|execute|enter)\b[^.]*?(`[^`]+`|\S+\.(?:bat|py|ps1|exe)\b)", re.I)
REPLY_LINE = re.compile(r"^[\s*_>]*(?:reply now|one reply|the simplest reply|reply|so one reply)\b.*", re.I)


def items(text: str) -> tuple[list[dict], list[str]]:
    lines = text.splitlines()
    out, cur, tail = [], None, []
    for ln in lines:
        m = ITEM.match(ln)
        if m and (cur is None or int(m.group(1)) == len(out) + 1 or int(m.group(1)) == (cur["n"] + 1)):
            cur = {"n": int(m.group(1)), "title": re.sub(r"[*#]", "", m.group(2)).strip(), "lines": []}
            out.append(cur)
            continue
        if cur is not None:
            cur["lines"].append(ln)
        else:
            tail.append(ln)
    return out, lines


def field(it: dict, name: str) -> str | None:
    pat = LABELS[name]
    for i, ln in enumerate(it["lines"]):
        if pat.search(ln):
            body = pat.sub("", ln, count=1).strip(" *_")
            j = i + 1
            while j < len(it["lines"]) and it["lines"][j].startswith(("  ", "\t")) and not any(
                    p.search(it["lines"][j]) for p in LABELS.values()):
                body += " " + it["lines"][j].strip()
                j += 1
            return body
    return None


def lint(text: str) -> dict:
    its, lines = items(text)
    rows, fails = [], 0
    for it in its:
        probs = []
        body = " ".join(it["lines"])
        meaning, action, when, default = (field(it, k) for k in ("meaning", "action", "when", "default"))
        tag_src = when if when is not None else it["title"] + " " + body
        tags = TAG.findall(tag_src) or TAG.findall(it["title"])
        tag = tags[0] if tags else None
        m = re.search(r":\s*(done|now|later)\b", it["title"], re.I)     # "3. Re-create the task: done. ..."
        if not tag and m:
            tag = m.group(1).upper()
            tag_src = it["title"][m.start(1):].replace(m.group(1), tag, 1) + " " + body
        if not default and INLINE_DEFAULT.search(body):
            default = INLINE_DEFAULT.search(body).group(0)
        if tag != "DONE":
            if not meaning:
                probs.append("NO_MEANING")
            elif len(re.findall(r"[.!?](?:\s|$)", meaning.strip())) > 2:
                probs.append("MEANING_LONG")
            if not action:
                probs.append("NO_ACTION")
            elif COMMANDISH.search(action) and not PLACE.search(action):
                probs.append("NO_PLACE")
            if not default:
                probs.append("NO_DEFAULT")
        if not tag:
            probs.append("NO_WHEN")
        elif tag == "LATER":
            after = tag_src.split("LATER", 1)[1]
            if len(re.findall(r"[A-Za-z0-9]+", after)) < 3:
                probs.append("LATER_NO_REASON")
        elif tag == "DONE":
            after = tag_src.split("DONE", 1)[1]
            if len(re.findall(r"[A-Za-z0-9]+", after)) < 2:
                probs.append("DONE_NO_EVIDENCE")
        it.update(tag=tag, problems=probs, reply=bool(action and re.search(r"\breply\b", action, re.I)))
        fails += bool(probs)
        rows.append(it)
    reply_lines = [ln for ln in lines if REPLY_LINE.match(ln) and re.search(r"[\"\u201c'].+[\"\u201d']", ln)]
    menu_probs = []
    if not its:
        menu_probs.append("NO_ITEMS")
    if any(r["tag"] == "NOW" and r["reply"] for r in rows) and not reply_lines:
        menu_probs.append("NO_REPLY_LINE")
    return {"items": rows, "menu_problems": menu_probs, "reply_line": reply_lines[-1].strip() if reply_lines else None,
            "verdict": "PASS" if not fails and not menu_probs else "FAIL",
            "counts": {t: sum(r["tag"] == t for r in rows) for t in ("NOW", "LATER", "DONE")}}


def render(res: dict) -> str:
    out = []
    for r in res["items"]:
        out.append(f"{r['n']:>2}. [{r['tag'] or '----'}] {r['title'][:60]}: "
                   + (", ".join(r["problems"]) if r["problems"] else "OK"))
    for p in res["menu_problems"]:
        out.append(f"MENU {p}")
    c = res["counts"]
    out.append(f"[decision-menu] {len(res['items'])} items (NOW {c['NOW']}, LATER {c['LATER']}, DONE {c['DONE']}); "
               f"reply line: {res['reply_line'] or 'none'}; VERDICT {res['verdict']}")
    return "\n".join(out)


def template(n: int) -> str:
    out = []
    for i in range(1, n + 1):
        out += [f"## {i}. <short title>", "- Meaning: <one plain sentence: what this is and why it matters>",
                "- You do: <the reply, or the click and where: Start menu > PowerShell, File Explorer, a website>",
                "- When: NOW | LATER (<when>, <why not now>) | DONE (<evidence>)",
                "- Default: <what I recommend if you have no preference>", ""]
    out.append('Reply now: "<one line that answers every NOW item that is a reply>"')
    return "\n".join(out)


def transcript_text(path: Path, line: int) -> str:
    with path.open(encoding="utf-8", errors="replace") as f:
        for i, ln in enumerate(f, 1):
            if i == line:
                c = (json.loads(ln).get("message") or {}).get("content")
                if isinstance(c, list):
                    c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                return c or ""
    raise SystemExit(f"line {line} not in {path}")


GOOD = """## 1. Pick the EXPLORE rule
- Meaning: the trading rule we test first on past prices.
- You do: reply A, B or C in this chat.
- When: NOW
- Default: A, the closest to what worked before.

## 2. The anchor code
- Meaning: a tamper check code you keep off the PC.
- You do: open File Explorer, go to C:\\Autotrade and double-click anchor.bat; write the code on paper.
- When: NOW
- Default: do it today; it takes two minutes.

## 3. Be the confirmer
- Meaning: you open the CONFIRM result once, because I proposed the rule.
- You do: open PowerShell (Start menu, type PowerShell, Enter) and paste the line I send you.
- When: LATER (about 7 months, when the card has 171 firings)
- Default: yes, you.

## 4. Re-create tv-forward-1h
- When: DONE (the first hourly run succeeded at 16:00 UTC)

Reply now: "A" plus running anchor.bat.
"""


def _selftest() -> int:
    ok = {}
    g = lint(GOOD)
    ok["good menu: 4 items, NOW 2 / LATER 1 / DONE 1, PASS"] = (
        g["verdict"] == "PASS" and g["counts"] == {"NOW": 2, "LATER": 1, "DONE": 1})
    b = lint(GOOD.replace("- Meaning: the trading rule we test first on past prices.\n", ""))
    ok["missing meaning line is NO_MEANING"] = "NO_MEANING" in b["items"][0]["problems"] and b["verdict"] == "FAIL"
    b = lint(GOOD.replace("- When: LATER (about 7 months, when the card has 171 firings)", "- When: LATER"))
    ok["LATER with no when/why is LATER_NO_REASON"] = "LATER_NO_REASON" in b["items"][2]["problems"]
    b = lint(GOOD.replace('Reply now: "A" plus running anchor.bat.', "Thanks."))
    ok["NOW reply items with no summary reply line is NO_REPLY_LINE"] = "NO_REPLY_LINE" in b["menu_problems"]
    b = lint(GOOD.replace("open PowerShell (Start menu, type PowerShell, Enter) and paste the line I send you",
                          "run `python -m harness.confirm_route look`"))
    ok["'run <command>' with no place to run it is NO_PLACE"] = "NO_PLACE" in b["items"][2]["problems"]
    b = lint(GOOD.replace("- Default: A, the closest to what worked before.\n", ""))
    ok["missing default is NO_DEFAULT; a DONE item needs none"] = (
        "NO_DEFAULT" in b["items"][0]["problems"] and not b["items"][3]["problems"])
    b = lint(GOOD.replace("- When: NOW\n- Default: A", "- Default: A", 1))
    ok["missing NOW/LATER/DONE is NO_WHEN"] = "NO_WHEN" in b["items"][0]["problems"]
    b = lint("1. run `anchor.bat`\n2. reply about numpy\n")
    ok["a bare command list (the 2026-10-19 first answer's shape) FAILS on every item"] = (
        b["verdict"] == "FAIL" and all("NO_MEANING" in r["problems"] for r in b["items"]))
    t = lint(template(2))
    ok["the template's own skeleton parses into 2 items with all four fields"] = len(t["items"]) == 2 and all(
        not ({"NO_MEANING", "NO_ACTION", "NO_DEFAULT"} & set(r["problems"])) for r in t["items"])
    b = lint(GOOD.replace("- Meaning: the trading rule we test first on past prices.",
                          "- Meaning: one. two. three. four."))
    ok["a meaning of 4 sentences is MEANING_LONG"] = "MEANING_LONG" in b["items"][0]["problems"]
    n = sum(ok.values())
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"SELFTEST {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return _selftest()
    if argv[0] == "template":
        print(template(int(argv[1]) if len(argv) > 1 else 3))
        return 0
    if argv[0] == "--transcript":
        text = transcript_text(Path(argv[1]), int(argv[argv.index("--line") + 1]))
    else:
        text = Path(argv[0]).read_text(encoding="utf-8")
    res = lint(text)
    print(json.dumps(res, indent=1, default=str) if "--json" in argv else render(res))
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
