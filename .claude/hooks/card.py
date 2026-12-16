"""card: a session's card (workshop/vaults/sessions/cards format) or its handoff's three lines, written by code from
the transcript and git, with a small model (hookkit.ask) asked only for what needs judging.

    python card.py <transcript.jsonl> [repo]            print the card (save it as cards/<YYYY-MM-DD_ID8>.md)
    python card.py --three <transcript.jsonl> [repo]    print "Done: ... Left: ... Watch: ..." (deck handoff, a note's top)
    python card.py --selftest

By code: id, dates, kind, repo, branch, PRs, every prompt the person typed ("## Asked"), the commits since the session
began. By hookkit.ask (one call, ~2,000 tokens fixed plus the capped text): the title, the status word, Done, Left
undone ([max]/[claude] marked), Ideas worth keeping, Lessons, from the person's prompts and the session's final
replies only (never tool output), capped at CAP characters. No claude on PATH, or the call fails: the fact fields are
printed and each judged section says "none seen (no model)", so a sweep still has the facts.
Why: writing the handoff came up in 49 of 192 carded sessions (mined 2026-12-13), and the weekly sweep
(workshop/vaults/sessions/SWEEP.md) cards every session with a large model reading whole transcripts.
Builds on idle_handoff.py (beside this file): its transcript reader and git facts are used, not copied.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
from idle_handoff import repo_facts, rows, session_facts  # noqa: E402

try:
    from hookkit import ask
except ImportError:                                   # an install older than hookkit.ask: facts only
    ask = lambda *a, **k: None  # noqa: E731

CAP = int(os.environ.get("GHM_CARD_CAP", "24000"))    # characters of prompts + replies sent to the model
PR = re.compile(r"github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)")
SECTIONS = ("Done", "Left undone", "Ideas worth keeping", "Lessons")
SYSTEM = ("You write one session's card from what its person asked and what it replied. Facts only from the text; "
          "never invent numbers, files or PRs. Answer with JSON only: {\"title\": \"<8 words or fewer>\", "
          "\"status\": \"DONE|PARTIAL|OPEN\", \"done\": [..], \"left\": [..], \"ideas\": [..], \"lessons\": [..]}. "
          "Each item one line. Each left item starts with [max] when only the person can do it, else [claude]. "
          "Empty lists are fine.")
THREE = ("From what a session's person asked and what it replied, write exactly three lines and nothing else:\n"
         "Done: <what landed, with its proof>\nLeft: <what is open, who must act>\nWatch: <the trap the next session "
         "should watch for>\nFacts only from the text; each line under 200 characters.")


def replies(transcript: str) -> tuple[list[str], dict]:
    """The assistant's final reply of each turn (text before the next prompt), and the facts the rows carry: first and
    last time, session id, branch, cwd, PRs named in any row."""
    finals, last, facts = [], "", {"first": "", "last": "", "sid": "", "branch": "", "cwd": "", "prs": []}
    for row in rows(transcript):
        stamp = str(row.get("timestamp") or "")
        if stamp:
            facts["first"] = facts["first"] or stamp
            facts["last"] = stamp
        facts["sid"] = facts["sid"] or str(row.get("sessionId") or "")
        if row.get("gitBranch") not in (None, "", "HEAD", "master", "main"):
            facts["branch"] = str(row["gitBranch"])
        facts["cwd"] = facts["cwd"] or str(row.get("cwd") or "")
        got = row.get("toolUseResult")
        shown = f"{got.get('stdout', '')} {got.get('stderr', '')}" if isinstance(got, dict) else ""
        for m in PR.finditer(shown):                               # what a command printed, not what a file holds
            key = f"{m.group(2)}#{m.group(3)}"
            if key not in facts["prs"]:
                facts["prs"].append(key)
        content = (row.get("message") or {}).get("content")
        if row.get("type") == "assistant" and isinstance(content, list):
            text = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text").strip()
            last = text or last
        elif row.get("type") == "user" and "toolUseResult" not in row and not row.get("isMeta") and last:
            finals.append(last)
            last = ""
    if last:
        finals.append(last)
    return finals, facts


def material(typed: list[str], finals: list[str], cap: int = CAP) -> str:
    """Prompts and final replies, newest kept whole when the cap bites (the end says most about what is left)."""
    parts = [f"PERSON: {t}" for t in typed] + [f"SESSION REPLIED: {f}" for f in finals]
    text = "\n\n".join(parts)
    if len(text) <= cap:
        return text
    head = "\n\n".join(f"PERSON: {t[:300]}" for t in typed)[: cap // 3]
    tail = "\n\n".join(f"SESSION REPLIED: {f}" for f in finals)
    return head + "\n\n…\n\n" + tail[-(cap - len(head)):]


def judged(text: str) -> dict:
    """The model's JSON, read leniently (a fenced block, text around it); {} when there is none."""
    answer = ask(text, system=SYSTEM) if text else None
    m = re.search(r"\{.*\}", answer or "", re.S)
    try:
        got = json.loads(m.group(0)) if m else {}
    except ValueError:
        got = {}
    return got if isinstance(got, dict) else {}


def session_id(facts: dict, transcript: str) -> str:
    """The cloud id the cards use (session_...), else the transcript's own id."""
    remote = os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", "")
    if remote and os.environ.get("CLAUDE_CODE_SESSION_ID") == (facts["sid"] or Path(transcript).stem):
        return "session_" + remote.split("_", 1)[-1]
    return facts["sid"] or Path(transcript).stem


