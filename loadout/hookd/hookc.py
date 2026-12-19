"""hookc.py: hookc.c in Python, for where no C compiler built hookc. `python -S -B hookc.py PYTHON [FLAGS] SCRIPT.py
[ARGS]` behaves as `PYTHON [FLAGS] SCRIPT.py [ARGS]`, run warm by the session's hook server when there is one.
Imports only built-in modules (_socket, _signal), so it starts in a few ms. Must match hookc.c and hookd.py."""

import _signal
import _socket
import os
import sys

py = sys.argv[1:]


def cold():
    try:
        os.execvp(py[0], py)
    except OSError as why:
        sys.stderr.write(f"hookc: {py[0]}: {why.strerror}\n")
        os._exit(127)


def env_hash(python: str, environb=None) -> str:
    """FNV-1a 64 over PYTHON, NUL, then every NAME=VALUE in byte order, each followed by NUL (as hookc.c; hookd.py
    imports it from here)."""
    h = 0xcbf29ce484222325
    for item in [python.encode()] + sorted(k + b"=" + v for k, v in (os.environb if environb is None else environb).items()):
        for byte in item + b"\0":
            h = ((h ^ byte) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return f"{h:016x}"


def start_server(flags: list, tag: str) -> None:
    hookd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hookd.py")
    pid = os.fork()
    if pid:
        os.waitpid(pid, 0)
        return
    try:
        os.setsid()
        if os.fork():
            os._exit(0)
        null = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):
            os.dup2(null, fd)
        os.closerange(3, 1024)
        os.execvp(py[0], [py[0], *flags, hookd, "--serve", py[0], tag])
    finally:
        os._exit(127)


def line(sock) -> str:
    out = b""
    while not out.endswith(b"\n"):
        got = sock.recv(1)
        if not got:
            return ""
        out += got
    return out[:-1].decode()


def main():
    if not py or os.environ.get("GHM_HOOKD") == "0":
        cold()
    rest = py[1:]
    flags = []
    while rest and rest[0].startswith("-"):
        if len(rest[0]) < 2 or rest[0].strip("-SBEsI") or rest[0].count("-") != 1:
            cold()
        flags.append(rest.pop(0))
    if not flags or not rest or len(rest[0]) < 4 or not rest[0].endswith(".py"):
        cold()
    tag = "".join(flag[1:] for flag in flags)
    folder = f"{(os.environ.get('TMPDIR') or '/tmp').rstrip('/')}/ghm-hookd-{os.getuid()}"
    path = f"{folder}/{tag}-{env_hash(py[0])}.sock"
    try:
        st = os.lstat(folder)
    except OSError:
        start_server(flags, tag)
        cold()
    if not (st.st_mode & 0o170000 == 0o040000 and st.st_uid == os.getuid() and not st.st_mode & 0o077):
        cold()
    sock = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
    try:
        sock.connect(path)
    except (FileNotFoundError, ConnectionRefusedError):
        sock.close()
        start_server(flags, tag)
        cold()
    except OSError:
        cold()
    body = b"".join(field.encode("utf-8", "surrogateescape") + b"\0"
                    for field in ["GHMD1", path[-21:-5], tag, os.getcwd(), *py])
    fds = b"".join(fd.to_bytes(4, sys.byteorder) for fd in (0, 1, 2))
    try:
        message = len(body).to_bytes(4, "big") + body
        sent = sock.sendmsg([message], [(_socket.SOL_SOCKET, _socket.SCM_RIGHTS, fds)])
        if sent < len(message):
            sock.sendall(message[sent:])
        reply = line(sock)
    except OSError:
        reply = ""
    if not reply.startswith("pid "):
        sock.close()
        cold()
    child = int(reply[4:])
    for sig in (_signal.SIGTERM, _signal.SIGINT, _signal.SIGHUP, _signal.SIGQUIT, _signal.SIGUSR1, _signal.SIGUSR2):
        _signal.signal(sig, lambda got, _: os.kill(child, got))
    while True:
        try:
            reply = line(sock)
            break
        except InterruptedError:
            continue
    if not reply.startswith("exit "):
        sys.stderr.write("hookc: the hook server stopped before the hook ended\n")
        os._exit(1)
    code = int(reply[5:])
    if code < 0:
        _signal.signal(-code, _signal.SIG_DFL)
        os.kill(os.getpid(), -code)
        os._exit(128 - code)
    os._exit(code)


if __name__ == "__main__":
    main()
