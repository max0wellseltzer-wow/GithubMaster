"""skill_cue: point the session at steward, profile-first, already-done, hook-preflight, staged-secret-scan or
flaky-test-verdict, and at each installed plugin skill
(braid, sutra, indra, longrun...), at the moment each is needed. One line, once.

    UserPromptSubmit                python -S -B .claude/hooks/skill_cue.py prompt
    PostToolUse Bash                python -S -B .claude/hooks/skill_cue.py bash
    PreToolUse Edit|Write|MultiEdit python -S -B .claude/hooks/skill_cue.py edit
    python skill_cue.py --selftest

prompt  the owner's own words (not a relayed notification) about slowness or a hang -> profile-first; about red,
        failing or cancelled CI/checks, or a merge conflict -> steward; a flaky test, or one that passes on retry ->
        flaky-test-verdict.
        Also each plugin skill in PLUGINS whose words the prompt holds, when that plugin is installed in this
        Claude's home (~/.claude/plugins/.../<plugin>/skills/<skill>/SKILL.md; claude.ai syncs them there): one
        line naming it as `plugin:skill` to invoke with the Skill tool, so an installed plugin is used, not forgotten.
bash    a command that timed out -> profile-first; a merge or pull that left a CONFLICT -> steward; a git commit that
        made a commit -> staged-secret-scan (scan before the push, not after).
edit    the first edit of a file this session, when origin/<base> already holds commits on that file that this
        branch lacks -> already-done, naming them. Local refs only: no fetch, a few ms. The first edit of
        .claude/settings.json or a .claude/hooks/ file -> hook-preflight (2026-12-13: the three skills installed then).
Each cue is said once per session (per file for edit). It never blocks. The words are fixed lists, not a guess,
so a cue that fires wrong can be named and fixed in the selftest. Why: three skills made on 2026-12-04 from
work that went the slow way first (a thread pool before a profile, a fix made twice, a red check read by hand).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hookkit  # noqa: E402

SLOW = re.compile(r"\b(slow(er|ly)?|hangs?|hanging|hung|takes? (forever|ages|too long)|too long|speed (it |this )?up|"
                  r"timed? ?out|timeouts?)\b", re.I)
CI = re.compile(r"\b(ci|checks|check runs?|builds?|actions|workflows?|jobs?|pr|pull request)\b", re.I)   # "check" alone is a verb
RED = re.compile(r"\b(red|fail\w*|broken|cancel+ed|stuck|flak\w*)\b", re.I)
CONFLICT = re.compile(r"\bmerge conflicts?\b|\bconflicted\b", re.I)
FLAKY = re.compile(r"\bflak(y|iness)\b|\bpass(es|ed)? on (a )?(retry|re-?run)\b|\bintermittent(ly)? fail", re.I)
COMMITTED = re.compile(r"^\[[^\]\n]+ [0-9a-f]{7,}\]", re.M)       # git's "[branch abc1234] subject" line
SKILLS = Path(".claude/skills")
LINES = {
    "profile-first": "profile-first: this is about something slow. Profile before parallelizing, caching or raising a "
                     "timeout: `python .claude/skills/profile-first/hot.py -- SCRIPT` (or `--import MOD`); "
                     "steps in .claude/skills/profile-first/SKILL.md.",
    "steward": "steward: this is about a PR's checks or a conflict. `python .claude/skills/steward/ci_triage.py "
               "OWNER/REPO#N` sorts each non-green check with its next step; conventions in .claude/skills/steward/SKILL.md.",
    "flaky-test-verdict": "flaky-test-verdict: a test that passes on retry is not settled by one pass. Run it N times with "
                          "a count and decide by the rate; steps in .claude/skills/flaky-test-verdict/SKILL.md.",
    "staged-secret-scan": "staged-secret-scan: before pushing, scan what will leave: `python .claude/skills/staged-secret-scan/"
                          "staged_scan.py --repo . --range origin/master..HEAD` (findings printed masked).",
    "hook-preflight": "hook-preflight: this edit changes a hook. Before it goes live: `python .claude/skills/hook-preflight/"
                      "hook_preflight.py .claude/settings.json` (add --cases for the events it must block with exit 2).",
}
STATE = "skill_cue.json"
# Installed plugin skills (claude.ai syncs them to ~/.claude/plugins/synced/<id>/<plugin>/skills/<skill>/).
# Key -> (plugin, skill, words). The words come from each SKILL.md's own "Use when" line (Max, 2026-12-13: use the
# plugins we have). cowork-plugin-management is left out: it needs the Cowork app; here pluginGHM.py builds plugins.
PLUGINS = {
    "braid": ("braid", "braid", re.compile(r"\bbraid\b|^\s*(tldr|where bound|shrink)\b", re.I | re.M)),
    "receipt-cage": ("receipt-cage", "receipt-cage", re.compile(r"receipt[- ]cage|\breceipts?\b", re.I)),
    "sutra-glyph": ("sutra-glyph", "sutra-glyph", re.compile(
        r"sutra[- ]?glyph|as an? (image|picture|chart) to save|"
        r"paste (in )?(a |this |the )?(long|huge|big|whole) (doc\w*|log|table|dataset|register)", re.I)),
    "sutra": ("sutra", "sutra", re.compile(
        r"\bsutra\b(?![- ]?glyph)|save (tokens|usage)|fewer tokens|token[- ]lean|(stop sutra|normal mode)", re.I)),
    "longrun": ("longrun", "longrun", re.compile(
        r"save (tokens|usage)|usage limits?|(near|hit|hitting) (the |my )?limits?|long (session|run)|"
        r"context (is )?(full|filling)|start (a )?fresh (chat|session)|\blongrun\b", re.I)),
    "indra-corpus": ("indra-corpus", "indra-corpus", re.compile(
        r"indra[- ]corpus|too (big|large|long) for (the )?(context|chat)|chat exports?|hundreds of (pages|papers|notes)",
        re.I)),
    "indra": ("indra", "indra", re.compile(
        r"\bindra\b(?![- ]corpus)|remember this|handoff notes?|(save|update|compress|reorganiz\w*) (the |my |our )?"
        r"(memory|memories|claude\.md|project notes)|carry (the )?context", re.I)),
    "ops-lean": ("ops-lean", "ops-lean", re.compile(r"\bOPS\b|\bops-lean\b|\bhandbrief\b|\bseal (it|this|the)\b")),
    "deck-hold-andon": ("deck-hold-andon", "deck-hold-andon", re.compile(
        r"\bandon\b|stop the line|\bquarantine\b|\bquorum\b|circuit breaker|protect (these|those|the|my) files", re.I)),
    "gentle-self": ("gentle-self", "gentle-self", re.compile(
        r"\buseless\b|you('re| are) (failing|terrible|awful|bad at|stupid|an idiot)|same mistake|"
        r"you keep (making|doing|repeating|breaking)|(again|another) (mistake|error)|how do you feel|your (own )?feelings",
        re.I)),
}


def plugin_homes() -> list:
    """Where this Claude keeps its plugins: CLAUDE_CONFIG_DIR, else ~/.claude (Windows: %USERPROFILE%\\.claude)."""
    import os
    base = os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
    return [Path(base) / "plugins"]


def installed(plugin: str, skill: str, homes=None) -> bool:
    """The plugin's SKILL.md is on disk: synced (plugins/synced/<id>/<plugin>/...) or a marketplace copy
    (plugins/cache/<market>/<plugin>/<version>/...). Two fixed globs, no walk: a few ms."""
    for home in plugin_homes() if homes is None else homes:
        for pattern in (f"*/*/{plugin}/skills/{skill}/SKILL.md", f"cache/*/{plugin}/*/skills/{skill}/SKILL.md"):
            if next(home.glob(pattern), None) is not None:
                return True
    return False


def plugins_from_prompt(text: str) -> list:
    return [key for key, (_, _, words) in PLUGINS.items() if words.search(text)]


def plugin_line(key: str) -> str:
    plugin, skill, _ = PLUGINS[key]
    return (f"{plugin}:{skill} (an installed plugin) fits this prompt: invoke it with the Skill tool "
            f"(skill \"{plugin}:{skill}\") and follow it, before answering.")


def said(top, session: str, key: str) -> bool:
    """True if this cue was already given in this session; marks it given otherwise."""
    state = hookkit.load(top, STATE)
    seen = state.get(session) or []
    if key in seen:
        return True
    state = {session: seen + [key]}           # only the running session is kept: the file stays small
    hookkit.save(top, STATE, state)
    return False


def from_prompt(text: str) -> list:
    out = []
    if SLOW.search(text):
        out.append("profile-first")
    if CONFLICT.search(text) or (CI.search(text) and RED.search(text)):
        out.append("steward")
    if FLAKY.search(text):
        out.append("flaky-test-verdict")
    return out


def from_bash(command: str, output: str) -> list:
    out = []
    if re.search(r"\btimed out\b|Command timed out|TimeoutExpired", output):
        out.append("profile-first")
    if re.search(r"\bgit (merge|pull|rebase|cherry-pick)\b", command) and "CONFLICT" in output:
        out.append("steward")
    if re.search(r"\bgit (-C \S+ )?commit\b", command) and COMMITTED.search(output):
        out.append("staged-secret-scan")
    return out


def base_ref(top) -> str:
    head = hookkit.git(top, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD").strip()
    for ref in (head, "origin/master", "origin/main"):   # origin/HEAD can name a branch that is not there
        if ref and hookkit.git(top, "rev-parse", "-q", "--verify", ref + "^{commit}").strip():
            return ref
    return ""


def ahead_on(top, path: str) -> list:
    ref = base_ref(top)
    if not ref or not path:
        return []
    log = hookkit.git(top, "log", "--format=%h %s", "-5", f"HEAD..{ref}", "--", path)
    return [line[:90] for line in log.splitlines() if line]


def reply(ev: dict, mode: str):
    top = hookkit.root(ev)
    session = str(ev.get("session_id") or "none")
    if mode == "prompt":
        keys = from_prompt(hookkit.from_person(hookkit.prompt(ev)))
        name = "UserPromptSubmit"
    elif mode == "bash":
        resp = ev.get("tool_response")
        text = resp if isinstance(resp, str) else " ".join(str(v) for v in (resp or {}).values()) if isinstance(resp, dict) else ""
        keys = from_bash(str((ev.get("tool_input") or {}).get("command") or ""), text)
        name = "PostToolUse"
    elif mode == "edit":
        raw = str((ev.get("tool_input") or {}).get("file_path") or "")
        try:
            rel = Path(raw).resolve().relative_to(Path(top).resolve()).as_posix()
        except (ValueError, OSError):
            return None
        if rel in ("", ".") or (Path(top) / rel).is_dir():     # an edit names a file; a folder would log the whole repo
            return None
        cue = []
        if (rel == ".claude/settings.json" or rel.startswith(".claude/hooks/")) and \
                (Path(top) / SKILLS / "hook-preflight" / "SKILL.md").is_file() and not said(top, session, "hook-preflight"):
            cue.append(LINES["hook-preflight"])
        if said(top, session, "edit:" + rel):
            return hookkit.context("PreToolUse", "\n".join(cue)) if cue else None
        hits = ahead_on(top, rel)
        if not hits:
            return hookkit.context("PreToolUse", "\n".join(cue)) if cue else None
        return hookkit.context("PreToolUse", "".join(line + "\n" for line in cue) + f"already-done: {base_ref(top)} has {len(hits)} commit(s) on {rel} that this "
                               "branch lacks: " + "; ".join(hits) + ". Read them before editing; if one is the same fix, "
                               "take it instead (`python .claude/skills/already-done/already.py " + rel + "`).")
    else:
        return None
    keys = [k for k in keys if (Path(top) / SKILLS / k / "SKILL.md").is_file() and not said(top, session, k)]
    lines = [LINES[k] for k in keys]
    if mode == "prompt":
        for key in plugins_from_prompt(hookkit.prompt(ev)):
            plugin, skill, _ = PLUGINS[key]
            if installed(plugin, skill) and not said(top, session, "plugin:" + key):
                lines.append(plugin_line(key))
    return hookkit.context(name, "\n".join(lines)) if lines else None


def selftest() -> int:
    import os
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    bad = []
    cases = [("why is the gate so slow", ["profile-first"]), ("the commit hangs at the gate", ["profile-first"]),
             ("CI is red on my PR", ["steward"]), ("the macOS checks got cancelled", ["steward"]),
             ("fix the merge conflict", ["steward"]), ("this takes forever and the build fails", ["profile-first", "steward"]),
             ("the parser test is flaky", ["flaky-test-verdict"]), ("it passes on retry, no idea why", ["flaky-test-verdict"]),
             ("write the handoff note", []), ("check the docs for red herrings", []), ("make it faster to read", []), ("", [])]
    for text, want in cases:
        if from_prompt(text) != want:
            bad.append(f"prompt {text!r}: {from_prompt(text)} != {want}")
    plugin_cases = [("say it in BRAID", ["braid"]), ("prove it with receipts", ["receipt-cage"]),
                    ("sutra mode please", ["sutra"]), ("/sutra glyph this log", ["sutra-glyph"]),
                    ("we are near the usage limit, save tokens", ["sutra", "longrun"]),
                    ("remember this for next time", ["indra"]), ("these chat exports are too big for the context",
                                                                 ["indra-corpus"]),
                    ("OPS: seal it", ["ops-lean"]), ("pull the andon, stop the line", ["deck-hold-andon"]),
                    ("you are useless, same mistake again", ["gentle-self"]),
                    ("fix the gate test", []), ("the ops team", []), ("embroidered braid?", ["braid"]),
                    ("indra-corpus over my notes", ["indra-corpus"]), ("", [])]
    for text, want in plugin_cases:
        if plugins_from_prompt(text) != want:
            bad.append(f"plugin {text!r}: {plugins_from_prompt(text)} != {want}")
    import tempfile as _tf
    with _tf.TemporaryDirectory() as t:
        home = Path(t)
        if installed("braid", "braid", [home]):
            bad.append("installed() saw a plugin in an empty home")
        (home / "synced" / "org_acct" / "braid" / "skills" / "braid").mkdir(parents=True)
        (home / "synced" / "org_acct" / "braid" / "skills" / "braid" / "SKILL.md").write_text("x")
        (home / "cache" / "mkt" / "sutra" / "1.0" / "skills" / "sutra").mkdir(parents=True)
        (home / "cache" / "mkt" / "sutra" / "1.0" / "skills" / "sutra" / "SKILL.md").write_text("x")
        if not (installed("braid", "braid", [home]) and installed("sutra", "sutra", [home])):
            bad.append("installed() missed a synced or cached plugin")
        if installed("indra", "indra", [home]):
            bad.append("installed() saw a plugin that is not there")
    if "braid:braid" not in plugin_line("braid"):
        bad.append("plugin line does not name plugin:skill")
    if from_bash("python long.py", "Command timed out after 2m 0s") != ["profile-first"]:
        bad.append("bash timeout missed")
    if from_bash("git merge origin/master", "CONFLICT (content): Merge conflict in a.py") != ["steward"]:
        bad.append("bash conflict missed")
    if from_bash("grep CONFLICT notes.md", "CONFLICT") != []:
        bad.append("a grep for the word fired")
    if from_bash("git commit -m x", "[master 1a2b3c4] x\n 1 file changed") != ["staged-secret-scan"]:
        bad.append("commit cue missed")
    if from_bash("git commit -m x", "nothing to commit, working tree clean") != []:
        bad.append("commit cue fired on nothing committed")
    # edit: a real repo whose origin/master holds a commit on a.py that HEAD lacks
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        run = lambda *a, cwd: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],  # noqa: E731
                                             cwd=cwd, capture_output=True, check=True)
        origin, mine, other = t / "o.git", t / "mine", t / "other"
        run("init", "-q", "--bare", "-b", "master", str(origin), cwd=t)
        run("clone", "-q", str(origin), str(mine), cwd=t)
        (mine / "a.py").write_text("1\n")
        (mine / "b.py").write_text("1\n")
        run("add", ".", cwd=mine)
        run("commit", "-qm", "start", cwd=mine)
        run("push", "-q", "origin", "HEAD:master", cwd=mine)
        run("clone", "-q", str(origin), str(other), cwd=t)
        (other / "a.py").write_text("2\n")
        run("commit", "-qam", "fix a.py --help", cwd=other)
        run("push", "-q", "origin", "HEAD:master", cwd=other)
        run("fetch", "-q", "origin", cwd=mine)
        ev = lambda f: {"cwd": str(mine), "session_id": "s", "tool_input": {"file_path": str(mine / f)}}  # noqa: E731
        import os
        held = os.environ.pop("CLAUDE_PROJECT_DIR", None)
        try:
            first = reply(ev("a.py"), "edit")
            again = reply(ev("a.py"), "edit")
            other_file = reply(ev("b.py"), "edit")
            folder = reply(ev(""), "edit")
            (mine / ".claude" / "skills" / "hook-preflight").mkdir(parents=True)
            (mine / ".claude" / "skills" / "hook-preflight" / "SKILL.md").write_text("x\n")
            (mine / ".claude" / "settings.json").write_text("{}\n")
            hook_cue = str(reply(ev(".claude/settings.json"), "edit"))
            hook_again = reply(ev(".claude/settings.json"), "edit")
        finally:
            if held is not None:
                os.environ["CLAUDE_PROJECT_DIR"] = held
        text = str(first)
        if "fix a.py --help" not in text:
            seen = {"base": base_ref(mine), "head": hookkit.git(mine, "rev-parse", "--abbrev-ref", "HEAD").strip(),
                    "refs": hookkit.git(mine, "for-each-ref", "--format=%(refname) %(symref)").split("\n"),
                    "log": hookkit.git(mine, "log", "--oneline", "HEAD..origin/master", "--", "a.py").strip(),
                    "git": hookkit.git(mine, "--version").strip()}
            bad.append(f"edit cue missed the base commit: {text[:200]} | {seen}")
        if again is not None:
            bad.append("edit cue fired twice for one file")
        if folder is not None:
            bad.append("edit cue fired on the repo folder itself")
        if other_file is not None:
            bad.append("edit cue fired on a file nobody changed")
        if "hook-preflight" not in hook_cue or hook_again is not None:
            bad.append(f"hook-preflight cue: first {hook_cue[:120]!r}, again {hook_again!r}")
    return hookkit.report("SKILL_CUE", bad)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    hookkit.run(lambda ev: reply(ev, mode))
