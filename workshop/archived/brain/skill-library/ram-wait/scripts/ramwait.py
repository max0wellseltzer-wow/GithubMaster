"""Run a command once free RAM allows. Usage: ramwait.py MIN MINUTES -- CMD... | ramwait.py selftest"""
import ctypes, subprocess, sys, time
def free_mb():
    class M(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("total", "avail", "tpage", "apage", "tvirt", "avirt", "aext")]
    m = M()
    m.len = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.avail // (1024 * 1024)
def wait(need, minutes, nap=20):
    end = time.time() + minutes * 60
    while free_mb() < need:
        if time.time() > end:
            return False
        time.sleep(min(nap, max(0.1, end - time.time())))
    return True
a = sys.argv[1:]
if a == ["selftest"]:
    assert free_mb() > 0
    assert wait(0, 0) is True and wait(10 ** 9, 0, 0.1) is False
    print("selftest passed")
else:
    i = a.index("--")
    if not wait(int(a[0]), float(a[1])):
        print("deadline passed; free MB", free_mb())
        sys.exit(3)
    sys.exit(subprocess.call(a[i + 1:]))
