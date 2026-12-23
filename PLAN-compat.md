# Plan: fixes from the compatibility test

Goal: fix what the December 21, 2026 smoke test found (1,745 different
files: 1,615 reach a picture, 11 load with a problem, 119 show nothing).
The results are in `../nes-compat-results/`.

Each suspected cause was checked first, in scratch copies, before this
plan was written.

## What the checks found

| Game | The guess | What is true |
|---|---|---|
| Death Race | a bug in mapper 11 | **Proven: it is mapper 144.** Same board, but bit 0 of the register always comes from the ROM. The header says 11. With that rule it shows its credits. |
| Family Circuit '91 | mapper 210 | **Proven.** The header says 19. With 210's rules the picture is clean. |
| Double Dragon III (Europe) | an unknown opcode | **European timing.** Its work between pictures doesn't fit in a US frame, so it is interrupted in the middle of a bank switch and derails. With a European-length frame (312 lines) it ran 6,000 frames. |
| Famicom Jump II | mapper 153 | **Half proven.** It is 512 KB, and our mapper 16 reaches only 256 KB. With 153's banks it starts, then stops in its sound code. The rest of the cause isn't known. |
| Family Tennis | mapper 206 | **Not that.** 206's rules give exactly the same picture at 4 points out of 4. The crowd is whole heads, so it may just look like that. Compare with a video of the real game. |
| Stadium Events | a bad dump | **Yes, a bad dump.** Ordinary controller code at `$8000` has bit 4 flipped in many bytes. Nothing to fix. |
| Datach Battle Rush | scrambled text | **Not settled.** The title reads "BATTLE RUSH", with stray marks around it, on a striped background. To check in step 6. |
| Slow builds | 10 builds at once | **Not that.** Donkey Kong Classics, one compile alone, still took over 2 minutes, in the C compiler's register coalescer. All its code is one very large C function. |

## Why the order changes

Death Race and Family Circuit '91 have headers that name the wrong
board. Adding the right mapper doesn't help until something says "this
file is really a 144". So the header corrections, last on the first
list, come first.

## Decisions

1. **A list of known wrong headers, by checksum** (recommended). Only a
   checksum and the right mapper number, no game names. In the Zapper
   plan a checksum list was turned down because a key did the job; here
   nothing else can tell these files apart. A correct header is never
   changed.
2. **European timing** (recommended as its own step, later). It also
   makes European games run at their real speed: 50 pictures a second
   instead of 60. About 164 files in the test have European names. An
   old header can't say "European", so the choice would come from an
   NES 2.0 header, the list above, or a setting.

## Steps

### 1. Header corrections, with mappers 144 and 210 (done)
The list, read the same way by `recomp.py`, `recomp/rom.c` and
`runtime/cart.c`; mapper 144 (from 11) and 210 (from 19).
Fixes Death Race and Family Circuit '91.

Done, following the nesdev wiki's pages for both boards:
- **The list** is `runtime/header_fixes.h`: a checksum (CRC-32 of the
  ROM without its header), the mapper the header names, the right one,
  its submapper, and a RAM size when the header's is wrong. A file must
  match the checksum and the wrong mapper to be corrected. The runtime
  says so when it corrects one.
- **144** is mapper 11 where the ROM's bit 0 always wins.
- **210** is the Namco 175 and 340: the 163's banks without its sound,
  IRQ and ROM name tables. The wiki says Family Circuit '91 relies on
  its 2 KB of RAM repeating, so the list gives it 2 KB.
- A state saved while a game ran as the wrong board is refused as
  another game's. Other games' saved states still load.

Checks: six test ROMs (`make_agci_test.py`, `make_n175_test.py`), two of
them with wrong headers on purpose; 8 more header cases (27 of 27).
`make test-all`'s suites: 236 of 237, the one failure the known test28;
every earlier file still recompiles to the same C. Breaks: 14 of 14
caught, after two weak checks were fixed. `check_record.py` couldn't run
since the project moved into a folder with a space in its name: fixed.

