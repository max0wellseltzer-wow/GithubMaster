"""skill_cue: point the session at steward, profile-first, already-done, hook-preflight, staged-secret-scan or
flaky-test-verdict, and at each installed plugin skill
(braid, sutra, indra, longrun...), at the moment each is needed. One line, once.

    UserPromptSubmit                python -S -B .claude/hooks/skill_cue.py prompt
    PostToolUse Bash                python -S -B .claude/hooks/skill_cue.py bash
    PreToolUse Edit|Write|MultiEdit python -S -B .claude/hooks/skill_cue.py edit
    python skill_cue.py --selftest
    python skill_cue.py --plugins        each installed plugin skill: cued on fixed words, on its own words, or left out
    python skill_cue.py --hidden         each HIDDEN skill and whether settings hides it; exit 1 on drift
    python skill_cue.py --audit [JSONL]  in past transcripts (default: every one under ~/.claude/projects), each cue
                                         given and whether the session then used that skill before the next prompt

prompt  the owner's own words (not a relayed notification) about slowness or a hang -> profile-first; about red,
        failing or cancelled CI/checks, or a merge conflict -> steward; a flaky test, or one that passes on retry ->
        flaky-test-verdict. Each skill in HIDDEN (taken out of the start listing by skillOverrides) whose words the
        prompt holds -> its short summary and the path of its SKILL.md: 0 bytes at start, one line when it fits.
        Plugin skills are no longer cued at a prompt (cut 2026-12-18, Max: rules to the bone): `--audit` found 0 of
        the cued plugin skills used, and a cloud session often has no Skill tool to invoke them. `cued()` and
        `--plugins` still say which would fit. A lasting preference in Max's words (never/always outside a question,
        from now on, ever again, kept in mind, without me asking) -> save it once as a memory note (taste, once a
        session; measured on 389 of his prompts: 6 hits, all real preferences).
bash    a command that timed out (the harness's "Command timed out" or a TimeoutExpired traceback line; not
        source that names them) -> profile-first; a merge or pull that left a CONFLICT -> steward; a git commit that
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
# A timeout that happened, not one named: Claude Code's own line, a traceback's last line, curl's. Output that
# prints source code (sed, grep, cat of a .py) names TimeoutExpired and "timed out" without anything timing out.
TIMED_OUT = re.compile(r"^(Command timed out after|[\w.]*TimeoutExpired: |curl: \(28\) |.*\bOperation timed out after \d)", re.M)
FLAKY = re.compile(r"\bflak(y|iness)\b|\bpass(es|ed)? on (a )?(retry|re-?run)\b|\bintermittent(ly)? fail", re.I)
COMMITTED = re.compile(r"^\[[^\]\n]+ [0-9a-f]{7,}\]", re.M)       # git's "[branch abc1234] subject" line
SKILLS = Path(".claude/skills")
LINES = {
    "profile-first": "profile-first: this is about something slow. Profile before parallelizing, caching or raising a "
                     "timeout: `python .claude/skills/profile-first/hot.py -- SCRIPT` (or `--import MOD`); "
                     "steps in .claude/skills/profile-first/SKILL.md.",
    "steward": "steward: this is about a PR's checks or a conflict. No GitHub Actions: green is the local gate "
               "(`python -B workshop/bench/verifyGHM.py` in GithubMaster); `python .claude/skills/steward/ci_triage.py "
               "OWNER/REPO#N` sorts any other check; conventions in .claude/skills/steward/SKILL.md.",
    "flaky-test-verdict": "flaky-test-verdict: a test that passes on retry is not settled by one pass. Run it N times with "
                          "a count and decide by the rate; steps in .claude/skills/flaky-test-verdict/SKILL.md.",
    "staged-secret-scan": "staged-secret-scan: before pushing, scan what will leave: `python .claude/skills/staged-secret-scan/"
                          "staged_scan.py --repo . --range origin/master..HEAD` (findings printed masked).",
    "hook-preflight": "hook-preflight: this edit changes a hook. Before it goes live: `python .claude/skills/hook-preflight/"
                      "hook_preflight.py .claude/settings.json` (add --cases for the events it must block with exit 2).",
}
# Skills hidden from the start listing (settings.json skillOverrides "user-invocable-only", Max 2026-12-14): their
# descriptions are byte copies of the brain repo's skill-library and cost 6 KB at every start. Here each is a short
# summary instead, said only when the prompt's words fit. The Skill tool cannot start a hidden skill, so the line
# says to read its SKILL.md. Key -> (words, summary).
HIDDEN = {
    "brittle-test-audit": (r"\bbrittle\b|over-?(specified|fitted)|harmless refactor|implementation details",
                           "find tests that break on changes that should not matter (reordered defs, renamed locals, "
                           "hash seed, TZ, cwd): `python .claude/skills/brittle-test-audit/brittle_audit.py`"),
    "token-usage-guide": (r"(switch\w*|chang\w*|mov\w*) (to |the )?(model|haiku|sonnet|opus)|cheaper model|lower(ing)? "
                          r"(the )?effort|\b(clear|compact)\w*\b.{0,40}\b(worth|save|saves|cost|waste)",
                          "price a model switch, /clear, /compact or a cheaper subagent against staying put: WORTH IT, "
                          "BREAK-EVEN or WASTEFUL (`python .claude/skills/token-usage-guide/token_usage_guide.py`)"),
    "semgrep": (r"\bsemgrep\b|static analysis|\bsast\b|(security|vulnerabilit\w*) (scan|audit)",
                "a Semgrep security scan: pick rulesets, get approval, run, merge to SARIF"),
    "agentic-actions-auditor": (r"claude-code-action|(audit|review|secur\w*|prompt injection).{0,40}(workflows?|github "
                                r"actions?)\b|\b(workflows?|github actions?).{0,40}(audit|secur\w*|prompt injection)",
                                "audit GitHub Actions workflows that run AI agents for attacker input reaching the agent"),
    "python-performance-optimization": (r"\boptimi[sz](e|ing)\b|\bbottlenecks?\b|cprofile|memory (leak|use|usage)",
                                        "profile and speed up Python (cProfile, memory profilers); profile-first first"),
    "python-testing-patterns": (r"\bpytest\b|\bmock(s|ing)?\b|\b(write|writing|add|adding) (\w+ )?tests?\b",
                                "pytest patterns: fixtures, parametrize, mocking, test layout"),
    "changelog-automation": (r"\bchangelogs?\b|release notes|conventional commits?",
                             "changelogs and release notes from commits in Keep a Changelog form"),
    "agent-md-refactor": (r"(refactor|split|trim|shrink|slim|bloat\w*).{0,40}(claude|agents)\.md|(claude|agents)\.md"
                          r".{0,40}(bloat\w*|too (long|big)|refactor|split)",
                          "split a bloated CLAUDE.md or AGENTS.md into linked pages (progressive disclosure)"),
    "crafting-effective-readmes": (r"\b(write|writing|improve|rewrite|draft|craft\w*|new)\b.{0,20}\breadmes?\b",
                                   "README templates and checklists matched to the audience"),
    "staged-secret-scan": (r"\bsecrets?\b.{0,30}\b(scan|leak\w*|commit\w*|push\w*)|leak\w* (an? )?(key|token|secret)", ""),
    "hook-preflight": (r"\b(test|check|preflight|dry-run)\b.{0,20}\bhooks?\b|\bhooks?\b.{0,30}\b(break|broke|fail\w*|silent)", ""),
}
for _key, (_, _summary) in HIDDEN.items():
    if _summary:
        LINES[_key] = (f"{_key} (hidden from the skill listing) fits this: {_summary}. Read and follow "
                       f".claude/skills/{_key}/SKILL.md; the Skill tool cannot start it.")
HIDDEN_WORDS = {key: re.compile(words, re.I) for key, (words, _) in HIDDEN.items()}
# Text the HIDDEN words skip: fenced and inline code, and a double-quoted run of 40+ characters (a pasted command).
# 2026-12-14: a permission grant quoting a whole command that listed 11 skill names cued 5 of them.
# The skill library lives in the brain repo, not here; it was a CLAUDE.md block every session paid for (Max, 2026-12-16).
LIBRARY = re.compile(r"\bskill[- ]librar(y|ies)\b|\blibrarian\b", re.I)
LIBRARY_LINE = ("skill library: `skill-library/` in the brain repo (cloud /home/user/brain, else attach max0wellseltzer-wow/brain;"
                " PC C:\\brain). Find one: `python3 <brain>/skill-library/librarian/find.py WORDS` (`--name NAME` for an exact"
                " name), then read and follow the SKILL.md it prints. Never read the folder whole.")
# A lasting preference in Max's own words ("from now on", "never assume", "I hate", "keep that in mind", "do it
# without me asking"): ported from GHM Jr's taste capture (2026-12-23), where noticing taste unasked and saving it once
# took its eval from 0.00 to 0.67-1.00. Said once per session; the note outlives the session, the prompt does not.
TASTE = re.compile(r"\bfrom now on\b|\bgoing forward\b|\bever (\w+ )?again\b|\bI (hate|prefer)\b"
                   r"|\b(never|always)\b(?! mind)(?![^.!\n]*\?)|\bke(e|)pt? (that|this|it) in mind\b"
                   r"|\bwith ?out me (asking|having to)\b|\bdo not make claude\b|\bmindset\b", re.I)
TASTE_LINE = ("taste: this reads as a lasting preference. If it holds beyond this task and memory has no note of it "
              "(`python .claude/hooks/memory.py search WORDS`), save it once in Max's words: "
              "`python .claude/hooks/memory.py add decisions \"Max pref: <his words>\"`.")
QUOTED = re.compile(r"```.*?```|`[^`\n]*`|\"[^\"]{40,}\"", re.S)
LIST_OF = 3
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


LEFT_OUT = {"cowork-plugin-management": "needs the Cowork desktop app; here loadout/plugins/pluginGHM.py builds plugins"}


def found(homes=None) -> dict:
    """Every plugin skill on disk, {(plugin, skill): SKILL.md}: synced (plugins/synced/<id>/<plugin>/...) or a
    marketplace copy (plugins/cache/<market>/<plugin>/<version>/...). Two fixed globs, no walk: a few ms."""
    out = {}
    for home in plugin_homes() if homes is None else homes:
        for pattern, at in (("*/*/*/skills/*/SKILL.md", -4), ("cache/*/*/*/skills/*/SKILL.md", -5)):
            for path in home.glob(pattern):
                out.setdefault((path.parts[at], path.parts[-2]), path)
    return out


def installed(plugin: str, skill: str, homes=None) -> bool:
    return (plugin, skill) in found(homes)


def description(path) -> str:
    """The description line of a SKILL.md's front matter ('' when it has none)."""
    try:
        head = Path(path).read_text(encoding="utf-8", errors="replace")[:4000]
    except OSError:
        return ""
    m = re.search(r"^description:\s*(.+)$", head, re.M)
    return m.group(1).strip().strip("'\"") if m else ""


