# Plan: releasing NES RECOMP 2.2

Goal: the compatibility work since v2.1 (`PLAN-compat.md`) on the GitHub
Releases page, made the same way as 2.1 (`PLAN-release-2.1.md`): two zips
made on this Mac, checked, tried on real machines, then published on the
user's go-ahead.

What's new since 2.1: 13 more mappers, 24 files with known wrong headers
corrected, European timing, fast builds of large games, and the `.missed`
files in the app's own folder.

## Steps

### 1. Version 2.2, the zips, the notes
- Windows run 51222642416, of `e59580c` (the last commit before the
  version's), is green.
- `APP_VERSION` is 2.2 (`app/build.h`); the README's three zip names.
- The zips: `build/NES-RECOMP-2.2-mac.zip` (2.5 MB) and
  `build/NES-RECOMP-2.2-windows.zip` (72.9 MB).
- The notes: `build/RELEASE-NOTES-2.2.md`.
- **Save states from 2.1:** 82 test ROMs built with 2.1's source and with
  this one. The 64 whose state could be compared all load in 2.2 and play
  the next 60 frames the same. Refused, on purpose: European games' and
  games' whose header is now corrected.
- Checks: `make test-release` and `test-release-windows`; every suite of
  `make test-all` (264 of 265 test ROMs, the one failure the known test28);
  `test-app-bundle`, `test-standalone`; the same C (`test-same-c`).

### 2. A try on real machines
The Mac zip, and the Windows zip in Boot Camp: open it, drop a game, play
one already on the shelf, one of the newly fixed games, a European game,
a save state made in 2.1.

Done December 22, 2026: the user reports that 2.2 works on the Mac and on
Windows.

### 3. Publishing
On the user's go-ahead only: the release commit's Windows run green, the
tag `v2.2` on it, the GitHub release with both zips and the notes.
