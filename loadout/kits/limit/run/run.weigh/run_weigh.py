"""run.weigh: a llama.cpp model that will not fit in the memory that is free now is refused before it starts.

    hook: PreToolUse on Bash|PowerShell      python -S -B .claude/hooks/run_weigh.py
    python run_weigh.py --selftest

llama.cpp's own fit, on a computer with no graphics card, compares what a model needs with ALL the memory, not with what
is free (common/fit.cpp, read at 1eaa305), so a model that fits the machine but not this moment starts and swaps.
run.cpu does not count llama-server as heavy and never looks at a model's size. This reads both: the size of the model
file, plus the context memory worked out from the file's own header (GGUF), against what is free now. Nothing is kept
back: compute buffers are not counted, so a model refused here is over even without them. (With run.cpu's 8% kept back
it refused 3 of 8 models that fit, on held-out cases.)

Silent when it cannot tell: no file on this disk (-hf, -mu), a graphics card found or layers sent to one, memory not
readable (macOS). A header it cannot read counts the file size alone. It is an estimate: no compute buffers, and it was
not checked against a running llama-server. To start anyway, put GHM_WEIGH=0 in front of the command.
The KV cache formula is llama.cpp's (MIT): layers x context x heads x (key + value length) x bytes.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
for _p in HERE.parents:                                   # in GHM: hookkit in kits/, run_cpu in the sibling folder
    if _p.name == "kits":
        sys.path += [str(_p), str(_p / "limit" / "run" / "run.cpu")]
        break
import hookkit as kit  # noqa: E402

RUNS = ("llama-server", "llama-cli", "llama-completion", "llama-bench", "llama-run")
WIDTH = {"f32": 4.0, "f16": 2.0, "bf16": 2.0, "q8_0": 1.0625, "q4_0": 0.5625, "q4_1": 0.625, "q5_0": 0.6875}
SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}       # GGUF value type -> bytes
CODES = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 10: "Q", 11: "q"}
MB = 1024 * 1024


def header(path: Path) -> dict:
    """The GGUF keys before the tokenizer's: the model's shape. {} for any other file, or a broken one."""
    out = {}
    try:
        with open(path, "rb") as f:
            def num(code):
                return struct.unpack("<" + code, f.read(struct.calcsize(code)))[0]

            def text():
                n = num("Q")
                if n > 65536:
                    raise ValueError("no header string is this long")
                return f.read(n).decode("utf-8", "replace")

            if f.read(4) != b"GGUF" or num("I") < 2:
                return {}
            num("Q")
            for _ in range(min(num("Q"), 512)):
                key, kind = text(), num("I")
                if key.startswith("tokenizer."):
                    break
                if kind == 8:
                    out[key] = text()
                elif kind == 9:
                    of, n = num("I"), num("Q")
                    if of not in CODES or n > 4096:
                        break
                    out[key] = [num(CODES[of]) for _ in range(n)]      # heads per layer, in some models
                else:
                    raw = f.read(SIZES[kind])
                    if kind in CODES:
                        out[key] = struct.unpack("<" + CODES[kind], raw)[0]
    except (OSError, ValueError, KeyError, struct.error):
        return {}
    return out


def per_token(head: dict, width: float) -> float:
    """Bytes of KV cache one token of context takes; 0 when the header does not say, or says a sliding window (those
    models keep far less, and a guess too high would refuse what runs)."""
    arch = head.get("general.architecture", "")
    get = lambda name: head.get(f"{arch}.{name}")  # noqa: E731
    layers, embd, heads = get("block_count"), get("embedding_length"), get("attention.head_count")
    if get("attention.sliding_window") or not all(isinstance(x, int) and x > 0 for x in (layers, embd, heads)):
        return 0.0
    kv = get("attention.head_count_kv") or heads
    total_heads = sum(kv) if isinstance(kv, list) else kv * layers
    each = (get("attention.key_length") or embd // heads) + (get("attention.value_length") or embd // heads)
    return total_heads * each * width


def arg(argv: list, *names: str) -> str:
    """The value of the last of these flags, as `-c 8` or `--ctx-size=8`."""
    found = ""
    for i, a in enumerate(argv):
        name, eq, value = a.partition("=")
        if name in names:
            found = value if eq else (argv[i + 1] if i + 1 < len(argv) else "")
    return found


def size(path: Path) -> int:
    """Bytes of the model file, all the parts of a split one."""
    parts = re.sub(r"-\d{5}-of-(\d{5})\.gguf$", r"-?????-of-\1.gguf", path.name)
    files = path.parent.glob(parts) if parts != path.name else [path]
    return sum(f.stat().st_size for f in files)


def models(line: str, cwd: str):
    """(argv, model file) for each llama.cpp program the line starts on a file that is here."""
    at = Path(cwd or ".")
    for argv in kit.commands(line, slashes=bool(re.search(r"[A-Za-z]:\\|\.\\", line))):
        if not argv:
            continue
        name = argv[0].rsplit("/", 1)[-1].lower().removesuffix(".exe")
        if name == "cd" and len(argv) == 2:
            at = at / os.path.expanduser(argv[1])
        elif name in RUNS:
            file = arg(argv, "-m", "--model")
            if file and (at / os.path.expanduser(file)).is_file():
                yield argv, at / os.path.expanduser(file)


def has_card() -> bool:
    """A graphics card takes the layers (llama.cpp sends them there unasked), so memory here says little."""
    return bool(shutil.which("nvidia-smi") or shutil.which("rocm-smi") or glob.glob("/dev/nvidia0"))


def weigh(argv: list, path: Path, free: int, total: int) -> str:
    """Why this start will not fit, and what would; "" when it fits or cannot be told."""
    layers = arg(argv, "-ngl", "--gpu-layers", "--n-gpu-layers")
    if layers not in ("", "0") or (layers == "" and has_card()) or not total:
        return ""
    files = size(path)
    for extra in (arg(argv, "-mm", "--mmproj"), arg(argv, "-md", "--model-draft", "--spec-draft-model")):
        other = path.parent / os.path.expanduser(extra)
        files += size(other) if extra and other.is_file() else 0
    head = header(path)
    width = sum(WIDTH.get(arg(argv, *n), 2.0) for n in (("-ctk", "--cache-type-k"), ("-ctv", "--cache-type-v"))) / 2
    token = per_token(head, width)
    asked = arg(argv, "-c", "--ctx-size")
    trained = head.get(f"{head.get('general.architecture', '')}.context_length")
    ctx = int(asked) if asked.isdigit() and int(asked) else (trained if isinstance(trained, int) else 0)
    context = ctx * token
    if files + context <= free:
        return ""
    fits = int((free - files) / token) // 256 * 256 if token else 0
    advice = (f"Use -c {fits} or less" if fits >= 1024 else "Use a smaller model or quantization") + ", or free memory first"
    return (f"run.weigh: {path.name} needs about {(files + context) / MB:,.0f} MB (file {files / MB:,.0f}"
            + (f", context of {ctx:,} tokens {context / MB:,.0f}" if context else "") + f") and {free / MB:,.0f} MB is free. "
            f"It would swap. {advice}. To start it anyway: GHM_WEIGH=0 before the command.")


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    line = kit.command(kit.as_bash(ev))
    if "llama-" not in line.lower() or "GHM_WEIGH=0" in line or os.environ.get("GHM_WEIGH") == "0":
        return None
    for argv, path in models(line, str(ev.get("cwd") or "")):
        from run_cpu import memory              # run.cpu's reading of this machine; only a llama line pays for it
        why = weigh(argv, path, *memory())
        if why:
            return kit.deny(why)
    return None


def fake(path: Path, bytes_: int, **keys) -> Path:
    """A GGUF header with these llama.* numbers, stretched (sparse) to the size of a real model. For selftests."""
    def text(s):
        return struct.pack("<Q", len(s)) + s.encode()

    body = [text("general.architecture") + struct.pack("<I", 8) + text("llama")]
    body += [text("llama." + k.replace("__", ".")) + struct.pack("<II", 4, v) for k, v in keys.items()]
    with open(path, "wb") as f:
        f.write(b"GGUF" + struct.pack("<IQQ", 3, 0, len(body)) + b"".join(body))
        f.truncate(bytes_)
    return path


SEVEN_B = {"block_count": 32, "context_length": 32768, "embedding_length": 4096, "attention__head_count": 32}


def selftest() -> int:
    import tempfile
    import run_cpu
    bad = []
    global has_card
    real, real_card = run_cpu.memory, has_card
    has_card = lambda: False  # noqa: E731
    run_cpu.memory = lambda: (3000 * MB, 4000 * MB)
    os.environ.pop("GHM_WEIGH", None)
    with tempfile.TemporaryDirectory() as t:
        here = Path(t)
        big = fake(here / "big.gguf", 4100 * MB, **SEVEN_B)
        fake(here / "small.gguf", 2200 * MB, block_count=24, context_length=32768, embedding_length=960,
             attention__head_count=15, attention__head_count_kv=5)
        bad += ["4096 tokens of a 7B was not 2048 MB"] * (per_token(header(big), 2.0) * 4096 != 2048 * MB)

        def why(line, tool="Bash"):
            out = reply({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {"command": line}, "cwd": t})
            return (out or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")

        bad += ["a model bigger than free memory was let start"] * ("4,100" not in why("llama-server -m big.gguf -c 512"))
        bad += ["a small model with a long context was let start"] * ("-c " not in why("llama-server -m small.gguf"))
        bad += ["a small model that fits was refused"] * bool(why("llama-server -m small.gguf -c 4096"))
        for line in ("llama-server -m big.gguf -ngl 99", "llama-server -hf org/model", "llama-cli -m gone.gguf",
                     "echo llama-server -m big.gguf", "GHM_WEIGH=0 llama-server -m big.gguf", "ls llama-server"):
            bad += [f"spoke on: {line}"] * bool(why(line))
        bad += ["cd and nohup hid the start"] * (not why(f"cd {here.as_posix()} && nohup llama-server --model=big.gguf &"))
        bad += ["a PowerShell line was not read"] * (not why("llama-server.exe -m big.gguf", "PowerShell"))
        (here / "junk.gguf").write_bytes(b"GGUF\x03")
        bad += ["a broken header was not {}"] * (header(here / "junk.gguf") != {})
        run_cpu.memory = lambda: (0, 0)
        bad += ["spoke with no memory reading"] * bool(why("llama-server -m big.gguf"))
    run_cpu.memory, has_card = real, real_card
    return kit.report("RUN WEIGH", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
