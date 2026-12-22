/* nesrecomp runtime: American/Japanese (NTSC) or European (PAL) timing
   (PLAN-compat.md step 4). Facts from the nesdev wiki ("Cycle reference
   chart", "PAL video", "APU Noise", "APU DMC", "APU Frame Counter").

              NTSC                        PAL
     CPU      1.789773 MHz                1.662607 MHz
     PPU      3 dots a CPU cycle          3.2 dots a CPU cycle
     frame    262 lines, 60.0988 a sec    312 lines, 50.0070 a sec
              one dot short every other   always the same length
              frame while drawing
     sound    its own tables of noise periods, DMC rates and frame
              counter steps in each (apu.c)

   Not modelled: PAL's black border (the top line and 2 pixels each side),
   and that sprite memory can only be written in vblank's first 24 lines.
   Decided once, before the game starts (region_choose). */
#ifndef NESRECOMP_REGION_H
#define NESRECOMP_REGION_H
#include <stdint.h>

extern int pal;                     /* 1 with European timing */

enum { REGION_AUTO, REGION_NTSC, REGION_PAL };
/* `asked` is --region's choice. REGION_AUTO goes by a NES 2.0 header, or,
   as older headers don't say, by the region in the file's name:
   "(Europe)", "(E)", "(PAL)"... but not "(USA, Europe)". A disk or music
   file is always NTSC. */
void region_choose(int asked, const char *path);
int region_name_is_pal(const char *path);

/* PPU dots since power-on at the start of CPU cycle c, and the first CPU
   cycle by whose start d dots have gone. */
static inline uint64_t cycle_dots(uint64_t c) { return pal ? c * 16 / 5 : c * 3; }
static inline uint64_t dots_cycle(uint64_t d) { return pal ? (d * 5 + 15) / 16 : (d + 2) / 3; }

/* A frame lasts FRAME_NUM / FRAME_DEN seconds. */
#define FRAME_NUM (pal ? 6448 : 655171)
#define FRAME_DEN (pal ? 322445 : 39375000)

#endif
