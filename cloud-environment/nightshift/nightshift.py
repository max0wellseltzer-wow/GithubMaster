"""nightshift.py: set up, run, loop and schedule GHM night shift, a Claude Managed Agent that makes one proven fix to
GithubMaster a run and opens it as a draft PR (or opens nothing and says why).

Run it on your own computer, not in a Claude cloud session (a Claude API key cannot be used there), as `ghm nightshift`
from a clone of GithubMaster. It needs a key (`ant auth login`, or ANTHROPIC_API_KEY) and the `anthropic` package: when
the package is missing and uv is installed, it runs itself again through `uv run --no-project --with anthropic`.

    ghm nightshift setup                    create or update everything; asks once for a GitHub token
    ghm nightshift run                      one run now, followed live until it ends
    ghm nightshift loop N [--max-dollars D] N runs one after another
    ghm nightshift watch [SESSION]          follow a run (default: the newest)
    ghm nightshift status                   the last runs: when, how they ended, what they cost
    ghm nightshift schedule on ["0 8 * * *"] [UTC] | off
    python -B cloud-environment/nightshift/nightshift.py --selftest     no key, no network

What it makes on Claude Platform: one environment (cloud sandbox; network limited to GitHub and package registries), one
agent (system.md is its prompt), one vault (the GitHub token, used only in headers to api.github.com), the helper
ghpush.py uploaded as a file, and one deployment that starts each run with task.md as the outcome and rubric.md as its
grade. A run has no spending cap unless BUDGET_CENTS is set to one. The IDs are kept in ~/.ghm/nightshift.json, never a secret.
`setup` again after editing any of those files updates them in place.
"""

from __future__ import annotations

import getpass
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = Path.home() / ".ghm" / "nightshift.json"
OUT = Path.home() / ".ghm" / "nightshift"
NAME = "ghm-nightshift"
MODEL = {"id": "claude-opus-5-5", "effort": "high"}
BUDGET_CENTS = None                # no cap on a run (Max, 2026-12-31); 300 would stop a run at $3.00, list price
WATCH_HOURS = 4                    # watch gives up following (the run goes on) after this long
TOOLS = [{
    "type": "agent_toolset_20260401",
    # always_allow: nobody watches a scheduled run, so a call that paused for approval would wait for ever. What
    # limits the agent instead: a sandbox, network to GitHub and package registries only, a token for one repo, and
    # ghpush.py refusing every branch outside nightshift/.
    "default_config": {"enabled": True, "permission_policy": {"type": "always_allow"}},
    "configs": [{"name": "web_fetch", "enabled": False}, {"name": "web_search", "enabled": False}],
}]
NETWORK = {"type": "limited", "allow_package_managers": True, "allow_mcp_servers": False,
           "allowed_hosts": ["github.com", "api.github.com", "codeload.github.com", "raw.githubusercontent.com",
                             "objects.githubusercontent.com", "release-assets.githubusercontent.com"]}


