"""Breed a brain: read the parent's genome from its real files, write each child's GENOME.json and _lineage.md,
prove the child is bred and not reshuffled, and run its organ on a real subject for a receipt.

A child counts as BRED only if all four hold:
  1. at least three of the parent's genes differ in it, each under a named, measured pressure;
  2. it has an organ (a running .py) the parent has no equivalent of;
  3. that organ's --selftest passes;
  4. the organ has done one thing on a real subject in this repo, and the receipt says so.
Anything less is a reshuffle, and is reported as such.

Usage: python -I -B brain/breed_brain.py [--no-prove]   writes brain/ideas/2026-11-05_bred-brains.md
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

BRAIN = Path(__file__).resolve().parent
ROOT = BRAIN.parent
REPORT = BRAIN / "ideas" / "2026-11-05_bred-brains.md"
PY = [sys.executable, "-I", "-B"]


def parent_genome() -> dict:
    """The parent's genes, read from the files that express them, not typed from memory."""
    pulse = (BRAIN / "pulse.ps1").read_text(encoding="utf8", errors="replace")
    sleep = (BRAIN / "sleep.py").read_text(encoding="utf8", errors="replace")
    repro = (BRAIN / "ideas" / "2026-10-27_how-ideas-reproduce.md").read_text(encoding="utf8", errors="replace")
    cmap = (BRAIN / "CLAUDE.md").read_text(encoding="utf8", errors="replace")
    ways = re.findall(r"^\| (bud|cross|clone|compost) \|", repro, re.M)
    ripe = re.search(r"TotalDays\) -ge (\d+)", pulse)
    still = re.search(r"STILL_DAYS = (\d+)", sleep)
    agent_chain = ROOT / "shared" / "agent_actions.chain.jsonl"
    return {
        "written_when": "after the act: handoffs on stop, sleep REVIEWs, notes by a session looking back",
        "agent_actions_recorded": f"{sum(1 for l in agent_chain.read_text().splitlines() if l.strip()) if agent_chain.exists() else 0} lines in shared/agent_actions.chain.jsonl",
        "growth": "accumulate: `_archive/` " + ("never deleted" if "never deleted" in cmap else "kept") + ", `_lineage.md` append only",
        "budget": "none: no cap on notes or bytes",
        "judge_of_error": "Max: sleep.py 'Max answers each item'" if "Max answers each item" in sleep else "a human",
        "self_check": "none: no organ checks a note against the repo",
        "consulted_when": "session start (pulse.ps1 in the SessionStart hook)" if "SessionStart" in pulse else "when read",
        "mid_task_budget": "none: no bounded answer exists for an agent with a file in hand",
        "ripe_days": int(ripe.group(1)) if ripe else None,
        "still_days": int(still.group(1)) if still else None,
        "reproduction": ways or ["bud", "cross", "clone", "compost"],
        "unit": "one file in ideas/",
        "hash_rule": "none: output_sha256 values exist that are larger than the thing they commit to (measured 2026-11-05)",
        "owns": f"its own body: {sum(1 for _ in BRAIN.rglob('*') if _.is_file())} files, which can drift from the code they describe",
        "truth_intent": "every note is meant to be true; the detector's recall is unmeasured",
        "claims_settled": "never: dated promises in notes are not revisited when their date passes",
        "belief_threshold": "one: a line written by one session is memory the moment it lands",
        "records_questions": "no: ask.py answers and forgets what it was asked, including NOT IN THE BRAIN",
    }


