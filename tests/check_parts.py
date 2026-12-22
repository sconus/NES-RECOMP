#!/usr/bin/env python3
"""The program in parts (PLAN-compat.md step 5): the recompiler writes the
translated instructions in C functions of 500 each, because a C compiler
takes far too long over one very large function.

    python3 tests/check_parts.py [--recompiler PATH]

  1. The parts change nothing in how a program runs. Each program below is
     recompiled as one function (--part-size 1000000), in parts of 1 and of
     3 instructions, where nearly every step leaves its part, and as usual;
     each is built and run with --trace, and must give the same trace, to
     the byte (every instruction's address, registers and cycle), the same
     .missed file, and as much code in RAM translated and interpreted. The
     programs between them cover: every opcode; banks switched under
     running code; NMI and IRQ; code only the interpreter runs; and code in
     RAM that is rewritten (a disk, and an NSF for the FDS).
     What was interpreted must also be what it was before there were parts.
  2. No function holds more than 500 instructions, in the largest program
     under tests/, and one does hold that many: this is what keeps builds
     fast, checked without a clock.
  3. --part-size 0 and "x" are refused.
Exit status 0 when all pass.
"""
import hashlib
import os
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import run_tests  # noqa: E402
import toolchain  # noqa: E402

OUT = os.path.join(ROOT, "build", "parts")
PART = 500
SIZES = (1000000, 1, 3, None)           # None: as usual
# (program, frames, more arguments for the recompiler, and for the game;
# its .missed file, and the instructions in RAM that ran translated and
# interpreted, as they were before there were parts: a mistake in
# recomp_run itself would be the same at every size)
PROGRAMS = [
    ("nestest.nes", 60, ["--entry", "C000"], ["--start", "C000"], "00:CE67 00:CE73 00:CE8E 00:DB7E", (0, 0)),
    ("mmc5_split.nes", 40, [], [], "", (0, 0)),
    ("ae_switch.nes", 40, [], [], "08:814B 0C:8040", (0, 0)),
    ("fds_code.fds", 40, [], [], "04:6880 05:8020 05:8080 06:8040", (9494, 26)),
    ("fds_boot.fds", 20, [], [], "", None),
    ("fds_nsf_code.nsf", 40, [], [], "", (9041, 6)),
]
fails = []


def check(name, ok, why=""):
    print("%s  %s%s" % ("ok   " if ok else "FAIL ", name, "" if ok else ": " + why), flush=True)
    if not ok:
        fails.append(name)


def recompiler():
    if "--recompiler" in sys.argv:
        return os.path.abspath(sys.argv[sys.argv.index("--recompiler") + 1])
    return toolchain.recompiler()


def one(job):
    """(trace's fingerprint, its lines, the .missed file, the RAM counts)
    of one program at one part size, or a string: what went wrong."""
    (name, frames, rargs, gargs, _, _), size, cflags, libs, objs = job
    rom = os.path.join(HERE, name)
    base = os.path.join(OUT, "%s.%s" % (name, size or "usual"))
    exe = base + toolchain.EXE
    if os.path.exists(base + ".missed"):
        os.remove(base + ".missed")
    r = subprocess.run([recompiler(), rom, "-o", base + ".c"] + rargs +
                       (["--part-size", str(size)] if size else []), capture_output=True, text=True)
    if r.returncode:
        return "recompiling: " + r.stderr[-200:]
    r = subprocess.run(toolchain.cc() + ["-O1", "-Wall", "-Iruntime"] + cflags +
                       ["-o", exe, base + ".c"] + objs + libs, cwd=ROOT, capture_output=True, text=True)
    if r.returncode or "warning:" in r.stderr:
        return "compiling: " + r.stderr[:300]
    h, lines = hashlib.sha256(), 0
    with open(base + ".err", "w+") as err:
        p = subprocess.Popen([exe, rom, "--headless", "--no-save", "--missed-at", base, "--frames", str(frames),
                              "--trace", "--ram-stats"] + gargs, stdout=subprocess.PIPE, stderr=err)
        late = threading.Timer(120, p.kill)     # one that went wrong may never end
        late.start()
        for block in iter(lambda: p.stdout.read(1 << 20), b""):
            h.update(block)
            lines += block.count(b"\n")
        p.wait()
        late.cancel()
        err.seek(0)
        ram = re.search(r"code in RAM: (\d+) instruction\(s\) ran translated, (\d+) interpreted", err.read())
    if p.returncode:
        return "running: exit %d" % p.returncode
    missed = open(base + ".missed").read() if os.path.exists(base + ".missed") else ""
    return h.hexdigest(), lines, missed, ram and tuple(int(n) for n in ram.groups())


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(run_tests.BUILD, exist_ok=True)
    cflags, libs = toolchain.sdl_flags()
    objs = run_tests.build_runtime(cflags)
    jobs = [(p, s, cflags, libs, objs) for p in PROGRAMS for s in SIZES]
    with ThreadPoolExecutor(min(6, os.cpu_count() or 4)) as ex:
        got = dict(zip([(j[0][0], j[1]) for j in jobs], ex.map(one, jobs)))
    for p in PROGRAMS:
        want = got[p[0], SIZES[0]]
        if isinstance(want, str):
            check(p[0], False, "as one function, " + want)
            continue
        bad = []
        for s in SIZES[1:]:
            g = got[p[0], s]
            if g != want:
                bad.append("parts of %s: %s" % (s or PART, g if isinstance(g, str) else ", ".join(
                    "%s differs" % w for w, a, b in zip(("the trace", "its length", ".missed", "code in RAM"),
                                                        g, want) if a != b)))
        check("%s: the same %d instructions in parts of 1, 3 and %d as in one function" % (p[0], want[1], PART),
              want[1] > 1000 and not bad, "; ".join(bad) or "only %d instructions ran" % want[1])
        missed, ram = " ".join(want[2].split()), want[3]
        check("%s: as before there were parts, what was interpreted (.missed: %s)" % (p[0], p[4] or "none"),
              missed == p[4] and ram and (p[5] is None or ram == p[5]),
              "%s, code in RAM %s, not %s" % (missed or "none", ram, p[5]))

    # 2. The size of each function, in the largest program here.
    sizes = {}
    for f in sorted(os.listdir(HERE)):
        if not f.endswith((".nes", ".nsf", ".fds")):
            continue
        c = os.path.join(OUT, "sizes.c")
        r = subprocess.run([recompiler(), os.path.join(HERE, f), "-o", c], capture_output=True, text=True)
        if r.returncode == 0:
            sizes[f] = [len(re.findall(r"^L_", part, re.M)) for part in
                        re.split(r"^(?:static uint32_t run_|void recomp_run)", open(c).read(), flags=re.M)[1:]]
    big = max(sizes, key=lambda f: sum(sizes[f]))
    check("no C function holds more than %d instructions (the largest program, %s, has %d in %d)" % (
        PART, big, sum(sizes[big]), len([n for n in sizes[big] if n])),
        max(sizes[big]) == PART and all(n <= PART for s in sizes.values() for n in s), str(sizes[big]))

    # 3.
    rom = os.path.join(HERE, "nestest.nes")
    for v in ("0", "x"):
        r = subprocess.run([recompiler(), rom, "-o", os.path.join(OUT, "no.c"), "--part-size", v],
                           capture_output=True, text=True)
        check("--part-size %s is refused" % v, r.returncode == 2 and "--part-size" in r.stderr,
              "exit %d %r" % (r.returncode, r.stderr[-80:]))
    print("\n%d check(s) failed" % len(fails) if fails else "\nall checks pass")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
