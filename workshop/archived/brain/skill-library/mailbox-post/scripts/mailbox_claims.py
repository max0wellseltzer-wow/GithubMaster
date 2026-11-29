"""mailbox_claims - who claimed which job on the Claude mailbox issue, from saved comments (read-only, never posts).

    gh api --paginate "repos/<owner>/<repo>/issues/41/comments?per_page=100" > comments.json
    python mailbox_claims.py comments.json [--job C4] [--job-re REGEX] [--all]
    python mailbox_claims.py --selftest

Accepts `gh api --paginate` output (one or several concatenated JSON arrays) or `gh issue view --json comments`
({"comments": [...]}). For each comment it reads the FROM and TOPIC header lines (markdown ** tolerated; no TOPIC ->
the first non-empty line), finds job ids in the TOPIC (default regex: C1-C10 cloud jobs, B4, GT37, D160, E77, W3), and
classifies the TOPIC as LANDED, RELEASED, DONE, CLAIMED or MENTION (MENTION does not change a job's state).
Prints one line per job: latest state, holder, time, comment url; CONFLICT when a second holder claims a job someone
else still holds. E-mail-shaped text is redacted from everything printed. Exit 0, or 3 when any CONFLICT exists.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

JOB_RE = r"\b(?:C|B|D|E|GT|W)\d{1,3}\b"
STATES = [("LANDED", re.compile(r"\bLANDED\b|\blanded\b|\bmerged\b", re.I)),
          ("RELEASED", re.compile(r"releas|\bdropping\b|unclaim|giving up|no longer|abandon|hand(?:ing)? (?:it )?back", re.I)),
          ("DONE", re.compile(r"\bDONE\b|ready to land|\bfinished\b", re.I)),
          ("CLAIMED", re.compile(r"\bclaim|\btaking\b|I'?ll take|\bmine\b|\bstarting\b|working on", re.I))]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def header(body: str, key: str):
    m = re.search(rf"^[\s*_>]*{key}:[\s*_]*(.*?)\s*$", body, re.M)
    return m.group(1).strip("* ") if m and m.group(1).strip("* ") else None


def topic_of(body: str) -> str:
    t = header(body, "TOPIC")
    if t:
        return t
    return next((ln.strip() for ln in body.splitlines() if ln.strip()), "")


def classify(topic: str) -> str:
    for name, rx in STATES:
        if rx.search(topic):
            return name
    return "MENTION"


def load(path: Path) -> list:
    text = Path(path).read_text(encoding="utf-8-sig").strip()
    if text.startswith("{"):
        data = json.loads(text)
        raw = data.get("comments", [])
    else:
        raw, dec, i = [], json.JSONDecoder(), 0
        while i < len(text):                      # gh --paginate writes [..][..] back to back
            chunk, j = dec.raw_decode(text, i)
            raw.extend(chunk)
            i = j
            while i < len(text) and text[i] in " \r\n\t":
                i += 1
    out = []
    for c in raw:
        out.append({"body": c.get("body") or "",
                    "time": c.get("created_at") or c.get("createdAt") or "",
                    "user": (c.get("user") or c.get("author") or {}).get("login", "?"),
                    "url": c.get("html_url") or c.get("url") or ""})
    out.sort(key=lambda c: c["time"])
    return out


def track(comments: list, job_re: str = JOB_RE) -> tuple:
    rx = re.compile(job_re)
    jobs: dict = {}
    conflicts = []
    for c in comments:
        topic = topic_of(c["body"])
        ids = sorted(set(rx.findall(topic)))
        state = classify(topic)
        holder = header(c["body"], "FROM") or f"user {c['user']}"
        for j in ids:
            cur = jobs.get(j)
            if state == "MENTION":
                if cur is None:
                    jobs[j] = {"state": "MENTION", "holder": holder, "time": c["time"], "url": c["url"], "topic": topic}
                continue
            if state == "CLAIMED" and cur and cur["state"] == "CLAIMED" and cur["holder"] != holder:
                conflicts.append((j, cur["holder"], holder, c["time"]))
            jobs[j] = {"state": state, "holder": holder, "time": c["time"], "url": c["url"], "topic": topic}
    return jobs, conflicts


def redact(s: str) -> str:
    return EMAIL.sub("<email>", s)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(prog="mailbox_claims")
    ap.add_argument("comments")
    ap.add_argument("--job", action="append", default=[])
    ap.add_argument("--job-re", default=JOB_RE)
    ap.add_argument("--all", action="store_true", help="also list jobs only ever MENTIONed")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    p = Path(a.comments)
    if not p.exists():
        print(f"no file {p}")
        return 2
    jobs, conflicts = track(load(p), a.job_re)
    for j in sorted(jobs, key=lambda k: jobs[k]["time"]):
        r = jobs[j]
        if a.job and j not in a.job:
            continue
        if r["state"] == "MENTION" and not a.all and not a.job:
            continue
        print(redact(f"{j:6s} {r['state']:8s} {r['time'][:16]}  {r['holder'][:45]}  | {r['topic'][:90]}  {r['url']}"))
    for j, old, new, t in conflicts:
        if not a.job or j in a.job:
            print(redact(f"CONFLICT {j}: claimed by {new[:40]} at {t[:16]} while held by {old[:40]}"))
    return 3 if conflicts else 0


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="mbclaims_"))

    def com(t, body, login="max", api=True):
        return ({"created_at": t, "body": body, "user": {"login": login}, "html_url": f"u/{t}"} if api else
                {"createdAt": t, "body": body, "author": {"login": login}, "url": f"u/{t}"})

    page1 = [com("2026-10-11T10:00:00Z", "FROM: cloud/a\nTO: ALL\nTOPIC: taking C3 - please pick another\nNEEDS: nothing"),
             com("2026-10-11T11:00:00Z", "**FROM:** cloud/b\n**TOPIC:** claiming C3 and C4\nNEEDS: nothing")]
    page2 = [com("2026-10-11T12:00:00Z", "FROM: cloud/a\nTOPIC: releasing C3, not needed\nNEEDS: nothing"),
             com("2026-10-12T09:00:00Z", "FROM: pc/max-a1\nTOPIC: LANDED C4 as 555da70, write me at a.b@example.com\n"),
             com("2026-10-12T10:00:00Z", "no header here, mentions C9 in passing"),
             com("2026-10-12T11:00:00Z", "FROM: cloud/c\nTOPIC: a note about C4's file sizes")]
    f = d / "c.json"
    f.write_text(json.dumps(page1) + json.dumps(page2), encoding="utf-8")
    jobs, conflicts = track(load(f))
    ok["concatenated --paginate pages are read"] = len(load(f)) == 6
    ok["a second holder claiming a held job is a CONFLICT"] = [(c[0], c[1], c[2]) for c in conflicts] == [
        ("C3", "cloud/a", "cloud/b")]
    ok["markdown **FROM:** header is read; a later mention keeps LANDED"] = jobs["C4"]["state"] == "LANDED" and jobs["C4"]["holder"] == "pc/max-a1"
    ok["release is the latest state of C3"] = jobs["C3"]["state"] == "RELEASED"
    ok["no TOPIC -> first line; a mention does not change state"] = jobs["C9"]["state"] == "MENTION"
    ok["LANDED outranks CLAIMED words in the same topic"] = classify("LANDED C4 (claimed earlier)") == "LANDED"
    ok["the D/GT/B ids are jobs too"] = sorted(re.findall(JOB_RE, "D160 claimed, GT37, B4; not D 5 or ABC12")) == [
        "B4", "D160", "GT37"]
    ok["e-mail text is redacted"] = redact("write me at a.b@example.com") == "write me at <email>"
    g = d / "view.json"
    g.write_text(json.dumps({"comments": [com("2026-10-11T10:00:00Z", "FROM: x\nTOPIC: taking W3", api=False)]}),
                 encoding="utf-8")
    ok["gh issue view --json comments shape is read"] = track(load(g))[0]["W3"]["state"] == "CLAIMED"
    ok["CLI exits 3 on a conflict"] = main([str(f)]) == 3
    ok["a missing file exits 2"] = main([str(d / "nope.json")]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main())
