#!/usr/bin/env python3
"""Write the test ROMs of PLAN-compat.md step 3: tc0190.nes (mapper 33),
j87.nes (87), hes.nes (113), txsrom.nes (118), and the Quattro boards'
(232) quattro.nes, quattro_aladdin.nes (submapper 1) and
wrong_header_232.nes (an Aladdin whose iNES 1.0 header can't say so, which
runtime/header_fixes.h corrects); and oam_addr.nes, for the PPU. Run it again to regenerate them.

Each bank of PRG and CHR holds its number; the programs switch banks and
look. What they expect is from the nesdev wiki's page of each mapper.
Results use the blargg $6000 protocol: 0 passed, or the number of the
step that failed (the comments in each program below).
"""
import zlib

from mappers3_common import start, ppu_write, ppu_check, finish, vectors, write_nes

RTI = 0xFF00


def put(a, addr, value):
    a.lda(value); a.sta(addr)


def image(bank_size, banks, code, org, where, id_at, mark=0):
    """PRG: the code in the banks `where` picks, each bank's number at
    offset id_at."""
    prg = bytearray()
    for n in range(banks):
        b = bytearray(bank_size)
        b[id_at] = n
        if where(n):
            assert len(code) < min(id_at, RTI - org)
            b[:len(code)] = code
            b[RTI - org + 1] = mark
            vectors(b, org, org, RTI)
        prg += b
    return prg


def chr_image(size, banks, first=0):
    """CHR: byte 0 of each bank is first + its number, byte 1 the high byte."""
    out = bytearray()
    for n in range(banks):
        b = bytearray(size)
        b[0], b[1] = (first + n) & 0xFF, (first + n) >> 8
        out += b
    return out


def screens(a):
    """$11 at the first nametable and $22 at the second, with $2000 on the
    first and $2C00 on the second (either mirroring does)."""
    ppu_write(a, 0x2000, 0x11)
    ppu_write(a, 0x2C00, 0x22)


def tc0190():
    """512 KB PRG, 512 KB CHR (more than the 1 KB banks reach)."""
    at = 0x1E00
    a = start(0xE000)

    def chr_is(addr, bank, fail):
        ppu_check(a, addr, bank & 0xFF, fail)
        ppu_check(a, addr + 1, bank >> 8, fail)

    a.check(0xC000 + at, 62, "fail2")           # 2: the last 16 KB fixed
    a.check(0xE000 + at, 63, "fail2")
    put(a, 0x8000, 0x25)                        # 3: PRG, 6 bits
    put(a, 0x8001, 0x33)
    a.check(0x8000 + at, 0x25, "fail3")
    a.check(0xA000 + at, 0x33, "fail3")
    put(a, 0x9FFC, 0x07)                        # 4: only A13, A1, A0 count
    put(a, 0x9FF1, 0x09)
    a.check(0x8000 + at, 0x07, "fail4")
    a.check(0xA000 + at, 0x09, "fail4")
    put(a, 0x8002, 0xA1)                        # 5: 2 KB CHR, all 8 bits
    put(a, 0x8003, 0x05)
    chr_is(0x0000, 0x142, "fail5")
    chr_is(0x0400, 0x143, "fail5")
    chr_is(0x0800, 0x00A, "fail5")
    chr_is(0x0C00, 0x00B, "fail5")
    for i, bank in enumerate((0x81, 0x42, 0xC3, 0x24)):     # 6: 1 KB CHR
        put(a, (0xA000, 0xA001, 0xA002, 0xBFFF)[i], bank)
    for i, bank in enumerate((0x81, 0x42, 0xC3, 0x24)):
        chr_is(0x1000 + i * 0x400, bank, "fail6")
    chr_is(0x0000, 0x142, "fail6")
    put(a, 0x8000, 0x07)                        # 7: bit 6: 0 vertical
    screens(a)
    ppu_check(a, 0x2400, 0x22, "fail7")
    ppu_check(a, 0x2800, 0x11, "fail7")
    put(a, 0x8000, 0x47)                        # 8: 1 horizontal, same bank
    ppu_check(a, 0x2400, 0x11, "fail8")
    ppu_check(a, 0x2800, 0x22, "fail8")
    a.check(0x8000 + at, 0x07, "fail8")
    for addr in (0xC000, 0xC001, 0xC002, 0xE000, 0xE001):   # 9: nothing there
        put(a, addr, 0x02)
    a.check(0x8000 + at, 0x07, "fail9")
    a.check(0xA000 + at, 0x09, "fail9")
    chr_is(0x0000, 0x142, "fail9")
    chr_is(0x1000, 0x81, "fail9")
    ppu_check(a, 0x2400, 0x11, "fail9")
    code = finish(a, range(2, 10))
    write_nes("tc0190.nes", 33, image(0x2000, 64, code, 0xE000, lambda n: n == 63, at),
              chr_image(0x400, 512))


