"""releaseGHM: a GitHub release made from this machine, as .github/workflows/release.yml did on a tag.

    python -B workshop/build/releaseGHM.py plan [vX.Y.Z]                  what make would check, build and upload
    python -B workshop/build/releaseGHM.py make vX.Y.Z [--add FILE]...     check, build, tag, upload to a DRAFT release
    python -B workshop/build/releaseGHM.py --selftest

Why: GitHub Actions starts no job on Max's account (2026-12-31, Max: "We can not rely on github actions, fix or delete
anything that does"), so the release workflow is gone and its work is done here, with `gh api` for the upload.

make, in order (any step that fails stops it; nothing is uploaded before every build passed):
  1. checks   the checkout is clean, HEAD is origin/master's commit (pushed), the tag is v + the version in
              loadout/ghmGHM.py (__version__), and the tag is not on another commit already
  2. proof    the HEAD tree was proved here by `verifyGHM.py --full` (hookkit.proved), else it runs it now
  3. build    the piece map (benchGHM.py --map), the package (`uv build`), ghm-free.zip (apps/free-plugin/pack.py),
              the VS Code extension (vsce package, when npm is here), into a throwaway folder
  4. tag      `git tag vX.Y.Z` and `git push origin vX.Y.Z`
  5. upload   a draft release for the tag (made, or the one already there), each file uploaded, a file of the same
              name replaced: the package, ghm-free.zip, the .vsix, install/install.sh, install.ps1, cloud-setup.sh,
              and every --add FILE
Max publishes the draft by hand on GitHub, as before. Nothing goes to PyPI or a marketplace.

The desktop app (Tauri) cannot be built for another system here: build it on each system (apps/desktop/README.md,
"Release builds") and pass its installers with --add. A FILE with FILE.sig beside it (made when the signing key is set)
is an updater artifact: its .sig is uploaded too and latest.json is written for its system (windows-x86_64 for .msi
and .exe, linux-x86_64 for .AppImage, darwin-aarch64 and darwin-x86_64 for .app.tar.gz), merged into the release's
latest.json when there is one, so builds made on two machines end in one file the app's updater reads.
The installers in install/ install from the git repository, not from a release: they need nothing here.
Cost: 0 tokens; minutes (verifyGHM --full is most of it).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "loadout" / "kits"))
import hookkit  # noqa: E402

REPO = "max0wellseltzer-wow/GithubMaster"
INSTALLERS = ("install/install.sh", "install/install.ps1", "install/cloud-setup.sh")
PLATFORMS = ((".app.tar.gz", ("darwin-aarch64", "darwin-x86_64")), (".appimage", ("linux-x86_64",)),
             (".msi", ("windows-x86_64",)), (".exe", ("windows-x86_64",)))


class Stop(Exception):
    """A check or a step that failed: its text is the RELEASE STOPPED line."""


def sh(*argv: str, cwd: Path = ROOT, quiet: bool = False) -> str:
    """Run a step; its output shown unless quiet; Stop when it fails."""
    done = subprocess.run(list(argv), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise Stop(f"`{' '.join(argv[:5])}` failed (exit {done.returncode}): "
                   + " | ".join((done.stdout + done.stderr).strip().splitlines()[-5:]))
    if not quiet and done.stdout.strip():
        print("    " + done.stdout.strip().splitlines()[-1])
    return done.stdout


def gh(*args: str, data: Path | None = None) -> object:
    """`gh api` with JSON back ({} for an empty answer); Stop when it fails."""
    argv = ["gh", "api", *args] + (["--input", str(data)] if data else [])
    done = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise Stop(f"gh api {args[0] if args else ''} failed: {(done.stderr or done.stdout).strip()[:300]}")
    return json.loads(done.stdout) if done.stdout.strip() else {}


def version() -> str:
    found = re.search(r'^__version__ = "([^"]+)"', (ROOT / "loadout/ghmGHM.py").read_text(encoding="utf-8"), re.M)
    return found.group(1) if found else ""


def checks(tag: str, git=lambda *a: sh("git", *a, quiet=True).strip()) -> list:
    """Every reason the tag cannot be released from this checkout now; empty means go."""
    why = []
    if tag != f"v{version()}":
        why.append(f"the tag must be v{version()} (__version__ in loadout/ghmGHM.py), not {tag}")
    if git("status", "--porcelain", "--untracked-files=no"):
        why.append("the checkout has uncommitted changes")
    head = git("rev-parse", "HEAD")
    git("fetch", "-q", "origin", "master")
    if head != git("rev-parse", "origin/master"):
        why.append("HEAD is not origin/master's commit: release what master holds, pushed")
    there = subprocess.run(["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}"], cwd=ROOT,
                           capture_output=True, text=True).stdout.strip()
    if there and there != head:
        why.append(f"the tag {tag} is on {there[:9]} already, not on HEAD")
    return why


def platforms(name: str) -> tuple:
    """The updater's system keys for an installer's file name, () for a file the updater does not read."""
    low = name.lower()
    return next((keys for end, keys in PLATFORMS if low.endswith(end)), ())


def latest(tag: str, signed: list, old: dict | None = None) -> dict:
    """latest.json for Tauri's updater: the release's own (old) with each signed file's systems put in."""
    out = {"version": tag.lstrip("v"), "notes": f"GithubMaster {tag}",
           "pub_date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "platforms": dict((old or {}).get("platforms") or {}) if (old or {}).get("version") == tag.lstrip("v") else {}}
    for path in signed:
        for key in platforms(path.name):
            out["platforms"][key] = {"signature": path.with_name(path.name + ".sig").read_text(encoding="utf-8").strip(),
                                     "url": f"https://github.com/{REPO}/releases/download/{tag}/{path.name}"}
    return out


def assets(built: list, added: list) -> tuple:
    """(files to upload, the signed updater artifacts among them)."""
    files, signed = [*built, *(ROOT / p for p in INSTALLERS)], []
    for path in added:
        if not path.is_file():
            raise Stop(f"--add {path}: no such file")
        files.append(path)
        sig = path.with_name(path.name + ".sig")
        if sig.is_file() and platforms(path.name):
            files.append(sig)
            signed.append(path)
    return files, signed


def build(box: Path) -> list:
    """Every download made here, into box; the paths."""
    print("build    the piece map")
    sh(sys.executable, "-B", "workshop/bench/benchGHM.py", "--map", quiet=True)
    print("build    the package (uv build)")
    sh("uv", "build", "-q", "--out-dir", str(box / "dist"))
    print("build    ghm-free.zip")
    sh(sys.executable, "-B", "apps/free-plugin/pack.py", quiet=True)
    zipped = box / "ghm-free.zip"
    shutil.copyfile(ROOT / "apps/free-plugin/dist/ghm-free.zip", zipped)
    made = sorted((box / "dist").iterdir()) + [zipped]
    npm, npx = shutil.which("npm"), shutil.which("npx")
    if npm and npx:
        print("build    the VS Code extension")
        sh(npm, "ci", "--no-audit", "--no-fund", cwd=ROOT / "apps/vscode", quiet=True)
        sh(npx, "vsce", "package", "--no-dependencies", "--skip-license", "--out", str(box / "githubmaster.vsix"),
           cwd=ROOT / "apps/vscode", quiet=True)
        made.append(box / "githubmaster.vsix")
    else:
        print("build    the VS Code extension: SKIPPED, no npm here (build it where node is, pass it with --add)")
    return made


def release_for(tag: str, api=gh) -> dict:
    """The release of the tag (draft or not), made as a draft when there is none."""
    for page in range(1, 4):
        for rel in api(f"repos/{REPO}/releases?per_page=100&page={page}") or []:
            if rel.get("tag_name") == tag:
                return rel
    return api("-X", "POST", f"repos/{REPO}/releases", "-f", f"tag_name={tag}", "-f", f"name=GithubMaster {tag}",
               "-F", "draft=true", "-f", "body=Built and uploaded by workshop/build/releaseGHM.py.")


def upload(rel: dict, files: list, api=gh) -> None:
    """Each file onto the release; one already there by that name is replaced."""
    have = {a["name"]: a["id"] for a in rel.get("assets") or []}
    for path in files:
        if path.name in have:
            api("-X", "DELETE", f"repos/{REPO}/releases/assets/{have[path.name]}")
        api("-X", "POST", "-H", "Content-Type: application/octet-stream",
            f"https://uploads.github.com/repos/{REPO}/releases/{rel['id']}/assets?name={path.name}", data=path)
        print(f"upload   {path.name}")


def old_latest(rel: dict) -> dict:
    found = next((a for a in rel.get("assets") or [] if a.get("name") == "latest.json"), None)
    if not found:
        return {}
    done = subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream",
                           f"repos/{REPO}/releases/assets/{found['id']}"], capture_output=True, text=True)
    try:
        return json.loads(done.stdout) if done.returncode == 0 else {}
    except ValueError:
        return {}