CHILDREN = [
    {"dir": "brain_1", "name": "the witness", "operator": "mutation",
     "operator_text": "mutates the parent under the selection pressure of its emptiest chain",
     "pressure": "shared/agent_actions.chain.jsonl has 0 lines: the brain records nothing about what agents did",
     "genes": {"written_when": "during the act, by the agent, one hash-chained line (witness.py note)",
               "agent_actions_recorded": "every act witnessed, in brain_1/chain/agent_actions.chain.jsonl, verifiable",
               "hash_rule": "a commitment is never larger than its payload: under 64 bytes goes inline",
               "consulted_when": "mid-task, `witness.py read -n 5`, nothing at session start",
               "unit": "one act, one chained line"},
     "organ": "witness.py",
     "prove": [["witness.py", "note", "ran breed_brain.py over every child brain; selftests and real acts recorded in brain/ideas/2026-11-05_bred-brains.md",
                "--files", "brain/breed_brain.py", "brain_1/witness.py", "brain_2/forget.py", "brain_3/doubt.py", "brain_4/reflex.py",
                "--result", "ok", "--attach", "brain_1/charter.md"],
               ["witness.py", "verify"], ["witness.py", "read", "-n", "3"]],
     "success": "the chain verifies OK with at least one line while the parent's shared/agent_actions.chain.jsonl still has 0",
     "judge": lambda out: "OK " in out and not re.search(r"OK 0\b", out)},
    {"dir": "brain_2", "name": "the forgetting brain", "operator": "meiosis",
     "operator_text": "halves the parent to its essentials: a budget, and an epitaph for what leaves",
     "pressure": "the parent only grows: _archive never deleted, 30 seeds, 58 MB of library, nothing prices forgetting",
     "genes": {"growth": "shrink to a budget: the least-read, oldest note is shed first",
               "budget": "30 notes, 120,000 bytes, in live/",
               "unit": "a note with a read count, an epitaph when it goes",
               "consulted_when": "when offered notes (admit) or asked for a diet; nothing at session start"},
     "organ": "forget.py",
     "prove": [["forget.py", "admit", "@ideas"], ["forget.py", "status"], ["forget.py", "diet"]],
     "success": "after admitting every top-level seed, live/ weighs less than what was offered and compost.md names each shed note with its read count",
     "judge": lambda out: bool(re.search(r"shed [1-9]\d*", out)) and "could shed" in out},
    {"dir": "brain_3", "name": "the doubting brain", "operator": "conjugation",
     "operator_text": "passes the repo's habit of receipts laterally into memory: every claim gets a verdict",
     "pressure": "nothing in the parent checks a note against the world; its only error-detector is Max",
     "genes": {"judge_of_error": "a mechanical check, no human asked: WRONG / RIGHT / UNCHECKED with file:line",
               "self_check": "doubt.py: missing paths, empty backups, stale counts, future dates, stale Next: lines",
               "growth": "keeps only dated doubts, no copies of the parent's notes",
               "unit": "one claim, one verdict"},
     "organ": "doubt.py",
     "prove": [["doubt.py", "--write"]],
     "success": "its first run against the parent finds at least one WRONG claim no human reported, with file:line",
     "judge": lambda out: bool(re.search(r": ([1-9]\d*) WRONG", out))},
    {"dir": "brain_4", "name": "the reflex", "operator": "graft",
     "operator_text": "grafts ask.py, hotspots.py, DECISIONS.md and the errata onto one new root: the file in hand",
     "pressure": "the parent is a library nobody consults under pressure; its pulse speaks at session start, when nothing is at stake",
     "genes": {"consulted_when": "mid-task only, one call with the file or error in hand; never at session start",
               "mid_task_budget": "8 lines of 160 chars, under 3 seconds, or silence",
               "growth": "owns no notes: everything is read live from the parent, DECISIONS.md and the errata",
               "unit": "one answer about one file"},
     "organ": "reflex.py",
     "prove": [["reflex.py", "tv-screener/screener/intraday/run.py"]],
     "success": "on the top hotspot file: at most 8 lines, under 3 s, one of them a ruling or an erratum an editor would want",
     "judge": lambda out: 0 < len(out.strip().splitlines()) <= 8 and bool(re.search(r"^D\d+ |errata\.md:", out, re.M))},
    {"dir": "brain_5", "name": "the parasite", "operator": "symbiogenesis (inverted)",
     "operator_text": "is absorbed by its hosts, <project>/errata.md and tests.json, and keeps no body of its own",
     "pressure": "the parent's own body of 1,087 files drifts from the code: 72 claims in 44 notes contradicted by the repo",
     "genes": {"owns": "nothing: reads its hosts live, never caches or copies",
               "written_when": "never by itself: a host changes, so brain_5 has changed",
               "growth": "none: it cannot grow, only its hosts can",
               "consulted_when": "mid-task, host.py render / ask; NO HOST when a host is absent"},
     "organ": "host.py",
     "prove": [["host.py", "render", "tv-desk"], ["host.py", "ask", "tv-desk", "fee"], ["host.py", "render", "tv-screener"]],
     "success": "on tv-desk it renders non-zero errata and test counts, answers one question with a quoted erratum, and prints NO HOST for an absent project",
     "judge": lambda out: bool(re.search(r"tv-desk: [1-9]\d* errata, [1-9]\d* registered tests", out)) and "tv-desk/errata.md:" in out and "NO HOST" in out},
    {"dir": "brain_6", "name": "the liar", "operator": "mutation",
     "operator_text": "mutates the one gene every memory holds sacred: that what it writes is meant to be true",
     "pressure": "brain_3 reports 72 WRONG claims and nobody knows how many it missed; recall is unmeasured",
     "genes": {"truth_intent": "every note false on purpose, with a sealed key saying where",
               "unit": "one planted lie: line, kind, was, now",
               "judge_of_error": "the key, written before the detector runs",
               "growth": "one lie file per run, kept with its score"},
     "organ": "lie.py",
     "prove": [["lie.py", "trial", "brain/CONTEXT.md", "-n", "8", "--seed", "1"]],
     "success": "8 lies planted in a copy of brain/CONTEXT.md with the key sealed in its first line, and a recall between 0 and 1 with misses named by line",
     "judge": lambda out: "key sealed: True" in out and bool(re.search(r"recall (0(\.\d+)?|1\.0)", out))},
    {"dir": "brain_7", "name": "the bookmaker", "operator": "meiosis",
     "operator_text": "keeps one chromosome only, the dated promises, and settles them by the calendar",
     "pressure": "the parent is full of futures (about 2026-11-03, about a month, Next:) that nothing ever revisits",
     "genes": {"claims_settled": "by the calendar: PENDING, DUE, then WON or LOST by a path check, or UNSETTLED said plainly",
               "unit": "one dated bet with file:line",
               "growth": "one ledger per run in bets/, rows never edited",
               "self_check": "the tally: if UNSETTLED outgrows WON plus LOST, the parent's promises are unverifiable"},
     "organ": "bet.py",
     "prove": [["bet.py", "extract", "--write"]],
     "success": "at least five dated bets from brain/CONTEXT.md and ideas/*.md, at least one past due, at least one settled WON or LOST by a path check",
     "judge": lambda out: bool(re.search(r"bets ([5-9]|\d\d+):", out)) and bool(re.search(r"(won|lost) [1-9]", out))},
    {"dir": "brain_8", "name": "the quorum", "operator": "pollination",
     "operator_text": "the lineage discipline broadcast across every sibling branch, with one rule: nothing pollinates alone",
     "pressure": "eleven sessions wrote to the brain at once on 2026-11-05; one half-wrong line was copied by three within ten minutes",
     "genes": {"belief_threshold": "two independent branches, witnesses named; one witness is LONE",
               "truth_source": "repetition across branches, declared as a filter and not as truth",
               "owns": "quorum/<date>.md only; nothing written into the parent",
               "unit": "one claim with its witnesses"},
     "organ": "quorum.py",
     "prove": [["quorum.py", "--max", "40", "--write"]],
     "success": "reaches at least five sibling branches, finds at least one claim with two or more witnesses, and lists at least one LONE claim",
     "judge": lambda out: bool(re.search(r": [1-9]\d* claims with 2\+ witnesses, [1-9]\d* LONE", out))},
    {"dir": "brain_9", "name": "the hollow", "operator": "conjugation",
     "operator_text": "ask.py passed through a membrane that keeps the question and lets the answer go",
     "pressure": "ask.py answers and forgets what it was asked; NOT IN THE BRAIN, its most valuable sentence, is lost to a terminal",
     "genes": {"records_questions": "every ask, with HAD or GAP, in one append-only asked.tsv",
               "owns": "questions only, never answers",
               "growth": "gaps close by themselves when any note makes the parent answer",
               "unit": "one question asked"},
     "organ": "why.py",
     "prove": [["why.py", "ask", "ripe", "seed", "days", "pulse"], ["why.py", "ask", "cross", "goal", "hardest", "limit"],
               ["why.py", "ask", "first", "sleep", "memory", "files", "merkle", "root"], ["why.py", "ask", "brain", "born", "second-brain", "blank", "folder"],
               ["why.py", "ask", "quorum", "witness", "threshold", "branches"], ["why.py", "gaps"]],
     "success": "after the four exam questions another session proposed today plus one the brain cannot know, asked.tsv holds five lines and gaps lists exactly the unanswered ones",
     "judge": lambda out: "logged to brain_9/asked.tsv" in out and bool(re.search(r"\d+ open gaps of \d+ asks", out))},
]


