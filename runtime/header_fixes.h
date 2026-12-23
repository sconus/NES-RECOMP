/* Files known to carry a wrong iNES header (PLAN-compat.md steps 1 and 6).

   A header can name the wrong cartridge board, and then nothing in the
   file says which board it really is. This list does, by the checksum of
   the file's ROM: CRC-32 (zlib's) of the PRG and CHR ROM the header
   lists, without the header, a trainer or anything after them.

   A file is corrected only when the checksum matches AND its header names
   the mapper in the second column, so a correct header (or another
   mistake) is left alone. Used by the recompiler (recomp/rom.c), the
   runtime (cart.c) and recomp.py, which reads the rows below: keep one
   row a line, plain numbers. */
#ifndef NESRECOMP_HEADER_FIXES_H
#define NESRECOMP_HEADER_FIXES_H
#include <stddef.h>
#include <stdint.h>

struct header_fix {
    uint32_t checksum;
    int from, to;       /* the header's mapper; the board's */
    int submapper;
    int nvram;          /* battery RAM in bytes, or -1: as the header says */
    int mirroring;      /* 0 horizontal, 1 vertical, or -1: as the header says */
};

static const struct header_fix header_fixes[] = {
    /* checksum   from   to  sub  nvram  mirroring */
    { 0x5CAA3E61,   11, 144,   0,    -1,   -1 },   /* AGCI 50282 board */
    { 0xC247CC80,   19, 210,   1,  2048,   -1 },   /* Namco 175 */
    { 0x62EF6C79,  232, 232,   1,    -1,   -1 },   /* Quattro on an Aladdin: an */
    { 0x6C040686,    2, 232,   1,    -1,   -1 },   /* old header can't say so */
    { 0xDA430FB3,  113,  79,   0,    -1,   -1 },   /* NINA-03/06: its bit 7 */
    { 0x8EAB381C,  113,  79,   0,    -1,   -1 },   /* isn't mirroring */
    /* Step 6: each run with both headers, broken as the file says and
       right as below. */
    { 0xCFE02ADA,    0,   1,   0,    -1,   -1 },   /* MMC1 (header: none) */
    { 0xBC065FC3,    0,   3,   0,    -1,   -1 },   /* CNROM */
    { 0x1D41CC8C,    0,   3,   0,    -1,    1 },   /* CNROM */
    { 0xA7EF8F80,    0,   4,   0,    -1,   -1 },   /* MMC3 */
    { 0x3F2450EA,    0,  79,   0,    -1,   -1 },   /* Sachen's NINA-03/06 */
    { 0x3E170708,    0, 139,   0,    -1,   -1 },   /* Sachen 8259C, NTSC */
    { 0x58D1F46A,    0, 139,   0,    -1,   -1 },   /* and PAL */
    { 0x7DD0AFC8,    0, 147,   0,    -1,   -1 },   /* Sachen 3018 */
    { 0x6B523BD7,    2,  71,   0,    -1,   -1 },   /* Camerica/Codemasters */
    { 0xCBF4366F,    4, 118,   0,    -1,   -1 },   /* TxSROM */
    { 0x345D3A1A,    7,  11,   0,    -1,    1 },   /* Color Dreams */
    { 0xBEE54426,    7,  79,   0,    -1,    1 },   /* NINA-03/06 */
    { 0x3F15D20D,   16, 153,   0,    -1,   -1 },   /* Bandai LZ93D50, 512 KB */
    { 0xAEBD6549,   33,  48,   0,    -1,   -1 },   /* Taito TC0690, five games */
    { 0x6CDC0CD9,   33,  48,   0,    -1,   -1 },
    { 0x99C395F9,   33,  48,   0,    -1,   -1 },
    { 0xA7B0536C,   33,  48,   0,    -1,   -1 },
    { 0x40C0AD47,   33,  48,   0,    -1,   -1 },
    /* The project's own, for the test suite (tests/make_agci_test.py,
       make_n175_test.py, make_compat_test.py, make_boards_test.py). */
    { 0x9610413B,   11, 144,   0,    -1,   -1 },   /* wrong_header_144.nes */
    { 0x3ABC2951,   19, 210,   1,  2048,   -1 },   /* wrong_header_210.nes */
    { 0x2E3C7FFC,  232, 232,   1,    -1,   -1 },   /* wrong_header_232.nes */
    { 0xE28407C4,    7,  11,   0,    -1,    1 },   /* wrong_header_7.nes */
};

/* zlib's CRC-32, going on from crc (0 to start). Here because the
   recompiler doesn't link zlib. */
static inline uint32_t header_fix_crc(uint32_t crc, const uint8_t *p, size_t n) {
    crc = ~crc;
    while (n--) {
        crc ^= *p++;
        for (int k = 0; k < 8; k++) crc = crc >> 1 ^ (0xEDB88320u & (0u - (crc & 1)));
    }
    return ~crc;
}

/* Is there any row for a header naming this mapper? (If not, there is no
   need to read the whole file for its checksum.) */
static inline int header_fix_possible(int mapper) {
    for (size_t i = 0; i < sizeof header_fixes / sizeof header_fixes[0]; i++)
        if (header_fixes[i].from == mapper) return 1;
    return 0;
}

static inline const struct header_fix *header_fix_find(uint32_t checksum, int mapper) {
    for (size_t i = 0; i < sizeof header_fixes / sizeof header_fixes[0]; i++)
        if (header_fixes[i].checksum == checksum && header_fixes[i].from == mapper)
            return &header_fixes[i];
    return NULL;
}
#endif
