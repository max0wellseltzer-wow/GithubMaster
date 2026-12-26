"""blockedGHM: "what blocked me?" Paste a refusal; it says who said no, why, and the proper way on.

    ghm blocked "<the refusal>"      explain pasted text (`-` reads it from stdin)
    ghm blocked --paste              explain what is on the clipboard: copy the refusal, then run this
    ghm blocked                      explain the newest refusal in this workspace's Claude Code sessions
      --repo <folder>                the workspace whose settings, hooks and sessions are read (default: here)
      --json                         the same as one JSON object
    python loadout/blockedGHM.py --selftest

No model is called and nothing is written. Every answer has one of three grades, and the grade is printed:
  PROVEN    the words are found in the source of exactly one piece (read live, so a reworded guard is still known), or
            are Claude Code's, git's or GitHub's own fixed sentence. A denied call is also held against the workspace's
            permission rules, and the rule that matches is named with its file.
  GUESS     real evidence, no proof: the text names a piece but not in its present words, it shares a run of RUN words
            with a refusal, several pieces say the same words, or the line is a command that a rule refuses. The
            evidence is printed beside each guess, the strongest first.
  UNKNOWN   neither. It says so and guesses nothing.
What to do next is the piece's own advice, cut from its message, or the proper door. It never tells how to get round a
guard. Exit 0 for PROVEN or GUESS, 1 for UNKNOWN, 2 for wrong usage. nearest: coronerGHM (how a session ended);
delta: here it is one refusal and who made it. Standard library only.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import functools
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from fnmatch import fnmatchcase
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import usageGHM  # noqa: E402

LETTERS = 28        # a refusal's fixed words must hold this many letters before a match proves anything
RUN = 6             # this many words in a row shared with a refusal is evidence, not proof
REFUSES = ("permissionDecision", "deny(", "block(", '"decision"', "REFUSED", "sys.exit(2)", "return 2")
TESTS = re.compile(r"^_?(self_?test|test)")
QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00a0": " "})
TAG = re.compile(r"\[([a-z]+\.[a-z]+)\]|\b([a-z]+\.[a-z]+): |REFUSED (?:once )?(?:by |\()([a-z]+(?:\.[a-z]+)?)")
SCRIPT = re.compile(r"([\w.-]+\.py)\b")
HOOK = re.compile(r"\b(PreToolUse|PostToolUse|Stop|SubagentStop|UserPromptSubmit|PermissionRequest)(?::\w+)? hook "
                  r"(?:error|blocking error|stopped)|\bhook (?:blocked|denied) ", re.I)
DENIED = re.compile(r"Permission to use (\w+)(?: with command (.*?))? has been denied", re.S)
FILE_DENIED = re.compile(r"Permission to (read|edit|write)(?: to)? (.+?) has been denied")

# Fixed sentences of Claude Code, git and GitHub: (pattern, who, why, what to do). {1} is the pattern's first group.
FIXED = [
    (r"denied by the Claude Code auto mode classifier\.?(?: Reason: (\[[^\]]+\][^.]*|[^.]+))?",
     "Claude Code's auto mode, the check that reviews each action while you are not asked about it",
     "It judged this action too risky to run without you: {1}",
     "Say yes to it yourself. The session ends its turn with that exact call as its last one, and Claude Code asks you. "
     "Doing the same thing another way is not the way on."),
    (r"This is not a judgement against \w+\. Repeat the identical \w+ call",
     "Claude Code's auto mode, which had not finished its review", "Nobody refused it: the check could not decide yet.",
     "Run the identical call once more."),
    (r"a hook (?:changed this call's input after (?:auto mode reviewed|the model wrote) it|then changed it, so nothing has reviewed)",
     "Claude Code's auto mode, because a hook rewrote the command after the review",
     "Nobody judged it unsafe: what was reviewed is not what would run.",
     "Send the command as the hook wrote it (the message quotes it), so the review covers what runs. A refusal of that one stands."),
    (r"an approval request was still unanswered when the message that follows arrived",
     "Nobody: Claude Code closed an approval request that had no answer yet",
     "A new message arrived before anyone pressed Allow or Deny.", "Ask for the same action again and answer its prompt."),
    (r"The user doesn'?t want to (?:proceed with|take) this (?:tool use|action)",
     "You, or whoever sat at the prompt", "The permission prompt was answered with no.",
     "Say what you want instead, or ask for the action again and allow it."),
    (r"requested permissions to (.+?), but you haven'?t granted it yet",
     "Claude Code's permission prompt", "No rule allows this and nobody has said yes: {1}",
     "Answer the prompt, or add an allow rule for it with /permissions."),
    (r"denied by your permission settings", "A deny rule in your Claude Code permission settings",
     "The path or tool is on the deny list.", "/permissions shows each rule and its file; the owner takes a rule out there."),
    (r"You'?ve hit your ([\w -]{0,30}?limit)(?:[^\w\n]+resets ([^\n]+))?", "Your Claude plan, not a guard",
     "You used up the {1}.", "Wait for the reset{2}; nothing in GithubMaster can lift it."),
    (r"repository was archived so (?:it )?is read-only", "GitHub: the repository is archived",
     "An archived repository takes no push from anyone; your sign-in and connection are fine.",
     "Its owner takes it out of the archive on github.com (Settings, Danger Zone), or push to another repository."),
    (r"Write access to this GitHub API path is not permitted through this proxy", "The cloud session's GitHub proxy",
     "Sessions in the cloud may read this part of GitHub, not write to it.",
     "Do that step yourself on github.com or from your own computer, where you are signed in."),
    (r"Resource not accessible by integration", "GitHub",
     "The app or token making the call has not been given that permission.",
     "Give the app or the workflow's token that permission in GitHub's settings, or do the step yourself."),
    (r"GH006: Protected branch update failed|protected branch hook declined", "GitHub's branch protection",
     "The branch takes changes only by its own rules.", "Push to another branch and open a pull request."),
    (r"GH013: Repository rule violations", "A GitHub repository rule", "The push breaks a rule set on the repository.",
     "GitHub lists the broken rule under this line; meet it, or the repository's owner changes it."),
    (r"\[rejected\].*\((?:non-fast-forward|fetch first)\)|Updates were rejected because",
     "git, on the remote's behalf", "The remote branch has commits that yours does not.",
     "Fetch, rebase or merge them in, then push again. No force push is needed."),
    (r"remote: Permission to (\S+) denied to (\S+?)\.?(?:\s|$)", "GitHub", "The account {2} may not write to {1}",
     "Sign in as an account that may, or have the repository's owner add this one."),
]


def plain(text: str) -> str:
    """The text as one line: a terminal's borders and wraps, and a phone's curly quotes, made no difference."""
    return " ".join(re.sub(r"[\u2500-\u257f\u23bf\u25cf]", " ", text.translate(QUOTES)).split())


def pieces_of(node: ast.AST) -> list[str] | None:
    """The fixed parts of a string expression in order; None when it is no string."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.JoinedStr):
        out = [""]
        for part in node.values:
            if isinstance(part, ast.Constant):
                out[-1] += str(part.value)
            else:
                out.append("")
        return out
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = pieces_of(node.left), pieces_of(node.right)
        if left is None and right is None:
            return None
        if left is None or right is None:
            return (left or []) + [""] + (right or [])
        return left[:-1] + [left[-1] + right[0]] + right[1:]
    return None


