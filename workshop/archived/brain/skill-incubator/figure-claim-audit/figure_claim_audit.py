#!/usr/bin/env python3
"""figure_claim_audit: recompute the linked counts and rates a document states, and sweep for copies of figures that
were overturned. Pure stdlib (re, fractions, math, statistics.NormalDist).

  python figure_claim_audit.py algebra FILE... [--root DIR] [--pytest DIR[=LABEL]]... [--quiet] [--json]
  python figure_claim_audit.py sweep --register R.json [--base origin/main] [--root DIR] [--files F...] [--json]
  python figure_claim_audit.py register      # print the 2026-11-07 register (review_confirmed.json[16], [17], [20],
                                             # 0-based: the entries carry no id; and the power fix)
  python figure_claim_audit.py --selftest    # replays the 2026-11-07 incidents with the record's own text

algebra, per sentence plus the sentence before it: p = k/n, E = m x rate, the Wilson or Clopper-Pearson upper bound
from k and n at the level and sides its phrase names (no method named and no agreement with Wilson 95%: UNASSESSED;
'the upper 10% by Sharpe' is a percentile, not read), and T' = T x ((z_a + z.target) / (z_a + Phi^-1(P)))^2 for a
power claim, one- or two-sided as stated (either, when neither is named). The tolerance comes from the digits written
(0.55 of a unit of the last digit, for a value rounded twice; 'about', 'roughly', '~' give +/-15%). Statuses: CONSISTENT, INCONSISTENT, MIXED_SOURCE (inconsistent, and another
k/n in the claim's block or the one before, or a record cited there, reproduces the stray number), CITED_RECORD_LACKS (a file cited AS the source -
in a parenthesis, after 'from/in/per/see/measured', or with a :line - does not hold the k/n beside it, within 160
characters, no ';' and no other citation between), CITED_RECORD_PARTIAL (informational: the record states the zero of
a '0 of n' but not n), NAMED_FILE_LACKS (informational: a file merely named near the k/n does not hold it),
COUNT_MISMATCH ('N passed' against `pytest --collect-only`, with --pytest). 'E expected' reads both orders: 'predicts
1.25 among 11' and '1.25 of 11 survivors expected'; its rate is the nearest k/n or percent before it in its sentence,
else the first after it in the same clause, else the last in the sentence before (across a blank line only when the
claim points back: 'therefore', 'so', 'that predicts'); a rate the wording does not tie to the claim (across ', and',
or the sentence before, with no pointer back and no unit in common) gives UNASSESSED, never INCONSISTENT. A record
holds a k/n written out, as two of its k/n summed, or as two integer fields of one JSON object. A percent binds to an earlier k/n only with no clause break
(';', '|', 'and', 'but', 'remaining', a comma not followed at once by the percent), no closed '(...)' aside, no other
percent between, and no base of its own ('30% of gross returns'); a tolerance, level or change ('within 1.32%', 'at a
15% stop', '79% cheaper', '0.5% against 0.7%', 'cut latency by 20%') binds to nothing; an ordinal ('day 3 of 30',
'Trial 2 of 6', 'Seeds 101/120') is not a k/n, but a time frame after a determiner ('Each week 3 of 10') is a count.
sweep: each register figure found in a changed markdown file, brain/, skill-library/, plans/ or handoffs/ is CORRECTED
(a sentence in its paragraph or the next names it with the entry's own marker in the figure's own clause, or with a
generic marker anywhere plus one of the entry's context / fix_context words; never when the figure's clause states it as
the result after the fix: 'after the leak fix ... 35 of 440', 'on the fixed code 35 of 440'), STALE, or, in a *.chain.jsonl, NEEDS_NEW_ENTRY (append a
correcting entry; never edit a chain) unless a later entry already corrects it. Not stale, and not failing: QUOTED (the
figure is inside quotation marks and the text outside them, in the same list item, refutes it) and HISTORY (a table
column headed like 'on 2026-11-07 it was' records what was said then).
A register entry's 'near' words must sit within 40 characters of a hit ('a profit factor of 1.25' is no copy); a copy
whose sentence also states a corrected value from 'fix_context' is UNASSESSED, not STALE.
Exit 1 on any INCONSISTENT, MIXED_SOURCE, STALE, CITED_RECORD_LACKS, COUNT_MISMATCH or NEEDS_NEW_ENTRY; else 2 on
UNASSESSED.
It checks the arithmetic BETWEEN stated numbers, never whether the inputs are right: that is peer-verify's job.
"""
from __future__ import annotations

import argparse
import bisect
import contextlib
import importlib.util
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from fractions import Fraction
from statistics import NormalDist

ND = NormalDist()
Z95 = ND.inv_cdf(0.95)
BAD = {"INCONSISTENT", "MIXED_SOURCE", "STALE", "CITED_RECORD_LACKS", "COUNT_MISMATCH", "NEEDS_NEW_ENTRY"}
WEEKS = {"week": 1.0, "year": 52.1775, "month": 52.1775 / 12, "day": 1 / 7}

_AB = r"(?P<about>(?:about|roughly|around|approximately|approx\.|nearly|~)\s*)?"
_NUM = r"(?P<num>\d+(?:\.\d+)?)"
SPLIT = re.compile(r"[.!?](?=\s)|\n[ \t]*\n|\n(?=[ \t]*(?:[-*+]|\d+\.)[ \t])|\n(?=#)")
WILSON = re.compile(r"(?P<wil>\bWilson\b(?:\s+(?P<lvl>\d+(?:\.\d+)?)\s?%)?\s+)?\bupper(?P<bound>\s+bound)?(?:\s+(?:of|is|at))?\s+"
                    + _AB + _NUM + r"\s?%", re.I)
# 'the upper 10% by Sharpe', 'in the upper 10% of volume': a percentile, not a confidence bound
UPPER_PCTILE_BEFORE = re.compile(r"\b(?:the|an?|in|into|to|within|from)\s+$", re.I)
UPPER_PCTILE_AFTER = re.compile(r"\s+(?:of|by|in|on|among|for|across)\s+[A-Za-z]", re.I)
BOUND_WORDS = re.compile(r"\b(?:Wilson|bound|confidence|CI|interval|Clopper|Pearson|Jeffreys|exact|credible)\b", re.I)
# the method and level a bound names: 'Wilson 99% upper', 'one-sided 95% Wilson upper', 'Clopper-Pearson upper'
CI_CP = re.compile(r"Clopper|Pearson|\bexact\s+(?:binomial|interval|bound|upper|CI)|\bexact\b(?=[^.;]{0,20}\bupper)", re.I)
CI_OTHER = re.compile(r"Jeffreys|Agresti|Coull|\bWald\b|\bnormal\b|Bayes|credible|Hoeffding|rule\s+of\s+three|bootstrap|"
                      r"Poisson|\bbeta\b|Laplace|Chernoff|\blogit\b|arcsine", re.I)
CI_LEVEL = re.compile(r"(\d+(?:\.\d+)?)\s?%\s+(?:(?:one|two)[- ](?:sided|tailed)\s+)?(?:Wilson|Clopper|CI\b|confidence|exact|upper|"
                      r"interval)", re.I)
ONE_SIDED = re.compile(r"\bone[- ](?:sided|tailed)\b", re.I)
POWER = re.compile(r"(?<![-\d.\w])(?<!for )" + _AB + _NUM + r"\s?%\s+power\b", re.I)
DUR = re.compile(r"(?<![-\d.\w])" + _AB + _NUM + r"\s+(?:[A-Za-z]+\s+)?(?P<unit>week|year|month|day)s?\b", re.I)
TARGET = re.compile(r"[^.\n]{0,40}?\bfor\s+(\d+(?:\.\d+)?)\s?%", re.I)
EXP = re.compile(r"\b(?:predicts?|predicted|expects?|expected(?:\s+to\s+give)?|would\s+give)\s*\(?\s*" + _AB + _NUM
                 + r"(?![\d.]*\s?%)", re.I)
# the number first: '1.25 expected', 'about 1.25 of 11 survivors expected', '1.25 survivors of 11 templates are expected'
# (words only between them: no comma, no digits but the m; 'as expected' is a comment, not a prediction)
EXP_POST = re.compile(r"(?<![-\d.\w/])" + _AB + _NUM + r"(?![\d.]*\s?%)(?![.\d])"
                      r"(?P<tail>(?:\s+(?:(?:among|of|out\s+of|in)\s+\d+\b(?![.\d%])|(?!(?:as|and|or|but|than|not|nor)\b)[A-Za-z()\-]+)){0,5}?)"
                      r"\s+(?:(?:are|is|were|was|would\s+be)\s+)?(?:expected|predicted)\b", re.I)
# 'expected' as an adjective is no prediction: '100 reference one-line answers with expected numbers'
EXP_ATTR_BEFORE = re.compile(r"\b(?:with|the|an?|their|its|our|and|or)\s*$", re.I)
EXP_ATTR_AFTER = re.compile(r"\s+(?:numbers?|values?|answers?|outputs?|results?|counts?|returns?|figures?|behaviou?rs?)\b",
                            re.I)
EXP_M = re.compile(r"\s+(?:[A-Za-z()\-]+\s+){0,3}?(?:among|of|out\s+of|in)\s+(\d+)\b(?![.\d%])", re.I)
ANY_M = re.compile(r"\b(?:among|of|out\s+of)\s+(\d+)\b(?![.\d%])", re.I)
UPTO = re.compile(r"\s*\(\s*up\s+to\s+(\d+(?:\.\d+)?)", re.I)
PASSED = re.compile(r"(?<![\d.])(\d+)\s+passed\b")
_INT = r"(\d{1,3}(?:,\d{3})+(?!\d|,\d)|\d+)"  # '1,234' and '5,000' are read as 1234 and 5000
KN = re.compile(r"(?<![\d.,\-\w])" + _INT + r"\s+(?:[A-Za-z()'\-]+\s+){0,3}?(?:of|in|out\s+of)\s+" + _INT
                + r"(?![\d]|\.\d|\s?%|,\d)"
                r"(?!\s?(?:s|secs?|seconds?|ms|min|minutes?|h|hours?|[KMG]B)\b)")
KN2 = re.compile(r"(?<![\d./\w\-^*])(?<!/ )([1-9]\d*|0)\s*/\s*([1-9]\d*)(?![\d\w]|\.[\d\w]|\s*/)")
# 'on 10/31', 'by 3/15', 'since 11/2': a US-style date, not a count
DATE_BEFORE = re.compile(r"\b(?:on|by|since|until|till|before|after|through|dated|due|as\s+of|Mon|Tue|Wed|Thu|Fri|Sat|"
                         r"Sun)\.?,?\s*$", re.I)
# 'day 3 of 30', 'Version 2 of 5', 'Section 2 of 4': a position in a sequence, not a count, so never a k/n
ORDINAL = re.compile(r"\b(?:day|week|month|year|quarter|version|v|section|step|card|phase|part|chapter|page|stage|"
                     r"round|wave|item|slide|episode|sprint|level|tier|epoch|iteration|attempt|game|leg|row|column|"
                     r"line|question|task|batch|fold|block|window|cycle|patch|table|note|trial|release|commit|seeds?|build|run|"
                     r"experiment|milestone|module)\s*#?\s*$", re.I)
# ...but 'Each week 3 of 10 markets rose', 'In the 20-day window 7 of 20 markets': a time frame after a determiner or a
# hyphenated length is the span the count was taken over, and the number after it is a count
ORD_FRAME = re.compile(r"(?:\b(?:each|every|per|this|that|the|a|an|same|any|one)|\w-[A-Za-z]+)\s+"
                       r"(?:day|week|month|year|quarter|window|cycle|session|period|hour)\s*$", re.I)
PCT = re.compile(r"(?<![-\d.\w])" + _AB + _NUM + r"\s?%")
PCT_SKIP_AFTER = re.compile(r"\s*\)?\s*(?:power|upper|lower|bound|confidence|CI\b|interval|level|"
                            # a level before a method: '0 of 440 (99% Wilson upper 1.5%)'
                            r"Wilson|Clopper|Jeffreys|(?:one|two)[- ](?:sided|tailed)|exact\b|credible|"
                            # a relative change or a comparison of two percents is not the rate of a k/n
                            r"(?:cheaper|dearer|faster|slower|more|less|fewer|higher|better|worse|smaller|larger|"
                            r"bigger|longer|shorter|stop|drawdown)\b|(?:against|vs\.?|versus)\s+(?:about\s+|~)?\d+(?:\.\d+)?\s?%)",
                            re.I)
# a percent is NOT the rate of an earlier k/n when a clause break or another quantity sits between them, or when it
# names its own base ('30% of gross returns', '40% of the cards'; 'of them/those/all' still points back, and so does a
# percent that opens a parenthesis right after the k/n and at most three words)
PCT_CLAUSE = re.compile(r";|\||\b(?:and|but|while|whereas|remaining|rest|other|others)\b", re.I)
# a comma ends the k/n's clause unless the percent follows it at once: '35 of 440 together, 8%', '..., rate 11.4%'
PCT_COMMA_OK = re.compile(r"^\s*(?:(?:rate|or|i\.e\.|ie|that\s+is|a\s+rate\s+of|so)\s*)?\(?\s*$", re.I)
PCT_OWN_BASE = re.compile(r"\s+of\s+(?!(?:them|those|these|which|all)\b)[A-Za-z]", re.I)
PCT_TIGHT = re.compile(r"^\s*(?:[A-Za-z\-]+\s+){0,3}\(\s*$")  # '2 of 4 in transition (50% of the marked)': its own k/n
# ...and a percent is the rate of a k/n only when something LINKS them: an opening '(', '=', ',', ':', a dash, 'or',
# 'i.e.', 'that is' or 'rate', with at most three plain words before the link and nothing after it. With no link the
# percent is a size, a level or a target of its own: '3 of 10 markets fell 12% this week', '5 of 20 trades hit the 2%
# target', '2 of 3 brokers charge 0.26% per side', 'Selftest 8/8: ... gives H2 92.5%'
PCT_LINK = re.compile(r"^\s*(?:[A-Za-z][\w'\-]*(?:\(s\))?(?:\s+|(?=[(=,:\u2014\u2013])|$)){0,3}?(?P<link>\(|=|,|:|\u2014|\u2013|\bor\b|\bi\.e\.|\bie\b|"
                      r"\bthat\s+is\b|\brate\b|\ba\s+rate\s+of\b)"
                      r"(?:\s*(?:rate|or|i\.e\.|ie|that\s+is|a\s+rate\s+of|so)\b)?\s*\(?\s*$", re.I)
# with words between the k/n and an opening '(', the percent must be all the parenthesis says ('markets rose (50%)';
# '(50% of the marked)'), not the start of an aside of its own ('95/95 limit (95% probability at 95% confidence)')
PCT_ALONE = re.compile(r"\s*(?:of\s+[^()\n]{1,30})?\)")
PCT_SKIP_BEFORE = re.compile(r"(?:\b(?:for|at\s+(?:the|an?)|under|over|below|above|than|least|most|between|from|to|"
                             r"within|error|tolerance|by|upper|lower|top|bottom)|Wilson|"
                             r"one-sided|two-sided|-)\s*\(?$", re.I)
CITE = re.compile(r"`([^`\s]+\.(?:txt|log|json|jsonl|md|csv|out))`|(?<![\w/`])((?:[\w.\-]+/)+[\w.\-]+\.(?:txt|log|jsonl?|csv|out))\b")
MARKERS = re.compile(r"\bcorrect(?:ed|ion|ions|s|ing)?\b|first written as|\boverturned\b|\bsuperseded\b|"
                     r"\bretract(?:ed|ion)\b|\berratum\b|\bwas wrong\b|\bwere wrong\b", re.I)


def lit(s: str, about: bool, scale: float = 1.0) -> tuple[float, float, float]:
    """A written number as (value, low, high): +/-15% after 'about', else 0.55 of a unit of its last digit."""
    v = float(s)
    if about:
        lo, hi = v * 0.85, v * 1.15
    else:
        # half a unit of the last digit, plus a tenth for a value rounded twice (0.83488 -> 0.835 -> 0.84)
        h = 0.55 * 10 ** -(len(s.split(".")[1]) if "." in s else 0)
        lo, hi = v - h, v + h
    return v * scale, lo * scale, hi * scale


def wilson_upper(k: int, n: int, z: float = 1.959963984540054) -> float:
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return min(1.0, c + h)


