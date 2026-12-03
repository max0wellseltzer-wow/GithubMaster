"""Which lever did this preset forget? Prints each slot of a preset as filled, empty on purpose, or forgotten.

    python panel.py <preset name or path>      the ten slots, one line each; always exit 0 (it reports, it never fails a preset)
    python panel.py --selftest

A slot is filled when a piece of the preset has one of its words in its name. A preset may say why a slot is empty:
an `empty_on_purpose` object {slot: reason} in its json. A slot neither filled nor excused is forgotten.
Names are read from loadout/presets/use/<name>.json or a path. Cost: none. Principle P1: an empty slot is a
forgotten component. The slot words are a first guess; fix SLOTS when a lever is mis-slotted.
"""

import json
import sys
from pathlib import Path

SLOTS = {"start": ("fractal", "firstlook", "plugins", "glossary"), "reads": ("reads", "recall", "index", "graphify", "words"),
         "tool output": ("rtk", "trim", "ansi", "json", "glossary"), "turns": ("tools", "deny", "breath", "timebox", "loop", "breaker"),
         "cache": ("cache",), "memory": ("memory", "compact", "packet", "decide", "indra"),
         "output": ("caveman", "style", "lang", "sutra"), "routing": ("route", "subagents", "skills"),
         "proof": ("ledger", "lift", "tests", "gate", "check"), "lifecycle": ("shutdown", "savepoint", "tombstone", "undo", "wip")}


def panel(preset: dict) -> dict:
    names = [p.split()[0] for p in preset.get("pieces", [])]
    excuse = preset.get("empty_on_purpose", {})
    out = {}
    for slot, words in SLOTS.items():
        hit = [n for n in names if any(w in n for w in words)]
        out[slot] = f"filled: {', '.join(hit)}" if hit else (f"empty on purpose: {excuse[slot]}" if slot in excuse else "forgotten")
    return out


def selftest() -> int:
    bad = []
    got = panel({"pieces": ["rtk.base", "cache.lint --x", "memory.tiers"], "empty_on_purpose": {"routing": "one model only"}})
    bad += ["filled slot missed"] * (got["cache"] != "filled: cache.lint" or got["tool output"] != "filled: rtk.base")
    bad += ["excuse missed"] * (got["routing"] != "empty on purpose: one model only")
    bad += ["forgotten missed"] * (got["proof"] != "forgotten")
    bad += ["an excuse hid a filled slot"] * (not panel({"pieces": ["cache.x"], "empty_on_purpose": {"cache": "n"}})["cache"].startswith("filled"))
    bad += ["empty preset not all forgotten"] * (set(panel({}).values()) != {"forgotten"})
    bad += ["slot count wrong"] * (len(got) != 10)
    for item in bad:
        print("  " + item)
    print("LAB PANEL FAILED" if bad else "LAB PANEL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if not a:
        sys.exit("usage: panel.py <preset>")
    here = Path(__file__).resolve()
    loadout = next((p for p in here.parents if p.name == "loadout"), Path.cwd() / "loadout")
    path = Path(a[0]) if Path(a[0]).is_file() else loadout / "presets" / "use" / f"{a[0]}.json"
    try:
        for slot, state in panel(json.loads(path.read_text(encoding="utf-8"))).items():
            print(f"{slot:12} {state}")
    except (OSError, ValueError):
        sys.exit(f"REFUSED: no readable preset at {path}")