@functools.lru_cache(maxsize=None)
def refusals_in(source: str) -> list[tuple[int, list[str]]]:
    """(line, fixed parts) of each sentence a script can say, less its docstrings, its tests and what it only tells."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []
    skip, said = set(), []
    told, refused = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", ""))
            names = {n.id for a in node.args for n in ast.walk(a) if isinstance(n, ast.Name)}
            if name in ("context", "add_argument", "ArgumentParser", "compile", "write_text"):
                skip.update(id(n) for a in [*node.args, *(k.value for k in node.keywords)] for n in ast.walk(a))
                told |= names if name == "context" else set()
            elif name in ("deny", "block"):
                refused |= names
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            skip.add(id(node.value))
        if isinstance(node, ast.FunctionDef) and TESTS.match(node.name):
            skip.update(id(n) for n in ast.walk(node))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in told - refused for t in node.targets):
            skip.update(id(n) for n in ast.walk(node))
    for node in ast.walk(tree):                     # outermost first, so a sentence is taken whole, not in halves
        if id(node) in skip:
            continue
        parts = pieces_of(node)
        if parts is None:
            continue
        skip.update(id(n) for n in ast.walk(node))
        parts = [p for p in (plain(p) for p in parts) if len(p) > 2]
        if (sum(c.isalpha() for p in parts for c in p) >= LETTERS and sum(len(p.split()) for p in parts) > 4
                and not re.match(r"CREATE |SELECT |INSERT ", parts[0])):
            said.append((node.lineno, parts))
    return said


def piece_label(path: Path) -> str:
    """layout/guard.py is `layout`, dupes.graph/dupes_guard.py is `dupes.graph`, a file of loadout/ is its own name."""
    folder = path.parent.name
    return folder if "." in folder[1:] or folder == "layout" else path.stem


@functools.lru_cache(maxsize=None)
def scripts(repo: Path) -> dict[str, Path]:
    """file name -> each script that can refuse: GithubMaster's pieces, then the workspace's own hooks that are no copy."""
    found: dict[str, Path] = {}
    own = [p for top in ("guards", "checks", "kits") for p in sorted((HERE / top).rglob("*.py"))]
    for path in [*own, *sorted(HERE.glob("*.py")), *sorted((repo / ".claude" / "hooks").glob("*.py"))]:
        if path.name in ("install.py", "hookkit.py", Path(__file__).name) or "evals" in path.parts:
            continue
        key = path.name if path.name not in found or path.parent.name == "hooks" else path.as_posix()
        if key not in found:
            found[key] = path
    return found


@functools.lru_cache(maxsize=None)
def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def place(parts: list[str], text: str) -> int:
    """Where the parts stand in the text, one after the other; -1 when one is missing."""
    first, at = -1, 0
    for part in parts:
        hit = text.find(part, at)
        if hit < 0:
            return -1
        first, at = hit if first < 0 else first, hit + len(part)
    return first


def owner_of(path: Path) -> str:
    if not path.is_relative_to(HERE):
        return f"This workspace's own hook {path.name}"
    return f"GithubMaster's {'guard' if 'guards' in path.parts else 'piece'} {piece_label(path)}"


def shown(path: Path, repo: Path) -> str:
    for root in (HERE.parent, repo):
        with contextlib.suppress(ValueError):
            return path.resolve().relative_to(root.resolve()).as_posix()
    return path.as_posix()


def advice(message: str) -> tuple[str, str]:
    """(why, what to do): a piece's message is its reason, then what to do instead."""
    message = re.sub(r"^[^\w`\"']*(?:\[[a-z.]+\]|REFUSED[^:]{0,30}:|[a-z]+\.[a-z]+:)\s*(?:REFUSED:?\s*)?", "", message).strip()
    first, *rest = re.split(r"(?<=[.!?])\s+(?=[A-Z`\"'(\[])", message, maxsplit=1)
    return first[:400], (rest[0][:600] if rest else "")


