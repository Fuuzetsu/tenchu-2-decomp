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

Bootstrap committed as `b616f1a` (Codex). CUE/BIN and ZIP imports independently
produce the same thirteen image identities. All three movie modules differ in
hash and remain separate targets; their load addresses still need review.

The first four C functions occupy 812 bytes in GAME.EXE and all thirteen images
remain byte-exact:

- `GetVectorRotation` (`8005ee14`, 172 bytes) and `RotateVectorS` (`80060268`,
  172 bytes) reuse T1 EFFECT.C. Only compiler-proven call relocations differ.
- `GetVectorLength` (`8005eec0`, 208 bytes) retains T2's threshold 32767 and
  signed right shifts. T1's 4096 threshold and division would change behavior.
  T2 enables GCC's builtin abs; the T1 build's `-fno-builtin` is not appropriate
  here. Four functions compile with the same default T2 flags. Division macros
  expand with the source's zero/overflow traps, as in the T1 EFFECT profile.
- `VectorCosineS` (`8005ef90`, 260 bytes) is a descriptive recovered name, not
  an original symbol. Preserve its positive-only dot-product rescaling and
  overflow: opposite `(4096,0,0)` vectors return zero, not mathematical -4096.

The instruction fixture reuses the PC math oracle's bounded Unicorn/GTE
leading-zero implementation: 345 length cases (including INT_MIN and negative
rescale edges) and 304 cosine cases pass for original/rebuilt code. It does not
claim full GTE or ordinary-play validation. Nine synthetic tool tests also pass.

`tools/t1_candidates.py` reuses T1's ELF and relocation comparison utilities
read-only. Five T1 functions have strict candidates, two unique. The coordinate
helpers are ambiguous until their distinct SDK callees are corroborated. Reject
the tiny return-to-menu wrapper matches: they include unrelated wrappers and
even interior spans. The prior JP function export independently names the
second coordinate rotation callee `RotMatrixZYX`; do not blindly assign T1's
`RotMatrix` name based on the wrapper shape.

Next: complete GAME.EXE's candidate boundary inventory and larger similarity
searches, then recover allocator/file/actor/animation/controller modules using
T2 layouts and existing PC analysis. Prior Ghidra export contains only 373
game-side entries before tentative SDK start `0x80066410`; spim also merges
some functions. Neither automatic export is a completion denominator. The local
disassembler is reproducible via `tools/disassemble.py`; all outputs stay ignored.
