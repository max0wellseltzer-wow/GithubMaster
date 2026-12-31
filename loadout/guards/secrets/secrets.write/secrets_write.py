"""Refuses a Write, Edit, MultiEdit, NotebookEdit or Bash command whose new text holds a secret: a private key, a cloud or API token.

    PreToolUse hook (Write|Edit|MultiEdit|NotebookEdit|Bash):  python -S -B .claude/hooks/secrets_write.py
    python secrets_write.py --selftest

Kinds named: private key, AWS key, GitHub token, Slack token, Anthropic key, OpenAI-style key, Google API key, Stripe live key, a password inside a
URL (postgres://user:pw@host). Let through: AWS's documented example keys (...EXAMPLE) and URL placeholders
(user:password@, user:${VAR}@, user:<pw>@, user:PASSWORD@, postgres:postgres@, a password saying example,
dummy, fake or test). Also caught: a key split
across MultiEdit edits, and one a shell joins from quotes (AKIA"ABC"DEF). And one that is hidden: pieces joined in code
("ghp_" + "abc", "ghp_" "abc", "".join([...])), \\x escapes, base64 and hex. A hidden one that is plainly made up (one
letter over and over, or the alphabet in order) passes, so a test can still build a fake key. Not seen: a key taken apart
into variables, reversed, or encrypted. The refusal
names the kind and never echoes the secret. Only the text being written is read, not the file it lands in.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

KINDS = [("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|PuTTY-User-Key-File-\d:"),
         ("AWS access key", r"A(?:KIA|SIA)(?![0-9A-Z]{9}EXAMPLE)[0-9A-Z]{16}"),   # AWS's own documented example keys pass
         ("AWS secret key", r"(?i:aws_?secret_?(?:access_?)?key)\W{1,4}(?![A-Za-z0-9/+]*EXAMPLE)[A-Za-z0-9/+]{40}(?![A-Za-z0-9/+])"),
         ("GitHub token", r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{20,}|\bnpm_[A-Za-z0-9]{36}"),
         ("Slack token", r"xox[baprs]-[A-Za-z0-9-]{10,}|\bxapp-\d-[A-Za-z0-9-]{10,}|hooks\.slack\.com/services/T\w+/B\w+/\w{20,}"),
         ("Anthropic key", r"sk-ant-[A-Za-z0-9_-]{10,}"),
         ("OpenAI-style key", r"sk-[A-Za-z0-9]{32,}|(?<![A-Za-z0-9])sk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{20,}"),
         ("Google API key", r"AIza[0-9A-Za-z_-]{35}"),
         ("Stripe live key", r"(?:sk|rk)_live_[0-9A-Za-z]{24,}"),
         ("JSON web token", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{16,}"),   # header.payload.signature
         ("password in a URL", r"\b[a-z][a-z0-9+.-]{1,15}://(?!\[[^\s@]*(?:\]@|@\]))([^\s:/@'\"]+):"      # user:pw@, unless [user:pw] is a form to fill in, pw is the user,
                               r"(?!\1@)(?![A-Z0-9_-]+@)"                              # an ALL_CAPS placeholder,
                               r"(?!(?i:pass(?:wor)?d?|pwd|secret|changeme|hunter2|x+|\*+)@)"  # a well-known stand-in,
                               r"(?![^\s@]*(?i:example|dummy|fake|test))"               # or says it is not real
                               r"[^\s:/@'\"$<{%]{4,}@")]


def texts(ask: dict) -> list:
    """The new text of a Write, Edit, MultiEdit or NotebookEdit, or a Bash command."""
    got = [ask.get("content"), ask.get("new_string"), ask.get("new_source"), ask.get("command")]
    got += [e.get("new_string") for e in ask.get("edits") or [] if isinstance(e, dict)]
    return [t for t in got if isinstance(t, str)]


JOINED = re.compile(r"""(["'`])\s*(?:\+|\.|\\?\r?\n|\\)?\s*(?:\\?\r?\n\s*)?[rbuf]{0,2}(["'`])""", re.I)       # "a" + "b", "a" "b", over a line end too
LISTED = re.compile(r"join\(\s*[\[(]([^\])]{8,2000})[\])]")
RUNS = re.compile(r"(?<![A-Za-z0-9+/_-])(?:[A-Za-z0-9+/]{24,}|[A-Za-z0-9_-]{24,})={0,2}")
MOST = 2000             # encoded runs read in one text: a file of data does not slow the write
STAND_IN = re.compile(r"([xX0])\1{11}")      # ghp_xxxxxxxxxxxx: a blank to fill in, no key anybody was given
MADE_UP = re.compile(r"abcdefgh|12345678|(.)\1{7}|(..)\2{5}|(...)\3{4}", re.I)


def hidden(text: str) -> list:
    """The texts `text` hides: its string pieces joined, its \\x escapes read, its base64 and hex runs decoded."""
    out = []
    if JOINED.search(text):
        out.append(JOINED.sub("", text))
    out += [re.sub(r"""["'`\s,]""", "", m) for m in LISTED.findall(text)]
    if "\\x" in text:
        out.append(re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), text))
    for n, m in enumerate(RUNS.finditer(text)):
        if n >= MOST:
            break
        run = m.group().rstrip("=")
        try:
            if len(run) % 2 == 0 and re.fullmatch(r"[0-9a-fA-F]+", run):
                out.append(bytes.fromhex(run).decode("latin-1"))
            out.append(base64.b64decode(run.replace("-", "+").replace("_", "/") + "=" * (-len(run) % 4)).decode("latin-1"))
        except (ValueError, binascii.Error):
            pass
    return out


