"""factory.actions: The factory on GitHub Actions: one workflow wakes on a label, a comment, a finished check or a clock, plans with write access, and runs each job where no write token exists.

    python -B install.py <repo> [--cron "*/30 * * * *"] [--ci NAME] [--ghm URL] [--ref REF] [--minutes 90]
                                         writes <repo>/.github/workflows/factory.yml; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: the factory Max asked to outdo (2026-12-23) runs on a paid cloud: a web service for webhooks, a workflow engine,
a cron job every minute and a sandbox per job. A GitHub repo already has all four, and on a public repo they are
free: events start a workflow (the webhook), the workflow's jobs are the steps, `schedule` is the safety net for a
lost event, and a runner is a fresh machine per job that is gone afterwards. Nothing of the factory is deployed or
kept running, so nothing is billed while a job waits on the owner, for a minute or a year.
The three jobs are split by what they may do. `plan` and `land` hold the token that writes to GitHub and run only the
factory's own code from the default branch. `work` runs the worker (ghm away) and the checks on its code with a
read-only token and `persist-credentials: false`: what a prompt-injected worker can reach there cannot push, open a
PR, merge or edit an issue. No text of an issue or a comment is put into a command; a job is given a number.
What it adds: .github/workflows/factory.yml (an existing one that is not this piece's is kept, and said). No hook,
no setting.
What the owner still does, printed by the install: the secret CLAUDE_CODE_OAUTH_TOKEN (`claude setup-token`: the
subscription already paid for, no API bill), and either "Allow GitHub Actions to create and approve pull requests"
(Settings > Actions > General) or a FACTORY_TOKEN secret. A PR opened with the workflow's own token starts no
workflow, so with no FACTORY_TOKEN the recipe's `ci.dispatch` names the CI file to start (it needs workflow_dispatch).
Limits, stated: the worker holds the model token it runs on. The checks' result is made on the machine the worker
ran on: a worker that got out of its own process could forge it, so the landing job takes the branch only if it is
the job's own, the proof only for the commit the branch holds, and grades the risk again itself; the repo's CI stays
the proof nobody on that machine can touch. Also: a ticket runs only after someone with write access
labels it, and one a non-owner edits afterwards waits for the owner. Actions are named by tag, not pinned to a
commit. `schedule` stops after 60 days without a push, and on a private repo every wake-up is billed as a minute:
pass a slower --cron there. The workflow has not run on GitHub yet: its proof so far is this selftest and
actionlint, clean on the workflow with and without a CI trigger (2026-12-23).
Cost every session: 0 (nothing is read by a session). Measured: not measured.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FLAGS = ("--cron", "--ci", "--ghm", "--ref", "--minutes")
SOURCE = "https://github.com/max0wellseltzer-wow/GithubMaster"      # where the work job gets `ghm away` from
TARGET = ".github/workflows/factory.yml"
MINE = "Written by GithubMaster's factory.actions"
PARTS = ("factory.py", "factory_recipe.py", "factory_work.py", "factory_land.py")


def checks(repo: Path) -> tuple:
    """(name, file, can be started by hand) of the repo's workflow that runs on pull requests, or ("", "", False)."""
    flows = Path(repo) / ".github" / "workflows"
    for path in sorted(flows.glob("*.y*ml")) if flows.is_dir() else []:
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.name != "factory.yml" and re.search(r"^\s*pull_request\s*:", text, re.M):
            name = re.search(r"^name:\s*[\"']?(.+?)[\"']?\s*$", text, re.M)
            return (name.group(1) if name else path.stem, path.name, bool(re.search(r"^\s*workflow_dispatch\s*:", text, re.M)))
    return "", "", False


