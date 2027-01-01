"""deck bank | deck protocol | deck packet: the commands of the context bank, and the bench that measures it.

Every number these commands print is measured here, from bytes: the bench runs the bank's own answer() over fixed
fixtures (a control with no repeats included) and over real Claude Code transcripts (`deck bank replay`).
"""
import glob
import json
import os
import random

from deck.run import bank, packet, protocol
from deck.base import core, store


def simulate(events) -> dict:
    """events: (context, key, text) in order, or (context, None, None) for a compaction. The bank's answers, in RAM."""
    seen, out = {}, {"outputs": 0, "repeats": 0, "in": 0, "out": 0, "same": 0, "diff": 0, "same_saved": 0,
                     "diff_saved": 0}
    for ctx, k, text in events:
        if k is None:
            seen = {c: v for c, v in seen.items() if c[0] != ctx}
            continue
        size = len(text.encode("utf-8", "replace"))
        out["outputs"] += 1
        out["in"] += size
        last = seen.get((ctx, k))
        got = None
        if last:
            out["repeats"] += 1
            got = bank.answer(last[0], text, bank.sha(text), last[1], 0)
        seen[(ctx, k)] = (text, (last[1] if last else 0) + 1)
        given = len(got.encode("utf-8", "replace")) if got is not None else size
        if got is not None and given < size:
            kind = "same" if last[0] == text else "diff"
            out[kind] += 1
            out[kind + "_saved"] += size - given
        else:
            given = size
        out["out"] += given
    return out


def fixtures(seed: int = 7) -> dict:
    """Four fixed sessions; the last has no command run twice (the control: the bank must save 0 there)."""
    rnd = random.Random(seed)
    tests = [f"test_{i:03d} ({'deck.tests.T' + str(i % 9)}) ... ok" for i in range(280)]
    runs = []
    for r in range(4):
        body = list(tests)
        if r == 2:
            body[137] = body[137].replace("ok", "FAIL")
        runs.append("\n".join(body + ["-" * 70, f"Ran 280 tests in {40 + rnd.random() * 9:.3f}s",
                                      "FAILED (failures=1)" if r == 2 else "OK"]))
    status = "\n".join(["On branch main", "Changes not staged for commit:"] +
                       [f"\tmodified:   deck/file_{i}.py" for i in range(30)])
    logs, growing = [], [f"2026-12-06 09:{i // 60:02d}:{i % 60:02d} worker step {i} done" for i in range(200)]
    for r in range(4):
        growing = growing[5:] + [f"2026-12-06 10:00:{r * 5 + j:02d} worker step {200 + r * 5 + j} done" for j in range(5)]
        logs.append("\n".join(growing))
    unique = ["\n".join(f"{rnd.getrandbits(64):016x} line {i}" for i in range(60)) for _ in range(5)]
    sets = {"test suite run 4 times (one run fails)": [("a", "pytest", x) for x in runs],
            "git status run 5 times, unchanged": [("b", "git status", status)] * 5,
            "tail -200 of a growing log, 4 times": [("c", "tail", x) for x in logs],
            "control: 5 different commands, no repeats": [("d", f"cmd{i}", x) for i, x in enumerate(unique)]}
    return {name: simulate(ev) for name, ev in sets.items()}


def transcripts(where: list) -> list:
    paths = []
    for w in where or [os.path.join(os.path.expanduser("~"), ".claude", "projects")]:
        if os.path.isdir(w):
            paths += glob.glob(os.path.join(glob.escape(w), "**", "*.jsonl"), recursive=True)
        elif os.path.isfile(w):
            paths.append(w)
    return sorted(set(paths))


def events_of(path: str) -> list:
    """The Bash/PowerShell outputs of one transcript, in order, with its compactions."""
    uses, ev = {}, []
    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return []
    with f:
        for ln in f:
            try:
                row = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            if row.get("isCompactSummary") or row.get("subtype") == "compact_boundary":
                ev.append((path, None, None))
                continue
            msg = row.get("message")
            if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
                continue
            for part in msg["content"]:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "tool_use" and part.get("name") in ("Bash", "PowerShell"):
                    uses[part.get("id")] = (part["name"], str((part.get("input") or {}).get("command") or ""),
                                            str(row.get("cwd") or ""))
                elif part.get("type") == "tool_result" and part.get("tool_use_id") in uses:
                    tool, cmd, cwd = uses.pop(part["tool_use_id"])
                    tr = row.get("toolUseResult")
                    if isinstance(tr, dict) and ("stdout" in tr or "stderr" in tr):
                        text = bank.shell_text(tr)
                    else:
                        c = part.get("content")
                        text = c if isinstance(c, str) else "\n".join(
                            x.get("text", "") for x in c or [] if isinstance(x, dict))
                    if cmd.strip():
                        ev.append((path, bank.key(tool, cmd, cwd), text))
    return ev


def replay(where: list) -> dict:
    paths = transcripts(where)
    ev = [e for p in paths for e in events_of(p)]
    got = simulate(ev)
    got["transcripts"] = len(paths)
    return got


def _pct(saved: int, whole: int) -> str:
    return f"{100 * saved / whole:.1f}%" if whole else "n/a"


def line(name: str, r: dict) -> str:
    saved = r["in"] - r["out"]
    return (f"{name}: {r['outputs']} outputs ({r['repeats']} repeats), {r['in']:,} bytes -> {r['out']:,} "
            f"({saved:,} kept out, {_pct(saved, r['in'])}); same {r['same']} (-{r['same_saved']:,}), "
            f"changed-only {r['diff']} (-{r['diff_saved']:,})")


