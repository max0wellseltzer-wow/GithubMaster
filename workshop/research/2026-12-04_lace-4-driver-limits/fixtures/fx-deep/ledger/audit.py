"""Tamper-evident hash chain over journal entries: each digest covers the digest before it."""
import hashlib
import json

GENESIS = "0" * 64


def digest(previous, entry):
    """SHA-256 over the previous digest and a canonical JSON form of the entry."""
    body = json.dumps(entry, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256((previous + "|" + body).encode("utf-8")).hexdigest()


def chain(entries):
    """One digest per entry, in order, starting from the genesis value."""
    out, previous = [], GENESIS
    for entry in entries:
        previous = digest(previous, entry)
        out.append(previous)
    return out


def verify(entries, digests):
    """True when the stored digests match the entries position by position."""
    return len(entries) == len(digests) and chain(entries) == list(digests)


def first_mismatch(entries, digests):
    """Index of the first position where the digests disagree, or None when they all agree."""
    expected = chain(entries)
    for index, (want, got) in enumerate(zip(expected, digests)):
        if want != got:
            return index
    if len(expected) != len(digests):
        return min(len(expected), len(digests))
    return None
