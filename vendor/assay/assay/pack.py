"""pack.py: build the Assay plugin from the one true copy of the code in this folder.

  python -I -B pack.py            writes ../../plugins/assay/ (manifest, skill, hooks, the five code files, MANIFEST.json)
  python -I -B pack.py --check    exit 1 if the plugin's copies differ from the sources here (a stale plugin is a second truth)
  python -I -B pack.py selftest   builds into a temp folder and checks the result

The plugin is a Claude Code plugin in the standard layout: skills/assay/SKILL.md, hooks/hooks.json, .claude-plugin/plugin.json.
Its hooks are advisory (they add context, never block) and act only for someone who installs and enables the plugin.
Nothing in this repo enables it. `claude plugin validate plugins/assay` checks the manifest.
"""
import hashlib
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
CODE = ("assay.py", "native.py", "shells.py", "hook.py", "view.py", "commons.py", "commons.json", "remedy.py")
VERSION = "0.1.0"

PLUGIN = {
    "name": "assay",
    "displayName": "Assay",
    "version": VERSION,
    "description": "Learns the laws each file in a git repo has always kept (never lost a line, ids unique, timestamps never backwards, always parses, no section deleted) from its own history, and says in plain words when a change breaks one: before an edit, after it, at the commit, in CI.",
    "author": {"name": "Max (max0wellseltzer-wow) with Claude"},
    "keywords": ["git", "invariants", "data-quality", "guard", "append-only", "ci", "history"],
}

HOOKS = {"hooks": {
    "PreToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": 'python -I -B "${CLAUDE_PLUGIN_ROOT}/skills/assay/hook.py"'}]}],
    "PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": 'python -I -B "${CLAUDE_PLUGIN_ROOT}/skills/assay/hook.py"'}]}],
    "SessionStart": [{"hooks": [{"type": "command", "command": 'python -I -B "${CLAUDE_PLUGIN_ROOT}/skills/assay/hook.py"'}]}],
}}

SKILL = """---
name: assay
description: Ask a git repo's own history what has always been true of a file before you change it, and whether a change broke it. Use this whenever you are about to edit a data file, log, record, config or rules file, before a commit, when reviewing a commit or pull request, or when someone asks what changed, what broke, or whether a record was only ever appended to.
---

# assay

Every file in a git repo has kept some things true at every version: a log never lost a line, an id column never
repeated, a timestamp never went backwards, a config always parsed, a document never lost a section. Assay reads
every version from git, learns those laws per file, and says in plain words when one breaks. No setup, no model.

The code is beside this file. `ASSAY` below is `python -I -B "${CLAUDE_PLUGIN_ROOT}/skills/assay/assay.py"`.

1. **First time in a repo**: `ASSAY run`. It writes `.assay/` in the repo: `ASSAY.md` (what broke and when, in words),
   `laws.json` (what stands). About a minute for a thousand commits. Re-run it after a day of commits.
2. **Before editing a file**: `ASSAY laws PATH`. Each line is something the file has done at every version, and for
   how many versions. Keep those true unless the task is to change them.
3. **Before committing**: `ASSAY check`. Exit 0: nothing a changed file always did has stopped. Exit 1: each broken
   law, what the file always did, and what it does now.
4. **A broken law is a question, not a verdict.** Either the change is a mistake, or it changes the rule on purpose.
   Say which. Never edit `laws.json` to make `check` pass.
5. **Reviewing a commit, a branch or a pull request**:
   `python -I -B "${CLAUDE_PLUGIN_ROOT}/skills/assay/shells.py" ci BASE HEAD` learns the laws as of BASE and says
   what HEAD breaks; `--format sarif|junit|github|json` for machines, `--strict` to fail a job.
6. **Other shells** (same file): `contract PATH` writes the data contract a file has in fact kept; `attest` lists
   every record file and whether each version only appended to the one before; `fleet REPO...` reads many repos;
   `copies SOURCE` lists the files here that are an older version of a file in another repo.
7. `ASSAY explain PROBE` and `ASSAY diff COMMIT` give one answer's history and one commit's effect.

Report only what the tool printed. A law is a fact about past versions, not a rule someone wrote; an empty answer
means the file is young or of a kind Assay does not read, not that it has no rules.

The hooks this plugin installs only add context: a file's laws before an edit, a broken law after one, one line at
session start. They never block and never fail a session.
"""