def binom_cdf(k: int, n: int, p: float) -> float:
    if p <= 0:
        return 1.0
    if p >= 1:
        return 1.0 if k >= n else 0.0
    lp, lq, lg = math.log(p), math.log1p(-p), math.lgamma(n + 1)
    return min(1.0, sum(math.exp(lg - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
                        for i in range(k + 1)))


def cp_upper(k: int, n: int, tail: float) -> float:
    """Clopper-Pearson upper bound: the p at which P(X <= k) = tail."""
    if k >= n:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if binom_cdf(k, n, mid) > tail else (lo, mid)
    return (lo + hi) / 2


def _bound_fn(method: str, level: float, one_sided: bool):
    """The upper bound a claim names: Wilson or Clopper-Pearson, at its level, one- or two-sided (two by default)."""
    tail = (1 - level) if one_sided else (1 - level) / 2
    name = f"{'CP' if method == 'cp' else 'wilson'}{'' if level == 0.95 and not one_sided else f'_{fmt(100 * level)}%'}"
    name += "_one_sided" if one_sided else ""
    if method == "cp":
        return (lambda k, n: cp_upper(k, n, tail)), name
    z = ND.inv_cdf(1 - tail)
    return (lambda k, n: wilson_upper(k, n, z)), name


# the test a power claim is for: 'two-sided', 'alpha 0.01', 'at the 1% level'
ALPHA = re.compile(r"(?:\balpha\b|\u03b1|\bsignificance(?:\s+level)?)\s*(?:=|of|at|is|:)?\s*(0?\.\d+|\d+(?:\.\d+)?\s?%)?|"
                   r"(\d+(?:\.\d+)?)\s?%\s+(?:significance|level\b)", re.I)


def _test_spec(text: str) -> tuple[float | None, tuple]:
    """(alpha, sides to try). Sides: (1,) one-sided, (2,) two-sided, (1, 2) when the text names neither. alpha is
    None when the text names an alpha or a significance level this cannot read."""
    two, one = re.search(r"\btwo[- ](?:sided|tailed)\b", text, re.I), ONE_SIDED.search(text)
    sides = (2,) if two and not one else (1,) if one and not two else (1, 2)
    m = ALPHA.search(text)
    if not m:
        return 0.05, sides
    raw = m.group(1) or m.group(2)
    if not raw:
        return None, m.group(0).strip()
    v = float(raw.rstrip("% ").strip()) / (100 if "%" in raw or m.group(2) else 1)
    return (v, sides) if 0 < v < 0.5 else (None, m.group(0).strip())


def fmt(v: float) -> str:
    return f"{v:.4g}"


def split_sentences(text: str) -> list[tuple[int, int]]:
    cuts = [0] + [m.end() for m in SPLIT.finditer(text)] + [len(text)]
    return [(a, b) for a, b in zip(cuts, cuts[1:]) if text[a:b].strip()]


class Doc:
    def __init__(self, path: str, text: str | None = None, shown: str | None = None):
        self.path = path
        self.shown = shown or path
        self.text = text if text is not None else open(path, encoding="utf-8", errors="replace").read()
        self.nl = [i for i, c in enumerate(self.text) if c == "\n"]
        self.sents = split_sentences(self.text)
        self.claims = _extract(self)
        # block number per line (1-based): a blank line starts a new block unless the next line is indented (a list
        # item's continuation); a heading always starts one
        self.blocks = [0]
        blank = False
        for ln in self.text.split("\n"):
            if not ln.strip():
                blank = True
                self.blocks.append(self.blocks[-1])
                continue
            new = (blank and not ln[:1].isspace()) or ln.lstrip().startswith("#")
            self.blocks.append(self.blocks[-1] + (1 if new else 0))
            blank = False

    def block(self, line: int) -> int:
        return self.blocks[min(line, len(self.blocks) - 1)]

    def line(self, pos: int) -> int:
        return bisect.bisect_left(self.nl, pos) + 1

    def sent(self, i: int) -> str:
        a, b = self.sents[i]
        return self.text[a:b]


def _extract(doc: Doc) -> list[dict]:
    out: list[dict] = []
    for si, (a, b) in enumerate(doc.sents):
        seg = doc.text[a:b]
        used: list[tuple[int, int]] = []

        def free(m) -> bool:
            return all(m.end() <= u or m.start() >= v for u, v in used)

        def add(kind: str, mt, end: int | None = None, **f) -> dict:
            e = mt.end() if end is None else end
            used.append((mt.start(), e))
            c = dict(kind=kind, s=si, pos=a + mt.start(), line=doc.line(a + mt.start()), text=seg[mt.start():e].strip(),
                     **f)
            out.append(c)
            return c

        for m in WILSON.finditer(seg):
            pre = seg[max(0, m.start() - 60):m.start()]
            # the bound's own phrase: '(one-sided 95% Wilson upper 0.61%)'; an earlier bound's method word ('Clopper-Pearson
            # upper 0.84%' and 'the upper 10% of volume') belongs to that bound
            pre = re.split(r"[(;,:\u2014'\"`]|\b(?:and|or|but|while|whereas|then)\b|\d\s?%(?=\s+(?!(?:one|two)[- ]|"
                           r"Wilson|Clopper|CI\b|confidence|exact|upper|interval)\S)", pre)[-1]
            full = pre + m.group(0)
            if not m["wil"] and not m["bound"] and not BOUND_WORDS.search(pre) and (
                    UPPER_PCTILE_BEFORE.search(pre) or UPPER_PCTILE_AFTER.match(seg, m.end())):
                continue  # 'landed in the upper 10% by Sharpe' is a percentile; the percent is skipped as a rate too
            lv = m["lvl"] or (CI_LEVEL.search(full).group(1) if CI_LEVEL.search(full) else None)
            method = ("cp" if CI_CP.search(full) else "other" if CI_OTHER.search(full) else
                      "wilson" if re.search(r"Wilson", full, re.I) else None)
            add("wilson", m, u=lit(m["num"], bool(m["about"]), 0.01), lit=m["num"], method=method,
                level=float(lv) / 100 if lv else 0.95, one_sided=bool(ONE_SIDED.search(full)),
                method_word=(CI_CP.search(full) or CI_OTHER.search(full) or [None])[0])
        for m in POWER.finditer(seg):
            if free(m):
                add("power", m, P=lit(m["num"], bool(m["about"]), 0.01), lit=m["num"])
        for m in DUR.finditer(seg):
            t = TARGET.match(seg, m.end())
            target = None
            if t and not DUR.search(seg, m.end(), t.start(1)):
                target = float(t.group(1)) / 100
            out.append(dict(kind="dur", s=si, pos=a + m.start(), line=doc.line(a + m.start()), text=m.group(0).strip(),
                            T=lit(m["num"], bool(m["about"])), unit=m["unit"].lower(), target=target, lit=m["num"]))
        for m in EXP.finditer(seg):
            if not free(m):
                continue
            mm = EXP_M.match(seg, m.end())
            end = mm.end() if mm else m.end()
            up = UPTO.match(seg, end)
            add("exp", m, end=end, E=lit(m["num"], bool(m["about"])), lit=m["num"],
                m=int(mm.group(1)) if mm else None, upto=lit(up.group(1), False) if up else None,
                units=_stems(seg[m.end("num"):end] + _next_words(seg, end)))
        for m in EXP_POST.finditer(seg):
            if not free(m) or EXP_ATTR_BEFORE.search(m["tail"]) or EXP_ATTR_AFTER.match(seg, m.end()):
                continue
            mt = re.search(r"\b(?:among|of|out\s+of|in)\s+(\d+)\b", m["tail"], re.I)
            mm = None if mt else EXP_M.match(seg, m.end())
            end = mm.end() if mm else m.end()
            up = UPTO.match(seg, end)
            add("exp", m, end=end, E=lit(m["num"], bool(m["about"])), lit=m["num"],
                m=int(mt.group(1)) if mt else (int(mm.group(1)) if mm else None),
                upto=lit(up.group(1), False) if up else None,
                units=_stems(seg[m.end("num"):end] + _next_words(seg, end)))
        for m in PASSED.finditer(seg):
            if free(m):
                add("passed", m, N=int(m.group(1)))
        for rx in (KN, KN2):
            for m in rx.finditer(seg):
                k, n = int(m.group(1).replace(",", "")), int(m.group(2).replace(",", ""))
                # a year pair ('2027/2028 rates') is a span of time, not a count
                if rx is KN2 and 1900 <= k < n <= 2100 and n - k <= 5:
                    continue
                # a US-style date after 'on', 'by', 'since' ... ('Fees rose on 10/31') is a day, not a count
                if rx is KN2 and 1 <= k <= 12 and 1 <= n <= 31 and DATE_BEFORE.search(seg[max(0, m.start() - 12):m.start()]):
                    continue
                if (ORDINAL.search(seg[max(0, m.start() - 14):m.start()])
                        and not ORD_FRAME.search(seg[max(0, m.start() - 40):m.start()])):
                    continue
                if free(m) and 0 <= k <= n and n > 0:
                    add("kn", m, k=k, n=n)
        kns = sorted((c for c in out if c["s"] == si and c["kind"] == "kn"), key=lambda c: c["pos"])
        for m in PCT.finditer(seg):
            if not free(m) or PCT_SKIP_AFTER.match(seg, m.end()) or PCT_SKIP_BEFORE.search(seg[max(0, m.start() - 14):m.start()]):
                continue
            bound, loose = None, ""
            own_base = PCT_OWN_BASE.match(seg, m.end())
            for c in kns:
                raw = seg[c["pos"] - a + len(c["text"]):m.start()]
                gap = _unparen(raw)
                # a k/n inside a parenthesis that closed before the percent is not its base; nor is one that already
                # has a percent of its own, sits across a clause break, or faces a percent that names its own base
                comma_ok = "," not in gap or PCT_COMMA_OK.match(gap.rsplit(",", 1)[1])
                bare = re.sub(r"[*_`]", "", raw)  # markdown emphasis is not a word: '**35 of 440** verdicts (12%)'
                link = PCT_LINK.match(bare)
                alone = (not link or link["link"] != "(" or not bare[:link.start("link")].strip()
                         or PCT_ALONE.match(seg, m.end()))
                if (c["pos"] - a < m.start() and ")" not in raw and len(gap) <= 60 and "%" not in raw and comma_ok
                        and not PCT_CLAUSE.search(gap) and (not own_base or PCT_TIGHT.match(raw)) and link and alone):
                    bound, loose = c, " ".join(bare[:link.start("link")].split())
            add("pct", m, p=lit(m["num"], bool(m["about"]), 0.01), lit=m["num"] + "%", kn=bound, loose=loose)
    out.sort(key=lambda c: c["pos"])
    return out


# words that name no unit: the claim's own verbs and hedges
UNIT_SKIP = {"among", "expect", "expected", "expects", "predict", "predicts", "predicted", "would", "about", "roughly",
             "around", "nearly", "approximately", "give", "gives", "given", "chance", "alone", "luck", "time", "times"}


def _stems(text: str) -> set[str]:
    """The nouns a claim or a rate is counted in, cut to a 6-letter stem: 'templates' and 'template verdicts' share
    'templa'; 'days' and 'symbols' share nothing."""
    out = set()
    for w in re.findall(r"[A-Za-z]{4,}", text):
        w = w.lower()
        if w not in STOP and w not in UNIT_SKIP:
            out.add(w[:6] if len(w) > 4 else w.rstrip("s"))
    return out


def _next_words(seg: str, end: int, k: int = 2) -> str:
    m = re.match(r"(?:\s+[A-Za-z][\w\-]*){0," + str(k) + "}", seg[end:])
    return m.group(0) if m else ""


def _unparen(g: str) -> str:
    prev = None
    while prev != g:
        prev, g = g, re.sub(r"\([^()]*\)", "", g)
    return g


def _resolve(ref: str, doc: Doc, root: str) -> str | None:
    for base in (root, os.path.dirname(os.path.abspath(doc.path))):
        p = os.path.normpath(os.path.join(base, ref))
        if os.path.isfile(p):
            return p
    return None


def _record_has(rec: "Doc", k: int, n: int) -> str | None:
    """Where the record holds k/n: written out, or as the sum of two of its own k/n (two runs pooled)."""
    def num(v: int) -> str:  # 1234 is also written '1,234'
        return f"(?:{v}|{re.escape(f'{v:,}')})" if v >= 1000 else str(v)
    # a k/n may end a sentence of the record ('gave 0 of 220.'); only a digit, a decimal or a thousands group may not follow
    rx = rf"(?<![\d.,]){num(k)}(?:\s*/\s*|[^\d\n]{{0,40}}?\b(?:of|in)\s+){num(n)}(?!\d|\.\d|,\d)"
    m = re.search(rx, rec.text)
    if m:
        return f":{rec.line(m.start())}"
    kns = [c for c in rec.claims if c["kind"] == "kn"]
    for i, x in enumerate(kns):
        for y in kns[i + 1:]:
            if x["k"] + y["k"] == k and x["n"] + y["n"] == n:
                return f"{x['k']}/{x['n']} (:{x['line']}) + {y['k']}/{y['n']} (:{y['line']})"
    # a JSON receipt holds its counts as fields: {"collected": 57, "passed": 57}
    for line, obj in _json_objects(rec):
        for ka, va in obj:
            for kb, vb in obj:
                if ka != kb and va == k and vb == n:
                    return f"as fields `{ka}`: {k} and `{kb}`: {n} of one JSON object (:{line})"
    return None


def _json_objects(rec: "Doc") -> list[tuple[int, list[tuple[str, int]]]]:
    """Each JSON object in a .json / .jsonl record as (line, [(key, integer value)...]); [] if it is not JSON."""
    if not re.search(r"\.jsonl?$", rec.path) and not rec.text.lstrip()[:1] in ("{", "["):
        return []
    out: list = []

    def walk(o, line: int) -> None:
        if isinstance(o, dict):
            out.append((line, [(str(a), int(b)) for a, b in o.items() if isinstance(b, (int, float))
                               and not isinstance(b, bool) and float(b).is_integer()]))
            for v in o.values():
                walk(v, line)
        elif isinstance(o, list):
            for v in o:
                walk(v, line)
    try:
        walk(json.loads(rec.text), 1)
    except ValueError:
        for i, ln in enumerate(rec.text.split("\n")):
            try:
                walk(json.loads(ln), i + 1)
            except ValueError:
                continue
    return out


def _json_half(rec: "Doc", k: int, n: int) -> str | None:
    for line, obj in _json_objects(rec):
        for key, v in obj:
            if v == n:  # the base: a k as small as 1 matches any 'seq': 1
                return f"`{key}`: {v} (:{line})"
    return None


ZERO_STATED = re.compile(r"\b[A-Za-z][\w()\-]*\s*:\s*0(?![\d.])")
STOP = {"that", "this", "with", "from", "were", "have", "then", "than", "them", "they", "their", "into", "only", "over",
        "each", "same", "also", "what", "when", "which", "while"}


def _record_zero(rec: "Doc", before: str) -> str | None:
    """Where a record states a zero count ('Kraken 38 real survivors: 0') on a line that shares a word of 4+ letters
    or a number of 2+ digits with the words just before the claimed '0 of n'. The base n is not checked."""
    toks = {w for w in re.findall(r"[a-z]{4,}|\d{2,}", before.lower()) if w not in STOP}
    for i, ln in enumerate(rec.text.split("\n")):
        if ZERO_STATED.search(ln) and toks & set(re.findall(r"[a-z]{4,}|\d{2,}", ln.lower())):
            return f":{i + 1}"
    return None


# a claim that points back at the sentence before it ('Luck alone therefore predicts', 'That predicts', 'so luck expects')
BACKREF = re.compile(r"\b(?:therefore|thus|hence|so|accordingly|consequently)\b|^\W*(?:that|this|which|it)\b", re.I)
EXP_AFTER_BREAK = re.compile(r";|\||\b(?:and|but|while|whereas)\b", re.I)


# a coordinated clause starts a new statement: 'The scan found 12 of 300 symbols, and Max expects 4 fills among 11 days'
EXP_BEFORE_BREAK = re.compile(r"\||\b(?:and|but|while|whereas|although|though)\b", re.I)
EXP_BACK_INLINE = re.compile(r"\b(?:so|therefore|thus|hence|accordingly|consequently|which|given)\b", re.I)


def _exp_rate(doc: Doc, c: dict, m_: int) -> tuple[dict | None, bool]:
    """The rate an 'E expected among m' is computed from, and whether the wording ties it to the claim.
    Candidates: the nearest k/n or percent before the claim in its own sentence; else the first one after it in the
    same clause ('..., given 10 of 100 nulls passed'); else the last one in the sentence before, if that sits in the
    same paragraph or list run, or across a blank line only when the claim points back to it ('therefore', 'so', 'that
    predicts'). A candidate is TIED when nothing but a ';' or a comma separates it from the claim, when the claim
    points back to it ('so', 'therefore', 'given', 'That predicts'), or when it is counted in a unit the claim names
    ('35 of 440 template verdicts' ... 'among 11 templates'). An untied rate may be another quantity ('12 of 300
    symbols, and Max expects 4 fills among 11 days'): its disagreement is UNASSESSED, never INCONSISTENT."""
    def rate(x: dict) -> bool:
        return (x["kind"] == "kn" and x["n"] != m_) or x["kind"] == "pct"

    def shares_unit(text: str) -> bool:
        return bool(c.get("units") and c["units"] & _stems(text))

    a, b = doc.sents[c["s"]]
    own = [x for x in doc.claims if x["s"] == c["s"] and rate(x)]
    before = [x for x in own if x["pos"] < c["pos"]]
    if before:
        x = before[-1]
        gap = doc.text[x["pos"] + len(x["text"]):c["pos"]]
        brk = list(EXP_BEFORE_BREAK.finditer(gap))
        # the rate's own clause: from the sentence start to the first break after the rate
        tied = (not brk or EXP_BACK_INLINE.search(gap[brk[-1].end():])
                or shares_unit(doc.text[a:x["pos"] + len(x["text"])] + gap[:brk[0].start()] if brk else ""))
        return x, bool(tied)
    end = c["pos"] + len(c["text"])
    after = [x for x in own if x["pos"] >= end and not EXP_AFTER_BREAK.search(doc.text[end:x["pos"]])]
    if after:
        return after[0], True
    prev = [x for x in doc.claims if x["s"] == c["s"] - 1 and rate(x)]
    if not prev:
        return None, False
    gap = doc.text[prev[-1]["pos"]:a]
    back = BACKREF.search(doc.text[a:c["pos"]].strip())
    if re.search(r"\n[ \t]*\n", gap) and not back:
        return None, False
    return prev[-1], bool(back or shares_unit(doc.sent(c["s"] - 1)))


def algebra(paths: list[str], root: str | None = None, pytests: list[str] | None = None, texts: dict | None = None,
            records: dict | None = None) -> list[dict]:
    """paths: files to audit. texts/records: optional {path: text} overrides (used by the selftest)."""
    res: list[dict] = []
    collected: dict[str, tuple[str, int | None, str]] = {}
    for spec in pytests or []:
        d, _, label = spec.partition("=")
        collected[d] = (label or d.rstrip("/"), *_collect(d))
    rec_cache: dict[str, Doc] = {}
    for path in paths:
        doc = Doc(path, (texts or {}).get(path))
        r = root or _git_root(os.path.dirname(os.path.abspath(path))) or os.getcwd()
        cites = []  # (sentence index, record Doc, ref)
        for m in CITE.finditer(doc.text):
            ref = m.group(1) or m.group(2)
            if records and ref in records:
                rp, rtext = ref, records[ref]
            else:
                rp = _resolve(ref, doc, r)
                rtext = None
                if rp is None:
                    continue
            if rp not in rec_cache:
                rec_cache[rp] = Doc(rp, rtext, shown=ref)
            si = next(i for i, (a, b) in enumerate(doc.sents) if a <= m.start() < b)
            cites.append((si, rec_cache[rp], ref, m.start()))
        # (k/n, its Doc, the line in THIS file that brings it in: its own line, or the citation's)
        pool = [(c, doc, c["line"]) for c in doc.claims if c["kind"] == "kn"]
        for _, rd, _, cpos in cites:
            pool += [(c, rd, doc.line(cpos)) for c in rd.claims if c["kind"] == "kn"]

        def where(c: dict, d: Doc) -> str:
            return f"line {c['line']}" if d is doc else f"{d.shown}:{c['line']}"

        def mixed(fn, claim: dict, val: tuple, skip: dict | None) -> str | None:
            """Another k/n that reproduces the stray number to the digits written (never the 'about' band), the
            nearest line in this file first, then the cited records. Only a k/n in the claim's own block or the block
            before it (or a record cited there) can be named as the origin: a match further away is a coincidence as
            often as not (11 x 12/50 = 2.64 'reproduces' a stray 3), so the claim stays INCONSISTENT."""
            _, lo, hi = lit(claim["lit"].rstrip("%"), False, 0.01 if claim["lit"].endswith("%") or claim["kind"] == "wilson" else 1)
            here = doc.block(claim["line"])
            order = sorted(pool, key=lambda cd: (cd[1] is not doc, abs(cd[0]["line"] - claim["line"])))
            for c, d, via in order:
                if c is skip or (c["k"] == 0 and lo > 0) or not here - 1 <= doc.block(via) <= here:
                    continue
                v = fn(c)
                if v is not None and lo - 1e-12 <= v <= hi + 1e-12:
                    return f"{c['k']}/{c['n']} ({where(c, d)})"
            return None

        def emit(c: dict, status: str, detail: str) -> None:
            res.append(dict(file=doc.shown, line=c["line"], status=status, claim=c["text"], detail=detail))

        def prev_kn(c: dict) -> dict | None:
            cands = [x for x in doc.claims if x["kind"] == "kn" and x["pos"] < c["pos"] and c["s"] - 1 <= x["s"] <= c["s"]]
            return cands[-1] if cands else None

        for c in doc.claims:
            if c["kind"] == "pct" and c["kn"]:
                k, n = c["kn"]["k"], c["kn"]["n"]
                v, lo, hi = c["p"]
                if lo <= k / n <= hi:
                    emit(c, "CONSISTENT", f"{c['lit']} ~ {k}/{n} = {fmt(100 * k / n)}%")
                else:
                    mx = mixed(lambda x: x["k"] / x["n"], c, c["p"], c["kn"])
                    det = f"{c['lit']} != {k}/{n} = {fmt(100 * k / n)}%"
                    if c["loose"]:
                        # words stand between the k/n and the link ('3 of 10 markets fell (12%)'): the percent may be
                        # a size, not the rate, and wording cannot tell which, so no verdict either way
                        emit(c, "UNASSESSED", f"{c['lit']} vs {k}/{n} = {fmt(100 * k / n)}%: the words between "
                                              f"('{c['loose']}') may make the percent a size, not the rate; read it")
                    else:
                        emit(c, "MIXED_SOURCE" if mx else "INCONSISTENT", det + (f"; {c['lit']} == {mx}" if mx else ""))
            elif c["kind"] == "wilson":
                src = prev_kn(c)
                if not src:
                    continue
                k, n = src["k"], src["n"]
                v, lo, hi = c["u"]
                if c["method"] == "other" or not 0.5 < c["level"] < 1:
                    why = (f"the {c['method_word']} bound is not computed here" if c["method"] == "other"
                           else f"level {fmt(100 * c['level'])}% is not a confidence level")
                    emit(c, "UNASSESSED", f"upper {c['lit']}% for {k}/{n}: {why}; read it")
                    continue
                L, one = c["level"], c["one_sided"]
                fn, name = _bound_fn(c["method"] or "wilson", L, one)
                u = fn(k, n)
                if lo <= u <= hi:
                    emit(c, "CONSISTENT", f"upper {c['lit']}% ~ {name}({k}/{n}) = {fmt(100 * u)}%"
                         + ("" if c["method"] else " (no method named; Wilson assumed)"))
                elif c["method"] is None:
                    # a bare 'upper N%' names no method: Clopper-Pearson, Jeffreys or a one-sided bound would each be
                    # right with another number, so a disagreement with Wilson is no verdict
                    emit(c, "UNASSESSED", f"upper {c['lit']}% vs {name}({k}/{n}) = {fmt(100 * u)}%: no method or "
                                          "level is named, so the bound cannot be recomputed; name it, or read it")
                else:
                    mx = mixed(lambda x: fn(x["k"], x["n"]), c, c["u"], src)
                    det = f"upper {c['lit']}% != {name}({k}/{n}) = {fmt(100 * u)}%"
                    emit(c, "MIXED_SOURCE" if mx else "INCONSISTENT", det + (f"; == {name} of {mx}" if mx else ""))
            elif c["kind"] == "exp":
                m_ = c["m"]
                if m_ is None:
                    for si in (c["s"], c["s"] - 1):
                        # the sentence before counts only inside the same paragraph or list item: an m borrowed
                        # across a blank line or a new bullet belongs to another claim
                        if si < 0 or (si < c["s"] and doc.text[doc.sents[c["s"]][0] - 1] not in ".!?"):
                            continue
                        # the 'of 440' of a k/n is that rate's own base, not the m of the claim: m*k/n would just
                        # give back k ('2 survivors expected from 20 templates' after '10 of 100' is not 100*10%)
                        s0 = doc.sents[si][0]
                        spans = [(x["pos"], x["pos"] + len(x["text"])) for x in doc.claims if x["kind"] == "kn"]
                        hits = [int(x.group(1)) for x in ANY_M.finditer(doc.sent(si))
                                if not any(u <= s0 + x.start(1) < v for u, v in spans)]
                        if hits:
                            m_ = hits[-1] if si == c["s"] - 1 else hits[0]
                            break
                if m_ is None:
                    continue
                src, tied = _exp_rate(doc, c, m_)
                if src is None:
                    continue
                v, lo, hi = c["E"]
                if src["kind"] == "pct" and src["kn"] is None:
                    _, plo, phi = src["p"]
                    clo, chi, cv, how, skip = m_ * plo, m_ * phi, m_ * src["p"][0], f"{m_}*{src['lit']}", None
                else:
                    kn = src if src["kind"] == "kn" else src["kn"]
                    cv = float(Fraction(m_ * kn["k"], kn["n"]))
                    clo = chi = cv
                    how, skip = f"{m_}*{kn['k']}/{kn['n']}", kn
                if not (chi < lo or clo > hi):
                    emit(c, "CONSISTENT", f"{c['lit']} ~ {how} = {fmt(cv)}")
                    if c["upto"] and skip and tied:
                        u = m_ * wilson_upper(skip["k"], skip["n"])
                        ok = c["upto"][1] <= u <= c["upto"][2]
                        res.append(dict(file=doc.shown, line=c["line"], status="CONSISTENT" if ok else "INCONSISTENT",
                                        claim=f"up to {fmt(c['upto'][0])}",
                                        detail=f"{m_}*wilson_upper({skip['k']}/{skip['n']}) = {fmt(u)}"))
                elif not tied:
                    # the rate sits across ', and' or in the sentence before, with no 'so'/'therefore' and no unit in
                    # common with the claim: it may be another quantity ('12 of 300 symbols' vs 'among 11 days')
                    emit(c, "UNASSESSED", f"{c['lit']} vs {how} = {fmt(cv)}: nothing in the wording ties the rate "
                                          f"(line {src['line']}) to this claim, and they name no unit in common; read it")
                else:
                    mx = mixed(lambda x: m_ * x["k"] / x["n"] if x["n"] != m_ else None, c, c["E"], skip)
                    det = f"{c['lit']} != {how} = {fmt(cv)}"
                    emit(c, "MIXED_SOURCE" if mx else "INCONSISTENT",
                         det + (f"; {c['lit']} == {m_}*{mx}" if mx else ""))
            elif c["kind"] == "power":
                durs = [x for x in doc.claims if x["kind"] == "dur" and x["s"] == c["s"] and x["target"] is None]
                tgts = [x for x in doc.claims if x["kind"] == "dur" and c["s"] <= x["s"] <= c["s"] + 1 and x["target"]]
                if not durs or not tgts:
                    continue
                T = min(durs, key=lambda x: abs(x["pos"] - c["pos"]))
                Tp = tgts[0]
                zt = ND.inv_cdf(Tp["target"])
                ctx = doc.sent(c["s"]) + ("" if Tp["s"] == c["s"] else doc.sent(Tp["s"]))
                alpha, sides = _test_spec(ctx)
                if alpha is None:
                    emit(Tp, "UNASSESSED", f"{Tp['text']}: the test's alpha is named but not read ('{sides}'); read it")
                    continue
                _, lo, hi = Tp["T"]
                tried = []
                for side in sides:
                    za = ND.inv_cdf(1 - alpha / side)
                    vals = []
                    for P in (c["P"][1], c["P"][2], c["P"][0]):
                        den = za + ND.inv_cdf(min(max(P, 1e-9), 1 - 1e-9))
                        if den <= 0:
                            vals = []
                            break
                        for t in (T["T"][1], T["T"][2], T["T"][0]):
                            vals.append(t * WEEKS[T["unit"]] * ((za + zt) / den) ** 2 / WEEKS[Tp["unit"]])
                    if vals:
                        tried.append((side, vals))
                if not tried:
                    continue
                how = " or ".join(f"{fmt(v[-1])} {Tp['unit']}s ({'one' if sd == 1 else 'two'}-sided)" for sd, v in tried)
                rel = (f"{T['text']} at {c['lit']}% power, alpha {fmt(alpha)} -> {how} for "
                       f"{fmt(100 * Tp['target'])}%")
                if any(not (max(v) < lo or min(v) > hi) for _, v in tried):
                    emit(Tp, "CONSISTENT", f"{Tp['text']} ~ {rel}")
                else:
                    emit(Tp, "INCONSISTENT", f"{Tp['text']} != {rel}")
            elif c["kind"] == "passed":
                window = doc.sent(c["s"]) + (doc.sent(c["s"] - 1) if c["s"] else "")
                for d, (label, n, how) in collected.items():
                    if label in window:
                        if n is None:
                            emit(c, "COUNT_MISMATCH", f"could not collect {d}: {how}")
                        elif n != c["N"]:
                            emit(c, "COUNT_MISMATCH", f"{c['N']} passed, but `pytest --collect-only` collects {n} in {d}")
                        else:
                            emit(c, "CONSISTENT", f"{n} collected in {d}")
        for si, rd, ref, cpos in cites:
            # the k/n a citation vouches for: the nearest one before it in its sentence, else the first one after it;
            # never across a ';' and never more than CITE_REACH characters away
            kns = [c for c in doc.claims if c["kind"] == "kn"]

            def near(c: dict) -> bool:
                lo, hi = sorted((c["pos"], cpos))
                return hi - lo <= CITE_REACH and not CITE_BREAK.search(doc.text[lo:hi])

            others = [x[3] for x in cites if x[3] != cpos]
            before = [c for c in kns if c["s"] == si and c["pos"] < cpos and near(c)]
            # a k/n after the citation is its figure only when no other citation stands between them
            # (and only in the citation's own sentence: 'recorded in `x.jsonl` (...). That is 7%, under the kill line
            # (3 of 20)' does not cite x.jsonl for the 3 of 20)
            after = [c for c in kns if c["pos"] > cpos and c["s"] == si and near(c)
                     and not any(cpos < o < c["pos"] for o in others)]
            c = before[-1] if before else (after[0] if after else None)
            if c is None:
                continue
            got = _record_has(rd, c["k"], c["n"])
            zero = None if got or c["k"] else _record_zero(rd, doc.text[max(doc.sents[si][0], c["pos"] - 80):c["pos"]])
            if got:
                emit(c, "CONSISTENT", f"{c['k']}/{c['n']} is in {ref} {got}")
            elif zero:
                emit(c, "CITED_RECORD_PARTIAL", f"{ref}{zero} states the zero but not the base {c['n']}: the 0 is "
                                                f"vouched for, the {c['n']} is not (cite the record that states it)")
            elif _source_position(doc, cpos, si) and (half := _json_half(rd, c["k"], c["n"])):
                # a JSON field holds one of the two numbers: counts are not combined across fields (passed + failed),
                # so whether the record vouches for the k/n is not decided here
                emit(c, "UNASSESSED", f"{ref} holds {half} as a JSON field but not both {c['k']} and {c['n']} in one "
                                      "object; fields are not combined: read it")
            elif not any(x["kind"] == "kn" for x in rd.claims):
                emit(c, "CITED_RECORD_SILENT", f"{ref} states no k/n at all, so it cannot vouch for {c['k']}/{c['n']}"
                                               " either way: count it by hand or cite the record that does")
            else:
                held = ", ".join(f"{x['k']}/{x['n']} (:{x['line']})" for x in rd.claims if x["kind"] == "kn")
                held = held if len(held) < 200 else held[:200] + "..."
                if _source_position(doc, cpos, si):
                    emit(c, "CITED_RECORD_LACKS", f"{c['k']}/{c['n']} is not in {ref}; it holds {held or 'no k/n'}")
                else:
                    emit(c, "NAMED_FILE_LACKS", f"{ref} is named near {c['k']}/{c['n']} but not as its source (no "
                                                "'from/in/per/see', no parenthesis, no :line), and does not hold it; "
                                                "if it is the source, cite the record that holds the figure")
    res.sort(key=lambda x: (x["file"], x["line"]))
    return res


CITE_REACH = 160
# a citation does not reach across a ';' or a new coordinated clause (', and the NEXT line asking Max to answer ... in
# `progress.txt`' names where something else happens, not the source of the k/n before it)
CITE_BREAK = re.compile(r";|,\s*(?:and|but)\b", re.I)
SOURCE_BEFORE = re.compile(r"\b(?:from|in|per|see|recorded|measured|cited?|source|according\s+to|on|at|logged|log|record)"
                           r"\s+(?:the\s+)?(?:record\s+|file\s+|log\s+)?[`(]?$", re.I)
SOURCE_AFTER = re.compile(r"`?(?::\d+|\s+lines?\s+\d+)")


def _source_position(doc: Doc, cpos: int, si: int) -> bool:
    """A citation stands as the record for a figure when it sits inside a parenthesis, follows a source word
    ('from', 'in', 'per', 'see', 'measured', 'recorded', ...), or carries a line number. 'root `WORKSTATION.json` had
    drifted' names a file as the subject of the sentence, not as the source of the count beside it."""
    a = doc.sents[si][0]
    head = doc.text[a:cpos]
    if head.count("(") > head.count(")"):
        return True
    if SOURCE_BEFORE.search(doc.text[max(a, cpos - 40):cpos]):
        return True
    m = CITE.match(doc.text, cpos)
    return bool(m and SOURCE_AFTER.match(doc.text, m.end()))


def _collect(d: str) -> tuple[int | None, str]:
    try:
        p = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
                            "--rootdir", d, d], capture_output=True, text=True, timeout=600)
    except Exception as e:  # noqa: BLE001
        return None, repr(e)
    m = re.search(r"(\d+) tests? collected", p.stdout) or re.search(r"collected (\d+) items?", p.stdout)
    if m:
        return int(m.group(1)), "ok"
    n = sum(1 for ln in p.stdout.splitlines() if "::" in ln)
    return (n, "ok") if n else (None, (p.stdout + p.stderr).strip()[-300:] or f"exit {p.returncode}")


