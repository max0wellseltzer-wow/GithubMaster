"""v8b (argv[1] = maestro.py): taste as pre-registered in PREREG Amendments 6-8: echo mask, question-aware
saturation for FIND_GAPS, CONSTANT = same on all three controls, SIZE_ONLY, UNCALIBRATED until E28 passes."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''def taste_verdict(sims: dict[str, float]) -> str:
    same = {k for k, v in sims.items() if v >= SAME_AT}
    if {"SALAD", "BLANKED"} <= same:
        return "CONSTANT"
    if "HALF" in same:
        return "SATURATED"''', '''TASTE_CALIBRATED = False   # rule P1: shown as UNCALIBRATED until a taste version passes its pre-registered bench test


def taste_verdict(sims: dict[str, float], question: str | None = None) -> str:
    """v8b: CONSTANT = same on all three controls; SIZE_ONLY = same on SALAD and BLANKED only; for a FIND_GAPS skill
    HALF is no evidence (deleting text cannot fill a gap) and SATURATED means the same gaps on BLANKED."""
    same = {k for k, v in sims.items() if v >= SAME_AT}
    if {"HALF", "SALAD", "BLANKED"} <= same:
        return "CONSTANT"
    if {"SALAD", "BLANKED"} <= same:
        return "SIZE_ONLY"
    if question == "FIND_GAPS":
        if "BLANKED" in same:
            return "SATURATED"
    elif "HALF" in same:
        return "SATURATED"''')
rep('''def taste(cmd: list[str], subject: Path, work: Path, seed: int = 0) -> dict:''',
    '''def echo_masked(out: str, source: str) -> str:
    """The tool's own words: every 4+ character token that also occurs in the subject variant is removed (v8b)."""
    seen = set(re.findall(r"[A-Za-z0-9_'-]{4,}", source))
    return re.sub(r"\\s+", " ", re.sub(r"[A-Za-z0-9_'-]{4,}", lambda mt: "" if mt.group(0) in seen else mt.group(0), out))


def taste(cmd: list[str], subject: Path, work: Path, seed: int = 0, question: str | None = None) -> dict:''')
rep('''    outs = {}
    for k, f in files.items():''', '''    outs, texts = {}, {"REAL": text}
    for k, f in files.items():
        texts.setdefault(k, f.read_text(encoding="utf-8", errors="replace"))''')
rep('''        outs[k] = out.replace(str(f), "<SUBJECT>").replace(f.name, "<SUBJECT>")
    sims = {k: round(difflib.SequenceMatcher(None, outs["REAL"], outs[k], autojunk=False).ratio(), 3)
            for k in ("HALF", "SALAD", "BLANKED")}
    return {"sims": sims, "verdict": taste_verdict(sims), "real_out": outs["REAL"][:600],
            "real_lines": len(outs["REAL"].splitlines())}''', '''        outs[k] = out.replace(str(f), "<SUBJECT>").replace(f.name, "<SUBJECT>")
    own = {k: echo_masked(v, texts[k]) for k, v in outs.items()}
    sims = {k: round(difflib.SequenceMatcher(None, own["REAL"], own[k], autojunk=False).ratio(), 3)
            for k in ("HALF", "SALAD", "BLANKED")}
    return {"sims": sims, "verdict": taste_verdict(sims, question), "real_out": outs["REAL"][:600],
            "real_lines": len(outs["REAL"].splitlines()), "calibrated": TASTE_CALIBRATED}''')
rep('''        res = taste(run_cmd, subject, st.d / "taste" / pos[1] / pos[2])''',
    '''        res = taste(run_cmd, subject, st.d / "taste" / pos[1] / pos[2], question=_opt(argv, "--question"))''')
rep('''                   "SATURATED": "half the subject gives the same answer: aim it at a narrower part, or drop it",''',
    '''                   "SATURATED": "it gives the same answer without the subject's substance: aim it narrower, or drop it",
                   "SIZE_ONLY": "it responds to how much there is, not to what it says",''')
rep('''        print(f"TASTE {pos[2]}: {res['verdict']} (similarity''',
    '''        print(f"TASTE {pos[2]}: {res['verdict']}{'' if res['calibrated'] else ' [UNCALIBRATED: bench E28 not passed]'} (similarity''')
rep('''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject")''',
    '''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject", "--question")''')
rep('''    ok.append(taste_verdict({"HALF": 1.0, "SALAD": 0.95, "BLANKED": 0.97}) == "CONSTANT"''',
    '''    ok.append(taste_verdict({"HALF": 0.5, "SALAD": 0.95, "BLANKED": 0.97}) == "SIZE_ONLY"
              and taste_verdict({"HALF": 0.99, "SALAD": 0.2, "BLANKED": 0.3}, "FIND_GAPS") == "READS_IT"
              and taste_verdict({"HALF": 0.4, "SALAD": 0.2, "BLANKED": 0.95}, "FIND_GAPS") == "SATURATED"
              and echo_masked("PHANTOM alpha betas", "alpha betas") == "PHANTOM alpha "
              and taste_verdict({"HALF": 1.0, "SALAD": 0.95, "BLANKED": 0.97}) == "CONSTANT"''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v8b patched")
