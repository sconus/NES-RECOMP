#!/usr/bin/env python3
"""Write tests/pal.nes, pal_tint.nes and pal_noise.nes: European (PAL) timing,
PLAN-compat.md step 4. Run it again to regenerate them.

pal_tint.nes shows a white screen with PPUMASK's bit 5 set. That
emphasizes red on an NTSC console and green on a PAL one ("PPU
registers"): the picture is greenish.
pal_noise.nes plays the noise channel at its 16 periods in turn, from 15
to 0, in its short mode: a buzz that repeats every 93 steps of the
channel, so its pitch gives the period. pal.nes:

An NROM whose NES 2.0 header says PAL. It waits an exact number of CPU
cycles and looks whether something has happened yet: too early it must
not have, a moment later it must. The numbers are the nesdev wiki's
("Cycle reference chart", "APU DMC"). The blargg $6000 protocol; codes:

  0  passed
  2  a frame (312 lines, 33247.5 cycles) is too short    3  too long
  4  vblank (70 lines, 7459 cycles) is too short         5  too long
  6  200 frames while drawing are shorter than 200 times 33247.5: an
     odd frame's last dot was skipped                    7  longer
  $10+r  sample rate r plays 256 bytes too fast          $20+r  too slow
"""
import os

from mappers3_common import HERE, start, finish, ppu_write, vectors, write_nes

FRAME = 33247.5
VBLANK = 70 * 341 / 3.2
RATES = [398, 354, 316, 298, 276, 236, 210, 198, 176, 148, 132, 118, 98, 78, 66, 50]
RTI = 0xFF00


def loop(a, count):
    """X counts `count` (1-256) down: 5 cycles each, plus 1."""
    a.b(0xA2, count & 0xFF, 0xCA, 0xD0, 0xFD)


def align(a, size):
    """No branch of the next `size` bytes may cross a page (it would take
    a cycle more): jump to the next page if one could."""
    if (a.pc() & 0xFF) + 3 + size > 0x100:
        to = (a.pc() + 0x100) & 0xFF00
        a.b(0x4C, 0, to >> 8)
        while a.pc() < to:
            a.b(0xEA)
        return 3
    a.b(0x4C, (a.pc() + 3) & 0xFF, (a.pc() + 3) >> 8)
    return 3


