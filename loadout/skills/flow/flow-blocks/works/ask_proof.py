"""ask-proof's engine: every ask gets a command that proves it, and a proof that passed before the work began is a sham.

    mine      ASKS.json: the asks in the goal, or in the file --set asks=<file>, numbered (finish-everything's parser)
    attached  gate: PROOFS.json [{"n", "proof": command, "says": text it must print}] or {"n", "blocked": why, "unblock": what would},
              one row for every ask
    prove     each proof is run now and in the repo as commit `base` had it: DONE only when it holds now and did not
              hold then. SHAM: it held already, so it proves nothing. PROVEN.md is the table
"""

from __future__ import annotations

import sys

from workkit import SKILLS, Bench, Job, broken, copy_of, done, git, main, sh, tail

sys.path.insert(0, str(SKILLS / "finish-everything"))
import literal_parse  # noqa: E402


def mine(job: Job) -> None:
    source = job.vars.get("asks", "")
    text = (job.repo / source).read_text(encoding="utf-8") if source else job.goal
    asks = [str(a).strip() for a in literal_parse.parse(text)["asks"] if len(str(a).split()) > 1]
    if not asks:
        done("refused", "no ask found: give the owner's own words as the goal, or --set asks=<file>")
    job.save("ASKS.json", [{"n": n, "ask": a} for n, a in enumerate(asks, 1)])
    base = git(job.repo, "rev-parse", "--verify", "-q", job.var("base", "HEAD") + "^{commit}").strip()
    if not base:
        broken("no commit to hold the work against: make one first (git add -A && git commit)")
    job.save("sealed/base.txt", base)                    # HEAD moves when the work is committed; the start does not
    job.hold("ASKS.json", "sealed/base.txt")
    done("done", *[f"{n}. {a}" for n, a in enumerate(asks, 1)], f"{len(asks)} asks")


def attached(job: Job) -> None:
    asks, rows = job.rows("ASKS.json", "n", "ask"), job.rows("PROOFS.json", "n")
    by = {r["n"]: r for r in rows}
    bad = [f"ask {a['n']} has no row: {a['ask'][:80]}" for a in asks if a["n"] not in by]
    for r in rows:
        if r.get("blocked"):
            bad += [f"ask {r['n']}: blocked, but nothing says what would unblock it"] * (not r.get("unblock"))
        elif not r.get("proof") or not r.get("says"):
            bad.append(f"ask {r['n']}: needs a `proof` command and what it `says`, or `blocked` and `unblock`")
        elif not r.get("keep"):                              # run here, where ignored files and installed packages are too
            code, said, _ = job.sh(r["proof"])
            bad += [f"ask {r['n']}: `{r['proof']}` holds already, before any work: a rule to keep is \"keep\": true"] * (code == 0 and str(r["says"]) in said)
    if not bad:
        job.save("sealed/proofs.json", {str(r["n"]): r.get("proof") for r in rows})
    done("refused" if bad else "done", *bad, f"{len(asks)} asks, {len(rows)} rows, {len(bad)} faults")


def prove(job: Job) -> None:
    asks, by = job.rows("ASKS.json", "n", "ask"), {r["n"]: r for r in job.rows("PROOFS.json", "n")}
    base, table, open_ = job.text("sealed/base.txt").strip(), [], 0
    first = job.load("sealed/proofs.json")
    with copy_of(job.repo, base) as then:
        for a in asks:
            r = by.get(a["n"], {})
            if r.get("blocked"):
                table.append((a["n"], "BLOCKED", a["ask"], f"{r['blocked']}; unblocks: {r.get('unblock')}"))
                continue
            code, said, _ = job.sh(r.get("proof") or "exit 1")
            holds = code == 0 and str(r.get("says")) in said
            if holds:
                old = sh(r["proof"], then)
                then_too = old[0] == 0 and str(r["says"]) in old[1]
                holds = "KEPT" if r.get("keep") and then_too else "SHAM" if then_too else "DONE"
            state = holds or "NOT DONE"
            open_ += state not in ("DONE", "KEPT")
            why = {"KEPT": f"`{r.get('proof')}` held before and holds now", "DONE": f"`{r.get('proof')}`", "SHAM": f"`{r.get('proof')}` held at {base} too, before the work",
                   "NOT DONE": f"`{r.get('proof')}` said: {tail(said, 1)[:120]}"}[state]
            why += " (not the proof that was seen red at the start)" * (first.get(str(a["n"])) != r.get("proof"))
            table.append((a["n"], state, a["ask"], why))
    job.save("PROVEN.md", "| # | State | Ask | Proof |\n|---|---|---|---|\n" + "".join(
        f"| {n} | {s} | {ask.replace('|', '/')} | {why.replace('|', '/')} |\n" for n, s, ask, why in table))
    lines = [f"{s:<8} {n}. {ask[:70]}: {why}" for n, s, ask, why in table]
    done("fail" if open_ else "pass", *lines, f"{sum(s == 'DONE' for _, s, _, _ in table)} done, {open_} open, "
         f"{sum(s == 'BLOCKED' for _, s, _, _ in table)} blocked")


def selftest() -> int:
    b = Bench("ask_proof", {"a.txt": "old\n"}, goal="Write new into a.txt. Add a file named b.txt. Keep the word old in a.txt.")
    b.expect("three sentences", mine, "done", "3 asks")
    b.job.save("PROOFS.json", [{"n": 1, "proof": "python -c \"print(open('a.txt').read())\"", "says": "new"}])
    b.expect("an ask with no row", attached, "refused", "ask 2 has no row")
    rows = [{"n": 1, "proof": "python -c \"print(open('a.txt').read())\"", "says": "new"},
            {"n": 2, "proof": "python -c \"print(open('b.txt').read())\"", "says": "b"},
            {"n": 3, "proof": "python -c \"print(open('a.txt').read())\"", "says": "old"}]
    b.job.save("PROOFS.json", [*rows[:2], {"n": 3, "blocked": "his call"}])
    b.expect("blocked with no way out", attached, "refused", "unblock")
    b.job.save("PROOFS.json", rows)
    b.expect("a proof that holds before any work", attached, "refused", "ask 3: ")
    b.job.save("PROOFS.json", [*rows[:2], {**rows[2], "keep": True}])
    b.expect("a row for each", attached, "done")
    b.job.save("PROOFS.json", rows)
    b.expect("nothing done yet", prove, "fail", "NOT DONE 1.")
    b.write({"a.txt": "old new\n", "b.txt": "b\n"})
    b.expect("a proof that held before the work", prove, "fail", "SHAM     3.")
    b.job.save("PROOFS.json", [*rows[:2], {"n": 3, "proof": "python -c \"t=open('a.txt').read(); assert 'old' in t and 'new' in t; print('both')\"", "says": "both"}])
    b.expect("three real proofs", prove, "pass", "3 done")
    b.job.save("PROOFS.json", [*rows[:2], {"n": 3, "blocked": "his call", "unblock": "his yes"}])
    b.expect("two done, one waits for the owner", prove, "pass", "1 blocked")
    return b.end()


if __name__ == "__main__":
    main({"mine": mine, "attached": attached, "prove": prove}, selftest)