def auto_words(skill: str, text: str, plugin: str = ""):
    """Words for a plugin skill nobody wrote a PLUGINS line for: `/name` and `plugin:name` always; the bare name
    (hyphen or space) only when it has a hyphen or is the plugin's own name, since a one-word skill can be an
    everyday word (caveman's explain, status, steps, migration fired on most prompts, 2026-12-13); and each quoted
    phrase of its description of 2 to 6 words (a SKILL.md quotes what a user says: "sutra mode", "remember this")."""
    parts = [r"(?<!/)/" + re.escape(skill)]
    if plugin:
        parts.append(re.escape(f"{plugin}:{skill}"))
    if "-" in skill or skill == plugin:
        parts.append(re.escape(skill).replace(r"\-", "[- ]?"))
    for phrase in re.findall(r'\\?"([^"\\]{3,60})\\?"', text):
        words = phrase.strip(" ./").split()
        if 2 <= len(words) <= 6:
            parts.append(r"\s+".join(re.escape(w) for w in words))
    # a name ends where no word, hyphen or colon goes on: /caveman is not /caveman-stats, tidy-desk not tidy-desk:status
    return re.compile(r"(?:" + "|".join(r"(?<![\w:-])" + x + r"(?![\w:-])" for x in parts) + ")", re.I)