def _git_root(d: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", d, "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                              check=True).stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- sweep
def _compile(reg: list[dict]) -> list[dict]:
    out = []
    for e in reg:
        e = dict(e)
        e["_rx"] = re.compile(e["regex"])
        e["_mk"] = [re.compile(x, re.I) for x in e.get("markers", [])]
        e["_nm"] = [re.compile(r"(?<![\w.])" + re.escape(n) + r"(?!\w|\.\d)") for n in e.get("names", [])]
        out.append(e)
    return out


# what a sentence says when it states a figure as the result AFTER the fix: such a sentence repeats the figure, it does
# not correct it ('After the leak fix the gate passed 35 of 440', 'on the fixed code 35 of 440', 'with no leakage')
NEW_STATE = re.compile(r"\bafter\s+(?:the\s+|that\s+|this\s+|its\s+|their\s+)?(?:[\w#'\-]+\s+){0,3}?(?:fix(?:es|ed)?|patch(?:es|ed)?)\b"
                       r"|\bafter\s+(?:commit\s+)?[0-9a-f]{7,40}\b"
                       r"|\bonce\b[^.;:]{0,60}?\b(?:closed|fixed|plugged|removed|patched|gone)\b"
                       r"|\b(?:the|a|on)\s+fixed\s+(?:[\w\-]+\s+)?(?:code|gate|observatory|null|version|build|pipeline|run)\b"
                       r"|\bno\s+(?:longer\s+any\s+)?leak(?:s|age|ing)?\b|\bwithout\s+(?:the\s+|any\s+)?leak|\bleak[- ]free\b"
                       r"|\bwith\s+the\s+leak\s+(?:closed|fixed|removed|gone)\b", re.I)