def kind(text: str) -> str:
    bare = text.replace('"', "").replace("'", "")
    plain = next((name for name, pattern in KINDS if any(not STAND_IN.search(m.group())            # ghp_xxxxxxxx in a how-to
                                                         for t in (text, bare) for m in re.finditer(pattern, t))), "")
    if plain:
        return plain
    for shown in hidden(text):
        for name, pattern in KINDS:
            if name != "password in a URL" and any(not MADE_UP.search(m.group()) for m in re.finditer(pattern, shown)):
                return name
    return ""


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input")
    found = ""
    if isinstance(ask, dict):
        parts = texts(ask)
        found = kind("\n".join(parts)) or kind("".join(parts))
    if not found:
        return None
    rest = parts
    for word in re.findall(r"[^\s'\"`,;<>]{12,}", kit.said_by_person(kit.transcript(ev))):
        rest = [part.replace(word, "") for part in rest] if kind(word) else rest
    if not (kind("\n".join(rest)) or kind("".join(rest))):       # every key in it is one the owner typed himself: his to decide
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
                f"This puts the {found} you gave into a file or a command as it is: whoever can read that can use it. Allow it only if you meant exactly that."}}
    return kit.deny(f"[secrets.write] This edit or command holds a secret ({found}). Put it in an env var or a git-ignored "
                    "file and write only the variable's name here.")