def rules(repo: Path) -> list[tuple[str, str, str]]:
    """(kind, rule, file) of every deny and ask rule that holds in the workspace."""
    out = []
    for path in (repo / ".claude" / "settings.json", repo / ".claude" / "settings.local.json",
                 Path.home() / ".claude" / "settings.json"):
        try:
            held = json.loads(path.read_text(encoding="utf-8-sig")).get("permissions") or {}
            out += [(kind, str(rule), shown(path, repo)) for kind in ("deny", "ask") for rule in held.get(kind) or []]
        except (OSError, ValueError, AttributeError):
            continue
    return out


def covers(rule: str, tool: str, target: str) -> bool:
    """Whether a permission rule reaches this call. A shell line is held part by part, as Claude Code does."""
    name, _, inner = rule.partition("(")
    if name != tool:
        return False
    if not inner:
        return True
    inner = inner[:-1] if inner.endswith(")") else inner
    if not target:
        return False
    if tool in ("Bash", "PowerShell"):
        inner = inner[:-2] + "*" if inner.endswith(":*") else inner
        return any(fnmatchcase(part.strip(), inner) for part in [target, *re.split(r"&&|\|\||[;|\n]", target)])
    inner, target = inner.replace("**", "*").lstrip("./"), target.replace("\\", "/")
    return fnmatchcase(target, inner) or fnmatchcase(target, "*/" + inner)


