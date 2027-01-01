"""The context scheduler: how much context each session's work needs, which session should take a job, and when a
session should be swapped out for a fresh one. All by code, no model call.

Three rules, each a CPU idea:

- rebirth (ski rental): live.bloated with its fixed fresh start (3k card + 15k re-read). On Max's 33 real sessions
  (2026-12-07) it saved 48% of input-token cost where a fresh start sized to each task's working set saved 41%, so
  the fixed rule decides. need() is still measured and shown (`deck cpu`), and `deck cpu replay` keeps both.
- cold swap (context switch cost): the prompt cache lives about 5 minutes. A session whose cache went cold pays a full
  cache write (1.25) of its whole context on its next turn; a fresh start pays 1.25 of a fresh 18k. When the
  context is well past its need, swapping out is cheaper than resuming, so Deck says so.
- affinity (warm cache): a job goes to the session that already holds its files in a warm, unbloated context; when
  none does, a fresh session (or a pool worker) takes it.

`deck cpu` prints the table, `deck cpu place WORDS [--paths A,B]` picks the session, `deck cpu replay [DIR]`
measures the rebirth rules on real Claude Code transcripts.
"""
import json
import os
import time

CHARS = 4  # bytes per token, the same rough rate Deck uses elsewhere
CARD = 3000  # tokens of a card or handoff (live.bloated's handoff)
EDIT_GUESS = 1500  # tokens for a file that was edited but never read with a size
DEFAULT = 15000  # live.bloated's old fixed re-read: used when a session has no working set yet
FLOOR, CAP = 2000, 80000
RECENT_S = 90 * 60  # files touched in the last 90 minutes of the session's own activity count
TTL_S = 300  # prompt cache life
WRITE, READ = 1.25, 0.1


