# Plan: version 2.3, proper menus and live code

Goal: a running game looks like a finished program, with its real name
and full menus, and it can show its original 6502 code beside the C it
became, lighting up as it runs.

2.2 goes out first, unchanged. Nothing here is in it.

Asked for on December 22, 2026, with a picture of the menu of "3-D
Battles of World Runner": the bare menu every Mac program gets, titled
`3-D_Battles_of_World_Runner__The__U_`.

At every step:
- `make test-all` doesn't get worse (264 of 265, test28 the known
  failure), and nestest stays exact;
- the generated C doesn't change: `make test-same-c`;
- a game run without the app (`make game`, the tests) works as before;
- deliberate breaks for each new check;
- the Mac here, Windows on GitHub's machine, and by hand where a check
  can't see (menus, above all).

## Decisions (all four as recommended, December 22, 2026)

1. **The code's place.** **A second window beside the game**
   (recommended): the game keeps its size, and the code has room to be
   read. The other choice: one window split in two; tidier, but the
   game or the code gets small.
2. **The game while a menu is open.** **It pauses** (recommended), as
   with Esc. Both systems hold a program still while its menu is open, so
   the other choice, playing on, is much more work for little.
3. **The menu bar on Windows.** **Always there, hidden in full screen**
   (recommended), so people find it. The other choice: only after
   pressing Alt; cleaner, but few would know.
4. **Watching the conversion itself.** **Yes, as step 6** (recommended):
   while a game builds, the TV shows its 6502 turning into C. It's the
   closest thing to "the conversion in real time", as a game is all
   converted before it starts. It can be left out without touching the
   rest.

## The menus

| Menu | Items |
| --- | --- |
| **The game's name** | About, Support NES RECOMP..., Hide, Hide Others, Show All, Quit |
| **Game** | Pause Menu, Save State, Load State, Slot 1 to 4 (the current one ticked), Reset, Save a Picture, Record a Movie |
| **Controls** | All Keys, Controllers, Light Gun (ticked when plugged in) |
| **View** | Bigger, Smaller, Full Screen, Sound (ticked when on), See the Code |
| **Window** | Minimize, Zoom (the Mac's own) |
| **Help** | How to Play, NES RECOMP on GitHub |

- **On Windows** the first and last menus differ, as is usual there:
  Quit goes under Game; About and Support NES RECOMP under Help.
- **Disk games** also get Disk Side 1 to 9 and Eject under Game.
- **The name** comes from the file's: the tags in brackets go, and
  ", The" moves to the front. "3-D Battles of World Runner, The (U)"
  becomes "The 3-D Battles of World Runner"; "Flintstones, The - The
  Rescue of Dino & Hoppy (Japan)" becomes "The Flintstones - The Rescue
  of Dino & Hoppy". Also on the window's title. Files on disk keep the
  names they have.

What's there already: nearly every item is a key or a line of the Esc
menu today, and `runtime/menu.h` has a function for most. New are About,
the light gun's switch, See the Code, and Help.

**The light gun can't be turned on in the app today.** The runtime has
it (`--port2 zapper`), but the app has no way to ask for it:
`PLAN-zapper2.md` planned a key and was never built. So Duck Hunt can't
be played from the app unless its file has a newer header that asks for
the gun. Step 2 does that plan's step 1, with a menu item beside its key.

## The live code

**What it can show.** The conversion happens once, before the game
starts, so while it plays there's nothing left to convert. What's live is
which instructions are running. The view shows them as the app's "see
the code" screen does, the 6502 on the left and its C on the right, and
lights each as it runs.

**Too fast to follow at full speed.** A game runs about half a million
instructions a second (measured below). So:
- **at full speed**, a line glows when it runs and fades after: the
  busiest code stands out, and pressing a button in the game shows what
  wakes up;
- **Follow** goes to the code running now;
- **Pause, Step and Slow** run one instruction at a time, or a few a
  second, with the CPU's registers and the line in plain English.

**The cost, measured** (this Mac, a scratch copy, the free nes15 ROM,
6,000 frames with no window, best of 5):

| | Time |
| --- | --- |
| today | 5.44 s |
| the view closed | 5.46 s |
| the view open, every instruction counted | 5.57 s |

Every instruction already asks one question, "is anyone tracing?"
(`STEP` in `runtime/rt.h`). The view uses the same question, so when it's
closed nothing is added, and the 0.02 s is noise. Open, it cost about 2%
here, before any drawing. Most of this ROM ran in the interpreter (it had
no notes from earlier runs), so step 4 measures again with a game that
runs almost all as C. The 50 million instructions in 100 seconds of play
are where "half a million a second" comes from.

**Code with no C.** Some code can't be converted ahead (code a game
writes into RAM, or a spot not found yet) and runs in the interpreter.
The view says so rather than showing C that isn't used.

