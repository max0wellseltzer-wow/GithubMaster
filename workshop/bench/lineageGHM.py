"""lineageGHM.py: the family tree of pieces from git history, and which pieces and notes have gone unproven.
Reads only (git log, usage.txt, PROOF.md, memory/). Writes nothing. No session, no tokens.

    python -B workshop/bench/lineageGHM.py tree [--top N]     pieces born, renamed, retired; extinct branches worth
                                                              re-testing now that a newer model is in the rows (idea 12)
    python -B workshop/bench/lineageGHM.py stale [--days N]   pieces and memory notes whose last proof is older than N
                                                              days (default 30) (idea 18)
    python -B workshop/bench/lineageGHM.py --selftest

Piece = a path under loadout/: loadout/<kind>/<name> when deeper, else the file. git runs with -M, so a move is one
life, not a death and a birth; config/renames.txt (Max's agreed moves) is read as the named ones. A piece whose files
are all gone is EXTINCT; one moved into an archive folder is RETIRED.
Re-test score: bench rows that name it in an arm (it was measured once) + years-ish of life; only extinct pieces that
died BEFORE the newest model's first row are listed (the model that judged them is not the one we have).
Last proof of a piece in a preset = newest of: a usage.txt row whose arm is that preset (or `preset~piece`), a line in
PROOF.md naming it (dated by the nearest date above it). A note's date is its filename date (memory/*/YYYY-MM-DD_*).
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
DATE = re.compile(r"20\d\d-\d\d-\d\d")


def lin_key(path: str) -> str:
    parts = path.split("/")
    return "/".join(parts[:3]) if len(parts) > 3 else path


def lin_events(repo: Path) -> list:
    """[(date, status, old, new)] oldest first, from git log -M over loadout/."""
    text = subprocess.run(["git", "-C", str(repo), "log", "--name-status", "-M", "--format=C|%cs", "--", "loadout"],
                          capture_output=True, text=True).stdout
    out, day = [], ""
    for line in text.splitlines():
        if line.startswith("C|"):
            day = line[2:]
        elif "\t" in line:
            cells = line.split("\t")
            st = cells[0][0]
            if st in "ADR":
                out.append((day, st, cells[1] if st != "A" else "", cells[-1] if st != "D" else ""))
    return out[::-1]


def lin_tree(events: list) -> dict:
    """{key: {born, died, files, moved_to, retired}} ; a whole-key move keeps the birth date."""
    tree, files = {}, {}
    def node(k, day):
        return tree.setdefault(k, {"born": day, "died": "", "moved_to": "", "retired": False})
    for day, st, old, new in events:
        if st == "A":
            node(lin_key(new), day); files.setdefault(lin_key(new), set()).add(new); tree[lin_key(new)]["died"] = ""
        elif st in "DR":
            k = lin_key(old)
            node(k, day)
            files.setdefault(k, set()).discard(old)
            if st == "R":
                nk = lin_key(new)
                if nk != k:
                    n = node(nk, tree[k]["born"])
                    n["born"] = min(n["born"], tree[k]["born"])
                    tree[k]["moved_to"] = nk
                    tree[k]["retired"] = "archive" in new.split("/")
                files.setdefault(nk, set()).add(new)
                tree[nk]["died"] = ""
            if not files[k]:
                tree[k]["died"] = day
    for k, v in tree.items():
        v["alive"] = bool(files.get(k))
    return tree


def lin_models(rows: list) -> dict:
    first = {}
    for r in rows:
        m, t = r.get("model"), str(r.get("t") or "")[:10]
        if m and t and (m not in first or t < first[m]):
            first[m] = t
    return first


def lin_retest(tree: dict, rows: list, top: int = 15) -> tuple:
    """(newest model, its first day, [(score, key, born, died)]) of extinct pieces that died before it appeared."""
    first = lin_models(rows)
    if not first:
        return "", "", []
    model = max(first, key=first.get)
    since = first[model]
    arms = [str(r.get("arm") or "") for r in rows]
    out = []
    for k, v in tree.items():
        if v["alive"] or v["moved_to"] and tree.get(v["moved_to"], {}).get("alive") and not v["retired"]:
            continue
        if not v["died"] or v["died"] >= since:
            continue
        name = k.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        seen = sum(name in a for a in arms) if len(name) > 3 else 0
        life = (date.fromisoformat(v["died"]) - date.fromisoformat(v["born"])).days
        out.append((seen + life / 30.0, k, v["born"], v["died"]))
    return model, since, sorted(out, reverse=True)[:top]


def lin_proof_dates(preset_pieces: dict, rows: list, proof_text: str) -> dict:
    """{piece: newest proof day or ''} from rows (arm = preset or preset~piece) and PROOF.md lines."""
    last = {p: "" for ps in preset_pieces.values() for p in ps}
    for r in rows:
        arm, day = str(r.get("arm") or ""), str(r.get("t") or "")[:10]
        base = arm.partition("@")[0].split("~")
        if base[0] in preset_pieces:
            for p in preset_pieces[base[0]]:
                if p not in base[1:] and day > last[p]:
                    last[p] = day
    cur = ""
    for line in proof_text.splitlines():
        m = DATE.search(line)
        if m:
            cur = m.group(0)
        for p in last:
            if cur > last[p] and len(p) > 1 and re.search(r"(?<![\w.-])" + re.escape(p) + r"(?![\w.-])", line):
                last[p] = cur
    return last


def lin_old_notes(mem: Path, today: date, days: int) -> list:
    out = []
    for f in sorted(mem.glob("*/**/*.md")) if mem.is_dir() else []:
        m = DATE.match(f.name)
        if m:
            age = (today - date.fromisoformat(m.group(0))).days
            if age > days:
                out.append((age, f.relative_to(mem.parent).as_posix()))
    return sorted(out, reverse=True)


def lin_stale_lines(last: dict, notes: list, today: date, days: int) -> list:
    old = sorted(((today - date.fromisoformat(d)).days if d else 99999, p) for p, d in last.items())
    old = [(a, p) for a, p in old if a > days][::-1]
    lines = [f"{len(old)} of {len(last)} preset pieces have no proof in {days} days; {len(notes)} notes are older than that"]
    lines += [f"  piece {p}: " + ("never proven" if a == 99999 else f"last proof {a} days ago") for a, p in old[:25]]
    lines += [f"  note {n} ({a} days)" for a, n in notes[:25]]
    return lines


def lin_load(repo: Path) -> tuple:
    rows = []
    path = repo / "workshop" / "bench" / "usage.txt"
    if path.is_file():
        rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return rows


def lin_presets() -> dict:
    spec = importlib.util.spec_from_file_location("preset_for_lineage", GM / "loadout" / "presets" / "presetGHM.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {n: sorted({p.split()[0] for p in v.get("pieces", []) if p.split()}) for n, v in mod.presets().items()}


def lin_selftest() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        def git(day, *a):
            env = {"GIT_AUTHOR_DATE": day + "T12:00:00", "GIT_COMMITTER_DATE": day + "T12:00:00", "PATH": "/usr/bin:/bin:/usr/local/bin",
                   "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
            subprocess.run(["git", "-C", tmp, *a], env=env, capture_output=True, check=True)
        git("2026-01-01", "init", "-q")
        for rel, body in (("guards/old/g.py", "x=1\n" * 20), ("guards/keep/k.py", "k=1\n" * 20), ("guards/mv/m.py", "m=1\n" * 20)):
            (repo / "loadout" / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / "loadout" / rel).write_text(body)
        git("2026-01-01", "add", "-A"); git("2026-01-01", "commit", "-qm", "a")
        (repo / "loadout/guards/moved").mkdir(); git("2026-02-01", "mv", "loadout/guards/mv/m.py", "loadout/guards/moved/m.py"); git("2026-02-01", "commit", "-qm", "b")
        git("2026-03-01", "rm", "-rq", "loadout/guards/old"); git("2026-03-01", "commit", "-qm", "c")
        tree = lin_tree(lin_events(repo))
        if tree.get("loadout/guards/old", {}).get("alive", True) or tree["loadout/guards/old"]["died"] != "2026-03-01":
            problems.append(f"old should be extinct 2026-03-01: {tree.get('loadout/guards/old')}")
        if not tree["loadout/guards/keep"]["alive"]:
            problems.append("keep should be alive")
        if tree["loadout/guards/moved"]["born"] != "2026-01-01" or tree["loadout/guards/mv"]["moved_to"] != "loadout/guards/moved":
            problems.append(f"a rename must keep the birth: {tree['loadout/guards/moved']}")
    rows = [{"t": "2026-02-01T00:00:00", "model": "haiku", "arm": "P~old"}, {"t": "2026-06-01T00:00:00", "model": "opus", "arm": "P"}]
    model, since, got = lin_retest(tree, rows)
    if model != "opus" or [k for _, k, _, _ in got] != ["loadout/guards/old"]:
        problems.append(f"only the extinct, pre-opus piece is re-test worthy: {model} {got}")
    if lin_retest(tree, [{"t": "2026-01-01T00:00:00", "model": "haiku"}])[2]:
        problems.append("a piece that died after the newest model appeared must not be listed")
    last = lin_proof_dates({"P": ["pa", "pb", "pc"], "Q": ["pd"]}, [{"arm": "P~pb", "t": "2026-05-05T01:00"}],
                           "## 2026-04-01 block\nthe pb piece helped\n## 2026-06-01\nnothing named")
    if last != {"pa": "2026-05-05", "pb": "2026-04-01", "pc": "2026-05-05", "pd": ""}:
        problems.append(f"last proof wrong: {last}")
    lines = lin_stale_lines(last, [(90, "memory/facts/2026-01-01_x.md")], date(2026, 6, 10), 40)
    if not any("piece pd: never" in x for x in lines) or not any("piece pb: last proof 70" in x for x in lines) or \
            any("piece pa" in x for x in lines) or not any("note memory/facts" in x for x in lines):
        problems.append(f"stale lines wrong: {lines}")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "facts").mkdir()
        (Path(tmp) / "facts" / "2026-01-01_0000_old.md").write_text("x")
        (Path(tmp) / "facts" / "2026-06-09_0000_new.md").write_text("x")
        if [n for _, n in lin_old_notes(Path(tmp), date(2026, 6, 10), 30)] != [Path(tmp).name + "/facts/2026-01-01_0000_old.md"]:
            problems.append("note ages wrong")
    print("\n".join("  " + p for p in problems) + ("\n" if problems else "") + "LINEAGE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def lin_main(argv: list) -> int:
    if "--selftest" in argv:
        return lin_selftest()
    num = lambda flag, d: int(argv[argv.index(flag) + 1]) if flag in argv else d
    rows = lin_load(GM)
    if argv[:1] == ["tree"]:
        tree = lin_tree(lin_events(GM))
        live = sum(v["alive"] for v in tree.values())
        moved = sum(bool(v["moved_to"]) for v in tree.values())
        retired = sum(bool(v["retired"]) for v in tree.values())
        print(f"{len(tree)} pieces ever: {live} alive, {moved} moved on, {retired} retired to an archive, "
              f"{sum(not v["alive"] and not v["moved_to"] for v in tree.values())} extinct")
        model, since, got = lin_retest(tree, rows, num("--top", 15))
        print(f"newest model in the rows: {model} (first row {since}). Extinct before it, worth re-testing:")
        print("\n".join(f"  {s:5.1f}  {k}  ({b} .. {d})" for s, k, b, d in got) or "  none")
        return 0
    if argv[:1] == ["stale"]:
        days, today = num("--days", 30), date.today()
        pf = GM / "workshop" / "bench" / "PROOF.md"
        last = lin_proof_dates(lin_presets(), rows, pf.read_text(encoding="utf-8") if pf.is_file() else "")
        print("\n".join(lin_stale_lines(last, lin_old_notes(GM / "memory", today, days), today, days)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(lin_main(sys.argv[1:]))
