"""iteration_finder - find the Nth iteration of a document in a folder of drafts: group files into document families,
read each file's version, report latest-by-number vs latest-by-mtime, flag gaps and forks (backs iteration-finder).

Family key = file name with version/copy tokens stripped (v26, _27, FILE71, (3), (3 unclosed, (#), iteration 12,
iter 4, rev 2, final, FINAL v2, FINALFORRUNNING, copy, - Copy, a trailing " 2" after an explicit version), lowercased,
non-alphanumerics dropped, plus the extension. A trailing date (2026-08-27) is never a version.
Version of a file = from its NAME, else a `version: N` line, else its first heading/first line ("# Codex v12").
Name and content disagreeing is flagged. Versions are tuples: v0_1 == v0.1 == (0, 1).

Per family it reports: latest by version number, latest by mtime, and flags
  MTIME>NUMBER  the newest file carries a lower number (or no number) than the top version
  GAP           missing whole numbers between versions present (v24, v26 -> 25)
  FORK          two files with the same version and DIFFERENT content (sha256); same content = a COPY, not a fork
  NAME!=TEXT    the name says one version, the file's own version line / heading says another

    python iteration_finder.py FOLDER [--stem NAME] [--want 26,27] [--all] [--top-only] [--json]
    python iteration_finder.py --selftest

READ-ONLY: it opens files for reading only (first 64 KB for text, whole file for the hash). Exit 0, 2 bad folder.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HEAD = 64 * 1024
NUM = r"(\d{1,4}(?:[._]\d{1,4})*)"
EXPLICIT = re.compile(r"(?i)(?:(?<=^)|(?<=[\s_\-.(]))(?:version|iteration|iter|rev|v)[\s_]*" + NUM + r"(?=$|[^0-9a-z])")
COPY_RX = [re.compile(r"(?i)[\s_\-]*-\s*copy(?:\s*\(\d+\))?"), re.compile(r"(?i)[\s_\-]+copy(?:\s*\(\d+\))?$"),
           re.compile(r"\s*\((\d+|#)\)"), re.compile(r"\s*\((\d+)$")]
FINAL_RX = re.compile(r"(?i)[\s_\-]*final(?:forrunning)?")
DATE_END = re.compile(r"\d{4}-\d{2}-\d{2}$")
TRAIL = re.compile(r"[\s_\-]*(\d{1,4})$")
VLINE = re.compile(r"(?im)^\W*version\W*\s*[:=]\s*v?" + NUM)


def vtuple(s: str) -> tuple:
    return tuple(int(x) for x in re.split(r"[._]", s))


def vstr(v) -> str:
    return ".".join(map(str, v)) if v else "-"


def parse_name(stem: str) -> dict:
    """{"key", "version", "copy", "final"} from a file stem (no extension)."""
    s, copy = stem, False
    for rx in COPY_RX:
        s2 = rx.sub("", s)
        copy |= s2 != s
        s = s2
    s2 = FINAL_RX.sub("", s)
    final, s = s2 != s, s2
    version = None
    m = EXPLICIT.search(s)
    if m:
        version = vtuple(m.group(1))
        s = s[:m.start()] + s[m.end():]
        t = TRAIL.search(s)                    # "_v2 2": a trailing number after an explicit version is a copy marker
        if t and re.search(r"\s\d+$", s):
            s, copy = s[:t.start()], True
    elif not DATE_END.search(s):
        t = TRAIL.search(s)
        if t and t.start() > 0:
            version, s = vtuple(t.group(1)), s[:t.start()]
    key = re.sub(r"[^a-z0-9]", "", s.lower())
    return {"key": key or stem.lower(), "version": version, "copy": copy, "final": final}


def content_versions(p: Path) -> dict:
    """{"line": version from a 'version:' line, "heading": version in the first heading/first line} (None if absent)."""
    try:
        with p.open("rb") as f:
            raw = f.read(HEAD)
    except OSError:
        return {"line": None, "heading": None}
    if b"\0" in raw[:8192]:
        return {"line": None, "heading": None}
    text = raw.decode("utf-8", "replace")
    m = VLINE.search(text)
    first = next((ln.strip().lstrip("#").strip() for ln in text.splitlines()[:40] if ln.strip()), "")
    h = EXPLICIT.search(first)
    return {"line": vtuple(m.group(1)) if m else None, "heading": vtuple(h.group(1)) if h else None}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(folder, stem: str = "", recursive: bool = True) -> dict:
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"not a folder: {folder}")
    want = re.sub(r"[^a-z0-9]", "", stem.lower())
    files = []
    for p in sorted(folder.rglob("*") if recursive else folder.iterdir()):
        if not p.is_file():
            continue
        n = parse_name(p.stem)
        key = f"{n['key']}{p.suffix.lower()}"
        if want and want not in key:
            continue
        cv = content_versions(p)
        eff = n["version"] or cv["line"] or cv["heading"]
        src = "name" if n["version"] else "version-line" if cv["line"] else "heading" if cv["heading"] else "none"
        text_v = cv["line"] or cv["heading"]
        files.append({"path": p.relative_to(folder).as_posix(), "family": key, "version": eff, "source": src,
                      "name_version": n["version"], "text_version": text_v, "copy": n["copy"], "final": n["final"],
                      "mtime": p.stat().st_mtime, "sha": sha(p),
                      "name_vs_text": bool(n["version"] and text_v and n["version"] != text_v)})
    fams = {}
    for f in files:
        fams.setdefault(f["family"], []).append(f)
    return {"folder": str(folder), "files": len(files), "families": [family_report(k, v) for k, v in sorted(fams.items())]}


def family_report(key: str, fs: list) -> dict:
    vers = [f for f in fs if f["version"]]
    top = max(vers, key=lambda f: (f["version"], f["mtime"])) if vers else None
    newest = max(fs, key=lambda f: f["mtime"])
    flags = []
    if top and newest is not top and (newest["version"] or ()) < top["version"]:
        flags.append(f"MTIME>NUMBER newest file {newest['path']} is v{vstr(newest['version'])} but the top number is "
                     f"v{vstr(top['version'])} ({top['path']})")
    distinct = sorted({f["version"] for f in vers})
    if len(distinct) > 1 and all(len(v) == 1 for v in distinct):
        have = {v[0] for v in distinct}
        miss = [n for n in range(min(have), max(have)) if n not in have]
        if miss:
            flags.append("GAP missing v" + ", v".join(map(str, miss)))
    by_v = {}
    for f in vers:
        by_v.setdefault(f["version"], {}).setdefault(f["sha"], []).append(f["path"])
    for v, shas in sorted(by_v.items()):
        if len(shas) > 1:
            flags.append(f"FORK v{vstr(v)} has {len(shas)} different contents: "
                         + " | ".join(ps[0] + (f" (+{len(ps) - 1} identical)" if len(ps) > 1 else "")
                                      for ps in shas.values()))
    for f in fs:
        if f["name_vs_text"]:
            flags.append(f"NAME!=TEXT {f['path']} name says v{vstr(f['name_version'])}, "
                         f"text says v{vstr(f['text_version'])}")
    copies = sum(len(ps) - 1 for shas in by_v.values() for ps in shas.values())
    return {"family": key, "n": len(fs), "versions": [vstr(v) for v in distinct], "copies": copies,
            "latest_by_version": top and {"path": top["path"], "version": vstr(top["version"])},
            "latest_by_mtime": {"path": newest["path"], "version": vstr(newest["version"]),
                                "mtime": dt.datetime.fromtimestamp(newest["mtime"]).strftime("%Y-%m-%d %H:%M")},
            "flags": flags, "files": fs}


def wanted(rep: dict, want: set) -> list:
    return [(fam["family"], f["path"], vstr(f["version"]), f["source"]) for fam in rep["families"] for f in fam["files"]
            if f["version"] and f["version"] in want]


def render(rep: dict, show_all: bool = False) -> str:
    out = [f"iteration-finder: {rep['files']} file(s), {len(rep['families'])} family(ies) under {rep['folder']}"]
    shown = 0
    for fam in rep["families"]:
        if not show_all and fam["n"] < 2 and not fam["flags"]:
            continue
        shown += 1
        lv, lm = fam["latest_by_version"], fam["latest_by_mtime"]
        out.append(f"\n{fam['family']}  ({fam['n']} files; versions {', '.join(fam['versions']) or 'none'}"
                   + (f"; {fam['copies']} identical copies" if fam["copies"] else "") + ")")
        out.append(f"  latest by number: " + (f"v{lv['version']}  {lv['path']}" if lv else "- (no numbered file)"))
        out.append(f"  latest by mtime:  v{lm['version']}  {lm['path']}  ({lm['mtime']})")
        out += [f"  ! {x}" for x in fam["flags"]]
    hidden = len(rep["families"]) - shown
    if hidden:
        out.append(f"\n({hidden} single-file families without flags hidden; --all shows them)")
    return "\n".join(out)


def _selftest() -> bool:
    import shutil
    import tempfile
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="iteration_finder_"))
    try:
        d = tmp / "drafts"
        (d / "sub").mkdir(parents=True)
        t0 = 1_700_000_000

        def mk(rel, body, age):
            p = d / rel
            p.write_text(body, encoding="utf-8")
            os.utime(p, (t0 - age, t0 - age))
        mk("PROTO_v24.md", "# Proto\nbody 24\n", 500)
        mk("PROTO_26.md", "# Proto\nbody 26\n", 400)
        mk("PROTO v27 (1).md", "# Proto\nbody 27a\n", 300)
        mk("sub/proto_27 - Copy.md", "# Proto\nbody 27b\n", 200)
        mk("sub/PROTO_v26.md", "# Proto\nbody 26\n", 350)                 # identical to PROTO_26 -> a COPY
        mk("PROTO FINAL v2.md", "# Proto\nold body\n", 10)                # newest mtime, low number
        mk("codex.md", "# The Codex iteration 9\n", 50)
        mk("codex (2).md", "intro\nversion: 12\n", 40)
        mk("pilot_2026-08-27.md", "x\n", 30)
        mk("notes_v5.md", "# Notes v6\n", 20)
        (d / "blob_3.bin").write_bytes(b"\0\1\2" * 10)                    # planted binary
        (d / "empty_4.txt").write_bytes(b"")                              # planted empty
        snap = lambda: sorted((p.as_posix(), p.stat().st_mtime, p.stat().st_size) for p in tmp.rglob("*"))  # noqa
        before = snap()
        rep = scan(d)
        fam = {f["family"]: f for f in rep["families"]}
        p = fam.get("proto.md", {})
        ok["one family across v24/_26/v27 (1)/_27 - Copy/FINAL v2 and a subfolder"] = p.get("n") == 6
        ok["latest by number is v27; latest by mtime is the FINAL v2 file and MTIME>NUMBER is flagged"] = (
            p["latest_by_version"]["version"] == "27" and p["latest_by_mtime"]["path"] == "PROTO FINAL v2.md"
            and any(x.startswith("MTIME>NUMBER") for x in p["flags"]))
        ok["GAP flags the missing numbers (v3..v23 and v25)"] = any(
            x.startswith("GAP") and "v25" in x and "v26" not in x for x in p["flags"])
        ok["FORK on v27 (different content); identical v26 files are a COPY, not a fork"] = (
            any(x.startswith("FORK v27") for x in p["flags"]) and not any(x.startswith("FORK v26") for x in p["flags"])
            and p["copies"] == 1)
        c = fam.get("codex.md", {})
        ok["version from a 'version:' line and from the first heading"] = sorted(c.get("versions", [])) == ["12", "9"]
        ok["a trailing date is not a version; name/text disagreement is flagged"] = (
            fam["pilot20260827.md"]["versions"] == []
            and any(x.startswith("NAME!=TEXT") for x in fam["notes.md"]["flags"]))
        ok["--want 26,27 lists exactly the 26th/27th iteration files"] = sorted(
            x[1] for x in wanted(rep, {(26,), (27,)})) == ["PROTO v27 (1).md", "PROTO_26.md", "sub/PROTO_v26.md",
                                                          "sub/proto_27 - Copy.md"]
        ok["planted binary and empty files do not crash; v0_1 == v0.1"] = (
            "blob.bin" in fam and "empty.txt" in fam and parse_name("K_v0_1 (2")["version"] == (0, 1)
            == parse_name("K_v0.1")["version"])
        try:
            scan(tmp / "missing")
            ok["planted bad folder raises"] = False
        except FileNotFoundError:
            ok["planted bad folder raises"] = True
        ok["read-only: every path, mtime and size unchanged"] = snap() == before
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    folder, stem, want, flags = None, "", None, set()
    it = iter(argv)
    for x in it:
        if x == "--stem":
            stem = next(it, "")
        elif x == "--want":
            want = {vtuple(v.strip().lstrip("vV")) for v in next(it, "").split(",") if v.strip()}
        elif x in ("--all", "--top-only", "--json"):
            flags.add(x)
        elif folder is None and not x.startswith("--"):
            folder = x
        else:
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
    try:
        rep = scan(folder or ".", stem, recursive="--top-only" not in flags)
    except FileNotFoundError as ex:
        print(ex, file=sys.stderr)
        return 2
    if "--json" in flags:
        print(json.dumps(rep, indent=1, default=list))
        return 0
    if want:
        hits = wanted(rep, want)
        print(f"files at version {', '.join('v' + vstr(v) for v in sorted(want))}: {len(hits)}")
        for fam, path, v, src in hits:
            print(f"  v{v:<5} {path}   (family {fam}, version from {src})")
        return 0
    print(render(rep, "--all" in flags))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