def catalog(homes=None) -> dict:
    """{key: (plugin, skill, words or None, how)} for every installed plugin skill; how is fixed, auto or left out."""
    out = {}
    fixed = {(p, s): (k, w) for k, (p, s, w) in PLUGINS.items()}
    for (plugin, skill), path in sorted(found(homes).items()):
        key = f"{plugin}:{skill}"
        if plugin in LEFT_OUT:
            out[key] = (plugin, skill, None, "left out: " + LEFT_OUT[plugin])
        elif (plugin, skill) in fixed:
            out[key] = (plugin, skill, fixed[(plugin, skill)][1], "fixed words (PLUGINS)")
        else:
            words = auto_words(skill, description(path), plugin)
            out[key] = (plugin, skill, words, "own words: /" + skill + ", " + key +
                        (", " + skill if "-" in skill or skill == plugin else "") + " and its quoted phrases")
    return out


def plugins_from_prompt(text: str) -> list:
    return [key for key, (_, _, words) in PLUGINS.items() if words.search(text)]


def cued(text: str, homes=None) -> list:
    """The installed plugin skills this prompt fits, as plugin:skill."""
    return [key for key, (_, _, words, _) in catalog(homes).items() if words is not None and words.search(text)]


def plugin_line(key: str) -> str:
    if key in PLUGINS:
        plugin, skill, _ = PLUGINS[key]
        key = f"{plugin}:{skill}"
    return (f"{key} (an installed plugin) fits this prompt: invoke it with the Skill tool "
            f"(skill \"{key}\") and follow it, before answering.")


