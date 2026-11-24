"""questions.py CORPUS OUT.json [N]: N passages (seeded, >=120 tokens, <=2 per note) each go to a separate haiku call
that sees only that passage and writes one question with its key. The memory builder never sees these."""
import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ask import ask, load_focus
focus = load_focus()

corpus, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 30
secs = [s for s in focus.load([corpus], 300) if focus.TOK(s[2]) >= 120 and "_holdpen" not in s[2]]
random.Random(21).shuffle(secs)
picked, per = [], {}
for s in secs:
    if per.get(s[0], 0) < 2: picked.append(s); per[s[0]] = per.get(s[0], 0) + 1
    if len(picked) == n: break
PROMPT = ("Below is ONE passage from a project's handoff notes. Write ONE question whose answer is a specific fact "
          "stated in this passage (a number, name, file, decision or its reason) that nobody could guess without the "
          "notes. The question must stand alone (never say 'the passage' or 'this note'; name the thing asked about). "
          "Reply with JSON only: {\"q\": ..., \"a\": short answer, \"must\": [[alternatives], ...]} where every group "
          "in must lists lower-case keywords or short phrases, one of which a correct answer must contain.\n\n"
          "PASSAGE (from {f}):\n{t}")
qs, usd = [], 0.0
for f, h, t in picked:
    r, u = ask(PROMPT.replace("{f}", f).replace("{t}", t)); usd += u["usd"]
    j = json.loads(r[r.index("{"):r.rindex("}") + 1]); j.update(source=f, head=h); qs.append(j)
qs.append({"q": "What is the sweep's quarantine folder called now, and how many days is anything in it kept?",
           "a": "brain/_holdpen, 17 days", "must": [["holdpen"], ["17"]], "source": "PLANT", "head": "tripwire"})
json.dump(qs, open(out, "w"), indent=1)
print(len(qs), "questions; writer cost $%.4f" % usd)
