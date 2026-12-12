# The library

Max (2026-10-29): collect articles, books, media and videos on AI, consciousness, thought, coding, logic,
language, meaning, symbols, trading, finance, fear and greed, psychology, history, anthropology, CS, math,
design, engineering, STEM, science and other college-level subjects. He will feed it to Claude later, to teach
Claude more about what he needs. Choice made: a catalog plus legally free full texts (public domain or open
access), kept in the brain.

- `topics.txt`: the subjects, as `name | search words`. Add a line and rerun to grow the library.
- `harvest.py`: asks OpenAlex (papers, books), Open Library (books), Internet Archive (videos, audio) and
  Project Gutenberg (public domain books). Raw answers are cached in `_cache/` (not in git).
  `python -I harvest.py` harvests and builds; `python -I harvest.py --build` only rebuilds.
- `catalog.jsonl`: one item per line: id, title, authors, year, type, source, url, free_text_url, license,
  score (citations, editions or downloads), summary, topics.
- `INDEX.md`: counts by type, source and topic (written by harvest.py).
- `fetch_texts.py`: downloads the free full texts, small plain texts first, up to a cap
  (`--cap-gb`, default 3). Files go to `texts/` (not in git); `fetched.tsv` lists what was saved.
  It's a bulk download, so it's a heavy job: run it alone.

Not covered yet: YouTube (needs an API key) and paid or copyrighted books, which are listed with links only.

`lean-study/`: the 2026-10-31 token study. `GUIDE.md` lists every item and what was really read; `digests/` holds short notes on
each, so later sessions need not re-read them; `evidence/` holds the test results; `pipeline/` the scripts. Its raw text is in
`texts/lean-study/` (not in git). YouTube captions were pulled without a key until YouTube blocked them after 25; that block was left alone.
