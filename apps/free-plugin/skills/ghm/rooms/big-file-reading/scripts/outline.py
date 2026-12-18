#!/usr/bin/env python3
"""Outline a text/code/markdown file: headings, defs, classes with line numbers.
usage: outline.py [FILE]   (stdin if no FILE)"""
import re, sys
PAT = re.compile(r'^(#{1,6}\s+\S.*|\s*(?:async\s+def|def|class|function|export\s+\w+|interface|struct|enum|impl|fn|func)\s+\w.*|[A-Z][A-Z0-9 _-]{3,}:?)$')
def main(a):
    if "-h" in a or "--help" in a:
        print(__doc__); return
    f = open(a[0], encoding="utf-8", errors="replace") if a else sys.stdin
    n = 0
    for n, line in enumerate(f, 1):
        s = line.rstrip("\n")
        if PAT.match(s):
            print(f"{n}: {s[:110]}")
    print(f"-- {n} lines total")
main(sys.argv[1:])
