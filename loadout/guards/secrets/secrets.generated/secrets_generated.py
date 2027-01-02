"""The git pre-commit hook that refuses a commit holding a password this computer generated into ghm-shut.env.

    git pre-commit hook:  python -S -B <git folder>/ghm-githooks/secrets_generated.py
    python secrets_generated.py --selftest

A key pattern (secrets.githook) knows a cloud token by its shape. A password made for one install is 64 hex digits, the shape
of any file hash, so no pattern can know it. This hook does not guess: it reads the values out of each ghm-shut.env in the work
tree (guard.compose writes them, and makes each one once) and refuses an added line that holds one, as it is or in base64.
It runs secrets.githook's own patterns too, because git runs one pre-commit hook. The refusal names the file and the
variable and never echoes the value. Taken from each file: values of names holding PASS, SECRET, TOKEN, KEY, SALT or AUTH,
and the password inside an address, 12 characters or more. Not seen: a value split over lines or encoded together with other
text, one kept in another file than ghm-shut.env, and `git commit --no-verify`, which skips every git hook.
The idea of a secret the tool generates and therefore knows is from RAGFlow's first-password code (Apache 2.0).
"""

from __future__ import annotations

import base64
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)       # in the repo; beside the copies once installed
sys.path[:0] = [str(HERE)] + ([str(LOADOUT / "kits"), str(HERE.parent / "secrets.write"), str(HERE.parent / "secrets.githook")] if LOADOUT else [])
import secrets_githook as patterns  # noqa: E402

FILE = "ghm-shut.env"
NAMED = re.compile(r"PASS|SECRET|TOKEN|KEY|SALT|AUTH")
PASSWORD = re.compile(r"\w+://[^:@/\s]*:([^@/\s]+)@")
SHORTEST = 12                               # a shorter value is a word somebody typed, and would match ordinary text


def git(*words: str) -> str:
    return subprocess.run(["git", *words], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def made(text: str) -> dict:
    """{value or its base64: variable name} for the secrets in one ghm-shut.env."""
    out = {}
    for line in text.splitlines():
        name, _, value = line.partition("=")
        name, value = name.strip(), value.strip().strip("\"'")
        if name.startswith("#"):
            continue
        address = PASSWORD.search(value)
        value = address[1] if address else value if NAMED.search(name) else ""
        if len(value) >= SHORTEST:
            out[value] = name
            out[base64.b64encode(value.encode()).decode().rstrip("=")] = name
    return out


def known() -> dict:
    """The generated values of every ghm-shut.env in the work tree, ignored ones too."""
    top, out = git("rev-parse", "--show-toplevel").strip(), {}
    for name in git("-C", top, "ls-files", "-z", "--cached", "--others", "--", f":(glob)**/{FILE}").split("\0"):
        if name and (Path(top) / name).is_file():
            out |= made((Path(top) / name).read_text(encoding="utf-8", errors="replace"))
    return out


def here(diff: str, values: dict) -> list:
    """(file, variable) for every added line of a unified diff that holds a generated value, once each."""
    out, name = [], ""
    for line in diff.splitlines():
        if line.startswith("+++ "):
            name = line[4:].removeprefix("b/")
        elif line.startswith("+"):
            out += [(name, var) for value, var in values.items() if value in line]
    return list(dict.fromkeys(out))


def main() -> int:
    diff = git("diff", "--cached", "-U0", "--no-color", "--text", "--no-textconv", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", "--diff-filter=AMR")
    shaped, ours = patterns.githook_found(diff), here(diff, known())
    for name, kind in shaped:
        print(f"[secrets.githook] {name} holds a secret ({kind}). Put it in an env var or a git-ignored file and commit only "
              "the variable's name.", file=sys.stderr)
    for name, var in ours:
        print(f"[secrets.generated] {name} holds the value generated for {var} in {FILE}. That value belongs to this computer only: "
              f"write ${{{var}}} there instead.", file=sys.stderr)
    import hookchain
    return 1 if hookchain.others("pre-commit", __file__) or shaped or ours else 0


def selftest() -> int:
    import os
    import tempfile
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config
    import importlib.util
    word, token = "f3a9" * 16, "ghp_" + "a" * 36
    env = f"# made\nPOSTGRES_PASSWORD={word}\nDATABASE_URL=postgresql://u:{'Zk3' * 5}@db/x\nAPP_KEY=short\nSITE_HOSTNAME=a-long-host.example\n"
    bad = []
    got = sorted(set(made(env).values()))
    bad += [f"values taken: {got}"] * (got != ["DATABASE_URL", "POSTGRES_PASSWORD"])
    with tempfile.TemporaryDirectory() as tmp:               # end to end: a real pre-commit hook, real commits
        spec = importlib.util.spec_from_file_location("generated_install", HERE / "install.py")
        install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(install)
        top = Path(tmp)
        run = lambda *a: subprocess.run(["git", *a], cwd=top, capture_output=True, text=True)  # noqa: E731
        run("init", "-q"), run("config", "user.email", "t@t"), run("config", "user.name", "t"), run("config", "commit.gpgsign", "false")
        said = install.install(top)
        bad += [f"not written: {said}"] * ("pre-commit written" not in said)
        (top / "deploy").mkdir()
        (top / "deploy" / FILE).write_text(env, encoding="utf-8")
        (top / ".gitignore").write_text(FILE + "\n", encoding="utf-8")

        def commit(name, text, *add):
            (top / name).write_text(text, encoding="utf-8")
            run("add", *add, name)
            done = run("commit", "-qm", name)
            run("reset", "-q")
            return done
        bad += ["a clean commit with a file hash was refused"] * (commit("lock.txt", "sha256:" + "0b7c" * 16 + "\nPOSTGRES_PASSWORD=${POSTGRES_PASSWORD}\n").returncode != 0)
        done = commit("README.md", f"log in with {word}\n")
        bad += ["a generated password was committed"] * (done.returncode == 0)
        bad += ["the refusal echoed the value"] * (word in done.stdout + done.stderr)
        bad += [f"the refusal did not name the file and variable: {done.stderr}"] * ("README.md holds the value generated for POSTGRES_PASSWORD" not in done.stderr)
        bad += ["its base64 was committed"] * (commit("k8s.yaml", f"password: {base64.b64encode(word.encode()).decode()}\n").returncode == 0)
        bad += ["the password of an address was committed"] * (commit("app.py", f"P = '{'Zk3' * 5}'\n").returncode == 0)
        bad += ["ghm-shut.env itself was committed with -f"] * (commit("deploy/" + FILE, env, "-f").returncode == 0)
        (top / "deploy" / FILE).write_text(env, encoding="utf-8")
        done = commit("key.py", f"T = '{token}'\n")
        bad += ["secrets.githook's own check was lost"] * (done.returncode == 0 or "GitHub token" not in done.stderr)
    import hookkit
    return hookkit.report("secrets.generated", bad)


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main())