README = """# Assay (plugin)

Learns the laws each file in a git repo has always kept, from its own history, and says in plain words when a change
breaks one. Built from `assay/` by `pack.py`; do not edit the copies here.

- Skill: `skills/assay/SKILL.md` (the code is beside it: `assay.py`, `native.py`, `shells.py`, `hook.py`, `view.py`).
- Hooks: `hooks/hooks.json`. Advisory only: they add context before and after an edit and at session start.
- Needs: git and Python 3.9 or newer on PATH as `python`. No packages.

Install from a local folder: `claude --plugin-dir plugins/assay`, or add this folder to a marketplace.
"""


def sha(p):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def build(dest):
    dest = pathlib.Path(dest)
    skill = dest / "skills" / "assay"
    for d in (dest / ".claude-plugin", skill, dest / "hooks"):
        d.mkdir(parents=True, exist_ok=True)
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(PLUGIN, indent=2) + "\n", encoding="utf8", newline="\n")
    (dest / "hooks" / "hooks.json").write_text(json.dumps(HOOKS, indent=2) + "\n", encoding="utf8", newline="\n")
    (skill / "SKILL.md").write_text(SKILL, encoding="utf8", newline="\n")
    (dest / "README.md").write_text(README, encoding="utf8", newline="\n")
    for f in CODE:
        shutil.copyfile(HERE / f, skill / f)
    (dest / "MANIFEST.json").write_text(json.dumps({"version": VERSION, "built_from": "assay", "files": {f: sha(HERE / f) for f in CODE}}, indent=1) + "\n", encoding="utf8", newline="\n")
    return dest


def check(dest):
    """[problem, ...]: empty when every plugin copy matches its source."""
    dest = pathlib.Path(dest)
    out = []
    for f in CODE:
        c = dest / "skills" / "assay" / f
        if not c.exists():
            out.append(f"MISSING {c}")
        elif sha(c) != sha(HERE / f):
            out.append(f"STALE {c}: differs from assay/{f}; run pack.py")
    return out


def selftest():
    import subprocess
    import tempfile
    fails = []

    def ok(name, cond, got=""):
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  got: {str(got)[:300]!r}"))
        if not cond:
            fails.append(name)
    with tempfile.TemporaryDirectory() as d:
        dest = build(pathlib.Path(d) / "assay")
        man = json.loads((dest / ".claude-plugin" / "plugin.json").read_text(encoding="utf8"))
        hooks = json.loads((dest / "hooks" / "hooks.json").read_text(encoding="utf8"))
        ok("manifest: a kebab-case name, a version, a description and an author", man["name"] == "assay" and man["version"] and man["description"] and man["author"]["name"])
        ok("hooks: wrapped in a top-level hooks key; every command quotes the plugin root", set(hooks) == {"hooks"} and all('"${CLAUDE_PLUGIN_ROOT}/' in h["command"] for ev in hooks["hooks"].values() for m in ev for h in m["hooks"]), hooks)
        ok("skill: front matter with a name and a description that says when to use it", (dest / "skills/assay/SKILL.md").read_text(encoding="utf8").startswith("---\nname: assay\ndescription:") and "Use this whenever" in SKILL)
        ok("check: a fresh build is not stale", check(dest) == [], check(dest))
        (dest / "skills/assay/native.py").write_text("# changed\n", encoding="utf8")
        ok("check: an edited copy is STALE", any(x.startswith("STALE") for x in check(dest)), check(dest))
        build(dest)
        r = subprocess.run([sys.executable, "-I", "-B", str(dest / "skills/assay/native.py"), "selftest"], capture_output=True, text=True, encoding="utf8", errors="replace")
        ok("the packed copy runs on its own: native selftest passes from the plugin folder", r.returncode == 0 and "SELFTEST PASS" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
        r = subprocess.run([sys.executable, "-I", "-B", str(dest / "skills/assay/hook.py")], input="{}", capture_output=True, text=True, cwd=d)
        ok("the packed hook, run where there is no repo and no laws, exits 0 and says nothing", r.returncode == 0 and r.stdout == "", (r.returncode, r.stdout, r.stderr[-200:]))
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 1 if fails else 0


if __name__ == "__main__":
    target = HERE.parent / "plugins" / "assay"
    if sys.argv[1:2] == ["selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--check"]:
        problems = check(target)
        print("\n".join(problems) if problems else f"PLUGIN OK: {len(CODE)} files match assay/")
        sys.exit(1 if problems else 0)
    print(f"built {build(target)}")
