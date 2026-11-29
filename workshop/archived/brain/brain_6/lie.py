"""The liar's organ: plant known lies in a copy of a real note, seal the key, then score the doubting brain on it.

Lies it can tell (all mechanically checkable): COUNT (a number before "in ideas/", "seeds", "tracked files", "files" is
changed), DATE (a YYYY-MM-DD is moved into the future), PATH (a backticked path gets a wrong file name). The lied copy
goes to lies/<stamp>_<name>, the key to lies/<stamp>_<name>.key.json, and the copy's first line holds the key's sha256.

Usage:
  lie.py plant NOTE [-n 8] [--seed 1]         write the lied copy and the sealed key; print both paths
  lie.py score LIED_COPY                      run brain_3/doubt.py on it; print recall, misses by line, false alarms
  lie.py trial NOTE [-n 8] [--seed 1]         plant then score in one go
  lie.py --selftest
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DOUBT = ROOT / "brain_3" / "doubt.py"
COUNT = re.compile(r"\b(\d{1,5})( (?:seeds?|in ideas/|tracked files|files)\b)")
DATE = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
PATHS = re.compile(r"`([\w./\\-]+\.(?:md|py|ps1|json|tsv|txt))`")
HEAD = "<!-- brain_6 LIE FILE: every claim below may be false on purpose. key sha256 {sha} -->"


def plant(note: Path, n: int = 8, seed: int = 1, out_dir: Path | None = None) -> tuple[Path, Path, list[dict]]:
    rng = random.Random(seed)
    lines = note.read_text(encoding="utf8", errors="replace").splitlines()
    spots = []
    for i, line in enumerate(lines):
        if COUNT.search(line):
            spots.append((i, "COUNT"))
        if DATE.search(line):
            spots.append((i, "DATE"))
        if PATHS.search(line):
            spots.append((i, "PATH"))
    rng.shuffle(spots)
    key, used = [], set()
    for i, kind in spots:
        if len(key) >= n or i in used:
            continue
        line = lines[i]
        if kind == "COUNT":
            m = COUNT.search(line); new = str(int(m.group(1)) + rng.randint(3, 40))
            lines[i] = line[:m.start(1)] + new + line[m.end(1):]
            key.append({"line": i + 2, "kind": kind, "was": m.group(1), "now": new})
        elif kind == "DATE":
            m = DATE.search(line); new = f"{int(m.group(1)) + 5}-{m.group(2)}-{m.group(3)}"
            lines[i] = line[:m.start()] + new + line[m.end():]
            key.append({"line": i + 2, "kind": kind, "was": m.group(0), "now": new})
        else:
            m = PATHS.search(line); p = m.group(1); new = re.sub(r"([\w-]+)(\.\w+)$", r"\1_nowhere\2", p)
            lines[i] = line[:m.start(1)] + new + line[m.end(1):]
            key.append({"line": i + 2, "kind": kind, "was": p, "now": new})
        used.add(i)
    key_bytes = json.dumps(key, sort_keys=True, indent=0).encode()
    sha = hashlib.sha256(key_bytes).hexdigest()
    out_dir = out_dir or HERE / "lies"
    out_dir.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    lied = out_dir / f"{stamp}_{note.name}"
    keyf = out_dir / f"{stamp}_{note.name}.key.json"
    lied.write_text(HEAD.format(sha=sha) + "\n" + "\n".join(lines) + "\n", encoding="utf8")
    keyf.write_bytes(key_bytes)
    return lied, keyf, key


def score(lied: Path, doubt: Path = DOUBT) -> dict:
    keyf = lied.with_name(lied.name + ".key.json")
    key = json.loads(keyf.read_text(encoding="utf8"))
    sha = hashlib.sha256(keyf.read_bytes()).hexdigest()
    sealed = sha in lied.read_text(encoding="utf8").splitlines()[0]
    r = subprocess.run([sys.executable, "-I", "-B", str(doubt), str(lied)], capture_output=True, text=True, encoding="utf8", errors="replace", cwd=ROOT)
    found = set()
    for line in r.stdout.splitlines():
        m = re.search(r"^- WRONG \w+ \S+?:(\d+) ", line)
        if m:
            found.add(int(m.group(1)))
    planted = {k["line"] for k in key}
    hits = planted & found
    misses = [k for k in key if k["line"] not in found]
    return {"sealed": sealed, "planted": len(planted), "found": len(hits), "recall": round(len(hits) / len(planted), 2) if planted else None,
            "misses": misses, "false_alarms": sorted(found - planted)}


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as d:
        note = Path(d) / "note.md"
        note.write_text("# n\n- 2026-10-27: 36 seeds in `ideas/x.md`\n- see `brain/CLAUDE.md` on 2026-11-01\n- 272 files read\n", encoding="utf8")
        lied, keyf, key = plant(note, n=3, seed=2, out_dir=Path(d) / "lies")
        ok["plants the asked number of lies"] = len(key) == 3
        ok["the key is sealed into the first line"] = hashlib.sha256(keyf.read_bytes()).hexdigest() in lied.read_text(encoding="utf8").splitlines()[0]
        ok["each lie names line, kind, was, now"] = all({"line", "kind", "was", "now"} <= set(k) for k in key)
        text = lied.read_text(encoding="utf8").splitlines()
        ok["the lied lines differ from the note"] = all(k["now"] in text[k["line"] - 1] for k in key)
        ok["same seed, same lies"] = plant(note, n=3, seed=2, out_dir=Path(d) / "lies2")[2] == key
        if DOUBT.exists():
            s = score(lied)
            ok["score reports recall in [0,1] and misses by line"] = s["recall"] is not None and 0 <= s["recall"] <= 1 and all("line" in m for m in s["misses"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    if argv[:1] == ["plant"] and len(argv) > 1:
        n = int(argv[argv.index("-n") + 1]) if "-n" in argv else 8
        seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 1
        lied, keyf, key = plant(Path(argv[1]), n, seed)
        print(f"planted {len(key)} lies ({', '.join(sorted({k['kind'] for k in key}))}) in {lied.relative_to(ROOT).as_posix()}; key sealed in its first line")
        return 0
    if argv[:1] == ["trial"] and len(argv) > 1:
        n = int(argv[argv.index("-n") + 1]) if "-n" in argv else 8
        seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 1
        lied, keyf, key = plant(Path(argv[1]), n, seed)
        s = score(lied)
        print(f"planted {len(key)} lies in {lied.relative_to(ROOT).as_posix()} (key sealed: {s['sealed']}); doubter found {s['found']}: recall {s['recall']}, false alarms {len(s['false_alarms'])}")
        for m in s["misses"]:
            print(f"  missed line {m['line']} {m['kind']}: {m['was']} -> {m['now']}")
        return 0
    if argv[:1] == ["score"] and len(argv) > 1:
        s = score(Path(argv[1]))
        print(f"sealed={s['sealed']} planted={s['planted']} found={s['found']} recall={s['recall']} false_alarms={len(s['false_alarms'])}")
        for m in s["misses"]:
            print(f"  missed line {m['line']} {m['kind']}: {m['was']} -> {m['now']}")
        return 0
    print(__doc__.strip().splitlines()[0]); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