def make(tag: str, added: list) -> None:
    why = checks(tag)
    if why:
        raise Stop("; ".join(why))
    print("check    clean, pushed, version " + tag)
    if not hookkit.proved(ROOT, "HEAD").endswith("--full"):
        print("proof    verifyGHM.py --full (minutes)")
        sh(sys.executable, "-B", "workshop/bench/verifyGHM.py", "--full")
        if not hookkit.proved(ROOT, "HEAD"):
            raise Stop("verifyGHM passed but recorded no proof (the files changed while it ran): run make again")
    print("proof    " + hookkit.proved(ROOT, "HEAD")[:60])
    with tempfile.TemporaryDirectory(prefix="release-") as box:
        files, signed = assets(build(Path(box)), added)
        if not subprocess.run(["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}"], cwd=ROOT,
                              capture_output=True).stdout:
            sh("git", "tag", tag, quiet=True)
        sh("git", "push", "origin", f"refs/tags/{tag}", quiet=True)
        print(f"tag      {tag} pushed")
        rel = release_for(tag)
        if signed:
            page = Path(box) / "latest.json"
            page.write_text(json.dumps(latest(tag, signed, old_latest(rel)), indent=2), encoding="utf-8")
            files.append(page)
        upload(rel, files)
    print(f"RELEASE DRAFTED: {rel.get('html_url', tag)} (publish it on GitHub when it is right)")


