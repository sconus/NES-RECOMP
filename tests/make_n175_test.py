#!/usr/bin/env python3
"""Write the Namco 175 and 340 (mapper 210) tests made for nesrecomp
(PLAN-compat.md step 1). Run it again to regenerate the ROMs:

  tests/n175.nes              the 175: NES 2.0, submapper 1, 2 KB of RAM
  tests/wrong_header_210.nes  the same program under an iNES 1.0 header
                              that says mapper 19 and a battery (so 8 KB),
                              which runtime/header_fixes.h corrects
  tests/n340.nes              the 340: NES 2.0, submapper 2
  tests/n340_ines.nes         the 340 known by an iNES 1.0 header with no
                              battery: no RAM at $6000, so it writes
                              PASSED or FAILED on the screen instead

128 KB PRG (sixteen 8 KB banks; the program is in the last, fixed at
$E000) and 256 KB CHR ROM. Byte 0 of each PRG bank holds $A0 + its
number, byte 0 of each 1 KB CHR bank its number. From the nesdev wiki
("INES Mapper 210").

Status codes ($6000 protocol):

  0  passed
  2  $E000, $E800, $F000 didn't switch the PRG banks at $8000, $A000,
     $C000 (each written with bits 6-7 set as well, which aren't theirs)
  3  the eight CHR registers didn't switch their 1 KB banks
  4  CHR bank $E1 wasn't CHR ROM (on a Namco 163 it is name table RAM)
  5  175: the header's vertical mirroring changed after writes to $E000
     and $C000-$DFFF; 340: vertical (1) not selected by $E000
  6  175: with 0 in $C000 the RAM still took a write
  7  175: the 2 KB of RAM doesn't repeat every 2 KB through $6000-$7FFF
  8  340: horizontal mirroring (3)
  9  340: one-screen low (0) and high (2) aren't the two separate tables
 10  340: $C000 switched the RAM off (only the 175 has that)
"""
import os

from mappers3_common import (Asm, HERE, start, ppu_addr, ppu_check, ppu_write,
                             finish, vectors, write_nes)

RTI = 0xFF00
MARK = 0xFF20
TABLES = (0x2000, 0x2400, 0x2800, 0x2C00)


def put(a, addr, value):
    a.lda(value); a.sta(addr)


def mirroring(a, want, fail):
    """Write 1-4 to the four name tables in turn; they must read `want`."""
    for i, t in enumerate(TABLES):
        ppu_write(a, t, i + 1)
    for t, w in zip(TABLES, want):
        ppu_check(a, t, w, fail)


def one_screens(a, fail):
    put(a, 0xE000, 0x00)
    mirroring(a, (4, 4, 4, 4), fail)            # one table everywhere
    put(a, 0xE000, 0x80)
    ppu_write(a, 0x2000, 0x55)
    for t in TABLES:
        ppu_check(a, t, 0x55, fail)
    put(a, 0xE000, 0x40)                        # vertical shows both
    ppu_check(a, 0x2000, 4, fail)               # low is the first,
    ppu_check(a, 0x2400, 0x55, fail)            # high the second


def banks(a):
    put(a, 0xE000, 0xC3); put(a, 0xE800, 0xC5); put(a, 0xF000, 0xC9)
    a.check(0x8000, 0xA3, "fail2")
    a.check(0xA000, 0xA5, "fail2")
    a.check(0xC000, 0xA9, "fail2")
    for i in range(8):
        put(a, 0x8000 + i * 0x800, 0x11 * (i + 1))
    for i in range(8):
        ppu_check(a, i * 0x400, 0x11 * (i + 1), "fail3")
    put(a, 0x9000, 0xE1)
    ppu_check(a, 0x0800, 0xE1, "fail4")


def n175():
    a = start(0xE000)
    banks(a)
    for i in range(4):
        put(a, 0xC000 + i * 0x800, 0xE1)        # (bit 0 keeps the RAM on)
    put(a, 0xE000, 0xC3)                        # horizontal, on a 340
    mirroring(a, (3, 4, 3, 4), "fail5")
    put(a, 0x6010, 0x11)
    put(a, 0xC000, 0x00)
    put(a, 0x6010, 0x22)
    put(a, 0xC000, 0x01)
    a.check(0x6010, 0x11, "fail6")
    put(a, 0x6810, 0x33)
    a.check(0x6010, 0x33, "fail7")
    a.check(0x7810, 0x33, "fail7")
    return finish(a, (2, 3, 4, 5, 6, 7))


def n340():
    a = start(0xE000)
    banks(a)
    put(a, 0xE000, 0x40)
    mirroring(a, (3, 4, 3, 4), "fail5")
    put(a, 0xE000, 0xC0)
    mirroring(a, (2, 2, 4, 4), "fail8")
    one_screens(a, "fail9")
    put(a, 0x6010, 0x11)
    put(a, 0xC000, 0x00)
    put(a, 0x6010, 0x22)
    put(a, 0xC000, 0x01)                        # (so a failure can report)
    a.check(0x6010, 0x22, "fail10")
    return finish(a, (2, 3, 4, 5, 8, 9, 10))


def n340_ines():
    a = Asm(0xE000)
    a.b(0x78, 0xA2, 0xFF, 0x9A)                 # SEI; LDX #$FF; TXS
    put(a, 0xE000, 0xC0)
    mirroring(a, (2, 2, 4, 4), "failed")
    one_screens(a, "failed")
    put(a, 0x6010, 0xA5)
    a.lda(0x00)
    a.lda_abs(0x6010)
    a.cmp(0xA5)
    a.b(0xF0, 0x00)                             # BEQ to the next JMP...
    branch = len(a.code) - 1
    for word, label in ((b"PASSED", None), (b"FAILED", "failed")):
        if label:
            a.code[branch] = a.pc() - (a.org + branch + 1)
            a.label(label)
        put(a, 0xE000, 0x40)
        ppu_addr(a, 0x2042)
        for ch in word:
            put(a, 0x2007, ch)
        here = a.pc()
        a.b(0x4C, here & 0xFF, here >> 8)       # JMP to itself
    return a.done()


def rom(code, mark=0):
    prg = bytearray()
    for bank in range(16):
        b = bytearray(0x2000)
        if bank == 15:
            assert len(code) <= RTI - 0xE000
            b[:len(code)] = code
            b[MARK - 0xE000] = mark
            vectors(b, 0xE000, 0xE000, RTI)
        else:
            b[0] = 0xA0 + bank
        prg += b
    chr_rom = bytearray()
    for bank in range(256):
        chr_rom += bytes([bank]) + bytes(0x3FF)
    return prg, chr_rom


def patch(name, at, value):
    """Change one header byte of a ROM write_nes has written."""
    with open(os.path.join(HERE, name), "r+b") as f:
        f.seek(at)
        f.write(bytes([value]))


def main():
    write_nes("n175.nes", 210, *rom(n175()), vertical=True, submapper=1)
    patch("n175.nes", 10, 0x05)                 # 2 KB of RAM
    write_nes("wrong_header_210.nes", 19, *rom(n175(), 1), vertical=True)
    patch("wrong_header_210.nes", 6, 0x33)      # ...and a battery
    write_nes("n340.nes", 210, *rom(n340()), submapper=2)
    write_nes("n340_ines.nes", 210, *rom(n340_ines()))


if __name__ == "__main__":
    main()