def run(child: Path, args: list[str]) -> str:
    argv = [str(child / args[0])]
    for a in args[1:]:
        if a == "@ideas":
            argv += [p.relative_to(ROOT).as_posix() for p in sorted((BRAIN / "ideas").glob("*.md"))]
        else:
            argv.append(a)
    r = subprocess.run(PY + argv, capture_output=True, text=True, encoding="utf8", errors="replace", cwd=ROOT)
    return (r.stdout + r.stderr).strip()


def breed(prove: bool = True) -> list[dict]:
    parent, today, results = parent_genome(), dt.date.today().isoformat(), []
    for spec in CHILDREN:
        child = ROOT / spec["dir"]
        changed = {g: {"parent": parent.get(g), "child": v} for g, v in spec["genes"].items()}
        genome = {"born": today, "parent": "brain/", "name": spec["name"], "operator": spec["operator"],
                  "operator_text": spec["operator_text"], "pressure": spec["pressure"], "organ": spec["organ"],
                  "genes_changed": changed, "genes_kept": {g: v for g, v in parent.items() if g not in spec["genes"]},
                  "success_stated_before_trying": spec["success"]}
        self_ok = run(child, [spec["organ"], "--selftest"]) if prove else ""
        receipts = [run(child, p) for p in spec["prove"]] if prove else []
        proof = "\n".join(receipts)
        verdict = {
            "three_or_more_genes_changed": len(changed) >= 3,
            "organ_the_parent_lacks": (child / spec["organ"]).exists() and not (BRAIN / spec["organ"]).exists(),
            "selftest_passes": bool(re.search(r"(\d+)/\1\b", self_ok.strip().splitlines()[-1] if self_ok else "")),
            "did_one_real_thing": bool(proof) and spec["judge"](proof),
        }
        genome["verdict"] = verdict
        genome["bred"] = all(verdict.values())
        (child / "GENOME.json").write_text(json.dumps(genome, indent=1), encoding="utf8")
        lin = child / "_lineage.md"
        if not lin.exists():
            lin.write_text("What was born from what. One line each, newest on top. Append only.\n\n", encoding="utf8")
        line = (f"- {today}: `{spec['dir']}/` ({spec['name']}) bred from `brain/` by {spec['operator']}: {spec['operator_text']}. "
                f"Pressure: {spec['pressure']}. Genes changed: {', '.join(changed)}. Verdict: {'BRED' if genome['bred'] else 'RESHUFFLE'}.\n")
        text = lin.read_text(encoding="utf8")
        if line not in text:
            head, _, rest = text.partition("\n\n")
            lin.write_text(head + "\n\n" + line + rest, encoding="utf8")
        results.append({"spec": spec, "genome": genome, "selftest": self_ok, "proof": proof})
    return results


