"""Assay as a conscience for an AI session: three advisory hooks in one file. It never blocks and never fails.

  PreToolUse  (Edit, Write): before a file is edited, says which laws that file has always obeyed.
  PostToolUse (Edit, Write): after the edit, runs just those laws; says so if one now gives a different answer.
  SessionStart:              one line: how many laws stand, how many files changed since mining, whether any broke.

It reads the hook's JSON on stdin and answers with `hookSpecificOutput.additionalContext`, stated as facts. Any
error, a missing laws.json, or a file with no laws: it prints nothing and exits 0. A hook that can break a session
is worse than no hook.

NOT INSTALLED by anything here. To turn it on, a person adds to .claude/settings.json (hooks are Max's call):

  "hooks": {
    "PreToolUse":   [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "python -I -B brain/assay/hook.py"}]}],
    "PostToolUse":  [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "python -I -B brain/assay/hook.py"}]}],
    "SessionStart": [{"hooks": [{"type": "command", "command": "python -I -B brain/assay/hook.py"}]}]
  }

Places: ASSAY_REPO and ASSAY_OUT override the repo root and the results folder (defaults as `assay.py` chooses).
Selftest: python -I -B hook.py selftest
"""
import argparse
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assay  # noqa: E402


def places(payload=None):
    """The repo and the results folder. ASSAY_REPO and ASSAY_OUT win; inside Autotrade's brain the defaults are its
    own; as a plugin anywhere else the repo is the project Claude Code is working in."""
    repo = os.environ.get("ASSAY_REPO")
    if not repo and not (HERE.parent.name == "brain" and (HERE.parents[1] / ".git").exists()):
        repo = os.environ.get("CLAUDE_PROJECT_DIR") or (payload or {}).get("cwd")
    a = assay.place(argparse.Namespace(repo=repo, out=os.environ.get("ASSAY_OUT")))
    return pathlib.Path(a.repo).resolve(), pathlib.Path(a.out)


def laws_for(doc, rel, least=1):
    return [x for x in doc["laws"] if x.get("live_ok") is not False and x["edits"] >= least and assay.touches(x["paths"], {rel})]


def respond(event, text):
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}})


def handle(payload):
    """The hook's reply as a string, or '' for nothing to say."""
    root, out = places(payload)
    lawf = out / "laws.json"
    if not lawf.exists():
        return ""
    doc = json.loads(lawf.read_text(encoding="utf8"))
    event = payload.get("hook_event_name")
    if event == "SessionStart":
        assay.SH = assay.find_sh()
        changed = assay.dirty_paths(root)
        rc, names = assay.git(root, "diff", "--name-only", "--no-renames", doc["head"], "HEAD")
        if rc == 0:
            changed |= {x.strip() for x in names.splitlines() if x.strip()}
        laws = [x for x in doc["laws"] if x.get("live_ok") is not False and x["edits"] >= 3 and assay.touches(x["paths"], changed)][:400]
        broken = [x for x in laws if assay.law_broken(x, *(lambda r: (r[0], r[2]))(assay.run_cmd(x["cmd"], root)))]
        line = f"Assay: {len(doc['laws'])} laws mined at {doc['head'][:8]} on {doc['at'][:10]}; {len(changed)} files changed since; {len(laws)} laws name them; "
        line += "none broken." if not broken else f"{len(broken)} give a different answer now, longest-held: `{max(broken, key=lambda x: x['edits'])['cmd'][:120]}`. `python -I -B brain/assay/assay.py check` lists them."
        return line
    path = (payload.get("tool_input") or {}).get("file_path")
    if event not in ("PreToolUse", "PostToolUse") or not path:
        return ""
    try:
        rel = pathlib.Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        return ""
    laws = laws_for(doc, rel)
    own = {k: n for k, n in (doc.get("native") or {}).get(rel, {}).items() if n >= 3 and k not in ("utf8", "no_conflict_markers")}
    if not laws and not own:
        return ""
    if event == "PreToolUse":
        said = []
        if own:
            said.append(f"Assay: through every version in git, {rel} " + "; ".join(f"{assay.native.stands(k)} ({n} versions)" for k, n in sorted(own.items(), key=lambda x: -x[1])[:6]) + ".")
        if laws:
            top = "; ".join(f"`{x['cmd'][:110]}` has answered {x['answer'][:60]} through {x['edits']} edits" for x in laws[:4])
            said.append(f"{len(laws)} commands that name {rel} have never changed their answer. Longest-held: {top}.")
        return respond(event, " ".join(said) + " After the edit, `python -I -B brain/assay/assay.py check` shows whether any of this changed.")
    fb = assay.file_breaks(root, doc, {rel}, None, 3)
    if fb:
        worst = fb[0]
        return respond(event, "Assay: after this edit, a law no longer holds: " + assay.native.say(*worst) + (f" ({len(fb) - 1} more such)" if len(fb) > 1 else "")
                              + ". Either the edit is a mistake or it changes the rule on purpose; this is a fact about the file, not a block.")
    if not laws:
        return ""
    assay.SH = assay.find_sh()
    broken = []
    for x in laws[:60]:
        st, rc, o = assay.run_cmd(x["cmd"], root)
        if assay.law_broken(x, st, o):
            broken.append((x, st, o))
    if not broken:
        return ""
    worst = max(broken, key=lambda b: b[0]["edits"])
    return respond(event, f"Assay: after this edit, {len(broken)} of {len(laws)} laws on {rel} give a different answer. Longest-held: `{worst[0]['cmd'][:140]}` "
                          f"answered {worst[0]['answer'][:80]} through {worst[0]['edits']} edits and now answers {worst[1]}: {assay.short(worst[2], 80)}. "
                          f"Either the edit is a mistake or it retires the law; this is a fact about the file, not a block.")