# ...unless the figure itself is negated or named as the old value: 'not 35 of 440', 'corrected from about 27%'
NEGATED = re.compile(r"\b(?:not|from|instead\s+of|rather\s+than|replacing|no\s+longer)\s+(?:about\s+|~)?\W{0,2}$", re.I)
# a clause ends at ';', a ': ' or ', and' / ', but' (outside any parenthesis that does not hold the figure)
CLAUSE = re.compile(r";|:(?=\s)|,\s*(?:and|but|while|whereas)\b|\s+but\s+", re.I)


def _mask(unit: str, pos: int) -> str:
    """`unit` with every parenthesis that does not hold position `pos` blanked out."""
    masked = list(unit)
    stack = []
    for i, ch in enumerate(unit):
        if ch == "(":
            stack.append(i)
        elif ch == ")" and stack:
            j = stack.pop()
            if not j < pos < i:
                masked[j:i + 1] = " " * (i + 1 - j)
    return "".join(masked)


def _clause(unit: str, pos: int) -> str:
    """The clause of `unit` that holds position `pos`. A parenthesis that does not hold the figure is masked first, so
    its ';' does not split the clause ('passed 35 of 440 (8%; README) ...')."""
    mk = _mask(unit, pos)
    lo, hi = 0, len(unit)
    for m in CLAUSE.finditer(mk):
        if m.end() <= pos:
            lo = m.end()
        elif m.start() >= pos:
            hi = m.start()
            break
    return unit[lo:hi]


def _corrects(unit: str, e: dict) -> bool:
    """A sentence corrects the entry when it names the figure and either carries one of the entry's own markers IN THE
    FIGURE'S OWN CLAUSE ('the 35 were the gate leaking'; 'The leak report is pending; the gate passed 35 of 440' does
    not qualify the 35), or carries a generic correction marker anywhere AND is about the same thing: one of the
    entry's context words ('context', 'context_all', 'fix_context'), or, for an entry with none, the figure in its full
    registered form. A bare name ('1.25', '8%') beside an unrelated 'corrected' ('a typo in section 1.25'; 'fees were
    corrected to 8%') is not one. Neither is a sentence whose figure clause states it as the result after the fix
    ('After the leak fix in 979fd041 the gate passed 35 of 440'; 'on the fixed code 35 of 440'), unless the figure is
    negated there ('not 35 of 440', 'corrected from about 27%')."""
    for n in e["_nm"]:
        for m in n.finditer(unit):
            cl = _clause(unit, m.start())
            if NEW_STATE.search(cl) and not NEGATED.search(unit[:m.start()]):
                continue
            if any(_live(x, cl) for x in e["_mk"]):
                return True
            if _generic(unit, cl, e, m.start()):
                return True
    return False


# a marker that is denied is no marker: 'not a leak', 'it was never wrong', 'never corrected', 'leaks nothing'
NEG_BEFORE = re.compile(r"(?:\b(?:not|no|never|nothing|without|neither|nor|hardly)|n't)\s+(?:(?:a|an|the|any|ever|been|be|"
                        r"by|from|due\s+to|caused\s+by|because\s+of|really|actually|yet)\s+){0,3}$", re.I)
NEG_AFTER = re.compile(r"\w*\s+(?:nothing|none|no\b)", re.I)
# 'the fixed code agrees': 'fixed' as an adjective names the new code, it does not say the figure was wrong
# a later clause whose correction points back at the figure: 'corrects it', 'it was corrected', 'which were overturned'
MARKER_BACK = re.compile(r"(?:" + MARKERS.pattern + r")\s+(?:[a-z]+\s+){0,2}?(?:it|this|that|them|these|those|both)\b|"
                         r"\b(?:it|this|that|which|they|these|both)\s+(?:was|were|has\s+been|have\s+been|is|are)\s+"
                         r"(?:since\s+|later\s+|now\s+|then\s+)?(?:" + MARKERS.pattern + r")", re.I)
ADJ_FIXED = re.compile(r"\b(?:the|a|an|its|their|this|that|our|on)\s+$", re.I)
# a correction that labels its sentence: 'Corrected: luck predicts 0.875, not 1.25', '*Corrected 2026-11-07 after the
# PR #110 review (findings 7-9): the 8% was ...'
LABEL = re.compile(r"^[\s*_>#\-\d.(]*(?:corrected|correction|erratum|retracted|retraction|overturned|superseded)\b"
                   r"[^:\n]{0,120}?:(?=\s)", re.I)


def _live(rx, text: str):
    """The first match of rx in text that is not negated ('not a leak') and is not 'fixed' used as an adjective."""
    for m in rx.finditer(text):
        if NEG_BEFORE.search(text[max(0, m.start() - 40):m.start()]) or NEG_AFTER.match(text, m.end()):
            continue
        if m.group(0).lower() == "fixed" and ADJ_FIXED.search(text[max(0, m.start() - 10):m.start()]):
            continue
        return m
    return None


def _generic(unit: str, cl: str, e: dict, pos: int) -> bool:
    """A generic correction marker counts in the figure's own clause, as the sentence's label ('Corrected: ...'), or in
    a later clause that points back at it ('The first amendment said about 292 weeks; a second amendment corrects
    it'). 'We corrected the table layout; the 1.25 row moved' corrects the layout, not the 1.25."""
    if not (_live(MARKERS, cl) or LABEL.match(unit) or _live(MARKER_BACK, unit[pos:])):
        return False
    words = [*(e.get("context") or []), *(e.get("context_all") or []), *(e.get("fix_context") or [])]
    if words:
        low = unit.lower()
        return any(w.lower() in low for w in words)
    return bool(e["_rx"].search(unit))


def _context(text: str, e: dict) -> bool:
    """'context': any of these words near the hit; 'context_all': every one of them."""
    low = text.lower()
    anyw, allw = e.get("context") or [], e.get("context_all") or []
    return (not anyw or any(w.lower() in low for w in anyw)) and all(w.lower() in low for w in allw)


def sweep_files(files: dict[str, str], reg: list[dict], dated=None) -> list[dict]:
    """files: {shown path: text}. dated(path) -> 'YYYY-MM-DD' of the file's newest change, or None if unknown: a
    figure is not looked for in a file last changed before the entry's 'since' (it cannot hold a copy)."""
    entries = _compile(reg)
    res = []
    for shown, text in files.items():
        when: list = []  # looked up once, on the file's first hit
        lines = text.split("\n")
        chain = shown.endswith(".chain.jsonl")
        for i, ln in enumerate(lines):
            for e in entries:
                if not e["_rx"].search(ln):
                    continue
                if e.get("since") and dated:
                    if not when:
                        when.append(dated(shown))
                    if when[0] and when[0] < e["since"]:
                        continue
                base = dict(file=shown, line=i + 1, id=e["id"], figure=e["_rx"].search(ln).group(0),
                            corrected=e.get("corrected", ""), commit=e.get("commit", ""))
                if chain:
                    if not _context(ln, e):
                        continue
                    later = next((j for j in range(i, len(lines)) if _corrects(lines[j], e)), None)
                    res.append(dict(base, status="CORRECTED" if later is not None else "NEEDS_NEW_ENTRY",
                                    detail=f"entry line {later + 1} corrects it" if later is not None else
                                    "append a correcting entry (limit 5: never edit a chain)"))
                    continue
                a = i
                while a > 0 and lines[a - 1].strip():
                    a -= 1
                b = i
                while b + 1 < len(lines) and lines[b + 1].strip():
                    b += 1
                para = "\n".join(lines[a:b + 1])
                if not _context("\n".join(lines[max(0, i - 1):i + 2]), e):  # context: the hit's line and its neighbours
                    continue
                if not _near(lines, i, e):  # 'a profit factor of 1.25' is another 1.25
                    continue
                c = b + 1  # a correction may sit in the paragraph right after the figure's own
                while c < len(lines) and not lines[c].strip():
                    c += 1
                d = c
                while d + 1 < len(lines) and lines[d + 1].strip():
                    d += 1
                window = para + ("\n\n" + "\n".join(lines[c:d + 1]) if c < len(lines) else "")
                ok = any(_corrects(window[x:y], e) for x, y in split_sentences(window))
                if ok:
                    res.append(dict(base, status="CORRECTED", detail="a correction in the paragraph names it"))
                    continue
                hist = _history_cell(lines, i, e)
                if hist:
                    res.append(dict(base, status="HISTORY", detail=hist))
                    continue
                pos = sum(len(x) + 1 for x in lines[a:i]) + e["_rx"].search(ln).start()
                # the answer must be in the quote's own list item (or, outside a list, its paragraph or the next)
                ia = i
                while ia > a and not LIST_ITEM.match(lines[ia]):
                    ia -= 1
                if LIST_ITEM.match(lines[ia]):
                    ib = i
                    while ib < b and not LIST_ITEM.match(lines[ib + 1]):
                        ib += 1
                    answer = "\n".join(lines[ia:ib + 1])
                else:
                    answer = window
                ref = _live(REFUTE, _unquote(answer))
                if _in_quote(para, pos) and ref:
                    res.append(dict(base, status="QUOTED", detail="quoted in order to be refuted: the text outside the "
                                    f"quotation, in the same item, answers it ('{ref.group(0)}')"))
                    continue
                # in a table row each cell stands alone: '| 0.875 | 1.25 |' under 'originally | now' states 1.25 as now
                row = ln.lstrip().startswith("|")
                h0 = e["_rx"].search(ln)
                cell = (ln[:h0.start()].rsplit("|", 1)[-1] + ln[h0.start():].split("|", 1)[0]) if row else window
                both = _fix_in_clause(cell, e)
                if both:
                    res.append(dict(base, status="UNASSESSED", detail=f"the figure's own clause also states '{both}', "
                                    "the corrected value or its input, with no marker saying which is current: read it"))
                    continue
                res.append(dict(base, status="STALE", detail=f"now: {e.get('corrected', '?')} ({e.get('commit', '')})"))
    return res


NEAR_REACH = 40


def _near(lines: list[str], i: int, e: dict) -> bool:
    """An entry with 'near' words counts a hit only when one of them sits within NEAR_REACH characters of the figure
    (on its line or the lines beside it): '35 of 440 Binance symbols passed the volume floor' and 'a profit factor of
    1.25' are other numbers that happen to match."""
    if not e.get("near"):
        return True
    before = "\n".join(lines[max(0, i - 1):i])
    window = "\n".join(lines[max(0, i - 1):i + 2])
    off = len(before) + (1 if before else 0)
    for h in e["_rx"].finditer(lines[i]):
        a, b = off + h.start(), off + h.end()
        seg = window[max(0, a - NEAR_REACH):a] + " " + window[b:b + NEAR_REACH]
        if any(re.search(w, seg, re.I) for w in e["near"]):
            return True
    return False


def _fix_in_clause(window: str, e: dict) -> str | None:
    """A fix_context VALUE (a word with a digit: '25/220', '0.875', '0 of 440') in the figure's own sentence, outside
    any aside that does not hold the figure, where the figure's clause does not state it as the result after the fix:
    '1.25 was 11 x 25/220 alone' or '1.25 ...; the 25/220 run alone gave it' explains the figure rather than repeating
    it, and wording cannot tell an explanation from a stale comparison."""
    vals = [w for w in e.get("fix_context") or [] if re.search(r"\d", w)]
    if not vals:
        return None
    for x, y in split_sentences(window):
        unit = window[x:y]
        for n in e["_nm"]:
            for m in n.finditer(unit):
                cl = _clause(unit, m.start())
                if NEW_STATE.search(cl) and not NEGATED.search(unit[:m.start()]):
                    continue
                mk = _mask(unit, m.start())
                for w in vals:
                    if re.search(r"(?<![\w.])" + re.escape(w) + r"(?![\w]|\.\d)", mk.replace(m.group(0), " ", 1)):
                        return w
    return None


# a quotation answered in its own paragraph or the next: the refutation must sit OUTSIDE the quotation marks
REFUTE = re.compile(MARKERS.pattern + r"|\bleak(?:s|ed|ing)?\b|\bfixed\b|\bnot luck\b|\bno longer\b|\bnot true\b|"
                    r"\bwrong\b", re.I)
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")
QUOTES = re.compile(r"\"[^\"\n]*(?:\n[^\"\n]+)*\"|“[^”]*”")
# a table column that records what a document said on a date ('on 2026-11-07 it was', 'as first written')
HIST_HEAD = re.compile(r"\b(?:it|this|that)\s+(?:was|read|said)\b|\bas\s+(?:first\s+)?written\b|\bwas\s+written\b|"
                       r"\bat\s+the\s+time\b|\boriginal(?:ly)?\b|\bthen\s+(?:read|said|was)\b", re.I)


def _unquote(text: str) -> str:
    return QUOTES.sub(" ", text)


def _in_quote(para: str, pos: int) -> bool:
    return any(m.start() < pos < m.end() for m in QUOTES.finditer(para))


def _history_cell(lines: list[str], i: int, e: dict) -> str | None:
    """The hit sits in a markdown table cell whose column header says the cell records what was said then."""
    if not lines[i].lstrip().startswith("|"):
        return None
    top = i
    while top > 0 and lines[top - 1].lstrip().startswith("|"):
        top -= 1
    if top == i or not re.match(r"^\s*\|?\s*:?-{2,}", lines[top + 1] if top + 1 < len(lines) else ""):
        return None
    head = [h.strip() for h in lines[top].strip().strip("|").split("|")]
    cells = lines[i].strip().strip("|").split("|")
    hit = e["_rx"].search(lines[i])
    off = len(lines[i]) - len(lines[i].lstrip()) + (1 if lines[i].lstrip().startswith("|") else 0)
    for col, cell in enumerate(cells):
        if off <= hit.start() < off + len(cell) + 1:
            if col < len(head) and HIST_HEAD.search(head[col]):
                return f"a dated record of what was said: column '{head[col]}' (line {top + 1})"
            return None
        off += len(cell) + 1
    return None


MAX_WORDS = re.compile(r"(?:^|/)(?:DECISIONS\.md$|plans/MAX_[^/]*$|living_prompts/prompts_zip/|saved_prompts/originals/)")


def discover(root: str, base: str) -> tuple[list[str], str]:
    files, note = set(), ""
    try:
        out = subprocess.run(["git", "-C", root, "diff", "--name-only", f"{base}...HEAD"], capture_output=True,
                             text=True, check=True).stdout
        files |= {p for p in out.split() if p.endswith(".md") or p.endswith(".chain.jsonl")}
    except Exception as e:  # noqa: BLE001
        note = f"BASE_UNAVAILABLE ({base}): {e}; swept the fixed folders only"
    for top in ("brain", "skill-library", "plans", "handoffs"):
        for dp, dn, fn in os.walk(os.path.join(root, top)):
            dn[:] = [d for d in dn if not d.startswith(".")]
            files |= {os.path.relpath(os.path.join(dp, f), root) for f in fn if f.endswith(".md")}
    kept = sorted(f for f in files if os.path.isfile(os.path.join(root, f)) and not MAX_WORDS.search(f))
    held = len([f for f in files if MAX_WORDS.search(f)])
    if held:
        note += f"{'; ' if note else ''}{held} file(s) of Max's own words skipped (limit 4: never written; a wrong figure "\
                "there is answered in a new note, not an edit)"
    return kept, note


