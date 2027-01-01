"""deck knobs: every timing knob: its default, value and where it comes from; Max sets one

A knob is an integer Deck reads with store.knob(NAME, default): the environment first, then config.json "knobs",
then the default in the code. The list is read from Deck's own source, so a new knob shows up without a list to
keep. `deck knobs NAME VALUE` keeps a value in config.json; `deck knobs NAME off` drops it."""
import json
import os
import re

from deck.base import store

USAGE = "deck knobs [NAME VALUE | NAME off] [--json]"
JOB = "more"
EXAMPLES = [([], "DECK_SLICE")]  # (argv, text the output holds): tests/test_plugins.py runs each
CALL = re.compile(r"""knob\(\s*["'](DECK_[A-Z0-9_]+)["']\s*,\s*([^)]+?)\)""")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def every() -> dict:
    """{NAME: {"default": text, "at": ["deck/file.py:line", ...]}} for every knob(...) call in Deck's source."""
    out = {}
    for d, subs, files in os.walk(ROOT):
        subs[:] = [s for s in subs if s != "__pycache__"]
        for f in sorted(files):
            if not f.endswith(".py"):
                continue
            p = os.path.join(d, f)
            with open(p, encoding="utf-8", errors="replace") as fh:
                for n, ln in enumerate(fh, 1):
                    for m in CALL.finditer(ln):
                        dflt = m.group(2).strip()
                        dflt = dflt if re.fullmatch(r"[0-9_]+", dflt) else "computed"
                        k = out.setdefault(m.group(1), {"default": dflt, "at": []})
                        k["at"].append(os.path.relpath(p, os.path.dirname(ROOT)).replace(os.sep, "/") + f":{n}")
    return dict(sorted(out.items()))


def run(a: list, as_json: bool) -> int:
    found = every()
    if len(a) >= 2:
        name, val = a[0].upper(), a[1]
        if name not in found:
            print(f"deck knobs: no knob {name}. Have: {', '.join(found)}")
            return 2
        from deck.sessions import paid
        why = paid._max_only()
        if why:
            print("deck knobs: " + why.replace("what spends", "Deck's timings"))
            return 2
        cfg = store.config()
        kept = dict(cfg.get("knobs") or {})
        if val == "off":
            kept.pop(name, None)
        else:
            try:
                kept[name] = int(val)
            except ValueError:
                print(f"deck knobs: {name} takes a whole number, not {val!r}")
                return 2
        cfg["knobs"] = kept
        store.save_config(cfg)
    rows = {k: {"default": v["default"], "value": store.knob(k, -1), "from": store.knob_source(k), "at": v["at"]}
            for k, v in found.items()}
    if as_json:
        print(json.dumps(rows))
        return 0
    for k, r in rows.items():
        shown = r["default"] if r["from"] == "default" else r["value"]
        print(f"{k:22} {str(shown):>8}  {r['from']:7}  default {r['default']:<9} {r['at'][0]}")
    print("set one: deck knobs NAME VALUE (kept in config.json; DECK_* in the environment wins); NAME off drops it")
    return 0