CUE = re.compile(r"^(" + "|".join(map(re.escape, ["already-done", *LINES])) + r")(?: \(hidden from the skill listing\) fits this)?: |^(\S+:\S+) \(an installed plugin\) fits", re.M)


def audit(paths) -> dict:
    """{skill: [cued, used]} over transcripts: a cue (hook context naming a skill) counts as used when, before the
    next prompt of a person, the session called the Skill tool with it or ran a file under .claude/skills/<it>/."""
    import json
    tally = {}
    for path in paths:
        open_cues = set()
        try:
            lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            kind = d.get("type")
            if kind == "attachment":
                content = (d.get("attachment") or {}).get("content") or ""
                # hook context comes as a list of strings: str() of it hid every cue but the first (2026-12-14)
                content = "\n".join(map(str, content)) if isinstance(content, list) else str(content)
                for m in CUE.finditer(content):
                    key = m.group(1) or m.group(2)
                    tally.setdefault(key, [0, 0])[0] += 1
                    open_cues.add(key)
            elif kind == "user" and isinstance((d.get("message") or {}).get("content"), str):
                open_cues = set()                       # a new prompt from a person: earlier cues went unused
            elif kind == "assistant" and open_cues:
                for block in (d.get("message") or {}).get("content") or []:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    ask = block.get("input") or {}
                    said_ = json.dumps(ask)
                    for key in list(open_cues):
                        short = key.split(":")[-1]
                        if (block.get("name") == "Skill" and ask.get("skill") in (key, short)) or \
                                f".claude/skills/{short}/" in said_:
                            tally[key][1] += 1
                            open_cues.discard(key)
    return tally