def digest(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def load() -> dict:
    return json.loads(STATE.read_text()) if STATE.is_file() else {}


def save(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n")


def client():
    try:
        import anthropic
    except ImportError:
        if shutil.which("uv") and not os.environ.get("GHM_NIGHTSHIFT_UV"):
            again = ["uv", "run", "--no-project", "--with", "anthropic", "python", str(Path(__file__).resolve()), *sys.argv[1:]]
            sys.exit(subprocess.run(again, env={**os.environ, "GHM_NIGHTSHIFT_UV": "1"}).returncode)
        sys.exit("nightshift: needs the anthropic package. Install uv (https://docs.astral.sh/uv/) or: pip install anthropic")
    return anthropic.Anthropic()


def dump(obj) -> dict:
    return obj.model_dump() if hasattr(obj, "model_dump") else dict(obj)


def dollars(cents) -> str:
    return f"${int(cents or 0) / 100:.2f}"


def need(state: dict, key: str) -> str:
    if key not in state:
        sys.exit(f"nightshift: no {key} yet. Run setup first.")
    return state[key]


def kickoff() -> list:
    return [{"type": "user.define_outcome",
             "description": (HERE / "task.md").read_text(encoding="utf-8"),
             "rubric": {"type": "text", "content": (HERE / "rubric.md").read_text(encoding="utf-8")},
             "max_iterations": 3}]


def setup(args: list) -> None:
    c, state = client(), load()
    if "environment" not in state:
        env = c.beta.environments.create(name=NAME, config={"type": "cloud", "networking": NETWORK})
        state["environment"] = env.id
        print("environment", env.id)
    elif state.get("network") != digest(NETWORK):
        c.beta.environments.update(state["environment"], config={"type": "cloud", "networking": NETWORK})
        print("environment updated", state["environment"])
    state["network"] = digest(NETWORK)
    save(state)

    helper = (HERE / "ghpush.py").read_bytes()
    if state.get("helper_sha") != digest(helper.decode()):
        uploaded = c.beta.files.upload(file=("ghpush.py", helper, "text/x-python"))
        state.update(helper_file=uploaded.id, helper_sha=digest(helper.decode()))
        print("helper uploaded", uploaded.id)
        save(state)

    system = (HERE / "system.md").read_text(encoding="utf-8")
    agent_digest = digest(system, MODEL, TOOLS)
    if "agent" not in state:
        agent = c.beta.agents.create(name=NAME, model=MODEL, system=system, tools=TOOLS)
        state.update(agent=agent.id, agent_version=agent.version, agent_digest=agent_digest)
        print("agent", agent.id, "version", agent.version)
    elif state.get("agent_digest") != agent_digest:
        agent = c.beta.agents.update(state["agent"], version=state["agent_version"], model=MODEL, system=system, tools=TOOLS)
        state.update(agent_version=agent.version, agent_digest=agent_digest)
        print("agent updated to version", agent.version)
    save(state)

    if "vault" not in state:
        state["vault"] = c.beta.vaults.create(display_name=NAME).id
        print("vault", state["vault"])
        save(state)
    if "credential" not in state or "--new-token" in args:
        print("A GitHub fine-grained token for max0wellseltzer-wow/GithubMaster only, with Contents: Read and write and")
        print("Pull requests: Read and write. It is sent to Anthropic's vault and never stored on this computer.")
        token = getpass.getpass("Paste the token (it will not show) and press Enter: ").strip()
        if not token:
            sys.exit("nightshift: no token given; nothing changed")
        auth = {"type": "environment_variable", "secret_name": "GITHUB_TOKEN", "secret_value": token,
                "networking": {"type": "limited", "allowed_hosts": ["api.github.com"]},
                "injection_location": {"header": True, "body": False}}
        if "credential" in state:
            c.beta.vaults.credentials.archive(state["credential"], vault_id=state["vault"])
        state["credential"] = c.beta.vaults.credentials.create(vault_id=state["vault"], display_name="GitHub token",
                                                                auth=auth).id
        print("token saved in the vault")
        save(state)

    body = {"agent": {"type": "agent", "id": state["agent"], "version": state["agent_version"]},
            "environment_id": state["environment"], "initial_events": kickoff(),
            "async_tools": {"type": "enabled"},
            "resources": [{"type": "file", "file_id": state["helper_file"], "mount_path": "/ghpush.py"}],
            "vault_ids": [state["vault"]]}
    budget = {"type": "limit", "max_list_cost": {"amount": str(BUDGET_CENTS), "currency": "USD"}} if BUDGET_CENTS else None
    if budget:
        body["budget"] = budget
    if "deployment" not in state:
        deployment = c.beta.deployments.create(name=NAME, **body)
        state["deployment"] = deployment.id
        print("deployment", deployment.id, "(no schedule yet: `schedule on` starts one)")
    else:
        c.beta.deployments.update(state["deployment"], **{**body, "budget": budget})     # None clears a cap an older setup left
        print("deployment updated", state["deployment"])
    save(state)
    print(f"ready. {'Budget ' + dollars(BUDGET_CENTS) + ' a run' if BUDGET_CENTS else 'No spending cap'}. Next: run")


def run(args: list) -> dict:
    c, state = client(), load()
    started = c.beta.deployments.run(need(state, "deployment"))
    if started.error or not started.session_id:
        sys.exit(f"nightshift: the run did not start: {dump(started.error) if started.error else 'no session'}")
    print("session", started.session_id)
    print(f"watch it live: https://platform.claude.com/workspaces/default/agents/sessions/{started.session_id}")
    return watch([started.session_id])


def line(event: dict) -> str | None:
    """One short line for an event worth showing, or None."""
    kind = event.get("type", "")
    if kind == "agent.message":
        text = " ".join(b.get("text", "") for b in event.get("content") or [] if isinstance(b, dict))
        return "agent: " + " ".join(text.split())[:300] if text.strip() else None
    if kind == "agent.tool_use":
        given = event.get("input") or {}
        shown = given.get("command") or given.get("file_path") or given.get("pattern") or ""
        return f"  {event.get('name')}: {' '.join(str(shown).split())[:140]}"
    if kind == "span.outcome_evaluation_end":
        return f"GRADE {event.get('result')}: {' '.join(str(event.get('explanation', '')).split())[:400]}"
    if kind == "session.error":
        return f"ERROR {json.dumps(event.get('error') or event)[:300]}"
    if kind == "session.usage":
        return f"cost so far {dollars((event.get('list_cost') or {}).get('amount'))}"
    if kind in ("session.status_idle", "session.status_terminated"):
        return f"[{kind.split('_', 1)[1]}] {(event.get('stop_reason') or {}).get('type', '')}"
    return None


def ended(event: dict) -> bool:
    kind = event.get("type")
    return kind == "session.status_terminated" or (
        kind == "session.status_idle" and (event.get("stop_reason") or {}).get("type") != "requires_action")


def watch(args: list) -> dict:
    c, state = client(), load()
    session_id = args[0] if args else newest(c, state)
    seen, done, deadline = set(), False, time.monotonic() + WATCH_HOURS * 3600
    while not done and time.monotonic() < deadline:
        for event in c.beta.sessions.events.list(session_id=session_id, order="asc"):
            event = dump(event)
            if event.get("id") in seen:
                continue
            seen.add(event.get("id"))
            shown = line(event)
            if shown:
                print(shown, flush=True)
            done = done or ended(event)
        if not done:
            time.sleep(20)
    if not done:
        print(f"stopped following after {WATCH_HOURS} h; the run goes on. watch {session_id} to follow again")
    return finish(c, session_id)


def finish(c, session_id: str) -> dict:
    session = dump(c.beta.sessions.retrieve(session_id))
    cost = ((session.get("usage") or {}).get("list_cost") or {}).get("amount")
    folder = OUT / session_id
    folder.mkdir(parents=True, exist_ok=True)
    for _ in range(3):                                # outputs appear a few seconds after the session goes idle
        files = [f for f in c.beta.files.list(scope_id=session_id, betas=["managed-agents-2026-04-01"]) if f.downloadable]
        if files:
            break
        time.sleep(3)
    for f in files:
        c.beta.files.download(f.id).write_to_file(folder / Path(f.filename).name)
    report = folder / "nightshift-report.md"
    pr = [w for w in report.read_text(encoding="utf-8").split() if "/pull/" in w] if report.is_file() else []
    print(f"done: {session.get('status')}, cost {dollars(cost)}, files in {folder}")
    print("PR:", pr[0].strip("()<>[]`") if pr else "none opened")
    return {"session": session_id, "cents": int(cost or 0), "pr": bool(pr)}


def newest(c, state: dict) -> str:
    for r in c.beta.deployment_runs.list(deployment_id=need(state, "deployment"), limit=1):
        if r.session_id:
            return r.session_id
    sys.exit("nightshift: no run yet")


def loop(args: list) -> None:
    count = int(args[0]) if args and args[0].isdigit() else 1
    cap = float(args[args.index("--max-dollars") + 1]) if "--max-dollars" in args else float("inf")
    spent = 0.0
    for i in range(count):
        if spent + (BUDGET_CENTS or 0) / 100 > cap or spent >= cap:
            print(f"stop: another run could pass --max-dollars {cap:.2f} (spent {spent:.2f})")
            break
        print(f"\n=== run {i + 1} of {count} ===")
        spent += run([])["cents"] / 100
    print(f"loop spent ${spent:.2f}")


def status(args: list) -> None:
    c, state = client(), load()
    deployment = dump(c.beta.deployments.retrieve(need(state, "deployment")))
    print("deployment", deployment.get("status"), "schedule:", json.dumps(deployment.get("schedule")))
    for r in c.beta.deployment_runs.list(deployment_id=state["deployment"], limit=10):
        if not r.session_id:
            print(r.created_at, "FAILED TO START", dump(r.error).get("type") if r.error else "")
            continue
        s = dump(c.beta.sessions.retrieve(r.session_id))
        cost = ((s.get("usage") or {}).get("list_cost") or {}).get("amount")
        grades = [e.get("result") for e in s.get("outcome_evaluations") or []]
        print(r.created_at, r.trigger_context.type, r.session_id, s.get("status"), dollars(cost), grades)


def schedule(args: list) -> None:
    c, state = client(), load()
    if args[:1] == ["off"]:
        c.beta.deployments.update(need(state, "deployment"), schedule=None)
        print("schedule off")
        return
    cron = args[1] if len(args) > 1 else "0 8 * * *"
    zone = args[2] if len(args) > 2 else "UTC"
    d = c.beta.deployments.update(need(state, "deployment"),
                                  schedule={"type": "cron", "expression": cron, "timezone": zone})
    upcoming = (dump(d).get("schedule") or {}).get("upcoming_runs_at") or []
    print("schedule on:", cron, zone, "next:", ", ".join(str(t) for t in upcoming[:3]))


def selftest() -> bool:
    idle_end = {"type": "session.status_idle", "stop_reason": {"type": "end_turn"}}
    idle_ask = {"type": "session.status_idle", "stop_reason": {"type": "requires_action"}}
    files = [p.name for p in HERE.iterdir()]
    ok = (ended(idle_end) and not ended(idle_ask) and ended({"type": "session.status_terminated"})
          and not ended({"type": "agent.message"})
          and line({"type": "agent.tool_use", "name": "bash", "input": {"command": "ls  -la"}}) == "  bash: ls -la"
          and line({"type": "session.usage", "list_cost": {"amount": "123"}}) == "cost so far $1.23"
          and line({"type": "agent.thinking"}) is None
          and kickoff()[0]["rubric"]["content"].startswith("# GHM night shift")
          and all(n in files for n in ("system.md", "task.md", "rubric.md", "ghpush.py"))
          and digest(NETWORK) == digest(json.loads(json.dumps(NETWORK)))
          and "ghpush.py" in (HERE / "task.md").read_text() and (BUDGET_CENTS is None or BUDGET_CENTS > 0))
    print("nightshift selftest:", "ok" if ok else "FAILED")
    return ok


def main() -> None:
    command, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    commands = {"setup": setup, "run": run, "loop": loop, "watch": watch, "status": status, "schedule": schedule}
    if command == "--selftest":
        sys.exit(0 if selftest() else 1)
    if command in ("", "help", "-h", "--help"):
        print(__doc__)
        return
    if command not in commands:
        sys.exit(f"nightshift: no command {command!r}; one of: {', '.join(commands)}")
    commands[command](args)


if __name__ == "__main__":
    main()
