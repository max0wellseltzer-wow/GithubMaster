"""Companions: read-only reports that go with the fuse, half-life facts, self-healing pointers, the Windows checker,
Knot, the merge train and the duplicate-code ratchet, and look across every repo Deck knows (deck.remember.repos).

  python -m deck.companions            this list
  python -m deck.companions NAME ...   one report; NAME --help for its options

  census    every paid Claude call site in every repo, and whether a gate covers it      (fuse)
  claims    old status lines in handoffs and notes that carry no proof command            (half-life facts)
  stamps    pointers that carry their line's hash, found again when git history is gone  (self-healing pointers)
  ps5       commands in docs that Windows PowerShell 5 will not run as written            (Windows checker)
  knotmine  deck call chains sessions run back to back: the knots worth writing          (Knot)
  hotspots  files that many live branches change at once                                 (merge train)
  twins     functions copied between repos                                               (ratchet)

None of them writes anything except `stamps check --fix`, which rewrites moved line numbers in the note it is given.
None calls a model or the network (`hotspots --fetch` runs git fetch).
"""
NAMES = ("census", "claims", "stamps", "ps5", "knotmine", "hotspots", "twins")