The games: Death Race reaches its credits and Family Circuit '91 a clean
title. Of 1,953 ROM files, only those two games (three files) are read
differently now. 27 other mapper 11 and 19 games were rerun with the
same picture as before; 37 slow to build weren't rerun.
Counts now: 1,617 Intro, 10 Loads, 118 Nothing.

To look at in step 6: the wiki lists more mapper 210 games often marked
19, and six of them are in the ROM folder that way (Chibi Maruko-chan,
Famista '91 to '94, Heisei Tensai Bakabon). They reach a picture today;
whether they play right as 19 isn't known.

### 2. The .missed files out of the ROM folder (done)
Asked for on December 21, 2026. The app keeps each game's `.missed` file
(its notes on code it had to interpret) in its own folder, with the
game's build: `~/Library/Application Support/NES RECOMP` on the Mac, its
equivalent on Windows. `.sav` files and save states stay beside the ROM.
- The first time a game is played, a `.missed` file beside its ROM is
  copied to the new place. The old file is never changed or deleted.
- `--files-at` moves all of them together today, so the runtime needs a
  way to say where the `.missed` file alone goes.
- `make game` and the test suite keep working as they do now.
- Checks: nothing new appears in the ROM folder; old notes are used;
  saves and states don't move; removing a game from the library.

Done:
- The app keeps them as `NAME.CHECKSUM.missed` in its build folder. The
  checksum is the ROM file's: `Game (U).nes` and `Game [U].nes` build
  under one NAME, and their notes must not mix.
- The runtime's new `--missed-at P` moves the `.missed` file alone;
  `--files-at` works as before (`make game` and the suites use neither
  or only that one).
- An old file is copied when the game is next built or played from the
  app, only if the app has none yet, and is left as it was.
- Removing a game from the shelf keeps its notes, as before.
- A game run by hand, without the app, still writes beside its ROM.

Checks: new ones in `check_app.py` and `check_standalone.py`; 12 breaks
of 12 caught, the control clean. The full test ROM suite passes but for
the known test28, as do the recording, menu and title suites; save
states were run on a sample. `check_standalone.py` had one check that
failed on a folder with a space in its name: fixed.

### 3. Mappers 33, 87, 113, 118 and 232 (done)
33 files in the test. Their headers name these mappers; whether each header
is right shows when they run.

Done, from the nesdev wiki's page of each. The 33 files are 32 different
ones (Goal! Two is in both folders). Now 26 reach a picture and look
right, 4 have a problem, 2 show nothing:
- **Two headers said 113 but are 79:** AV Soccer and Deathbots. 113's
  bit 7 turned their mirroring round; as 79, with the header's own
  mirroring, their pictures are clean. In `runtime/header_fixes.h` now.
- **Two Quattro files are Aladdin versions**, where the block number's
  bits are swapped (submapper 1). An old header can't say so. Proven by
  comparing them with the plain versions: the same 64 KB blocks, the
  middle two swapped. On the list too; one of them said mapper 2.
- **Five of the ten 33s look like mapper 48**, a similar board with an
  IRQ: Bakushou!! Jinsei Gekijou 3 and The Flintstones show nothing;
  Bubble Bobble 2, Captain Saver and Don Doko Don 2 have broken
  pictures. The wiki says 48s are often marked 33. For step 6.
- **Rad Racket [a1]** is garbled in play; the good copy isn't. A bad copy.
- **Akira needed a fix in the PPU:** while drawing, it sets the sprite
  address ($2003) to 0. Ours didn't, so Akira's sprites were 4 bytes off
  and it waited forever for sprite 0. Now it does, for every game.
- **Quattro Arcade's C.J. can hang at a black screen** after its logo,
  3 times in 12 depending on when Start is pressed. It times a frame by
  reading $2002, and a read just as vblank starts misses it (as on the
  real chip); its retry is exactly 3 frames long, so it misses again
  every time. Not the mapper. Whether the real console does this isn't
  known.

