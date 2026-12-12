"""Files every harness into C:/Autotrade/harnesses/<purpose>/<slug>.md. Originals are only read. Existing files are left alone.
Usage: file_harnesses.py        dry run, prints counts and writes plan.json
       file_harnesses.py go     writes the files
C:/Users/Max/Private is refused outright."""
import collections
import hashlib
import json
import os
import re
import sys

SK = "C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/c7eb6dbc-4888-4bd2-ac6d-b782306b930a/scratchpad/"
H = "C:/Autotrade/harnesses/"
P = "C:/SLOPprotocols/"
W = P + "ProtocolsforclaudeWORK/"
R = P + "Protocolsforrunning - Copy/"
CP = P + "Claudeprojects/"
LW = "C:/SLOPOG/filesformerging/Laptopwork/"
DOCS = LW + "WORKfromcrosspolinatinionnetwork/all_math_papers_and_documents/"
FEED = "C:/Autotrade/ideas/algo-lab-complete-v15/algo-lab/feed/"
Z = "C:/Autotrade/living_prompts/prompts_zip/"
OLD = "older-versions"

# (source, purpose, name, when). Judged by function: standing orders with no job of their own.
OWN = [
    (DOCS + "PROTOCOL_v1.0_orders_0-100_PASTE_THIS_WHOLE_into_any_AI.txt", "start", "AI Protocol Feed v1.0", "The full 101 orders, pasted whole at session start"),
    (W + "AI_ACTIVATION_PACKET.md", "start", "AI Activation Packet", "The method without any project state, for rigorous technical work"),
    (P + "RUNNING_PROTOCOLS.txt", "start", "Running Protocols", "The standing law of the math sessions, claim grades first"),
    (P + "ProtocolFavorites/HARNESS_COMPENDIUM (1).md", "start", "Harness Compendium", "Every harness of the math collaboration in one document, with how they layer"),
    (LW + "3/THE_PROTOCOLS.md", "stay-honest", "The Protocols", "Rules that earned their place, each with the moment it fired"),
    (W + "crucible_protocol.md", "audit", "Crucible", "Develop and stress-test any theory; loyal to what is true, never to the theory"),
    (W + "ACTIVATION_PROMPT_Current_Stack.md", "create", "Activation: Current Stack", "The short start text for the current multi-protocol stack"),
    (W + "Controlled_Fire_Prompts_for_Other_AIs.txt", "create", "Controlled Fire for Other AIs", "Ten stand-alone texts that put another AI under Controlled Fire"),
    (Z + "claude-code-prompt-keystone-v1.md", "stay-on-goal", "Keystone", "Decides how work is chosen, done and proven, whatever the work is"),
    (Z + "claude-code-prompt-apex-v1.md", "stay-on-goal", "Apex", "Raises the standard across cycles; loaded with Forge"),
    (Z + "claude-code-prompt-forge-v1.md", "stay-on-goal", "Forge", "The operating loop and its conflict rulings"),
    ("C:/Autotrade/claude_components/memory/never-hand-back-a-block.md", "stay-on-goal", "Never Hand Back a Block", "A blocked path means find the version of the work that is still possible"),
    ("C:/Autotrade/protocols/EVO_protocol_v0_1.md", "create", "EVO", "Evolution applied to creative work: variation, selection, inheritance"),
    ("C:/Autotrade/protocols/INSPIRATION_LIBRARY_v0_1.md", "create", "Inspiration Library", "Standing sources to draw from when making things"),
    # Add-on orders beyond order 100.
    (CP + "PROTOCOL_SOURCE_104-107_edit_here (1).txt", "harden", "Orders 104-107", "Add-on orders for the AI Protocol Feed"),
    (CP + "PROTOCOL_SOURCE_108-109_edit_here (1).txt", "harden", "Orders 108-109", "Add-on orders for the AI Protocol Feed"),
    (CP + "PROTOCOL_SOURCE_110_edit_here.txt", "harden", "Order 110", "Add-on order for the AI Protocol Feed"),
    (CP + "PROTOCOL_SOURCE_decoding_auditor_v2_edit_here.txt", "harden", "Decoding Auditor v2", "Add-on order: audit how text was decoded"),
    (CP + "PROTOCOL_SOURCE_filing_interleaved_edit_here (1).txt", "harden", "Filing Interleaved", "Add-on order: commit work as the reply is written"),
    (CP + "PROTOCOL_SOURCE_response_budget_edit_here.txt", "harden", "Response Budget Compact", "Add-on order: the pair manages one reply's finite resources"),
    # Carry a method or a mind into a new session.
    (W + "PACKET_LOADING_PROMPT_v2 2.md", "revive", "Packet Loading v2", "Wear this while another AI's State Packet loads"),
    (W + "STATE_PACKET_002_POST_PACKET_SYSTEM.md", "revive", "State Packet 002", "Recreates the operating posture after the packet system"),
    (W + "STATE_PACKET_RECURRENCE_ENGINE 2.md", "revive", "State Packet: Recurrence Engine", "Installs the Recurrence Engine and its status"),
    (FEED + "project/STARTER_PACK_FOR_OTHER_AIS 2.md", "revive", "Starter Pack for Other AIs", "The smallest load that transfers both method and position"),
    ("C:/SLOPOG/filesformerging/Phonelegacy/Ai physics rules/Multisystems5/SELF_REFLECTION_AND_GENERATIVE_ATTEMPT_PACKET_v1.md", "revive", "Self-Reflection Packet", "Installs the hardened stack until released"),
    ("C:/Autotrade/mindpack/packets/fable-tvscreener-001.md", "revive", "Reactivation: fable-tvscreener-001", "Brings back one saved instance's persona and lessons"),
    (DOCS + "MATH_STATE_PACKET_001.md", "revive", "Math State Packet 001", "State transfer for the order-plane-zeros program"),
    (FEED + "incoming/ACTIVATION_PACKET_ALGO_LAB_001.md", "revive", "Algo Lab Packet 001", "Recreates the algo-lab state and rules"),
    (FEED + "incoming/ACTIVATION_PACKET_ALGO_LAB_002.md", "revive", "Algo Lab Packet 002", "Adds to packet 001"),
    (FEED + "incoming/ACTIVATION_PACKET_ALGO_LAB_003.md", "revive", "Algo Lab Packet 003", "Tools that make cheating visible"),
    (FEED + "incoming/ACTIVATION_PACKET_ALGO_LAB_004.md", "revive", "Algo Lab Packet 004", "Gaps closed, odd specifications as data"),
    (FEED + "incoming/ACTIVATION_PACKET_ALGO_LAB_005.md", "revive", "Algo Lab Packet 005", "Unbuilt gifts and the code behind every card"),
    (Z + "2_earlier_prompts/claude-code-activation-packet-algo-lab-006.md", "revive", "Algo Lab Packet 006", "The last algo-lab packet"),
    # Standing orders of one project or person.
    ("C:/Users/Max/.claude/CLAUDE.md", "projects", "Essentials (Max)", "Max's global orders for every project"),
    ("C:/Autotrade/CLAUDE.md", "projects", "Autotrade", "The Autotrade root's orders"),
    ("C:/Autotrade/brain/CLAUDE.md", "projects", "Brain", "Map of the brain"),
    ("C:/Autotrade/brain/_me/charter.md", "projects", "Brain Charter", "What the brain is for"),
    ("C:/Autotrade/plans/RULES_CARD.md", "projects", "Rules Card", "The rules for plan work"),
    ("C:/Autotrade/PC_INSTANCE_BRIEF.md", "projects", "PC Instance Brief", "What a Claude Code instance on this PC needs"),
    ("C:/Autotrade/CLOUD_CLAUDE_PACK_2026-10-11.md", "projects", "Cloud Claude Pack", "What a cloud instance needs"),
    ("C:/Autotrade/plans/beyond_the_plan_2026-10-13/PC_FEED.md", "projects", "PC Feed", "Feed for the PC instances from the retiring cloud session"),
    ("C:/Autotrade/claude_components/memory/MEMORY.md", "projects", "Memory Index", "The old memory's one-line rules"),
    ("C:/Autotrade/ideas/algo-lab-complete-v15/algo-lab/CLAUDE.md", "projects", "Algo Lab", "The algo-lab project's orders"),
    (LW + "4/CLAUDE.md", "projects", "Shadow-Zero Corpus", "Cold-boot invariants for the corpus"),
]
for sub in "tv-blend tv-core tv-forge tv-forward tv-guard tv-harvest tv-lab tv-ledger tv-lens tv-screener tv-tests".split():
    OWN.append((f"C:/Autotrade/{sub}/CLAUDE.md", "projects", sub, f"The {sub} project's orders"))