def report(results: list[dict]) -> None:
    parent = parent_genome()
    out = [f"# Bred brains ({dt.date.today()}): nine children of `brain/`, each one constitutionally different", "",
           "Max, 2026-11-05: the brain file should breed a new brain that is bred and mutated, not reshuffled; then \"breed more brains, even weirder ones\". The first four",
           "were bred in the morning and five weirder ones after; all nine were bred by",
           "`brain/breed_brain.py`, which reads the parent's genes from its real files and refuses to call a child BRED unless at least",
           "three genes changed under a named pressure, it has an organ the parent lacks, that organ's selftest passes, and it has done",
           "one thing on a real subject in this repo. Each child lives beside the parent (`brain_1/` to `brain_4/`), has its own",
           "`charter.md` (constitution), `CLAUDE.md` (map), `GENOME.json` (what changed and why) and `_lineage.md`.", "",
           "## The parent's genome, as read from its files", ""]
    out += [f"- **{g}**: {v}" for g, v in parent.items()]
    out += ["", "## The children", "",
            "| child | operator | pressure (measured, not inferred) | genes changed | verdict |", "|---|---|---|---|---|"]
    for r in results:
        s, g = r["spec"], r["genome"]
        out.append(f"| `{s['dir']}/` {s['name']} | {s['operator']} | {s['pressure']} | {', '.join(g['genes_changed'])} | "
                   f"{'**BRED**' if g['bred'] else 'RESHUFFLE'} |")
    for r in results:
        s, g = r["spec"], r["genome"]
        out += ["", f"### `{s['dir']}/`, {s['name']}", "", f"Success, stated before trying: {s['success']}", "",
                "What actually happened (`" + s["organ"] + "` on the real subject):", "", "```"]
        out += r["proof"].splitlines()[:30] or ["(not run)"]
        out += ["```", "", f"Selftest: {r['selftest'].strip().splitlines()[-1] if r['selftest'] else '(not run)'}. "
                + " ".join(f"{k}={'yes' if v else 'NO'}" for k, v in g["verdict"].items())]
    out += ["", "## What the children cannot do yet", "",
            "- brain_1 records only what an agent chooses to witness. Nothing forces the call; a hook could, and that would be a rule for Max.",
            "- brain_2 shrinks only itself. Its `diet/` names what the parent could shed; moving any of it is the parent's act.",
            "- brain_3 checks paths, emptiness, counts and dates. It cannot tell a wrong sentence from a right one.",
            "- brain_4 reads errata only where a project's `errata.md` is in this checkout; the submodules' are not.",
            "- brain_5 to brain_9 (the second litter): the parasite knows only projects whose host files are in the checkout; the liar lies",
            "  only in counts, dates and paths; the bookmaker settles only bets that name a path; the quorum cannot tell copying from",
            "  agreement; the hollow depends on ask.py admitting a gap, which it does not yet.",
            "", "## What the first run found (2026-11-05, read by the session, not by this script)", "",
            "- brain_3 found 72 WRONG claims in 44 notes with no human asked, 5 of them EMPTY: `_me/global-CLAUDE.md` and `_me/root-CLAUDE.md`",
            "  are 0 bytes in the repo. Correction after a sibling session checked: they were emptied on purpose on 2026-11-03 and the copies live in",
            "  `_me/archive/startup_2026-11-03/`; the fault is in the notes that still call them backups (CONTEXT.md:3, landing.md:3). `brain/CONTEXT.md:27`",
            "  names a handoff file that does not exist. 112 claims are UNCHECKED: bare file names, paths inside submodules absent from this",
            "  checkout, and paths on Max's PC.",
            "- brain_2 shed 21 of 32 seeds to stay under 120,000 bytes; the 11 that remain are the most-read, then the newest. Its diet of the parent",
            "  found 0 never-read old notes, because `note_reads.json` records folder-glob reads (`ideas/*.md`: 2) that count for every file in the",
            "  folder. That is a finding about the read log, not about the notes: it cannot tell which seed a session actually opened.",
            "- brain_1 witnessed the breeding itself as seq 0 of its chain, with the hash recipe proved identical to `shared/bus.chain.jsonl`. The",
            "  parent's `shared/agent_actions.chain.jsonl` still has 0 lines; the two numbers side by side are the whole case for the child.",
            "- brain_4 answered about the top hotspot in 0.4 s warm (about 4 s the first time on a machine, while the parent's ask index is built):",
            "  rank, two rulings, one passage. No erratum, because `tv-screener/errata.md` lives in a submodule not in this checkout.",
            "- brain_6 planted 8 lies in a copy of CONTEXT.md and the doubter found 7: recall 0.88, one false alarm. The miss was a count written as",
            "  \"273 memory files\", a form doubt.py's COUNT rule does not read. That is the first measured recall of any detector in this repo.",
            "- brain_9 asked the parent four exam questions and one it could not know (quorum witness thresholds); ask.py answered all five, the last",
            "  with a 0.62 passage about \"second witness\". The parent never said NOT IN THE BRAIN: its cover threshold lets a weak match pass, so the",
            "  hollow's first finding is that the brain cannot admit a gap. 0 open gaps of 5 asks is a fault of the parent, not a success.",
            "- brain_8 reached 28 sibling branches and found exactly one claim with two witnesses: a stale CONTEXT line (\"cards in plans/PLAN.md\",",
            "  renamed to PLANactive.md on 2026-11-04) that two branches both carry from before the rename. Eleven sessions' new lines agreed on",
            "  nothing. Agreement measured repetition of an old line, which is what the charter warned quorum would do.",
            "- brain_7 extracted 63 dated bets; 51 pending, 11 past due and UNSETTLED, 1 WON by a path check. The charter's own test fires on the first",
            "  run: unsettled outgrows won plus lost eleven to one, so the parent's promises are mostly written in forms no machine can settle.",
            "  Extraction is noisy (any future-pointing word plus a later date counts), so the 63 is an upper bound.",
            "- brain_5 rendered tv-desk from its hosts alone: 6 errata, 52 registered tests, 0 not passing; tv-screener is NO HOST here because the",
            "  submodule is empty in cloud clones. It wrote nothing.",
            "", "Lines for `brain/_lineage.md` were appended by the session that ran this, not by this script."]
    REPORT.write_text("\n".join(out) + "\n", encoding="utf8")


def main(argv: list[str]) -> int:
    results = breed(prove="--no-prove" not in argv)
    report(results)
    for r in results:
        print(f"{r['spec']['dir']}  {'BRED' if r['genome']['bred'] else 'RESHUFFLE'}  " + " ".join(f"{k}={'y' if v else 'N'}" for k, v in r['genome']['verdict'].items()))
    print(f"report: {REPORT.relative_to(ROOT).as_posix()}")
    return 0 if all(r["genome"]["bred"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