REGISTER_2026_11_07 = [
    {"id": "F16", "regex": r"\b0 of 33\b|[Zz]ero false survivors in 33", "context": ["survivor", "leak", "null"],
     "names": ["0 of 33", "33"], "fix_context": ["0 of 440", "35 of 440"], "why": "copied from the superseded 3-null run (observatory_weekly_38_v3.txt)",
     "corrected": "correlated null: 35 of 440 on the first code (25/220 seeds 101-120 + 10/220 seeds 700-719); "
                  "0 of 440 on the fixed code", "commit": "d5770860", "source": "review_confirmed.json[16] (0-based)", "since": "2026-11-07"},
    {"id": "F17-rate", "regex": r"\b35(?:\s+of\s+|\s*/\s*)440\b",
     "names": ["35", "8%", "35 of 440", "35/440"], "fix_context": ["0 of 440", "979fd041"],
     "near": [r"\bnull", r"\bgates?\b", r"verdict", r"templat", r"shuffl", r"\bleak", r"\bluck", r"surviv", r"calibrat",
              r"correlat", r"first code", r"\b8\s?%", r"\b(?:0|10|25)\s*(?:/|of)\s*220\b", r"\b0\s*(?:/|of)\s*440\b", r"pooled", r"\bseeds?\b",
              r"\bfix(?:ed|es)?\b", r"979fd041"],
     "markers": [r"before the [^.]{0,60}fix", r"\bbefore (?:commit )?979fd041\b", r"\bleak", r"\bthe first code\b"],
     "why": "the 8% was a leak in the gate (holdout overlapped selection; DSR counted correlation twice), not luck",
     "corrected": "fixed code: 0 of 440 (Wilson upper 0.9%)", "commit": "979fd041, d5770860",
     "source": "review_confirmed.json[17] (0-based)", "since": "2026-11-07"},
    {"id": "F17-expected", "regex": r"(?<![\d.])1\.25(?!\d|\s?%)", "context": ["luck", "predict", "expect"],
     "context_all": ["surviv"],
     "near": [r"surviv", r"\b(?:of|among|out\s+of)\s+11\b", r"\b11\s+templat", r"predict", r"\bnull\b", r"\bluck\b",
              r"\b11\s*[x\u00d7*\u00b7]", r"\bby\s+chance\b"],
     "markers": [r"\b11\s*[x\u00d7*\u00b7]\s*25\s*/\s*220\b"],
     "names": ["1.25"], "fix_context": ["0.875", "25/220", "35/440"], "why": "1.25 is 11*25/220 from one run; the pooled 35/440 gives 11*35/440 = 0.875",
     "corrected": "0.875 expected from 35/440 (or 1.25 from 25/220 alone); fixed code: 0 of 440, real 0 of 11",
     "commit": "d5770860 (copies left over)", "source": "review_confirmed.json[17] (0-based)", "since": "2026-11-07"},
    {"id": "F20", "regex": r"\b67 passed\b", "context": ["wild"], "names": ["67"], "fix_context": ["57", "collect"],
     "why": "no commit ever held 67 wild tests", "corrected": "57 collected at 3ef3a790 (62 at 621ccfd8)",
     "commit": "none yet: correct it in a new handoff note", "source": "review_confirmed.json[20] (0-based)", "since": "2026-11-07"},
    {"id": "POWER-27", "regex": r"(?<![\d.\-])27% (?:power|at 52)|about 27%|\b292 weeks",
     "context": ["power", "weeks", "80%"], "names": ["27%", "292"], "fix_context": ["23%", "seq 3", "deflated"],
     "why": "breadth counted twice: 0.90 was already a book Sharpe",
     "corrected": "23% power at 52 weeks at face value (7.6 years for 80%); 9% deflated (about 72 years)",
     "commit": "10a93802 (chain seq 3), d5770860", "source": "hypotheses.chain.jsonl seq 3 'corrects'", "since": "2026-11-07"},
]


def _dated(root: str, rel: str) -> str | None:
    """The day of the file's newest change: today if the worktree changed it, else its newest commit; None if unknown."""
    try:
        if subprocess.run(["git", "-C", root, "status", "--porcelain", "--", rel], capture_output=True, text=True,
                          check=True).stdout.strip():
            return None
        return subprocess.run(["git", "-C", root, "log", "-1", "--format=%cs", "--", rel], capture_output=True,
                              text=True, check=True).stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- CLI
def _print(res: list[dict], as_json: bool, quiet: bool = False) -> int:
    if as_json:
        print(json.dumps(res, indent=1))
    else:
        for r in res:
            if quiet and r["status"] not in BAD:
                continue
            what = r.get("claim") or r.get("figure")
            print(f"{r['file']}:{r['line']}  {r['status']}  '{what}'  {r['detail']}")
    bad = sum(r["status"] in BAD for r in res)
    open_ = sum(r["status"] == "UNASSESSED" for r in res)
    if not as_json:
        print(f"{len(res)} checked, {bad} need action" + (f", {open_} UNASSESSED (read them)" if open_ else ""))
    return 1 if bad else (2 if open_ else 0)


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return _selftest()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("algebra")
    a.add_argument("files", nargs="+")
    a.add_argument("--root")
    a.add_argument("--pytest", action="append", default=[], metavar="DIR[=LABEL]")
    a.add_argument("--json", action="store_true")
    a.add_argument("--quiet", action="store_true")
    s = sub.add_parser("sweep")
    s.add_argument("--register", required=True)
    s.add_argument("--base", default="origin/main")
    s.add_argument("--root")
    s.add_argument("--files", nargs="+")
    s.add_argument("--json", action="store_true")
    s.add_argument("--quiet", action="store_true")
    sub.add_parser("register")
    o = ap.parse_args(argv)
    if o.cmd == "register":
        print(json.dumps(REGISTER_2026_11_07, indent=1))
        return 0
    if o.cmd == "algebra":
        return _print(algebra(o.files, o.root, o.pytest), o.json, o.quiet)
    root = o.root or _git_root(os.getcwd()) or os.getcwd()
    reg = json.load(open(o.register, encoding="utf-8"))
    if o.files:
        names, note = o.files, ""
    else:
        names, note = discover(root, o.base)
    skip = os.path.abspath(o.register)
    files = {}
    for f in names:
        p = f if os.path.isabs(f) else os.path.join(root, f)
        if os.path.abspath(p) != skip and os.path.isfile(p):
            files[f] = open(p, encoding="utf-8", errors="replace").read()
    if note:
        print(note, file=sys.stderr)
    return _print(sweep_files(files, reg, lambda f: _dated(root, f)), o.json, o.quiet)


# ---------------------------------------------------------------- selftest (the record's own text, verbatim)
FIXTURES: dict = {}  # filled below


def _selftest() -> int:
    with tempfile.TemporaryDirectory(prefix="fca_selftest_") as tmp:
        return _selftest_in(tmp)


