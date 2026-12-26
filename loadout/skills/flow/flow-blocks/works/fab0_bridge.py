"""fab0-bridge's engine (GHM flows x fab0): any flow here becomes a fab0 pipeline that a person can run and watch from a phone.

    export    --set flow=<name> --set login=<GitHub login>: PIPELINE.yml, one state per block. The model's blocks and the
              runner's both become steps of the `worker` queue, with the step's own text; a gated one must hand in the
              gate's own words ({"exit", "gate_said", "command"}) and the exit picks the next state. fab0 keeps what the
              worker says and judges nothing: the runner is still what runs the gate. A loop is written out round by round
    checked   gate: VALID.json is what fab0's own validate_pipeline answered for this very text ({"sha", "answer"}); the
              states, exits and loops are the flow's; no gate got lost on the way

fab0 takes JSON as YAML, so the document is written as JSON values under YAML keys and needs no library to read back.
"""

from __future__ import annotations

import hashlib
import json
import re

from workkit import Bench, Job, broken, done, flow, main

RUNNER = "python <GithubMaster>/loadout/skills/flow/flow-blocks/flow.py"
# fab0 keeps the run, but only the local runner can lock files and judge a gate: a step says which command that is, and the
# runner's own fill-ins ({goal}, {dir}, ...) are put in words, for in fab0 nobody fills them (2026-12-24)
WORDS = {"goal": "<the goal the local run was started with>", "dir": ".flow/<the local run's id>", "last": "<what the runner printed last>",
         "round": "<see round>", "GHM": "<GithubMaster>"}


def how(name: str, first: bool, b: dict, asks: dict) -> str:
    """How the worker of one fab0 step gets it done, and where the gate's own words come from."""
    sets = "".join(f' --set {k}="{v}"' for k, v in asks.items())
    told = (f'In the repo the work is in: `{RUNNER} run {name} --goal "<what this run is for: ask whoever claimed the step>"{sets}`; keep the run id it prints for `note`.'
            if first else f"Go on with the same local run, in the same clone: `{RUNNER} log` shows it, `{RUNNER} next` the step it is at.")
    judged = bool(b.get("gate") or b.get("run"))
    told += (" The runner does this step by itself." if b.get("run") else
             f" Do the step, then `{RUNNER} done{' --exit <exit>' if b['exits'] and not judged else ''} --note \"<what happened>\"`.")
    return told + " `gate_said` is what the runner printed for this block, word for word." * judged + " `exit` is the word after its EXIT:." * (judged and bool(b["exits"]))


MODELINE = "# yaml-language-server: $schema=https://schema.fab0.dev/pipeline.v2.json"