def plan(tag: str) -> int:
    tag = tag or f"v{version()}"
    print(f"release {tag} of {REPO}, as a draft")
    for line in checks(tag) or ["every check passes: make would go on"]:
        print(f"  check: {line}")
    print("  proof: " + (hookkit.proved(ROOT, "HEAD") or "none recorded for HEAD: make runs verifyGHM.py --full"))
    print("  build: piece map, uv build, ghm-free.zip, " + ("the .vsix" if shutil.which("npm") else "no .vsix (no npm)"))
    print("  upload: the builds, " + ", ".join(INSTALLERS) + ", and each --add FILE (+ .sig, latest.json)")
    return 0


def selftest() -> int:
    bad: list = []
    bad += [f"platforms({n!r}) gave {platforms(n)}" for n, want in (
        ("GithubMaster_0.1.0_x64_en-US.msi", ("windows-x86_64",)), ("GithubMaster_0.1.0_x64-setup.exe", ("windows-x86_64",)),
        ("GithubMaster_0.1.0_amd64.AppImage", ("linux-x86_64",)), ("GithubMaster.app.tar.gz", ("darwin-aarch64", "darwin-x86_64")),
        ("GithubMaster_0.1.0_amd64.deb", ())) if platforms(n) != want]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        msi, deb = t / "a.msi", t / "a.deb"
        for p in (msi, deb):
            p.write_text("x")
        (t / "a.msi.sig").write_text("SIG\n")
        files, signed = assets([t / "pkg.whl"], [msi, deb])
        bad += [f"assets gave {[f.name for f in files]}"] * ([f.name for f in files][-3:] != ["a.msi", "a.msi.sig", "a.deb"]
                                                             or signed != [msi])
        old = {"version": "0.1.0", "platforms": {"linux-x86_64": {"signature": "L", "url": "u"}}}
        page = latest("v0.1.0", signed, old)
        bad += [f"latest.json gave {page}"] * (set(page["platforms"]) != {"linux-x86_64", "windows-x86_64"}
                                                 or page["platforms"]["windows-x86_64"]["signature"] != "SIG"
                                                 or not page["platforms"]["windows-x86_64"]["url"].endswith("/v0.1.0/a.msi"))
        bad += ["an older version's systems were kept"] * bool(set(latest("v0.2.0", [], old)["platforms"]))
        try:
            assets([], [t / "gone.msi"])
            bad.append("a missing --add file was not refused")
        except Stop:
            pass
        calls: list = []

        def fake(*args, data=None):
            calls.append((args, data))
            if args[0].startswith(f"repos/{REPO}/releases?"):
                return [{"tag_name": "v0.1.0", "id": 9, "assets": [{"name": "a.msi", "id": 4}]}] if "page=1" in args[0] else []
            return {}
        rel = release_for("v0.1.0", fake)
        upload(rel, [msi], fake)
        bad += [f"upload calls {calls}"] * (rel.get("id") != 9 or not any(a[:2] == ("-X", "DELETE") and a[2].endswith("/4")
                                                                         for a, _ in calls)
                                             or not any(d == msi and "releases/9/assets?name=a.msi" in a[-1] for a, d in calls))
        calls.clear()
        release_for("v9.9.9", fake)
        bad += ["no release for a new tag was not made as a draft"] * (not any("draft=true" in a for a, _ in calls))
    bad += ["checks let a wrong tag through"] * (not any("the tag must be" in w for w in checks(
        "v0.0.0-not", git=lambda *a: "same" if a[0] == "rev-parse" else "")))
    print("\n".join(f"  {b}" for b in bad) + ("\n" if bad else "") + ("RELEASE SELFTEST FAILED" if bad else "RELEASE OK"))
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] in (["--help"], ["-h"]):
        print(__doc__)
        return 0
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["plan"]:
        return plan(argv[1] if len(argv) > 1 else "")
    if argv[:1] == ["make"] and len(argv) > 1 and argv[1].startswith("v"):
        added, rest = [], argv[2:]
        while rest:
            word = rest.pop(0)
            if word != "--add" or not rest:
                print(f"unknown argument {word!r}\n{__doc__}")
                return 2
            added.append(Path(rest.pop(0)).resolve())
        try:
            make(argv[1], added)
        except Stop as why:
            print(f"RELEASE STOPPED: {why}")
            return 1
        return 0
    print(__doc__)
    print("next: python -B workshop/build/releaseGHM.py plan")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
