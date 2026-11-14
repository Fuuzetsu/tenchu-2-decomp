# Provenance

## Build and decompilation tools

`../tenchu-decomp` at `78c1d9725` supplies the initial `flake.lock`, the
GCC 2.8.1 / maspsx derivation recipes and flags, `nix/maspsx-*.patch`, the
complete `nix/m2c/` PS1 patch series, and `include/{include_asm.h,macro.inc,
labels.inc,gte_macros.inc}`. The new flake narrows that environment to the
tools needed here without changing the compiler or assembler pins. The build
design follows its `Build`, `shake/src/Build.hs`, `tools/newexe.py` and
`tools/scaffold_exe.py`; T1 addresses and assumptions are not T2 evidence.
Patch authorship and upstream information remain in the imported patch headers.

## Existing T2 research

`../tenchu-shinobi-gaisen-pc` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` supplies prior research:

- `crates/tenchu-assets/src/tenchu2/{edition,volume}.rs`: JP image identities,
  module base and VOLUME.DAT hashing/index format.
- `SOURCES.md`, `docs/tenchu2-native.md`, `docs/tenchu2-reuse.md`: source
  addresses, algorithm notes, current behavior coverage and oracle provenance.
- Ignored `private/tenchu2-campaign-20261108/`: Ghidra analysis and original
  instruction fixtures. No raw exports, fixtures or original bytes are copied
  into version control. Reviewed address/name metadata may become inventories.
- `tools/retail-capture/`: existing BizHawk recording and replay workflow for
  later ordinary-play verification.

Read-only inspection of `../tenchu-decomp-glitch-research` at
`05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511` and `../tenchu-viewer` at
`677cdc1f37710eec17b0479e7714dc3be09f2003` confirmed T1 analysis, simulator
and visualization references. No code from those repositories is imported yet.

## Retail inputs

All game bytes come from the user's Japanese disc, stored only in ignored local
directories. Public configuration records hashes, addresses and sizes. It never
contains disc sectors, executable bytes, captured RAM or game assets.