def compiled(job: Job, name: str) -> dict:
    """The flow as fab0 states. A loop is written out round by round: fab0 ignores a move past `visits`, and a run would sit
    there for ever where this runner stops; here the last round's `no` leads somewhere."""
    head, steps, bad = flow.parse(job.repo, name)
    bad = bad or flow.faults(job.repo, name)
    if bad:
        broken("; ".join(bad))
    states, last = {}, [s for s in steps][-1:]
    words = {**WORDS, **dict(re.findall(r"([\w-]+)=(\S*)", head.get("vars", "")))}
    asks = {n.strip().split(" ")[0]: f"<{' '.join(n.strip().split(' ')[1:])}>" for n in head.get("needs", "").split(",") if n.strip()}
    words.update(asks)

    def named(block: str, turn: str) -> str:
        at, want = 1, f"{block}{turn}"[:60]
        while (want if at == 1 else f"{want}-{at}") in states:
            at += 1
        return want if at == 1 else f"{want}-{at}"

    def built(steps: list, then: str, turn: str = "", most: int = 1, leaves: tuple = ("", {})) -> str:
        """These steps, the last one leading to `then`; returns the first one's state."""
        for step in reversed(steps):
            if step[0] == "loop":
                loop, on = step[1], then
                gate, _, exits = loop["until"].partition(":")
                again = "stopped" if loop["else"] == "stop" else "ended" if last and step is last[0] else then
                for number in range(int(loop["max"]), 0, -1):
                    again = built(loop["body"], again, f"{turn}-r{number}", int(loop["max"]), (gate, dict.fromkeys(exits.split("|"), on)))
                then = again
                continue
            b, args = flow.block(job.repo, step[1]), step[2]
            command = b.get("gate") or b.get("run") or ""
            told = {"block": b["file"], "does": b["does"][:300], "do": flow.filled(b["body"], {**words, **args})[:5000],
                    **({"round": f"{turn.rsplit('r', 1)[-1]} of {most}"} if turn else {}), **({"command": command} if command else {}), **({"args": args} if args else {}),
                    **({"guards": "fab0 puts none on duty; this step wants " + ", ".join(on)} if (on := step[4]["guards"] + b["guards"]) else {})}
            shape = {"type": "object", "required": ["note"], "properties": {"note": {"type": "string", "minLength": 3}}}
            if command:
                shape["required"] = ["note", "command", "gate_said"]
                shape["properties"].update(command={"const": command}, gate_said={"type": "string", "minLength": 8})
            on = {"done": then, "failed": "stopped"}
            if b["exits"]:
                shape["required"].append("exit")
                shape["properties"]["exit"] = {"enum": b["exits"]}
                stops, out = args.get("stop", "").split("|"), leaves[1] if leaves[0] == b["file"] else {}
                final = bool(last) and step is last[0]                       # the run's last word: a no there is not a success
                on["done"] = [{"where": {"exit": e}, "to": "ended" if e in stops or (final and e != b["exits"][0]) else out.get(e, then)} for e in b["exits"]]
            then = here = named(b["file"], turn)
            states[here] = {"run": "worker", "with": told, **({"uses": {"skills": b["skill"][:16]}} if b["skill"] else {}), "outputs": shape, "on": on}
        return then

    first = built(steps, "done")
    for key, state in states.items():
        state["with"]["how"] = how(name, key == first, flow.block(job.repo, state["with"]["block"]), asks)
    ends = {"done": {"end": "succeeded"}, "ended": {"end": "failed"}, "stopped": {"end": "failed"}}
    used = json.dumps([s["on"] for s in states.values()])
    ordered = {first: states[first], **{k: states[k] for k in reversed(states) if k != first}, **{k: v for k, v in ends.items() if f'"{k}"' in used}}
    return {"version": 2, "name": f"works-{name}"[:63], "description": re.sub(r"\s+", " ", head.get("goal", name))[:200],
            "executors": {"worker": {"type": "manual", "by": [job.var("login")]}}, "start": [{"on": "api"}],
            "limits": {"visits": 1}, "states": ordered}


def written(doc: dict) -> str:
    lines = [MODELINE] + [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in doc.items() if k != "states"] + ["states:"]
    return "\n".join(lines + [f"  {k}: {json.dumps(v, ensure_ascii=False)}" for k, v in doc["states"].items()]) + "\n"


def from_export(text: str) -> dict:
    doc, states = {}, {}
    for line in text.splitlines():
        pair = re.match(r"^(  )?([\w-]+): (.+)$", line)
        if pair:
            (states if pair.group(1) else doc)[pair.group(2)] = json.loads(pair.group(3))
    return {**doc, "states": states}


def export(job: Job) -> None:
    doc = compiled(job, job.var("flow"))
    text = written(doc)
    if len(doc["states"]) > 64 or len(text.encode()) > 128_000:
        done("refused", f"{len(doc['states'])} states, {len(text.encode())} bytes: fab0 takes 64 states and 128 KB")
    job.save("PIPELINE.yml", text)
    done("done", f"works-{job.var('flow')}: {len(doc['states'])} states, {len(text.encode())} bytes, sealed as {flow.sha(text)}",
         "Now fab0's own word on it: call validate_pipeline with PIPELINE.yml's text and keep the answer in VALID.json")


def faults_in(answer, text: str, name: str) -> list[str]:
    """What fab0's validate_pipeline holds against this text ([]: valid). It answers {"problems": [...], "documents":
    [{"name", "version": sha-256 of the text, "errors": [...], "warnings": [...]}]}; there is no `valid` key (2026-12-24)."""
    if not isinstance(answer, dict) or not isinstance(answer.get("problems"), list) or not isinstance(answer.get("documents"), list):
        return ["not an answer of validate_pipeline: it has `problems` and `documents`"]
    docs = [d for d in answer["documents"] if isinstance(d, dict)]
    bad = [*answer["problems"], *(e for d in docs for e in d.get("errors") or [])]
    if bad:
        return ["fab0 does not call it valid", *(json.dumps(b)[:300] for b in bad[:6])]
    if [(d.get("name"), d.get("version"), d.get("errors")) for d in docs] != [(name, hashlib.sha256(text.encode("utf-8")).hexdigest(), [])]:
        return ["fab0's answer is about another text: its document's name or version is not this pipeline's"]
    return []