def slot(path: Path, repo: Path) -> str:
    try:
        slots = json.loads((repo / ".claude" / "switchboard.json").read_text(encoding="utf-8-sig"))["slots"]
        return next((s["id"] for s in slots if f"/{path.name}\"" in s.get("command", "") or
                     s.get("command", "").endswith("/" + path.name)), "")
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def answer(grade, who, why, do, proof) -> dict:
    return {"grade": grade, "who": who, "why": why, "do": do, "evidence": proof}


def by_rule(tool: str, target: str, repo: Path) -> dict:
    held = rules(repo)
    kind, rule, file = next((r for r in held if r[0] == "deny" and covers(r[1], tool, target)), ("", "", ""))
    if rule:
        return answer("PROVEN", f"Your deny rule `{rule}` in {file}", f"It refuses every {tool} call of that shape.",
                      "Use the way the rule leaves open. If the rule is wrong, its owner takes it out of that file; no yes "
                      "in the chat lifts a deny rule.", "Claude Code's own denial, and the one rule that matches the call")
    return answer("PROVEN", "Claude Code's permission rules", f"This {tool} call was denied, and no deny rule of this workspace "
                  "matches it, so which rule did it is not known.",
                  "/permissions shows every rule in force, a company's or a session's own included.", "Claude Code's own denial")


