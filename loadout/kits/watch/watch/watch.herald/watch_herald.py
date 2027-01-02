"""watch.herald: when a session waits for you and you do not answer, it says so aloud, once.

    Stop, UserPromptSubmit:          python -S -B .claude/hooks/watch_herald.py --hook
    python watch_herald.py --say "words"    speak now; says which voice it used, exit 1 with none
    python watch_herald.py --selftest

After a reply, three minutes with no prompt (GHM_HERALD_AFTER, seconds) mean you are not looking. Then it speaks the
question the reply ends on, and whatever chorus.five's `ends` voice found not done, if that piece is here. A new
prompt first, and nothing is said. Only a question mark counts as a question. No model call of its own; GHM_HERALD=off turns it off.
Voice: Kokoro if this Python has it and its model is already downloaded (one of four voices, by session, so you can
hear which one is waiting), else the computer's own (Windows speech, `say`, spd-say, espeak-ng), else nothing.
GHM_HERALD_CMD, a JSON list, is a speaker of your own: the words are added as its last argument.
The voice for each session and the cut at a stop follow Kokoro (hexgrad, Apache-2.0).
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
for top_ in (p for p in HERE.parents if p.name == "loadout"):             # in GithubMaster; installed, both are beside it
    sys.path[:0] = [str(top_ / "kits"), str(top_ / "kits" / "guide" / "chorus" / "chorus.five")]
sys.path.insert(0, str(HERE))
import chorus_five as chorus  # noqa: E402
import hookkit as kit  # noqa: E402

FOLDER, AFTER, ROOM = "ghm-herald", 180, 300                             # in the git folder; seconds; characters spoken
VOICES = ("af_heart", "am_michael", "bf_emma", "bm_george")
WINDOWS_SAY = ("Add-Type -AssemblyName System.Speech; [Console]::InputEncoding = [Text.Encoding]::UTF8; "
               "(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak([Console]::In.ReadToEnd())")


def waiting(reply: str) -> str:
    """The question a reply ends on, or "". Code blocks are not read. Fixed words for other ways of asking were tried
    and culled: on replies they were not written for they were right 4 times in 14, worse than silence."""
    text = re.sub(r"```.*?```", " ", reply, flags=re.S).rstrip(" \t\r\n*_`\"')")
    if not text.endswith(("?", "\uff1f")):
        return ""
    return [s for s in re.split(r"(?<=[.!?])\s+|(?<=[\u3002\uff1f\uff01])|\n+", text) if s][-1].strip(" *_>#-`")


def words(top: Path, sid: str, reply: str) -> str:
    """What to say about a session nobody answered: "" when it waits for nothing and left nothing open."""
    found = []
    for file in sorted((kit.own_home(top) / chorus.FOLDER).glob(f"{sid}.ends.*.say")):     # answered, not yet told
        found.append("Still open: " + json.loads(file.read_text(encoding="utf-8"))["said"])
    if asked := waiting(reply):
        found.insert(0, "Waiting for you. " + asked)
    plain = re.sub(r"[`*#>|]+", "", " ".join(found))
    return chorus.shorten(f"{top.name}: {plain}", ROOM) if found else ""


def sound(args: list, **more) -> bool:
    try:
        return subprocess.run(args, capture_output=True, timeout=120, **more).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def play(wav: Path) -> bool:
    if os.name == "nt":
        import winsound
        winsound.PlaySound(str(wav), winsound.SND_FILENAME)
        return True
    player = next(filter(None, map(shutil.which, ("paplay", "aplay", "afplay"))), None)
    return bool(player) and sound([player, str(wav)])


def speak(text: str, voice: str) -> str:
    """Say `text` with the first speaker that works; its name, or "" when there is none."""
    if own := os.environ.get("GHM_HERALD_CMD"):
        return "own" if sound([*json.loads(own), text]) else ""
    if importlib.util.find_spec("kokoro"):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            wav = Path(tmp) / "herald.wav"
            offline = {**os.environ, "HF_HUB_OFFLINE": "1"}              # a hook never starts a download
            if sound([sys.executable, "-B", "-m", "kokoro", f"--text={text}", "--voice", voice, "-o", str(wav)],
                     env=offline, cwd=tmp) and wav.is_file() and wav.stat().st_size > 44 and play(wav):
                return "kokoro " + voice
    speakers = [["powershell", "-NoProfile", "-Command", WINDOWS_SAY]] if os.name == "nt" else \
        [["say"], ["spd-say", "-w", "-e"], ["espeak-ng", "--stdin"], ["espeak", "--stdin"]]
    for args in speakers:
        if shutil.which(args[0]) and sound(args, input=text.encode("utf-8")):
            return args[0]
    return ""


def wait(job: Path) -> None:
    """Sleep, then speak if the job is still the one this process was started for."""
    task = json.loads(job.read_text(encoding="utf-8"))
    time.sleep(float(os.environ.get("GHM_HERALD_AFTER") or AFTER))
    if not job.is_file() or json.loads(job.read_text(encoding="utf-8")).get("stamp") != task["stamp"]:
        return
    text = words(Path(task["top"]), task["sid"], task["reply"])
    job.unlink(missing_ok=True)                                          # before speaking: the next stop may write it anew
    if text:
        speak(text, VOICES[zlib.crc32(task["sid"].encode()) % len(VOICES)])


def reply(ev: dict) -> None:
    """The hook. It says nothing to the session: it leaves a job and a waiting process, or takes the job away."""
    event = ev.get("hook_event_name")
    if ev.get("agent_id") or os.environ.get("GHM_HERALD") == "off":
        return None
    top = kit.root(ev)
    sid = re.sub(r"[^\w-]", "", str(ev.get("session_id") or ""))[:60] or "none"
    job = kit.own_home(top) / FOLDER / f"{sid}.job"
    if event != "Stop":
        job.unlink(missing_ok=True)
        return None
    said = str(ev.get("last_assistant_message") or "").strip()[-2000:]
    if ev.get("stop_hook_active") or not (waiting(said) or (kit.own_home(top) / chorus.FOLDER).is_dir()):
        return None
    job.parent.mkdir(exist_ok=True)
    job.write_text(json.dumps({"stamp": time.time_ns(), "top": str(top), "sid": sid, "reply": said}), encoding="utf-8")
    apart = {"creationflags": 0x08000000 | 0x00000200} if os.name == "nt" else {"start_new_session": True}   # no window, its own group
    subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "--wait", str(job)], cwd=str(top),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **apart)
    return None


def selftest() -> int:
    top, bad, names = kit.sandbox(), [], ("GHM_HERALD", "GHM_HERALD_CMD", "GHM_HERALD_AFTER")
    before = {name: os.environ.pop(name, None) for name in names}
    log, jobs = top / "spoken.txt", top / ".git" / FOLDER

    def fire(name: str, said: str = "", sid: str = "one", **more) -> None:
        reply({"hook_event_name": name, "cwd": str(top), "session_id": sid, "last_assistant_message": said, **more})

    def heard(expected: bool = True) -> str:
        """Everything spoken since the last look, once no job is left and what was being said is written."""
        for _ in range(400):
            if not list(jobs.glob("*.job")) and (log.is_file() or not expected):
                break
            time.sleep(0.025)
        got = log.read_text(encoding="utf-8") if log.is_file() else ""
        log.unlink(missing_ok=True)
        return got

    try:
        writer = "import sys; open(sys.argv[1], 'a', encoding='utf-8').write(sys.argv[2] + '\\n')"
        os.environ.update(GHM_HERALD_CMD=json.dumps([sys.executable, "-c", writer, str(log)]), GHM_HERALD_AFTER="0.5")
        fire("Stop", "Done. The tests pass.")
        bad += ["a finished reply left a job"] * bool(list(jobs.glob("*.job")))
        fire("Stop", "It is ready. Should I merge it?")
        got = heard()
        bad += [f"an unanswered question was not spoken: {got!r}"] * (got != f"{top.name}: Waiting for you. Should I merge it?\n")
        fire("Stop", "Should I merge it?")
        fire("UserPromptSubmit")
        time.sleep(1)
        bad += ["spoke though the person answered"] * bool(heard(False))
        fire("Stop", "Is the first one right?")
        time.sleep(0.2)
        fire("Stop", "Is the second one right?")
        got = heard()
        time.sleep(1)
        got += heard(False)
        bad += [f"a newer stop did not take over from the older wait: {got!r}"] * (got.count("\n") != 1 or "second" not in got)
        fire("Stop", "Should I merge it?", stop_hook_active=True)
        fire("Stop", "Should I merge it?", agent_id="a1")
        os.environ["GHM_HERALD"] = "off"
        fire("Stop", "Should I merge it?")
        os.environ.pop("GHM_HERALD")
        bad += ["a job for a stop in a hook, a helper, or while off"] * bool(list(jobs.glob("*.job")))
        open_ = top / ".git" / chorus.FOLDER
        open_.mkdir()
        (open_ / "one.ends.1.say").write_text(json.dumps({"voice": "ends", "said": "the help page; the links"}), encoding="utf-8")
        fire("Stop", "The menu is fixed.")
        got = heard()
        bad += [f"what chorus found left open was not spoken: {got!r}"] * ("Still open: the help page; the links" not in got)
        fire("Stop", "The menu is fixed.", "two")
        time.sleep(1.5)
        bad += ["another session's open items were spoken"] * bool(heard(False))
        fire("Stop", "Which one? " + "a long list of names, " * 40 + "which do you want?")
        got = heard().strip()
        bad += [f"too long to speak: {len(got)}"] * (not 0 < len(got) <= ROOM)
        bad += [f"{said!r}: waiting is {waiting(said)!r}"for said, want in (("Why? It was the port. Fixed.", False), ("It asks 'sure?' once.", False),
                ("\u8981\u6211\u5408\u5e76\u5417\uff1f", True), ("Want me to push?\n```\nx\n```", True)) if bool(waiting(said)) != want]
        os.environ["GHM_HERALD_CMD"] = json.dumps([sys.executable, "-c", "raise SystemExit(1)"])
        bad += ["a speaker that failed was counted as one"] * bool(speak("hello", VOICES[0]))
        # the speakers themselves, with none really run: Kokoro first, the computer's own voice when it fails
        os.environ.pop("GHM_HERALD_CMD")
        global sound
        real, ran = (sound, shutil.which, importlib.util.find_spec), []
        try:
            sound = lambda args, **more: ran.append((args, more)) or "kokoro" not in args      # noqa: E731
            shutil.which, importlib.util.find_spec = lambda name: name, lambda name: True
            used = speak("-n it; \"quoted\"", VOICES[1])
            (first, _), (last, given) = ran[0], ran[-1]
            bad += [f"kokoro was not asked first: {first}"] * (not {"kokoro", VOICES[1], "--text=-n it; \"quoted\""} <= set(first))
            bad += [f"no fall back to the computer's voice: {used!r} {last}"] * (used not in ("say", "powershell") or given.get("input") != b"-n it; \"quoted\"")
            bad += ["the words went on the command line"] * any("quoted" in arg for arg in last)
            importlib.util.find_spec = lambda name: None
            shutil.which = lambda name: None
            bad += ["a voice where there is none"] * bool(speak("hello", VOICES[0]))
        finally:
            sound, shutil.which, importlib.util.find_spec = real
    finally:
        for name, value in before.items():
            os.environ.pop(name, None) if value is None else os.environ.update({name: value})
        shutil.rmtree(top, ignore_errors=True)
    return kit.report("watch.herald", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--say"]:
        used = speak(" ".join(sys.argv[2:]), VOICES[0])
        print(used or "no voice on this computer")
        sys.exit(0 if used else 1)
    if sys.argv[1:2] == ["--wait"]:
        wait(Path(sys.argv[2]))
    else:
        kit.run(reply)
