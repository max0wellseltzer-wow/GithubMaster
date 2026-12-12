"""skills_land - the hand-typed skills sync as one tool: mirror ~/.claude/skills (minus synced/) into a repo clone's
.claude/skills, git rm vanished folders, stage, secret-scan, commit, push, release the pen (backs skills-land).

DEFAULT IS A DRY RUN: it prints the folders that would be added / changed / removed, the file count and the secret
scan result (the would-be-mirrored files scanned in place with staged-secret-scan's scanner) and touches nothing.

    python skills_land.py --clone SYNC_CLONE                                   # dry run
    python skills_land.py --clone SYNC_CLONE --land --msg-file msg.txt --label "max-a1 skills sync"
        [--waive .claude/skills/x/y.md:12=public-contact ...] [--src DIR] [--remote origin]
        [--pen-cmd "python -m tv_core.writer"] [--pen-cwd DIR]
    python skills_land.py --selftest

--land, in order: claim the pen (its own step, gated on the exit code; pen-run's claim) -> mirror (ignoring
__pycache__, .ruff_cache, .pytest_cache, *.pyc) -> `git rm -r` vanished folders -> `git add -A -- .claude/skills`
-> staged_scan.py --repo CLONE -> REFUSE (exit 3, nothing committed) on any finding not waived as path:line=reason
-> `git commit -F msgfile` -> `git push REMOTE HEAD` -> release with the claim id (in `finally`, always).
Defaults: --src ~/.claude/skills; pen as in pen-run (AUTOTRADE_ROOT, else the Autotrade folder at the home drive's
root). Exit 0 ok / nothing to do, 2 bad args, 3 refused by the scan, 4 pen refused, 5 git step failed.
"""
from __future__ import annotations

import argparse
import filecmp
import fnmatch
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "pen-run"))
sys.path.insert(0, str(SK / "staged-secret-scan"))
import pen_run  # noqa: E402
from staged_scan import scan_text  # noqa: E402

IGNORE = ("__pycache__", ".ruff_cache", ".pytest_cache", "*.pyc")
SKIP = {"synced"}
REL = Path(".claude") / "skills"
FINDING = re.compile(r"^(?P<path>.+?):(?P<line>\d+): (?P<code>\S+) ")


def _ignored(name: str) -> bool:
    return any(fnmatch.fnmatch(name, p) for p in IGNORE)


def _files(d: Path) -> dict:
    """relative posix path -> Path for every non-ignored file under d."""
    out = {}
    for p in d.rglob("*"):
        rel = p.relative_to(d)
        if p.is_file() and not any(_ignored(part) for part in rel.parts):
            out[rel.as_posix()] = p
    return out


def plan(src: Path, clone: Path) -> dict:
    src, dst = Path(src), Path(clone) / REL
    s_names = {p.name for p in src.iterdir() if p.is_dir() and p.name not in SKIP and not _ignored(p.name)}
    d_names = {p.name for p in dst.iterdir() if p.is_dir()} if dst.exists() else set()
    added, removed, changed, files = sorted(s_names - d_names), sorted(d_names - s_names), [], 0
    touched = []
    for n in sorted(s_names):
        sf = _files(src / n)
        files += len(sf)
        if n in d_names:
            df = _files(dst / n)
            if set(sf) != set(df) or any(not filecmp.cmp(sf[k], df[k], shallow=False) for k in sf):
                changed.append(n)
                touched += [(f"{REL.as_posix()}/{n}/{k}", sf[k]) for k in sf if k not in df or
                            not filecmp.cmp(sf[k], df[k], shallow=False)]
        else:
            touched += [(f"{REL.as_posix()}/{n}/{k}", p) for k, p in sf.items()]
    top = [p for p in src.iterdir() if p.is_file() and not _ignored(p.name)]
    for f in top:
        t = dst / f.name
        if not t.exists() or not filecmp.cmp(f, t, shallow=False):
            touched.append((f"{REL.as_posix()}/{f.name}", f))
    return {"added": added, "changed": changed, "removed": removed, "folders": len(s_names), "files": files,
            "touched": touched, "top_files": [f.name for f in top]}


