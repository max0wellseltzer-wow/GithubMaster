"""legacy-view - what stays behind after the author leaves: artifacts, docs and debts (backs legacy-view).

    python legacy_view.py --selftest
    python legacy_view.py <file.py|file.md|text> [--json]
Code (ast): ARTIFACTS are files the module writes (open(...,'w'/'a'), write_text, write_bytes, json.dump, mkdir,
to_csv); DOCS are the module and function docstrings; DEBTS are TODO/FIXME/HACK/XXX comments, hard-coded absolute
or literal file paths, magic numbers (literals other than 0, 1, -1, 2, 10, 100), bare except, open() outside a with
block, and functions with no docstring. Text: artifacts are named files and things created/written/built; docs are
mentions of README, notes, docs, ledger, SKILL.md; debts are TODO, later, temporary, workaround, hack, follow-up,
known issue, not yet, still need, fails again. The view is the inheritance list with a debt-to-doc ratio.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "legacy-view"
PLAIN_NUMS = {0, 1, -1, 2, 10, 100}
WRITERS = {"write_text", "write_bytes", "mkdir", "to_csv", "to_json", "to_parquet", "makedirs", "dump", "savefig", "copy", "copyfile"}
T_ART = re.compile(r"\b[\w\-./\\]+\.(?:py|md|json|jsonl|csv|txt|html|bat|log|parquet|db)\b|\b(?:created|wrote|built|landed|"
                   r"saved|published|generated)\s+(?:the\s+|a\s+)?([\w\-]+(?:\s[\w\-]+)?)", re.I)
T_DOC = re.compile(r"\b(?:README|notes?|docs?|documentation|ledger|SKILL\.md|runbook|handoff|changelog)\b", re.I)
T_DEBT = re.compile(r"\b(?:TODO|FIXME|later|temporary|temp fix|workaround|hack\w*|follow-?up|known issue|not yet|still need\w*|"
                    r"fails? again|unfixed|open item|tech debt)\b", re.I)


def code_legacy(src: str) -> dict:
    tree = ast.parse(src)
    art, docs, debts = [], [], []
    if ast.get_docstring(tree):
        docs.append("module docstring")
    with_opens = {id(it.context_expr) for n in ast.walk(tree) if isinstance(n, ast.With) for it in n.items}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            (docs.append(f"{n.name}() docstring") if ast.get_docstring(n) else debts.append(f"{n.name}() has no docstring (line {n.lineno})"))
        elif isinstance(n, ast.Call):
            fn = n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id if isinstance(n.func, ast.Name) else ""
            if fn == "open":
                mode = next((a.value for a in n.args[1:2] if isinstance(a, ast.Constant)), None) or \
                    next((kw.value.value for kw in n.keywords if kw.arg == "mode" and isinstance(kw.value, ast.Constant)), "r")
                if any(c in str(mode) for c in "wax"):
                    art.append(f"file written by open(mode={mode!r}) at line {n.lineno}")
                if id(n) not in with_opens:
                    debts.append(f"open() outside a with block at line {n.lineno} (handle left to the GC)")
            elif fn in WRITERS:
                art.append(f"{fn}() at line {n.lineno}")
        elif isinstance(n, ast.ExceptHandler) and n.type is None:
            debts.append(f"bare except at line {n.lineno}")
        elif isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool) \
                and n.value not in PLAIN_NUMS:
            debts.append(f"magic number {n.value} at line {n.lineno}")
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and \
                re.fullmatch(r"(?:[A-Za-z]:[\\/]|/(?:home|Users|tmp|var)/)?[\w\-./\\]+\.(?:csv|json|txt|py|md|log|db)", n.value):
            debts.append(f"hard-coded path '{n.value}' at line {n.lineno}")
    for i, line in enumerate(src.splitlines(), 1):
        m = re.search(r"#.*\b(TODO|FIXME|HACK|XXX)\b(.*)", line)
        if m:
            debts.append(f"{m.group(1)} at line {i}:{m.group(2)[:60]}")
    return {"artifacts": art, "docs": docs, "debts": debts}


def text_legacy(text: str) -> dict:
    out = {"artifacts": [], "docs": [], "debts": []}
    for i, s in enumerate(sentences(text)):
        for m in T_ART.finditer(s):
            out["artifacts"].append(f"s{i}: {m.group(0)[:60]}")
        out["docs"] += [f"s{i}: {m.group(0)}" for m in T_DOC.finditer(s)]
        out["debts"] += [f"s{i}: '{m.group(0)}' in {s[:70]}" for m in T_DEBT.finditer(s)]
    return out


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else None))
    if k == "code":
        leg = code_legacy(val)
    elif k in ("text", "plan"):
        leg = text_legacy(". ".join(val) if k == "plan" else val)
    else:
        raise ValueError(f"{NAME} reads code, text or a plan, not {k}")
    f = [{"what": f"{part[:-1] if part != 'debts' else 'debt'}: {x}", "part": part} for part in ("artifacts", "docs", "debts")
         for x in leg[part]]
    n = {p: len(v) for p, v in leg.items()}
    ratio = n["debts"] / max(1, n["docs"])
    return view(NAME, k, f, f"leaves {n['artifacts']} artifacts, {n['docs']} docs, {n['debts']} debts "
                f"(debt per doc {ratio:.1f})", **n, debt_per_doc=round(ratio, 2))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["code"], kind="code")
    debts = [d["what"] for d in p["findings"] if d["part"] == "debts"]
    ok["probe code: magic numbers 42 and 3.7 are debts"] = any("42" in d for d in debts) and any("3.7" in d for d in debts)
    ok["probe code: open() outside with, 'x.csv' hard-coded, 3 functions without docstrings"] = (
        any("outside a with" in d for d in debts) and any("x.csv" in d for d in debts)
        and sum("no docstring" in d for d in debts) == 3)
    ok["probe code: writes no artifacts"] = p["stats"]["artifacts"] == 0
    t = apply(PROBES["text"], kind="text")
    ok["probe text: 'fails again' is a debt"] = any("fails again" in d["what"] for d in t["findings"])
    q = apply('"""Doc."""\nimport json\n\ndef save(rows):\n    """Save."""\n    with open("out.json", "w") as fh:\n'
              '        json.dump(rows, fh)\n    # TODO: rotate old files\n    try:\n        pass\n    except:\n        pass\n', kind="code")
    w = " | ".join(d["what"] for d in q["findings"])
    ok["planted: with-open write and json.dump are artifacts, TODO and bare except are debts, no open() debt"] = (
        q["stats"]["artifacts"] == 2 and "TODO" in w and "bare except" in w and "outside a with" not in w and q["stats"]["docs"] == 2)
    r = apply("I wrote report.md and built the cache. The workaround stays until later. Notes are in the ledger.")
    ok["planted text: report.md and built cache are artifacts; workaround and later are debts; notes and ledger are docs"] = (
        r["stats"]["artifacts"] >= 2 and r["stats"]["debts"] == 2 and r["stats"]["docs"] == 2)
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