def checked(job: Job) -> None:
    text, valid, want = job.text("PIPELINE.yml"), job.load("VALID.json"), compiled(job, job.var("flow"))
    if valid.get("sha") != flow.sha(text):
        done("refused", f"VALID.json is about another text: its sha must be {flow.sha(text)}")
    against = faults_in(valid.get("answer"), text, want["name"])
    if against:
        done("refused", *against)
    got = from_export(text)
    if got != want:
        done("refused", "the pipeline is not what the flow says now: export it again")
    gated = [k for k, s in got["states"].items() if "gate_said" in json.dumps(s.get("outputs", {}))]
    done("done", f"fab0 calls it valid; {len(got['states'])} states, {len(gated)} of them hand in their gate's own words")


def selftest() -> int:
    blocks = {"think-it": "---\nname: think-it\nkind: think\ndoes: x\n---\nFor {goal}, in {dir}\n", "do-it": "---\nname: do-it\nkind: do\ndoes: x\ngate: python gate.py a\n---\nbody\n",
              "judge-it": "---\nname: judge-it\nkind: decide\ndoes: x\nexits: pass, fail, drop\nrun: python judge.py\n---\nbody\n"}
    files = {f".claude/flow/blocks/{n}.md": t for n, t in blocks.items()}
    files[".claude/flow/flows/tiny.flow"] = "goal: a small thing\nthink-it\nloop max=3 until=judge-it:pass else=stop\n  do-it\n  judge-it stop=drop\nthink-it\n"
    b = Bench("fab0_bridge", files, {"flow": "tiny", "login": "octocat"})
    b.expect("a flow with a loop", export, "done", "states")
    doc = from_export(b.job.text("PIPELINE.yml"))
    names, went = list(doc["states"]), {n: [x["to"] for x in s["on"]["done"]] for n, s in doc["states"].items() if n.startswith("judge")}
    b.check(f"the loop is wired wrong: {went}", went == {"judge-it-r1": ["think-it", "do-it-r2", "ended"], "judge-it-r2": ["think-it", "do-it-r3", "ended"], "judge-it-r3": ["think-it", "stopped", "ended"]})
    b.check(f"a run does not begin at the first step: {names}", names[:3] == ["think-it-2", "do-it-r1", "judge-it-r1"])
    b.check("a step does not say what to do", doc["states"]["do-it-r1"]["with"]["do"] == "body")
    b.check("a fill-in only the runner knows is left for fab0", "{" not in doc["states"]["think-it-2"]["with"]["do"])
    b.check("a step does not say how it is done here", "flow.py run tiny --goal" in doc["states"]["think-it-2"]["with"]["how"]
            and "flow.py done --note" in doc["states"]["do-it-r1"]["with"]["how"] and "by itself" in doc["states"]["judge-it-r2"]["with"]["how"])
    b.check("the gate's command is not pinned", doc["states"]["do-it-r1"]["outputs"]["properties"]["command"] == {"const": "python gate.py a"})
    b.job.save("VALID.json", {"sha": "0", "answer": {"valid": True}})
    b.expect("an answer about another text", checked, "refused", "another text")
    sha = flow.sha(b.job.text("PIPELINE.yml"))
    def said(version: str, errors: list) -> dict:                 # the shape fab0 answered on 2026-12-24
        return {"problems": [], "documents": [{"index": 0, "name": "works-tiny", "version": version, "errors": errors, "warnings": []}]}
    whole = hashlib.sha256(b.job.text("PIPELINE.yml").encode("utf-8")).hexdigest()
    b.job.save("VALID.json", {"sha": sha, "answer": {"valid": True}})
    b.expect("an answer fab0 never gave", checked, "refused", "not an answer")
    b.job.save("VALID.json", {"sha": sha, "answer": said("0" * 64, [])})
    b.expect("fab0's answer about another text", checked, "refused", "another text")
    b.job.save("VALID.json", {"sha": sha, "answer": said(whole, [{"code": "unknown-state"}])})
    b.expect("fab0 says no", checked, "refused", "does not call it valid")
    b.job.save("VALID.json", {"sha": sha, "answer": said(whole, [])})
    b.expect("fab0 says yes", checked, "done", "6 of them hand in")
    b.write({".claude/flow/flows/tiny.flow": files[".claude/flow/flows/tiny.flow"].replace("max=3", "max=5")})
    b.expect("the flow moved on", checked, "refused", "export it again")
    b.job.vars["flow"] = "none"
    b.expect("no such flow", export, "", "no flow named none")
    return b.end()


if __name__ == "__main__":
    main({"export": export, "checked": checked}, selftest)
