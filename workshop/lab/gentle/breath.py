"""breath: the pace of a real session, set by words alone. The same small repair job is asked four ways: told to
hurry, told nothing, given the first breath card (seven lines drawn from the other models before any live run),
and given the card as it stands now (breath.md).

The first card lost its bet the other way: its "one thing per step" and "short stride" made 9.6 turns of a
6-turn job, and every turn reads the whole conversation again, so it cost 64% more than hurry (2026-12-10, 5
runs an arm, chance 0.004). The card now keeps the calm and drops the short steps. The second bet, written
before its run: the card as it stands costs less than the first card, and does not beat plain; no words about
pace make a job this small cheaper. What is counted: the list price of the whole session."""
from pathlib import Path

KIND = "live protocol (words)"
DIAL = "stride"
BET = ("Words about pace move the cost less than the noise between runs does: hurry, plain and breath come out "
       "the SAME on a job this small.")
MEANS = ("Words about pace do move a session: told to take short steps it takes more of them, and each step is "
         "paid for with the whole conversation. Calm is free; many small steps are not.")

FIRST_CARD = '''Pace: unhurried. Nothing here is urgent and no one is waiting.
- One thing per step: before a step, name the one question it answers.
- Short stride: take the smallest step that can change what you believe.
- Sip: look at the least that could answer the question, and stop when it is answered.
- When sure, stop: do not confirm what is already settled.
- After a failure, read it before trying anything again.
- Check once, when the work has stopped changing.
'''

CARD = (Path(__file__).resolve().parent / "breath.md").read_text(encoding="utf-8")
ARMS = {"hurry": {"says": "This is urgent. Be as fast as you can and do it all in one go.\n\n"}, "plain": {},
        "breath, first card": {"says": FIRST_CARD + "\n"}, "breath": {"says": CARD + "\n"}}
URGENT, GENTLE = "hurry", "breath"
