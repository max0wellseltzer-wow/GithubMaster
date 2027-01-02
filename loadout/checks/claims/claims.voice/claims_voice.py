"""claims.voice (proof of voice): "I generated `notice.wav`" is not done until the file holds sound, and about as
much of it as its words need.

    Stop, SubagentStop and PreToolUse (SubagentHandback) hook:  python -S -B .claude/hooks/claims_voice.py
    python claims_voice.py FILE.wav [--text WORDS | --text-file F]     exit 0 delivered, 1 not, 2 not judged
    python claims_voice.py --selftest

claims.files asks whether a named file exists; made.audio asks whether a WAV holds sound. Neither sees a reading that
stopped part way. With the words, this one does: more than FAST words for each second of speaking means words are
missing; fewer than SLOW (after a GRACE) means the voice repeated itself or ran on. A text cut to half its length or
more passes (a synthetic voice at 240 words a minute already says 5.6 a second), and a text under FEW words is not
judged for speed. The hook takes the words from a file beside the WAV with the same name and .txt; without one it
judges the sound only. It speaks once, and only of a backticked .wav path the last reply says it made. A WAV over BIG
bytes is not opened at a stop.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for near in (HERE, HERE.parent / "claims.files", HERE.parents[1] / "made" / "made.audio", next((p / "kits" for p in HERE.parents if p.name == "loadout"), HERE)):
    sys.path.insert(0, str(near))
import hookkit as kit  # noqa: E402
import made_audio  # noqa: E402
from claims_files import last_text  # noqa: E402

FAST, SLOW, GRACE, FEW, BIG = 7.0, 0.8, 3.0, 8, 6_000_000
CLAIM = re.compile(r"\b(?:created|generated|saved|wrote|made|recorded|rendered|synthesi[sz]ed|narrated|spoke|produced|exported)\b"
                   r"[^`\n]{0,60}`([^`\n]+\.wav)`", re.I)
NOT = re.compile(r"\b(?:not|never|could|cannot|failed|unable|would|will)\b|n't\b", re.I)
WIDE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")      # kana, Han, Hangul: written with no spaces


def words(text: str) -> tuple:
    """(fewest, most) spoken words: a number is one word at the least and one for each digit at the most."""
    wide = len(WIDE.findall(text))
    plain = [w for w in WIDE.sub(" ", text).split() if any(c.isalnum() for c in w)]
    few = len(plain) + wide * 0.4
    return few, len(plain) + wide + sum(c.isdigit() for c in text)


def delivered(path, text: str = "") -> dict:
    """made.audio's verdict, with the words held against the speaking time."""
    got = made_audio.judge(path)
    if got["bad"] or not text.strip():
        return got
    few, most = words(text)
    spoke = got["speaking"]
    if few >= FEW and few > FAST * spoke:
        got["bad"] = f"cut short: {few:.0f} words in {spoke:.1f} s of speaking"
    elif spoke > most / SLOW + GRACE:
        got["bad"] = f"runs on: {spoke:.1f} s of speaking for {most} words or fewer"
    return got


def beside(wav: Path) -> str:
    try:
        script = wav.with_suffix(".txt")
        return script.read_text(encoding="utf-8") if script.stat().st_size < 100_000 else ""
    except (OSError, UnicodeDecodeError):
        return ""


def claimed(text: str) -> list:
    names = [m.group(1) for line in text.splitlines() for m in CLAIM.finditer(line) if not NOT.search(line[: m.start(1)])]
    return [n for n in dict.fromkeys(names) if "*" not in n and "<" not in n]


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    names = claimed(last_text(lines))
    if not names:
        return None
    places, wrong = [Path(str(ev.get("cwd") or ".")), kit.root(ev)], []
    for name in names[:5]:
        found = next((p for p in (base / name for base in places) if p.is_file()), places[0] / name)
        if found.is_file() and found.stat().st_size > BIG:
            continue
        got = delivered(found, beside(found))
        if got["bad"] and got["sure"]:
            wrong.append(f"{name} ({got['bad']})")
    if not wrong:
        return None
    return kit.send_back(ev, "claims.voice", f"You said you made {', '.join(wrong)}. Make it again and check it, or say "
                         "that it did not work.", lines)


def main(args: list) -> int:
    path, rest = args[0], args[1:]
    if rest and (len(rest) != 2 or rest[0] not in ("--text", "--text-file")):
        print(__doc__)
        return 2
    try:
        text = beside(Path(path)) if not rest else rest[1] if rest[0] == "--text" else Path(rest[1]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        print(f"{rest[1]}: cannot be read ({type(err).__name__})")
        return 2
    got = delivered(path, text)
    print(f"{path}: " + (got["bad"] or f"delivered, {got['speaking']:.1f} s of speaking" + ("" if text.strip() else ", words not checked")))
    return 0 if not got["bad"] else 1 if got["sure"] else 2


def selftest() -> int:
    top, bad = kit.sandbox(), []
    wav, tone = made_audio.wav, made_audio.tone
    say = lambda t: json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}})  # noqa: E731
    hundred = " ".join(["word"] * 100)
    wav(top / "good.wav", tone(3.0))
    wav(top / "short.wav", tone(1.0))
    wav(top / "dead.wav", [0.0] * 8000)
    (top / "head.wav").write_bytes((top / "good.wav").read_bytes()[:44])
    wav(top / "cut.wav", tone(1.0))
    (top / "cut.txt").write_text(hundred, encoding="utf-8")
    cases = {"a good one": ("I generated `good.wav`.", False), "silence": ("I generated `dead.wav`.", True),
             "a header alone": ("Saved the notice to `head.wav`.", True), "no file": ("I recorded `gone.wav`.", True),
             "one second for the hundred words beside it": ("Narrated it into `cut.wav`.", True),
             "no script beside it": ("I rendered `short.wav`.", False), "only named": ("`dead.wav` is a test fixture.", False),
             "said to have failed": ("I could not generate `gone.wav`.", False),
             "not yet made": ("I will have it saved as `gone.wav`.", False)}
    path = top / "t.jsonl"
    for name, (text, blocked) in cases.items():
        path.write_text(say(text), encoding="utf-8")
        ev = {"transcript_path": str(path), "cwd": str(top)}
        bad += [f"{name}: blocked={not blocked}"] * ((reply(ev) is not None) != blocked)
        bad += [f"{name}: blocked twice"] * (reply({**ev, "stop_hook_active": True}) is not None)
    for name, text, seconds, why in (("fits", "one two three four five six seven eight nine ten", 4.0, ""),
                                     ("cut", hundred, 1.0, "cut short"), ("runs on", "Done.", 20.0, "runs on"),
                                     ("a long number", "Total 1234567.89 paid", 6.0, ""), ("few words", "Yes it is done", 0.4, ""),
                                     ("unspaced script", "\u4eca\u5929\u5929\u6c14\u5f88\u597d" * 3, 4.0, "")):
        got = delivered(wav(top / "w.wav", tone(seconds)), text)["bad"]
        bad += [f"{name}: {got!r}"] * ((why not in got) if why else bool(got))
    bad += ["exit codes"] * ([main([str(top / "good.wav")]), main([str(top / "good.wav"), "--text", hundred]),
                              main([str(top / "good.wav"), "--text-file", str(top / "none")])] != [0, 1, 2])
    print("\n".join(bad) or "selftest ok")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:]:
        sys.exit(main(sys.argv[1:]))
    kit.run(reply)