def need(rows: list, now: float = 0.0) -> int:
    """Tokens to re-read in a fresh context: rows are workset rows [(time, kind, path, size)]. Each path counts once
    at its last known size; only paths touched within RECENT_S of the session's last row count. No rows: DEFAULT."""
    if not rows:
        return DEFAULT
    last_t = max(r[0] for r in rows)
    size, edited = {}, set()
    for t, kind, path, n in rows:
        if t < last_t - RECENT_S:
            continue
        if n:
            size[path] = n
        if kind == "e":
            edited.add(path)
    tokens = sum(n // CHARS for n in size.values()) + EDIT_GUESS * len(edited - set(size))
    return max(FLOOR, min(CAP, tokens))


def need_of(sid: str) -> int:
    from deck.remember import workset
    return need(workset.rows_of(sid))


def fresh_cost(need_tokens: int) -> int:
    return CARD + need_tokens


def verdict(ctx: list, need_tokens: int, seen: float, now: float, at: float = 1.15) -> tuple:
    """(word, why) for one session. ctx: its context sizes per turn."""
    from deck.sessions import live
    if not ctx:
        return "idle", "no turn yet"
    cur, fresh = ctx[-1], fresh_cost(DEFAULT)  # the fixed rule decides; need_tokens is shown, not used (see top)
    if live.bloated(ctx, at=at):  # the fixed rule: 48% saved on Max's 33 real sessions, the task-sized need 41%
        return "rebirth", f"carrying {cur // 1000}k costs more than a fresh {fresh // 1000}k start"
    cold = seen and now - seen > TTL_S
    if cold and cur > 2 * fresh:
        save = int(WRITE * (cur - fresh))
        return "swap", f"cache cold: resuming rewrites {cur // 1000}k; a fresh start saves ~{save // 1000}k tokens"
    if cur > 3 * fresh:
        return "heavy", f"{cur // 1000}k held for a {fresh // 1000}k need"
    return "run", ("warm" if not cold else "cold, small")


def table(ram: dict, rows_of=None, now: float = 0.0) -> list:
    """One dict per session the live link knows: sid, state, ctx, need, fit, verdict, why."""
    from deck.remember import workset
    rows_of = rows_of or workset.rows_of
    now = now or time.time()
    out = []
    for sid, v in (ram.get("sessions") or {}).items():
        ctx = [int(x) for x in (v.get("ctxs") or ([v["ctx"]] if v.get("ctx") else []))]
        n = need(rows_of(sid), now)
        word, why = verdict(ctx, n, float(v.get("seen") or 0), now)
        if v.get("bloated") and word != "rebirth":
            word, why = "rebirth", "the live link marked it bloated at its last Stop"
        cur = ctx[-1] if ctx else 0
        out.append({"sid": sid, "state": v.get("state", ""), "ctx": cur, "need": n,
                    "fit": round(cur / fresh_cost(n), 1) if cur else 0.0, "verdict": word, "why": why})
    order = {"rebirth": 0, "swap": 1, "heavy": 2, "run": 3, "idle": 4}
    return sorted(out, key=lambda r: (order.get(r["verdict"], 5), -r["ctx"]))


def _words(text: str) -> set:
    import re
    return {w for w in re.findall(r"[a-z0-9_]{3,}", text.lower())}


def place(sessions: dict, paths: list, text: str = "", rows_of=None, now: float = 0.0) -> dict:
    """The session that holds this job's context warm, or fresh. sessions: {sid: {ctx, seen, bloated, status}}.
    Score: tokens of the job's files already in its context (by path, else by file-name words), doubled when its
    cache is warm; a bloated, held or archived session never takes it."""
    from deck.remember import workset
    rows_of = rows_of or workset.rows_of
    now = now or time.time()
    want_p = {p.replace("\\", "/").lstrip("./") for p in paths if p}
    want_w = _words(text)
    best = {"sid": "", "score": 0, "why": "no session holds this context: start fresh"}
    for sid, v in sessions.items():
        if v.get("bloated") or v.get("status") in ("held", "archived"):
            continue
        held = {}
        for _, _, path, n in rows_of(sid):
            held[path.replace("\\", "/")] = max(held.get(path, 0), n // CHARS or EDIT_GUESS)
        hit = {p: t for p, t in held.items()
               if p in want_p or any(p.endswith("/" + w) for w in want_p)
               or (want_w and _words(os.path.basename(p).rsplit(".", 1)[0]) & want_w)}
        if not hit:
            continue
        warm = now - float(v.get("seen") or 0) < TTL_S
        score = sum(hit.values()) * (2 if warm else 1)
        if score > best["score"]:
            best = {"sid": sid, "score": score, "files": sorted(hit)[:6],
                    "why": f"holds {len(hit)} of the job's files (~{sum(hit.values()) // 1000}k tokens), cache "
                           + ("warm" if warm else "cold")}
    return best


# ---------------- replay: the rules on real transcripts ----------------

def sessions_now(ram) -> dict:
    """Sessions for place(): the live link's (context sizes, warm caches), else the shared state's (a cloud session
    or a link that is down: no sizes, so only the files they touched decide)."""
    if ram is not None:
        return ram.get("sessions") or {}
    from deck.base import core
    out = {}
    for sid, se in (core.state().get("sessions") or {}).items():
        if se.get("status") in ("archived", "done", "gone"):
            continue
        out[sid] = {"ctx": [], "seen": 0, "bloated": False, "status": se.get("status", "working")}
    return out


def _claude_cloud(argv: list) -> tuple:
    """(ok, output) of `claude ARGV` (claude --cloud TASK / claude -p MSG --cloud ID), or (False, why). Claude Code
    docs, code.claude.com/docs/en/claude-code-on-the-web: --cloud with a task creates a cloud session for the current
    repo; -p MSG --cloud SESSION queues a message into a running cloud session and exits."""
    import shutil
    import subprocess
    exe = shutil.which("claude")
    if not exe or os.environ.get("DECK_NO_LAUNCH"):
        return False, "no claude CLI here" if not exe else "not run (DECK_NO_LAUNCH)"
    try:
        r = subprocess.run([exe, *argv], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    return r.returncode == 0, (r.stdout or r.stderr).strip()[-300:]


def dispatch(got: dict, words: str, cwd: str, cloud: bool = False) -> str:
    """Act on a placement. A chosen session is told the job: the live link, else a cloud session with a link gets it
    queued at once (claude -p --cloud), else mail it reads at its next prompt. No session fits: a fresh one starts:
    in the cloud (cloud=True, or this is a cloud container) by claude --cloud; on the desktop a terminal on the model
    and effort Deck's router picks. A cloud session starts on its environment's model: set it there with /model."""
    from deck.base import args, core
    from deck.handoff import fresh, route
    from deck.run import runner
    if got.get("sid"):
        try:
            out = live_call("tell", to=got["sid"], text=args.signed(words), wait_ms=3000)
        except OSError:
            out = {"code": 2}
        if not out.get("code"):
            return "told: " + str(out.get("text", ""))
        link = (core.state()["sessions"].get(got["sid"]) or {}).get("link") or ""
        if link:
            ok, said = _claude_cloud(["-p", args.signed(words), "--cloud", link])
            if ok:
                return f"queued into its cloud session ({link})"
        return "told by mail (read at its next prompt): " + core.change(
            "mail_add", sid=got["sid"], text=words, who=args.who())
    r = route.pick(words)
    card = (f"DECK JOB ({r['kind']}; routed to {r['arm']}: {r['how']}, {r['why']})\n{words}\n"
            "Start with `deck brief`; end with `deck handoff \"Done: ... Left: ... Watch: ...\"`.")
    md, run = fresh.save("job" + str(int(time.time())), card, cwd, r["model"], r["effort"])
    if cloud or runner.here() == "cloud":
        ok, said = _claude_cloud(["--cloud", card])
        if ok:
            return f"fresh cloud session started (set /model {r['model']} there if it differs): {said}"
        return f"fresh on {r['arm']}: claude --cloud did not start one ({said}); paste {md} into a new session"
    return f"fresh on {r['arm']}: " + fresh.launch(run)


def auto_place(args: dict) -> str:
    """A task just added: placed on the session holding its files (told by the live link, else by mail), when
    config "auto_place" is on. A fresh session is started for it only when auto_place is "fresh" (it opens a
    terminal on Max's PC). Logged either way, so Max sees where work went."""
    from deck.base import core, store
    s = core.state()
    t = next((x for x in reversed(s["tasks"]) if x["title"] == args.get("title")), None)
    if not t:
        return ""
    try:
        ram = live_call("state", wait_ms=1500).get("state", {})
    except OSError:
        ram = None
    got = place(sessions_now(ram), list(args.get("paths") or []), t["title"])
    words = (f"Deck placed task {t['id']} on you: {t['title']}. When your current work is done: deck start {t['id']}"
             if got.get("sid") else f"task {t['id']}: {t['title']}")
    if not got.get("sid") and store.config().get("auto_place") != "fresh":
        did = "no session holds its files; it waits for deck start (auto_place \"fresh\" would start one)"
    else:
        did = dispatch(got, words, (s["sessions"].get(got.get("sid") or "") or {}).get("cwd") or os.getcwd())
    core.change("log_add", text=f"auto place {t['id']}: {did}", who="deck")
    return did


def live_call(*a, **k):
    from deck.sessions import live
    return live.call(*a, **k)


def _turns(path: str) -> tuple:
    """(ctx per billed turn, [(turn, kind, path, size)]) from one Claude Code transcript."""
    from deck.sessions import live
    ctx, files, seen, pending = [], [], [], {}
    try:
        with open(path, "rb") as f:
            for ln in f:
                n = live._size(ln, seen) if b'"usage"' in ln else None
                if n is not None:
                    ctx.append(n)
                if b'"tool_use"' not in ln and b'"tool_result"' not in ln:
                    continue
                try:
                    msg = (json.loads(ln).get("message") or {})
                except ValueError:
                    continue
                for part in msg.get("content") or []:
                    if not isinstance(part, dict):
                        continue
                    if part.get("type") == "tool_use" and part.get("name") in ("Read", "Edit", "Write", "MultiEdit"):
                        fp = str((part.get("input") or {}).get("file_path") or "")
                        if fp:
                            pending[part.get("id")] = (fp, "r" if part["name"] == "Read" else "e")
                    elif part.get("type") == "tool_result" and part.get("tool_use_id") in pending:
                        fp, kind = pending.pop(part["tool_use_id"])
                        body = part.get("content")
                        size = len(json.dumps(body)) if kind == "r" else 0
                        files.append((len(ctx), kind, fp, size))
    except OSError:
        pass
    return ctx, files


def reread_at(files: list, i: int) -> int:
    """What a fresh session started after turn i really re-reads: the files touched up to i that are touched again
    after it, each at its last size before i (an oracle: it looks ahead; used only to score, never to decide)."""
    before, after = {}, set()
    for t, kind, path, n in files:
        if t <= i:
            before[path] = n or before.get(path, 0)
        else:
            after.add(path)
    return sum((before[p] // CHARS) if before[p] else EDIT_GUESS for p in after & before.keys())


def simulate(ctx: list, need_at=None, at: float = 1.15, files=None) -> dict:
    """Cache-read tokens a session pays as it ran (stay), and with a rebirth whenever live.bloated says so. A rebirth
    pays one handoff turn, then one fresh start at the write price: the system prompt (ctx[0]), the card and the
    re-read. need_at(turn) -> the re-read the rule assumes (None: the fixed DEFAULT). With files, the start is
    charged what it really re-reads (reread_at) instead of what the rule assumed: the honest score."""
    from deck.sessions import live
    stay = sum(READ * c for c in ctx)
    cost, base, shift, seen, births = 0.0, 0, 0, [], 0
    for i, c in enumerate(ctx):
        n = need_at(i) if need_at else DEFAULT
        cur = max(c - shift, 0) + (base if shift else 0)
        seen.append(cur)
        cost += READ * cur
        if len(seen) > 1 and i < len(ctx) - 1 and live.bloated(seen, handoff=CARD, reread=n, at=at):
            births += 1
            cost += READ * cur  # the handoff reply
            base = ctx[0] + CARD + (reread_at(files, i) if files is not None else n)
            shift = c
            cost += WRITE * base
            seen = [base]
    return {"stay": int(stay), "cost": int(cost), "births": births}


def transcripts(folder: str, limit: int = 200) -> list:
    paths = []
    for root, _, names in os.walk(folder):
        paths += [os.path.join(root, n) for n in names if n.endswith(".jsonl")]
    out = []
    for p in sorted(paths, key=lambda p: -os.path.getmtime(p))[:limit]:
        ctx, files = _turns(p)
        if len(ctx) >= 3:
            out.append((ctx, files))
    return out


def replay(folder: str, limit: int = 200, ats=(1.15,)) -> dict:
    """The fixed rule (and the task-sized need, for comparison) over up to limit transcripts, at each rebirth_at in
    ats. Each rule is scored twice: as it assumes (the re-read it budgets) and honest (what is really re-read)."""
    runs = transcripts(folder, limit)
    tot = {"sessions": len(runs), "stay": 0, "rows": []}
    for ctx, _ in runs:
        tot["stay"] += int(sum(READ * c for c in ctx))
    for at in ats:
        for rule in ("fixed", "need"):
            row = {"rule": rule, "at": at, "cost": 0, "honest": 0, "births": 0}
            for ctx, files in runs:
                def need_at(i, files=files):
                    return need([(float(t), k, fp, n) for t, k, fp, n in files if t <= i])
                na = need_at if rule == "need" else None
                a, h = simulate(ctx, na, at), simulate(ctx, na, at, files)
                row["cost"] += a["cost"]
                row["honest"] += h["cost"]
                row["births"] += a["births"]
            tot["rows"].append(row)
    return tot
