"""deck twice: one question answered twice, independently; Max reads only where the two answers disagree (V23)

    deck twice "QUESTION" [--models sonnet,opus] [--no-ask]   two fresh `claude -p` answers (costs two calls)
    deck twice --answers FILE_A FILE_B ["QUESTION"] [--no-ask] two answers that already exist (costs nothing)

Conflicts (same point, different numbers, or one side says not) become one open question (deck ask) unless --no-ask.
Exit 1 when there is a conflict."""
from deck.base import args, core
from deck.brace import twice

USAGE = '"QUESTION" [--models A,B] | --answers FILE_A FILE_B [--no-ask] [--json]'
JOB = "more"
TOOL = None
EXAMPLES = [(["--answers", "/nonexistent-a", "/nonexistent-b", "--no-ask"], "cannot read")]


def _read(p: str) -> str:
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def run(a: list, as_json: bool) -> int:
    no_ask = args.boolean(a, "--no-ask")
    models = [m for m in args.flag(a, "--models", ",".join(twice.MODELS)).split(",") if m]
    names = ("A", "B")
    if "--answers" in a:
        i = a.index("--answers")
        files = a[i + 1:i + 3]
        del a[i:i + 3]
        if len(files) < 2:
            print("deck twice --answers FILE_A FILE_B")
            return 2
        try:
            ans = [_read(f) for f in files]
        except OSError as e:
            print(f"twice: cannot read {e.filename}")
            return 2
        question = " ".join(a) or f"{files[0]} vs {files[1]}"
    else:
        question = " ".join(a).strip()
        if not question:
            print("deck twice " + USAGE)
            return 2
        if len(models) < 2:  # one answer has nothing to be compared with: say so before any call is paid for
            print("twice: --models takes two, e.g. --models sonnet,opus (the same one twice is fine)")
            return 2
        got = twice.ask_both(question, models)
        bad = [g for g in got if g.get("error") or not g.get("answer")]
        if bad:
            print("twice: " + "; ".join(f"{g['model']}: {g.get('error') or 'empty answer'}" for g in bad))
            return 2
        ans = [g["answer"] for g in got]
        names = tuple(g["model"] for g in got)
    d = twice.compare(ans[0], ans[1])
    key = ""
    if d["conflict"] and not no_ask:
        key = core.change("question_ask", text=twice.question_text(question, d, names), tid="", who="twice")
    if as_json:
        args.out_json({**d, "names": list(names), "question": key})
    else:
        print(twice.text(d, names) + (f"\n{key}" if key else ""))
    return 1 if d["conflict"] else 0
