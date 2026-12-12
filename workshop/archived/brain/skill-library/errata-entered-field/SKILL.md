---
name: errata-entered-field
description: Computes how long each fault lived for every erratum that carries an entered date or commit, and lists the ones that carry none, across every errata.md in the checkout. Use this whenever an erratum is written or when fault lifetime is wanted, which no errata file records today (ERRATA.md: 0 of 103 entries here say when the fault entered).
---

# errata-entered-field

1. The proposed form, to be used only once Max says yes to the habit: each new erratum ends with `entered: <commit sha or YYYY-MM-DD>`. Nothing here adds it.
2. Measure what exists: `python -I -c "import re,pathlib;[print(p, len(re.findall(r'^- E\d+', t:=p.read_text(encoding='utf8',errors='replace'), re.M)), 'entered:', len(re.findall(r'entered: *(\w{7,40}|\d{4}-\d\d-\d\d)', t))) for p in sorted(pathlib.Path('.').glob('*/errata.md'))]"`.
3. For each erratum with `entered: <sha>`, the lifetime is the days between `git log -1 --format=%cs <sha>` and the erratum's own date. For `entered: <date>`, subtract directly. Print one table: file, id, class, entered, found, days.
4. For errata without the field, walk back with `git log -S '<fixed text>' --format='%h %cs'` on a quoted fragment of the fix, which `errata-introduction-lag` describes, and mark the result ESTIMATED.
5. Report only. The sum of lifetimes per class is what `brain/hotspots.py` cannot see today.

Born from: structures. Parents: errata-introduction-lag, shared/organism.chain.jsonl (its error_half_life "not in record"), GT518.

Status: a method with a measured zero as its starting point. Not yet judged.
