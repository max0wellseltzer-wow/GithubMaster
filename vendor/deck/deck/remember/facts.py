"""Facts with a half-life: a status claim carries the command that proves it, and is proved again once it is old.

Today's lesson: "CI is blocked by GitHub billing" was true at 08:24, repeated for ten hours, called fixed at 18:32
from a guess, then corrected again at 18:42. A note has no way to know it went stale; a probe does. So a fact is
    NAME: TEXT  proved by PROBE (a shell command), with a half-life H.
Trust in it halves every H. Read one older than H and Deck runs the probe again first (code, no tokens), so no one
can repeat a claim more than one half-life old. When the probe's answer moves, the fact says so: "was X, now Y".

    deck fact                                list every fact, re-proving the old ones
    deck fact set NAME --probe CMD [--half 30m] [TEXT]
    deck fact NAME                           one fact, re-proved when old
    deck fact check FILE|- [--repo OWNER/NAME]
                                             a message about to be sent: flag each fact it names that is stale or
                                             false, each status line with no proof (UNPROVED), and, with --repo,
                                             each "PR N merged/open/closed" that GitHub contradicts (FALSE)
    deck fact drop NAME
A status line ("tests pass", "PR 103 merged", "merged and live", "CI is blocked") counts as backed when it names a
fact, carries a `command` or a link that shows it, or says it is UNVERIFIED / not run / not checked (Max's rule:
never present anything unverified as fact). Kept in DECK_HOME/facts.json. The answer is the probe's exit code (0 = holds) and its last output line.
"""
import re
import subprocess
import sys
import time

from deck.base import store

FILE = "facts.json"
UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
PROBE_TIMEOUT = 30


def span(text: str) -> float:
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smhd]?)\s*", text or "")
    if not m:
        raise ValueError(f"deck fact: a half-life looks like 90s, 30m, 2h or 1d, not {text!r}")
    return float(m.group(1)) * UNITS[m.group(2) or "m"]


def _all() -> dict:
    return store._read_json(store.path(FILE), {})


def _save(d: dict) -> None:
    store._write_json(store.path(FILE), d)


def probe(cmd: str, run=None) -> dict:
    """{ok, answer}: run the probe once. `run` is injectable for tests."""
    run = run or (lambda c: subprocess.run(c, shell=True, capture_output=True, text=True, encoding="utf-8",
                                           errors="replace", timeout=PROBE_TIMEOUT, stdin=subprocess.DEVNULL))
    try:
        p = run(cmd)
        last = next((ln.strip() for ln in reversed((p.stdout or "").splitlines()) if ln.strip()), "")
        return {"ok": p.returncode == 0, "answer": last[:200]}
    except (OSError, subprocess.SubprocessError) as e:
        return {"ok": False, "answer": f"probe failed to run: {e}"[:200]}


def trust(f: dict, now: float) -> float:
    return 0.5 ** (max(0.0, now - f.get("at", 0)) / max(1.0, f.get("half", 1800.0)))


def put(name: str, cmd: str, half: float, text: str = "", now: float | None = None, run=None) -> dict:
    now = time.time() if now is None else now
    f = {"text": text or name, "probe": cmd, "half": half, "at": now, **probe(cmd, run)}
    d = _all()
    d[name] = f
    _save(d)
    return f


def get(name: str, now: float | None = None, run=None) -> dict:
    """The fact, proved again first when older than its half-life. Adds `was` when the answer moved, `fresh` when
    this read ran the probe."""
    now = time.time() if now is None else now
    d = _all()
    f = d.get(name)
    if not f:
        return {}
    if now - f.get("at", 0) >= f.get("half", 1800):
        new = probe(f["probe"], run)
        moved = (new["ok"], new["answer"]) != (f.get("ok"), f.get("answer"))
        f = {**f, **new, "at": now, "fresh": True}
        if moved:
            f["was"] = {"ok": d[name].get("ok"), "answer": d[name].get("answer"), "at": d[name].get("at")}
        d[name] = {k: v for k, v in f.items() if k != "fresh"}
        _save(d)
    return f


def line(name: str, f: dict, now: float) -> str:
    age = now - f.get("at", now)
    state = "HOLDS" if f.get("ok") else "FALSE"
    s = f"{name}: {state} ({f.get('answer') or 'no output'}) {f.get('text')}, proved {_ago(age)}"
    s += ", just now" if f.get("fresh") else f", trust {trust(f, now):.0%}"
    if f.get("was"):
        w = f["was"]
        s += f"\n  CHANGED: was {'HOLDS' if w.get('ok') else 'FALSE'} ({w.get('answer')}) {_ago(now - (w.get('at') or now))}"
    return s


def _ago(s: float) -> str:
    return f"{s:.0f}s ago" if s < 90 else f"{s / 60:.0f}m ago" if s < 5400 else f"{s / 3600:.1f}h ago"


def check(text: str, now: float | None = None, run=None) -> list:
    """Facts a message names (by NAME, case-insensitive, as a word), each re-proved when old: [(name, fact)] for
    those that are FALSE or CHANGED now: the message would repeat a claim the world no longer backs."""
    now = time.time() if now is None else now
    bad = []
    for name in _all():
        if re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", text, re.I):
            f = get(name, now, run)
            if not f.get("ok") or f.get("was"):
                bad.append((name, f))
    return bad