## Steps

### 1. The name, and the Mac's first menu
- The app passes the game's tidy name (`--name`); without it, the
  runtime makes it from the file's name by the same rules.
- The menu bar's title, the window's title, About, Hide and Quit all say
  it. Support NES RECOMP opens the Ko-fi page, as in the app.
- **To find out first:** how to change the bold name in the menu bar. The
  Mac takes it from the program, not from the menu; giving each built
  game a small description with its name inside should do it. Not tried
  yet. If it doesn't work, the fallback is naming the built file nicely.
- Checks: the name's rules on a table of names, and on every name in the
  ROM folders for blanks (read only, never kept in the repository); the
  menu's titles listed, as `--menu-test` does for the app; Support's
  link checked without opening a browser.

### 2. The Mac's other menus, and the light gun
- Game, Controls, View, Window and Help, with ticks kept right.
- The light gun on and off while playing, by the menu and Tab,
  remembered for each game (`PLAN-zapper2.md`, step 1).
- Help's How to Play opens ALL KEYS; GitHub's page opens in the browser.
- Each item is chosen in a test and must do what its key does, **once**.

### 3. The same on Windows
- A menu bar on the game's window, the same items from the same table.
- The picture keeps its whole-number size: the menu bar takes height of
  its own. Hidden in full screen.
- Checks: on GitHub's Windows machine, the same list of titles and
  choices as the Mac's, and the picture's size. Then your try in Boot
  Camp.

### 4. The live code window
- View, See the Code opens it beside the game; closing it changes
  nothing in the game.
- The app passes the game's listing and C, which it already keeps. The
  drawing in `app/app.c` moves to a file both use, so there's one of it.
- Glow and fade, Follow, scrolling, the interpreter's code marked.
- Checks: the counts against `--trace`, instruction by instruction; the
  game's pictures, RAM and sound the same with the view open and closed;
  the speed again, on the Mac and on Windows.

### 5. Pause, Step and Slow
- In the code window: Space pauses and goes on, Right steps one
  instruction, Slow runs a few a second; the registers shown.
- The sound is off while slow. Saving, loading and rewinding wait until
  the game runs on, as they need the end of an instruction or a frame.
- Checks: a game stepped a thousand times, then let go, must match one
  that was never stopped.

### 6. The conversion, while a game builds
- After the recompiler's part, the TV rolls through the game's 6502
  turning into its C while the compiler works. It never makes a build
  wait: when the build is done, the game starts.
- Checks: build times with and without it; pictures of the TV.

### 7. The release
- As `PLAN-release-2.2.md`: the version, the zips, the notes, your try on
  both systems, then published on your go-ahead.

Steps 1 to 3 (menus) stand on their own: 2.3 could go out after them,
and the live code be 2.4.

## Risks
- **A key doing its job twice.** With a menu, the Mac may give Cmd+S to
  both the menu and the game: saving twice is harmless, but full screen
  or pause would switch on and straight off again. Each shortcut gets
  one owner, and step 2's test counts.
- **Plain letters.** M, R, P and V work without Cmd. As real menu
  shortcuts they'd be taken from the game's own keys and the page that
  changes keys, so the menu only mentions them in the item's name.
- **Menus can't be fully tested without a person.** The tests choose
  items and read titles; how it looks needs your eyes, on both systems.
- **Small screens.** The game and the code side by side may not fit: the
  code window then opens smaller, over the game's edge.
- **Everyone's games are built again once** with 2.3, as with every
  version.

## Not in this plan
- Changing the code while a game runs: this only shows it.
- Aiming the light gun from the keyboard (`PLAN-zapper2.md`, step 2).