def scan_touched(touched: list) -> list:
    """Dry-run scan: staged-secret-scan's scanner over the would-be-mirrored files, in place. Rows (path, line, code)."""
    out = []
    for name, p in touched:
        data = p.read_bytes()
        if b"\0" in data[:8192]:
            continue
        out += [(n, ln, code) for n, ln, code, _ in scan_text(name, data.decode("utf-8", "replace"))]
    return out


def parse_waivers(items) -> dict:
    """['path:line=reason', ...] -> {(path, line): reason}; a waiver without a reason is a ValueError."""
    w = {}
    for it in items or []:
        key, sep, reason = it.partition("=")
        path, _, line = key.rpartition(":")
        if not sep or not reason.strip() or not path or not line.isdigit():
            raise ValueError(f"waiver must be path:line=reason (reason required): {it!r}")
        w[(path.replace("\\", "/"), int(line))] = reason.strip()
    return w


def unwaived(findings: list, waivers: dict) -> list:
    def hit(f):
        return any(f[1] == ln and (f[0] == p or f[0].endswith("/" + p)) for p, ln in waivers)
    return [f for f in findings if not hit(f)]


def mirror(src: Path, clone: Path, pl: dict, git=None) -> None:
    git = git or (lambda *a: subprocess.run(["git", "-C", str(clone), *a], capture_output=True, text=True, check=True))
    dst = Path(clone) / REL
    dst.mkdir(parents=True, exist_ok=True)
    for n in pl["removed"]:
        git("rm", "-r", "-q", "--", f"{REL.as_posix()}/{n}")
        if (dst / n).exists():                     # untracked leftovers (e.g. caches) under a vanished folder
            shutil.rmtree(dst / n)
    for n in pl["added"] + pl["changed"]:
        if (dst / n).exists():
            shutil.rmtree(dst / n)
        shutil.copytree(src / n, dst / n, ignore=shutil.ignore_patterns(*IGNORE))
    for name in pl["top_files"]:
        shutil.copy2(src / name, dst / name)