# A status claim in a message: the claims companion's pattern plus the words that slipped through on 2026-12-09
# ("merged and live", "it's live", "deployed").
_SAID = re.compile(r"\b(?:merged|deployed|shipped)\b|\b(?:and|now|is|are|it's|it is|went) live\b"
                   r"|\b\d[\d,]* (?:tests?|checks?) (?:pass|passed|ran|green|ok)\b", re.I)
_BACKED = re.compile(r"https?://|UNVERIFIED|NOT IN CONTEXT|\bnot (?:run|checked|verified|confirmed)\b|\bunchecked\b"
                     r"|\bI (?:guess|think|haven't checked|didn't check)\b|\bguess(?:ed)?\b", re.I)
_PR = re.compile(r"\bPR\s*#?(\d+)\b[^.\n]{0,24}?\b(merged|open|opened|closed)\b", re.I)


def _said(line: str) -> bool:
    from deck.companions.claims import CLAIM
    return bool(CLAIM.search(line) or _SAID.search(line))


def pr_state(repo: str, n: str, run=None) -> str:
    """merged, open or closed as GitHub has it now; '' when gh cannot say (offline, no auth, no such PR).
    The jq filter has no spaces or quotes, so the probe line reads the same in sh and in cmd."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo or ""):
        return ""
    run = run or (lambda c: subprocess.run(c, shell=True, capture_output=True, text=True, encoding="utf-8",
                                           errors="replace", timeout=PROBE_TIMEOUT, stdin=subprocess.DEVNULL))
    try:
        p = run(f"gh api repos/{repo}/pulls/{int(n)} --jq .state,.merged")
    except (OSError, subprocess.SubprocessError):
        return ""
    got = (p.stdout or "").split()
    if p.returncode or len(got) != 2 or got[0] not in ("open", "closed"):
        return ""
    return "merged" if got[1] == "true" else got[0]


def audit(text: str, repo: str = "", run=None) -> list:
    """Status lines of a message that are not backed: [{line, text, why}]. why is UNPROVED (no fact, command, link
    or UNVERIFIED label) or FALSE (with --repo: GitHub's state of a PR differs from what the line says)."""
    named = [n for n in _all()]
    rows = []
    for i, ln in enumerate(text.splitlines(), 1):
        if not ln.strip() or not _said(ln):
            continue
        prs = _PR.findall(ln) if repo else []
        wrong = []
        for n, said in prs:
            now = pr_state(repo, n, run)
            said = "open" if said.lower() == "opened" else said.lower()
            if now and now != said:
                wrong.append(f"PR {n}: says {said}, GitHub says {now}")
            elif not now:
                prs = []  # gh could not say: fall back to the proof rule
        if wrong:
            rows.append({"line": i, "text": ln.strip()[:120], "why": "FALSE", "detail": "; ".join(wrong)})
            continue
        if prs and not _said(_PR.sub("", ln)):
            continue  # every PR state on the line was just read from GitHub and agrees, and it says nothing else
        from deck.companions.claims import PROOF
        if PROOF.search(ln) or _BACKED.search(ln) or any(
                re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", ln, re.I) for n in named):
            continue
        rows.append({"line": i, "text": ln.strip()[:120], "why": "UNPROVED",
                     "detail": "add the `command` or link that shows it, or label it UNVERIFIED"})
    return rows


def main(a: list) -> int:
    now = time.time()
    if a[:1] == ["set"] and len(a) >= 2:
        from deck.base.args import flag
        rest = a[2:]
        cmd, half = flag(rest, "--probe"), flag(rest, "--half", "30m")
        if not cmd:
            print("deck fact set NAME --probe CMD [--half 30m] [TEXT]")
            return 2
        f = put(a[1], cmd, span(half), " ".join(rest), now)
        print(line(a[1], f, now))
        return 0
    if a[:1] == ["drop"] and len(a) == 2:
        d = _all()
        print(f"dropped {a[1]}" if d.pop(a[1], None) else f"no fact {a[1]}")
        _save(d)
        return 0
    if a[:1] == ["check"] and len(a) >= 2:
        from deck.base.args import flag
        repo = flag(a[2:], "--repo", "")
        if a[1] == "-":
            text = sys.stdin.read()
        else:
            with open(a[1], encoding="utf-8") as fh:
                text = fh.read()
        bad = check(text, now)
        for name, f in bad:
            print("STALE CLAIM " + line(name, f, now))
        loose = audit(text, repo)
        for r in loose:
            print(f"{r['why']} line {r['line']}: {r['text']}\n  {r['detail']}")
        print("facts named in it hold" if not bad else f"{len(bad)} claim(s) the world no longer backs")
        print("every status line is backed" if not loose else
              f"{len(loose)} status line(s) not backed: prove, link or label them before sending")
        return 1 if bad or loose else 0
    names = a[:1] or sorted(_all())
    if not names:
        print("no facts yet: deck fact set NAME --probe CMD [--half 30m] [TEXT]")
        return 0
    for n in names:
        f = get(n, now)
        print(line(n, f, now) if f else f"no fact {n}")
    return 0