def main():
    try:
        reply = handle(json.loads(sys.stdin.read() or "{}"))
        if reply:
            print(reply)
    except Exception:          # noqa: BLE001  a hook must never break a session
        pass
    return 0


def selftest():
    import tempfile
    fails = []

    def ok(name, cond, got=""):
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  got: {got!r}"))
        if not cond:
            fails.append(name)
    with tempfile.TemporaryDirectory() as d:
        root, out = pathlib.Path(d) / "repo", pathlib.Path(d) / "out"
        root.mkdir()
        out.mkdir()
        (root / "f.txt").write_text("row 1\nrow 2\n", newline="\n")
        os.environ["ASSAY_REPO"], os.environ["ASSAY_OUT"] = str(root), str(out)
        pre = dict(hook_event_name="PreToolUse", tool_name="Edit", tool_input=dict(file_path=str(root / "f.txt")))
        ok("no laws.json: nothing to say", handle(pre) == "")
        law = dict(id="no-bad", kind="law", cmd="grep -c BAD f.txt", paths=["f.txt"], edits=7, oh=assay.h("OK", "0"), answer="OK: 0", live_ok=True)
        rat = dict(id="rows", kind="ratchet", cmd="wc -l f.txt", paths=["f.txt"], edits=5, floor=2, oh=assay.h("OK", "2 f.txt"), answer="never below 2", live_ok=True)
        bound = dict(id="bound", kind="law", cmd="grep -c row f.txt", paths=["f.txt"], edits=9, oh="never-true", answer="OK: 99", live_ok=False)
        (out / "laws.json").write_text(json.dumps(dict(at="2026-01-01T00:00:00", head="0" * 40, snapshots=5, laws=[bound, law, rat])), encoding="utf8")
        r = handle(pre)
        j = json.loads(r) if r else {}
        ctx = j.get("hookSpecificOutput", {}).get("additionalContext", "")
        ok("before an edit: the file's laws, as additionalContext for PreToolUse", j.get("hookSpecificOutput", {}).get("hookEventName") == "PreToolUse" and "2 commands that name f.txt have never changed their answer" in ctx and "grep -c BAD f.txt" in ctx, r)
        ok("a law that did not reproduce on this machine is never quoted", "grep -c row" not in ctx, ctx)
        ok("a file with no laws: nothing to say", handle(dict(pre, tool_input=dict(file_path=str(root / "other.txt")))) == "")
        ok("a file outside the repo: nothing to say", handle(dict(pre, tool_input=dict(file_path=str(pathlib.Path(d) / "x.txt")))) == "")
        post = dict(pre, hook_event_name="PostToolUse")
        ok("after an edit that breaks nothing: nothing to say", handle(post) == "")
        (root / "f.txt").write_text("row 1\nrow 2\nBAD\n", newline="\n")
        r = handle(post)
        ctx = json.loads(r)["hookSpecificOutput"]["additionalContext"] if r else ""
        ok("after an edit that breaks a law: says which, and what it answers now", "1 of 2 laws" in ctx and "grep -c BAD f.txt" in ctx and "through 7 edits" in ctx and "now answers OK: 1" in ctx, r)
        (root / "f.txt").write_text("row 1\n", newline="\n")
        r = handle(post)
        ok("after a truncation: the ratchet is the law that broke", "wc -l f.txt" in r and "1 of 2 laws" in r, r)
        ok("an unknown event: nothing to say", handle(dict(hook_event_name="Stop")) == "")
        import subprocess
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        (root / "log.jsonl").write_text('{"seq": 1}\n{"seq": 2}\n', newline="\n")
        for cmd in (["init", "-q"], ["add", "log.jsonl"], ["-c", "core.autocrlf=false", "commit", "-q", "-m", "one"]):
            subprocess.run(["git", *cmd], cwd=root, env=env, capture_output=True, check=True)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        (out / "laws.json").write_text(json.dumps(dict(at="2026-01-01T00:00:00", head=head, snapshots=5, laws=[], native={"log.jsonl": {"never_loses_a_line": 9, "append_only": 9, "utf8": 9}})), encoding="utf8")
        lg = dict(hook_event_name="PreToolUse", tool_name="Edit", tool_input=dict(file_path=str(root / "log.jsonl")))
        ctx = json.loads(handle(lg))["hookSpecificOutput"]["additionalContext"]
        ok("before editing a record: its own laws, in words, without the trivial ones", "has never lost a line (9 versions)" in ctx and "UTF-8" not in ctx, ctx)
        (root / "log.jsonl").write_text('{"seq": 1}\n{"seq": 2}\n{"seq": 3}\n', newline="\n")
        ok("after appending a row: nothing to say", handle(dict(lg, hook_event_name="PostToolUse")) == "")
        (root / "log.jsonl").write_text('{"seq": 2}\n', newline="\n")
        r = handle(dict(lg, hook_event_name="PostToolUse"))
        ok("after dropping a row: says the file lost a line it had never lost", "log.jsonl had never lost a line through 9 versions" in r and "1 earlier line(s) are gone" in r, r)
        import io
        old_in, old_out = sys.stdin, sys.stdout
        sys.stdin, sys.stdout = io.StringIO("this is not json"), io.StringIO()
        try:
            rc = main()
            said = sys.stdout.getvalue()
        finally:
            sys.stdin, sys.stdout = old_in, old_out
        ok("garbage on stdin: exit 0 and silence", rc == 0 and said == "", (rc, said))
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["selftest"] else main())