def wait(a, cycles):
    """Wait `cycles` CPU cycles, to within 5."""
    left = cycles - align(a, 32)
    inner = 256 * 5 + 1                     # loop(256)
    big = 256 * (inner + 5) + 1             # LDY #0; [loop; DEY; BNE]
    n = int(left // (big + 8))
    if n:                                   # the long part, counted in $10
        a.lda(n); a.b(0x85, 0x10)           # LDA #n; STA $10
        top = a.pc()
        a.b(0xA0, 0)
        t2 = a.pc()
        loop(a, 256)
        a.b(0x88, 0xD0, (t2 - a.pc() - 3) & 0xFF)
        a.b(0xC6, 0x10, 0xD0, (top - a.pc() - 4) & 0xFF)
        left -= 5 + n * (big + 8) - 1
    y = int(left // (inner + 5))
    if y:
        a.b(0xA0, y)
        t = a.pc()
        loop(a, 256)
        a.b(0x88, 0xD0, (t - a.pc() - 3) & 0xFF)
        left -= 2 + y * (inner + 5) - 1
    x = int((left - 1) // 5)
    if x > 0:
        loop(a, x)


def vblank(a):
    """Just after vblank starts: 1 to 8 cycles late."""
    a.lda_abs(0x2002)
    t = a.pc()
    a.b(0x2C, 0x02, 0x20, 0x10, (t - a.pc() - 5) & 0xFF)


def flag(a, addr, mask, want, fail):
    a.lda_abs(addr)
    a.b(0x29, mask)
    if want:
        a.b(0xD0, 3)                        # BNE over the jump
        a.b(0x4C, 0, 0)
        a.fix.append((len(a.code) - 2, fail))
    else:
        a.cmp(0); a.bne(fail)


def write_pal(name, code):
    prg = bytearray(0x8000)
    assert len(code) < RTI - 0x8000
    prg[:len(code)] = code
    vectors(prg, 0x8000, 0x8000, RTI)
    write_nes(name, 0, prg, b"", submapper=0)
    path = os.path.join(HERE, name)
    with open(path, "rb") as f:
        d = bytearray(f.read())
    d[12] = 1                               # PAL
    with open(path, "wb") as f:
        f.write(d)


def tint():
    a = start(0x8000)
    for _ in range(3):
        vblank(a)
    ppu_write(a, 0x3F00, 0x30)
    a.lda(0); a.sta(0x2006); a.sta(0x2006)
    a.lda(0x20); a.sta(0x2001)
    write_pal("pal_tint.nes", finish(a, []))


def noise():
    a = start(0x8000)
    a.lda(0x40); a.sta(0x4017)
    a.lda(0x08); a.sta(0x4015)
    a.lda(0x30); a.sta(0x400C)
    vblank(a)
    for p in range(15, -1, -1):
        a.lda(0x80 | p); a.sta(0x400E)
        a.lda(0x08); a.sta(0x400F)
        a.lda(0x3F); a.sta(0x400C)
        wait(a, 15 * FRAME)
        a.lda(0x30); a.sta(0x400C)
        wait(a, 5 * FRAME)
    write_pal("pal_noise.nes", finish(a, []))


def main():
    tint()
    noise()
    a = start(0x8000)
    a.lda(0); a.sta(0x2000); a.sta(0x2001)
    a.lda(0x40); a.sta(0x4017)
    for _ in range(3):
        align(a, 16); vblank(a)
    align(a, 16); vblank(a); wait(a, FRAME - 25)
    flag(a, 0x2002, 0x80, 0, "fail2")
    align(a, 16); vblank(a); wait(a, FRAME + 5)
    flag(a, 0x2002, 0x80, 1, "fail3")
    # The flag is not looked at until the end, as looking clears it.
    align(a, 16); vblank(a); wait(a, FRAME + VBLANK - 25)
    flag(a, 0x2002, 0x80, 1, "fail4")
    align(a, 16); vblank(a); wait(a, FRAME + VBLANK + 5)
    flag(a, 0x2002, 0x80, 0, "fail5")
    a.lda(0x08); a.sta(0x2001)              # drawing: 200 frames
    align(a, 16); vblank(a); align(a, 16); vblank(a); wait(a, 200 * FRAME - 20)
    flag(a, 0x2002, 0x80, 0, "fail6")
    align(a, 16); vblank(a); wait(a, 200 * FRAME + 5)
    flag(a, 0x2002, 0x80, 1, "fail7")
    a.lda(0); a.sta(0x2001)
    # Each rate: 257 bytes, whose last is fetched 256 bytes after the
    # first, less the up to a byte still playing. Each fetch also stops
    # the CPU 3 or 4 cycles, which the wait doesn't count.
    a.lda(0xC0 >> 2); a.sta(0x4012)
    a.lda(16); a.sta(0x4013)
    for r, rate in enumerate(RATES):
        whole = 256 * 8 * rate
        a.lda(0); a.sta(0x4015)
        wait(a, 8 * 398 * 2 + 100)          # the last one's byte is out
        a.lda(0x80 | r); a.sta(0x4010)
        a.lda(0x10); a.sta(0x4015)
        wait(a, whole * 0.985 - 257 * 4)
        flag(a, 0x4015, 0x80, 0, "fail%d" % (0x10 + r))
        wait(a, whole * 0.025)
        flag(a, 0x4015, 0x80, 1, "fail%d" % (0x20 + r))
    code = finish(a, list(range(2, 8)) + list(range(0x10, 0x30)))
    write_pal("pal.nes", code)


if __name__ == "__main__":
    main()