# Older versions: distinct text, superseded. Name comes from the file.
OLDER = [
    W + "ACTIVATION_PROMPT_Multi_Protocol_Stack.md", W + "ACTIVATION_PROMPT_Stack_v2_Hardened.md", W + "MULTI_PROTOCOL_STACK_v1.md",
    W + "CONTROLLED_FIRE_Physics_Mathematics_Generative_Mode_v2.md", W + "PACKET_LOADING_PROMPT.md", W + "STATE_PACKET_RECURRENCE_ENGINE.md", W + "STATE_PACKET_001_CURRENT.md",
    FEED + "project/STARTER_PACK_FOR_OTHER_AIS.md", FEED + "project/COUNTERWEIGHT_PROTOCOL_PORTABLE.md", FEED + "project/ACTIVATION_PROMPT_Current_Stack.md", FEED + "project/CONTROLLED_FIRE_Physics_Mathematics_Generative_Mode_v2.1.md",
    "C:/Autotrade/ideas/ingested/MARKET_FIRE_v0_1-2.md", "C:/Autotrade/protocols/MARKET_FIRE_v0.1.md",
    CP + "DISCOVERY_STEERING_RULES.md", CP + "MATH_DISCOVERY_HARNESS (1).md", CP + "MATH_DISCOVERY_HARNESS (2)FINALFORRUNNING.md", CP + "PROTOCOL_SOURCE_decoding_auditor_edit_here (1).txt",
    P + "ProtocolFavorites/MATH_DISCOVERY_HARNESS.md", P + "ProtocolFavorites/CORPUS_TRIAGE_SPARK_v0_1.txt", P + "ProtocolFavorites/LOADOUT_CARD_v0_1.txt", P + "ProtocolFavorites/MATH_DISCOVERY_SPARK_v0_1 (1).txt",
    P + "Protocols1/KERNEL_PROTOCOL_v0.1.txt", P + "Protocols1/LOADOUT_CARD_v0_1.txt", P + "Protocols1/SPARK_PROTOCOL_v0.1.txt", P + "Protocols2/GOAL_DRIFT_DETECTOR (1).md", P + "AI_OPERATING_PROTOCOLS_3(#).txt",
    "C:/Autotrade/claude_components/memory/spark-protocol.md", "C:/Users/Max/.claude/memory-archive-2026-10-24/C--Autotrade/MEMORY.md",
    LW + "4/CORPUS_TRIAGE_HARNESS.md", LW + "4/MATH_DISCOVERY_HARNESS (1).md", LW + "4/PROTOCOL_SOURCE_110_edit_here.txt",
    LW + "WORKfromcrosspolinatinionnetwork/ZETA_PRIME_SHADOW_RESULT1 (4).txt", LW + "WORKfromcrosspolinatinionnetwork/ZETA_PRIME_SHADOW_RESULT1 (5).txt",
    "C:/SLOPOG/filesformerging/Mathphysicsprotocallsinprogress/Claudeprojects/MATH_DISCOVERY_HARNESS (1).md",
    "C:/SLOPOG/filesformerging/Mathphysicsprotocallsinprogress/Claudeprojects/MATH_DISCOVERY_HARNESS (2)FINALFORRUNNING.md",
    "C:/SLOPOG/filesformerging/Mathphysicsprotocallsinprogress/ProtocolFavorites/CORPUS_TRIAGE_SPARK_v0_1.txt",
    "C:/SLOPOG/filesformerging/Mathphysicsprotocallsinprogress/ProtocolFavorites/MATH_DISCOVERY_SPARK_v0_1 (1).txt",
    "C:/SLOPOG/filesformerging/Mathphysicsprotocallsinprogress/Protocols1/CORPUS_TRIAGE_HARNESS.md",
    "C:/SLOPOG/filesformerging/Mathphysicsprotocallsinprogress/Protocols1/KERNEL_PROTOCOL_v0.1.txt",
    "C:/SLOPOG/filesformerging/Mathphysicsprotocallsinprogress/Protocols1/MATH_DISCOVERY_HARNESS.md",
    "C:/SLOPOG/filesformerging/Mathphysicsprotocallsinprogress/Protocols1/SPARK_PROTOCOL_v0.1.txt",
]
for f in sorted(os.listdir(R)):
    if re.match(r"(BUNDLE)?AI_(OPERATING_PROTOCOLS|PROTOCOL_FEED)", f):
        OLDER.append(R + f)
