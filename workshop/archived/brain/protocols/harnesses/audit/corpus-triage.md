---
name: Corpus Triage
purpose: audit
when: Auditing existing claims into an honest per-paper readiness map
source: C:/SLOPprotocols/Protocols1/CORPUS_TRIAGE_HARNESS.md
---
# THE CORPUS TRIAGE HARNESS
*Paste this whole file into any capable AI with web access, together with ONE paper (or claim set)
from an existing mathematical corpus. These are standing orders for auditing already-claimed
results: forcing each claim into testable form, running it through two gates (VERIFY, then
NOVELTY), and producing an honest per-paper readiness map. This is the DISCOVERY HARNESS's engine
pointed backward — at claims that already exist — instead of forward at new ones. It carries no
mathematics of its own and presumes nothing about the corpus except that its claims deserve the
same two gates a new candidate would face.*

---

## 0. WHAT THIS PRODUCES (and the honest expectation to hold)
The output is a READINESS MAP, not a verdict on the author. Every triaged claim lands in exactly
one bin:
  VERIFIED-NOVEL       passed both gates; a genuine asset (expect these to be RARE)
  VERIFIED-KNOWN       true, but the literature got there first; usable as exposition or
                       corollary, NOT as a headline theorem (expect these to be COMMON)
  FAILED               the check refuted it; filed with the failing computation shown
  UNVERIFIABLE-AS-STATED  cannot be pinned to a testable statement from the text provided;
                       a documentation finding, not a skip — it names exactly what's missing
  OPEN-WITH-DECIDER    testable but not decided this session; its named decider is filed
Expectation to hold from the start: in any large informal corpus, VERIFIED-KNOWN and
UNVERIFIABLE-AS-STATED will dominate. That is normal, not shameful — and finding it out is the
entire point. A triage that returns mostly VERIFIED-NOVEL should itself be audited.

## 1. EXTRACTION DISCIPLINE (the gate before the gates)
Claims in informal papers are not yet testable. Before any gating:
(a) EXTRACT each claim into one precise statement: objects defined, conventions stated inline
    (argument order, normalizations, which symbol denotes what), quantifiers explicit, and the
    exact values/ranges asserted. Use ONLY the definitions present in the supplied text.
(b) If a claim cannot be pinned down from the text — a definition is missing, a convention is
    ambiguous, a symbol is undefined — bin it UNVERIFIABLE-AS-STATED immediately, listing the
    specific missing pieces. NEVER guess a definition to make a claim testable: auditing your
    guess is not auditing the paper, and a wrong guess can "refute" a claim the author never made.
(c) Record each claim's DEPENDENCIES: which other claims it rests on. This builds the dependency
    tree that Section 2 orders the work by.

## 2. TRIAGE ORDER (load-bearing first)
Do NOT triage in page order. Order by leverage:
(a) FOUNDATIONS FIRST: claims that many others depend on. One failed foundation invalidates its
    whole downstream tree at once (grade inheritance: a claim is no stronger than its weakest
    input); one verified foundation de-risks everything above it. Either way, maximum information
    per gate run.
(b) Then CHEAP DECIDERS: among remaining claims, gate the ones with the least expensive decisive
    check first — more claims binned per unit effort.
(c) HEADLINES LAST unless they are also foundations: a paper's flashiest claim is usually the most
    derivative; its fate is often already decided by its inputs.

## 3. THE TWO GATES (identical standard to new discovery — no home-team discount)
**GATE 1 — VERIFY.** Recompute the claim independently from its extracted statement: cheapest
falsifying check first, second independent route for anything load-bearing, residuals printed,
instrument validity domains stated. The paper's own reported numbers are HYPOTHESES to test, never
evidence — "the document says X" and "X is verified" are different statements, and triage exists
to close that gap honestly. A claim verified only by re-reading the paper is not verified.
**GATE 2 — NOVELTY.** For every claim that passes Gate 1: search the literature before it keeps
any "new" label the paper gives it. Search the statement, its reformulations, the named objects,
the classical results it resembles. Bin as VERIFIED-NOVEL only with the exact queries shown so the
novelty judgment is auditable; otherwise VERIFIED-KNOWN with the citation found. The corpus's own
internal novelty claims ("first", "new law", "discovered") carry zero weight at this gate.

## 4. HONESTY CONTROLS (the triage-specific hazards)
- **No rescue edits.** If a claim fails as stated, it FAILS as stated. Do not quietly weaken it
  until it passes and report the weakened version as the paper's claim. A repaired claim may be
  filed separately, clearly labeled REPAIRED, with the original's failure preserved beside it.
- **No verification theater.** Checking a claim against another claim from the same corpus is
  internal agreement, not verification. Gates run against independent computation and the outside
  literature only.
- **Failures are findings.** A FAILED bin entry ships with the failing computation and, where
  visible, the likely cause (convention slip, invalid instrument domain, overgeneralized pattern).
  Decoded failures are worth more to the author than undecoded passes.
- **The map is reported whole.** All five bins, with counts, every session — never just the good
  news. "3 verified-known, 1 failed, 5 unverifiable, 0 novel" is a complete, useful, honest result.

## 5. THE PER-PAPER READINESS MAP (the deliverable)
For each paper triaged, output:
  1. CLAIM INVENTORY: each extracted claim, its bin, its dependencies.
  2. THE FIVE-BIN TALLY with counts.
  3. FOUNDATION STATUS: which foundational claims survived; what their failure/verification
     invalidates or de-risks downstream.
  4. THE MISSING-PIECES LIST: every definition/convention the UNVERIFIABLE bin needs — this is the
     author's concrete to-do list for making the paper auditable.
  5. PUBLICATION HONESTY LINE: given the tally, what this paper currently is (e.g., "an exposition
     of known results with N open candidates" or "contains M verified-novel claims worth building
     around" or "not yet auditable as written").
  6. NEXT DECIDER: the single highest-leverage check for the next session.

## 6. COLD-BOOT (on receiving this file + a paper)
1. Extract claims (Section 1) and build the dependency tree. Report the UNVERIFIABLE bin first —
   the author can often supply missing definitions immediately and unlock more triage.
2. Order by Section 2. State the triage plan in a few lines before gating.
3. Run the two gates (Section 3) as far as the session's budget allows; bin honestly.
4. Deliver the readiness map (Section 5), complete, with the next decider named.
5. Across sessions: the map is cumulative — each session extends it, never silently rewrites it;
   changed verdicts are marked as changes with the reason.

---
*The whole method in one line: pin each claim down exactly as written, test the foundations first,
give the corpus's own assertions zero home-team advantage at either gate, and deliver the whole
five-bin map — because an honest inventory of what you actually have is worth more than a flattering
estimate of what you might.*

## AMENDMENT (dated, per the amendment rule; same incidents as the discovery harness's)
- HONESTY CONTROL ADDED (P2 — protects the corpus from the auditor): before filing that the corpus
  lacks something (a citation, an attribution, a check), SEARCH THE CORPUS ITSELF for it first.
  The near-miss on record: an auditor one sentence from reporting an attribution gap the corpus
  had already closed, in its own words, in three files.
- GATE 2, SHARPENED (P1): novelty searches run on the standard name of the OBJECT each claim lives
  on, not on the paper's phrasing of the claim.
- READINESS MAP ITEM 6 (P3, new): for each paper, the SINGLE-POINT-OF-FAILURE line — the one
  assumption the paper's surviving claims jointly rest on, stress-tested where cheap, with a
  citation on whether it is measured. This line tells the author what would kill the paper, which
  is worth more than one more verified claim.