def recipe(repo: Path) -> dict:
    try:
        got = json.loads((Path(repo) / ".claude" / "factory.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def render(repo: Path, cron: str = "", ci: str = "", ghm: str = "", ref: str = "", minutes: str = "") -> str:
    """The workflow's text for this repo. A value that could close a quote or open an expression is refused: the
    label goes into the job's condition and the rest into YAML strings. Only the label is read from the recipe: the
    work job's time limit is this piece's own (--minutes, 90), above any run's cap, because a workspace that installs
    its stack again at every session start rewrote this file inside the worker's clone when the recipe's minutes had
    changed, and the worker's change then carried an edit of .github/ (the first real run, 2026-12-24)."""
    told = recipe(repo)
    label = told.get("label") if isinstance(told.get("label"), str) and told.get("label") else "factory"
    if minutes and not minutes.isdigit():
        raise SystemExit(f"REFUSED: --minutes takes a whole number, not {minutes!r}. Nothing was written.")
    ci = ci or checks(repo)[0]
    for value, what in ((label, "the recipe's label"), (ci, "the CI workflow's name"), (cron, "--cron"), (ghm, "--ghm"), (ref, "--ref")):
        if re.search(r"[\n\r'\"`$\\{}#]", value):
            raise SystemExit(f"REFUSED: {what} holds a character that cannot go into a workflow file: {value!r}. Nothing was written.")
    trigger = f"  workflow_run:\n    workflows: [\"{ci}\"]\n    types: [completed]\n" if ci else ""
    text = (HERE / "factory.yml").read_text(encoding="utf-8")
    for mark, value in (("__CI_TRIGGER__", trigger), ("__CRON__", cron or "*/30 * * * *"), ("__LABEL__", label),
                        ("__MINUTES__", minutes or "90"), ("__GHM_REPO__", ghm or SOURCE), ("__GHM_REF__", ref or "master")):
        text = text.replace(mark, value)
    return text


def install(repo: Path, cron: str = "", ci: str = "", ghm: str = "", ref: str = "", minutes: str = "") -> list:
    repo = Path(repo).resolve()
    text, target = render(repo, cron, ci, ghm, ref, minutes), repo / TARGET
    settings_merge.ready(repo, TARGET)
    if target.is_file() and MINE not in target.read_text(encoding="utf-8", errors="replace"):
        return [f"kept       {target} (not this piece's; nothing was written)"]
    settings_merge.swap_in(target, text)
    name, file, by_hand = checks(repo)
    said = [f"workflow   {target}"]
    said += [f"missing    .claude/hooks/{part}: install the `factory` stack" for part in PARTS if not (repo / ".claude" / "hooks" / part).is_file()]
    said += ["owner      add the repo secret CLAUDE_CODE_OAUTH_TOKEN (run `claude setup-token` on your own PC; it uses your subscription)",
             "owner      Settings > Actions > General: allow GitHub Actions to create pull requests, or add a FACTORY_TOKEN secret"]
    if file and by_hand:
        said.append(f"owner      with no FACTORY_TOKEN, set \"ci\": {{\"dispatch\": \"{file}\"}} in .claude/factory.json so `{name}` runs on the factory's PRs")
    elif file:
        said.append(f"owner      {file} has no workflow_dispatch: with no FACTORY_TOKEN its checks will not start on the factory's PRs")
    else:
        said.append("owner      no workflow here runs on pull requests: the factory's own proof will be the only one")
    return said


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    flows = repo / ".github" / "workflows"
    flows.mkdir(parents=True)
    (flows / "tests.yml").write_text("name: Tests\non:\n  pull_request:\n  workflow_dispatch:\njobs: {}\n", encoding="utf-8")
    (repo / ".claude").mkdir()
    (repo / ".claude" / "factory.json").write_text('{"label": "robot", "worker": {"max_minutes": 30}}', encoding="utf-8")
    said = install(repo, cron="0 * * * *")
    text = (repo / TARGET).read_text(encoding="utf-8") if (repo / TARGET).is_file() else ""
    bad += ["the workflow was not written"] * (not text or not said[0].startswith("workflow"))
    bad += ["a placeholder was left in the workflow"] * bool(re.search(r"__[A-Z_]+__", text))
    bad += ["the recipe's label, the cron, the CI name or the work job's minutes did not reach the workflow"] * (
        "label.name == 'robot'" not in text or 'cron: "0 * * * *"' not in text or 'workflows: ["Tests"]' not in text or "timeout-minutes: 90" not in text)
    bad += ["the owner was not told the CI file to dispatch"] * (not any('"dispatch": "tests.yml"' in line for line in said))
    bad += ["the owner was not told about the secret"] * (not any("CLAUDE_CODE_OAUTH_TOKEN" in line for line in said))
    bad += ["a repo without the factory's files was not told"] * (sum(line.startswith("missing") for line in said) != len(PARTS))
    jobs = dict(zip(("plan", "work", "land"), re.split(r"^  (?:plan|work|land):\n", text, flags=re.M)[1:]))
    bad += ["the workflow does not have the three jobs"] * (len(jobs) != 3)
    work = jobs.get("work", "")
    bad += ["the workflow grants something by default"] * ("\npermissions: {}\n" not in text)
    bad += ["the job that runs the worker can write to GitHub"] * ("write" in work or "FACTORY_TOKEN" in work or "persist-credentials: false" not in work)
    bad += ["a job that writes to GitHub holds the model token"] * any("CLAUDE_CODE_OAUTH_TOKEN" in jobs.get(job, "") for job in ("plan", "land"))
    bad += ["a job that writes to GitHub runs the worker or the checks"] * any(
        word in jobs.get(job, "") for job in ("plan", "land") for word in ("factory_work.py", "claude-code", "npm "))
    commands = "\n".join(re.findall(r"run: \|\n((?:          .*\n)+)", text) + re.findall(r"run: (?!\|)(.*)", text))
    bad += ["the commands were not found in the workflow"] * ("factory_land.py deliver" not in commands or "factory.py plan" not in commands)
    bad += ["an expression is pasted into a command"] * ("${{" in commands)
    bad += ["a comment on a pull request, or by a stranger, can wake the factory"] * (
        "!github.event.issue.pull_request" not in text or '["OWNER","MEMBER","COLLABORATOR"]' not in text)
    bad += ["pull_request_target is used"] * ("pull_request_target" in text)
    try:
        import yaml
        doc = yaml.safe_load(text)
        bad += ["the workflow is not the YAML it should be"] * (set(doc["jobs"]) != {"plan", "work", "land"} or doc["permissions"] != {}
                                                               or doc["jobs"]["work"]["permissions"] != {"contents": "read", "issues": "read"})
    except ImportError:
        pass                                                   # no PyYAML here: the text checks above stand alone
    (repo / ".claude" / "factory.json").write_text('{"label": "robot", "worker": {"max_minutes": 5}}', encoding="utf-8")
    again = install(repo, cron="0 * * * *")                    # the recipe's caps changed: the workflow must not
    bad += ["a second install changed the workflow"] * ((repo / TARGET).read_text(encoding="utf-8") != text or not again[0].startswith("workflow"))
    (repo / TARGET).write_text("name: mine\n", encoding="utf-8")
    bad += ["someone else's factory.yml was overwritten"] * (not install(repo)[0].startswith("kept") or (repo / TARGET).read_text(encoding="utf-8") != "name: mine\n")
    (repo / ".claude" / "factory.json").write_text('{"label": "x\' || true"}', encoding="utf-8")
    (repo / TARGET).unlink()
    try:
        install(repo)
        bad.append("a label that would break out of the workflow's condition was written into it")
    except SystemExit:
        bad += ["a refused install still wrote the workflow"] * (repo / TARGET).exists()
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("factory.actions FAILED" if bad else "factory.actions OK")
    return 1 if bad else 0


def option(args: list, name: str) -> str:
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else ""


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    given = sys.argv[1:]
    values = [given[at + 1] for at, word in enumerate(given[:-1]) if word in FLAGS]
    where = settings_merge.repo_arg([word for word in given if word not in values], __doc__, FLAGS)
    for line in install(where, option(given, "--cron"), option(given, "--ci"), option(given, "--ghm"), option(given, "--ref"), option(given, "--minutes")):
        print(line)