def hidden_report(top) -> tuple[list, list]:
    """(one line per HIDDEN skill, drift lines). Drift: a HIDDEN skill with no SKILL.md here, one still in the start
    listing (not user-invocable-only in .claude/settings.json), or a project skill hidden there with no cue, which
    nothing would ever point a session at."""
    import json
    try:
        overrides = json.loads((Path(top) / ".claude" / "settings.json").read_text(encoding="utf-8")).get("skillOverrides") or {}
    except (OSError, ValueError, AttributeError):
        overrides = {}
    rows, drift = [], []
    for key, (words, summary) in HIDDEN.items():
        here = (Path(top) / SKILLS / key / "SKILL.md").is_file()
        shelved = overrides.get(key) == "user-invocable-only"
        rows.append(f"{key:34} {'hidden' if shelved else 'LISTED':7} {'' if here else 'MISSING '}{(summary or LINES.get(key, ''))[:70]}")
        if not here:
            drift.append(f"{key}: cued but .claude/skills/{key}/SKILL.md is not here")
        if not shelved:
            drift.append(f"{key}: cued as hidden but still in the start listing (skillOverrides)")
    for name, how in sorted(overrides.items()):
        if how == "user-invocable-only" and ":" not in name and (Path(top) / SKILLS / name / "SKILL.md").is_file() \
                and name not in HIDDEN and name not in LINES:
            drift.append(f"{name}: hidden from the listing and no cue names it")
    return rows, drift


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
    said_ = QUOTED.sub(" ", text)          # a command or path quoted in the prompt names a skill, it does not ask for one
    hidden = [key for key, words in HIDDEN_WORDS.items() if words.search(said_) and key not in out]
    return out + (hidden if len(hidden) < LIST_OF else [])   # three or more at once: a pasted list, not a need


def from_bash(command: str, output: str) -> list:
    out = []
    # a line that IS the timeout (TIMED_OUT: Claude Code's own line, a traceback's last line), not a line that mentions
    # one, and not the output of a command that only reads text: a grep of this very file fired it (2026-12-18, twice)
    if TIMED_OUT.search(output) and \
            not re.match(r"\s*(cd \S+ && )?(grep|rg|sed|cat|head|tail|find|git (log|show|diff|grep))\b", command):
        out.append("profile-first")
    # the git command runs (at the start of the line or after && ; |), not a script that quotes one (2026-12-18)
    if re.search(r"(?:^|&&|;|\|)\s*git (?:-C \S+ )?(merge|pull|rebase|cherry-pick)\b", command, re.M) and \
            re.search(r"(?m)^CONFLICT \(", output):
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
        keys = from_prompt(hookkit.asked(ev))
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
        if LIBRARY.search(hookkit.asked(ev)) and not said(top, session, "skill-library"):
            lines.append(LIBRARY_LINE)
        if TASTE.search(QUOTED.sub("", hookkit.asked(ev))) and not said(top, session, "taste"):
            lines.append(TASTE_LINE)
    return hookkit.context(name, "\n".join(lines)) if lines else None


