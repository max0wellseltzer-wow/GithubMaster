"""lean_common.py: shared loaders for goal_50/70/71/72/73/74/78/82/83. Reads the extract that lean_extract.py wrote."""
import json, re, sys, pathlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
EXTRACT = "C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/da4dfb85-1d26-4ad1-b38c-acb32c75f959/scratchpad/extract14.jsonl"
EVID = pathlib.Path("C:/Autotrade/brain/library/lean-study/evidence")
# $/M: input, 5-min write, 1-h write, read, output
PRICE = {"opus": (4, 5, 8, .2, 20), "fable": (10, 12.5, 20, .25, 50), "sonnet": (2, 2.5, 4, .1, 10), "haiku": (1, 1.25, 2, .1, 5)}


def pr(model):
    m = (model or "")
    return next((v for k, v in PRICE.items() if k in m), PRICE["opus"])


def usd(model, u):
    p = pr(model)
    return (u["in"] * p[0] + u["w5"] * p[1] + u["w1"] * p[2] + u["r"] * p[3] + u["o"] * p[4]) / 1e6


def load():
    with open(EXTRACT, encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


SKIP_PREFIX = ("Base directory for this skill", "Another Claude session sent", "This session is being continued",
               "[Request interrupted", "Caveat:", "<")
SR = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)


def typed_text(r):
    """Return Max's typed text for a user row, or None. Excludes meta rows, tool results (already dropped), hook text,
    system reminders, skill injections, cross-session messages, summaries. 'handoff' alone is returned as 'handoff'
    (caller decides: it may be sent by the mod)."""
    if r["k"] != "u" or not r["main"] or r["meta"]:
        return None
    t = SR.sub("", r["text"]).strip()
    if not t or t.startswith(SKIP_PREFIX):
        return None
    return t


def words(s):
    return len(re.findall(r"\S+", s))


def sequences():
    """{sid: [event]} main sessions only, file order. event = {'k':'u','text','ts'} (typed) or
    {'k':'a','rid','ts','text','tools','stop','model','usd'} (one request, rows merged)."""
    seqs, cur = {}, {}
    for r in load():
        if not r["main"]:
            continue
        ev = seqs.setdefault(r["sid"], [])
        if r["k"] == "u":
            t = typed_text(r)
            if t is not None:
                ev.append({"k": "u", "text": t, "ts": r["ts"]})
            continue
        key = (r["sid"], r["rid"])
        if ev and ev[-1]["k"] == "a" and ev[-1]["rid"] == r["rid"]:
            g = ev[-1]
        else:
            g = {"k": "a", "rid": r["rid"], "ts": r["ts"], "text": "", "tools": [], "stop": None, "model": r["model"], "usd": 0.0, "tok": 0, "rd": 0, "o": 0, "sid": r["sid"]}
            ev.append(g)
        if r["text"]:
            g["text"] += ("\n" if g["text"] else "") + r["text"]
        g["tools"] += r["tools"]
        g["stop"] = r["stop"] or g["stop"]
        if r["u"] is not None:
            g["usd"] += usd(r["model"], r["u"])
            g["tok"] += r["u"]["in"] + r["u"]["w1"] + r["u"]["w5"] + r["u"]["o"]; g["rd"] += r["u"]["r"]; g["o"] += r["u"]["o"]
    return seqs


def is_final(g):
    return g["k"] == "a" and g["text"].strip() and not g["tools"]
