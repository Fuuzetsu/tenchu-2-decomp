# Tenchu 2 Japanese matching decompilation

## Goal

Complete game, menu, ending/save, trial/editor and boot logic, plus every loadable
code module, with readable C and justified handwritten assembly exceptions.
Start with GAME.EXE. Keep matching, naming, humanisation and runtime validation
distinct. The goal remains active after individual milestones.

## Discovery (2026-11-15)

- Target repository was empty. Reference decomp revision:
  `78c1d9725` (completed T1 game/menu/end/trial recovery and humanisation).
- User's JP disc located through the PC port's saved disc references. Existing
  extracted files and analysis are available locally; recreate imports from
  the disc and hash-check them before using that analysis.
- Five PS-X executables: `SLPS_030.40`, `GAME.EXE`, `MENU.EXE`, `SAVE.EXE`,
  `TRIAL.EXE`. There is no separate ENDING.EXE in this disc's extracted directory.
- Executable strings identify eight module paths: open/menu/game `movie.bin`,
  game `event.bin` and `datamng.bin`, trial `mapmake.bin`, `datamng.bin` and
  `menulay.bin`. These need inventory and load-address verification.
- GAME.EXE loads at `0x80012000`, enters at `0x800810c0`, sets GP to
  `0x8008e464`, and has SHA-256
  `3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b`.
- Prior PC work includes Ghidra function boundaries, source-derived scalar
  gameplay and extensive instruction oracles. Treat exports as analysis seeds;
  validate boundaries against original code before claiming an inventory complete.
- T2 has no debug symbols. Transfer T1 names/code only with recorded matching
  evidence and review T2-specific changes, especially structure layouts.

## Sequence

1. Reproducible Nix environment, disc/module importer and verified full-image
   assembly build. Establish source coverage without counting preserved blobs.
2. GAME.EXE function/data inventory and normalized T1 comparison. Recover
   shared engine utilities first, then actors, collision, animation, actions,
   AI, items, effects, mission/campaign frontend and dispatch.
3. Recover game overlays (data/equipment/training, events, movies); audit SDK,
   startup, data ownership, indirect calls and handwritten assembly separately.
4. MENU/SAVE/boot and TRIAL with their modules, reusing verified shared code.
5. Humanisation, complete-boundary audit, clean builds, existing emulator
   capture/replay validation and remaining whole-game evidence.

## Current work

The bootstrap importer reads the actual CUE/BIN disc and independently verifies
the five executables and all eight module paths. All three movie modules differ
in hash, so they remain separate targets. Their load addresses still need review.
The pinned build assembles and links all thirteen files byte-exactly. All source
coverage is currently raw preservation: zero C units, zero C text bytes.

Seven synthetic regression tests cover raw-sector boundaries, bounded slices,
CUE layout rejection, ISO directory/endian checks, the volume hash/index,
PS-X size/GP parsing and refusal to build a modified input. Python format/lint
pass. ZIP extraction is being cross-checked against direct disc extraction.

Next: seed the GAME.EXE function inventory from prior analysis plus executable
control flow, compare with T1 without erasing behavioral immediates, and compile
the first reviewed utility functions. Prior Ghidra export contains only 373
game-side entries before the tentative SDK start at `0x80066410`; merged/missing
functions mean this is not yet a complete coverage denominator.
