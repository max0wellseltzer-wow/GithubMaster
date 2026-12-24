"""Real token counts for a workspace: Anthropic's own counter asked once a text, the answer kept, never an estimate.

    python <GithubMaster>/loadout/kits/limit/budget/budget.count/install.py <repo>
    python install.py --selftest

Copies budget_count.py to <repo>/.claude/hooks/ (its docstring is the command, what it needs and where it keeps counts).
Why: every claim that a notation or a packet "saves tokens" rests on a count, and a proxy tokenizer miscounts Claude
(ticket 18, finding 11: 43% by proxy where the real counter read 38%). Pieces that judge by tokens (the handbrief's
600-token limit, the lab's notations) call this, and say "not counted" where it cannot answer.

nearest: none in the loadout (the bench reads tokens a finished session was billed; nothing counts a text before
it is sent); delta: a count for any text, by the real counter.
Cost every session: none. No hook, no setting, nothing read at start. A count is one HTTPS request the first
time a text is asked about, and a file read after that. The counting endpoint is not billed as a model call.
Needs: ANTHROPIC_API_KEY in the environment and a network that reaches api.anthropic.com, for a text not yet kept.
Quality floor, written before testing (card 008 of ticket 19): it never prints a proxy number as a count.
Measured (the selftest): a text is asked about once and then read from the kept file; with no key the answer is
"not counted", exit 3, and no number; the request itself is sent to a stand-in server on this machine, which
checks its path, headers and body and answers as the reference says the real one does, then with an error, a body
that is no JSON and a body with no count: each of those is "not counted", never a number. NOT TESTED: the real
endpoint. The machine this was built on had no key, so the request's shape is from Anthropic's reference (the
token-counting page of the claude-api reference bundled with Claude Code 2.1.331) and the real counter has not
returned one count. A request with a key that is no key was answered 401, which shows only that the host answers
(a second reader got the same 401 for a wrong path). The first real count is its test. Whether the counting
endpoint is billed is not in that reference page: not known here. Nothing in the loadout calls this yet.
Safe to run again.
"""

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "budget_count.py"   # index.count ships count.py: one name, one piece