for f in sorted(os.listdir(DOCS)):
    if re.match(r"PROTOCOL_SOURCE_\d", f):
        OLDER.append(DOCS + f)
for f in sorted(os.listdir(P)):
    if re.match(r"PROTOCOL_SOURCE_\d", f):
        OLDER.append(P + f)

# Things that read like jobs or instructions to a person instead: one job, finished once answered.
JOB_AGENT = re.compile(r"(worker|judge|dedup|grader|comparator|analyzer|synthesi[sz]er|orchestrator)\.md$", re.I)
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:api[_-]?key|secret|token|password)\b\s*[:=]\s*[\"'][A-Za-z0-9+/_=-]{20,}[\"']", re.I)
ROLE_NOUN = re.compile(r"(expert|engineer|specialist|architect|analyst|developer|researcher|scientist|pro|manager|writer|consultant|advisor|strategist|designer|lead|mentor|coach|administrator|admin|master|guru|gilfoyle)(-[a-z0-9]+)?\.md$", re.I)
PRIVATE = os.path.normcase(os.path.realpath("C:/Users/Max/Private"))


def norm(t):
    return hashlib.sha256(re.sub(r"\s+", " ", t).strip().encode("utf-8", "replace")).hexdigest()


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:70].strip("-") or "harness"


def one_line(s, n=120):
    s = re.sub(r"\s+", " ", re.sub(r"[#*_`>\[\]]", "", s)).strip()
    return s[:n].rsplit(" ", 1)[0] + "…" if len(s) > n else s


