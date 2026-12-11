# Provenance

This is the maintained index of imported code, tooling and consulted research.
The complete per-function comparison journal, including paths, revisions,
rejected candidates and local evidence locations, is retained at commit
`7ea7aee6d9b5f3f3dd886b6d7139be6f152d96e8`:

```sh
git show 7ea7aee:SOURCES.md
```

That historical journal includes superseded tasks and early runtime research;
those are not part of the current workflow. Current status is in [PLAN.md](PLAN.md),
source constraints in [docs/HUMANISATION.md](docs/HUMANISATION.md), and library,
asset and storage distinctions in [docs/BOUNDARIES.md](docs/BOUNDARIES.md).

## Primary evidence

All original game bytes come from the user's Japanese SLPS-03040 disc, kept in
ignored local directories. [config/images.json](config/images.json) records the
thirteen image hashes and addresses; [config/units.json](config/units.json),
[config/regions.json](config/regions.json), `config/symbols*.ld` and
`reference/*-functions.tsv` record source ownership, code boundaries, symbol
addresses and function identity evidence. Rebuilt code/data must compare exactly
with those originals. Original files and generated disassembly/decompiler output
are not distributed.

There are no known T2 debug symbols. T1 names, types, normalized matches and prior
T2 analysis supplied candidates, checked against complete T2 instructions,
callers and data. A similar wrapper or normalized prefix alone does not establish
identity. Unknown original meanings remain explicit.

## Tenchu 1 decompilation