def install(repo: Path) -> Path:
    return settings_merge.place(HERE, repo, NAME)


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp()).resolve()   # macOS /var is /private/var, Windows RUNNER~1 a short name
    tool = install(repo)
    bad += ["a second install changed the copy"] * (install(repo).read_bytes() != (HERE / NAME).read_bytes())
    counter = settings_merge.piece(tool)
    cache, asked = repo / "scratch" / "token-counts.jsonl", []

    def stand_in(text: str, model: str) -> int:
        asked.append((text, model))
        return len(text.split()) + 7

    first = counter.count("one two three", "model-a", cache, stand_in)
    again = counter.count("one two three", "model-a", cache, stand_in)
    other = counter.count("one two three", "model-b", cache, stand_in)
    bad += [f"a first count was {first}, not (10, False)"] * (first != (10, False))
    bad += [f"a second ask of the same text was {again}, not (10, True)"] * (again != (10, True))
    bad += ["another model's count was read from the first model's"] * (other != (10, False))
    bad += [f"the counter was asked {len(asked)} times for two different questions"] * (len(asked) != 2)
    bad += ["the default place for kept counts is not <repo>/scratch/token-counts.jsonl"] * (counter.default_cache() != cache)

    def raises(act) -> str:
        try:
            act()
        except counter.NotCounted as why:
            return str(why)
        return ""

    for what, answer in (("zero", 0), ("a negative number", -5), ("a fraction", 2.5), ("True", True), ("no number", None)):
        bad += [f"an answer of {what} was kept as a count"] * (not raises(lambda: counter.count(f"text for {what}", "model-a", cache, lambda t, m: answer)))
    bad += ["an empty text was counted"] * (not raises(lambda: counter.count("", "model-a", cache, stand_in)))
    kept = cache.read_text(encoding="utf-8").strip().split("\n")
    bad += [f"{len(kept)} lines kept for two counts"] * (len(kept) != 2)

    # The request itself, against a stand-in server here: the path, the headers and the body the reference names.
    import http.server
    import threading
    seen, answers = [], []

    class Stand(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])).decode("utf-8"))
            seen.append((self.path, self.headers.get("x-api-key"), self.headers.get("anthropic-version"), body))
            code, text = answers.pop(0)
            self.send_response(code)
            self.end_headers()
            self.wfile.write(text.encode("utf-8"))

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Stand)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    real_url, counter.URL = counter.URL, f"http://127.0.0.1:{server.server_port}/v1/messages/count_tokens"
    os.environ["ANTHROPIC_API_KEY"], had_key = "selftest-key", os.environ.get("ANTHROPIC_API_KEY")
    try:
        answers += [(200, '{"input_tokens": 12}'), (500, "down"), (429, "slow"), (200, "<html>"), (200, "[1, 2]"), (200, '{"tokens": 5}')]
        got = counter.count("a text\u2028with\r\nodd breaks", "claude-fable-5-2", repo / "live.jsonl")
        bad += [f"a real answer of 12 came back as {got}"] * (got != (12, False))
        bad += [f"the request was not the documented one: {seen[:1]}"] * (seen[:1] != [(
            "/v1/messages/count_tokens", "selftest-key", "2026-10-21",
            {"model": "claude-fable-5-2", "messages": [{"role": "user", "content": "a text\u2028with\r\nodd breaks"}]})])
        for what in ("HTTP 500", "HTTP 429", "a body that is no JSON", "a JSON list", "an answer with no input_tokens"):
            bad += [f"{what} gave a count"] * (not raises(lambda: counter.count(f"text for {what}", "m", repo / "live.jsonl")))
        bad += ["a failed count was kept"] * (len((repo / "live.jsonl").read_text(encoding="utf-8").strip().split("\n")) != 1)
    finally:
        server.shutdown()
        counter.URL = real_url
        os.environ.pop("ANTHROPIC_API_KEY") if had_key is None else os.environ.__setitem__("ANTHROPIC_API_KEY", had_key)
    bad += ["the real address is not the documented one"] * (real_url != "https://api.anthropic.com/v1/messages/count_tokens")

    # A kept file that was damaged or edited gives no number: the counter is asked again.
    odd = repo / "odd.jsonl"
    key_of = lambda text, model: __import__("hashlib").sha256(json.dumps([model, text]).encode("utf-8")).hexdigest()  # noqa: E731
    odd.write_text('{"sha": "' + key_of("cut", "m") + '", "tok\n' + json.dumps({"tokens": -3.5, "sha": key_of("edited", "m")}) + "\n"
                   + json.dumps({"sha": key_of("no newline", "m"), "tokens": 9}), encoding="utf-8")
    for text, want in (("cut", (4, False)), ("edited", (4, False)), ("no newline", (9, True)), ("cut", (4, True))):
        got = counter.count(text, "m", odd, lambda t, m: 4)
        bad += [f"a kept file with a damaged line: {text!r} gave {got}, not {want}"] * (got != want)
    bad += ["model and text share a key when a line break moves between them"] * (key_of("X\nY", "m") == key_of("Y", "m\nX"))
    crlf = repo / "crlf.txt"
    crlf.write_bytes(b"line one\r\nline two\r\n")
    sent = []
    counter.ask_counter, real_ask = (lambda t, m: sent.append(t) or 5), counter.ask_counter
    code = counter.main([str(crlf), "--cache", str(repo / "c.jsonl")])
    counter.ask_counter = real_ask
    bad += [f"a CRLF file was counted as {sent!r}"] * (code != 0 or sent != ["line one\r\nline two\r\n"])

    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True, env=env)  # noqa: E731
    none = run("--text", "never counted before", "--cache", str(cache))
    bad += [f"with no key: exit {none.returncode}, said {none.stdout.strip()!r}"] * (
        none.returncode != 3 or not none.stdout.startswith("not counted") or any(ch.isdigit() for ch in none.stdout.split("\t")[0]))
    held = run("--text", "one two three", "--model", "model-a", "--cache", str(cache))
    bad += [f"a kept count with no key: exit {held.returncode}, said {held.stdout.strip()!r}"] * (
        held.returncode != 0 or not held.stdout.startswith("10\t") or "(kept)" not in held.stdout)
    bad += ["files and --text together were accepted"] * (run(str(tool), "--text", "x").returncode != 2)
    bad += ["a file that is not there was accepted"] * (run(str(repo / "none.md")).returncode != 2)
    bad += ["a misspelled option was accepted"] * (run("--txet", "x").returncode != 2)
    one = counter.count("single", "model-a", cache, lambda t, m: 1)             # a count of 1 is a count; of 0 is none
    bad += [f"a count of 1 was refused or not kept: {one}"] * (one != (1, False) or counter.count("single", "model-a", cache, stand_in) != (1, True))
    try:
        counter.count("nothing", "model-a", cache, lambda t, m: 0)
        bad.append("a count of 0 was taken")
    except counter.NotCounted:
        pass
    with cache.open("a", encoding="utf-8") as handle:                            # a kept 0 is no count: ask again
        handle.write(json.dumps({"sha": counter.hashlib.sha256(json.dumps(["model-a", "zeroed"]).encode("utf-8")).hexdigest(),
                                 "model": "model-a", "tokens": 0, "chars": 6}) + "\n")
    bad += ["a kept count of 0 was served"] * (counter.count("zeroed", "model-a", cache, lambda t, m: 4) != (4, False))

    # --split folded in from spend.myth (2026-12-18): bytes at start versus on call, and not 0 on call for a folder of skills
    top = repo / "skills"
    for name in ("a", "b"):
        (top / name / "ref").mkdir(parents=True)
        (top / name / "SKILL.md").write_bytes(b"---\nname: " + name.encode() + b"\ndescription: d\n---\n" + b"x" * 100)
        (top / name / "ref" / "r.md").write_bytes(b"r" * 50)
    (top / "NOTE.md").write_bytes(b"n" * 30)
    one = counter.split(top / "a")
    bad += [f"one skill split {one}, wanted (start 23, call 158)"] * (one != (23, 158))
    bad += ["SKILL.md path differs from its folder"] * (counter.split(top / "a" / "SKILL.md") != one)
    many = counter.split(top)
    bad += [f"a folder of skills split {many}, wanted (start 46 + 30, call 316): 0 on call is the old bug"] * (many != (76, 316))
    bad += ["a plain file is not all at start"] * (counter.split(top / "NOTE.md") != (30, 0))
    import contextlib
    import io
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        code = counter.main(["--split", str(top / "a")])
    bad += [f"--split printed {said.getvalue()!r}"] * (code != 0 or "at start: 23 bytes" not in said.getvalue() or "on call: 158 bytes" not in said.getvalue())

    for item in bad:
        print("  " + item)
    print("BUDGET COUNT FAILED" if bad else "BUDGET COUNT OK (asked once, then kept; the documented request sent to a stand-in; 5 bad answers and no key "
          "give no number; the real counter was NOT asked)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"budget.count installed: {install(a.repo)}")