def _selftest_in(tmp: str) -> int:
    F = FIXTURES
    checks: list[tuple[str, bool]] = []
    skipped: list[str] = []

    def has(res, line, status, *frags):
        return any(r["line"] == line and r["status"] == status and all(f in (r.get("detail", "") + r.get("claim", ""))
                                                                       for f in frags) for r in res)

    root = os.path.join(tmp, "repo")

    def put(rel, text, first_line=1):
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("\n" * (first_line - 1) + text)
        return p

    # 1. ledger lines 303-308: pooled 35/440 with 1.25 taken from the 25/220 run (review_confirmed.json[17])
    led = put("ideas/SESSION_IMPROVEMENTS_LEDGER_2026-11-07.md", F["ledger_303_308"], 303)
    r = algebra([led], root)
    checks.append(("ledger 35 of 440 (8%) CONSISTENT", has(r, 306, "CONSISTENT", "8%", "35/440")))
    checks.append(("ledger 1.25 != 0.875, MIXED_SOURCE 25/220 (line 305)",
                   has(r, 308, "MIXED_SOURCE", "1.25 != 11*35/440 = 0.875", "11*25/220 (line 305)")))
    # 2. the record itself: 11.4% and Wilson upper 16.2% agree with its 25/220
    rec = put("wild/runs/2026-11-07/observatory_weekly_38_final.txt", F["observatory_72_78"], 72)
    r = algebra([rec], root)
    checks.append(("record 11.4% CONSISTENT with 25/220", has(r, 72, "CONSISTENT", "11.4%", "25/220")))
    checks.append(("record Wilson upper 16.2% CONSISTENT with 25/220", has(r, 72, "CONSISTENT", "16.2%", "25/220")))
    # 3. correlated-null/SKILL.md:37-38 before d5770860 cites that record for 35 of 440
    sk = put("skill-library/correlated-null/SKILL.md", F["correlated_null_37_38_before"], 37)
    r = algebra([sk], root)
    checks.append(("old skill: CITED_RECORD_LACKS 35/440", has(r, 37, "CITED_RECORD_LACKS", "35/440")))
    checks.append(("old skill: 1.25 MIXED_SOURCE from the record's 25/220",
                   has(r, 38, "MIXED_SOURCE", "0.875", "25/220 (wild/runs/2026-11-07/observatory_weekly_38_final.txt:72)")))
    # 4. Max's P27: 'about 8% ... about 1.25 ... out of 11'
    p27 = put("saved_prompts/P27.md", F["p27"])
    r = algebra([p27], root)
    checks.append(("P27 1.25 INCONSISTENT (0.88)", any(x["status"] == "INCONSISTENT" and "= 0.88" in x["detail"]
                                                       and "1.25" in x["claim"] for x in r)))
    # 5. the fixed calibration: 0 of 440 (Wilson upper 0.9%)
    fx = put("skill-library/correlated-null/SKILL_now.md", F["correlated_null_41_42_now"], 41)
    r = algebra([fx], root)
    checks.append(("0 of 440 Wilson upper 0.9% CONSISTENT", has(r, 42, "CONSISTENT", "0.9%", "0/440")))
    # 6. P27's power: '27% power ... about 292 weeks' is arithmetic-consistent; its INPUT was wrong (out of scope)
    r = algebra([p27], root)
    checks.append(("P27 292 weeks CONSISTENT within 'about'", any(x["status"] == "CONSISTENT" and "292 weeks" in
                                                                  x["claim"] for x in r)))
    print("  note: 27%/292 weeks pass the algebra, yet both were wrong: 0.90 was a BOOK Sharpe and breadth was")
    print("        counted twice (chain seq 3 corrects it). Wrong inputs are out of scope here: send them to peer-verify.")
    # 7. the handoff's '67 passed' against a 57-test suite (review_confirmed.json[20])
    suite = os.path.join(tmp, "suite", "wild", "tests")
    os.makedirs(suite)
    with open(os.path.join(suite, "test_fake.py"), "w") as fh:
        fh.write("import pytest\n\n@pytest.mark.parametrize('i', range(57))\ndef test_n(i):\n    assert i >= 0\n")
    ho = put("brain/handoffs/receipt.md", F["handoff_6_34"], 6)
    if importlib.util.find_spec("pytest") is None:  # environment-dependent: say so, never pass silently
        skipped.append("handoff 67 passed COUNT_MISMATCH (57 collected): pytest is not installed here")
    else:
        r = algebra([ho], root, [f"{suite}=wild/tests"])
        checks.append(("handoff 67 passed COUNT_MISMATCH (57 collected)", has(r, 29, "COUNT_MISMATCH", "67 passed", "57")))
    # 8. sweep the three files as at 621ccfd8 with the register of [16], [17], [20] and the power correction
    files = {"brain/handoffs/2026-11-07_0805_c853c4f4_wild-power-observatory.md": "\n" * 5 + F["handoff_6_34"],
             "brain/ideas/2026-11-07_power-not-rules.md": "\n" * 20 + F["brain_21_47"],
             "plans/PLANactive.md": "\n" * 14061 + F["plan_14062_14091"],
             "wild/runs/2026-11-07/hypotheses.chain.jsonl": F["chain_seq1"] + "\n"}
    s = sweep_files(files, REGISTER_2026_11_07)

    def sw(f, line, status):
        return any(x["file"].startswith(f) and x["line"] == line and x["status"] == status for x in s)

    checks.append(("sweep STALE handoff:18 (1.25)", sw("brain/handoffs", 18, "STALE")))
    checks.append(("sweep STALE handoff:29 (67 passed)", sw("brain/handoffs", 29, "STALE")))
    checks.append(("sweep STALE brain/ideas:38 (1.25)", sw("brain/ideas", 38, "STALE")))
    checks.append(("sweep CORRECTED brain/ideas:23 (35 of 440)", sw("brain/ideas", 23, "CORRECTED")))
    checks.append(("sweep CORRECTED PLANactive '9-23% power (corrected from about 27%)'", sw("plans/PLANactive", 14080, "CORRECTED")))
    checks.append(("sweep NEEDS_NEW_ENTRY chain (292 weeks, seq 1)", sw("wild/runs", 1, "NEEDS_NEW_ENTRY")))
    files["wild/runs/2026-11-07/hypotheses.chain.jsonl"] = F["chain_seq1"] + "\n" + F["chain_seq3"] + "\n"
    s = sweep_files({k: v for k, v in files.items() if k.endswith(".jsonl")}, REGISTER_2026_11_07)
    checks.append(("sweep chain CORRECTED once seq 3 'corrects' it", sw("wild/runs", 1, "CORRECTED")))
    s = sweep_files(files, REGISTER_2026_11_07)
    with contextlib.redirect_stdout(io.StringIO()):
        code = _print(s, False, quiet=True)
    checks.append(("sweep exits 1 on STALE", code == 1))
    # 9. the number before 'expected' (ledger :385's and template 11's phrasing): 11*8% = 0.88, 11*35/440 = 0.875
    pe = put("notes/post_expected.md", F["probe_post_expected"])
    r = algebra([pe], root)
    checks.append(("'1.25 survivors of 11 ... are expected' INCONSISTENT (0.88)", has(r, 1, "INCONSISTENT", "= 0.88")))
    checks.append(("'about 1.25 of 11 survivors expected' INCONSISTENT (0.875)", has(r, 3, "INCONSISTENT", "= 0.875")))
    # 10. negative controls: a percent with its own base, after a clause break, or after the k/n's own rate
    cl = put("notes/clean.md", F["probe_clean"] + "\n\n" + F["probe_clean_isolated"])
    r = algebra([cl], root)
    with contextlib.redirect_stdout(io.StringIO()):
        code = _print(r, False, quiet=True)
    checks.append(("clean text: no INCONSISTENT, exit 0 (30% of returns; the remaining 88%; 40% of the cards)",
                   code == 0 and not any(x["status"] in BAD for x in r)))
    # 11. PLANactive:7205 names WORKSTATION.json as what drifted, not as the record of 688/689
    put("WORKSTATION.json", '{"checks": "4 of 10"}\n')
    pl = put("plans/PLANactive_7205.md", F["plan_7205"], 7205)
    r = algebra([pl], root)
    checks.append(("PLANactive:7205 no CITED_RECORD_LACKS for 688/689", not any(x["status"] in BAD for x in r)))
    far = put("notes/far.md", "688 of 689 tests passed; the drift is logged in `WORKSTATION.json`.")
    checks.append(("a citation across a ';' vouches for nothing", not algebra([far], root)))
    nm = put("notes/named.md", "688 of 689 tests passed, while root `WORKSTATION.json` had drifted from the code.")
    r = algebra([nm], root)
    checks.append(("a file named as the subject is NAMED_FILE_LACKS (informational)", has(r, 1, "NAMED_FILE_LACKS")
                   and not any(x["status"] in BAD for x in r)))
    # 12a. ledger :385 states '1.25 expected' with no m of its own, and no m is borrowed from another paragraph
    lq = put("ideas/ledger_381_387.md", F["ledger_381_384"] + "\n" + F["ledger_385_387"], 381)
    r = algebra([lq], root)
    checks.append(("ledger:385 '1.25 expected' states no m: no verdict there (sweep finds it)",
                   not any(x["status"] in BAD for x in r)))
    bl = put("notes/blank.md", "1 of 20 nulls survives.\n\nLuck gives 8% false survivors, 1.25 expected.")
    r = algebra([bl], root)
    checks.append(("an m is not borrowed across a blank line (no verdict, not 20*8% = 1.6)",
                   not any(x["status"] in BAD for x in r)))
    # 12. a quote under refutation (ledger :385) and a dated history cell (template 11 :23) are not stale copies
    s = sweep_files({"ideas/SESSION_IMPROVEMENTS_LEDGER_2026-11-07.md": "\n" * 384 + F["ledger_385_387"],
                     "saved_prompts/templates/11_address-these-claims.md": "\n" * 20 + F["template_21_23"]},
                    REGISTER_2026_11_07)
    checks.append(("sweep ledger:385 QUOTED (answered outside the quotation)", sw("ideas/", 385, "QUOTED")))
    checks.append(("sweep template:23 HISTORY ('on 2026-11-07 it was'), no STALE",
                   sw("saved_prompts/", 23, "HISTORY") and not any(x["status"] in BAD for x in s)))
    s = sweep_files({"notes/q.md": '1. The first figure was fixed in d5770860.\n'
                                   '2. "Luck predicts 1.25 survivors among 11 templates," the report said.\n'},
                    REGISTER_2026_11_07)
    checks.append(("a quote answered by nothing in its own item stays STALE", sw("notes/q.md", 2, "STALE")))
    # 13. (review of this skill, 2nd pass) a percent is not the rate of an ordinal 'X of N', of a k/n across a comma
    # clause, a table '|' or a closed aside, nor when it is a tolerance, a stop level, a comparison or a relative change
    for key, why in (("probe_ordinal", "ordinal 'day/week/version/section/card N of M' + unrelated percent"),
                     ("probe_at_a", "'at a 15% stop' is a level, not a rate"),
                     ("probe_pipe", "a table '|' between the k/n and the percent"),
                     ("probe_comma", "a comma clause between the k/n and the percent"),
                     ("probe_comparative", "'about 79% cheaper' is a relative change"),
                     ("probe_within", "'within 1.32%' / 'worst error 1.32%' is a tolerance"),
                     ("probe_against", "'0.5% against 0.7%' compares two percents"),
                     ("probe_aside", "a closed '(...)' aside between the k/n and the percent"),
                     ("probe_caret", "'pi^4/15', 'a^2/2' are math, not k/n")):
        pc = put(f"notes/{key}.md", F[key])
        r = algebra([pc], root)
        checks.append((f"clean: {why}", not any(x["status"] in BAD for x in r)))
    pb = put("notes/still_binds.md", F["probe_still_binds"])
    r = algebra([pb], root)
    # (fourth review) a word between the k/n and the link leaves rate-or-size open: UNASSESSED, still reported
    checks.append(("still read: '12 of 300 verdicts, 5%' UNASSESSED (a word before the link: rate or size?)",
                   has(r, 1, "UNASSESSED", "5% vs 12/300")))
    checks.append(("still binds: plural 'markets gave 3 of 10 (50%)' INCONSISTENT (not an ordinal)",
                   has(r, 3, "INCONSISTENT", "50% != 3/10")))
    # 14. a register name in an unrelated correction nearby does not make a stale copy CORRECTED
    for key in ("probe_unrelated_fix_1", "probe_unrelated_fix_2"):
        s = sweep_files({f"notes/{key}.md": F[key]}, REGISTER_2026_11_07)
        checks.append((f"sweep: an unrelated correction naming the figure leaves line 1 STALE ({key[-1]})",
                       sw(f"notes/{key}.md", 1, "STALE")))
    # 15. MIXED_SOURCE names an origin only from the claim's own block or the one before it
    ca = put("notes/catch.md", F["probe_catch"])
    r = algebra([ca], root)
    checks.append(("'3 of 11' three paragraphs below 12/50: INCONSISTENT, origin not claimed",
                   has(r, 9, "INCONSISTENT", "3 != 11*10%") and not any(x["status"] == "MIXED_SOURCE" for x in r)))
    # 16. PLANactive:14070 '0 of 11 (log)': the log states the zero ('Kraken 38 real survivors: 0') but not the 11
    put("wild/runs/2026-11-07/address_four_limits_v2.log", F["limits_v2_3_5"], 3)
    pz = put("plans/PLANactive_14066.md", F["plan_14066_14070"], 14066)
    r = algebra([pz], root)
    checks.append(("PLANactive:14070 0 of 11: CITED_RECORD_PARTIAL (informational), no BAD",
                   has(r, 14070, "CITED_RECORD_PARTIAL", ":4") and not any(x["status"] in BAD for x in r)))
    put("notes/rows.log", "rows: 0\nkept 2 of 9\n")
    nz = put("notes/zero.md", "The screen kept 0 of 11 templates (`rows.log`).")
    r = algebra([nz], root)
    checks.append(("a zero count sharing no word with the claim still CITED_RECORD_LACKS",
                   has(r, 1, "CITED_RECORD_LACKS", "0/11")))
    put("plans/ABANDONED.md", "**The headline: 26 of 30 brain seeds have never reproduced.**\n")
    put("DECISIONS_stub.md", "D206 4 of 10\n")
    tw = put("brain/handoffs/wave1_66_67.md", F["wave1_66_67"].replace("DECISIONS.md", "DECISIONS_stub.md")
             .replace("plans/ABANDONED_2026-11-05.md", "plans/ABANDONED.md"), 66)
    r = algebra([tw], root)
    checks.append(("a citation does not vouch for a k/n that another, nearer citation sources (wave1:67)",
                   has(r, 67, "CONSISTENT", "26/30 is in plans/ABANDONED.md") and not any(x["status"] in BAD for x in r)))
    # 17. (third review) an entry's own marker counts only in the figure's own clause, and never when that clause states
    # the figure as the result AFTER the fix: the review's five inverted copies are STALE, not CORRECTED
    for key in ("probe_after_fix_1", "probe_after_fix_2", "probe_after_fix_3", "probe_after_fix_4", "probe_after_fix_5",
                "probe_marker_beside", "probe_pooled_fees"):
        s = sweep_files({f"notes/{key}.md": F[key]}, REGISTER_2026_11_07)
        checks.append((f"sweep: {F[key].splitlines()[0][:60]!r}... STALE", sw(f"notes/{key}.md", 1, "STALE")
                       and not any(x["status"] == "CORRECTED" for x in s)))
    s = sweep_files({"notes/first_code.md": F["probe_first_code"], "notes/negated.md": F["probe_negated"],
                     "notes/paren.md": F["probe_paren_marker"],
                     "skill-library/holdout-calendar-audit/SKILL.md": "\n" * 22 + F["holdout_23_25"]},
                    REGISTER_2026_11_07)
    checks.append(("sweep: 'On the first code it passed 35 of 440, and on the fixed code 0 of 440' CORRECTED",
                   sw("notes/first_code.md", 1, "CORRECTED")))
    checks.append(("sweep: '... after the fix, not about 27%' CORRECTED (a negated figure is not the new state)",
                   sw("notes/negated.md", 1, "CORRECTED")))
    checks.append(("sweep: 'On the first code (seeds 101-120; seeds 700-719) ... 35 of 440' CORRECTED (an aside's ';' "
                   "does not cut the clause)", sw("notes/paren.md", 1, "CORRECTED")))
    checks.append(("sweep: holdout-calendar-audit:24 'before 979fd041 ... 35 of 440 (8%; ...); after it' CORRECTED",
                   sw("skill-library/holdout", 24, "CORRECTED")))
    # 18. (third review) the rate of 'E expected among m': the claim's own sentence first (before it, then after it in
    # the same clause); the sentence before across a blank line only when the claim points back ('therefore')
    for key, line, status, frag in (("probe_exp_own_after", 3, "MIXED_SOURCE", "2.5 != 10*50/100"),
                                    ("probe_exp_true", 3, "CONSISTENT", "1 ~ 10*10/100")):
        pe = put(f"notes/{key}.md", F[key])
        r = algebra([pe], root)
        checks.append((f"{key}: {status} '{frag}'", has(r, line, status, frag)
                       and (status != "CONSISTENT" or not any(x["status"] in BAD for x in r))))
    pe = put("notes/probe_exp_heading.md", F["probe_exp_heading"])
    checks.append(("an expected count takes no rate from another paragraph it does not point back to (no verdict)",
                   not algebra([pe], root)))
    # 19. (third review) more ordinal labels, 'by N%' is a change, and a time frame after a determiner is not a label
    for key, why in (("probe_ordinal_more", "'Trial 2 of 6', 'Release 1 of 3', 'Commit 3/5', 'Seeds 101/120'"),
                     ("probe_by", "'cut latency by 20%' is a change, not a rate")):
        pc = put(f"notes/{key}.md", F[key])
        r = algebra([pc], root)
        checks.append((f"clean: {why}", not any(x["status"] in BAD for x in r)))
    pf = put("notes/probe_frame.md", F["probe_frame"])
    r = algebra([pf], root)
    checks.append(("'Each week 3 of 10 markets rose (50%)' and 'In the 20-day window 7 of 20 ... (60%)' read (UNASSESSED)",
                   has(r, 1, "UNASSESSED", "50% vs 3/10") and has(r, 3, "UNASSESSED", "60% vs 7/20")))
    # 20. (fourth review) each case below was a false verdict, or a missed one, before its rule; one control per rule
    def clean(key: str, why: str, text: str | None = None, cites: dict | None = None) -> None:
        for rel, body in (cites or {}).items():
            put(rel, body)
        r = algebra([put(f"notes/{key}.md", text if text is not None else F[key])], root)
        checks.append((f"clean: {why}", not any(x["status"] in BAD | {"UNASSESSED"} for x in r)))

    # an 'E expected' with no m of its own takes no m from a k/n's base ('of 440'): no verdict, not 'E != 440*8%'
    clean("probe_exp_kn_base", "'2 survivors expected from 20 templates' after '10 of 100 (10%)': no m, no verdict")
    # a percent binds to a k/n only through a link ('(', '=', ',', ':', 'or', 'rate'); a size, a target or a fee does not
    clean("probe_pct_no_link", "'3 of 10 markets fell 12% this week', 'hit the 2% target', 'charge 0.26% per side'")
    clean("corpus_pct_no_link", "heritability:12, lot-acceptance:37, vibration:130, BRIEF:509 (no link to the percent)")
    clean("nuclear_47", "'95/95 limit (95% probability at 95% confidence)': an aside that opens with a percent")
    clean("probe_pm", "'3 of 10 (\u00b110%)': a '\u00b1' after the '(' is no link", "The fit matched 3 of 10 (\u00b110%).")
    # the older rules that still decide a case once a link is there: a clause word, a base of its own, an ordinal
    clean("probe_link_clause", "'3 of 10 and the rest (70%)': 'and' / 'rest' before the link", "3 of 10 and the rest (70%).")
    clean("probe_link_base", "'5 of 10 trades, 30% of gross returns': the percent names its own base",
          "Fees took 5 of 10 trades, 30% of gross returns.")
    clean("probe_link_ordinal", "'Trial 2 of 6 (90% accuracy)': an ordinal, not a count", "Trial 2 of 6 (90% accuracy).")
    clean("plan_377", "'100 reference one-line answers with expected numbers' is no prediction")
    clean("structures_59", "a citation in the sentence before does not vouch for '(3 of 20)'",
          cites={"brain/structures/findings_verdicts.jsonl": "\n" * 8 + '{"x": "7 of 18"}\n'})
    clean("probe_years", "'2027/2028 (3.49%)' is a year pair", "NC rates 2027/2028 (3.49%).")
    clean("forecast_8", "forecast-outcome-crucible:8: a file named after ', and ...' is not the source of '5 of 45'",
          cites={"tv-desk/progress.txt": "FORECAST_A\n\n18 of 19\n"})
    r = algebra([put("notes/probe_thousands.md", F["probe_thousands"] + "\n\n" + F["probe_emphasis"])], root)
    checks.append(("'1,234 of 5,000 markets (30%)' read (thousands); '**35 of 440** verdicts (12%)' read (emphasis)",
                   has(r, 1, "UNASSESSED", "30% vs 1234/5000") and has(r, 3, "UNASSESSED", "12% vs 35/440")))
    r = algebra([put("notes/probe_fell.md", "3 of 10 markets fell (12%).\n\nThe screen kept 1,234 of 5,000 (40%).")], root)
    with contextlib.redirect_stdout(io.StringIO()):
        code = _print(r, False, quiet=True)
    checks.append(("'3 of 10 markets fell (12%)' UNASSESSED, exit 2, not a false INCONSISTENT; '1,234 of 5,000 (40%)' "
                   "INCONSISTENT", has(r, 1, "UNASSESSED", "12% vs 3/10") and not has(r, 1, "INCONSISTENT")
                   and has(r, 3, "INCONSISTENT", "40% != 1234/5000") and code == 1))
    r = algebra([put("notes/probe_fell_only.md", "3 of 10 markets fell (12%).")], root)
    with contextlib.redirect_stdout(io.StringIO()):
        code = _print(r, False, quiet=True)
    checks.append(("UNASSESSED alone exits 2", code == 2))
    put("notes/k.log", "screen: kept 1,234 of 5,000 markets\n")
    r = algebra([put("notes/probe_thousands_cite.md", "The screen kept 1,234 of 5,000 markets (`k.log`).")], root)
    checks.append(("a record that writes '1,234 of 5,000' vouches for it", has(r, 1, "CONSISTENT", "1234/5000 is in")))
    # sweep: a denied marker is no marker, a correction of something else in another clause is no correction, and the
    # slash form of a registered rate is a copy too
    sw_cases = (("probe_not_a_leak", 1, "STALE", "'(8%), not a leak' denies the leak"),
                ("probe_never_wrong", 1, "STALE", "'it was never wrong, and the fixed code agrees' answers nothing"),
                ("probe_never_only", 1, "STALE", "'it was never wrong' alone"),
                ("probe_fixed_adj", 1, "STALE", "'the fixed code agrees' alone"),
                ("probe_leaks_nothing", 1, "STALE", "'... 35 of 440 verdicts and the gate leaks nothing'"),
                ("probe_layout_fix", 1, "STALE", "'We corrected the ... layout; the 1.25 row moved'"),
                ("probe_slash_rate", 1, "STALE", "'35/440 (8%)' is the registered rate in slash form"),
                ("handoff_58", 58, "STALE", "handoff :58 '0/220 there against 35/440'"),
                ("plan_1391", 1391, "STALE", "PLANactive :1391 '(0/220 against 35/440)'"),
                ("ledger_323_326", 325, "CORRECTED", "ledger :325 '...292 weeks and 27%...; a second amendment ... "
                                                     "corrects it'"),
                ("probe_label_paren", 1, "CORRECTED", "'*(Corrected: the 1.25 is 11 x 25/220 ...)*' labels a correction"))
    extra = {"probe_leaks_nothing": "The correlated null passed 35 of 440 verdicts and the gate leaks nothing.",
             "probe_never_only": '- "Luck predicts 1.25 survivors of 11 templates" still stands; it was never wrong.',
             "probe_fixed_adj": '- "Luck predicts 1.25 survivors of 11 templates" still stands, and the fixed code agrees.',
             "probe_label_paren": "Luck predicts 1.25 survivors of 11 templates. *(Corrected: the 1.25 is 11 x 25/220 "
                                  "from one run.)*"}
    for key, line, status, why in sw_cases:
        body = extra.get(key) or F[key]
        s = sweep_files({f"notes/{key}.md": "\n" * (line - 1 if key not in ("ledger_323_326",) else 322) + body},
                        REGISTER_2026_11_07)
        checks.append((f"sweep: {why} -> {status}", sw(f"notes/{key}.md", line, status)
                       and (status != "STALE" or not any(x["status"] in ("CORRECTED", "QUOTED") for x in s))))
    # 21. (fifth review) each case was a false exit 1 before its fix; each fix has a control that still catches
    def st(r, line):
        return {x["status"] for x in r if x["line"] == line}

    # a record whose k/n ends a sentence ('gave 0 of 220.', 'passed 57/57.') holds it
    put("rec/log.txt", F["r5_log"])
    put("rec/log2.txt", F["r5_log2"])
    r = algebra([put("notes/r5_cite.md", F["r5_cite2_3"] + "\n\n" + F["r5_cite3"] + "\n\n" + F["r5_cite4_1"])], root)
    checks.append(("record :72 'gave 0 of 220.' vouches for 0 of 220 (was a self-contradicting CITED_RECORD_LACKS)",
                   has(r, 1, "CONSISTENT", "0/220 is in")))
    checks.append(("record 'passed 57 of 57.' and 'passed 57/57.' (sentence-final) vouch for them",
                   has(r, 3, "CONSISTENT", "57/57 is in rec/log.txt") and has(r, 5, "CONSISTENT", "57/57 is in rec/log2.txt")))
    r = algebra([put("notes/r5_slash_end.md", "The null passed 5/100. Its Wilson 95% upper is 9%.")], root)
    checks.append(("a slash k/n that ends a sentence ('passed 5/100.') is read: Wilson 9% INCONSISTENT (11.1%)",
                   has(r, 1, "INCONSISTENT", "wilson(5/100)")))
    # a JSON receipt holds its counts as fields; one field alone is no verdict; neither is still LACKS
    put("rec/r.json", F["r5_json"])
    put("rec/r2.json", '{"suite": "wild", "passed": 57, "note": "2 of 4 shards ran on the cloud box"}\n')
    put("rec/r3.json", '{"suite": "wild", "passed": 3, "note": "2 of 4 shards ran on the cloud box"}\n')
    r = algebra([put("notes/r5_json.md", F["r5_cite1_1"] + "\n\n" + F["r5_cite1_1"].replace("r.json", "r2.json")
                     + "\n\n" + F["r5_cite1_1"].replace("r.json", "r3.json"))], root)
    checks.append(("JSON {'collected': 57, 'passed': 57} vouches for '57 of 57'; one field UNASSESSED; none LACKS",
                   has(r, 1, "CONSISTENT", "as fields") and st(r, 3) == {"UNASSESSED"}
                   and has(r, 5, "CITED_RECORD_LACKS", "57/57")))
    # a bound is read at its own method, level and sides; a percentile is no bound; a bare 'upper' that disagrees
    # with Wilson 95% names no method, so it is no verdict
    r = algebra([put("notes/r5_bounds.md", F["r5_bounds"])], root)
    checks.append(("'99% Wilson upper 1.5%', 'one-sided 95% Wilson upper 0.61%', 'Wilson 99% upper 1.5%', "
                   "'Clopper-Pearson upper 0.84%', 'the upper 10% of volume / by Sharpe': none fails",
                   not any(x["status"] in BAD | {"UNASSESSED"} for x in r if x["line"] <= 11)
                   and has(r, 1, "CONSISTENT", "wilson_99%") and has(r, 3, "CONSISTENT", "one_sided")
                   and has(r, 7, "CONSISTENT", "CP(0/440)")))
    checks.append(("control: 'Wilson 99% upper 0.9%' INCONSISTENT (1.486%); bare 'upper 1.2%' and 'Jeffreys upper 0.9%' "
                   "UNASSESSED", has(r, 13, "INCONSISTENT", "wilson_99%") and st(r, 15) == {"UNASSESSED"}
                   and st(r, 17) == {"UNASSESSED"}))
    checks.append(("'0 of 440 (99% Wilson upper 1.5%)': the 99% is the level, not the rate of 0 of 440",
                   st(r, 19) == {"CONSISTENT"}))
    checks.append(("'the Clopper-Pearson bound and 3 of 20 sit in the upper 10% of volume': an earlier phrase's method "
                   "word does not make a percentile a bound", not st(r, 21)))
    # power: a two-sided test is read as two-sided; with no side named, either convention may hold
    r = algebra([put("notes/r5_power.md", F["r5_power"])], root)
    checks.append(("'50% power at 52 weeks (two-sided); 2.0 years for 80%' CONSISTENT; control 2.3 years INCONSISTENT",
                   has(r, 1, "CONSISTENT", "two-sided") and has(r, 3, "INCONSISTENT", "2.036")))
    # an expected count takes no verdict from a rate the wording does not tie to it
    r = algebra([put("notes/r5_exp.md", F["r5_exp"])], root)
    checks.append(("'12 of 300 symbols, and ... 4 fills among 11 days', '2 of 3 brokers. ... 5 among 20 bars', "
                   "'12 of 300 symbols. ... 4 trades among 11 days': UNASSESSED, not INCONSISTENT",
                   st(r, 1) == st(r, 3) == st(r, 5) == {"UNASSESSED"}))
    checks.append(("control: '35 of 440 template verdicts, and luck predicts about 2 survivors among 11 templates' "
                   "INCONSISTENT (a unit in common ties them)", has(r, 7, "INCONSISTENT", "11*35/440")))
    # a US-style date after 'on' is no k/n
    r = algebra([put("notes/r5_date.md", F["r5_date"])], root)
    checks.append(("'Fees rose on 10/31 (3%).' clean; control 'kept 3/10 (50%)' INCONSISTENT",
                   not st(r, 1) and has(r, 3, "INCONSISTENT", "50% != 3/10")))
    # sweep: an unrelated number that matches a register entry is no copy; an explanation that names the corrected
    # input beside the figure is CORRECTED (its derivation) or UNASSESSED, never STALE
    for key, status, why in (("r5_sw_a1", None, "'a profit factor of 1.25' is another 1.25"),
                             ("r5_sw_a2", None, "'35 of 440 Binance symbols passed the volume floor' is another 35/440"),
                             ("r5_sw_a4", "CORRECTED", "'1.25 was 11 x 25/220 alone' states its derivation"),
                             ("r5_sw_v1", "UNASSESSED", "'1.25 ..., which is the 25/220 run alone'"),
                             ("r5_sw_v2", "UNASSESSED", "'1.25 ...; the 25/220 run alone gave it'"),
                             ("r5_sw_ctl", "STALE", "control: 'Luck predicts 1.25 survivors among 11 templates.'"),
                             ("r5_sw_s13", "STALE", "control: table '| 0.875 | 1.25 |' under 'originally | now' "
                                                    "(a cell stands alone)")):
        s = [x for x in sweep_files({f"notes/{key}.md": F[key]}, REGISTER_2026_11_07) if x["figure"] != "35/440"]
        checks.append((f"sweep: {why} -> {status or 'no hit'}",
                       (not s) if status is None else {x["status"] for x in s if x["figure"] == "1.25"} == {status}))
    ok = 0
    for name, good in checks:
        ok += good
        print(f"  {'ok  ' if good else 'FAIL'} {name}")
    for name in skipped:
        print(f"  SKIP {name}")
    print(f"selftest {ok}/{len(checks)}" + (f" ({len(skipped)} SKIP, not counted)" if skipped else ""))
    return 0 if ok == len(checks) else 1


