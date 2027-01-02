"""egress: personal data and secrets are caught on the way out of the machine, and Deck's own model calls send them
masked and put them back in the answer (reversible redaction).

What counts as leaving: a shell call that talks to the network (curl, wget, Invoke-WebRequest/RestMethod, gh api
with fields, a gh command that does not only look, scp, rsync to a host, nc), WebFetch (its URL), WebSearch (its
query), and an MCP tool whose name sends, posts, creates, comments, messages, emails, uploads or publishes.
What is caught, by code:
  secrets  a key or token written out in full (Anthropic, OpenAI, GitHub, AWS, Slack, Google, a private key block,
           a JWT): always refused; a literal secret in a command also lands in logs and transcripts
  pii      e-mail addresses, phone numbers, card numbers (Luhn-checked), US SSNs, IBANs (mod-97-checked)
Bands: a secret is refused every time. Two or more addresses, or any phone, card, SSN or IBAN: refused once, with
what was found and how to mask it; the same call again goes through (Max may have asked for it). One address only:
a line to Max, nothing to the model (the gray band goes to the human, not to a guess).
"egress_allow": [...] in DECK_HOME/config.json lists addresses that never count (your own, a team list).
redact(text) -> (masked, keys); restore(answer, keys) puts the originals back. deck cascade and the gateway send
cloud models the masked text; a local model gets the text as it is (it never leaves).
"""
import hashlib
import itertools
import json
import re

from deck.handoff.scrub import SECRET  # one list: what egress refuses to send is what Deck masks on disk

from . import config, path, sense

NAME = "egress"
ABOUT = "secrets and personal data leaving the machine are caught (secrets always, PII once, one address told to the user)"

NET = re.compile(r"\b(?:curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm|scp|ncat|nc|ftp|sftp|sendmail|mailx?)\b|"
                 r"\brsync\b[^\n]*\S:\S|\bgh\s+(?:api\b[^\n]*\s(?:-i?f|--(?:raw-)?field|--input|(?:-i?X\s*|--method[ =]\s*)[\"']?(?![\s\"']|GET|HEAD))|"
                 r"(?:issue|pr|gist|release|repo|workflow|run|secret|variable|label|project|discussion|cache)\s+(?:(?:-R|--repo)[ =]?"
                 r"\S+\s+)*(?!(?:view|list|status|checks|diff|watch|clone|checkout|download)\b)[a-z])", re.I)
SENDS = re.compile(r"(?:send|post|create|comment|message|email|mail|upload|publish|reply|share|tweet|chat|write)", re.I)

REFS = re.compile(r"\$\{?(\w*(?:TOKEN|SECRET|API_?KEY|PASSWORD|PASSWD|CREDENTIALS?|PRIVATE_KEY)\w*)\}?|"
                  r"\$env:(\w*(?:TOKEN|SECRET|KEY|PASSWORD)\w*)|\bprintenv\b|\benv\s*\||/\.env\b|\.ssh/id_", re.I)
