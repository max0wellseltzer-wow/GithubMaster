"""made.audio: judges the sound file that was produced, not the command that produced it. A text-to-speech run, a
recorder or a converter can exit 0 and leave a header with no samples, a second of zeros or a wall of clipping.

    python made_audio.py FILE.wav [FILE.wav ...]     one line each; exit 0 all sound, 1 any bad, 2 any not judged
    python made_audio.py --selftest

Bad: no file, empty, no samples, cut off (the header promises more than is there), under a tenth of a second, NaN or
infinite samples, no audible 20 ms, over 1% of samples at full scale, or not a sound file at all. Not judged: sound
in another container (MP3, Ogg, FLAC, MP4, RF64) or an encoding other than PCM and float WAV.
It does not know whether the sound is speech, or the right words.

The tests follow validate_audio in Resemble AI's Chatterbox (MIT), which refuses under a quarter second; the code is
new and reads the WAV itself, float WAV included, with the standard library.
"""

import math
import struct
import sys
from array import array
from pathlib import Path

SHORT = 0.1         # seconds: a one-word notice read fast is 0.15 s
AUDIBLE = 0.003     # half the peak-to-peak of one window, of full scale: about -50 dB
CLIPPED = 0.01      # share of samples at full scale
WINDOW = 0.02       # seconds
GAP = 0.7           # a silence longer than this is not speaking time
OTHER = (b"ID3", b"OggS", b"fLaC", b"FORM", b"RF64", b"\xff\xfb", b"\xff\xf3", b"\xff\xf1", b"\x1aE\xdf\xa3")


def verdict(bad: str = "", sure: bool = True, seconds: float = 0.0, speaking: float = 0.0) -> dict:
    return {"bad": bad, "sure": sure, "seconds": seconds, "speaking": speaking}


