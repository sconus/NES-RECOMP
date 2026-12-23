#!/usr/bin/env python3
"""Write the test ROMs of PLAN-compat.md step 6: tc0690.nes (mapper 48),
jump2.nes (153), sachen3018.nes (147), sachen8259a/b/c.nes (141, 138,
139), datach.nes (16 with CHR RAM), and wrong_header_7.nes (a Color Dreams
board whose header says mapper 7 and the wrong mirroring, which
runtime/header_fixes.h corrects). Run it again to regenerate them.

Made like make_compat_test.py's: each bank holds its number, what the
programs expect is from the nesdev wiki's page of each mapper, and results
use the blargg $6000 protocol: 0 passed, or the number of the step that
failed (the comments in each program).
"""
import os
import zlib

from mappers3_common import HERE, start, ppu_write, ppu_check, finish, write_nes
from make_compat_test import put, image, chr_image, screens


def patch(name, at, value):
    """Change one byte of the file tests/NAME."""
    with open(os.path.join(HERE, name), "r+b") as f:
        f.seek(at)
        f.write(bytes([value]))


def tables(a, t, fail):
    """The four nametables are $11 (the first) or $22 (the second)."""
    for i, n in enumerate(t):
        ppu_check(a, 0x2000 + i * 0x400, (0x11, 0x22)[n], fail)


def bank_code(a, bank, fail):
    """Code that differs from bank to bank, right after a switch: LDA #n,
    n being the bank it is in (number_banks fills it in)."""
    a.label("bank code")
    a.lda(0)
    a.cmp(bank)
    a.bne(fail)