def strip_front(t):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", t, re.S)
    return (m.group(1), m.group(2)) if m else ("", t)


def describe(t):
    meta, body = strip_front(t)
    m = re.search(r"^description:\s*[\"'|>]*\s*(.+)$", meta, re.M)
    if m and len(m.group(1)) > 8:
        return one_line(m.group(1))
    for line in body.splitlines():
        line = line.strip()
        if len(line) > 25 and not line.startswith(("#", "<", "|", "=", "-", "`", "!", "[")):
            return one_line(line)
    return ""


def title_of(path):
    n = os.path.basename(path)
    n = re.sub(r"\.[A-Za-z]+$", "", n)
    n = re.sub(r"[_-]+", " ", n).strip()
    return n


def third_party_rows(fmt):
    rows = []
    for x in fmt:
        p = x["p"]
        if "SLOPGITREPOS" in p or "/.claude/plugins/" in p or "/.codex/" in p:
            repo = p.split("/")[2] if "SLOPGITREPOS" in p else "plugin"
            parts = p.split("/")
            base = os.path.basename(p).lower()
            if x["kind"] == "rulefile":
                who = parts[-2]
                if "scientific-agents-main" in p:
                    rows.append((p, "roles-science", title_of(who), None, repo))
                else:
                    rows.append((p, "outside-projects", f"{repo.split('_')[0]}: {title_of(who)}", None, repo))
            elif x["kind"] == "cursor":
                rows.append((p, "code-rules", title_of(p), None, repo))
            elif x["kind"] == "agent":
                # A role says who it is; a name that says what it does has one job, so it is a prompt.
                if "scientific-agents-main" in p or JOB_AGENT.search(base) or not ROLE_NOUN.search(base):
                    continue
                rows.append((p, "roles", title_of(p), None, repo))
        elif x["kind"] in {"agent", "style"}:
            rows.append((p, "roles", title_of(p), None, "this PC"))
    return rows