def selftest() -> int:
    bad = []
    top, key = kit.sandbox(), "ghp_" + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo"
    log = top / "said.jsonl"
    for said_first, want in ((f"write {key} straight into config.py", "ask"), ("write the token into config.py", "deny")):
        log.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": said_first}}) + "\n", encoding="utf-8")
        got = (reply({"transcript_path": str(log), "tool_input": {"content": f"T = '{key}'"}}) or {}).get("hookSpecificOutput", {}).get("permissionDecision")
        bad += [f"after {said_first[:20]!r}: {got}, not {want}"] * (got != want)
    cases = {"private key": "-----BEGIN RSA " + "PRIVATE KEY-----\nx", "AWS access key": "AKIA" + "ABCDEFGHIJKLMNOP",
             "GitHub token": "ghp_" + "a" * 36, "Slack token": "xoxb-" + "1234567890-abc",
             "Anthropic key": "sk-ant-" + "api03-abcdefgh", "OpenAI-style key": "sk-" + "A1" * 20,
             "Google API key": "AIza" + "B" * 35, "Stripe live key": "sk_live_" + "c" * 24,
             "password in a URL": "postgres://admin:" + "hunter2pass@db.example.com/x",
             "JSON web token": "eyJ" + "hbGciOiJIUzI1NiJ9" + ".eyJ" + "zdWIiOiIxMjM0NTY3ODkwIn0" + "." + "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"}
    for want, text in cases.items():
        for tool in ({"content": text}, {"new_string": text}, {"edits": [{"new_string": text}]},
                     {"new_source": text}, {"command": "echo " + text}):
            said = reply({"tool_input": tool})
            why = (said or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
            bad += [f"missed {want}"] * (want not in why)
            bad += [f"echoed {want}"] * (text in why)
    for tool in ({"edits": [{"new_string": "AKIAABCDEF"}, {"new_string": "GHIJKLMNOP"}]},
                 {"command": 'echo AKIA"ABCDEFGHIJ"KLMNOP'}):
        bad += ["missed split"] * (reply({"tool_input": tool}) is None or "you gave" in str(reply({"tool_input": tool})))      # nobody gave it (2026-12-31)
    for hole in ("sk-proj-" + "Ab1_" * 15, "ghs_" + "a" * 36, "ghu_" + "a" * 36, "ASIA" + "ABCDEFGHIJKLMNOP", "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----",
                 "https://hooks.slack.com/services/T01234567/B01234567/" + "a" * 24, "glpat-" + "a" * 20, "xapp-" + "1-A0123456789-abc", "PuTTY-User-Key-" + "File-3: ssh-rsa",
                 "aws_secret_access_key = " + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo/x+Z", "npm_" + "a" * 36):
        bad += [f"missed {hole[:9]}"] * (reply({"tool_input": {"content": hole}}) is None)     # real key shapes the list once missed
    edge = {"AWS access key": ("AKIA", "A", 16), "GitHub token": ("ghp_", "a", 20), "GitHub token pat": ("github_pat_", "a", 20),
            "Slack token": ("xoxb-", "1", 10), "Anthropic key": ("sk-ant-", "a", 10), "OpenAI-style key": ("sk-", "a", 32)}
    for want, (pre, ch, n) in edge.items():     # the shortest token each pattern takes, and one char under
        bad += [f"missed at minimum {want}"] * (reply({"tool_input": {"content": pre + ch * n}}) is None)
        bad += [f"flagged below minimum {want}"] * (reply({"tool_input": {"content": pre + ch * (n - 1)}}) is not None)
    real = "ghp_" + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo"             # made for this test; no server ever gave it out
    head, tail = real[:4], real[4:]
    coded = base64.b64encode(real.encode()).decode()
    pem = "-----BEGIN RSA " + "PRIVATE KEY-----\nMIIEow"
    for shape in (f'k = "{head}" + "{tail}"', f"k = '{head}' '{tail}'", f'k = ("{head}"\n     "{tail}")', f'k = "{head}" + \\\n  "{tail}"',
                  f'k = "".join(["{head}", "{tail[:20]}", "{tail[20:]}"])', f"k = '{coded}'", f"data: {base64.urlsafe_b64encode(real.encode()).decode()}",
                  real.encode().hex(), "\\x67\\x68\\x70_" + tail, "tls.key: " + base64.b64encode(pem.encode()).decode(),
                  "x" + base64.b64encode(("token=" + real).encode()).decode()[:0] + " " + base64.b64encode(("token=" + real).encode()).decode()):
        said = reply({"tool_input": {"content": shape}})
        bad += [f"missed a hidden key: {shape[:12]}"] * (said is None) + ["echoed a hidden key"] * (real in str(said))
    for fine in ('"ghp_" + "a" * 36', '"AKIA" + "ABCDEFGHIJKLMNOP"', '["alpha", "beta", "gamma"]', "sha: " + "9f8e7d6c5b4a39281706f5e4d3c2b1a098765432",
                 "integrity sha512-" + base64.b64encode(bytes(range(64))).decode(), base64.b64encode(b"just some plain words, nothing in them").decode(),
                 'print("a" + "b")', "data:image/png;base64," + base64.b64encode(bytes(range(256)) * 40).decode()):
        bad += [f"flagged {fine[:30]}"] * (reply({"tool_input": {"content": fine}}) is not None)
    secret = "ghp_" + "a" * 36
    bad += ["flagged a secret only in old_string"] * (reply({"tool_input": {"old_string": secret, "new_string": "x"}}) is not None)
    bad += ["missed a secret in a later edit"] * (reply({"tool_input": {"edits": [{"new_string": "x"}, {"new_string": "y"}, {"new_string": secret}]}}) is None)
    for ok in ("disk-image-with-a-very-long-name-for-backups", "sk-proj-short", "ghost_" + "a" * 30, "ASIA" + "IOSFODNN7EXAMPLE", "API_KEY = os.environ['KEY']", "sk-short", "ask-ant", "aws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCY" + "EXAMPLEKEY", "aws_secret_access_key = os.environ['X']", "AKIA123", "AKIA" + "IOSFODNN7EXAMPLE",
               "postgres://user:password@localhost/db", "postgres://u:${PGPASS}@h/db", "redis://:<pw>@h:6379",
               "https://example.com:8080/x", "postgresql://postgres:postgres@localhost/t",
               "http://brd-customer-C-zone-Z:PASSWORD@x", "https://user:hunter2@h", "npm config set proxy http://[user:pwd]@domain.tld:port", "scheme://[user:passwd@]proxy.server:port", "http://user:pwd@h", "mysql://u:testpw99@h", "see http://a.b/c?x=1:2@3", "git@github.com:o/r.git"):
        bad += [f"flagged {ok}"] * (reply({"tool_input": {"content": ok}}) is not None)
    bad += ["spoke on no input"] * (reply({}) is not None)
    return kit.report("SECRETS.WRITE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
