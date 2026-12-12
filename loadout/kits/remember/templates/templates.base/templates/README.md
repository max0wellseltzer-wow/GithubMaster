# 00 Templates — the starting shape for every note. In Obsidian: Ctrl+P → "Templates: Insert template". Every note starts with a header block (type, status, date) so the dashboard can list it.

Findings, decisions and preregistrations also carry the Open Knowledge Format v0.2 fields (Max, 2026-11-13; spec:
https://github.com/GoogleCloudPlatform/open-knowledge-format, SPEC.md section 5). Leave a field empty rather than guess.
- `generated: { by: WHO, at: WHEN }`: who wrote the content. WHO is `human:max`, `process:NAME`, or `<tool>/<model>` for an
  agent. WHEN is UTC with the zone, e.g. `2026-11-13T21:17:00Z`.
- `verified:` one `- { by: WHO, at: WHEN }` line per independent check against the sources. Empty means unverified;
  a session's own report about its work does not count as a check.
- `sources:` one `- { id: KEY, resource: PATH-OR-URL }` per thing the note rests on; cite one in the text as `[^KEY]`.
- `stale_after:` the UTC instant after which the note must be re-checked before anyone relies on it.
- `status:` keeps this repo's own values (open, proposed, sealed, ...), not OKF's draft/stable/deprecated.
- Link to other notes with relative markdown links, `[text](../<folder>/<note>.md)`, so the graph has edges.
- On a preregistration, fill these before computing `sha256`; later checks go in the finding, not the sealed file.