def number_banks(a, prg):
    at = a.labels["bank code"] - 0x8000 + 1
    for n in range(len(prg) // 0x8000):
        prg[n * 0x8000 + at] = n


VERTICAL, HORIZONTAL = (0, 1, 0, 1), (0, 0, 1, 1)


def back(a, op, label):
    """A short branch to a label already placed."""
    a.b(op, (a.labels[label] - (a.pc() + 2)) & 0xFF)


def tc0690():
    """512 KB PRG and CHR. $10 counts IRQs; $11-$12 is where the last one
    interrupted the program."""
    at = 0x1E00
    a = start(0xE000)
    waits = []

    def vblank():
        """Wait for the start of the next vertical blank."""
        n = "vblank%d" % len(waits)
        waits.append(n)
        a.lda_abs(0x2002)
        a.label(n)
        a.b(0x2C, 0x02, 0x20)                   # BIT $2002
        back(a, 0x10, n)                        # BPL

    def irqs(n, fail):
        a.b(0xA5, 0x10)                         # LDA $10
        a.cmp(n)
        a.bne(fail)

    def cli_sei():
        a.b(0x58, 0xEA, 0xEA, 0x78)             # CLI, NOP, NOP, SEI

    put(a, 0x8000, 0x25); put(a, 0x8001, 0x33)  # 2: the TC0190's banks
    a.check(0x8000 + at, 0x25, "fail2")
    a.check(0xA000 + at, 0x33, "fail2")
    a.check(0xC000 + at, 62, "fail2")
    put(a, 0x8002, 0xA1); put(a, 0x8003, 0x05)
    for i in range(4):
        put(a, 0xA000 + i, 0x41 + i)
    ppu_check(a, 0x0000, 0x42, "fail2"); ppu_check(a, 0x0001, 0x01, "fail2")
    ppu_check(a, 0x0C00, 0x0B, "fail2")
    for i in range(4):
        ppu_check(a, 0x1000 + i * 0x400, 0x41 + i, "fail2")
    put(a, 0xE000, 0xBF)                        # 3: mirroring at $E000
    screens(a)
    tables(a, VERTICAL, "fail3")
    put(a, 0xFFFC, 0x40); tables(a, HORIZONTAL, "fail3")
    put(a, 0x8000, 0x07); tables(a, HORIZONTAL, "fail4")    # 4: not at $8000
    a.check(0x8000 + at, 0x07, "fail4")
    a.check(0xA000 + at, 0x33, "fail4")

    # 5: the IRQ: a latch of 20, inverted, counts from the line before the
    # picture to line 19. The NOPs find where in the line it comes.
    put(a, 0x4017, 0x40)                        # no IRQs from the APU
    a.lda(0); a.b(0x85, 0x10)
    vblank(); vblank()
    put(a, 0x2000, 0x08)                        # sprites at $1000: A12
    put(a, 0x2001, 0x18)
    vblank()
    put(a, 0xC000, 20 ^ 0xFF)
    put(a, 0xC001, 0); put(a, 0xC002, 0)
    a.b(0x58)
    a.b(0xA2, 3, 0xA0, 0)                       # LDX #3; LDY #0
    a.label("wait")
    a.b(0x88); back(a, 0xD0, "wait")            # DEY; BNE
    a.b(0xCA); back(a, 0xD0, "wait")            # DEX; BNE
    a.label("slide")
    a.b(*[0xEA] * 700)
    a.b(0x78)
    irqs(1, "fail5")
    a.label("where")
    a.b(0xA5, 0x12); a.cmp(0); a.bne("fail5")   # (patched below)
    a.b(0xA5, 0x11); a.cmp(0); a.bne("fail6")   # 6: 4 cycles after an MMC3's
    # 7: disabled with $C003 there is none.
    a.lda(0); a.b(0x85, 0x10)
    put(a, 0xC000, 0xF0); put(a, 0xC001, 0); put(a, 0xC002, 0); put(a, 0xC003, 0)
    a.b(0x58); vblank(); vblank(); a.b(0x78)
    irqs(0, "fail7")
    # 8: one that waits (I set) comes at CLI; with the picture off, only it.
    # 9: $C000, $C001 and $C003 each take it back.
    for fail, reg, n in (("fail8", None, 1), ("fail9", 0xC000, 0),
                         ("fail9", 0xC001, 0), ("fail9", 0xC003, 0)):
        a.lda(0); a.b(0x85, 0x10)
        put(a, 0x2001, 0x18)
        put(a, 0xC000, 0xF0); put(a, 0xC001, 0); put(a, 0xC002, 0)
        vblank(); vblank()
        put(a, 0x2001, 0x00)
        if reg:
            put(a, reg, 0xF0)
        cli_sei()
        irqs(n, fail)
        put(a, 0xC003, 0)
    code = finish(a, range(2, 10))
    irq = a.pc()
    code += bytes([0xE6, 0x10,                  # INC $10
                   0xBA, 0xBD, 0x02, 0x01, 0x85, 0x11,      # TSX; the pushed PC
                   0xBD, 0x03, 0x01, 0x85, 0x12,
                   0x8D, 0x03, 0xC0, 0x40])     # STA $C003; RTI
    code = bytearray(code)
    stop = a.labels["slide"] + TC0690_NOPS
    w = a.labels["where"] - 0xE000
    code[w + 3], code[w + 3 + 9] = stop >> 8, stop & 0xFF
    prg = image(0x2000, 64, bytes(code), 0xE000, lambda n: n == 63, at)
    prg[-2:] = bytes([irq & 0xFF, irq >> 8])
    write_nes("tc0690.nes", 48, prg, chr_image(0x400, 512))


# How many of tc0690()'s NOPs run before its IRQ. An MMC3's would come 2
# earlier (4 cycles).
TC0690_NOPS = 379


def jump2():
    """512 KB PRG: the program in the last 16 KB of both halves."""
    low, high, code_at = 0xBE00, 0xFE00, 0xFD00
    a = start(0xC000)

    def on():
        """The $6000 RAM on, and the protocol's bytes in it again."""
        put(a, 0x800D, 0x20)
        a.lda(0x80); a.sta(0x6000)
        for i, v in enumerate((0xDE, 0xB0, 0x61, 0x00)):
            a.lda(v); a.sta(0x6001 + i)

    def want(bank, fail):
        a.check(low, bank, fail)
        a.check(high, bank | 15, fail)
        a.jsr(code_at)                          # LDA #its bank; RTS
        a.cmp(bank | 15)
        a.bne(fail)

    on()
    a.check(0x7000, 0xFF, "fail2")              # 2: new RAM isn't zeros, and
    put(a, 0x7000, 0x55)                        #    keeps what is written
    a.check(0x7000, 0x55, "fail2")
    put(a, 0x800D, 0x00); put(a, 0x7000, 0x66)  # 3: only when it is on
    put(a, 0x800D, 0x20)
    a.check(0x7000, 0x55, "fail3")
    want(0, "fail4")                            # 4: power-on
    put(a, 0x8008, 0x05); want(5, "fail5")      # 5: the bank at $8000
    for i in range(4):                          # 6: the half, $C000 too
        put(a, 0x8000 + i, 0xFF)
    want(21, "fail6")
    put(a, 0x8008, 0xF7); want(23, "fail6")
    for i in range(4):
        put(a, 0xFFF0 + i, 0xFE)                #    at any address
    want(7, "fail6")
    for i in range(8):                          # 7: CHR RAM never switches
        ppu_write(a, i * 0x400, 0xA0 + i)
    for i in range(8):
        put(a, 0x8000 + i, 0x08)
    for i in range(8):
        ppu_check(a, i * 0x400, 0xA0 + i, "fail7")
    want(7, "fail7")
    put(a, 0x8009, 0); screens(a)               # 8: mirroring
    tables(a, VERTICAL, "fail8")
    put(a, 0x8009, 1); tables(a, HORIZONTAL, "fail8")
    code = finish(a, range(2, 9))
    prg = image(0x4000, 32, code, 0xC000, lambda n: n & 15 == 15, low - 0x8000)
    for n in (15, 31):
        at = n * 0x4000 + code_at - 0xC000
        prg[at:at + 3] = bytes([0xA9, n, 0x60])
    write_nes("jump2.nes", 153, prg, b"")
    patch("jump2.nes", 6, 0x92)                 # with a battery


def sachen3018():
    """128 KB PRG and CHR, the program in every bank."""
    at = 0xFE00
    a = start(0x8000)

    def want(prg, chr_, fail):
        a.check(at, prg, fail)
        ppu_check(a, 0x0000, 0xC0 + chr_, fail)

    want(0, 0, "fail2")                         # 2: power-on
    put(a, 0x4102, 0x04)                        # 3: PRG: bit 2 low, 7 high
    bank_code(a, 1, "fail3")
    want(1, 0, "fail3")
    put(a, 0x4102, 0x80); want(2, 0, "fail3")
    put(a, 0x4102, 0x57); want(1, 10, "fail4")  # 4: CHR: bits 3-6
    put(a, 0x5FFE, 0xAB); want(2, 5, "fail5")   # 5: any address like it
    put(a, 0x7FFE, 0x2C); want(1, 5, "fail5")
    for addr in (0x4100, 0x4103, 0x5202, 0x6802, 0x8102):   # 6: and no other
        put(a, addr, 0xFB)
    want(1, 5, "fail6")
    put(a, 0xFFF2, 0xF8); want(2, 1, "fail7")   # 7: at $C102 up the ROM's
    screens(a)                                  #    byte, $8C, is ANDed in
    tables(a, VERTICAL, "fail8")                # 8: the header's mirroring
    code = finish(a, range(2, 9))
    prg = image(0x8000, 4, code, 0x8000, lambda n: True, at - 0x8000)
    for n in range(4):
        prg[n * 0x8000 + 0x7FF2] = 0x8C
    number_banks(a, prg)
    write_nes("sachen3018.nes", 147, prg, chr_image(0x2000, 16, 0xC0), vertical=True)


def sachen8259(name, mapper, shift):
    """256 KB PRG, the program in every bank; 128, 256 or 512 KB CHR."""
    at = 0xFE00
    a = start(0x8000)

    def reg(r, value, lo=0x4100, hi=0x4101):
        put(a, lo, r); put(a, hi, value)

    def chr_are(banks, fail):
        """The 2 KB banks' numbers before the shift."""
        for i, bank in enumerate(banks):
            bank = bank << shift | i & ((1 << shift) - 1)
            ppu_check(a, i * 0x800, bank, fail)
            ppu_check(a, i * 0x800 + 1, 0, fail)

    a.check(at, 0, "fail2")                     # 2: power-on
    chr_are((0, 0, 0, 0), "fail2")
    reg(5, 3); bank_code(a, 3, "fail3")         # 3: PRG, 3 bits
    a.check(at, 3, "fail3")
    reg(0xFD, 0xFE); a.check(at, 6, "fail3")
    for i, v in enumerate((3, 6, 1, 4)):        # 4: CHR, the low bits
        reg(i, v | 0xF8)                        #    (3 of them)
    chr_are((3, 6, 1, 4), "fail4")
    reg(4, 0xFD)                                # 5: and the high ones
    chr_are((43, 46, 41, 44), "fail5")
    reg(2, 7, 0x5FFE, 0x5FFF); chr_are((43, 46, 47, 44), "fail6")   # 6: other
    reg(3, 0, 0x7FFE, 0x7FFF); chr_are((43, 46, 47, 40), "fail6")   #    addresses
    put(a, 0x4200, 5); put(a, 0x4201, 0)        #    and ones that aren't
    put(a, 0x8100, 5); put(a, 0x8101, 0)
    a.check(at, 6, "fail6")
    chr_are((43, 46, 47, 40), "fail6")
    reg(7, 0); screens(a)                       # 7: mirroring
    tables(a, VERTICAL, "fail7")
    reg(7, 2); tables(a, HORIZONTAL, "fail7")
    reg(7, 4); tables(a, (0, 1, 1, 1), "fail7")
    reg(7, 6); tables(a, (0, 0, 0, 0), "fail7")
    reg(7, 4); ppu_write(a, 0x2C00, 0x33)       #    writes go there too
    ppu_check(a, 0x2400, 0x33, "fail7")
    ppu_check(a, 0x2000, 0x11, "fail7")
    ppu_write(a, 0x2C00, 0x22)
    reg(7, 3); tables(a, VERTICAL, "fail8")     # 8: the simple mode
    chr_are((43, 43, 43, 43), "fail8")
    code = finish(a, range(2, 9))
    prg = image(0x8000, 8, code, 0x8000, lambda n: True, at - 0x8000)
    number_banks(a, prg)
    write_nes(name, mapper, prg, chr_image(0x800, 64 << shift))


def datach():
    """32 KB PRG, CHR RAM. Battle Rush writes $8000-$8003 for a clock."""
    a = start(0xC000)
    for i in range(8):
        ppu_write(a, i * 0x400, 0xA0 + i)
    for value in (0x00, 0x08):                  # 2, 3: nothing switches
        for i in range(8):
            put(a, 0x8000 + i, value)
        for i in range(8):
            ppu_check(a, i * 0x400, 0xA0 + i, "fail3" if value else "fail2")
    code = finish(a, (2, 3))
    write_nes("datach.nes", 16, image(0x4000, 2, code, 0xC000, lambda n: n == 1, 0x3E00), b"")


def wrong_header():
    """64 KB PRG and CHR for a Color Dreams board, with vertical mirroring."""
    at, ff = 0xFE00, 0xFE10
    a = start(0x8000)
    a.check(at, 0, "fail2")
    ppu_check(a, 0x0000, 0xC0, "fail2")
    put(a, ff, 0x51)                            # 2: CHR 5, PRG 1
    a.check(at, 1, "fail2")
    ppu_check(a, 0x0000, 0xC5, "fail2")
    screens(a)                                  # 3: the row's mirroring
    tables(a, VERTICAL, "fail3")
    code = finish(a, (2, 3))
    prg = image(0x8000, 2, code, 0x8000, lambda n: True, at - 0x8000)
    for n in range(2):
        prg[n * 0x8000 + ff - 0x8000] = 0xFF
    chr_ = chr_image(0x2000, 8, 0xC0)
    write_nes("wrong_header_7.nes", 7, prg, chr_)
    print("wrong_header_7.nes's checksum: %08X" % zlib.crc32(bytes(prg) + bytes(chr_)))


def main():
    tc0690()
    jump2()
    sachen3018()
    sachen8259("sachen8259a.nes", 141, 1)
    sachen8259("sachen8259b.nes", 138, 0)
    sachen8259("sachen8259c.nes", 139, 2)
    datach()
    wrong_header()


if __name__ == "__main__":
    main()
