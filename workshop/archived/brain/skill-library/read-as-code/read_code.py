"""read_code - read a prompt the way a compiler reads source, not the way a person reads a letter
(backs the read-as-code skill).

Every clause becomes a statement (verb, object, arguments) via literal-execution's parser. Nothing is inferred:
anything a compiler could not resolve is an ERROR that needs one question before running, not a guess:
  unresolved reference   it / that / those / this / them / the thing ... with no antecedent in the prompt
  undefined quantity     some, a few, several, more, many, a bunch, etc., and so on, ...
  optional marker        maybe, probably, perhaps, kind of, if you can, possibly  -> the statement is OPTIONAL
Tone, praise and emotion are comments: they compile to nothing. Hyperbole is NOT reinterpreted - in code mode
"literally hundreds" is a spec of hundreds; if that's not meant, the human modes exist.

    from read_code import code_read
    code_read(prompt)   # -> {statements, quantities, negations, ordering, errors, optional, comments}
    python read_code.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "literal-execution"))
from literal_parse import parse  # noqa: E402

REF = re.compile(r"\b(it|that|those|this|these|them|the thing|the ones?|same thing)\b", re.I)
VAGUE = re.compile(r"\b(some|a few|several|more|many|a bunch|a lot|lots|etc\.?|and so on|and stuff|whatever)\b", re.I)
OPTIONAL = re.compile(r"\b(maybe|probably|perhaps|kind of|sort of|if you can|possibly|might as well)\b", re.I)
COMMENT = re.compile(r"\b(amazing|brilliant|wow|great|awesome|love|thank|please|sorry|wtf|omg|dude|for the love of)\b|!{2,}", re.I)
VERB = re.compile(r"^\s*(?:please\s+|now\s+|then\s+|and\s+|also\s+|so\s+|okay\s+|ok\s+)*([a-z]+)", re.I)


def _antecedent_present(clause: str, before: str) -> bool:
    """A reference resolves if the prompt names a concrete noun-ish token (file, path, number, Capitalised,
    `code`, quoted) earlier or in the same clause before the reference."""
    head = (before + " " + clause[:REF.search(clause).start()]) if REF.search(clause) else before
    return bool(re.search(r"(`[^`]+`|\"[^\"]+\"|[\w-]+\.\w{1,5}\b|[A-Z][a-z]+[A-Z]|\b\d+\b|/[\w/-]+|\b[a-z]+-[a-z-]+\b)", head))


def code_read(prompt: str) -> dict:
    p = parse(prompt)
    statements, errors, optional, comments = [], [], [], []
    seen = ""
    for clause in p["asks"] + p["questions"]:
        m = VERB.match(clause)
        stmt = {"clause": clause, "verb": (m.group(1).lower() if m else None),
                "kind": "query" if clause.endswith("?") else "command"}
        if REF.search(clause) and not _antecedent_present(clause, seen):
            errors.append({"clause": clause, "error": f"unresolved reference {REF.search(clause).group(0)!r}"})
        for v in VAGUE.finditer(clause):
            errors.append({"clause": clause, "error": f"undefined quantity {v.group(0)!r}"})
        if OPTIONAL.search(clause):
            optional.append(clause)
            stmt["optional"] = True
        if COMMENT.search(clause):
            comments.append(COMMENT.search(clause).group(0))
        statements.append(stmt)
        seen += " " + clause
    return {"statements": statements, "quantities": p["quantities"], "negations": p["negations"],
            "ordering": p["ordering"], "scope": p["scope"], "errors": errors, "optional": optional,
            "comments": comments, "runnable": not errors}


def _selftest() -> bool:
    ok = {}
    r = code_read("Delete the D70 row from DECISIONS.md. Then push it.")
    ok["a fully specified prompt compiles with no errors"] = r["runnable"] and [s["verb"] for s in r["statements"]] == ["delete", "push"]
    r2 = code_read("fix that and add some tests")
    ok["planted unresolved 'that' and undefined 'some' are errors, not guesses"] = (
        not r2["runnable"] and {e["error"].split()[0] for e in r2["errors"]} == {"unresolved", "undefined"})
    r3 = code_read("maybe also sync the repo")
    ok["'maybe' marks the statement optional"] = r3["optional"] == ["maybe also sync the repo"]
    r4 = code_read("wow amazing work!! build 25 skills")
    ok["praise compiles to nothing (comments), the command stays"] = (
        r4["comments"] and any(q["n"] == 25 for q in r4["quantities"]))
    r5 = code_read("you are giving me literally hundreds more")
    ok["hyperbole is NOT reinterpreted: 'literally' is no error, but the open-ended 'more' is"] = (
        [e["error"] for e in r5["errors"]] == ["undefined quantity 'more'"])
    ok["negations and ordering pass through from the parser"] = code_read(
        "only after the sync, do not touch tv-screener")["negations"][0]["not"].startswith("touch")
    try:
        code_read("  ")
        ok["planted bad input (empty prompt) is rejected"] = False
    except ValueError:
        ok["planted bad input (empty prompt) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import json
    print(json.dumps(code_read(" ".join(argv)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