def selftest() -> int:
    import os
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    bad = []
    cases = [("why is the gate so slow", ["profile-first"]), ("the commit hangs at the gate", ["profile-first"]),
             ("CI is red on my PR", ["steward"]), ("the macOS checks got cancelled", ["steward"]),
             ("fix the merge conflict", ["steward"]), ("this takes forever and the build fails", ["profile-first", "steward"]),
             ("the parser test is flaky", ["flaky-test-verdict"]), ("it passes on retry, no idea why", ["flaky-test-verdict"]),
             ("write the handoff note", []), ("check the docs for red herrings", []), ("make it faster to read", []), ("", []),
             ("run semgrep over loadout", ["semgrep"]), ("are these tests brittle?", ["brittle-test-audit"]),
             ("audit the GitHub Actions workflows for prompt injection", ["agentic-actions-auditor"]),
             ("write pytest fixtures for it", ["python-testing-patterns"]), ("update the changelog", ["changelog-automation"]),
             ("optimize the bottleneck", ["python-performance-optimization"]), ("CLAUDE.md is bloated, trim CLAUDE.md", ["agent-md-refactor"]),
             ("write a README for the kit", ["crafting-effective-readmes"]), ("is it worth switching to haiku", ["token-usage-guide"]),
             ("did I leak a token?", ["staged-secret-scan"]), ("read the README first", []), ("the test fixture", []),
             ("run `python .claude/skills/semgrep/run.py` again", []), ('Permission granted for this exact command: "python3 - '
              'names=brittle-test-audit semgrep changelog-automation"', []),
             ("skills: semgrep, brittle-test-audit, changelog-automation", []),
             ("run semgrep and update the changelog", ["semgrep", "changelog-automation"])]
    for key in HIDDEN:
        if not CUE.search(LINES[key]) or CUE.search(LINES[key]).group(1) != key:
            bad.append(f"audit would not see the cue for hidden skill {key}")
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
    for text, want in [("/skill library find me a parser skill", True), ("ask the librarian", True), ("fix the library import", False)]:
        if bool(LIBRARY.search(text)) != want:
            bad.append(f"library cue {text!r}: {not want}")
    for text, want in [("from now on test before you claim anything", True), ("never assume, ask me first", True),
                       ("I hate long replies", True), ("keep that in mind for everything we build", True),
                       ("make sure GHM's defaults include this step and do it without me asking", True),
                       ("make sure it does it with out me asking thanks", True),
                       ("prevent such nonsense from EVER occurring again", True),
                       ("make the button red", False), ("do I have to allow it every time??", False), ("does it always fail on CI?", False),
                       ("never mind, run the tests", False), ("`always` is a keyword here", False)]:
        if bool(TASTE.search(QUOTED.sub("", text))) != want:
            bad.append(f"taste cue {text!r}: {not want}")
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
        # a plugin installed later, with no PLUGINS line: cued on its own quoted words; cowork never
        new = home / "synced" / "org_acct" / "tidy-desk" / "skills" / "tidy-desk"
        new.mkdir(parents=True)
        (new / "SKILL.md").write_text('---\nname: tidy-desk\ndescription: "Use for /tidy-desk or when the user says '
                                      '\\"clean my desktop\\" or \\"sort my files\\"."\n---\n')
        (home / "synced" / "org_acct" / "tidy-desk" / "skills" / "status").mkdir(parents=True)
        (home / "synced" / "org_acct" / "tidy-desk" / "skills" / "status" / "SKILL.md").write_text("---\nname: status\n---\n")
        cw = home / "synced" / "org_acct" / "cowork-plugin-management" / "skills" / "create-cowork-plugin"
        cw.mkdir(parents=True)
        (cw / "SKILL.md").write_text('---\ndescription: "Use when users want to \\"create a plugin\\"."\n---\n')
        for text, want in [("please clean my desktop", ["tidy-desk:tidy-desk"]), ("/tidy-desk now", ["tidy-desk:tidy-desk"]),
                           ("sort  my files", ["tidy-desk:tidy-desk"]), ("create a plugin", []),
                           ("say it in BRAID", ["braid:braid"]), ("my desk is tidy", []),
                           ("explain the status", []), ("/status please", ["tidy-desk:status"]),
                           ("run tidy-desk:status", ["tidy-desk:status"]), ("tidy desk", ["tidy-desk:tidy-desk"])]:
            if cued(text, [home]) != want:
                bad.append(f"cued {text!r}: {cued(text, [home])} != {want}")
        if "left out" not in catalog([home])["cowork-plugin-management:create-cowork-plugin"][3]:
            bad.append("catalog did not mark cowork left out")
        # audit: one cue used (Skill tool), one used (script under .claude/skills), one dropped by a new prompt
        import json as _j
        tr = home / "t.jsonl"
        rows = [{"type": "attachment", "attachment": {"content": [plugin_line("braid"), "steward: this is about x"]}},
                {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill",
                                                                "input": {"skill": "braid:braid"}}]}},
                {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {
                    "command": "python .claude/skills/steward/ci_triage.py o/r#1"}}]}},
                {"type": "attachment", "attachment": {"content": plugin_line("sutra")}},
                {"type": "user", "message": {"content": "next thing"}},
                {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill",
                                                                "input": {"skill": "sutra:sutra"}}]}}]
        tr.write_text("\n".join(_j.dumps(r) for r in rows) + "\nnot json\n")
        got = audit([tr])
        if got != {"braid:braid": [1, 1], "steward": [1, 1], "sutra:sutra": [1, 0]}:
            bad.append(f"audit: {got}")
    if "braid:braid" not in plugin_line("braid"):
        bad.append("plugin line does not name plugin:skill")
    if from_bash("python long.py", "Command timed out after 2m 0s") != ["profile-first"]:
        bad.append("bash timeout missed")
    if from_bash("python x.py", "Traceback ...\nsubprocess.TimeoutExpired: Command 'y' timed out after 5 seconds") != ["profile-first"]:
        bad.append("a traceback's timeout missed")
    if from_bash("grep -n timeout skill_cue.py", '480:    if from_bash("python long.py", "Command timed out after 2m 0s")') != []:
        bad.append("a grep that shows the words 'timed out' fired")
    if from_bash("git merge origin/master", "CONFLICT (content): Merge conflict in a.py") != ["steward"]:
        bad.append("bash conflict missed")
    if from_bash("python - <<'EOF'\nx = 'git merge origin/master'\nEOF", 'print("CONFLICT (content)")') != []:
        bad.append("a script that quotes git merge and CONFLICT fired")
    if from_bash("python t.py", "Traceback (most recent call last):\nsubprocess.TimeoutExpired: Command 'x' timed out after 5 seconds") != ["profile-first"]:
        bad.append("a traceback's timeout missed")
    if from_bash("sed -n 1,40p leanp.py", "    except subprocess.TimeoutExpired:\n        p.kill()  # timed out") != []:
        bad.append("source code that names a timeout fired")       # 3 false cues in one session, 2026-12-18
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
    if "--plugins" in sys.argv:
        rows = catalog()
        for key, (_, _, _, how) in rows.items():
            print(f"{key:48} {how}")
        print(f"{len(rows)} installed plugin skill(s) under {plugin_homes()[0]}")
        sys.exit(0)
    if "--hidden" in sys.argv:
        rows, drift = hidden_report(Path.cwd())
        for row in rows:
            print(row)
        for row in drift:
            print("DRIFT " + row)
        print(f"{len(rows)} hidden skill(s) cued; " + (f"{len(drift)} drift line(s)" if drift else "no drift"))
        sys.exit(1 if drift else 0)
    if "--audit" in sys.argv:
        import os
        given = [a for a in sys.argv[sys.argv.index("--audit") + 1:] if not a.startswith("-")]
        base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
        paths = [Path(a) for a in given] or sorted(base.glob("*/*.jsonl"))
        tally = audit(paths)
        for key, (n, used) in sorted(tally.items(), key=lambda kv: -kv[1][0]):
            print(f"{key:40} cued {n:4}  used {used:4}  ({100 * used // n}%)")
        print(f"{len(paths)} transcript(s); {sum(v[0] for v in tally.values())} cue(s), "
              f"{sum(v[1] for v in tally.values())} used")
        sys.exit(0)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if sys.stdin is None or sys.stdin.isatty():   # typed by a person (an option missing or mistyped): say how, never wait
        print(__doc__.split("\n\n")[1].rstrip())
        sys.exit(2)
    hookkit.run(lambda ev: reply(ev, mode))