# sources: ledger @working tree lines 303-308; observatory_weekly_38_final.txt 72-78; correlated-null/SKILL.md
# @d5770860^ 37-38 and @621ccfd8 41-42; Max's P27 (saved_prompts/originals/2026-11-07_cloud-012R3CnZ_max.md);
# handoff 6-34, brain note 21-47, PLANactive 14062-14091 and hypotheses.chain.jsonl seq 1 and 3, all @621ccfd8.
FIXTURES.update({
    'ledger_303_308': '   universes, the gate passes:\n   - 10 of 220 template verdicts (seeds 700-719);\n   - 25 of 220 (seeds 101-120);\n   - **35 of 440 together, 8%**.\n\n   Luck alone therefore predicts about 1.25 survivors among 11 templates, and the real markets gave 1',
    'observatory_72_78': 'NULL CALIBRATION on 20 correlation-preserving shuffled universes: 25 false survivor(s) in 220 template verdicts, rate 11.4% (Wilson 95% upper 16.2%); per universe [3, 2, 0, 2, 0, 0, 0, 0, 0, 0, 0, 6, 0, 0, 0, 0, 0, 5, 0, 7]. The independent random-walk null, too easy, gave 0 of 220.\n\nEVO SELECTING FOR BREADTH: 553 genomes; best median fitness 0.13 vs the null universe\'s luck line 0.25; best holdout {"sharpe": -0.094, "total": 0.223, "positive_markets": 16.0, "markets": 38.0}\n\nARCHIVIST: 1 survivor plan(s) sealed on /home/user/Autotrade/wild/runs/2026-11-07/forward_plans.chain.jsonl (2 entries verify)\n\nYIELD: 1 survivor(s) of 11 templates on real markets; luck alone is expected to give 1.25 (up to 1.79 at the 95% bound). Not more than luck explains: any survivor is a hypothesis for the forward test, not a finding. 68s in all.',
    'correlated_null_37_38_before': '- Measured 2026-11-07 (`wild/runs/2026-11-07/observatory_weekly_38_final.txt`): 35 of 440 template verdicts passed\n  (8%). Luck predicted 1.25 survivors among 11 templates, and 1 survived.',
    'correlated_null_41_42_now': '  - after them (the out-of-sample window no longer overlaps selection; the DSR no longer counts correlation twice),\n    0 of 440 (Wilson 95% upper 0.9%), and 0 real survivors (`wild/runs/2026-11-07/address_four_limits_v2.log`).',
    'p27': '* Run across all of them, there is no backtest evidence of an edge beyond luck. On a null that keeps how markets move together, the gates pass luck about 8% of the time. That predicts about 1.25 surviving strategies out of 11 by chance; one survived.\n* Trend-following leaned positive out of sample in 23 to 26 of 38 markets. I sealed it as one hypothesis, H-TREND-1, to be decided by forward data only. Honestly, 52 weeks gives that test only about 27% power; about 292 weeks are needed for 80%. A sequential test that can stop early is attached.',
    'handoff_6_34': '## The baton in one screen\n- **Branch:** `claude/serene-brown-msrm19`, PR #110 (draft). It carries main through #112 and has no conflicts.\n- **What it holds:**\n  - **Plan §50 and §51** (cards GT555-GT586).\n  - **`tools/twins.py`**, which checks whether a merge changes behaviour, plus `gauge` (GT577).\n  - **`wild/`:**\n    - the unrestricted, TradingView-exact research engine;\n    - EVO, Market Fire and Apex as code;\n    - power, breadth, the observatory, the integration report, and the skill library\'s rigor;\n    - the forward scorer (GT585).\n  - **The session ledger:** `ideas/SESSION_IMPROVEMENTS_LEDGER_2026-11-07.md`.\n- **The finding:** Autotrade\'s constraint is statistical power, not rules. Read `brain/ideas/2026-11-07_power-not-rules.md`.\n- **Verdict:** there is no backtest evidence of an edge beyond luck (the correlated null predicts 1.25 survivors of 11;\n  1 survived). The trend family is sealed as H-TREND-1, to be decided by forward data only.\n\n## Receipts (each run in this session, on the merged branch)\n- **Repo checks:**\n  - `python -m factory seal verify`: seal OK;\n  - `python tools/history_check.py`: HISTORY OK;\n  - `bash plans/check.sh`: CHECK PASSED.\n- **Tests:**\n  - tools suite (versions, wave_report, outside_guard, hooks, twins): 179 passed, then 180 with the gauge test;\n  - brain tests: PASS;\n  - `python -m pytest wild/tests`: 67 passed.\n- **wild:**\n  - `python -m wild integrate`: 9 PASS, 1 DIFF (tv-desk, known), 0 UNAVAILABLE;\n  - `python tools/outside_guard.py diff --base origin/main --worktree`: DIFF GATE OK;\n  - `python -c "from wild.rigor import cert_status; print(cert_status())"`: VALID.\n- **Plan:** `plans/card_audit.py` INCONSISTENCIES 0; `plans_in_use check` SAME_PAGE; next free card GT587.',
    'brain_21_47': "**Nulls must keep correlation.**\n- On independent random walks the gate passed 0 of 220 template verdicts.\n- On whole-week shuffles of all markets together (correlation and fat tails kept), it passed **35 of 440 (8%)**.\n- An independent null makes a correlated universe look cleaner than it is.\n- *Corrected after the PR #110 review: the 35 were the gate leaking (its out-of-sample window overlapped selection;\n  its deflated Sharpe counted correlation twice). Fixed, the same null passes 0 of 440. The lesson grows: when a\n  matched null passes far above alpha, look for the leak before blaming luck.*\n\n**Trials are counted by independence.**\n- 560 grid rows were worth **5.5** effective trials.\n- A deflated Sharpe that charges 560 is far too harsh; one that charges 1 is far too kind. Print both.\n\n**Selecting for breadth erases single-market wins.**\n- EVO scored on the median across 38 markets peaks at 0.13, below the null's luck line of 0.25.\n\n**The trend family leans positive, and luck explains it.**\n- Out of sample it was positive in 23-26 of 38 markets. PBO 0.00-0.09; Reality Check p = 0.052.\n- But 1 survivor of 11 templates is what the correlated null predicts (1.25).\n- H-TREND-1 is sealed with an amendment (`wild/runs/2026-11-07/hypotheses.chain.jsonl`):\n  - 52 weeks gives 9-23% power (corrected; first written as about 27%);\n  - 7.6 forward years at face value, about 72 years once deflated (corrected; first written as about 292 weeks);\n  - a Wald SPRT can stop it earlier.\n- Scored by `python -m wild score`.\n- *After the review: the fixed observatory selects nothing on these 38 markets (0 of 11), and H-TREND-1's\n  replication on 287 new Binance markets FAILS as sealed (book Sharpe 0.46, t p 0.107; chain seq 6).*\n- **More data, still nothing.** 9 years of Binance hourly bars see a Sharpe of 0.82 (from about 16 for a month);\n  235 Binance markets are worth 30.8 independent bets once the market factor is removed. 0 survivors in either.",
    'plan_14062_14091': "**A null must keep the markets' correlation.**\n- On independent random walks, the observatory's gate passed 0 of 220 template verdicts.\n- On correlation-preserving shuffles (whole weeks of every market shuffled together), it passed 35 of 440 (8%).\n- So luck predicts about 1.25 survivors among 11 templates. One survived (vol-targeted trend): no backtest evidence of\n  an edge beyond luck.\n- *Corrected 2026-11-07 after the PR #110 review (findings 7-9; fixed in 979fd041): the 8% was a leak in the gate,\n  not luck. The out-of-sample window overlapped the windows that chose each template's best row, and the deflated\n  Sharpe counted correlation twice. On the fixed code the same calibration passes 0 of 440 (Wilson upper 0.9%) and\n  the real 38 markets 0 of 11 (`wild/runs/2026-11-07/address_four_limits_v2.log`). No backtest edge at all.*\n\n**Trials are counted by their independence.**\n- The 560 grid rows tried were worth 5.5 effective trials (the participation ratio of their in-sample returns).\n- The deflated Sharpe is printed both ways.\n\n**The trend family leans positive, and only forward data can decide.**\n- Out of sample it was positive in 23-26 of 38 markets. PBO 0.00-0.09; White's Reality Check over all 560 rows,\n  p = 0.052.\n- H-TREND-1 is sealed with an amendment on `wild/runs/2026-11-07/hypotheses.chain.jsonl`:\n  - 52 weeks gives 9-23% power (corrected from about 27%);\n  - 7.6 years are needed at face value, about 72 once deflated (corrected from about 292 weeks; the second\n    amendment on the chain records it);\n  - a Wald SPRT may stop it earlier.\n- *Corrected 2026-11-07 after the review: the ranges above came from the leaky code (and fit no single set of\n  templates, finding 18). The fixed observatory no longer selects H-TREND-1's template. Its replication on 287 Binance\n  markets outside the discovery set, sealed before their prices were read, FAILS as sealed: 380 weeks, book Sharpe\n  0.46, one-sided t p 0.107, book MDE 0.92 (hypotheses chain seq 6). H-TREND-1 stays sealed and scorable.*\n- *Added 2026-11-07: years of data remove the hourly power problem. Binance Vision's 7.8-9.2 years of hourly bars per\n  major see a Sharpe of 0.82-0.89 (1.50-1.63 out of sample); 0 of 11 templates survive on 10 majors. For bets of one\n  market against another, 235 Binance markets are worth 30.8 independent ones (3.6 for direction); the\n  cross-sectional search over them is DEAD (UNDERPOWERED) out of sample.*",
    'chain_seq1': '{"body":{"amends":"H-TREND-1","calibration":"on 20 correlation-preserving shuffled universes the observatory\'s gate passed 10 of 220 template verdicts (4.5%, upper 8.2%): the backtest survivor is consistent with luck. Only forward data can decide","made_utc":"2026-11-07T07:36:19.735169+00:00","power":"at the backtest\'s pooled OOS Sharpe 0.90, deflated by the expected best of 6 effective template families to 0.57, with effective breadth 3.38: 292 weeks are needed for 80% power. The sealed 52-week test therefore has low power (about 22-50%); a non-pass at 52 weeks is weak evidence of no edge","sequential_test":{"alpha":0.05,"beta":0.2,"kind":"Wald Gaussian SPRT on the pooled weekly net returns after last_bar_utc_before_seal","mu0":0.0,"mu1":0.00015701383039964952,"rule":"stop at the first week the log-likelihood ratio crosses log(0.8/0.05) (edge) or log(0.2/0.95) (no edge); if neither by week 208, report inconclusive","sigma_fixed_at_seal":0.0019854363288255216},"why":"made before any forward data exists (the forward window starts after last_bar_utc_before_seal); adds information and a sequential stopping rule, changes nothing in the sealed 52-week test"},"hash":"f03bfadf58c77454f3a5c56fbabf98a4a4816427fd891ca24df30616b807ca2e","kind":"amendment","prev":"a1f59444c9ba1d7ecba37d2f1559f262626b3f8db010b3541150f630fb6a1467","seq":1,"time_utc":"2026-11-07T07:36:19.735697+00:00"}',
    'chain_seq3': '{"body":{"amends":"H-TREND-1","corrects":"the power figures of the first amendment (about 292 weeks; about 27% at 52 weeks), which divided the years by breadth although 0.90 was already a BOOK Sharpe (breadth counted twice)","made_utc":"2026-11-07T08:22:41.721099+00:00","power":"one pooled book is one return series: its Sharpe is judged against 2.486 / sqrt(years). At the backtest\'s book Sharpe 0.90 taken at face value: 7.6 forward years for 80% power, 23% power at 52 weeks. Deflated for the best of about 6 families (book-Sharpe spread 1/sqrt(4.6 in-sample years), haircut 0.61): 0.29, about 72 years, 9% power at 52 weeks. Forward data alone cannot decide this hypothesis in useful time","unchanged":"the sealed 52-week test and the first amendment\'s SPRT (its mu1 is in book units and stays as sealed); only the stated power is corrected","what_decides_instead":"H-TREND-1R (sealed on this chain before any price of its 287 markets was read): the same rule on markets that were not in discovery"},"hash":"7bbee8633870a57273645ccc8cb54b7033509bd6d885a254d049b574026e39df","kind":"amendment","prev":"8430d35ef289fda05b61a5b42fbc57ca8982c9c308841ac7d07331adfdfed315","seq":3,"time_utc":"2026-11-07T08:22:41.721745+00:00"}',
})
# added for the review of this skill: ledger 381-387, template 11 lines 21-23 and PLANactive 7205 @ working tree
# 2026-11-07; the two probes hold the review's own sentences (its 2nd and 3rd points) plus one-rule controls.
FIXTURES.update({
    'ledger_385_387': '3. **"No backtest edge beyond luck (8% false survivors, 1.25 expected, 1 survived)."** The 8% was the gate leaking.\n   Fixed, it passes 0 of 440 null verdicts (Wilson 95% upper 0.9%), and the real 38 markets 0 of 11; the 330 Binance\n   weekly markets 0 of 11 (0 in 10 nulls). The gate is now quiet on luck, and it finds nothing real either.',
    'ledger_381_384': '2. **"38 markets are worth only 3.4 independent ones."** True for bets on direction, and Binance\'s 235 markets on a\n   common window are no better (3.6). For bets of one market against another the market factor cancels and the same\n   markets are worth **30.8**. The cross-sectional search that uses that breadth (84 rows) is DEAD (UNDERPOWERED) out\n   of sample: Sharpe -0.16 against a book MDE of 1.60 over 2.4 years, DSR 0.13; 1 of 20 no-timing nulls survives.',
    'template_21_23': '| blank | what goes here | on 2026-11-07 it was |\n|---|---|---|\n| CLAIMS_TO_ADDRESS | the pasted block of claims, findings or verdicts to be addressed | four claims from a backtest report: a one-month hourly test can only detect Sharpe above about 16, so hourly verdicts were noise; 38 Kraken markets behave like 3.4 independent ones; no edge beyond luck (about 1.25 of 11 survivors expected by chance, one survived); trend-following sealed as H-TREND-1, 52 weeks gives about 27% power, about 292 weeks needed for 80% |',
    'plan_7205': "| tv-forge | `bash check.sh` (31 min 44 s here) | ruff and mypy clean; 688 of 689 tests passed (measured); `test_workstation_json_matches_the_code` FAILED: root `WORKSTATION.json` had drifted from the code in two places (tv-lens's MCP instructions now name Gemini USD spot; D95's text) since 301f9a5 | CHECK PASSED after 50ae98c: `python -m forge manifest` regenerated it (2 lines changed, CRLF kept), 6 manifest tests pass |",
    'probe_post_expected': 'The gate passes luck 8% of the time, so 1.25 survivors of 11 templates are expected by chance.\n\nThe null passed 35 of 440 (8%); about 1.25 of 11 survivors expected.',
    'probe_clean': '5 of 10 markets rose, and fees cost 30% of gross returns.\n\n120 of 1000 rows were used for training (12%), and the remaining 88% held out.\n\nPhase 2 of 3 is done; 40% of the cards remain.',
    # one rule each (a mutation that drops any one of them fails the selftest)
    'probe_clean_isolated': '5 of 10 markets rose by 30% of their prior high.\n\nPhase 2 of 3 is done; 40% remain.\n\n'
                            '120 of 1000 rows trained (12%), 88% held out.\n\n'
                            '1 of 5 runs failed (20%). Each skill has 5 fixed prompts and expected behaviours.',
})
# added for the skill's second review: the reviewer's probe sentences (fca_probe/clean.md, catch.md, fc.md, fc2.md)
# and the corpus forms it found falsely tied (brain/ideas, plans), one rule per fixture; plus PLANactive 14066-14070 and
# address_four_limits_v2.log lines 3-5 and brain/handoffs/2026-11-05_fd671581_wave1.md 66-67 @ working tree 2026-11-07,
# verbatim (the cited paths are renamed to stubs in the test).
FIXTURES.update({
    'probe_ordinal': 'Version 2 of 5 shipped with 90% test coverage.\n\nOn day 3 of 30 the price fell 12%.\n\n'
                     'Section 2 of 4 covers the 20% drawdown rule.\n\nWeek 1 of 52 returned 3% net.\n\n'
                     'Card 4 of 12 moved the fee model from 0.26% to 0.40%.',
    'probe_at_a': 'The book risked 2 of 10 units at a 15% stop.',
    'probe_pipe': '| a | 10/10 | 20.7% |',
    'probe_comma': 'Schmitt hysteresis on 1/1000 ticks, D75 0.80% = Kraken Tier-1 taker.',
    'probe_comparative': 'Evidence: bench_real_quiet.jsonl, Sonnet 10 of 10, about 79% cheaper on the 6 shared tasks, n=1.',
    'probe_within': 'Predictions scored 12/12 within 1.32%.\n\nPredictions scored 12/12 worst error 1.32%.',
    'probe_against': '24 runs / 308 items against 44 / 362, 0.5% against 0.7%, sections 9 and 12 unsourced.',
    'probe_aside': '16/19 d-inversions follow cos(gamma ln2) (~0.2%, look-elsewhere flagged).',
    'probe_caret': 'pi^4/15 vs 2 pi (3.4%).\n\nI(a) = a^2/2 for N(0,1): slope within 5%.',
    'probe_still_binds': 'The gate passed 12 of 300 verdicts, 5%.\n\nThe real markets gave 3 of 10 (50%).',
    'probe_unrelated_fix_1': 'Luck predicts 1.25 survivors among 11 templates.\n\nWe corrected a typo in section 1.25 of the guide.',
    'probe_unrelated_fix_2': '- The gate passed 35 of 440 (8%) on the correlated null.\n\n- Fees were corrected to 8% in D75.',
    'probe_catch': 'The screen kept 3 of 40 runs (12%).\n\nThe gate passed 12/50 verdicts (30%).\n\n'
                   'The null passed 5 of 100 verdicts (Wilson 95% upper 9%).\n\n'
                   'Honestly, 52 weeks gives that test only 50% power; 200 weeks are needed for 80%.\n\n'
                   'The gate passes luck 10% of the time, so luck expects 3 of 11 templates to survive.',
    'plan_14066_14070': "  an edge beyond luck.\n- *Corrected 2026-11-07 after the PR #110 review (findings 7-9; fixed in 979fd041): the 8% was a leak in the gate,\n  not luck. The out-of-sample window overlapped the windows that chose each template's best row, and the deflated\n  Sharpe counted correlation twice. On the fixed code the same calibration passes 0 of 440 (Wilson upper 0.9%) and\n  the real 38 markets 0 of 11 (`wild/runs/2026-11-07/address_four_limits_v2.log`). No backtest edge at all.*",
    'wave1_66_67': "- **D207 still has no row** in `DECISIONS.md` while commit `a2852be3` claims it in its subject.\n- `plans/ABANDONED_2026-11-05.md`: **26 of 30 brain seeds have never reproduced**, 8 of 10 trading plans cannot run,",
    'limits_v2_3_5': "[   279s] Kraken weekly universe: 38 markets\n[   579s] Kraken 38 real survivors: 0 | seeds 700-719 false survivors: 0 of 220\n[   579s]  on 20 correlation-preserving shuffled universes: 0 false survivor(s) in 220 template verdicts, rate 0.0% (Wilson 95% upper 1.7%); per universe [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]. The independent random-walk null, too easy, gave 0 of 220.",
})
# added for the skill's third review: the reviewer's probe files (skv/p3/l1-l4.md, b5.md; skv/alg/x1, x2, x4.md) and
# probe sentences, verbatim; one control per rule; holdout-calendar-audit/SKILL.md lines 23-25 @ working tree 2026-11-07.
FIXTURES.update({
    'probe_after_fix_1': 'After the leak fix in 979fd041 the gate passed 35 of 440 verdicts.\n',
    'probe_after_fix_2': 'Once the leak was closed, the correlated null still passed 35 of 440.\n',
    'probe_after_fix_3': 'Before the fix it passed 0 of 440; after the fix 35 of 440.\n',
    'probe_after_fix_4': 'On the first code it passed 0 of 440, and on the fixed code 35 of 440.\n',
    'probe_after_fix_5': '- The fixed gate, with no leakage, passed 35 of 440.\n',
    'probe_marker_beside': 'The leak report is pending; the gate passed 35 of 440.\n',
    'probe_pooled_fees': 'The correlated null passed 35 of 440 verdicts.\n\nThe pooled fees were corrected yesterday, 35 of 440 shares sold.\n',
    'probe_first_code': 'On the first code it passed 35 of 440, and on the fixed code 0 of 440.\n',
    'probe_paren_marker': 'On the first code (seeds 101-120; seeds 700-719) the null passed 35 of 440.\n',
    'probe_negated': 'Corrected: 52 weeks gives 23% power after the fix, not about 27%.\n',
    'holdout_23_25': "What this leak cost, and what it did not prove alone: before 979fd041 the correlation-preserving shuffled null passed\n35 of 440 template verdicts (8%; `wild/README.md:48-52`, ledger part 1); after it, 0 of 440 (README; the v2 log\n`wild/runs/2026-11-07/address_four_limits_v2.log` holds the seeds 700-719 half, 0 of 220). But 979fd041 fixed three",
    'probe_exp_own_after': 'We kept 25 of 100 rows.\n\nLuck predicts 2.5 survivors among 10 templates, given 50 of 100 nulls passed.\n',
    'probe_exp_true': 'We kept 45 of 90 rows.\n\nLuck predicts 1 survivor among 10 templates, given 10 of 100 nulls passed.\n',
    'probe_exp_heading': 'The null passed 10 of 100 verdicts.\n\n## Other\n\nWe kept 45 of 90 rows.\n\nLuck predicts 1 survivor among 10 templates.\n',
    'probe_ordinal_more': 'Trial 2 of 6 hit 90% accuracy.\n\nRelease 1 of 3 cut latency by 20%.\n\nCommit 3/5 dropped coverage by 12%.\n\n'
                          'Seeds 101/120 ran at 75% CPU.',
    'probe_by': '3 of 10 trades cut latency by 20%.',
    'probe_frame': 'Each week 3 of 10 markets rose (50%).\n\nIn the 20-day window 7 of 20 markets rose (60%).',
})
# added for the skill's fourth review: the reviewer's probe files (skv/r4/c2.md :1, c4.md :3-5, clean.md :15-35,
# catch.md :7-9, sw/s1, s4, s9, s11), verbatim; the false ties it found in skill-library (heritability :12,
# lot-acceptance :37, vibration-dynamics-engineer :130, nuclear-engineer :47, forecast-outcome-crucible :8) and
# plans/research/BRIEF_section4_2026-11-05.md :509; and the stale slash copies and a back-pointing correction it led to:
# handoff_6_34's file :58, PLANactive :1391 and ledger :323-326, all @ working tree 2026-11-07.
FIXTURES.update({
    'probe_exp_kn_base': 'The gate passed 8% of verdicts (35 of 440), so 0.875 survivors expected over 11 templates.\n\nThe null passed 10 of 100 verdicts (10%), which leaves 2 survivors expected from 20 templates.\n\nThe gate passed 8% of verdicts (35 of 440), so 11 templates should see 0.875 survivors expected.',
    'probe_pct_no_link': '3 of 10 markets fell 12% this week.\n\n5 of 20 trades hit the 2% target.\n\n2 of 3 brokers charge 0.26% per side.\n\n6 of 10 markets were up 12% year on year.',
    'corpus_pct_no_link': '`heritability.py`, pure stdlib. Selftest 8/8: planted pure-G gives H2 92.5%, pure-E gives H2 0.4%, pure-GxE gives a GxE share of 96.1%.\n\nfound 0 bad in 38 of 120: at most 7 bad in the lot (5.8%) at 95% -> SAMPLE-TOO-SMALL\n\n  response vs. speed; API 610/617 **\u00b110% separation margin** from forcing lines or\n\n| NC 2027/2028 rates (3.49%, 2.99%) | **not on the NCDOR page read.** Secondary, and conditional on revenue triggers. |',
    'nuclear_47': '  PWRs target DNBR above the 95/95 limit (95% probability at 95% confidence). BWRs use',
    'forecast_8': "1. Quote id 6, 'Rewriting Max's words into search words lifts the finder's top-8 by at least 5 of 45', with p 0.5 and y 0, and the NEXT line asking Max to answer FORECAST_B in tv-desk/progress.txt.",
    'probe_thousands': 'The screen kept 1,234 of 5,000 markets (30%).',
    'probe_emphasis': 'The gate passed **35 of 440** verdicts (12%).',
    'probe_not_a_leak': 'The correlated null passed 35 of 440 verdicts (8%), not a leak.',
    'probe_never_wrong': '- "Luck predicts 1.25 survivors of 11 templates" still stands; it was never wrong, and the fixed code agrees.',
    'probe_layout_fix': 'Luck predicts 1.25 survivors of 11 templates.\n\nWe corrected the expected-luck table layout; the 1.25 row moved to section 3.',
    'probe_slash_rate': 'The correlated null false-pass rate is 35/440 (8%), from the shuffled universes.',
    'handoff_58': '- An independent random-walk null makes a correlated universe look clean: 0/220 there against 35/440 on',
    'plan_1391': '- extended by \u00a751 (2026-11-07, GT582): register the correlation-preserving cross-section shuffle; the independent random-walk null was too easy (0/220 against 35/440)',
    # tv_blend_v3_raw/agents/oh-wow-...-a529bc0a8d6f598e9.md lines 303, 335 and 377 (one run-on sentence there)
    'plan_377': '12OVR01|Plain-words page for each of 131 operators from OpSpec, \u226425 words\n12USE08|For a new AI, an activation card: 19 systems in 19 lines\n12BLD13|100 reference one-line answers with expected numbers as a corpus',
    'structures_59': 'Thirty rows of FINDINGS.md read in full, then the two strongest checked against their source files, which overturned both: 2 FINDING, 27 NOISE, 1 NOT-HERE, all recorded in `brain/structures/findings_verdicts.jsonl` (corrections appended, never rewritten). That is 7%, under the digest\'s own kill line (3 of 20).',
    'ledger_323_326': '- **H-TREND-1 was underpowered as sealed, far more than first written.** Corrected figures: at its book Sharpe 0.90\n  taken at face value, 7.6 forward years for 80% power (23% at 52 weeks); deflated for about 6 families, about 72\n  years (9% at 52 weeks). The first amendment said about 292 weeks and 27%, counting breadth twice; a second amendment\n  on the chain corrects it. The first amendment also attached a Wald SPRT that',
})

