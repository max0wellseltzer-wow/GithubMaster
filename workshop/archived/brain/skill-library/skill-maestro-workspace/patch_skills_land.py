"""skills_land.py (argv[1]): a guard. A sync that would REMOVE project skills (skills that exist only in the clone)
refuses unless --allow-remove names them; found 2026-10-18 when a dry run showed a full land would delete
plan-closure, proposed-numbers and status-honesty (the checkers plans/plan_proof.py loads) and 16 more."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str, n: int = 1) -> None:
    global t
    assert t.count(a) == n, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''def land(src: Path, clone: Path, msg_file: Path, label: str, waivers: dict, remote: str = "origin",
         pen_cmd=None, pen_cwd=None, out=print) -> int:
    clone = Path(clone)
    if not (clone / ".git").exists():
        out(f"not a git clone: {clone}")
        return 2''', '''def land(src: Path, clone: Path, msg_file: Path, label: str, waivers: dict, remote: str = "origin",
         pen_cmd=None, pen_cwd=None, out=print, allow_remove=None) -> int:
    clone = Path(clone)
    if not (clone / ".git").exists():
        out(f"not a git clone: {clone}")
        return 2
    gone = plan(src, clone)["removed"]
    unasked = sorted(set(gone) - set(allow_remove or ()))
    if unasked:                                               # before the pen: nothing is touched
        out(f"REMOVE REFUSED - the clone has {len(unasked)} skill(s) the source lacks; a mirror would delete them: "
            f"{', '.join(unasked)}. Copy them into the source first, or pass --allow-remove with their names.")
        return 5''')
rep('''        rc = land(src, clone, msg, "t land", {}, pen_cmd=pen, pen_cwd=tmp, out=out)''',
    '''        rc0 = land(src, clone, msg, "t land", {}, pen_cmd=pen, pen_cwd=tmp, out=out)
        ok["--land REFUSES to delete a clone-only skill unless it is named in --allow-remove"] = rc0 == 5
        rc = land(src, clone, msg, "t land", {}, pen_cmd=pen, pen_cwd=tmp, out=out, allow_remove=["old"])''')
for name in ('"t leak"', '"t waived"', '"t blocked"'):
    rep(f'''land(src, clone, msg, {name}, {{}}, pen_cmd=pen, pen_cwd=tmp, out=out)''' if name != '"t waived"' else
        '''land(src, clone, msg, "t waived", w, pen_cmd=pen, pen_cwd=tmp, out=out)''',
        (f'''land(src, clone, msg, {name}, {{}}, pen_cmd=pen, pen_cwd=tmp, out=out, allow_remove=["old"])'''
         if name != '"t waived"' else
         '''land(src, clone, msg, "t waived", w, pen_cmd=pen, pen_cwd=tmp, out=out, allow_remove=["old"])'''))
rep('''    ap.add_argument("--remote", default="origin")''', '''    ap.add_argument("--remote", default="origin")
    ap.add_argument("--allow-remove", default="", help="comma list of clone-only skills a mirror may delete")''')
rep('''    return land(src, clone, Path(a.msg_file), a.label, w, a.remote, a.pen_cmd, a.pen_cwd)''',
    '''    return land(src, clone, Path(a.msg_file), a.label, w, a.remote, a.pen_cmd, a.pen_cwd,
                allow_remove=[x for x in a.allow_remove.split(",") if x])''')
p.write_text(t, encoding="utf-8", newline="\n")
print("guard added")