def explain(raw: str, repo: Path) -> list[dict]:
    """The answers, each with its grade; [] when nothing is known."""
    text = plain(raw)
    if not text:
        return []
    proven = []
    hit = DENIED.search(text)
    if hit:
        proven.append(by_rule(hit[1], hit[2] or "", repo))
    hit = FILE_DENIED.search(text)
    if hit and not proven:
        proven.append(by_rule(hit[1].capitalize(), hit[2], repo))
    for pattern, who, why, do in FIXED:
        hit = re.search(pattern, text)
        if hit:
            g = [x or "" for x in hit.groups()] + ["", ""]
            why = why.replace("{1}", g[0].strip() or "it gave no reason").replace("{2}", g[1].strip())
            do = do.replace("{2}", f" ({g[1].strip()[:60]})" if g[1] else "")
            proven.append(answer("PROVEN", who, why.rstrip(".") + ".", do, f"its fixed words: \"{hit[0][:90]}\""))

    known, missed, folder = [], [], scripts(repo)
    long = {w for w in re.findall(r"[a-z]{4,}", text)}
    for path in folder.values():
        source = read(path)
        if not any(w in source for w in REFUSES) or sum(w in source for w in long) < min(2, len(long)):
            continue                                    # parsing is the slow part: only a script that holds such words
        if path.parent == HERE and "REFUSED" not in text:
            continue                                    # a ghm command refuses with that word; its other prints are no refusal
        for line, parts in refusals_in(source):
            if path.parent == HERE and "REFUSED" not in parts[0]:
                continue
            at = place(parts, text)
            size = sum(map(len, parts))
            if at >= 0:
                known.append((size, path, line, at))
            else:
                missed.append((path, line, parts))
    known.sort(key=lambda k: -k[0])
    top = [k for k in known if k[0] == known[0][0]]
    if len({k[1] for k in top}) == 1:
        _, path, _, at = top[0]
        why, do = advice(text[at:])
        on = slot(path, repo)
        proven.append(answer(
            "PROVEN", owner_of(path), why, do or f"It gives no way on. Its reasons are at the top of {shown(path, repo)}; the owner decides.",
            f"its own words, in {shown(path, repo)}" + (f" (slot {on})" if on else "")))
    if proven:
        return proven

    words = text.split()
    runs = {" ".join(words[i:i + RUN]) for i in range(len(words) - RUN + 1)}
    shared = []
    for path, line, parts in missed:
        both = next((r for p in parts for q in [p.split()] for i in range(len(q) - RUN + 1)
                     if (r := " ".join(q[i:i + RUN])) in runs and sum(map(str.isalpha, r)) >= 16), "")
        if both:
            shared.append((len(both), path, line, both))
    guesses, seen = [], set()

    def guess(path, why, proof):
        if path not in seen:
            seen.add(path)
            guesses.append(answer("GUESS", owner_of(path), why,
                                  f"Read the top of {shown(path, repo)}: it says what it refuses and what to do instead.", proof))

    for _, path, line, _ in top:
        guess(path, "Several pieces say these same words.", f"the same words at {shown(path, repo)}:{line}")
    named = {piece_label(p): p for p in folder.values() if any(d in p.parts for d in ("guards", "checks", "kits", "hooks"))}
    for hit in TAG.finditer(text):
        path = named.get(next(g for g in hit.groups() if g))
        if path:
            guess(path, "The text names it, but not in the words this copy says, so it is likely another version's.", f"it says \"{hit[0].strip()}\"")
    if HOOK.search(text):
        for hit in SCRIPT.finditer(text):
            path = folder.get(hit[1])
            if path:
                guess(path, "The hook error names this script.", f"it names {hit[1]}")
    for _, path, line, both in sorted(shared, key=lambda s: -s[0]):
        guess(path, "The text has part of a refusal this piece makes.", f"both say \"{both}\", {shown(path, repo)}:{line}")
    for line in raw.splitlines():
        for tool in ("Bash", "PowerShell"):
            rule = next((r for r in rules(repo) if "(" in r[1] and covers(r[1], tool, line.strip(" $>`\t"))), None)
            if rule and not any(rule[1].partition("(")[2] in g["who"] for g in guesses):
                kind = "refuses" if rule[0] == "deny" else "stops to ask you about"
                guesses.append(answer("GUESS", f"Your {rule[0]} rule `{rule[1]}` in {rule[2]}", f"That rule {kind} this command.",
                                      "Answer the prompt it brings up." if rule[0] == "ask" else
                                      "Use the way the rule leaves open; only its owner takes it out.", "the line you gave is a command it covers"))
    if not guesses and HOOK.search(text):
        guesses.append(answer("GUESS", "A Claude Code hook that is not GithubMaster's", "It is a hook's refusal, in words no piece here says.",
                              "/hooks lists every hook in force, plug-ins' included, with its file.", "the words \"hook error\""))
    return guesses


def newest(repo: Path) -> str:
    """The newest refused call in the workspace's sessions that can be explained with proof; '' when there is none."""
    files = [p for d in usageGHM.project_dirs(repo) for p in d.glob("*.jsonl")]
    for path in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)[:20]:
        for item in reversed(usageGHM.read_jsonl(path)[0]):
            content = (item.get("message") or {}).get("content") if isinstance(item.get("message"), dict) else None
            texts = [usageGHM.message_text(p.get("content", "")) for p in content if isinstance(p, dict)
                     and p.get("type") == "tool_result" and p.get("is_error")] if isinstance(content, list) else []
            if item.get("isApiErrorMessage"):
                texts.append(usageGHM.message_text(content or ""))
            for text in reversed(texts):
                if any(a["grade"] == "PROVEN" for a in explain(text, repo)):
                    return text
    return ""


def clipboard() -> str:
    for argv in (["powershell", "-NoProfile", "-Command",
                  "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw"], ["pbpaste"],
                 ["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"]):
        if shutil.which(argv[0]):
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                done = subprocess.run(argv, capture_output=True, timeout=15)
                if done.returncode == 0:
                    return done.stdout.decode("utf-8", "replace")
    return ""