# 64: the longest name an address may have. With no end to it, a base64 attachment (words joined by -) took minutes.
# In `https://ana:$TOKEN@host` stands a variable, no address.
EMAIL = re.compile(r"\b(?<!\$)(?<!\$env:)[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
# As a web address writes it. A version (react%4018.2.0.tgz) is no host.
EMAIL_40 = re.compile(r"(?:(?<=%[0-9A-Fa-f]{2})|(?<![\w.%+-]))[A-Za-z0-9._+-]{1,64}%40(?!v?\d+\.\d)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE = re.compile(r"(?<![\w.])(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)\s?|\d{3}[ .-])\d{3}[ .-]\d{4}(?!\w|\.\w)")
# With + and a country's number, then all in one or in groups; no date, timestamp or decimal (a diff's line, +40.7128).
PHONE_ABROAD = re.compile(
    r"(?<![\w.+])(?:\+|%2B)(?!\d+\.\d+(?![\d.])|(?:\d{1,3}[ .-])?(?:19|20)\d\d-?(?:0[1-9]|1[0-2])-?(?:[0-2]\d|3[01]))"
    r"(?:1[ .-]?\(?[2-9]\d\d\)?[ .-]?[2-9]\d\d[ .-]?\d{4}|7(?:\d{10}|(?:[ .-]\(?|\()\d(?:[ .-]?\(?\d\)?){9})|"
    r"(?:2[07]|3[0-469]|4[013-9]|5[1-8]|6[0-6]|8[1246]|9[0-58]|(?:2[1-69]|3[578]|5[09]|6[7-9]|8[0578]|9[679])\d|42[013])"
    r"(?:\d{7,11}|(?:[ .-]\(?|\()\d\)?(?:[ .-]?\(?\d\)?){6,11}))(?!\w|[.:/]\d)")
# ... nor an amount (`heap grew by +4294967296 bytes`), nor a row of numbers that a diff adds (`+34 12.50 13.75 220`).
AMOUNT = re.compile(r"[ \t]?(?:[kmgtp]i?b|bytes?|bits?|[mnuµ]s|m?secs?|seconds?|tokens?|rows?|lines?|items?|records?|entries|files|events?|"
                    r"re(?:quest|q)s?|ops|chars?|words|samples|steps|cycles|ticks|hits|points|px|eur|usd|gbp|chf|pln|[€$£%])(?!\w)", re.I)
GREW = re.compile(r"(?:\b(?:grew|grown|grows|growth|rose|up|increased?|delta|diff|change[ds]?|offset|mem(?:ory)?|heap|size|total|"
                  r"revenue|bytes)|Δ)(?: by| of| is)?[:=]?\s$", re.I)
# With neither + nor 3-3-4, ten digits are an order number as well: only where the text calls them a phone.
PHONE_NAMED = re.compile(r"(?i)\b(?:(?:tele|cell)?phone|mobile|tel|cell|whatsapp)(?:[ _-]?(?:number|no|nr))?[\"']?[.:= ]{1,3}[\"']?"
                         r"(0\d(?:[ .-]?\d){7,11}|[2-9]\d\d[2-9]\d{6})(?!\w|[.:/-]\w)")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
# The same where more digits follow or come before (`4111 1111 1111 1111 12/27`): only as cards are written and begin.
CARD_AMID = re.compile(r"(?<!\d)(?:(?:4\d|5[1-5]|2[2-7]|35|6[05])\d\d([ -]?)\d{4}\1\d{4}\1\d{4}|3[47]\d\d([ -]?)\d{6}\2\d{5})(?!\d)")
# A moment is none, though one in ten passes the sum: 20261224120000 (to the microsecond), or 1766577600000 (ms, us, ns).
MOMENT = re.compile(r"(?:19|20)\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])(?:[01]\d|2[0-3])[0-5]\d[0-5]\d\d{0,5}|"
                    r"1\d{12}(?:\d{3}){0,2}")
SSN = re.compile(r"(?<!\d)(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?!\d)")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,3})?\b")
# How long a country's IBAN is: `BE68539007547034 FROM ACME` goes on in capitals.
IBAN_LEN = {x[:2]: int(x[2:]) for x in (
    "NO15 BE16 DK18 FI18 FO18 GL18 NL18 MK19 SI19 AT20 BA20 EE20 LT20 LU20 XK20 CH21 HR21 LI21 LV21 BG22 DE22 GB22 GE22 IE22 ME22 "
    "RS22 AE23 GI23 IL23 AD24 CZ24 ES24 MD24 PK24 RO24 SA24 SE24 SK24 TN24 VG24 PT25 IS26 TR26 FR27 GR27 IT27 MC27 SM27 AL28 AZ28 "
    "CY28 DO28 GT28 HU28 LB28 PL28 BR29 EG29 QA29 UA29 JO30 KW30 MU30 MT31").split()}
SAFE_MAIL = re.compile(r"@(?:example\.(?:com|org|net)|users\.noreply\.github\.com|anthropic\.com)$|^(?:no-?reply|"
                       r"noreply|git|t)@", re.I)


ESCAPED = re.compile(r"(?<!\\)\\+(?:[nrtfv]|u00[01][0-9a-fA-F])")  # a line break or tab as JSON writes it


def _luhn(d: str) -> bool:
    s, alt = 0, False
    for ch in reversed(d):
        n = int(ch)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        s, alt = s + n, not alt
    return s % 10 == 0


def _iban_ok(s: str) -> bool:
    s = s.replace(" ", "")
    if not 15 <= len(s) <= 34:
        return False
    r = s[4:] + s[:4]
    try:
        return int("".join(str(int(c, 36)) for c in r)) % 97 == 1
    except ValueError:
        return False