def run(cmd: str, a: list, as_json: bool) -> int:
    p = print
    if cmd == "bank":
        sub = a[0] if a else ""
        if sub == "get" and len(a) > 1:
            text = bank.get(a[1])
            if text is not None:  # the quality test of the bank: the pointer was not enough, the whole text came back
                bank.record("reopened", 0, len(text.encode("utf-8", "replace")))
            if text is None:
                p(f"deck bank: no single blob starts with {a[1]} (give 8 or more hex characters)")
                return 2
            p(text, end="" if text.endswith("\n") else "\n")
        elif sub == "bench":
            got = fixtures()
            if as_json:
                p(json.dumps(got, indent=1))
            else:
                p("\n".join(line(k, v) for k, v in got.items()))
        elif sub == "replay":
            got = replay(a[1:])
            if as_json:
                p(json.dumps(got, indent=1))
            else:
                p(f"{got['transcripts']} transcripts")
                p(line("shell outputs", got))
        elif sub == "prune":
            p(f"{bank.prune()} old blobs removed")
        elif sub == "forget" and len(a) > 1:
            p(f"{bank.forget(a[1])} contexts of {a[1][:8]} forgotten")
        elif sub in ("", "--json"):
            led = bank.ledger()
            if as_json:
                p(json.dumps(led, indent=1))
                return 0
            if not led:
                p("bank: nothing banked yet")
            back = led.pop("reopened", {}).get("n", 0)
            for k, v in sorted(led.items()):
                p(f"{k}: {v['n']} times, {v['in']:,} bytes in, {v['out']:,} given"
                  + (f", {v['in'] - v['out']:,} kept out of context ({_pct(v['in'] - v['out'], v['in'])})"
                     if v["in"] else ""))
            kept = sum(v["in"] - v["out"] for v in led.values())
            if kept:
                from deck import calib
                p(f"kept out: ~{calib.tokens(kept):,} tokens once ({calib.ratio()[1]}; bytes taken as characters); "
                  "each later turn would have re-read them: deck effects TRANSCRIPT prices that exactly")
            answers = sum(v["n"] for k, v in led.items() if k in ("same", "diff"))
            if answers:
                p(f"quality: {back} of {answers} bank answers reopened with deck bank get (the pointer or diff was "
                  "not enough)")
        else:
            p("deck bank [get HASH | bench | replay [TRANSCRIPT|DIR]... | prune | forget SID] [--json]")
            return 2
        return 0
    if cmd == "protocol":
        sub = a[0] if a else ""
        if sub == "set" and len(a) > 1:
            name = protocol.put(a[1], a[3] if len(a) > 3 and a[2] == "--name" else "")
            body = protocol.text(name)
            p(f"protocol {name} in force ({len(body.encode()):,} bytes, sha {protocol.stamp(body)}); every session "
              "start gives it whole" + ("; numbers in answers are checked at each stop" if protocol.wants_audit(body)
                                        else ""))
        elif sub == "show":
            body = protocol.text(a[1] if len(a) > 1 else "")
            p(body.rstrip() if body else "no protocol in force")
        elif sub == "off":
            protocol.off()
            p("no protocol in force")
        elif sub == "use" and len(a) > 1:
            protocol.use(a[1])
            p(f"protocol {a[1]} in force")
        elif sub == "audit" and len(a) > 2:
            with open(a[1], encoding="utf-8") as f:
                answer = f.read()
            bad = protocol.unsourced(answer, protocol.transcript_sources(a[2]) + "\n" + protocol.text())
            p("every number has a source" if not bad else "no source for: " + ", ".join(bad))
            return 1 if bad else 0
        elif not sub:
            act = protocol.active()
            p(f"in force: {act} ({len(protocol.text().encode()):,} bytes)" if act else "no protocol in force")
            others = [n for n in protocol.names() if n != act]
            if others:
                p("kept: " + ", ".join(others))
            new = [n for n in protocol.shipped() if n not in protocol.names()]
            if new:
                p("shipped with deck: " + ", ".join(new) + " (deck protocol use NAME)")
        else:
            p("deck protocol [set FILE [--name N] | show [N] | use N | off | audit ANSWER TRANSCRIPT]")
            return 2
        return 0
    if cmd == "packets":
        for r in packet.index():
            p(f"{r['id']:>5} {r['t']} {r.get('task') or '-':>5} {r['why']}")
        return 0
    if cmd == "packet":
        sub = a[0] if a else ""
        s = core.state()
        if sub == "save":
            pid, msg = packet.save(s, _sid(), " ".join(a[1:]) or "asked", force="--force" in a)
            p(msg)
            return 0 if pid or msg.startswith("no packet") else 1
        if sub == "check" and len(a) > 1:
            p(packet.check(a[1], s))
            return 0
        if sub and sub[0] in "Pp" and sub[1:].isdigit():
            p(packet.read(sub).rstrip())
            return 0
        if sub:
            p("deck packet [save [WHY] [--force] | check ID | ID]   (no argument: the packet the state makes now)")
            return 2
        text, _, bad = packet.build(s, _sid(), "asked")
        p(text)
        if bad:
            p("QUALITY TESTS FAILED: " + "; ".join(bad))
            return 1
        return 0
    raise KeyError(cmd)


def _sid() -> str:
    from deck.base import args
    return args.sid()


def after(cmd: str, sid: str) -> str:
    """A done task, a handoff or a decision moves the state: a packet if anything binding changed."""
    if cmd not in ("done", "handoff", "decide") or store.config().get("packets", True) is False:
        return ""
    pid = packet.checkpoint(sid, {"done": "a task was done", "handoff": "a handoff",
                                  "decide": "a decision"}[cmd])
    return f"state packet {pid} saved (deck packet {pid})" if pid else ""