def page(found: list[dict]) -> str:
    if not found:
        return ("UNKNOWN: these words are in no piece here and are no fixed sentence of Claude Code, git or GitHub.\n"
                "Paste the whole message, its first line included, if you gave a part of it.")
    lines = ["PROVEN" if found[0]["grade"] == "PROVEN" else "NOT PROVEN. " + (
        "The best guess:" if len(found) == 1 else "Guesses, the likeliest first:")]
    for a in found:
        lines += ["", f"  who   {a['who']}", f"  why   {a['why']}", f"  do    {a['do']}", f"  from  {a['evidence']}"]
    return "\n".join(lines)


def selftest() -> int:
    bad = []

    def check(name, good):
        if not good:
            bad.append(name)

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / ".claude" / "hooks").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text(json.dumps({"permissions": {
            "deny": ["Bash(git push --force*)", "Edit(CLAUDE.md)", "Bash(rm:*)"], "ask": ["Bash(git commit*)"]}}), encoding="utf-8")
        (repo / ".claude" / "hooks" / "mine.py").write_text(
            '"""A hook."""\ndef f(x):\n    deny(f"Zebra crossing {x} is closed for repainting today. Use the bridge.")\n', encoding="utf-8")

        def one(text):
            found = explain(text, repo)
            return found[0] if found else {"grade": "UNKNOWN", "who": "", "why": "", "do": "", "evidence": ""}

        # Every sentence every piece can refuse with, its holes filled, leads back to that piece and to no other.
        total = wrong = 0
        for path in scripts(repo).values():
            source = read(path)
            if not any(w in source for w in REFUSES) or path.parent == HERE:
                continue
            for _, parts in refusals_in(source)[:2]:
                total += 1
                a = one(" zq9 ".join(parts))
                if a["grade"] == "PROVEN" and not (path.name in a["evidence"] or "fixed words" in a["evidence"]):
                    wrong += 1
                    bad.append(f"{path.name}: proven as {a['who']}")
                if a["grade"] == "UNKNOWN":
                    bad.append(f"{path.name}: its own words are unknown")
        check(f"too few refusals read: {total}", total > 100)

        a = one("PreToolUse:Bash hook error: guard.curlpipe: a download is run unread. Download it to a file, read the file, then run that file.")
        check("curlpipe", a["grade"] == "PROVEN" and "guard.curlpipe" in a["who"] and a["why"] == "a download is run unread."
              and a["do"].startswith("Download it"))
        a = one("│ guard.curlpipe: a download is run\n│   unread. Download it to a file, read\n│   the file, then run that file.  │")
        check("a wrapped terminal copy", a["grade"] == "PROVEN" and "curlpipe" in a["who"])
        a = one("Zebra crossing 9 is closed for repainting today. Use the bridge.")
        check("a workspace's own hook", a["grade"] == "PROVEN" and "mine.py" in a["who"] and a["do"] == "Use the bridge.")
        a = one("Permission to use Bash with command cd x && git push --force origin a has been denied.")
        check("a deny rule", "`Bash(git push --force*)` in .claude/settings.json" in a["who"])
        check("a :* rule", "Bash(rm:*)" in one("Permission to use Bash with command rm -r x has been denied.")["who"])
        check("a file rule", "Edit(CLAUDE.md)" in one("Permission to edit C:\\w\\CLAUDE.md has been denied.")["who"])
        a = one("Permission to use Bash with command git stash drop has been denied.")
        check("a denial whose rule is not here", a["grade"] == "PROVEN" and "not known" in a["why"])
        a = one("Permission for this action was denied by the Claude Code auto mode classifier. Reason: [Irreversible Local Destruction]. If you")
        check("auto mode", "auto mode" in a["who"] and "[Irreversible Local Destruction]" in a["why"])
        a = one("You\u2019ve hit your weekly limit \u00b7 resets Dec 24, 9am")
        check("a limit", "plan" in a["who"] and "weekly limit" in a["why"] and "Dec 24, 9am" in a["do"])
        no_verdict = "The server-side auto mode classifier gave no verdict for Bash: a hook changed this call's input after "
        for text, who in (("remote: This repository was archived so it is read-only.\nfatal: unable to access 'https://github.com/a/b/': "
                           "The requested URL returned error: 403", "archived"),
                          (no_verdict + "auto mode reviewed it, so the review does not cover what would run.", "a hook rewrote"),
                          (no_verdict + "the model wrote it, so the review was of different input", "a hook rewrote"),
                          ("Auto mode flagged this Bash call as written, and a hook then changed it, so nothing has reviewed what would run.", "a hook rewrote"),
                          ("remote: error: GH006: Protected branch update failed for refs/heads/master.", "protection"),
                          (" ! [rejected]        a -> a (non-fast-forward)", "git"),
                          ("remote: Permission to a/b.git denied to someone.", "GitHub"),
                          ("gh: Resource not accessible by integration (HTTP 403)", "GitHub")):
            check(who + ": " + text, one(text)["grade"] == "PROVEN" and who in one(text)["who"])
        a = one("PreToolUse:Bash hook error: guard.curlpipe: words that no version here says")
        check("a named piece in other words is a guess", a["grade"] == "GUESS" and "curlpipe" in a["who"])
        a = one("it said a file, read the file, then run that file or something")
        check("a remembered part is a guess", a["grade"] == "GUESS" and "curlpipe" in a["who"] and "both say" in a["evidence"])
        check("a command a rule asks about is a guess", "ask rule" in one("git commit -m x")["who"] and one("git commit -m x")["grade"] == "GUESS")
        check("a foreign hook is a guess", one("PreToolUse:Bash hook error: nope")["grade"] == "GUESS")
        for text in ("", "   ", "no", "it is broken", "Exit code 1\nls: cannot access 'x': No such file or directory",
                     "The quick brown fox jumps over the lazy dog and then writes a long story about permission and limits.",
                     "ModuleNotFoundError: No module named 'x'", "\x00\ufffd\U0001f525" * 50, "a " * 20000):
            check(f"unknown stays unknown: {text[:30]!r}", not explain(text, repo))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            check("exit 1 when unknown", main(["it is broken", "--repo", t]) == 1 and out.getvalue().startswith("UNKNOWN"))
            check("exit 0 when known", main(["You've hit your weekly limit", "--repo", t, "--json"]) == 0)
        real = usageGHM.project_dirs
        logs = repo / "logs"
        logs.mkdir()
        rows = [{"type": "user", "message": {"content": [{"type": "tool_result", "is_error": err, "content": said}]}} for err, said in (
            (True, "You've hit your weekly limit"), (True, "Zebra crossing 1 is closed for repainting today. Use the bridge."),
            (False, "You've hit your weekly limit"), (True, "Exit code 1"))]
        (logs / "a.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        try:
            usageGHM.project_dirs = lambda _: [logs]
            check("the newest refusal, not a later plain error or a result that only quotes one", newest(repo).startswith("Zebra"))
        finally:
            usageGHM.project_dirs = real
    print("\n".join("  " + b for b in bad) + ("\nblockedGHM FAILED" if bad else f"blockedGHM selftest OK: {total} refusals traced to their piece"))
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ghm blocked", description="Who said no, why, and the proper way on.")
    ap.add_argument("text", nargs="*", help="the refusal; `-` reads stdin; nothing: the newest one in this workspace's sessions")
    ap.add_argument("--paste", action="store_true", help="read the refusal from the clipboard")
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError, OSError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if a.paste and a.text:
        ap.error("give the text or --paste, not both")
    text = clipboard() if a.paste else sys.stdin.buffer.read().decode("utf-8", "replace") if a.text == ["-"] else " ".join(a.text)
    if not a.text and not a.paste:
        text = newest(a.repo)
        if not text and not a.json:
            print("No refusal found in this workspace's sessions. Paste one: ghm blocked \"<the refusal>\"")
            return 1
    found = explain(text, a.repo)
    if a.json:
        print(json.dumps({"grade": found[0]["grade"] if found else "UNKNOWN", "answers": found}, ensure_ascii=False))
    elif not text.strip():
        print("UNKNOWN: there is no text to explain" + (": the clipboard is empty or cannot be read." if a.paste else "."))
    else:
        if not a.text and not a.paste:
            print(f"The newest refusal here: {plain(text)[:160]}\n")
        print(page(found))
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main())