def _iban(s: str) -> str:
    """The IBAN that s is or begins with, or ""."""
    m = re.match(r"(?:\S ?){%d}\S\b" % (IBAN_LEN.get(s[:2], 34) - 1), s)
    return s if _iban_ok(s) else m.group(0) if m and _iban_ok(m.group(0)) else ""


def _mask(s: str) -> str:
    return s[:6] + "…" if len(s) > 8 else "…"


def secrets(text: str, refs: bool = True) -> list:
    """[(kind, masked)]: literal secrets, and (refs) references to secret variables or files."""
    out = [(k, _mask(m.group(0))) for k, rx in SECRET for m in rx.finditer(text or "")]
    if refs:
        out += [("secret variable", (m.group(1) or m.group(2) or m.group(0))[:40]) for m in REFS.finditer(text or "")]
    return out


def _allowed() -> set:
    return {str(x).lower() for x in (config().get("egress_allow") or [])}


def _no_phone(text: str, a: int, b: int) -> bool:
    """Whether text[a:b], a + with digits, is an amount or a row of numbers: decimals between spaces, or a line with + in
    front that goes on in digits or stands among lines that begin as a diff's do and are no number to call."""
    if AMOUNT.match(text, b) or GREW.search(text, max(0, a - 20), a) or re.search(r"\d\.\d.*\d \d|\d \d.* \d+\.\d", text[a:b]):
        return True
    if a and text[a - 1] != "\n":
        return False
    near = text[max(0, a - 400):max(0, a - 1)].split("\n")[:0:-1], text[b:b + 400].split("\n")[1:]
    if a <= 400:
        near = text[:max(0, a - 1)].split("\n")[::-1], near[1]
    rows = [x for side in near for x in itertools.takewhile(re.compile(r"@@|-\d|\+").match, side)]
    return bool(re.match(r"[ .-]?\d", text[b:b + 2])) or any(not PHONE_ABROAD.match(x) for x in rows)


def _spans(text: str) -> list:
    """[(kind, start, end)]: where personal data stands in text."""
    out = []
    text = ESCAPED.sub(lambda m: " " * len(m.group(0)), text)  # the n of `\n555 ...` is no part of the number
    allow = _allowed()
    for m in (*EMAIL.finditer(text), *EMAIL_40.finditer(text)):
        e = m.group(0).replace("%40", "@")
        if e.lower() not in allow and not SAFE_MAIL.search(e):
            out.append(("email", *m.span()))
    cards = []
    for m in CARD.finditer(text):
        d = re.sub(r"\D", "", m.group(0))
        if 13 <= len(d) <= 19 and _luhn(d) and len(set(d)) > 1 and not MOMENT.fullmatch(d):
            cards.append(m.group(0))
            out.append(("card", *m.span()))
    for m in CARD_AMID.finditer(text):
        if _luhn(re.sub(r"\D", "", m.group(0))) and not any(m.group(0) in v for v in cards):
            cards.append(m.group(0))
            out.append(("card", *m.span()))
    for m in SSN.finditer(text):
        out.append(("ssn", *m.span()))
    abroad = {m.start(): m.end() for m in PHONE_ABROAD.finditer(text) if not _no_phone(text, *m.span())}
    out += [("phone", a, b) for a, b in abroad.items()] + [("phone", *m.span(1)) for m in PHONE_NAMED.finditer(text)]
    for m in PHONE.finditer(text):
        if m.start() not in abroad and not any(m.group(0) in v for v in cards):
            out.append(("phone", *m.span()))
    at = 0
    while m := IBAN.search(text, at):
        got, at = _iban(m.group(0)), m.end()
        if got:
            at = m.start() + len(got)
            out.append(("iban", m.start(), at))
    return out


def pii(text: str) -> list:
    """[(kind, value)], each value once."""
    text = text or ""
    return list(dict.fromkeys((k, text[a:b].replace("%40", "@")) for k, a, b in _spans(text)))