def main(go):
    fmt = json.load(open(SK + "fmt.json", encoding="utf-8"))
    seen, plan, skipped = {}, [], collections.Counter()
    missing, secrets = [], []
    used = set()
    # What is already filed counts as seen, so nothing is filed twice.
    for here, _, files in os.walk(H):
        for f in files:
            if f.lower().endswith(".md") and f != "README.md":
                # Filed files carry my header over the original's own, so strip both before comparing.
                seen[norm(strip_front(strip_front(open(os.path.join(here, f), encoding="utf-8", errors="replace").read())[1])[1])] = "existing"
                used.add(here.replace(os.sep, "/").rstrip("/") + "/" + f)
    rows = [(s, pu, n, w, "own") for s, pu, n, w in OWN]
    rows += [(s, OLD, f"{title_of(s)}", None, "own") for s in OLDER]
    rows += third_party_rows(fmt)
    for src, purpose, name, when, origin in rows:
        if os.path.normcase(os.path.realpath(src)).startswith(PRIVATE):
            raise SystemExit("refused: Private")
        try:
            t = open(src, encoding="utf-8", errors="replace").read()
        except OSError:
            missing.append(src)
            continue
        if SECRET.search(t):
            secrets.append(src)
            continue
        d = norm(strip_front(t)[1])  # a copy with only another header counts as the same text
        if d in seen:
            skipped["same text as a filed one"] += 1
            continue
        seen[d] = src
        s = slug(name)
        path = f"{H}{purpose}/{s}.md"
        i = 2
        while path in used:
            path = f"{H}{purpose}/{s}-{i}.md"
            i += 1
        used.add(path)
        when = when or describe(t)
        plan.append({"src": src, "dst": path, "purpose": purpose, "name": name, "when": when, "n": len(t), "origin": origin})
        if go:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            head = f"---\nname: {name}\npurpose: {purpose}\nwhen: {when}\nsource: {src}\n---\n"
            with open(path, "w", encoding="utf-8", newline="") as o:
                o.write(head + t)
    json.dump({"plan": plan, "missing": missing, "secrets": secrets}, open(SK + "plan.json", "w", encoding="utf-8"), indent=0, ensure_ascii=False)
    c = collections.Counter(x["purpose"] for x in plan)
    print("filed" if go else "would file", len(plan), "of", len(rows), "rows", dict(skipped))
    for k, v in c.most_common():
        print(v, k, sum(x["n"] for x in plan if x["purpose"] == k) // 1024, "KB")
    print("missing", len(missing), missing[:40])
    print("held back for a possible secret", len(secrets), secrets[:20])
    print("own files that matched nothing new:", [r[0] for r in rows if r[4] == "own" and r[0] not in {x["src"] for x in plan} and r[0] not in missing and r[0] not in secrets][:30])


main(len(sys.argv) > 1 and sys.argv[1] == "go")