def land(src: Path, clone: Path, msg_file: Path, label: str, waivers: dict, remote: str = "origin",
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
        return 5
    if not Path(msg_file).is_file():
        out(f"no commit message file: {msg_file}")
        return 2
    c = pen_run.claim(label, pen_cmd, pen_cwd)                 # its own step, gated on the exit code
    if not c["ok"]:
        out(f"PEN REFUSED - nothing touched. Holder: {c['holder'] or c['out']}")
        return 4
    out(f"pen claimed, claim id {c['claim_id']}")

    def git(*a):
        return subprocess.run(["git", "-C", str(clone), *a], capture_output=True, text=True, check=True)
    try:
        pl = plan(src, clone)
        mirror(src, clone, pl, git)
        git("add", "-A", "--", REL.as_posix())
        lst = SK / "skill-maestro" / "listing.py"   # 2026-10-23: the repo's skillOverrides follow its skill folders
        if lst.is_file() and (clone / ".claude" / "settings.json").is_file():
            subprocess.run([sys.executable, "-I", str(lst), "apply", "--project", str(clone), "--quiet"],
                           capture_output=True, text=True)
            git("add", "--", ".claude/settings.json")
        r = subprocess.run([sys.executable, "-B", str(SK / "staged-secret-scan" / "staged_scan.py"), "--repo",
                            str(clone)], capture_output=True, text=True)
        findings = [(m["path"], int(m["line"]), m["code"]) for m in map(FINDING.match, r.stdout.splitlines()) if m]
        if r.returncode not in (0, 1) or (r.returncode == 1 and not findings):
            out(f"staged-secret-scan failed (exit {r.returncode}) - REFUSING to commit: {r.stdout[-400:]}")
            return 3
        left = unwaived(findings, waivers)
        for f in findings:
            out(f"  scan: {f[0]}:{f[1]} {f[2]} " + ("WAIVED" if f not in left else "NOT WAIVED"))
        if left:
            out(f"REFUSED - {len(left)} unwaived secret-scan finding(s); staged but NOT committed. "
                f"Remove them or pass --waive path:line=reason for each.")
            return 3
        if not git("diff", "--cached", "--name-only").stdout.strip():
            out("nothing to commit - clone already matches")
            return 0
        git("commit", "-q", "-F", str(Path(msg_file).resolve()))
        git("push", "-q", remote, "HEAD")
        sha = git("rev-parse", "--short", "HEAD").stdout.strip()
        out(f"landed {sha}: +{len(pl['added'])} ~{len(pl['changed'])} -{len(pl['removed'])} folders, pushed to {remote}")
        return 0
    except subprocess.CalledProcessError as ex:
        out(f"git step failed: {' '.join(ex.cmd[3:])}: {(ex.stderr or '').strip()[:400]}")
        return 5
    finally:
        rel = pen_run.release(c["claim_id"], pen_cmd, pen_cwd)
        out("pen released" if rel["ok"] else f"PEN RELEASE FAILED - release by hand with {c['claim_id']}: {rel['out']}")


def dry_run(src: Path, clone: Path, waivers: dict, out=print) -> int:
    pl = plan(src, clone)
    findings = scan_touched(pl["touched"])
    left = unwaived(findings, waivers)
    out(f"DRY RUN (nothing touched) src={src} clone={clone}")
    out(f"  {pl['folders']} skill folders, {pl['files']} files to mirror; {len(pl['touched'])} file(s) differ")
    for k in ("added", "changed", "removed"):
        out(f"  {k} ({len(pl[k])}): " + (", ".join(pl[k]) if pl[k] else "-"))
    out(f"  secret scan over the differing files: {len(findings)} finding(s), {len(left)} unwaived"
        + (" - --land WOULD REFUSE" if left else " - clean"))
    for f in findings:
        out(f"    {f[0]}:{f[1]} {f[2]} " + ("NOT WAIVED" if f in left else "WAIVED"))
    return 0


def _selftest() -> bool:
    import tempfile
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="skills_land_"))
    lines = []
    out = lines.append
    try:
        def g(cwd, *a):
            return subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, text=True, check=True).stdout
        src, origin, clone = tmp / "src", tmp / "origin.git", tmp / "clone"
        g(tmp, "init", "-q", "--bare", str(origin))
        g(tmp, "clone", "-q", str(origin), str(clone))
        g(clone, "config", "user.name", "selftest")
        g(clone, "config", "user.email", "selftest@example.com")
        for n in ("keep", "old"):
            (clone / REL / n).mkdir(parents=True)
            (clone / REL / n / "SKILL.md").write_text(f"# {n}\n", encoding="utf-8")
        g(clone, "add", "-A")
        g(clone, "commit", "-q", "-m", "seed")
        g(clone, "push", "-q", "origin", "HEAD")
        for n, body in (("keep", "# keep v2\n"), ("new", "# new\n")):
            (src / n).mkdir(parents=True)
            (src / n / "SKILL.md").write_text(body, encoding="utf-8")
        (src / "new" / "__pycache__").mkdir()
        (src / "new" / "__pycache__" / "x.pyc").write_bytes(b"\0junk")
        (src / "synced").mkdir()
        (src / "synced" / "a.md").write_text("never mirrored\n", encoding="utf-8")
        head0 = g(clone, "rev-parse", "HEAD")
        before = sorted(p.as_posix() for p in clone.rglob("*") if ".git" not in p.parts)
        dry_run(src, clone, {}, out=out)
        pl = plan(src, clone)
        ok["dry run reports added/changed/removed, skips synced/, and touches nothing"] = (
            (pl["added"], pl["changed"], pl["removed"]) == (["new"], ["keep"], ["old"])
            and sorted(p.as_posix() for p in clone.rglob("*") if ".git" not in p.parts) == before
            and g(clone, "rev-parse", "HEAD") == head0)
        pen = pen_run.write_fake_pen(tmp)
        msg = tmp / "msg.txt"
        msg.write_text("sync skills (selftest)\n", encoding="utf-8")
        rc0 = land(src, clone, msg, "t land", {}, pen_cmd=pen, pen_cwd=tmp, out=out)
        ok["--land REFUSES to delete a clone-only skill unless it is named in --allow-remove"] = rc0 == 5
        rc = land(src, clone, msg, "t land", {}, pen_cmd=pen, pen_cwd=tmp, out=out, allow_remove=["old"])
        tree = g(origin, "ls-tree", "-r", "--name-only", "HEAD")
        ok["--land on a temp repo pushes to the fake bare origin: new added, old git-rm'd, no cache files"] = (
            rc == 0 and ".claude/skills/new/SKILL.md" in tree and ".claude/skills/old/" not in tree
            and "__pycache__" not in tree and "synced" not in tree)
        ok["the fake pen is free after a landing and was never forced"] = (
            '"held": null' in (tmp / "pen.json").read_text() and "--force" not in (tmp / "pen.json").read_text())
        key = "AK" + "IA" + "QWERTYUIOPASDFGH"                       # planted secret, assembled at run time
        (src / "new" / "leak.md").write_text(f"one\nkey {key}\n", encoding="utf-8")
        ok["planted secret is caught in the dry-run scan"] = (
            scan_touched(plan(src, clone)["touched"]) == [(".claude/skills/new/leak.md", 2, "K-AWS")])
        head1 = g(origin, "rev-parse", "HEAD")
        rc = land(src, clone, msg, "t leak", {}, pen_cmd=pen, pen_cwd=tmp, out=out, allow_remove=["old"])
        ok["--land REFUSES on an unwaived finding: nothing committed or pushed, pen released"] = (
            rc == 3 and g(origin, "rev-parse", "HEAD") == head1 and '"held": null' in (tmp / "pen.json").read_text())
        w = parse_waivers(["new/leak.md:2=selftest fixture, not a real key"])
        rc = land(src, clone, msg, "t waived", w, pen_cmd=pen, pen_cwd=tmp, out=out, allow_remove=["old"])
        ok["a waiver with a reason lets it land"] = rc == 0 and g(origin, "rev-parse", "HEAD") != head1
        try:
            parse_waivers(["new/leak.md:2="])
            ok["a waiver with no reason is rejected"] = False
        except ValueError:
            ok["a waiver with no reason is rejected"] = True
        s = __import__("json").loads((tmp / "pen.json").read_text())
        s["held"] = {"label": "peer landing", "id": "pid"}
        (tmp / "pen.json").write_text(__import__("json").dumps(s))
        (src / "new" / "more.md").write_text("more\n", encoding="utf-8")
        rc = land(src, clone, msg, "t blocked", {}, pen_cmd=pen, pen_cwd=tmp, out=out, allow_remove=["old"])
        ok["pen held by a peer - refuses (4) and the clone is untouched"] = (
            rc == 4 and not (clone / REL / "new" / "more.md").exists())
    except Exception as ex:                                            # a crash is a FAIL line, not a traceback
        ok[f"selftest crashed: {ex!r}"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(description="mirror the global skills into a repo clone (dry run by default)")
    ap.add_argument("--clone", required=True)
    ap.add_argument("--src", default=str(Path.home() / ".claude" / "skills"))
    ap.add_argument("--land", action="store_true")
    ap.add_argument("--msg-file")
    ap.add_argument("--label", default="skills-land sync")
    ap.add_argument("--waive", action="append", default=[])
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--allow-remove", default="", help="comma list of clone-only skills a mirror may delete")
    ap.add_argument("--pen-cmd")
    ap.add_argument("--pen-cwd")
    a = ap.parse_args(argv)
    try:
        w = parse_waivers(a.waive)
    except ValueError as ex:
        print(ex, file=sys.stderr)
        return 2
    src, clone = Path(a.src), Path(a.clone)
    if not src.is_dir() or not clone.is_dir():
        print(f"missing folder: src={src} clone={clone}", file=sys.stderr)
        return 2
    if not a.land:
        return dry_run(src, clone, w)
    if not a.msg_file:
        print("--land needs --msg-file", file=sys.stderr)
        return 2
    return land(src, clone, Path(a.msg_file), a.label, w, a.remote, a.pen_cmd, a.pen_cwd,
                allow_remove=[x for x in a.allow_remove.split(",") if x])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
