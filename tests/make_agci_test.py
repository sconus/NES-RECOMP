#!/usr/bin/env python3
"""Write tests/agci_switch.nes: an AGCI 50282 (mapper 144) test made for
nesrecomp (PLAN-compat.md step 1), and tests/wrong_header_144.nes: the
same ROM data (but for one byte that makes its checksum its own) under a
header that says mapper 11, which runtime/header_fixes.h corrects. Run it
again to regenerate the ROMs.

128 KB PRG (four 32 KB banks) and 128 KB CHR ROM (sixteen 8 KB banks).
Every PRG bank holds the same program at $8000, so it carries on after a
switch; byte $FFF0 of each bank holds its number, and byte 0 of each CHR
bank holds $C0 + its number. From the nesdev wiki ("INES Mapper 144"):
one register at $8000-$FFFF, CCCC ..PP, which gets the ROM's byte there
AND (the value OR 1): the ROM's bit 0 always wins.

Results use the blargg $6000 protocol; status codes:

  0  passed
  2  $02 written where the ROM has $FF didn't give PRG 3 (bit 0 comes
     from the ROM; a plain mapper 11 gives 2)
  3  $FF written where the ROM has $20 didn't give PRG 0, CHR 2 (the
     other bits conflict too)
  4  $13 written where the ROM has $FE didn't give PRG 2, CHR 1
  5  $50 written where the ROM has $FF didn't give PRG 1, CHR 5
"""
from mappers3_common import start, ppu_check, finish, vectors, write_nes

ID = 0xFFF0
RTI = 0xFF00
ROM_FF, ROM_20, ROM_FE = 0xFF10, 0xFF11, 0xFF12     # what the ROM has there
MARK = 0xFF20                                       # tells the two ROMs apart


def program():
    a = start(0x8000)

    def step(addr, value, prg, chr_, fail):
        a.lda(value); a.sta(addr)
        a.check(ID, prg, fail)
        ppu_check(a, 0x0000, 0xC0 + chr_, fail)

    step(ROM_FF, 0x02, 3, 0, "fail2")
    step(ROM_20, 0xFF, 0, 2, "fail3")
    step(ROM_FE, 0x13, 2, 1, "fail4")
    step(ROM_FF, 0x50, 1, 5, "fail5")
    return finish(a, (2, 3, 4, 5))


def rom(mark):
    code = program()
    prg = bytearray()
    for bank in range(4):
        b = bytearray(0x8000)
        b[:len(code)] = code
        b[ID - 0x8000] = bank
        b[ROM_FF - 0x8000] = 0xFF
        b[ROM_20 - 0x8000] = 0x20
        b[ROM_FE - 0x8000] = 0xFE
        b[MARK - 0x8000] = mark
        vectors(b, 0x8000, 0x8000, RTI)
        prg += b
    chr_rom = bytearray()
    for bank in range(16):
        c = bytearray(0x2000)
        c[0] = 0xC0 + bank
        chr_rom += c
    return prg, chr_rom


def main():
    write_nes("agci_switch.nes", 144, *rom(0))
    write_nes("wrong_header_144.nes", 11, *rom(1))


if __name__ == "__main__":
    main()