def redact(text: str) -> tuple:
    """(masked text, {placeholder: original}). Secrets and PII become [EMAIL_1], [CARD_1], [SECRET_1]... A number the text
    itself writes, as in a template, is left out: restore would fill it in. Finds that overlap are masked as one."""
    text = text or ""
    found = sorted([(*m.span(), "secret") for _, rx in SECRET for m in rx.finditer(text)] + [(a, b, k) for k, a, b in _spans(text)])
    runs, values, keys, n = [], {}, {}, {}
    for a, b, kind in found:
        if runs and a < runs[-1][1]:
            a, end, was = runs.pop()
            b, kind = max(b, end), "secret" if "secret" in (kind, was) else was
        runs.append((a, b, kind))
    for a, b, kind in runs + found:  # each find too: a password may stand elsewhere without its address
        values.setdefault(text[a:b], kind)
    out = text
    for v, kind in sorted(values.items(), key=lambda kv: -len(kv[0])):
        if v not in out:
            continue
        n[kind] = n.get(kind, 0) + 1
        while f"[{kind.upper()}_{n[kind]}]" in text:
            n[kind] += 1
        ph = f"[{kind.upper()}_{n[kind]}]"
        keys[ph] = v
        out = out.replace(v, ph)
    return out, keys


def restore(text: str, keys: dict) -> str:
    for ph, v in (keys or {}).items():
        text = (text or "").replace(ph, v)
    return text


def _strings(x) -> list:
    """Every name and value in a call's input, as text."""
    if isinstance(x, dict):
        return [s for k, v in x.items() for s in [str(k), *_strings(v)]]
    if isinstance(x, (list, tuple)):
        return [s for v in x for s in _strings(v)]
    return [] if x is None else [str(x)]


GOES_ON = re.compile(r"[\\`^]\r?\n")  # a command written over several lines, in bash, PowerShell and cmd


def outbound(ev) -> str:
    """The text a call would send off this machine, or "" when it sends nothing. It is the text itself, not its JSON: that
    writes a line break as \\n, and the patterns above look for whole words."""
    if ev.tool in ("Bash", "PowerShell"):
        return ev.cmd if NET.search(GOES_ON.sub(" ", ev.cmd)) else ""
    if ev.tool == "WebFetch":
        return str(ev.inp.get("url") or "")
    if ev.tool == "WebSearch":
        return str(ev.inp.get("query") or "")
    if ev.tool.startswith("mcp__") and SENDS.search(ev.tool.rsplit("__", 1)[-1]):
        return "\n".join(_strings(ev.inp))
    return ""


def _once_path() -> str:
    return path("egress_once.json")


def _first_time(sid: str, payload: str) -> bool:
    k = hashlib.sha256(f"{sid}\n{payload}".encode("utf-8", "replace")).hexdigest()[:16]
    try:
        with open(_once_path(), encoding="utf-8") as f:
            seen = json.load(f)
    except (OSError, ValueError):
        seen = []
    if k in seen:
        return False
    with open(_once_path(), "w", encoding="utf-8") as f:
        json.dump((seen + [k])[-500:], f)
    return True


def pre_tool(ev):
    out = outbound(ev)
    if not out:
        return None
    t0 = sense.clock()
    sec = secrets(out, refs=False)
    if sec:
        sense.log(NAME, "secret", sense.since(t0), sid=ev.sid[:12], tool=ev.tool, kinds=sorted({k for k, _ in sec}))
        return {"deny": f"this call writes out {', '.join(f'{k} {v}' for k, v in sec[:3])}. A secret in a command ends "
                        f"up in logs and transcripts: read it from an environment variable or a file instead."}
    found = pii(out)
    if not found:
        sense.log(NAME, "clean", sense.since(t0), sid=ev.sid[:12], tool=ev.tool)
        return None
    kinds = sorted({k for k, _ in found})
    emails = sum(1 for k, _ in found if k == "email")
    if kinds == ["email"] and emails == 1:
        sense.log(NAME, "told", sense.since(t0), sid=ev.sid[:12], tool=ev.tool, kinds=kinds)
        return {"message": f"deck egress: {ev.tool} sends one e-mail address ({found[0][1]}) out. Fine if you meant it; "
                           f"\"egress_allow\" in config.json lists addresses that never count."}
    if not _first_time(ev.sid, out):
        sense.log(NAME, "repeat", sense.since(t0), sid=ev.sid[:12], tool=ev.tool, kinds=kinds)
        return None
    sense.log(NAME, "stopped", sense.since(t0), sid=ev.sid[:12], tool=ev.tool, kinds=kinds, n=len(found))
    what = ", ".join(f"{sum(1 for k2, _ in found if k2 == k)} {k}" for k in kinds)
    return {"deny": f"this call sends personal data out of the machine ({what}). Mask it (`deck router redact "
                    f"TEXT` shows the masked text) or keep the work local. If the user asked for exactly this, repeat the "
                    f"call and it goes through."}