Checks: eight test ROMs (`make_compat_test.py`). All of `make test-all`:
244 of 245, the one failure the known test28; older files recompile to
the same C. Breaks: 21 of 21 caught, after one test was strengthened. 80
random games that already worked: the same picture, all 80.
Counts now: 1,643 Intro, 14 Loads, 88 Nothing.

### 4. European timing (done)
312 lines, 3.2 picture dots per CPU cycle, 50 frames a second, and the
sound chip's European tables. Fixes Double Dragon III (Europe).

Done, from the nesdev wiki (`runtime/region.h` has the numbers):
- **How a game is known as European:** `--region pal` or `ntsc`, then a
  NES 2.0 header, then the file's name: "(Europe)", "(E)", "(PAL)", a
  European country or Australia. "(USA, Europe)" stays at 60. The name
  wasn't in this plan's first list, but none of the 1,082 iNES files in
  the main folder says anything in its header, so nothing else could tell.
- **Double Dragon III** crashes at US timing (unknown opcode `$32`) and
  plays at European: title, story, first fight.
- **All 164 files with European names** were run at both timings. None
  is worse. The 17 that don't start or are too slow to build for this
  test are the same ones as before.
- A state saved at the other timing is refused, as its clocks don't fit.
  So states of European games saved before this step no longer load
  (`--region ntsc` still loads them).
- Not modelled: PAL's black border, sprite memory closing after
  vblank's first 24 lines, and Dendy (Russian clone) timing.

Checks: blargg's ten PAL sound tests, which passed on a real PAL NES, all
pass; at US timing seven fail. Four demos written for PAL consoles draw
cleanly and tear at US timing. Three ROMs of the project's own
(`make_pal_test.py`). Movies are 50.0070 frames a second. Breaks: 22 of
22 caught, after a noise test was added for two that weren't. 80 random
games without European names: the same picture, all 80.
Counts now: 1,644 Intro, 13 Loads, 88 Nothing.

