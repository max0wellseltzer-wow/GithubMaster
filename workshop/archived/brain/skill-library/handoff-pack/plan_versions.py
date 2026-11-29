"""plan_versions - keep every past and proposed version of a plan reachable, and prove it.

    python plan_versions.py build  <versions_dir>                  # writes <versions_dir>/MANIFEST.json
    python plan_versions.py verify <versions_dir> [--manifest M]   # "N files in manifest, K missing or different"
    python plan_versions.py paths  <PLAN_VERSIONS.md> --root <repo> # every `backticked/path` in the index: PRESENT /
                                                                    # MISSING (globs: any match); exit 1 on MISSING
    python plan_versions.py --selftest

MANIFEST.json is a list of {"file", "sha256", "bytes"} rows - the same shape as the 2026-10-15 verify_manifest.py
(plans/beyond_the_plan_2026-10-13/plan_versions/), so either verifier reads either manifest. `build` refuses to
overwrite an existing manifest (a fingerprint list is history: verify it, or build a new one under a new name).
`paths` only checks what lives in the working tree; versions kept in a tag or another repo are listed as REF lines
for a human (`git show <tag>:<path>`) and are not failures. Stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

_TICK = re.compile(r"`([^`\s]+)`")
_REFISH = re.compile(r"^(archive/|wip/|claude/|origin/|[0-9a-f]{7,40}:)")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build(d: Path, manifest: Path | None = None) -> int:
    manifest = manifest or d / "MANIFEST.json"
    if manifest.exists():
        print(f"REFUSED: {manifest} exists; verify it, or build to a new name with --manifest")
        return 1
    rows = [{"file": p.relative_to(d).as_posix(), "sha256": _sha(p), "bytes": p.stat().st_size}
            for p in sorted(d.rglob("*")) if p.is_file() and p != manifest and p.name != "MANIFEST.json"]
    manifest.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {manifest.name}: {len(rows)} files fingerprinted")
    return 0


def verify(d: Path, manifest: Path | None = None) -> int:
    manifest = manifest or d / "MANIFEST.json"
    try:
        rows = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"REFUSED: manifest unreadable: {exc}")
        return 2
    bad = 0
    listed = set()
    for row in rows:
        listed.add(row["file"])
        p = d / row["file"]
        if not p.is_file():
            print(f"MISSING  {row['file']}")
            bad += 1
        elif _sha(p) != row["sha256"]:
            print(f"DIFFERS  {row['file']}")
            bad += 1
    for p in sorted(d.rglob("*")):
        rel = p.relative_to(d).as_posix()
        if p.is_file() and p != manifest and p.name != "MANIFEST.json" and rel not in listed:
            print(f"UNLISTED {rel} (not a failure: a version added after the manifest; fingerprint it)")
    print(f"{len(rows)} files in manifest, {bad} missing or different")
    return 1 if bad else 0


def paths(index: Path, root: Path) -> int:
    missing, seen = 0, set()
    for n, line in enumerate(index.read_text(encoding="utf-8").splitlines(), 1):
        for tok in _TICK.findall(line):
            if tok in seen or "/" not in tok or tok.startswith(("http", "-", "<")) or "<" in tok:
                continue
            seen.add(tok)
            if _REFISH.match(tok):
                print(f"REF      {tok} (line {n}: a git ref, check with git show/ls-remote)")
                continue
            if "*" in tok:
                hit = any(root.glob(tok))
            else:
                hit = (root / tok).exists()
            if not hit and "/" in tok and not tok.startswith(("plans/", "tools/", "receipts/")) and \
                    not (root / tok.split("/")[0]).exists():
                print(f"SKIP     {tok} (line {n}: not a repo path)")
                continue
            print(f"{'PRESENT ' if hit else 'MISSING '} {tok} (line {n})")
            missing += not hit
    print(f"{len(seen)} path(s) checked, {missing} missing")
    return 1 if missing else 0


def main(argv: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    opts = dict(zip(argv[2::2], argv[3::2]))
    m = Path(opts["--manifest"]) if "--manifest" in opts else None
    if len(argv) >= 2 and argv[0] == "build":
        return build(Path(argv[1]), m)
    if len(argv) >= 2 and argv[0] == "verify":
        return verify(Path(argv[1]), m)
    if len(argv) >= 4 and argv[0] == "paths":
        return paths(Path(argv[1]), Path(opts["--root"]))
    print(__doc__)
    return 2


def _selftest() -> bool:
    ok = {}
    t = Path(tempfile.mkdtemp(prefix="planver_"))
    v = t / "plans" / "plan_versions"
    v.mkdir(parents=True)
    for i in range(3):
        (v / f"draft_{i}.md").write_text(f"plan draft {i}\r\n", encoding="utf-8")
    ok["build fingerprints every version"] = build(v) == 0 and len(json.loads((v / "MANIFEST.json").read_text(
        encoding="utf-8"))) == 3
    ok["build refuses to overwrite an existing manifest"] = build(v) == 1
    ok["verify passes on untouched versions"] = verify(v) == 0
    (v / "draft_1.md").write_text("plan draft 1 tidied\r\n", encoding="utf-8")
    ok["verify fails when a version was edited"] = verify(v) == 1
    (v / "draft_1.md").write_text("plan draft 1\r\n", encoding="utf-8")
    (v / "draft_2.md").unlink()
    ok["verify fails when a version is missing"] = verify(v) == 1
    (v / "draft_2.md").write_text("plan draft 2\r\n", encoding="utf-8")
    old = [{"file": "draft_0.md", "sha256": _sha(v / "draft_0.md")}]          # verify_manifest.py's row shape
    (t / "OLD.json").write_text(json.dumps(old), encoding="utf-8")
    ok["reads the 2026-10-15 manifest shape (file, sha256)"] = verify(v, t / "OLD.json") == 0
    idx = t / "PLAN_VERSIONS.md"
    idx.write_text("| a | `plans/plan_versions/` |\n| b | `plans/plan_versions/draft_*.md` |\n"
                   "- tag `archive/plan-v3-raw-2026-10-14`\n- run `python -I plans/x.py`\n", encoding="utf-8")
    ok["paths: present dirs/globs pass; tags are REF, not failures"] = paths(idx, t) == 0
    idx.write_text("| gone | `plans/RESTART_2026-10-15_v9.md` |\n", encoding="utf-8")
    ok["paths: a listed version that is not there FAILS"] = paths(idx, t) == 1
    shutil.rmtree(t, ignore_errors=True)
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
