# Session notes: cache work

- Decided: SQLite for the cache. Redis needs a server we do not run.
- Decided: pin pytest to 8.2. The 9.0 release broke the fixtures.
- Fixture that broke is at tests/conftest.py line 14.
- Cache module is src/cache.py line 1.
- Open: migrate the cache tests. Not started.