def card(transcript: str, repo: str = ".") -> str:
    typed, _, began = session_facts(transcript)
    finals, facts = replies(transcript)
    git = repo_facts(Path(repo), began)
    got = judged(material(typed, finals))
    sid = session_id(facts, transcript)
    kind = "anthropic_cloud" if os.environ.get("CLAUDE_CODE_REMOTE") == "true" and sid.startswith("session_") else "bridge"
    root = Path(str(Path(repo).resolve()).split("/.claude/worktrees/")[0]).name or "?"
    prs = ", ".join(facts["prs"]) or "none seen"
    branch = (git.get("branch") if git.get("branch") not in ("", "master", "main") else "") or facts["branch"] or git.get("branch") or "?"
    status = str(got.get("status") or "UNJUDGED")
    out = [f"# {got.get('title') or 'Session ' + sid[-8:]}", f"- id: {sid}",
           f"- dates: {facts['first'][:10]} to {facts['last'][:10]} | status: {status} | kind: {kind}",
           f"- repo: {root}", f"- branch / PRs: {branch}; {prs}", "", "## Asked",
           "- Max messages seen: " + (", ".join(json.dumps(t[:400], ensure_ascii=False) for t in typed) or "none seen")]
    for name, key in zip(SECTIONS, ("done", "left", "ideas", "lessons")):
        items = [str(i).strip() for i in got.get(key) or [] if str(i).strip()]
        if name == "Done" and git.get("commits"):
            items += [f"Commit {line}" for line in git["commits"].splitlines()[:12]]
        out += ["", f"## {name}"] + [f"- {i}" for i in items or ["none seen" + ("" if got else " (no model)")]]
    return "\n".join(out) + "\n"


def three(transcript: str) -> str:
    typed, _, _ = session_facts(transcript)
    finals, _ = replies(transcript)
    answer = ask(material(typed, finals[-6:], CAP // 2), system=THREE) or ""
    lines = [ln.strip() for ln in answer.splitlines() if ln.strip().startswith(("Done:", "Left:", "Watch:"))]
    return "\n".join(lines) if len(lines) == 3 else "Done: (no model) Left: (no model) Watch: (no model)"


def name(text: str) -> str:
    """The card's file name: YYYY-MM-DD_ID8.md from its first date and id."""
    sid = re.search(r"^- id: (\S+)", text, re.M).group(1)
    day = re.search(r"^- dates: (\S+)", text, re.M).group(1)
    return f"{day}_{sid[-8:]}.md"


def selftest() -> int:
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    log = tmp / "t.jsonl"
    rowsout = [
        {"type": "user", "uuid": "1", "timestamp": "2026-12-01T09:00:00Z", "sessionId": "abc", "gitBranch": "claude/x",
         "cwd": str(tmp), "message": {"content": "fix the red test"}},
        {"type": "assistant", "uuid": "2", "timestamp": "2026-12-01T09:05:00Z",
         "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}},
        {"type": "user", "uuid": "3", "toolUseResult": {"stdout": "https://github.com/o/repo/pull/12"},
         "message": {"content": [{"type": "tool_result", "content": "https://github.com/o/repo/pull/12"}]}},
        {"type": "assistant", "uuid": "4", "timestamp": "2026-12-02T10:00:00Z",
         "message": {"content": [{"type": "text", "text": "Fixed; tests pass (12 of 12)."}]}},
    ]
    log.write_text("".join(json.dumps(r) + "\n" for r in rowsout), encoding="utf-8")
    bad = []
    os.environ["GHM_ASK_STUB"] = json.dumps({"title": "Red test fixed", "status": "DONE", "done": ["test fixed, 12 of 12"],
                                             "left": ["[max] merge the PR"], "ideas": [], "lessons": ["run tests first"]})
    os.environ.pop("CLAUDE_CODE_REMOTE", None)
    text = card(str(log), str(tmp))
    for want in ("# Red test fixed", "- id: abc", "- dates: 2026-12-01 to 2026-12-02 | status: DONE",
                 "- branch / PRs: claude/x; repo#12", '"fix the red test"', "- test fixed, 12 of 12",
                 "- [max] merge the PR", "## Ideas worth keeping\n- none seen\n", "- run tests first"):
        bad += [f"card lacks {want!r}"] * (want not in text)
    bad += ["file name"] * (name(text) != "2026-12-01_abc.md")
    os.environ["GHM_ASK_STUB"] = "no json here"
    bare = card(str(log), str(tmp))
    bad += ["no-model card lost its facts"] * ("- id: abc" not in bare or "none seen (no model)" not in bare)
    os.environ["GHM_ASK_STUB"] = "Done: fixed\nLeft: merge\nWatch: flaky CI"
    bad += ["three lines"] * (three(str(log)) != "Done: fixed\nLeft: merge\nWatch: flaky CI")
    finals, _ = replies(str(log))
    bad += ["final replies"] * (finals != ["Fixed; tests pass (12 of 12)."])
    long = material(["ask " * 50] * 5, ["reply " * 2000] * 10, 3000)
    bad += ["cap"] * (len(long) > 3100 or not long.rstrip().endswith("reply"))
    os.environ.pop("GHM_ASK_STUB", None)
    for b in bad:
        print("  -", b)
    print("CARD FAILED" if bad else "CARD OK (facts by code, 1 small-model call; no-model fallback keeps facts)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["--three"] and len(args) > 1:
        print(three(args[1]))
        sys.exit(0)
    if args:
        print(card(args[0], args[1] if len(args) > 1 else "."), end="")
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
