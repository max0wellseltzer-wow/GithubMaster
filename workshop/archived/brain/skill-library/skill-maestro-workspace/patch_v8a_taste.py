"""v8a (argv[1] = maestro.py): TASTE - null-contrast probing. Does the pick's output depend on THIS subject?

The command (with {subject}) runs on the real subject and on three seeded controls built from it:
  HALF     a random half of its lines (same kind, less of it)      -> output unchanged: SATURATED (insensitive to it)
  SALAD    every word kept, every line and order destroyed           -> unchanged: it reads words, not structure
  BLANKED  every line kept, every word replaced by a same-length one -> unchanged too: CONSTANT (ignores the subject)
Similarity = difflib ratio of the outputs with the subject's path masked. Verdicts: CONSTANT, SATURATED, LEXICAL
(same on SALAD only), STRUCTURAL (same on BLANKED only), READS_IT (differs on all three). A TASTE counts as the TRY of
the FIT gate. The threshold (SAME_AT) is a (choice); its error rates are measured by bench E27 before it may move a
rank. Source of the idea: the 2026-10-18 runs, where whole-plan lenses said the same thing whatever they read."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    python maestro.py fit <run_id> <skill> works|misfit "why"   # works needs a TRY; misfit is an antibody
''', '''    python maestro.py fit <run_id> <skill> works|misfit "why"   # works needs a TRY; misfit is an antibody
    python maestro.py taste <run_id> <skill> --subject FILE -- <command with {subject}>   # null-contrast probe
''')

rep('''def fit_of(rows: list[dict], run: str, skill: str) -> str | None:''', '''SAME_AT = 0.9     # (choice) output similarity at or above which a control "says the same"; bench E27 measures it


def controls(text: str, seed: int = 0) -> dict[str, str]:
    """HALF, SALAD and BLANKED versions of a subject (seeded, so a taste reruns identically)."""
    import random
    rng = random.Random(seed)
    lines = text.splitlines()
    keep = sorted(rng.sample(range(len(lines)), max(1, len(lines) // 2))) if lines else []
    half = "\\n".join(lines[i] for i in keep)
    words = text.split()
    rng.shuffle(words)
    width = max(1, round(sum(len(x) for x in lines) / max(1, len(lines)) / 6))
    salad = "\\n".join(" ".join(words[i:i + width]) for i in range(0, len(words), width))
    alpha = "abcdefghijklmnopqrstuvwxyz"
    blank = "\\n".join(" ".join("".join(rng.choice(alpha) for _ in w) if w.isalpha() else w for w in ln.split(" "))
                       for ln in lines)
    return {"HALF": half, "SALAD": salad, "BLANKED": blank}


def taste_verdict(sims: dict[str, float]) -> str:
    same = {k for k, v in sims.items() if v >= SAME_AT}
    if {"SALAD", "BLANKED"} <= same:
        return "CONSTANT"
    if "HALF" in same:
        return "SATURATED"
    if "SALAD" in same:
        return "LEXICAL"
    if "BLANKED" in same:
        return "STRUCTURAL"
    return "READS_IT"


def taste(cmd: list[str], subject: Path, work: Path, seed: int = 0) -> dict:
    """Run cmd (with {subject}) on the subject and its three controls; return outputs' similarities and a verdict."""
    import difflib
    import subprocess
    work.mkdir(parents=True, exist_ok=True)
    text = subject.read_text(encoding="utf-8", errors="replace")
    files = {"REAL": subject}
    for k, v in controls(text, seed).items():
        f = work / f"{k.lower()}{subject.suffix}"
        f.write_text(v, encoding="utf-8")
        files[k] = f
    outs = {}
    for k, f in files.items():
        argv = [a.replace("{subject}", str(f)) for a in cmd]
        argv = [sys.executable if argv[0] in ("python", "py") else argv[0], *argv[1:]]
        try:
            r = subprocess.run(argv, capture_output=True, text=True, timeout=600)
            out = r.stdout + r.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            out = f"{type(exc).__name__}: {exc}"
        outs[k] = out.replace(str(f), "<SUBJECT>").replace(f.name, "<SUBJECT>")
    sims = {k: round(difflib.SequenceMatcher(None, outs["REAL"], outs[k], autojunk=False).ratio(), 3)
            for k in ("HALF", "SALAD", "BLANKED")}
    return {"sims": sims, "verdict": taste_verdict(sims), "real_out": outs["REAL"][:600],
            "real_lines": len(outs["REAL"].splitlines())}


def fit_of(rows: list[dict], run: str, skill: str) -> str | None:''')

rep('''    if cmd in ("read", "try", "fit") and len(pos) > 1 and not any(''',
    '''    if cmd in ("read", "try", "fit", "taste") and len(pos) > 1 and not any(''')

rep('''    elif cmd == "fit" and len(pos) > 3 and pos[3] in ("works", "misfit"):''', '''    elif cmd == "taste" and len(pos) > 2 and "--" in argv and _opt(argv, "--subject"):
        subject = Path(_opt(argv, "--subject"))
        run_cmd = argv[argv.index("--") + 1:]
        if not subject.is_file() or not any("{subject}" in a for a in run_cmd):
            print("TASTE_REFUSED: --subject must be a file and the command must contain {subject}")
            return 2
        res = taste(run_cmd, subject, st.d / "taste" / pos[1] / pos[2])
        st.append({"kind": "TRY", "run": pos[1], "skill": pos[2], "cmd": run_cmd, "exit": 0, "lines": res["real_lines"],
                   "head": res["real_out"], "taste": res["sims"], "verdict": res["verdict"], "subject": str(subject),
                   "t": int(time.time())})
        print(res["real_out"].rstrip()[:600])
        meaning = {"CONSTANT": "its output ignores the subject: drop it",
                   "SATURATED": "half the subject gives the same answer: aim it at a narrower part, or drop it",
                   "LEXICAL": "it reads the subject's words, not its structure: fine for word questions only",
                   "STRUCTURAL": "it reads the subject's layout, not its words",
                   "READS_IT": "its output depends on this subject's words and structure"}[res["verdict"]]
        print(f"TASTE {pos[2]}: {res['verdict']} (similarity to HALF {res['sims']['HALF']}, SALAD {res['sims']['SALAD']}, "
              f"BLANKED {res['sims']['BLANKED']}; same at >= {SAME_AT}) - {meaning}. Then `maestro.py fit {pos[1]} "
              f"{pos[2]} works|misfit \\"why\\"`")
    elif cmd == "fit" and len(pos) > 3 and pos[3] in ("works", "misfit"):''')

rep('''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by")''',
    '''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject")''')

rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    ok.append(taste_verdict({"HALF": 1.0, "SALAD": 0.95, "BLANKED": 0.97}) == "CONSTANT"
              and taste_verdict({"HALF": 0.99, "SALAD": 0.5, "BLANKED": 0.4}) == "SATURATED"
              and taste_verdict({"HALF": 0.5, "SALAD": 0.93, "BLANKED": 0.2}) == "LEXICAL"
              and taste_verdict({"HALF": 0.4, "SALAD": 0.3, "BLANKED": 0.2}) == "READS_IT")
    cc = controls("alpha beta gamma\\ndelta epsilon\\nzeta eta theta iota\\nkappa", seed=1)
    ok.append(sorted(cc["SALAD"].split()) == sorted("alpha beta gamma delta epsilon zeta eta theta iota kappa".split())
              and len(cc["BLANKED"].splitlines()) == 4 and "alpha" not in cc["BLANKED"]
              and len(cc["HALF"].splitlines()) == 2)
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v8a patched")
