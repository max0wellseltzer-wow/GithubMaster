"""Secrets masked before Deck writes text to disk (the bank's blobs, trim's out/*.log, hook overflow files).

Block C (2026-12-07): a secret planted in a test repo was printed by a Bash command and ended up in DECK_HOME
bank/blobs and out/*.log. The tool output Claude sees is not changed here; only Deck's own copies are masked.
Known key shapes (Anthropic, OpenAI, GitHub, AWS, Slack, Google, JWT, PEM private keys) and any NAME=value whose NAME
says token, secret, password or key. tags(): hook output never carries a harness tag (Block A15, 2026-12-07: a
`</system-reminder>` in a note or a file closed the reminder Claude Code wraps hook text in). No Deck imports: the fast hook path (bank, trim) loads it.
"""
import re

# Each pattern matches the whole secret, not only enough to spot it: what matches here is what gets masked (scrub below,
# redact in deck/lace/egress.py). EDGE is a word edge, also where the text spells a line break or a space as an escape: in
# `\nghp_...` (JSON in a string, a curl -d) or `%20ghp_...` the n and the 0 are no letters of the key.
EDGE = r"(?:\b|(?<=\\[nrtfv])|(?<=\\u00[0-7][0-9A-Fa-f])|(?<=\\x[0-7][0-9A-Fa-f])|(?<=%[0-7][0-9A-Fa-f]))"


def _word(rx: str):
    """rx from an EDGE on. rx is looked for first because that fails fast: every shell output passes here."""
    return re.compile(f"(?={rx}){EDGE}{rx}")


# A variable in place of a password. One in small letters only when its name says so: `$tr0ngword` may be the password.
VARIABLE = (r"(?:\$[A-Z_][A-Z0-9_]*|\$\{\w+\}|\$env:\w+|%[A-Z_][A-Z0-9_]*%|"
            r"\$[a-z_]*(?:token|passw|pass|pw|secret|key|pat)[a-z_]*)")
INSIDE = r"[\"'](?![,:;}\])\s])"  # a quote that is part of a word
PEM = re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----.*?(?:-----END (?:[A-Z]+ )?PRIVATE KEY-----|\Z)", re.S)
# A block with no END line is a cut paste, or a question about the header: the key is what sticks to the header and the
# lines after it that are one word, or hold a run of base64 behind something else (a log's time and level), and the short
# last one of those. The prose after that stays (on disk, scrub's PEM takes it too).
LOGGED = (r"[^\n]{0,120}?(?:Proc-Type: [^\n]*|DEK-Info: [^\n]*(?:\n[^\n]{0,60}(?=\n))?|"
          r"(?<![A-Za-z0-9+/])(?=[A-Za-z+/]*\d)(?=[a-z0-9+/]*[A-Z])[A-Za-z0-9+/]{40,}[^\n]*"
          r"(?:\n[^\n]{0,120}?(?<![\w+/])(?=[a-z0-9+/]*[A-Z])(?=[A-Z0-9+/]*[a-z])[A-Za-z0-9+/]{8,39}={0,2}[ \t\r]*(?=\n|\Z))?)")
KEY = re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----(?:.*?-----END (?:[A-Z]+ )?PRIVATE KEY-----|"
                 r"\S*(?:[ \t]+[A-Za-z0-9+/=]{40,})*(?:\s*\n(?:[ \t>|:\d+-]*(?:[A-Za-z0-9+/=]{40,}|"
                 rf"(?:(?:Proc-Type|DEK-Info): [^\n]*|\S+)(?=[ \t\r]*(?:\n|\Z)))|{LOGGED}))*)", re.S)
