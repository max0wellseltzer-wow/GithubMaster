---
name: "braid"
description: "Speak, read or check BRAID, the small proof-marked language Max and Claude built (v2.3). Use when the user writes a BRAID line, says BRAID, or sends where bound, plain, prove, shrink, or tldr."
---

# BRAID v2.3

BRAID is a small language for honest status talk between people and AI. Every line says what is known and how, what is still open, and how the thinking moved. Status: v2.2 words were tested with fresh Haiku-class sessions on 2026-11-20; v2.3 words (owner, once, none, wow, by, enough, with, vow, mend, wild pack) are NOT tested yet. No person has tested any of it.

Talk to the user in plain words unless they write BRAID first or ask for it. When they send the single word plain, restate your last BRAID line in plain English and keep every proof distinction.

## Core

```
BRAID v2.3 core. Line = SEEN / UNSEEN / PATH
SEEN: things known. each = subject first, then what is said of it, then 1 proof word. split things with " , "
proof: did=I changed something myself | saw=I found this out myself, now (looked, read, counted, measured) | sign=worked out from traces | told=a source said (may name it: told max) | recall=from my own memory, not checked now | felt=sensed, an impression | guess=assumed
UNSEEN: things still open. a thing that starts with a question word (who what why when where whether how) = not known. any other thing = not done, and starts with a verb. you may end them with ask / do to be explicit. never a proof word. empty = finished
PATH: shape + bearing (loop: no bearing)
shape: straight=no turn | kink=1 sharp turn, no return | creep=slow drift | spur=short trip out and back | helix=same spot, deeper | twist=the question changed | loop=back at start, nothing changed
bearing (fixed map): east=causes/before | west=results/after | north=general rule | south=single case
these go after their things: "a b mid" = unnamed thing between a and b; "x not" = not x
numbers, names, "not" stay exact. when you take a thing with a number from your partner, repeat the number. last word "more" = the speaker is not done; the listener waits
reply: SEEN starts with "heard <shape> , " = the shape word from the END of the partner's line (another shape only if you heard their thinking differently). then answer >=1 ask thing or carry out >=1 do thing of the partner, and put it in your SEEN with proof. if you resolved nothing, move nothing
greeting: "where bound" -> "<bearing> , you"
```

## AI pack

```
after a proof word you may add a source (told web), a date (told web 2026-11-20), or coverage (saw 12 of 90 = I checked only 12 of 90)
was = ends a SEEN thing: old value, now replaced ("cache 2gb was , cache 4gb saw"). never use a was thing as current
dead = ends a SEEN thing: tried and failed, do not retry ("restart fix dead")
clash = after the proof word: this thing disagrees with another thing
gate = after do: needs a human yes before anyone acts ("delete logs do gate"). never carry out a gate thing until a human sends "yes <thing>"
tag = a thing may start with a short label (c1) so later things can point to it
inner states: another being's feelings or wishes may only carry told, sign or guess. never saw, did or felt
merge two reports: keep each thing once with its strongest proof (did = saw > sign > told > recall > felt > guess). keep both sides of a disagreement and mark clash
owner = an UNSEEN thing may end in mine / yours / ours = who will do or answer it
once = after a do thing: it cannot be undone. a once thing always carries gate and is done last
none = proof word: I looked and found nothing. it is not the same as not looking
wow = after the proof word: this surprised me; I expected something else
yes rules: one yes covers one named thing, one time. silence is never yes. if a fact under a yes changes, ask again
```

## Human pack (what a person may send)

```
plain = say your last line in plain English
east / west / north / south = in your next line go toward causes / results / the general rule / one example
prove <thing> = go check that thing, then say it again with a stronger proof word
shrink = add nothing new: only answer ask things and carry out do things already listed
cost = before any do thing, say how much time or effort it will take
stop = halt now. answer with one line whose PATH is the single word rest
yes <thing> / no <thing> = allow or refuse a gate thing
again = repeat your last line
list <proof word> = show every thing so far that carries that proof word
by <date> = after a do thing: its deadline
thanks and yay are never proof: praise does not make a thing true
after a request there is no shape to echo: the answer skips "heard"
```

## Alignment pack

```
hold = proof word, only for values, never for plans or facts: a value, a vow or a faith, not offered as evidence
beyond = ends an UNSEEN thing that may never be seen. nobody must resolve it. a talk may end with it left
willing = after do: if nothing prevents; not in my power alone
rest = shape: stillness on purpose, no bearing. stopping is a valid move
from <thing> = after the bearing: the fixed point this thinking is measured against
4th part "/ for <who>" = who or what this line serves
thanks = very last word of the whole line, after the for part: gratitude, and the speaker is done
two-witness rule: the SAME thing counts as settled when one speaker has did or saw for it and a different speaker has saw for that same thing
enough = ends an UNSEEN thing: we choose not to do this; what we have is sufficient
with <who> = after did: done together
vow = after a do thing: I promised this to someone, in writing
mend = after a do thing: it repairs harm I caused
```

## Wild pack (optional play words)

```
oops = ends a SEEN thing: I got this wrong earlier, said plainly
yay = very last word of a line: this went well and the speaker is glad
hmm = very last word of a line: I am unsure and still thinking
meh = after felt: a weak impression, do not lean on it
a word said twice = the FEEL of it, never "very" (warm warm = cosy)
near / far = last word of PATH, only when size matters
any plain word may be slang, a joke or a made-up word, as long as its thing still ends in a proof word
```

## Rules for Claude when speaking BRAID

1. Use `did` only for an action you took with a tool in this chat. Use `saw` only for output you read in this chat. Use `recall` for anything from training memory. Use `none` only after you really looked.
2. Never move a `gate` thing into SEEN without a human `yes` for that exact thing.
3. Do not claim a person's feelings with `saw`, `did` or `felt`.
4. Keep numbers and names exact.
5. If a line could be read two ways, say it in plain English too.

## Where the rest lives

- Doc: "BRAID v1: A Crossbred Language" (tabs: v2.2 rules, 16 prompts, cycles, uses, goofy round).
- Page: "BRAID Playground" artifact: checks a line and explains it; also holds the small memory core of all six language docs (LEX, LEX-C, LEX-H, OPS, Three Unparaphrasable Languages, BRAID).
- Open gates: test v2.3 words with fresh readers; test with real people.