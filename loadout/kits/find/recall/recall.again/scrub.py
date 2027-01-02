"""Quoted text, made safe to replay: <private> blocks cut out and secrets withheld, for recall.again and any other
piece that keeps words from a session and shows them later.

    from scrub import clean          clean(text) -> the same text, without them
    python scrub.py [FILE]           the file (or stdin), cleaned, on stdout
    python scrub.py --selftest

secrets.write stops a key from being written into a file; it never sees what a hook reads back out of a transcript and
puts into a new session. This is that second door. Private: every <private>...</private> block goes, nested or not, in
any letter case; an opening tag that starts a line and is never closed takes the rest of the text with it (the writer
asked for privacy), while one named in the middle of a sentence is left. Secrets: every kind secrets.write names, whole
private-key blocks, common service-token prefixes, a value with letters and digits put after a name such as password=,
token: or api_key=, after a flag such as --token, and after Bearer or Basic. A value that is a path, and a name that
only points (secret_name, token_url), are left. A line that still holds a key in hiding (split, escaped, base64, hex, as
secrets.write reads them) is withheld whole. Cut a text short only after cleaning it: a key cut in half has no shape.
Limits: shapes and names, not meaning. A bare password in a sentence, or an unknown service's key with no name beside
it, gets through; so does a value after -u or -p, in XML or a table, after SQL's IDENTIFIED BY, or named only DB_PASS.
On cases it was not fitted to it stopped no more than claude-mem's generic rules did. A name followed by an ordinary
identifier with a digit in it is withheld though it is no secret.
The private tags and the named values follow claude-mem's tag stripping and redaction (Apache-2.0, thedotmack).
Standard library only.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "secrets_write.py").is_file():               # installed: beside it; in GithubMaster: its own piece
    sys.path += [str(p / "guards" / "secrets" / "secrets.write") for p in HERE.parents if p.name == "loadout"][:1]
import secrets_write  # noqa: E402

PRIVATE = "[private, left out]"
SECRET = "[secret withheld]"
TAG = re.compile(r"<(/?)private\b[^<>]*>", re.I)
PEM = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----.*?(?:-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|\Z)", re.S)
SERVICE = re.compile(r"\b(?:gl(?:pat|dt|rt)-[A-Za-z0-9_-]{20,}|npm_[A-Za-z0-9]{36}|hf_[A-Za-z0-9]{30,}|gsk_[A-Za-z0-9]{40,}"
                     r"|xai-[A-Za-z0-9_]{40,}|pypi-AgE[A-Za-z0-9_-]{50,}|whsec_[A-Za-z0-9]{32,}|SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}"
                     r"|do[opr]_v1_[a-f0-9]{64}|shp(?:at|ca|pa|ss)_[a-fA-F0-9]{32}|dckr_[po]at_[A-Za-z0-9_-]{27,}"
                     r"|lin_api_[A-Za-z0-9]{40}|ntn_[A-Za-z0-9]{46}|figd_[A-Za-z0-9_-]{40,}|tvly-[A-Za-z0-9_-]{20,}|SK[0-9a-f]{32})")
HOOK_URL = re.compile(r"(hooks\.slack\.com/services/|discord(?:app)?\.com/api/webhooks/)[A-Za-z0-9_/-]{20,}")
VALUE = r"((?:(?!&\w+=)[A-Za-z0-9_+/=~@#%^&*!?.-]){8,})"        # stops where a query string's next name starts
WHERE = r"(?!\w{0,20}?[_-](?:name|field|url|uri|path|file|dir|endpoint)\b)"   # secret_name, token_url: a pointer, no secret
NAMED = re.compile(r"(?i)((?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|account[_-]?key|session(?:[_-]?id)?(?==))"
                   + WHERE + r"\w{0,24}\\?[\"']?(?:[ \t]*[:=]|[ \t]+(?:is|to)\b)[ \t]*\\?[\"']?)" + VALUE)
FLAG = re.compile(r"(?i)((?<![\w-])--(?:password|passwd|token|secret|api-?key)[ \t]+[\"']?)" + VALUE)
BEARER = re.compile(r"(?i)(\b(?:bearer|basic)[ \t]+)" + VALUE)


def public(text: str) -> str:
    """`text` without its <private> blocks. A close tag pairs with the oldest tag still open, so nesting cannot leak."""
    opens, cuts, closed = [], [], 0
    for tag in TAG.finditer(text):
        if not tag.group(1):
            opens.append(tag.start())
        elif closed < len(opens):
            cuts.append((opens[closed], tag.end()))
            closed += 1
    for start in opens[closed:]:
        if not text[text.rfind("\n", 0, start) + 1:start].strip():      # it starts its line: meant, not mentioned
            cuts.append((start, len(text)))
            break
    out, at = [], 0
    for start, end in sorted(cuts):
        if start >= at:
            out += [text[at:start], PRIVATE]
        at = max(at, end)
    return "".join(out) + text[at:]


def _value(found: re.Match) -> str:
    """The name kept, the value withheld, when the value looks like a secret and not a word or a variable."""
    value = found.group(2)
    if value[0] in "%$*#/~." or not (re.search("[A-Za-z]", value) and re.search("[0-9]", value)):
        return found.group()
    return found.group(1) + SECRET


def clean(text: str) -> str:
    text = PEM.sub(SECRET, public(text))
    for _, pattern in secrets_write.KINDS:
        text = re.sub(pattern, lambda m: m.group() if secrets_write.STAND_IN.search(m.group()) else SECRET, text)
    text = SERVICE.sub(SECRET, text)
    text = HOOK_URL.sub(lambda m: m.group(1) + SECRET, text)
    for pattern in (NAMED, FLAG, BEARER):
        text = pattern.sub(_value, text)
    if not secrets_write.kind(text):
        return text
    return "\n".join(SECRET if secrets_write.kind(line) else line for line in text.split("\n"))


def selftest() -> int:
    bad = []
    key, pw = "ghp_" + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo", "Vq8mZ2" + "rT5wLx"
    body = "MIIEpAIBAAKC" + "AQEA7q9Rk2Zt"
    import base64
    coded = base64.b64encode(key.encode()).decode()
    gone = {"a key": f"use {key} now", "a URL password": f"postgres://admin:{pw}@db.internal/billing",
            "a named password": f"DB_PASSWORD={pw}", "a quoted JSON secret": '{"client_secret": "' + pw + '"}',
            "a password in words": f"the password is {pw}", "a bearer token": f"Authorization: Bearer {pw}{pw}",
            "a key in base64": f"kept as {coded}", "a key body": "-----BEGIN RSA " + f"PRIVATE KEY-----\n{body}\n",
            "a service token": "glp" + "at-" + pw + "9xQ2mK7pW1", "a private block": f"x <private>{pw}</private> y",
            "a nested block": f"<PRIVATE>a <private>b</private> {pw}</PRIVATE>", "an unclosed block": f"done\n<private>\n{pw}",
            "a mention, then a block": f"how <private> works <private>{pw}</private>",
          "a value after a flag": f"deploy --token {pw}{pw} --env prod", "an account key": f"x;AccountKey={pw}{pw};",
          "a changed password": f"changed the password to {pw}", "a session cookie": f"Cookie: session={pw}{pw}",
          "a Twilio key": "sid S" + "K" + "0123456789abcdef" * 2, "the password for twilio": "S" + "K" + "9f8e7d6c5b4a3921" * 2}
    for what, text in gone.items():
        said = clean(text)
        bad += [f"{what} got through"] * any(s in said for s in (key, pw, body, coded, "0123456789abcdef", "9f8e7d6c5b4a3921"))
        bad += [f"{what}: cleaning twice changes it"] * (clean(said) != said)
    for text in ("the password is wrong on the login page", "token: refresh it hourly", 'secret = os.getenv("KEY_2")',
                 "explain how <private> blocks work", "DB_PASSWORD=${DB_PASSWORD}", "max_tokens=4096",
                 "commit 3f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39 fixed it", "api_key = load_key(path)",
                 "password_field: #login-password-2", "secret_name: prod/billing-v2", "pwd is /home/u/project2/src",
                 "--password-stdin and --token $CI_TOKEN2", "token_url = https://auth.example.com/oauth2/token"):
        bad += [f"harmless text changed: {text!r} -> {clean(text)!r}"] * (clean(text) != text)
    said = clean(f"GET /cb?api_key={pw}{pw}&page=2")
    bad += [f"a query string lost its next value: {said!r}"] * (pw in said or "&page=2" not in said)
    said = clean(f"before\nDB_PASSWORD={pw}\nafter <private>n</private> end")
    bad += ["the words around were lost"] * any(w not in said for w in ("before", "DB_PASSWORD=", "after ", " end"))
    for item in bad:
        print("  " + item)
    print("SCRUB FAILED" if bad else "SCRUB OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    raw = Path(sys.argv[1]).read_bytes() if sys.argv[1:] else sys.stdin.buffer.read()
    sys.stdout.buffer.write(clean(raw.decode("utf-8", "replace")).encode("utf-8"))