SECRET = [
    ("anthropic key", _word(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai key", _word(r"sk-(?:proj-)?[A-Za-z0-9]{32,}")),
    ("github token", _word(r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("aws key", _word(r"(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("slack token", _word(r"xox[abposr]-[A-Za-z0-9-]{10,}")),
    ("google key", _word(r"AIza[0-9A-Za-z_-]{35}\b")),
    ("private key", KEY),
    # The edge first: a base64 file can hold eyJ (`{"`) thousands of times, and each would be read on to the file's end.
    ("jwt", re.compile(rf"(?=eyJ){EDGE}eyJ[A-Za-z0-9_-]{{8,}}\.eyJ[A-Za-z0-9_-]{{8,}}\.[A-Za-z0-9_-]{{8,}}")),
    # 2026-12-07 probes leaked these; shapes from gitleaks' default rules (github.com/gitleaks/gitleaks,
    # config/gitleaks.toml: openai-api-key, stripe-access-token, npm-access-token, huggingface-access-token, gitlab-pat,
    # curl-auth-header), widened where gitleaks pins exact lengths: masking a little more is the safe side.
    ("openai key", _word(r"sk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{20,}")),
    ("stripe key", _word(r"(?:sk|rk)_(?:test|live|prod)_[A-Za-z0-9]{10,}")),
    ("npm token", _word(r"npm_[A-Za-z0-9]{36,}")),
    ("huggingface token", _word(r"hf_[A-Za-z]{34}[A-Za-z0-9]*")),
    ("gitlab token", _word(r"glpat-[\w-]{20,}(?:\.[\w-]+)*")),
    ("bearer", re.compile(r"(?i)(?:(?<=\bBearer )|(?<=\\[nrt]Bearer )|(?<=\bBearer%20))[\w=~@.+/-]{16,}")),
    # Redis writes no user name (redis://:pw@host); there a variable or the word password is no secret. A port, or a quote
    # that ends the address in JSON, is followed by other text: {"url":"http://localhost:3000","email":"a@b.test"}.
    ("url password", re.compile(rf"(?<=://)(?:(?:[^\s:/@\"']|{INSIDE})+:(?!{VARIABLE}@|\d{{2,5}}[,;<>()|?#])|"
                                rf":(?!\$|<|[*{{]{{2}}|passw(?:or)?d@))(?:[^\s/@\"']|{INSIDE}){{3,}}(?=@)")),
]
# Quotes may be escaped: JSON in a string, {\"password\":\"...\"}. Q: such a quote; VALUE ends before one.
Q = r"(?:\\{0,8}[\"'])?"
VALUE = r"((?:[^\s\"',;\\]|\\(?!\\{0,8}[\"'])){8,})"
ASSIGN = re.compile(r"(?i)((?<![\w.-])[\w.-]{0,40}?(?:token|secret|passw(?:or)?d|api[_-]?key|access[_-]?key|private[_-]?key|"
                    rf"client[_-]?secret)[\w.-]{{0,40}}{Q}\s*[:=]\s*{Q}){VALUE}")
# A name that says key says a secret (SSH_KEY, signing_key) or a place in a table, a cache or a store: _key() tells them apart.
KEYED = re.compile(rf"(?i)((?<![\w.-])[\w.-]{{0,40}}?key(?:[_-]?(?:v?\d+|b(?:ase)?64|hex))?)({Q}\s*[:=]\s*{Q}){VALUE}")
SECRET_KEY = re.compile(r"(?i)(?:encrypt(?:ion)?|decrypt(?:ion)?|signing|cipher|hmac|fernet|licen[sc]e|webhook|deploy|master|"
                        r"(?<![a-z])(?:ssh|auth|jwt|aes|rsa|gpg|pgp|tls|ssl))[._-]?key|(?-i:AccountKey)")
PLAIN_KEY = re.compile(r"(?:PUBLIC|PUB|PRIMARY|FOREIGN|CACHE|SORT|PARTITION|INDEX|GROUP|UNIQUE|ROW|LOOKUP|REGISTRY|STORAGE|"
                       r"QUERY|CONFIG|ROUTING|IDEMPOTENCY|DEDUPE?|HOT|ISSUE|JIRA|TICKET|JOIN|ORDER)_?KEY")
# What is written in place of the secret: a variable, a call, a path to it, a file's name, a server.
NOT_IT = re.compile(r"[$<{(\[*`%]|[A-Za-z_][\w.:]*[(\[{]|(?:~|\.\.?|[A-Za-z]:)?[\\/][\w.\\/ -]*$|"
                    r"[\w./\\-]+\.(?:pem|key|crt|cer|pub|p12|pfx|jks|asc|gpg|json|csv|tsv|txt|ya?ml|toml|xml|html?|md|log|ini|cfg|conf|"
                    r"env|png|jpe?g|gif|svg|pdf|zip|t?gz|tar|parquet|sqlite|db)$|[\w-]+(?:\.[\w-]+)+:\d{2,5}$")
# A name in code is made of words, a number in it is a size or a version (settings.SIGNING_KEY, Uint8Array, apache-2.0); in
# a random key letters and digits take turns.
SIZE = r"(?:8|16|32|64|128|192|256|384|512|1024|2048|4096|25519)(?=[A-Z_]|$)"
WORDS = re.compile(rf"[A-Za-z_]+(?:{SIZE}[A-Za-z_]*)*")


def _in_code(sep: str, val: str, quoted: bool) -> bool:
    """Whether what a name that says key is set to is a name itself, or a word: a type, another variable, a header."""
    val = val.rstrip(".:)}]")
    parts = val.split(".")
    env = not re.search(r"\s|:", sep)  # NAME=value: there only another variable's name is no secret
    if len(parts) > 1 and all(WORDS.fullmatch(x) for x in parts) and not quoted:
        return not env or "key" in parts[-1].lower()
    if env:
        return False
    if quoted:  # 'auth-token', "X-Auth-Key", "apache-2.0": two or three short words
        return len(val) <= 14 and bool(re.fullmatch(
            r"[A-Za-z]+(?:(?:[-_ .]|(?=[A-Z]))[A-Za-z]+){0,2}(?:-\d(?:\.\d)*(?:-[a-z]+)?)?", val))
    return len(val) <= 12 and val.isalpha() or bool(re.fullmatch(r"[A-Z]+(?:_[A-Z]+)+", val)) or any(c.isdigit() for c in val) and bool(WORDS.fullmatch(val)) or \
        bool(re.fullmatch(r"[A-Z]{2,5}-\d(?:\.\d)*(?:-[a-z]+)?", val))


def _key(m) -> str:
    name, sep, val = m.groups()
    digit, quoted = re.search(r"\d", val), sep[-1] in "\"'"
    if NOT_IT.match(val):
        return m.group(0)
    if SECRET_KEY.search(name):
        hit = (name.isupper() or quoted or digit and not re.match(r"[A-Za-z_]\w*\.[\w.]+$", val)  # self.key2 is code
               ) and not _in_code(sep, val, quoted)
    else:
        hit = (name.isupper() and "_" in name and not PLAIN_KEY.search(name) and sep[0] == "="  # a line of a .env
               and digit and re.search(r"[A-Za-z]", val) and not re.fullmatch(r"[a-z]+(?::(?:[a-z]+|\d+))+", val))  # user:12:name
    return name + sep + "[SECRET]" if hit else m.group(0)


# A quoted value with a space, a comma or a semicolon in it. Where the name is no NAME= of a .env, that is a pass phrase or a
# line of text (`"wrong_password": "Wrong password, try again"`): a text speaks of the password or to its reader, or begins
# as a sentence does, and its digits stand alone (at least 8 characters).
QUOTED = re.compile(r"""(?i)((?<![\w.-])[\w.-]{0,40}?(?:token|secret|passw(?:or)?d|key)\d{0,3})(["']?\s*[:=]\s*)"""
                    r"""(["'])((?:\\.|(?!\3)[^\\\n]){8,})\3""")
LABEL = re.compile(r"(?i)passw|pass ?phrase|secret|token|\bkey|sign in|mot de passe|kennwort|contrase|\bclave|\bsenha|wachtwoord|"
                   r"has[łl]o|heslo|парол|[?:]$|\b(?:at least|your|you|must|enter|does not|try again|one of|characters)\b|"
                   r"(?-i:^[A-Z][a-zß-ÿ]+,?(?: [\wÀ-ſ,]+)*? [a-zß-ÿ][\wÀ-ſ]*\b)")
CODED = re.compile(r"\d{4}|[^\W\d]\S*\d|\d\S*[^\W\d]")


def _quoted(m) -> str:
    name, sep, q, val = m.groups()
    if not re.search(r"[\s,;]", val) or NOT_IT.match(val) or val[0] in " ,;+&.)" and val[-1] in " ,;+&(":
        return m.group(0)  # one word: ASSIGN and KEYED; or code between two texts, "&password=" + pw + "&x="
    says = re.search(r"(?i)(?:passw(?:or)?d|secret)\d*$", name) or SECRET_KEY.search(name)
    if name.isupper() and sep == "=":
        hit = says or not PLAIN_KEY.search(name) and (name.endswith("TOKEN") or CODED.search(val))
    else:
        hit = says and (CODED.search(val) or not LABEL.search(val))
    return name + sep + q + "[SECRET]" + q if hit else m.group(0)


# Only on disk: what a password follows by its place, not its shape. A plain word there (Basic authentication, --password
# PASSWORD) stays, so where the name alone does not say it, it takes letters and digits.
MIXED = r"(?=[^\s\"',;]*\d)(?=[^\s\"',;]*[A-Za-z])"
GIVEN = [
    re.compile(rf"(?i)(\bauthorization{Q}\s*[:=]\s*{Q}(?:Basic|token|ApiKey)\s+)(?=[\w+/-](?-i:[\w+/-]*?[A-Z\d=]))"
               r"[\w+/.-]{8,}={0,2}"),
    re.compile(r"((?<![\w-])--(?:[a-z]+-)*(?:password|passwd|pass|token|secret|api-?key)"
               rf"(?:\s+|={Q}){Q}){MIXED}{VALUE}"),
    re.compile(r"(\bcurl\b(?:[^\n|;]|\\\r?\n){0,300}?\s(?:-u|--user)[ =]?[\"']?[^\s:\"'$]{1,80}:)"
               r"(?![$<{*%]|(?:pass\w*|pw|token|secret|key|x+)\b)[^\s\"']{4,}"),
    re.compile(rf"([Pp](?i:ass){Q}\s*[:=]\s*{Q}){MIXED}{VALUE}"),  # db_pass, "smtpPass": see WHOSE
    re.compile(r"((?<![\w.-])(?:[A-Z0-9_]{0,30}(?:DB|SMTP|MAIL|SQL|REDIS|ADMIN|ROOT)_PASS=[\"']?|"
               rf"[A-Z][A-Z0-9_]{{0,40}}_PASS=[\"']?{MIXED})){VALUE}"),
]
WHOSE = re.compile(r"(?i)(?:db|database|smtp|mail|sql|postgres|mongo|redis|ftp|user|admin|root|auth|login)[_-]?$")


def _given(m) -> str:
    val = m.group(0)[m.end(1) - m.start():]
    plain = m.group(1)[:4].lower() == "pass" and not WHOSE.search(m.string[max(0, m.start() - 10):m.start()])
    return m.group(0) if plain or NOT_IT.match(val) else m.group(1) + "[SECRET]"


def scrub(text: str) -> str:
    """text with every secret replaced by [SECRET]."""
    if not text:
        return text
    text = PEM.sub("[SECRET PRIVATE KEY]", text)
    for _, rx in SECRET:
        text = rx.sub("[SECRET]", text)
    text = KEYED.sub(_key, QUOTED.sub(_quoted, text))
    for rx in GIVEN:
        text = rx.sub(_given, text)
    return ASSIGN.sub(lambda m: m.group(1) + "[SECRET]", text)


TAG = re.compile(r"<(/?\s*(?:system-reminder|system|function_results|antml:\w+)\b)", re.I)


def tags(text: str) -> str:
    """text with every harness tag's `<` written as `&lt;`, so it reads as text, not as the harness speaking."""
    return TAG.sub(r"&lt;\1", text) if text and "<" in text else text
