"""blind-men-elephant - merge partial descriptions into one whole and show what each source misses (backs blind-men-elephant).

    python blind_men_elephant.py --selftest
    python blind_men_elephant.py <file|text|json> [--json]
Sources: items with a text field (source/name as label), a list of strings, or text blocks split on blank lines
('Name: ...' at the start of a block becomes its label). Each source's PARTS are its content words, lightly stemmed
(plural s, -ing, -ed stripped). The whole is the union of parts ranked by how many sources saw them. Per source:
coverage of the whole, the parts only it saw (its unique contribution), and the parts it misses that the most
other sources saw (its biggest blind spot). Also: the core every source shares, and the source with the least reach.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, label_of, load_subject, report, run_cli, view, words  # noqa: E402

NAME = "blind-men-elephant"


def _json_list(subject):
    """subject is a path to a .json file holding a non-empty list -> that list, else None."""
    s = str(subject)
    if not isinstance(subject, (str, Path)) or "\n" in s or len(s) >= 400:
        return None
    p = Path(s)
    if not (p.suffix.lower() == ".json" and p.is_file()):
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    except ValueError:
        return None
    return data if isinstance(data, list) and data else None


def stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def parts(text: str) -> set:
    return {stem(w) for w in words(text) if w not in STOP and len(w) >= 3}


def sources(subject, kind=None) -> list:
    if isinstance(subject, (list, tuple)) and subject and all(isinstance(x, dict) for x in subject):
        out = []
        for i, it in enumerate(subject):
            body = it.get("text") or it.get("description") or it.get("account")
            if not isinstance(body, str):
                raise ValueError(f"{NAME}: item {i} has no text/description/account field")
            out.append((str(it.get("source") or label_of(it, i)), body))
        return out
    if kind != "text":
        data = _json_list(subject)
        if data is not None:   # a .json file of items (or strings) on the CLI; the 2026-10-24 survey saw it forced to one text block
            return sources(data, kind)
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "items":           # --kind items on a file holding a JSON list of dicts
        return sources(val, None)
    if k == "plan":
        return [(f"#{i}", s) for i, s in enumerate(val)]
    if k != "text":
        raise ValueError(f"{NAME} reads several descriptions (text blocks, a list or items), not {k}")
    out = []
    for i, b in enumerate(x for x in re.split(r"\n\s*\n", val.strip()) if x.strip()):
        m = re.match(r"\s*([\w\- ]{1,30}):\s+(.*)", b, re.S)
        out.append((m.group(1).strip(), m.group(2)) if m else (f"#{i}", b))
    return out


def apply(subject, kind=None, **opts) -> dict:
    src = sources(subject, kind)
    if len(src) < 2:
        raise ValueError(f"{NAME} needs >= 2 sources, got {len(src)} (separate them with blank lines)")
    P = {lab: parts(t) for lab, t in src}
    seen_by = {}
    for lab, ps in P.items():
        for p in ps:
            seen_by.setdefault(p, []).append(lab)
    whole = sorted(seen_by, key=lambda p: (-len(seen_by[p]), p))
    core = [p for p in whole if len(seen_by[p]) == len(P)]
    f, cov = [], {}
    for lab, ps in P.items():
        cov[lab] = len(ps) / max(1, len(whole))
        uniq = sorted(p for p in ps if len(seen_by[p]) == 1)
        miss = sorted((p for p in whole if p not in ps), key=lambda p: (-len(seen_by[p]), p))
        f.append({"what": f"{lab}: sees {len(ps)}/{len(whole)} parts ({cov[lab]:.0%}); only it saw {uniq[:5]}; "
                          f"it misses {miss[:5]}", "source": lab, "coverage": round(cov[lab], 3),
                  "unique": uniq, "misses": miss[:12]})
    f.append({"what": f"the whole, most-seen first: {whole[:12]}", "whole": whole[:40]})
    narrow = min(cov, key=cov.get)
    return view(NAME, "text", f, f"{len(P)} sources describe {len(whole)} parts; shared core {core[:6]}; "
                f"narrowest view {narrow} ({cov[narrow]:.0%})", parts=len(whole), core=core, narrowest=narrow,
                single_source_parts=sum(len(v) == 1 for v in seen_by.values()))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"])
    ok["probe plan: six steps read as six sources, 'screener' seen by one, no shared core"] = (
        len([d for d in p["findings"] if "source" in d]) == 6 and p["stats"]["core"] == []
        and any("screener" in d.get("unique", []) for d in p["findings"]))
    plant = ("Trunk: The elephant is a snake, long and flexible, it moves.\n\n"
             "Leg: The elephant is a tree trunk, thick and rough.\n\n"
             "Ear: The elephant is a fan, flat and moving.")
    q = apply(plant)
    by = {d["source"]: d for d in q["findings"] if "source" in d}
    ok["planted elephant: labels parsed from 'Name:' blocks"] = set(by) == {"Trunk", "Leg", "Ear"}
    ok["planted elephant: 'elephant' is the shared core"] = q["stats"]["core"] == ["elephant"]
    ok["planted elephant: snake only Trunk saw, fan only Ear saw"] = "snake" in by["Trunk"]["unique"] and "fan" in by["Ear"]["unique"]
    ok["stemming joins moves/moving into one part seen by two sources"] = "mov" in by["Leg"]["misses"][:3]
    r = apply([{"source": "a", "text": "cache rebuild nightly"}, {"source": "b", "text": "nightly screener"}])
    ok["items mode: b misses cache and rebuild"] = {"cache", "rebuild"} <= set(r["findings"][1]["misses"])
    with tempfile.TemporaryDirectory() as tmp:
        jp = Path(tmp) / "sources.json"
        jp.write_text(json.dumps([{"source": "a", "text": "cache rebuild nightly"}, {"source": "b", "text": "nightly screener"}]),
                      encoding="utf-8")
        label = "CLI shape: a .json items FILE path gives 2 sources, auto and with --kind items (survey 2026-10-24)"
        try:
            auto, forced = apply(str(jp)), apply(str(jp), kind="items")
            ok[label] = sum("source" in fd for fd in auto["findings"]) == 2 and sum("source" in fd for fd in forced["findings"]) == 2
        except ValueError as e:
            ok[f"{label}: {e}"] = False
    try:
        apply(PROBES["text"], kind="text")
        ok["planted bad input (one block = one source) is refused"] = False
    except ValueError:
        ok["planted bad input (one block = one source) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