Read-only reference: `../tenchu-decomp`, revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`.

Direct tooling and ABI imports:

- Initial `flake.lock`, GCC 2.8.1/maspsx recipes and flags,
  `nix/maspsx-*.patch`, the complete `nix/m2c/` PS1 patch series and
  `include/{include_asm.h,macro.inc,labels.inc,gte_macros.inc}`. Imported patch
  headers retain their authorship and upstream references.
- Build design from `Build`, `shake/src/Build.hs`, `tools/newexe.py` and
  `tools/scaffold_exe.py`; T1 addresses and assumptions are not T2 evidence.
- Minimal SDK ABI declarations from `include/psxsdk/{libapi,libcd,libetc,libgpu,
  libgs,libgte,libsnd}.h` and `include/string.h`, including geometry/CD layouts
  and the VSync callback declaration.
- `tools/t1_candidates.py` dynamically reads T1 `tools/shared_symbols.py`
  (`infer_symbols`, image/symbol readers, `ElfObject` and `Relocation`) with
  bytecode writes disabled. Its broader normalization follows
  `tools/xbuildnames.py`; reports are candidate identities, not match credit.

Game implementation and analysis references:

| T1 paths relative to that checkout | Use in T2 recovery |
| --- | --- |
| `src/main.exe/EFFECT.C:4105` and `:4220` | Adapted `src/game.exe/vector_rotation.c` and `rotate_vector.c`; complete identities at T2 `8005ee14` and `80060268` verified. Adjacent `GetVectorLength` informed naming, but T2 uses its own absolute-value, threshold and shift behavior. |
| `src/main.exe/{VALLOC.C,vmemory.h}` | Allocator naming/algorithm context; T2 header order, coalescing, traversal and query behavior differ. |
| `src/main.exe/{FILEIO.C,AfsFindFile.c,AfsOpenVolume.c,filesystem.h,cd_open.c}` | File, volume and CD interfaces. |
| `src/main.exe/{HUMAN.C,THINK.C,ACTION.C,CONFLICT.C,PADCMD.C,humanoid.h,think.h,action.h,conflict.h,padcmd.h,game_types.h,main.exe.h}` | Actor, AI, action, collision and input identities/layout candidates. |
| `src/main.exe/{WORLD.C,3DCTRL.C,CAMERA.C,EFFECT.C,MOTION.C,model.h,effect.h}` | World, camera, transforms, effects and motion references. |
| `src/main.exe/{ITEM.C,item.h,INFOVIEW.C,infoview.h,STAGE.C,START.C,AUDIO.C}` | Inventory/HUD, campaign flow and audio references. |
| `src/main.exe/{MEMCARD.C,SaveSI.c,memcard.h,AdtSelect.c,SetupTelop.c,draw_glyph_.c,initialise_font.c,game_over_screen_.c,BriefingAndInventorySelectionScreen.c}` | Card, font, menus and equipment references. |
| `src/menu.exe/{MAIN.C,MEMCARD.C,cardmenu.h,OPTIONS.C,CHARACTER.C,OPMOVIE.C,AUDIO.C}` | Standalone menu, options, card and movie references. |
| `src/trial.exe/{BuildTrialCollisionMap.c,BuildTrialTerrainModel.c,DrawTrialEditorCharacters.c,EditTrialCharacters.c,LoadTrialEditorGraphics.c,LoadTrialEditorTheme.c,RunMissionEditor.c,RunTrialMission.c,SetupTrialObjectivePlacements.c,UpdateTrialRecordSave.c,UpdateTrialCardSave.c,DrawTrialMissionList.c,HUMAN.C,THINK.C,MOTION.C,TELOP.C,mission_editor.h,mission_hud.h}` | Trial/editor, mission and save references. The list rendering and radar policies differ; T1 does not prove their T2 implementation. |

Compiler and storage research consulted `docs/{compiler-facts,matching-cookbook,
toolchain,psyq-object-lane,relocatable-build}.md`, `tools/{regalloc,rtldump,
reloc_bss_lane,reloc_c_literals}.py` and `config/symbols.main.exe.txt`.
Local original/rebuilt T1 executables supplied instruction comparisons; none is
included here. Reporting/CI conventions came from `.github/workflows/report.yml`,
`tools/objdiff-report.py`, `docs/decomp-dev.md`, `.gitignore` and `decomp.yaml`.

### Retained SDK source

These imports remain build dependencies, outside the game-code recovery goal.
At the same T1 revision, the following C sources supplied adapted implementations:

| T2 source under `src/sdk/` | T1 source under `src/main.exe/` |
| --- | --- |
| `gs_set_matrix.c`, `gs_mul_coordinate.c`, `gs_mul_coordinate3.c` | `GsSetLsMatrix.c`, `GsMulCoord2.c`, `GsMulCoord3.c` |
| `gs_view_twist.c`, `gs_axis_matrix.c` | `gte_rotate_z_matrix.c`, `Gssub_make_matrix.c` |
| `gs_projection.c`, `gs_draw_ordering.c`, `gs_clear_ordering.c`, `gs_get_work.c` | `GsSetProjection.c`, `GsDrawOt.c`, `GsClearOt.c`, `GsGetWorkBase.c` |
| `gs_tim.c`, `gs_geometry_init.c` | `GsGetTimInfo.c` (with `tim.h`), `gte_init.c` |

T1 `research/GsInitCoordinate2.draft-notes.c` supplied coordinate-initialization
research; remaining `nonmatching/sdk/` drafts are excluded from completion.
Other retained SDK source/table/assembly recovery and its per-body comparisons
are recorded in the historical journal. Their presence does not create a queue
for bulk SDK recovery.

[config/compiler_profiles.json](config/compiler_profiles.json) records eight
complete original-object profiles using GCC 2.7.2: LIBGTE `GEO_00` (rsin/sin_1)
and `GEO_01` (rcos), and LIBGS `GS_122`, `GS_106`, `GS_111`, `GS_113`, `GS_123`
and `GS_121`. Full T1/T2 bodies were compared, allowing only verified call,
internal-jump, global-address and switch-table relocations; following alignment
bytes are excluded. The file records exact text/table sizes and object evidence.
These are complete-object attributions, not per-function flag adjustments.
Game code retains the normal GCC 2.8.1 profile.

## Prior T2 research

The read-only sibling was originally `../tenchu-shinobi-gaisen-pc`, later renamed
`../tenchu-native`. Revisions below identify the consulted checkout. Ignored
private analysis files were not Git-tracked, so the checkout revision alone does
not identify their contents. No private exports, fixtures, disc bytes or captured
state were imported into Git.

| Checkout revision | Consulted paths and contribution |
| --- | --- |
| `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` | `crates/tenchu-assets/src/tenchu2/{edition,volume}.rs`, `SOURCES.md`, `docs/{tenchu2-native,tenchu2-reuse}.md`: JP image/module identities, volume format and prior addresses. Ignored `private/tenchu2-campaign-20261108/` supplied Ghidra control-flow leads and instruction metadata. |
| `e365f77e930781c51f749a3562a01f98195d7203` | The same private research tree supplied map-stream/world and dart/sleep-bomb/arrow analysis; relevant files were rechecked unchanged at `63c82b53e5b250de947b6e508a29a3a32eecbe29`. |
| `8bb310cecfd2dffb0e1e5c1df7516114d83c249e` | `private/tenchu2-campaign-20261108/jp-game-module/c/800627ac.c`: module control-flow analysis, checked against the complete JP instructions. |
| `3d4063e1f08cfbcb322d345c9a2a439543a39e6d` | Placement/lifecycle and actor context in the same private research tree; no new implementation body imported. |
| `c3bbf1f12635002f6675aaee298b5d48813cbf2e` | Asset/math/camera/terrain/progress research in the paths below; private game/menu/module analysis supplied additional recovery leads. |
| `a525a0e4957a16870c13eea21c175aaf7186a331` (`tenchu-native`) | README rename, `docs/tenchu2-reuse.md` and `private/tenchu2-campaign-20261108/handoff-draft.md`: an EU input lead, not a substitute for JP instructions. |
| `0cc9560a36242c6dab66383c1e67e80a0188da92` (`tenchu-native`) | `docs/tenchu2-reuse.md`: PlayMotion lead; asset search supplied no additional proof. |

At `c3bbf1f12635002f6675aaee298b5d48813cbf2e`, the consulted tracked paths include:

- `crates/tenchu-assets/src/tenchu2/{math,texture,effects,campaign,collision}.rs`,
  `crates/tenchu-assets/src/tenchu2/collision/gaisen.rs`,
  `crates/tenchu-assets/src/tenchu2/story/resources.rs`,
  `crates/tenchu-assets/src/texture.rs` and
  `crates/tenchu-assets/src/trial/mission.rs`.
- `crates/tenchu-core/src/math.rs`,
  `crates/tenchu-core/src/tenchu2/{camera,physics,terrain,progress}.rs`,
  `crates/tenchu-core/src/tenchu2/control/dispatch.rs`,
  `crates/tenchu-core/src/tenchu2/effects/points.rs` and
  `crates/tenchu-core/src/tenchu2/world/frame.rs`.

These supplied format and algorithm context, not imported Rust implementations.
Original T2 arithmetic and instruction order remain authoritative. The private
analysis tree's `jp-game/c/`, `jp-game-module/c/`, `jp-menu-code/c/` and function
inventories are identified per function in the historical journal.

Historical tools `tools/check_geometry.py` and `tools/check_actor_standing.py`
adapted setup from that tree's `math-oracle.py` and `standing-oracle.py`.
`tools/retail-capture/` was also consulted. This records their provenance only;
game runtime checks, emulation and capture/replay are excluded from the current
matching and humanisation workflow.

## Other read-only research

- `../tenchu-decomp-glitch-research` at
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`: `README.md`,
  `docs/compiler-facts.md` and `tools/{rtldump,regalloc}.py` supplied T1 compiler
  and register-allocation analysis. No sibling implementation was imported.