def decode(raw: bytes, tag: int, bits: int):
    """(samples, full scale) of one window, or None for an encoding this does not read."""
    kind = {(1, 8): "B", (1, 16): "h", (1, 24): "i", (1, 32): "i", (3, 32): "f", (3, 64): "d"}.get((tag, bits))
    if not kind:
        return None
    raw = raw[: len(raw) - len(raw) % (bits // 8)]
    if bits == 24:
        wide = bytearray(len(raw) // 3 * 4)
        wide[1::4], wide[2::4], wide[3::4] = raw[0::3], raw[1::3], raw[2::3]
        raw, bits = bytes(wide), 32
    if bits == 8:
        return array("h", (b - 128 for b in raw)), 128
    out = array(kind, raw)
    if sys.byteorder == "big":
        out.byteswap()
    return out, 1.0 if tag == 3 else 2 ** (bits - 1)


def judge(path) -> dict:
    try:
        with open(path, "rb") as f:
            return read(f, Path(path).stat().st_size)
    except FileNotFoundError:
        return verdict("no such file")
    except (OSError, struct.error) as err:
        return verdict(f"cannot be read ({type(err).__name__})", sure=False)


def read(f, size: int) -> dict:
    head = f.read(12)
    if not head:
        return verdict("the file is empty")
    if head[:4] != b"RIFF" or head[8:] != b"WAVE":
        if head.startswith(OTHER) or head[4:8] == b"ftyp":
            return verdict("another sound format, not judged", sure=False)
        return verdict("not a sound file")
    fmt = None
    while True:
        tag_size = f.read(8)
        if len(tag_size) < 8:
            return verdict("a WAV header with no samples")
        name, length = tag_size[:4], struct.unpack("<I", tag_size[4:])[0]
        if name == b"data":
            break
        body = f.read(length + length % 2)
        if name == b"fmt " and len(body) >= 16:
            tag, channels, rate, _, _, bits = struct.unpack("<HHIIHH", body[:16])
            if tag == 0xFFFE and len(body) >= 26:
                tag = struct.unpack("<H", body[24:26])[0]
            fmt = tag, channels, rate, bits
    if not fmt or not all(fmt):
        return verdict("a WAV with no usable format", sure=False)
    tag, channels, rate, bits = fmt
    if decode(b"", tag, bits) is None:
        return verdict("an encoding not judged", sure=False)
    left = size - f.tell()
    if length == 0xFFFFFFFF:                       # written to a pipe: the length was never filled in
        length = left
    if length == 0:
        return verdict("a WAV header with no samples")
    if length > left:
        return verdict(f"cut off: the header promises {length} bytes of sound, {left} are there")
    frame = channels * (bits // 8)
    step = max(1, int(rate * WINDOW)) * frame
    loud, count, clipped = [], 0, 0
    while length > 0:
        raw = f.read(min(step, length))
        if not raw:
            break
        length -= len(raw)
        samples, full = decode(raw, tag, bits)
        if not samples:
            break
        if tag == 3 and not math.isfinite(sum(samples)):
            return verdict("NaN or infinite samples")
        high, low = max(samples), min(samples)
        top = full if tag == 3 else full - 1
        if high >= top or low <= -top:
            clipped += sum(1 for s in samples if s >= top or s <= -top)
        count += len(samples)
        loud.append((high - low) / 2 / full)
    seconds = count / channels / rate
    if seconds < SHORT:
        return verdict(f"{seconds:.2f} s long", seconds=seconds)
    if max(loud) < AUDIBLE:
        return verdict("silent", seconds=seconds)
    if clipped > count * CLIPPED:
        return verdict(f"{100 * clipped / count:.0f}% of the samples are clipped", seconds=seconds)
    return verdict(seconds=seconds, speaking=speaking_time(loud, max(AUDIBLE, 0.05 * max(loud))))


def speaking_time(loud: list, floor: float) -> float:
    """From the first audible window to the last, less every silence longer than GAP."""
    at = [i for i, level in enumerate(loud) if level >= floor]
    return sum(b - a if (b - a) * WINDOW <= GAP else 1 for a, b in zip(at, at[1:])) * WINDOW + WINDOW


def wav(path, samples, rate: int = 8000, float32: bool = False) -> Path:
    """Write mono samples in -1..1: what the selftests make their files with."""
    data = (array("f", samples) if float32 else array("h", (max(-32768, min(32767, int(s * 32767))) for s in samples))).tobytes()
    width = 4 if float32 else 2
    head = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(data), b"WAVE", b"fmt ", 16, 3 if float32 else 1, 1, rate,
                       rate * width, width, width * 8, b"data", len(data))
    Path(path).write_bytes(head + data)
    return Path(path)


def tone(seconds: float, level: float = 0.3, rate: int = 8000) -> list:
    return [level * math.sin(i * 0.17) for i in range(int(seconds * rate))]


def selftest() -> int:
    import tempfile

    bad = []
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        good = wav(d / "good.wav", tone(1.0)).read_bytes()
        (d / "cut.wav").write_bytes(good[: len(good) // 2])
        (d / "head.wav").write_bytes(good[:44])
        (d / "empty.wav").write_bytes(b"")
        (d / "page.wav").write_text("<html>quota exceeded</html>\n", encoding="utf-8")
        (d / "mp3.wav").write_bytes(b"ID3\x04" + bytes(400))
        (d / "pipe.wav").write_bytes(good[:40] + b"\xff\xff\xff\xff" + good[44:])
        (d / "wide.wav").write_bytes(struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 24036, b"WAVE", b"fmt ", 16, 1, 1, 8000, 24000, 3, 24,
                                                 b"data", 24000) + b"".join(int(s * 8000000).to_bytes(3, "little", signed=True)
                                                                           for s in tone(1.0)))
        (d / "adpcm.wav").write_bytes(good[:20] + struct.pack("<HHIIHH", 0x11, 1, 8000, 4055, 256, 4) + good[36:])
        wav(d / "zeros.wav", [0.0] * 8000)
        wav(d / "offset.wav", [0.5] * 8000)
        wav(d / "blip.wav", tone(0.05))
        wav(d / "clip.wav", [1.0, 1.0, -1.0, -1.0] * 2000)
        wav(d / "float.wav", tone(1.0), float32=True)
        wav(d / "nan.wav", tone(1.0)[:-1] + [float("nan")], float32=True)
        wav(d / "floatzeros.wav", [0.0] * 8000, float32=True)
        want = {"good": "", "float": "", "pipe": "", "wide": "", "cut": "cut off", "head": "cut off", "empty": "empty",
                "page": "not a sound", "zeros": "silent", "floatzeros": "silent", "offset": "silent", "blip": "s long",
                "clip": "clipped", "nan": "NaN", "gone": "no such"}
        for name, why in want.items():
            got = judge(d / f"{name}.wav")
            if (why not in got["bad"]) if why else got["bad"]:
                bad.append(f"{name}: {got['bad']!r}, wanted {why!r}")
        bad += [f"{n} was judged" for n in ("mp3", "adpcm") if judge(d / f"{n}.wav")["sure"]]
        gaps = judge(wav(d / "gaps.wav", tone(1.0) + [0.0] * 80000 + tone(1.0)))
        bad += [f"a long silence counted as speaking: {gaps['speaking']}"] * (not 1.9 < gaps["speaking"] < 2.2)
        bad += ["exit codes"] * ([main([str(d / n)]) for n in ("good.wav", "zeros.wav", "mp3.wav")] != [0, 1, 2])
    print("\n".join(bad) or "selftest ok")
    return 1 if bad else 0


def main(names: list) -> int:
    if not names:
        print(__doc__)
        return 2
    worst = 0
    for name in names:
        got = judge(name)
        print(f"{name}: " + (got["bad"] or f"sound, {got['seconds']:.1f} s"))
        code = 0 if not got["bad"] else 1 if got["sure"] else 2
        worst = 1 if 1 in (worst, code) else max(worst, code)
    return worst


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
