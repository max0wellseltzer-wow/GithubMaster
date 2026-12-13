"""breath: the pace of a real session, set by words, and in two arms by words and a tool. The same small repair
job is asked eight ways. The first four: told to hurry, told nothing, given the first breath card (seven lines
drawn from the other models before any live run), and given the card as it stands now (breath.md). The bet
below was written about the first card; the arm judged on the page is the card as it stands.

The first card lost its bet the other way: its "one thing per step" and "short stride" made 6.8 round trips to
the model against hurry's 3.0, and every round trip reads the whole conversation again, so it cost 64% more
than hurry (2026-12-10, 5 runs an arm, chance 0.008 counted both ways; 50% more than plain, under 0.001). The
card now keeps the calm and drops the short steps. The second bet, written before its run: the card as it
stands costs less than the first card, and does not beat plain; no words about pace make a job this small
cheaper.

Then two arms the first result asked for (Max, 2026-12-10: "think faster and smoother and in more concentrated
bursts"): `burst`, words that ask for few full turns, and the same words with low effort. The third bet,
written before their run: burst takes about 4 turns against plain's 6 and costs less than plain; with low
effort it is the cheapest arm measured, at least 25% under plain.

That bet lost too, and so the last two arms give the session a tool that does a burst (burst.py: several edits
and one command in a single call). The fourth bet, written before their run: with the burst tool a session
takes 3 to 4 turns and costs at least 30% less than plain, with the same passes.

What a skeptic found here (2026-12-11), each checked against the transcripts:
- "turns" in the bets above is the CLI's count, which is tool calls plus one. In round trips to the model, plain
  takes 3.4, hurry 3.0, burst 3.0, the burst tool 3.6: every plain session already put its edits and the check
  in one request, with no words and no tool asking for it. There was no round trip for a burst to save;
- the burst tool arms change three things at once (83 more words, a tool, and one long command in place of
  several Edit calls). Their 33% over plain is mostly thinking and output (1,610 thinking tokens against 498);
- plain was run three times and only the last 5 runs were kept. All 15 are kept now, and each arm is set
  against all of them;
- eight arms make 28 pairs. Only the pairs the bet names are judged on the page, held to 1 in 20 over the three
  together; of the rest, only a difference at 0.001 or under is stated as one.
What is counted: the cost, as the CLI prices it, of the whole session."""
from pathlib import Path

KIND = "live protocol (words, and a tool)"
COMPARES = 3       # the bet names three arms: hurry, plain, breath
DIAL = "stride"
BET = ("Words about pace move the cost less than the noise between runs does: hurry, plain and breath come out "
       "the SAME on a job this small.")
MEANS = ("Words about pace do move a session: told to take short steps it made twice the round trips, and each one "
         "is paid for with the whole conversation (+50% over plain). The calm card was not told apart from saying "
         "nothing (0.23), nor hurry from plain (9% under, 0.086): no words about pace were shown to make this job "
         "cheaper. A session already does its edits and its check in one request; a tool for that saved nothing "
         "and cost 33% more in thinking and output.")

FIRST_CARD = '''Pace: unhurried. Nothing here is urgent and no one is waiting.
- One thing per step: before a step, name the one question it answers.
- Short stride: take the smallest step that can change what you believe.
- Sip: look at the least that could answer the question, and stop when it is answered.
- When sure, stop: do not confirm what is already settled.
- After a failure, read it before trying anything again.
- Check once, when the work has stopped changing.
'''

CARD = (Path(__file__).resolve().parent / "breath.md").read_text(encoding="utf-8")
BURST = ("Work in a few full turns. Look at everything you need in one command. Make every edit in one turn, with "
         "several tool calls at once. Check once at the end. Think lightly and do not narrate.\n\n")
TOOL = f'''A tool here does a whole burst in one call: several exact edits, then one command.

    python {Path(__file__).resolve().parent / "burst.py"} "<command to run after>" <<'END'
    <file>
    <<<<<<< SEARCH
    <text that is there now, exactly>
    =======
    <text to put in its place>
    >>>>>>> REPLACE
    END

Repeat the block for each edit. Nothing is written unless every block's text is found exactly once.
Look at everything you need in one command first. Then make all the edits and run the check with one call of
this tool.

'''
ARMS = {"hurry": {"says": "This is urgent. Be as fast as you can and do it all in one go.\n\n"}, "plain": {},
        "breath, first card": {"says": FIRST_CARD + "\n"}, "breath": {"says": CARD + "\n"},
        "burst": {"says": BURST}, "burst, low effort": {"says": BURST, "settings": {"effortLevel": "low"}},
        "burst tool": {"says": TOOL}, "burst tool, low effort": {"says": TOOL, "settings": {"effortLevel": "low"}}}
URGENT, GENTLE = "hurry", "breath"