- `../tenchu-viewer` at `677cdc1f37710eec17b0479e7714dc3be09f2003`:
  `README.md`, `BIZHAWK.md` and `src/{actors,collision,motion}.rs` supplied
  visualization/layout context, not proof of T2 fixed-point behavior.

## Toolchain and external documentation

[flake.nix](flake.nix) and [flake.lock](flake.lock) are authoritative for exact
build inputs, including maspsx, m2c and disassembly tooling. Compiler archives:

| Archive | SHA-256 |
| --- | --- |
| [GCC 2.8.1 PSX, old-gcc 0.17](https://github.com/decompals/old-gcc/releases/download/0.17/gcc-2.8.1-psx.tar.gz) | `f6f6e883942d4d3289d048236c672e71ed410e546aaae8ff655952f1567e1be0` |
| [GCC 2.7.2 PSX, old-gcc 0.17](https://github.com/decompals/old-gcc/releases/download/0.17/gcc-2.7.2-psx.tar.gz) | `500a459b3485e885a8d302cac23c2a4632f3900e03a09153f6190699fd723571` |

Compiler-pass reasoning also consulted the
[GNU GCC 2.8.1 sources](https://ftp.gnu.org/gnu/gcc/gcc-2.8.1.tar.gz), SHA-256
`3b30fbfdf93e628373d90d174243f3267b0eec9ebe792bb64fd15b8828c2ea4c`, including
`sched.c`, `cse.c`, `jump.c`, `flow.c`, `combine.c`, `loop.c`, `local-alloc.c`,
`global.c`, `reload1.c`, `expr.c`, `integrate.c`, `toplev.c`, `reorg.c` and the
MIPS target configuration.

Other historical references:

- [PsyQ Library Reference 4.7](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf),
  `SpuDecodeData` (15-6, page 985) and `SpuReadDecodedData` (15-75, page 1054),
  for the decoded-audio ABI.
- decomp.me compiler catalogue `values.yaml` at
  `63bcbb698b9dea738ec24ad52f5a42c6a5c86ec2`.
- decomp-permuter at `860b6d95b5350c2677c89b0c195c7bf3bb6bad0b`:
  README, usage/settings and compiler/scorer/objdump code. This was a local
  diagnostic tool, not a build dependency or a substitute for source reasoning.
- encounter/objdiff at `9aeec9cbab1a056ade7dc1f1625aacc41b0f8511`,
  `objdiff-core/protos/report.proto`, for the v2 progress artifact schema.

Current CI action revisions are pinned in
[.github/workflows/ci.yml](.github/workflows/ci.yml). CI publishes text progress
metadata only. The historical secret-scan prose false positive is restricted to
its original commit and line in [.gitleaksignore](.gitleaksignore).
