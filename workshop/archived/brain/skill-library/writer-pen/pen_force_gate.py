"""pen_force_gate.py - the gate in front of any forced pen claim or release: it says ALLOW only when a mailbox (#41)
comment, at least 15 minutes old, written after the current claim began, addressed to the holder and about the pen,
gives notice. Otherwise REFUSED, naming the holder, how long they have held it and their last activity. Read-only:
it reads the pen's chain and saved comments, prints the force command on ALLOW, and never runs it.

    gh api --paginate "repos/<owner>/<repo>/issues/41/comments?per_page=100" > comments.json
    python pen_force_gate.py --chain <repo>/shared/writer.chain.jsonl --comments comments.json --notice 6196710025 --action release --by "max-a1" [--label "<work>"] [--min-age 15] [--now ISO]
    python pen_force_gate.py --selftest

--notice takes the comment's number (the issuecomment-N in its URL) or the URL. Exit 0 ALLOW, 1 REFUSED,
2 bad input, 3 the pen is FREE (nothing to force: claim normally). ALLOW is necessary, not sufficient: writer-pen's
hard stop still asks for the holder's or Max's OK, quoted in the label.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path


def read_chain(path: Path) -> list[dict]:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(ln))
        except json.JSONDecodeError:
            continue
    return out


def holder(entries: list[dict]) -> dict | None:
    """The open claim {label, since, last} or None. OVERRIDE with action=release is a forced release; any other
    OVERRIDE is a forced claim (the tv_core.writer convention)."""
    cur = None
    for e in entries:
        kind, body = e.get("kind"), e.get("body", {})
        t = datetime.fromisoformat(e["time_utc"])
        if kind == "CLAIM" or (kind == "OVERRIDE" and body.get("action") != "release"):
            cur = {"label": body.get("label", "?"), "since": t}
        elif kind in ("RELEASE", "OVERRIDE"):
            cur = None
    if cur and entries:
        cur["last"] = datetime.fromisoformat(entries[-1]["time_utc"])
    return cur


def load_comments(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8").strip()
    dec, i, out = json.JSONDecoder(), 0, []
    while i < len(text):
        obj, j = dec.raw_decode(text, i)
        out.extend(obj["comments"] if isinstance(obj, dict) else obj)
        i = j
        while i < len(text) and text[i].isspace():
            i += 1
    return out


def find_notice(comments: list[dict], notice: str) -> dict | None:
    m = re.search(r"(\d{6,})\s*$", notice.strip())
    key = m.group(1) if m else notice.strip()
    for c in comments:
        url = c.get("url") or c.get("html_url") or ""
        if url.endswith("issuecomment-" + key) or str(c.get("id", "")) == key:
            return c
    return None


def tokens(label: str) -> list[str]:
    first = label.split()[0] if label.split() else ""
    return [t for t in dict.fromkeys([first, label.strip()]) if len(t) >= 4]


def gate(entries: list[dict], comments: list[dict], notice: str | None, now: datetime,
         min_age: timedelta) -> tuple[int, list[str]]:
    h = holder(entries)
    if h is None:
        return 3, ["FREE   the pen is not held - nothing to force; claim it normally"]
    held = now - h["since"]
    lines = [f"HOLDER {h['label']!r} since {h['since']:%Y-%m-%d %H:%M}Z (held {held.total_seconds() / 60:.0f} min); "
             f"last pen activity {h['last']:%Y-%m-%d %H:%M}Z"]
    why = []
    c = find_notice(comments, notice) if notice else None
    if not notice:
        why.append("no --notice: name the #41 comment that told the holder (writer-pen: ask before you force)")
    elif c is None:
        why.append(f"notice {notice} is not among the saved comments (save them again, or check the id)")
    else:
        t = datetime.fromisoformat((c.get("createdAt") or c.get("created_at") or "").replace("Z", "+00:00"))
        body = c.get("body") or ""
        if t < h["since"]:
            why.append(f"notice was posted {t:%m-%d %H:%M}Z, before this claim began - it was about an earlier holder")
        if now - t < min_age:
            why.append(f"notice is {(now - t).total_seconds() / 60:.0f} min old; wait until it is "
                       f"{min_age.total_seconds() / 60:.0f} min old")
        if not any(tok.lower() in body.lower() for tok in tokens(h["label"])):
            why.append(f"notice does not name the holder ({' or '.join(repr(x) for x in tokens(h['label'])) or 'label too short'})")
        if not re.search(r"\bpen\b|\bwriter\b", body, re.I):
            why.append("notice does not mention the pen / writer")
    if why:
        return 1, lines + ["REFUSED " + w for w in why]
    url = c.get("url") or c.get("html_url") or notice
    return 0, lines + [f"ALLOW  notice {url} ({(now - t).total_seconds() / 60:.0f} min old, names the holder)"]


def command(action: str, by: str, label: str, url: str) -> str:
    if action == "claim":
        return f'python -m tv_core.writer claim "{label} - force after notice {url}" --force'
    return f'python -m tv_core.writer release --force --by "{by} after notice {url}"'


def _selftest() -> bool:
    d = Path(tempfile.mkdtemp(prefix="pengate_"))

    def e(t, kind, **body):
        return {"kind": kind, "time_utc": f"2026-10-15T{t}:00+00:00", "body": body}

    chain = [e("10:00", "CLAIM", label="a"), e("10:05", "RELEASE"),
             e("17:45", "CLAIM", label="max-a1 merge-all-branches")]
    cp = d / "writer.chain.jsonl"
    cp.write_text("\n".join(json.dumps(x) for x in chain) + "\n{torn", encoding="utf-8")
    base = "https://github.com/o/r/issues/41#issuecomment-"
    comments = [
        {"createdAt": "2026-10-15T20:30:00Z", "url": base + "1000001",
         "body": "FROM: pc/skills-sync\nTO: max-a1\nTOPIC: may I take the pen? held since 17:45"},
        {"createdAt": "2026-10-15T20:50:00Z", "url": base + "1000002", "body": "TO: max-a1\nTOPIC: pen, please?"},
        {"createdAt": "2026-10-15T16:00:00Z", "url": base + "1000003", "body": "TO: max-a1\nTOPIC: the pen"},
        {"createdAt": "2026-10-15T20:00:00Z", "url": base + "1000004", "body": "TO: ALL\nTOPIC: the pen is stuck"},
        {"createdAt": "2026-10-15T20:00:00Z", "url": base + "1000005", "body": "TO: max-a1\nTOPIC: landed D161"},
    ]
    cf = d / "c.json"
    cf.write_text(json.dumps(comments[:2]) + json.dumps({"comments": comments[2:]}), encoding="utf-8")
    entries, cs = read_chain(cp), load_comments(cf)
    now = datetime(2026, 10, 15, 20, 56, tzinfo=timezone.utc)
    m15 = timedelta(minutes=15)
    ok = {}
    h = holder(entries)
    ok["holder read from the chain (torn tail skipped)"] = h is not None and h["label"] == "max-a1 merge-all-branches"
    code, lines = gate(entries, cs, None, now, m15)
    ok["no notice -> REFUSED, holder named"] = code == 1 and "max-a1 merge-all-branches" in lines[0] and "held 191 min" in lines[0]
    code, lines = gate(entries, cs, base + "1000001", now, m15)
    ok["26-min-old notice to the holder about the pen -> ALLOW"] = code == 0 and lines[-1].startswith("ALLOW")
    code, lines = gate(entries, cs, "1000002", now, m15)
    ok["6-min-old notice -> REFUSED (wait)"] = code == 1 and any("6 min old" in x for x in lines)
    code, lines = gate(entries, cs, "1000003", now, m15)
    ok["notice from before the claim -> REFUSED"] = code == 1 and any("before this claim began" in x for x in lines)
    code, lines = gate(entries, cs, "1000004", now, m15)
    ok["notice not naming the holder -> REFUSED"] = code == 1 and any("does not name the holder" in x for x in lines)
    code, lines = gate(entries, cs, "1000005", now, m15)
    ok["notice not about the pen -> REFUSED"] = code == 1 and any("does not mention the pen" in x for x in lines)
    code, _ = gate(entries, cs, "9999999", now, m15)
    ok["unknown notice id -> REFUSED"] = code == 1
    freed = entries + [{"kind": "OVERRIDE", "time_utc": "2026-10-15T20:57:00+00:00", "body": {"action": "release"}}]
    ok["forced release frees the pen -> FREE (3)"] = gate(freed, cs, "1000001", now, m15)[0] == 3
    forced_claim = freed + [{"kind": "OVERRIDE", "time_utc": "2026-10-15T20:58:00+00:00", "body": {"label": "zed-9 x"}}]
    ok["a forced claim is a holder"] = holder(forced_claim)["label"] == "zed-9 x"
    ok["command quotes the notice"] = "release --force --by \"max-a1 after notice u\"" in command("release", "max-a1", "", "u")
    for k, good in ok.items():
        print(("PASS " if good else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--chain")
    ap.add_argument("--comments")
    ap.add_argument("--notice")
    ap.add_argument("--action", choices=("claim", "release"), default="release")
    ap.add_argument("--by", default="<who>")
    ap.add_argument("--label", default="<work>")
    ap.add_argument("--min-age", type=float, default=15.0)
    ap.add_argument("--now")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.chain or not a.comments:
        ap.print_usage()
        return 2
    try:
        entries, cs = read_chain(Path(a.chain)), load_comments(Path(a.comments))
    except (OSError, ValueError) as exc:
        print(f"BAD INPUT {exc}")
        return 2
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    code, lines = gate(entries, cs, a.notice, now, timedelta(minutes=a.min_age))
    print("\n".join(lines))
    if code == 0:
        url = find_notice(cs, a.notice)
        print("then, after the holder's or Max's OK (writer-pen hard stop):")
        print("  " + command(a.action, a.by, a.label, (url.get("url") or url.get("html_url")) if url else a.notice))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