Also fixed: two checks in `tests/check_app.py` that failed on Windows in
steps 2 and 3. They compared a path written with `/` to one with `\`;
the app itself was right.

### 5. Slow builds (done)
Split the one large function, or find a compiler setting that avoids the
slow stage, and measure both. The games must run exactly as before.

Done, by splitting: the program's C is now in functions of 500
instructions (`run_0`, `run_1`...), and `recomp_run` goes from one to the
next. A jump into another function returns that instruction's bank and
address, so the banks are never looked up where they weren't before.

Donkey Kong Classics (12,044 instructions), one compile alone on this Mac:

| | Compile | 3,000 frames, no window |
|---|---|---|
| one function, as before | 154 s | 2.77 s |
| functions of 250 | 4.7 s | 2.70 s |
| **functions of 500** | **5.2 s** | **2.68 s** |
| functions of 1,000 | 6.0 s | 2.70 s |
| one function, `-O0` | 1.5 s | 11.46 s |

- **Settings didn't do it.** Tried on Donkey Kong (30 s before): `-Os`
  and turning off the slowest stages still took 29 to 41 s; only `-O0`
  was quick, and it makes the game run 4 times slower. The register
  coalescer wasn't the only slow stage: common subexpression elimination
  took longer.
- **On Windows**, Zig's compiler (run on this Mac) takes 11 s for Donkey
  Kong Classics in functions of 500. How long it took before wasn't
  measured, nor was a real PC.
- `--part-size N` changes the size, for the checks.

The games: the 114 whose compile took a minute or more in the smoke test
took 12,557 s of compiling then (10 at once) and 678 s now (7 at once);
the slowest now takes 13 s. Their pictures, and those of 200 random other
games, are the smoke test's in 311 of 314. The other three (F15 City War
(Spain), The Flintstones (Europe), Family Circuit '91) changed in steps 1
and 4: built with the recompiler from before this step they give the same
pictures as now. The counts stay 1,644 Intro, 13 Loads, 88 Nothing.

Checks: the new `tests/check_parts.py` (`make test-parts`) runs six
programs as one function and in parts of 1, 3 and 500 instructions: the
same trace of every instruction. The test ROM suite: 256 of 257, the one
failure the known test28, and the same again in parts of 3. Both
recompilers write the same C at 1,030 recompiles. Every file's C changed,
as expected, so `tests/same_c.txt` is new. Breaks: 11 of 11 caught, after
`check_parts.py` was made to check what is interpreted against the counts
from before this step.

### 6. Famicom Jump II, and the other wrong headers (done)
Finish mapper 153, then check the roughly 9 files that seem to name the
wrong mapper (Darkman (Europe), Micro Machines (U), Pipe Dream (U),
Final Combat and others) one at a time before adding any to the list.
Add mapper 48 (33 with an IRQ and its mirroring elsewhere) for the five
files step 3 found.

Done, from the nesdev wiki's page of each board:
- **Famicom Jump II** had two causes: 153's banks, and its battery RAM.
  With RAM of all zeros it stops at a black screen, as the wiki says (tried
  both ways); a new cartridge's RAM isn't all zeros. It now starts as `$FF`,
  and a `.sav` of all zeros from an earlier try counts as new.
- **Boards added:** 48 Taito TC0690, 153, 147 Sachen 3018, and 138, 139
  and 141 (Sachen 8259 B, C and A). No game here uses 138 or 141: only
  the project's test ROMs have run on them.
- **18 files on the list**, each run with both headers, broken or garbled
  with its own and right with the other:

  | Header | Really | Files |
  |---|---|---|
  | 33 | 48 | the five of step 3 |
  | 16 | 153 | Famicom Jump II |
  | 0 | 139 | Final Combat (NTSC and PAL) |
  | 0 | 147 | Challenge of the Dragon (Asia) |
  | 0 | 1, 3, 3, 4, 79 | Darkman (Europe), Pipe Dream (U), Gyruss (U), Gaiapolis, Galactic Crusader (Asia) |
  | 2 | 71 | Micro Machines (U) |
  | 4 | 118 | Alien Syndrome (U) |
  | 7 | 11, 79 | Castle of Deceit (U), Deathbots (U) [a1] |

  Castle of Deceit, Gyruss and Alien Syndrome were counted as working:
  they broke only past the title. The list has a new column for the
  mirroring, wrong in three of them.
- **Datach Battle Rush was our bug,** not the file: a Datach's CHR RAM
  never switches, and ours did. Its text is clean now. The second EEPROM
  on its cartridge and the barcode reader aren't there.
- **Left off the list,** same picture with either mapper as far as they
  were run: the six Namco 210 games marked 19, Deadly Towers, Mystery
  Quest, Classic Concentration and NES Play Action Football (U). Caesar's
  Palace (U) got worse with the mapper another list gives it.
- **48's IRQ** comes 4 CPU cycles after an MMC3's, as the wiki says. The
  nesdev forum has found that The Jetsons (Japan) may want it later; that
  game isn't here to try.

Checks: eight test ROMs (`make_boards_test.py`), three more header cases
(31 of 31). All of `make test-all`: 264 of 265 test ROMs, the one failure
the known test28; the 426 older files recompile to the same C. Breaks: 32
of 32 caught, after three test ROMs were strengthened. 40 random games that
already worked: the same picture, all 40.
Counts now: 1,661 Intro, 4 Loads, 80 Nothing.

## Where it ended

| | Intro | Loads | Nothing |
|---|---|---|---|
| The smoke test | 1,615 | 11 | 119 |
| After step 6 | 1,661 | 4 | 80 |

Most of the 80 use boards that aren't supported (64 and 243 have the most
files, 4 each), or are bad copies.

## At every step

- `make test-all` doesn't get worse, and nestest stays exact.
- The existing test files recompile to the same C, and `make test-recomp`
  shows both recompilers agree. (Step 5 changes the C on purpose; its
  check is that the games run the same.)
- New boards get small test ROMs made by the project, each confirmed by
  breaking the feature on purpose. No commercial game goes in the
  repository.
- The affected files from the smoke test are run again, the ROM folders
  read-only, and the new counts reported.