def j87():
    """32 KB PRG, 32 KB CHR. The program's own $6000 statuses are register
    writes too, so each step writes the bank it looks at."""
    a = start(0x8000)
    for fail, addr, value, bank in (("fail2", 0x6000, 1, 2),    # bit 0: high
                                    ("fail3", 0x6000, 2, 1),    # bit 1: low
                                    ("fail4", 0x7FFF, 3, 3),    # to $7FFF
                                    ("fail5", 0x6ABC, 0xFC, 0),  # other bits
                                    ("fail5", 0x7000, 0xFD, 2)):
        put(a, addr, value)
        ppu_check(a, 0x0000, 0xC0 + bank, fail)
    put(a, 0x8000, 2)                           # 6: nothing at $8000
    ppu_check(a, 0x0000, 0xC2, "fail6")
    screens(a)                                  # 7: the header's: vertical
    ppu_check(a, 0x2400, 0x22, "fail7")
    ppu_check(a, 0x2800, 0x11, "fail7")
    code = finish(a, range(2, 8))
    write_nes("j87.nes", 87, image(0x8000, 1, code, 0x8000, lambda n: True, 0x7E00),
              chr_image(0x2000, 4, 0xC0), vertical=True)


def hes():
    """256 KB PRG and 128 KB CHR, the most the board takes."""
    at = 0xFE00
    a = start(0x8000)

    def want(prg, chr_, fail):
        a.check(at, prg, fail)
        ppu_check(a, 0x0000, 0xC0 + chr_, fail)

    want(0, 0, "fail2")                         # 2: power-on
    put(a, 0x4100, 0x28); want(5, 0, "fail3")   # 3: bits 3-5, PRG
    put(a, 0x4100, 0x45); want(0, 13, "fail4")  # 4: bit 6 and 0-2, CHR
    put(a, 0x5F00, 0x3A); want(7, 2, "fail5")   # 5: any address with A8
    put(a, 0x4200, 0x45)                        # 6: not without A8,
    put(a, 0x8000, 0x45); want(7, 2, "fail6")   #    nor at $8000
    put(a, 0x4100, 0x80)                        # 7: bit 7: 1 vertical
    screens(a)
    ppu_check(a, 0x2400, 0x22, "fail7")
    ppu_check(a, 0x2800, 0x11, "fail7")
    want(0, 0, "fail7")
    put(a, 0x4100, 0x00)                        # 8: 0 horizontal
    ppu_check(a, 0x2400, 0x11, "fail8")
    ppu_check(a, 0x2800, 0x22, "fail8")
    code = finish(a, range(2, 9))
    write_nes("hes.nes", 113, image(0x8000, 8, code, 0x8000, lambda n: True, at - 0x8000),
              chr_image(0x2000, 16, 0xC0))


def txsrom():
    """128 KB PRG, 128 KB CHR. t is the four nametables, each $11 (the
    first) or $22 (the second)."""
    at = 0x1E00
    a = start(0xE000)

    def reg(select, value):
        put(a, 0x8000, select); put(a, 0x8001, value)

    def tables(t, fail):
        for i, n in enumerate(t):
            ppu_check(a, 0x2000 + i * 0x400, (0x11, 0x22)[n], fail)

    reg(0, 0x04); reg(1, 0x86)                  # 2: R0, R1: two each
    screens(a)
    tables((0, 0, 1, 1), "fail2")
    reg(0, 0x84); reg(1, 0x06)
    tables((1, 1, 0, 0), "fail2")
    put(a, 0xA000, 0); tables((1, 1, 0, 0), "fail3")    # 3: $A000 does nothing
    put(a, 0xA000, 1); tables((1, 1, 0, 0), "fail3")
    for i, v in enumerate((0x90, 0x11, 0x92, 0x93)):    # 4: R2-R5 don't count
        reg(2 + i, v)                                   #    while at $1000
    tables((1, 1, 0, 0), "fail4")
    ppu_check(a, 0x0000, 0x04, "fail5")         # 5: bit 7 isn't a CHR bank's
    ppu_check(a, 0x0400, 0x05, "fail5")
    ppu_check(a, 0x0800, 0x06, "fail5")
    ppu_check(a, 0x1000, 0x10, "fail5")
    ppu_check(a, 0x1400, 0x11, "fail5")
    put(a, 0x8000, 0x80)                        # 6: the halves swapped: they
    tables((1, 0, 1, 1), "fail6")               #    count, one each
    ppu_check(a, 0x0000, 0x10, "fail6")
    ppu_check(a, 0x1000, 0x04, "fail6")
    ppu_write(a, 0x2000, 0x44)                  # 7: writes go there too
    put(a, 0x8000, 0x00)
    ppu_check(a, 0x2000, 0x44, "fail7")
    ppu_check(a, 0x2800, 0x11, "fail7")
    reg(6, 3)                                   # 8: the MMC3's PRG banks
    a.check(0x8000 + at, 3, "fail8")
    put(a, 0x8000, 0x46)
    a.check(0xC000 + at, 3, "fail8")
    a.check(0x8000 + at, 14, "fail8")
    code = finish(a, range(2, 9))
    write_nes("txsrom.nes", 118, image(0x2000, 16, code, 0xE000, lambda n: n == 15, at),
              chr_image(0x400, 128))


