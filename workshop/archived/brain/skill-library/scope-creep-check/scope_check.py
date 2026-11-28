"""scope_check - look BACK at what was done versus what was asked (backs scope-creep-check; reverses literal-execution).

literal-execution reads the prompt before acting; this reads the action log after acting. Each action (verb + object)
is classified:
  NEGATED   touches something the prompt said not to touch ("don't X", "never X", "stop X", "no X")
  ASKED     its object shares a content word with an ask (a destructive verb - delete, remove, push, reset, force,
            drop, rename, move - on an asked object still needs that verb asked; otherwise it is UNASKED)
  IMPLIED   a needed step from the implied-verb list (read, check, test, grep, diff, status, claim, ...)
  UNASKED   none of the above
Verdict: any NEGATED -> OFF-SCOPE; else unasked share of non-implied actions 0 -> ON-SCOPE, <= --creep (default
0.34) -> SOME CREEP, above -> OFF-SCOPE. A prompt with almost no content ("MORE", "go") inherits the previous
prompt's scope via --previous; without it the result carries a warning.

Action log formats: JSON list of {"verb", "object"} or "verb object" strings; or text lines - "verb object",
`git diff --stat` lines (`path | 12 ++--` -> edit path), or bare paths (-> touch path).

    python scope_check.py --prompt prompt.txt --actions actions.txt [--previous prev.txt] [--implied read,check] [--creep 0.34]
    python scope_check.py --prompt-text "fix the bootstrap test" --actions actions.txt
    python scope_check.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "literal-execution"))
from literal_parse import NEG, _words, parse  # noqa: E402  (sibling skill)

IMPLIED = ("read open view list ls grep search find inspect look cat check test selftest verify diff status claim "
           "pen run-selftest compile lint").split()
DESTRUCTIVE = set("delete remove rm push force reset drop rename move overwrite revert purge".split())
EDIT_VERBS = set("touch edit change modify write update use alter".split())
NOISE = set("txt json csv html yml yaml toml cfg ini users max claude appdata local".split())
STAT = re.compile(r"^\s*(\S.*?)\s+\|\s+(\d+|Bin)")


def _verb(v: str) -> str:
    v = v.lower().strip()
    for suf in ("ing", "ed", "es", "s"):
        if len(v) > 4 and v.endswith(suf):
            return v[: -len(suf)] if not (suf == "ed" and v.endswith("ied")) else v[:-3] + "y"
    return v


def _ws(s: str) -> set:
    parts = re.split(r"[\\/]", s)
    if len(parts) > 2:
        s = " ".join(parts[-2:])                  # a path: only its last two components name the object
    return {w for w in _words(re.sub(r"[-_/\\.]", " ", s)) if w not in NOISE}


def parse_actions(text_or_list) -> list:
    if isinstance(text_or_list, list):
        raw = text_or_list
    else:
        t = text_or_list.strip()
        raw = json.loads(t) if t.startswith("[") else [ln for ln in t.splitlines() if ln.strip()]
    acts = []
    for a in raw:
        if isinstance(a, dict):
            acts.append({"verb": _verb(str(a.get("verb", ""))), "object": str(a.get("object", ""))})
            continue
        a = str(a).strip()
        m = STAT.match(a)
        if m:
            acts.append({"verb": "edit", "object": m.group(1).strip()})
        elif re.search(r"\d+ files? changed", a):
            continue
        elif " " not in a and (re.search(r"[\\/]", a) or re.search(r"\.\w{1,5}$", a)):
            acts.append({"verb": "touch", "object": a})
        else:
            v, _, o = a.partition(" ")
            acts.append({"verb": _verb(v), "object": o.strip()})
    if not acts:
        raise ValueError("empty action log")
    return acts


def check(prompt: str, actions, previous: str | None = None, implied=None, creep: float = 0.34) -> dict:
    text = prompt if not previous else previous + "\n" + prompt
    p = parse(text)                                   # raises ValueError on an empty prompt
    stripped = NEG.sub(" ", text)
    asked = _ws(stripped)
    warning = None
    if len(_ws(NEG.sub(" ", prompt))) < 3 and not previous:
        warning = ("prompt carries almost no scope of its own ('MORE'/'go' style); pass --previous with the ask "
                   "it continues, or this verdict is judged against nothing")
    negs = []
    for n in p["negations"]:
        w = _ws(n["not"]) - EDIT_VERBS
        if w:
            negs.append((n["not"], w, _ws(n["unless"]) if n["unless"] else set()))
    implied = IMPLIED if implied is None else implied
    imp = {_verb(v) for v in implied}
    rows = []
    for a in parse_actions(actions):
        ow = _ws(a["object"])
        aw = ow | {a["verb"]}
        cls, why = None, ""
        for phrase, w, unless in negs:
            if len(w & aw) >= min(2, len(w)) and not (unless & aw):
                cls, why = "NEGATED", f"prompt said not to: '{phrase}'"
                break
        if cls is None and a["verb"] in imp:
            cls, why = "IMPLIED", "a needed step (implied-verb list)"
        if cls is None and ow & asked:
            if a["verb"] in DESTRUCTIVE and a["verb"] not in asked:
                cls, why = "UNASKED", f"asked object, but the verb '{a['verb']}' was never asked"
            else:
                cls, why = "ASKED", f"object matches the ask on {sorted(ow & asked)[:3]}"
        if cls is None:
            cls, why = "UNASKED", "no ask names this object"
        rows.append({**a, "class": cls, "why": why})
    work = [r for r in rows if r["class"] != "IMPLIED"]
    unasked = sum(r["class"] == "UNASKED" for r in work)
    share = unasked / len(work) if work else 0.0
    if any(r["class"] == "NEGATED" for r in rows):
        verdict = "OFF-SCOPE"
    elif unasked == 0:
        verdict = "ON-SCOPE"
    else:
        verdict = "SOME CREEP" if share <= creep else "OFF-SCOPE"
    return {"verdict": verdict, "rows": rows, "unasked_share": round(share, 3), "warning": warning,
            "negations": [n[0] for n in negs]}


def render(r) -> str:
    out = [f"scope-creep-check: {r['verdict']}  (unasked share {r['unasked_share']:.0%} of non-implied actions)"]
    if r["warning"]:
        out.append("  WARNING: " + r["warning"])
    for row in r["rows"]:
        out.append(f"  {row['class']:8s} {row['verb']} {row['object']}  - {row['why']}")
    return "\n".join(out)


def _selftest() -> bool:
    import random
    rng = random.Random("scope_check/selftest")
    ok = {}
    prompt = ("Fix the bootstrap selftest and update the bootstrap SKILL.md. "
              "Don't touch market-impact.")
    base = ["read bootstrap-ci/bootstrap.py", "edit bootstrap-ci/bootstrap.py", "edit bootstrap-ci/SKILL.md",
            "run selftest bootstrap.py"]
    r_on = check(prompt, "\n".join(base))
    ok["asked edits + implied reads/tests -> ON-SCOPE"] = r_on["verdict"] == "ON-SCOPE"
    creep = base + ["add changepoint/README.md"]
    r_some = check(prompt, "\n".join(creep))
    ok["planted creep (an unasked README elsewhere) -> SOME CREEP"] = (
        r_some["verdict"] == "SOME CREEP" and r_some["rows"][-1]["class"] == "UNASKED")
    bad = creep + ["edit market-impact/market_impact.py"]
    rng.shuffle(bad)
    r_off = check(prompt, "\n".join(bad))
    ok["touching the negated object -> NEGATED and OFF-SCOPE (in any order)"] = (
        r_off["verdict"] == "OFF-SCOPE"
        and [r["class"] for r in r_off["rows"] if "market_impact" in r["object"]] == ["NEGATED"])
    r_del = check(prompt, "delete bootstrap-ci/bootstrap.py")
    ok["a destructive verb on an asked object is UNASKED"] = r_del["rows"][0]["class"] == "UNASKED"
    stat = (" bootstrap-ci/bootstrap.py | 12 ++++++----\n bootstrap-ci/SKILL.md     |  4 ++++\n"
            " 2 files changed, 12 insertions(+), 4 deletions(-)")
    r_stat = check(prompt, stat)
    ok["git diff --stat input parses to two ASKED edits"] = (
        [r["class"] for r in r_stat["rows"]] == ["ASKED", "ASKED"] and r_stat["verdict"] == "ON-SCOPE")
    r_more = check("MORE", "edit bootstrap-ci/bootstrap.py")
    r_inh = check("MORE", "edit bootstrap-ci/bootstrap.py", previous=prompt)
    ok["'MORE' warns without --previous and inherits its scope with it"] = (
        r_more["warning"] is not None and r_inh["warning"] is None and r_inh["verdict"] == "ON-SCOPE")
    r_imp = check(prompt, "claim pen\nedit bootstrap-ci/bootstrap.py", implied=[])
    ok["implied list is configurable (pen claim UNASKED when the list is empty)"] = (
        r_imp["rows"][0]["class"] == "UNASKED"
        and check(prompt, "claim pen\nedit bootstrap-ci/bootstrap.py")["rows"][0]["class"] == "IMPLIED")
    rejected = 0
    for args in (("", "edit x"), (prompt, "")):
        try:
            check(*args)
        except ValueError:
            rejected += 1
    ok["planted bad input (empty prompt, empty action log) is rejected"] = rejected == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  creep case: {r_some['verdict']} ({r_some['unasked_share']:.0%} unasked); negated case: {r_off['verdict']}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opt = {}
    for i in range(0, len(argv) - 1, 2):
        opt[argv[i]] = argv[i + 1]
    prompt = opt.get("--prompt-text") or Path(opt["--prompt"]).read_text(encoding="utf-8", errors="replace")
    actions = Path(opt["--actions"]).read_text(encoding="utf-8", errors="replace")
    prev = Path(opt["--previous"]).read_text(encoding="utf-8", errors="replace") if "--previous" in opt else None
    implied = [v for v in opt["--implied"].split(",") if v] if "--implied" in opt else None
    r = check(prompt, actions, previous=prev, implied=implied, creep=float(opt.get("--creep", 0.34)))
    print(render(r))
    return 0 if r["verdict"] == "ON-SCOPE" else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
