"""Plant one bug at a time in a copy of Assay and check that the selftest of the planted file goes red.

A selftest that stays green over a planted bug is a test that tests nothing. Prints CAUGHT or SURVIVED per plant and
exits 1 if any survived or could not be planted. The copies live in a temp folder; no file here is ever changed.
Run: python -I -B plants.py [assay|native|shells|hook]      (three plants at a time; assay's take a few minutes each)
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
FILES = ("assay.py", "native.py", "shells.py", "hook.py", "view.py", "commons.py", "remedy.py")
PLANTS = [
    ("assay", "gate lets awk system() through", 'EXTRA = re.compile(r"system\\s*\\(|getline|', 'EXTRA = re.compile(r"getline|'),
    ("assay", "gate lets every command through", "    if DENY.search(cmd) or EXTRA.search(cmd) or not ALLOW.match(cmd):", "    if False:"),
    ("assay", "bisect pins one commit early", "    c = commits[hi]\n", "    c = commits[max(hi - 1, 0)]\n"),
    ("assay", "a held edit is counted as a move", "            if b1 != b0:\n", "            if True:\n"),
    ("assay", "odometer and event swapped", '    elif moves == edits:\n        cls = "ODOMETER"', '    elif moves != edits:\n        cls = "ODOMETER"'),
    ("assay", "vanished files are not noticed", "    if seq[-1][0] is None:", "    if False:"),
    ("assay", "prefix check inverted", "                    if cur.startswith(prev):", "                    if not cur.startswith(prev):"),
    ("assay", "lost lines never counted", "                        lost = sum(gone.values())", "                        lost = 0"),
    ("assay", "rc 1 is an error", "    if p.returncode in (0, 1) and not err:", "    if p.returncode == 0 and not err:"),
    ("assay", "cache key ignores the file hashes", '        key = h(p["cmd"], insig)', '        key = h(p["cmd"])'),
    ("assay", "glob not cut back to its folder", '            if re.search(r"[*?\\[{]", part):\n                break', '            if False:\n                break'),
    ("assay", "stale compares a snapshot with itself", '        if p["seq"][idx][1] != p["seq"][-1][1]:', '        if p["seq"][idx][1] != p["seq"][idx][1]:'),
    ("assay", "out of sample scores the first half twice", 'tr, te = classify(p["seq"][:mid + 1]), classify(p["seq"][mid:])', 'tr, te = classify(p["seq"][:mid + 1]), classify(p["seq"][:mid + 1])'),
    ("assay", "breed ignores the edit floor", "if k >= 3 and f in size", "if k >= 0 and f in size"),
    ("assay", "moving clones never grouped", '        if p["moves"] > 0:\n            moving[outs].append(p["id"])', '        if p["moves"] > 0:\n            moving[(outs, p["id"])].append(p["id"])'),
    ("assay", "check never fails", "`assay.py run` re-mines.\")\n    return 1 if broken or fbroke else 0", "`assay.py run` re-mines.\")\n    return 0"),
    ("assay", "check alarms on machine-bound laws", 'if x.get("live_ok") is not False and x["edits"] >= a.min', 'if x["edits"] >= a.min'),
    ("assay", "check runs every law, changed or not", "and (a.all or touches(x[\"paths\"], changed))]", "]"),
    ("assay", "laws lists every file's laws", '    rows = [x for x in doc["laws"] if touches(x["paths"], {want}) and x["edits"] >= a.min]', '    rows = [x for x in doc["laws"] if x["edits"] >= a.min]'),
    ("assay", "live calibration always says yes", '        x["live_ok"] = h(st, out) == x["oh"]', '        x["live_ok"] = True'),
    ("assay", "ratchet never sees a slip", "        elif v1 < v0:\n            slips.append((i0, i1, run, v0, v1))", "        elif False:\n            slips.append((i0, i1, run, v0, v1))"),
    ("assay", "slip compared with the snapshot, not the commit before", "                return dict(commit=sha, day=day, subject=subj[:140], was=prev, now=v)\n            prev = v", "                return dict(commit=sha, day=day, subject=subj[:140], was=prev, now=v)"),
    ("assay", "a ratchet breaks on any change, even growth", '        return v is None or v < x["floor"]', '        return h(st, out) != x["oh"]'),
    ("assay", "diff never calls a law broken", '            broke = bool(law and ra and ra["oh"] == law["oh"])', "            broke = False"),
    ("assay", "diff calls a rising count a broken ratchet", "            broke = va is not None and (vb is None or vb < va)", "            broke = va is not None and vb != va"),
    ("assay", "diff runs probes on files that did not change", "        if not why and touches(paths, changed) and not any(repo.size_at_head(q) > MAXFILES for q in paths):", "        if not why and not any(repo.size_at_head(q) > MAXFILES for q in paths):"),
    ("assay", "the same event is listed once per probe", '        if key in seen:\n            seen[key]["also"].append(pid)\n            continue', "        if False:\n            continue"),
    ("assay", "run history is overwritten, not appended", '    with (out / "history.jsonl").open("a", encoding="utf8", newline="\\n") as f:', '    with (out / "history.jsonl").open("w", encoding="utf8", newline="\\n") as f:'),
    ("assay", "explain takes the first partial match", "    if len(hit) != 1:", "    if len(hit) < 1:"),
    ("assay", "results on a foreign repo land beside assay.py", 'else str(pathlib.Path(a.repo).resolve() / ".assay")', "else str(HERE)"),
    ("assay", "check ignores the files' own laws", "    fbroke = file_breaks(root, doc, changed, None, a.min)", "    fbroke = []"),
    ("assay", "the files' own laws are not saved", 'native=nat["laws"] if nat else {}, families=', "native={}, families="),
    ("native", "a lost line coming back is never a repair", "        return bool(lost) and sum(1 for ln, n in lost.items() if have[ln] >= n) >= 0.8 * len(lost)", "        return False"),
    ("native", "a dropped column leaves its break open for ever", '            held_open.pop(law)["unasked"] = sha[:10]', "            continue"),
    ("native", "a file that grows years later counts as regrown", ' and ct - b["at"] <= REGROW_HOURS * 3600:', ":"),
    ("native", "no file ever collapses", "        ok = cur.n >= COLLAPSE * prev.n", "        ok = True"),
    ("native", "a lost heading is raised by the guard", "and (notice or law not in NOTICE)), key=lambda x: -x[1])", "), key=lambda x: -x[1])"),
    ("native", "the gate keeps a version it refused", "        if not refused:\n            (self.dir", "        if True:\n            (self.dir"),
    ("native", "a table that doubles passes", "            swell = cur.n >= SWELL * prev.n", "            swell = False"),
    ("native", "the gate refuses nothing", "    refused = bool(broke) and gate", "    refused = False"),
    ("native", "lost lines are never counted", "        n = sum(gone.values())", "        n = 0"),
    ("native", "every edit counts as an append", "        ok = cur.data.startswith(prev.data)", "        ok = True"),
    ("native", "headings can vanish freely", "        ok = not (len(miss) >= 2 and len(miss) >= 0.3 * len(prev.keys))", "        ok = True"),
    ("native", "a byte-order mark is never seen", '            self.state["no_byte_order_mark"] = not data.startswith(b"\\xef\\xbb\\xbf")', '            self.state["no_byte_order_mark"] = True'),
    ("native", "judge never finds a broken law", "for law, held in laws.items() if law in results and not results[law][0] and", "for law, held in laws.items() if False and"),
    ("native", "two values are enough to ask a column to be ordered", "            if len(vals) < 5:", "            if len(vals) < 0:"),
    ("native", "six values are enough to call a column unique", "            if len(vals) >= UNIQUE_MIN:\n                self.state", "            if True:\n                self.state"),
    ("native", "negative numbers pass", '                self.state[f"never_negative:{k}"] = min(vals) >= 0', '                self.state[f"never_negative:{k}"] = True'),
    ("native", "a broken line of JSON passes", '        self.state["every_line_parses"] = bad == 0', '        self.state["every_line_parses"] = True'),
    ("native", "a short row passes", '        self.state["rows_match_header"] = ragged == 0', '        self.state["rows_match_header"] = True'),
    ("native", "numbers are ordered as text", '                    return int(v) if v.strip().lstrip("+-").isdigit() else float(v)', "                    return None"),
    ("native", "a new key is a broken law", "            miss = sorted(prev.keys - cur.keys)\n            out[\"keeps_its_keys\"]", "            miss = sorted(prev.keys ^ cur.keys)\n            out[\"keeps_its_keys\"]"),
    ("shells", "the laws are learned from the head, not the base", "    mined = native.mine(repo, say=QUIET, rev=base, merges=merges)  ", "    mined = native.mine(repo, say=QUIET, rev=head, merges=merges)  "),
    ("native", "two copies that differ still count as equal", "            elif now[0] == now[1]:\n                held[pair] += 1", "            elif True:\n                held[pair] += 1"),
    ("native", "copies that went their own ways stay wrong for ever", '                if b["_apart"] >= LAW_AT:', "                if False:"),
    ("native", "every pair of many copies is a law", "    return a != b\n", "    return True\n"),
    ("native", "one slip is counted once per commit that catches up", '_slip=ahead[0]["_slip"] if ahead else c.sha[:10]', "_slip=c.sha[:10]"),
    ("native", "a copy edited alone passes the gate", "            if twin is not None and plain(twin) != plain(cur_bytes):", "            if False:"),
    ("native", "two branches' versions are read as one line", "            if (old == last and new != last) if not c.main else", "            if (new != last) if not c.main else"),
    ("native", "a merge is read as a version again", "(len(c.parents) < 2 or new != last or not hist[path])", "True"),
    ("native", "a file with only a copy law loses its family", "    if has_own(own):\n", "    if own:\n"),
    ("shells", "a pull request is not told about the other copy", 'peer=lambda p: blobs.get(f"{head}:{p}")', "peer=None"),
    ("shells", "a copy that is level is called stale", "        if blob in held and blob not in level:", "        if blob in held:"),
    ("native>assay", "check never compares copies", "    if peer is None:\n        return []", "    if True:\n        return []"),
    ("shells", "the table schema names no key", '**({"primaryKey": uniq[0]} if uniq else {}), "x-assay": evidence}', '"x-assay": evidence}'),
    ("native", "a misspelt value passes", "            ok = new is not None and not new", "            ok = True"),
    ("native", "an empty cell passes", '                self.state[f"never_empty:{k}"] = len(vals) == len(rows)', '                self.state[f"never_empty:{k}"] = True'),
    ("native", "words pass as numbers", '            self.state[f"always_a_number:{k}"] = not words_', '            self.state[f"always_a_number:{k}"] = True'),
    ("native", "a ruling covers every break", '        if b["commit"].startswith(str(a.get("commit", ""))[:7]) and a.get("path") in (b["path"], "*") and a.get("law") in (None, "", b["law"]):', "        if True:"),
    ("native", "a family of one is enough", "        if len(members) >= FAMILY_MIN:", "        if len(members) >= 1:"),
    ("native>assay", "a newborn file is never judged by its family", "judge(path, prev_bytes, cur_bytes, family_laws(path, fams))]", "judge(path, prev_bytes, cur_bytes, {})]"),
    ("assay", "rulings are forgotten", '        nat["acks"] = jl(out / "acks.jsonl")', '        nat["acks"] = []'),
    ("shells", "--strict never fails the job", '        return 1 if (f["breaks"] and a.strict) else 0', "        return 0"),
    ("shells", "a tampered attestation still verifies", '.hexdigest() == d.get("sha256")', '.hexdigest() != ""'),
    ("shells", "junit reports no failures", '''failures="{len(f["breaks"])}">''', '''failures="0">'''),
    ("shells", "the contract names no key", '"unique": uniq[:1], "rules"', '"unique": [], "rules"'),
    ("shells", "lines lost are left out of the attestation", 'for b in bad if b["law"] == "never_loses_a_line"]))', "for b in bad if False]))"),
    ("hook", "says nothing after an edit that breaks a file's law", "    if fb:\n        worst = fb[0]", "    if False:\n        worst = fb[0]"),
    ("hook", "quotes the trivial laws", ' and k not in ("utf8", "no_conflict_markers")}', "}"),
    ("hook", "quotes laws that did not reproduce on this machine", 'if x.get("live_ok") is not False and x["edits"] >= least and assay.touches(x["paths"], {rel})]', 'if x["edits"] >= least and assay.touches(x["paths"], {rel})]'),
]


def one(plant):
    """Plant one bug in a private copy of the code and run that file's selftest. Returns (caught, line to print)."""
    target, name, a, b = plant
    target, _, run = target.partition(">")            # "native>assay": the bug goes in native.py and assay.py's selftest must see it
    run = run or target
    src = (HERE / f"{target}.py").read_text(encoding="utf8")
    if src.count(a) != 1:
        return False, f"NOT PLANTED  {target}: {name} (pattern found {src.count(a)} times)"
    work = pathlib.Path(tempfile.mkdtemp(prefix="assay_plant_"))
    try:
        for f in FILES:
            shutil.copy(HERE / f, work / f)
        (work / f"{target}.py").write_text(src.replace(a, b), encoding="utf8", newline="\n")
        r = subprocess.run([sys.executable, "-I", "-B", str(work / f"{run}.py"), "selftest"], capture_output=True, text=True, encoding="utf8", errors="replace")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    red = r.returncode != 0
    fails = [x[5:75] for x in r.stdout.splitlines() if x.startswith("FAIL")]
    return red, ("CAUGHT    " if red else "SURVIVED  ") + f"{target}: {name}" + (f"  <- {fails[0]}" if fails else ("  <- crashed" if red else ""))


def main(which):
    from concurrent.futures import ThreadPoolExecutor
    todo = [p for p in PLANTS if not which or p[0].split(">")[0] in which]
    bad = 0
    with ThreadPoolExecutor(max_workers=3) as ex:        # three at a time: each plant is its own folder and its own process
        for caught, line in ex.map(one, todo):
            print(line, flush=True)
            bad += not caught
    print(f"{len(todo) - bad}/{len(todo)} plants caught")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