def quattro(name, submapper, swapped, mark):
    """256 KB PRG: four blocks of four 16 KB banks, the program in all."""
    low, high = 0xBE00, 0xFE00
    a = start(0xC000)

    def want(block, page, fail):
        if swapped:
            block = (0, 2, 1, 3)[block]
        a.check(low, block * 4 + page, fail)
        a.check(high, block * 4 + 3, fail)

    want(0, 0, "fail2")                         # 2: power-on
    put(a, 0xC000, 2); want(0, 2, "fail3")      # 3: the page, from $C000 up
    put(a, 0xF123, 1); want(0, 1, "fail3")
    put(a, 0x8000, 0x08); want(1, 1, "fail4")   # 4: block 1 (Aladdin: 2)
    put(a, 0xBFFF, 0x10); want(2, 1, "fail5")   # 5: block 2 (Aladdin: 1)
    put(a, 0x9000, 0x18); want(3, 1, "fail6")   # 6: block 3
    put(a, 0xC000, 0xFC); want(3, 0, "fail7")   # 7: other bits don't count
    put(a, 0x8000, 0xE7); want(0, 0, "fail7")
    screens(a)                                  # 8: the header's: vertical
    ppu_check(a, 0x2400, 0x22, "fail8")
    ppu_check(a, 0x2800, 0x11, "fail8")
    code = finish(a, range(2, 9))
    prg = image(0x4000, 16, code, 0xC000, lambda n: True, low - 0x8000, mark)
    write_nes(name, 232, prg, b"", vertical=True, submapper=submapper)
    return "%08X" % zlib.crc32(prg)


def oam_addr():
    """While drawing, the PPU sets the sprite address ($2003) to 0 on every
    line (nesdev wiki, "PPU registers"). Page 2 holds 0-255."""
    a = start(0x8000)

    def vblank():
        a.lda_abs(0x2002)
        a.b(0x2C, 0x02, 0x20, 0x10, 0xFB)       # BIT $2002; BPL back

    def copy_after(mask):
        """Leave the address at 4, let two frames pass, copy page 2."""
        vblank()
        put(a, 0x2001, 0)
        put(a, 0x2003, 0)
        for _ in range(4):
            put(a, 0x2004, 0xF0)
        put(a, 0x2001, mask)
        vblank(); vblank()
        put(a, 0x4014, 2)
        put(a, 0x2001, 0)

    def sprite_is(at, value, fail):
        put(a, 0x2003, at)
        a.lda_abs(0x2004); a.cmp(value); a.bne(fail)

    a.b(0xA2, 0, 0x8A, 0x9D, 0x00, 0x02, 0xE8, 0xD0, 0xF9)     # page 2: 0-255
    vblank(); vblank()
    copy_after(0x18)                            # 2: drawing: back to 0
    sprite_is(0, 0, "fail2")
    sprite_is(5, 5, "fail2")
    copy_after(0x00)                            # 3: not drawing: still 4
    sprite_is(4, 0, "fail3")
    sprite_is(0, 252, "fail3")
    code = finish(a, (2, 3))
    write_nes("oam_addr.nes", 0, image(0x8000, 1, code, 0x8000, lambda n: True, 0x7E00), b"")


def main():
    oam_addr()
    tc0190()
    j87()
    hes()
    txsrom()
    quattro("quattro.nes", None, False, 0)
    quattro("quattro_aladdin.nes", 1, True, 1)
    print("wrong_header_232.nes's checksum:", quattro("wrong_header_232.nes", None, True, 2))


if __name__ == "__main__":
    main()
