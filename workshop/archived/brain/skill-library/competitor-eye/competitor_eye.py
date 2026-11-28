"""competitor-eye - sort a plan's assets into easy-to-copy items and moat items (backs the competitor-eye skill).

A rival reads your plan. Each step / item is scored for COPY markers (public data, off-the-shelf tools, generic
actions anyone can run) against MOAT markers (own accumulated record, private data, scars, relationships, time).
An item with no moat marker counts as copyable - the burden of proof is on the moat. Heuristic word lists.

    python competitor_eye.py plan.md            python competitor_eye.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words  # noqa: E402

KINDS = {"plan", "items", "text"}
COPY = {"download": 2, "public": 2, "open": 1, "free": 2, "standard": 1, "generic": 2, "library": 2, "api": 1,
        "vendor": 2, "buy": 2, "bought": 2, "tutorial": 2, "template": 2, "screener": 1, "run": 1, "rebuild": 1,
        "install": 2, "copy": 2, "tradingview": 2, "yahoo": 2, "off-the-shelf": 3, "commodity": 3, "known": 1,
        "textbook": 2, "indicator": 1, "momentum": 1, "trend": 1, "tell": 1, "land": 1}
MOAT = {"proprietary": 3, "private": 2, "own": 2, "our": 1, "record": 2, "history": 2, "accumulated": 3,
        "forward": 1, "ledger": 2, "scar": 3, "scars": 3, "lessons": 2, "network": 2, "relationship": 3,
        "relationships": 3, "trust": 2, "brand": 2, "exclusive": 3, "patent": 3, "license": 2, "custom": 1,
        "settlement": 2, "years": 2, "calibration": 1, "unique": 2, "secret": 2, "curated": 2, "labelled": 2}
TIME = re.compile(r"\b(\d+)\s*-?\s*(years?|months?|y)\b", re.I)


def _units(kind, value):
    if kind == "plan":
        return list(value)
    if kind == "items":
        return [" ".join(str(v) for v in it.values() if isinstance(v, str)) or str(it) for it in value]
    return sentences(value)


def _score(unit):
    ws = words(unit)
    copy = sum(COPY.get(w, 0) for w in ws)
    moat = sum(MOAT.get(w, 0) for w in ws)
    hits_c = sorted({w for w in ws if w in COPY})
    hits_m = sorted({w for w in ws if w in MOAT})
    for m in TIME.finditer(unit):             # time already spent is the one thing a rival cannot buy
        yrs = float(m.group(1)) / (12 if m.group(2).lower().startswith("m") else 1)
        moat += min(4, 1 + int(yrs))
        hits_m.append(m.group(0))
    return copy, moat, hits_c, hits_m


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"competitor-eye reads {sorted(KINDS)}, not {kind}")
    units = [u for u in _units(kind, value) if u.strip()]
    if not units:
        raise ValueError("no assets to sort")
    findings, moats, copies = [], [], []
    for i, u in enumerate(units, 1):
        c, m, hc, hm = _score(u)
        net = m - c
        cls = "moat" if m > 0 and net >= 0 else "copyable"
        (moats if cls == "moat" else copies).append((net, i, u))
        why = ("moat markers " + ", ".join(hm)) if cls == "moat" else (
            "copy markers " + ", ".join(hc) if hc else "no moat marker - a rival can redo it")
        findings.append({"what": f"{cls.upper():8s} #{i} {u[:90]} ({why}; net {net:+d})", "item": i, "class": cls,
                         "net": net})
    thin = min(moats) if moats else None
    summary = (f"{len(copies)}/{len(units)} items a rival copies in a week; {len(moats)} moat item(s)"
               + (f"; thinnest moat #{thin[1]} ({thin[2][:50]}, net {thin[0]:+d})" if thin else "; NO moat at all"))
    findings.sort(key=lambda f: (f["class"] != "moat", -f["net"]))
    return view("competitor-eye", kind, findings, summary, copyable=len(copies), moat=len(moats),
                moat_share=round(len(moats) / len(units), 3))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["plan"])
    cls = {f["item"]: f["class"] for f in v["findings"]}
    ok["probe plan: download step copyable, forward record step is the moat"] = cls[1] == "copyable" and cls[4] == "moat"
    ok["probe plan: summary counts add up"] = v["stats"]["copyable"] + v["stats"]["moat"] == len(PROBES["plan"])
    p = apply(["buy a vendor API feed", "keep our 3 years of proprietary settlement ledger", "write a README"])
    pc = {f["item"]: f["class"] for f in p["findings"]}
    ok["planted: vendor feed copyable, 3-year proprietary ledger moat"] = pc[1] == "copyable" and pc[2] == "moat"
    ok["planted: item with no markers defaults to copyable"] = pc[3] == "copyable"
    ok["no moat at all is said plainly"] = "NO moat" in apply(["download bars", "run the screener"])["summary"]
    it = apply(PROBES["items"])
    ok["items probe reads names"] = it["kind"] == "items" and len(it["findings"]) == 5
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("competitor-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
