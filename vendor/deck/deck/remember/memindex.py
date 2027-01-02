"""A word index of the notes, so recall reads only the notes that share a word with the prompt, not all of them.

memory.rank() matched every note with a regex at each prompt: about 100 ms at 5,000 notes and 300 ms at 20,000, in
a fresh hook process each time. Here each note's words are kept in DECK_HOME/memindex.sqlite (stdlib sqlite3), one
row per (word, note). A note whose text or tags changed (crc32 of what is matched) is indexed again before the
query, so the index never answers from an old note. The answer is the same as library.matching (tested): same
words, same rare-word weighting, same order.

Below INDEX_AT notes, or when sqlite fails, rank uses library.matching as before.
"""
import sqlite3
import zlib

from deck.handoff import library
from deck.base import store

INDEX_AT = 500


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(store.path("memindex.sqlite"), timeout=5)
    con.executescript("CREATE TABLE IF NOT EXISTS notes (key TEXT PRIMARY KEY, crc INTEGER);"
                      "CREATE TABLE IF NOT EXISTS posting (word TEXT, key TEXT);"
                      "CREATE INDEX IF NOT EXISTS by_word ON posting (word);"
                      "CREATE INDEX IF NOT EXISTS by_key ON posting (key);")
    return con


def _sync(con: sqlite3.Connection, keys: list, texts: list) -> None:
    """Index the notes whose text changed; drop the ones that are gone."""
    have = dict(con.execute("SELECT key, crc FROM notes"))
    crcs = {k: zlib.crc32(t.encode("utf-8", "replace")) for k, t in zip(keys, texts)}
    stale = [(k, t) for k, t in zip(keys, texts) if have.get(k) != crcs[k]]
    gone = [k for k in have if k not in crcs]
    if not stale and not gone:
        return
    with con:
        for k in gone + [k for k, _ in stale]:
            con.execute("DELETE FROM posting WHERE key = ?", (k,))
            con.execute("DELETE FROM notes WHERE key = ?", (k,))
        con.executemany("INSERT INTO posting VALUES (?, ?)",
                        [(w, k) for k, t in stale for w in library.words(t)])
        con.executemany("INSERT INTO notes VALUES (?, ?)", [(k, crcs[k]) for k, _ in stale])


def matching(keys: list, texts: list, query: str, common=frozenset()) -> list:
    """(score, index) of texts[i] (the note keys[i]) that match query (score >= 2), strongest first: what
    library.matching(texts, query) returns, read from the index."""
    want = sorted(library.words(query))
    if not want:
        return []
    if len(keys) < INDEX_AT:
        return library.matching(texts, query, common)
    try:
        con = _db()
        try:
            _sync(con, keys, texts)
            rows = con.execute(f"SELECT word, key FROM posting WHERE word IN ({','.join('?' * len(want))})",
                               want).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        return library.matching(texts, query, common)
    at = {k: i for i, k in enumerate(keys)}
    has: dict = {}
    for w, k in rows:
        if k in at:
            has.setdefault(at[k], set()).add(w)
    df: dict = {}
    for ws in has.values():
        for w in ws:
            df[w] = df.get(w, 0) + 1
    hits = [(library.strength(set(want), ws, df, len(texts), common), i) for i, ws in has.items()]
    return sorted([(sc, i) for sc, i in hits if sc >= 2], key=lambda x: (-x[0], x[1]))