# added for the skill's fifth review: the reviewer's probe files, verbatim (skv2/p/cite1.md :1, cite2.md :3, cite3.md,
# cite4.md :1, rec/log.txt, rec/log2.txt, rec/r.json; clean1.md :3, :5, :7, :11; clean2.md :1-7, :11, :15, :19;
# sw/a1, a2, a4), with one control per fix (the 'r5_*' lines that are not from a probe file).
FIXTURES.update({
    'r5_cite1_1': 'All 57 of 57 wild tests passed (`rec/r.json`).',
    'r5_cite2_3': 'The independent null gave 0 of 220 (`wild/runs/2026-11-07/observatory_weekly_38_final.txt`:72).',
    'r5_cite3': 'The suite passed 57 of 57 (`rec/log.txt`).',
    'r5_cite4_1': 'The suite passed 57/57 (`rec/log2.txt`).',
    'r5_log': 'Run 4: the suite passed 57 of 57.\n',
    'r5_log2': 'Run 4: the suite passed 57/57.\n',
    'r5_json': '{"suite": "wild", "collected": 57, "passed": 57, "failed": 0, "note": "2 of 4 shards ran on the cloud box"}\n',
    'r5_bounds': 'The gate passed 0 of 440 verdicts (99% Wilson upper 1.5%).\n\n'
                 'The gate passed 0 of 440 verdicts (one-sided 95% Wilson upper 0.61%).\n\n'
                 'The gate passed 0 of 440 verdicts (Wilson 99% upper 1.5%).\n\n'
                 'The gate passed 0 of 440 verdicts (Clopper-Pearson upper 0.84%).\n\n'
                 'Of the screened symbols, 3 of 20 sit in the upper 10% of volume.\n\n'
                 '3 of 20 markets landed in the upper 10% by Sharpe.\n\n'
                 'The gate passed 0 of 440 verdicts (Wilson 99% upper 0.9%).\n\n'
                 'The gate passed 0 of 440 verdicts (upper 1.2%).\n\n'
                 'The gate passed 0 of 440 verdicts (Jeffreys upper 0.9%).\n\n'
                 'The gate passed 0 of 440 (99% Wilson upper 1.5%).\n\n'
                 'The audit used the Clopper-Pearson bound and 3 of 20 sit in the upper 10% of volume.',
    'r5_power': 'The test has 50% power at 52 weeks (two-sided); 2.0 years are needed for 80% power.\n\n'
                'The test has 50% power at 52 weeks (two-sided); 2.3 years are needed for 80% power.',
    'r5_exp': 'The scan found 12 of 300 symbols, and Max expects about 4 fills among 11 days.\n\n'
              'We ran 2 of 3 brokers. The algorithm predicts 5 among 20 bars.\n\n'
              'The screener flagged 12 of 300 symbols. Max expects about 4 trades among 11 days.\n\n'
              'The null passed 35 of 440 template verdicts, and luck predicts about 2 survivors among 11 templates.',
    'r5_date': 'Fees rose on 10/31 (3%).\n\nThe screen kept 3/10 (50%).',
    'r5_sw_a1': 'The surviving strategies are expected to keep a profit factor of 1.25.',
    'r5_sw_a2': 'Liquidity filter: 35 of 440 Binance symbols passed the volume floor.',
    'r5_sw_a4': '- Luck predicts 0.875 survivors of 11 templates (11 x 35/440 on the leaky first code; 1.25 was 11 x 25/220 alone).',
    'r5_sw_v1': '- Luck predicts 1.25 survivors of 11 templates, which is the 25/220 run alone.',
    'r5_sw_v2': '- Luck predicts 1.25 survivors of 11 templates; the 25/220 run alone gave it.',
    'r5_sw_ctl': '- Luck predicts 1.25 survivors among 11 templates.',
    'r5_sw_s13': '| metric | originally | now |\n|---|---|---|\n| expected lucky survivors | 0.875 | 1.25 |',
})

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
